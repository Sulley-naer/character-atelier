/* Test a generated clay viewer against its real GLB in Node 20+.
 * The bundled Three.js loader, bones and animation mixer are real.
 * The DOM, orbit and WebGL calls are stubs and no pixels are drawn.
 * Evaluate only the viewer code reassembled from our own repository.
 */
'use strict';
const path=require('node:path'),fs=require('node:fs'),vm=require('node:vm');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const root=path.resolve(__dirname,'..');
const folder=path.resolve(process.argv[2]);
const html=execFileSync(process.env.PYTHON||'python',['-B','-X','utf8','-c',`
import sys,re,json
from pathlib import Path
sys.path.insert(0,'scripts')
import viewer,quality
folder=Path(sys.argv[1])
card=quality.read(folder/'design.json')
data=quality.read(folder/'report.json')['measurements']
meta=dict(name=card['name'],height=data['height_cm']/100,heads=data['heads'],frame_count=49,fps=24,
          verified=True,hair=card['hair'],outfit=card['outfit'])
viewer.boot_config(card,meta)
if len(sys.argv)>2:meta.pop('boots',None)
doc=viewer.render(folder,folder/'viewer.html',[],meta,'')
print(re.sub(r'(<script [^>]+id="asset">).*?(</script>)',r'\\1\\2',doc))
`,folder,...process.argv.slice(3)],{cwd:root,encoding:'utf8',maxBuffer:8*1024*1024});
const source=html.slice(html.lastIndexOf('<script>')+8,html.lastIndexOf('</script>'));
const runtime=fs.readFileSync(path.join(root,'assets','three-atelier.min.js'),'utf8');
const config=JSON.parse(html.match(/id="config">([^<]+)/)[1]);
assert.equal(config.gaze.length,18);
const T=new Function(runtime+'\nreturn Atelier3D;')();
let frame,scene,ready,failed;
const init=new Promise((resolve,reject)=>{ready=resolve;failed=reject});
const buttons=[],elements=new Map();
const element=()=>({dataset:{},style:{},value:0,hidden:false,clientWidth:970,clientHeight:860,
  classList:{add(k){if(k==='ready')ready()},remove(){},contains(){return false}},
  setAttribute(name,v){this[name]=String(v)},prepend(){},remove(){},addEventListener(){},
  click(){this.onclick()},querySelectorAll:()=>[]});
for(const tag of html.matchAll(/<(?:[\w-]+)\b[^>]*>/g)){
  const id=tag[0].match(/\bid="([^"]+)"/)?.[1];
  const el=element();
  if(id){assert(!elements.has('#'+id),id);elements.set('#'+id,el)}
  if(tag[0].startsWith('<button')){
    for(const [,k,v] of tag[0].matchAll(/data-(\w+)="([^"]+)"/g))el.dataset[k]=v;
    buttons.push(el);
  }
}
const byKey=(key,value)=>buttons.filter(b=>key in b.dataset&&(value===undefined||b.dataset[key]===value));
const $=query=>{
  if(query==='section small')return element();
  if(query.startsWith('button[')){
    const [,k,v]=query.match(/data-(\w+)="([^"]+)"/);
    return byKey(k,v)[0];
  }
  return elements.get(query)||null;
};
$('#config').textContent=JSON.stringify(config);
$('#asset').textContent=fs.readFileSync(path.join(folder,'character.glb')).toString('base64');
const document={body:element(),querySelector:$,addEventListener(){},
  querySelectorAll(q){return byKey(q.match(/data-(\w+)/)?.[1])}};
const fake={...T,OrbitControls:class {target=new T.Vector3();addEventListener(){}update(){}getAzimuthalAngle(){return 0}},
  WebGLRenderer:class {setPixelRatio(){}setSize(){}render(){}},
  GLTFLoader:class extends T.GLTFLoader {
    parse(bytes,base,onload){
      super.parse(bytes,base,g=>{scene=g.scene;try{onload(g)}catch(e){failed(e)}},failed);
    }
  }};
globalThis.self=globalThis;
const context={document,window:{devicePixelRatio:1},console:{...console,error:failed},atob,Uint8Array,
  Atelier3D:fake,requestAnimationFrame(f){frame=f},ResizeObserver:class {constructor(f){this.f=f}observe(){this.f()}}};
vm.runInNewContext(source,context,{filename:'assembled-controls.js'});
const timeout=setTimeout(()=>failed(Error('No ready state')),15000);
init.then(async()=>{
  const box=$('#stage').dataset;
  const eyes=[];
  scene.traverse(o=>{
    if(o.isSkinnedMesh&&o.morphTargetDictionary?.LookUp!==undefined)eyes.push(o);
  });
  assert.equal(eyes.length,18);
  const shapes=()=>eyes.map(o=>[...o.morphTargetInfluences]);
  const near=(x,y)=>assert(Math.abs(x-y)<.00002,x+' != '+y);
  function actual(x,z){
    for(const eye of eyes){
      const w=k=>eye.morphTargetInfluences[eye.morphTargetDictionary['Look'+k]];
      near(w('Left')-w('Right')+w('LU')+w('LD')-w('RU')-w('RD'),x);
      near(w('Up')-w('Down')+w('LU')-w('LD')+w('RU')-w('RD'),z);
      for(const [k,v] of [['ArcX',x],['ArcZ',z]])near(w(k),.5*Math.min(Math.abs(v),1-Math.abs(v)));
    }
  }
  const drag=(x,z)=>{$('#lookX').value=x;$('#lookZ').value=z;$('#lookX').oninput()};
  const seek=n=>{$('#scrub').value=n-1;$('#scrub').oninput()};
  assert.equal(box.gaze,'0,0');
  $('#lookRight').click();actual(-.90,.32);assert.equal(box.gaze,'-90,32');
  const before=shapes();
  for(const x of [-100,-77,-50,-4,0,12,50,100]){
    for(const z of [-100,-40,0,27,90,100]){drag(x,z);actual(x/100,z/100)}
  }
  assert.equal(box.manualLook,'true');
  assert.equal(box.focus,'face');
  $('#lookReset').click();assert.deepEqual(shapes(),before);
  $('#lookLeft').click();actual(.62,-.39);
  drag(-30,-20);seek(49);actual(0,0);assert.equal(box.manualLook,undefined);
  for(const f of [17.5,19,20.5]){
    seek(f);const blink=shapes();
    drag(20,70);actual(.2,.7);assert.equal(+$('#scrub').value,0);
    drag(10,-15);$('#lookReset').click();
    assert.equal(+$('#scrub').value,f-1);assert.deepEqual(shapes(),blink);
  }
  seek(19);drag(100,-100);$('#play').click();
  assert.equal(+$('#scrub').value,18);assert.equal(box.manualLook,undefined);
  frame(15);$('#play').click();$('#reset').click();actual(0,0);
  if(config.boots){
    byKey('part','boots')[0].click();assert.equal($('#gazePanel').hidden,true);
    byKey('part','all')[0].click();assert.equal($('#gazePanel').hidden,false);
  }
  console.log(config.name,'OK',eyes.length,'layers / 48 manual aims / three blink restores / boots',!!config.boots);
}).catch(e=>{console.error(e);process.exitCode=1}).finally(()=>clearTimeout(timeout));
