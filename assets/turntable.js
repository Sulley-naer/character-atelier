'use strict';
const $=q=>document.querySelector(q);
const config=JSON.parse($('#config').textContent);
const box=$('#stage'), scrub=$('#scrub'), report=$('#status');
const play=$('#play'), auto=$('#auto');
const stature=config.height, unit=stature/config.heads;
const hairNames={cascade:'长卷发',crop:'蓬松短发',buns:'双丸子',swept:'偏分短发',bob:'齐颈短发',long:'长发',pony:'高马尾',chignon:'插簪盘发'};
const outfitNames={gown:'礼裙',pilot:'飞行夹克',sailor:'水手服',orbit:'星轨裙',courier:'邮差制服',trousers:'翻领外套与长裤',haori:'交领重裙',gi:'交领袴装'};
document.title=$('#title').textContent=config.name;
document.title+=config.painted?' · Character Atelier 动作':' · Character Atelier 白模';
const coatNames=new Set(config.coat||[]);
const switchCoat=$('#jacket'), switchTone=$('#tone'), original=$('#pbr');
if(config.painted){
  $('section small').textContent='CHARACTER ATELIER　/　动作与材质';
  box.setAttribute('aria-label','角色动作转台');
  report.textContent='正在加载本地模型与贴图…';
  switchCoat.hidden=!coatNames.size;
  switchTone.hidden=original.hidden=false;
  $('button[data-part="coat"]').hidden=!coatNames.size;
  for(const b of document.querySelectorAll('.expression'))b.hidden=!config.expressions;
}
$('#details').textContent=(config.chibi?'Q 版　·　':+(stature*100).toFixed(2)+' cm　·　'+config.heads+' 头身　·　')+
  (hairNames[config.hair]||config.hair)+' / '+(outfitNames[config.outfit]||config.outfit);
if(config.simple){
  for(const b of document.querySelectorAll('button[data-part]'))b.hidden=b.dataset.part!=='all';
}
if(config.boots&&!config.painted)$('section small').textContent='CHARACTER ATELIER　/　白模检查';
if(config.chibi)box.dataset.style='chibi';
const hints={
  all:config.painted?'默认近似 Blender 分色。点「GLB 原色」查看交换材质，精确渲染请看多视角审阅。':config.sculpt?'当前为一级动作层。点「人体高雕」可查看三级静态表面，切换同角度对照。':'先看全身的比例和轮廓，再切到基础层比较肩胯与衣物松量。',
  sculpt:'仅显示贴身基础层，头和鞋独立。拖动滑块看起伏变化，镜头保持不动。预览不会改写母版。',
  body:'隐藏外衣和头发。转到背面看肩胛，播放挥手看肩肘、腕部和指根。',
  coat:'显示前后片、内襟、两袖与袖口。切到挥手，观察袖山和腋下的接缝。',
  bottom:['orbit','haori'].includes(config.outfit)?'转动查看前后落差、褶深和独立下摆层。':'从腰口、裆缝看到裤脚。留意膝部褶皱和两侧的差异。',
  boots:'按人物本人左右选择动作，拖动滑块看鞋面、脚踝和鞋底。仅预览双靴骨骼，退出会恢复原动作。',
  hair:'单独查看发冠、刘海与后脑层次。拖动旋转，观察发束交叠与发尖。'
};
function fail(err){
  console.error(err);
  document.body.classList.remove('ready');
  report.textContent='转台未能载入。请使用支持 WebGL 2 的浏览器，或打开多视角审阅。';
}
function init(T){
  const scene=new T.Scene(), camera=new T.PerspectiveCamera(27,1,.015,40);
  const r=new T.WebGLRenderer({antialias:true,alpha:true});
  r.setPixelRatio(Math.min(window.devicePixelRatio,2));
  r.outputColorSpace=T.SRGBColorSpace;
  box.prepend(r.domElement);
  const controls=new T.OrbitControls(camera,r.domElement);
  controls.enablePan=false;
  controls.enableDamping=true;
  controls.dampingFactor=.18;
  controls.minDistance=.18;
  controls.maxDistance=13;
  controls.minPolarAngle=.15;
  controls.maxPolarAngle=Math.PI-.15;
  controls.autoRotateSpeed=2.3;
  const rigLights=new T.Scene();
  scene.add(rigLights);
  rigLights.add(new T.HemisphereLight(0xf8f7f4,0xd0dfed,.67));
  for (const [x,y,z,intensity,c] of [[-4,6,5,2.7,0xfffaf0],[4,2,4,.58,0xeaf4ff],[2,3,-4,2.3,0xfefaf6]]){
    const light=new T.DirectionalLight(c,intensity);
    light.position.set(x,y,z);
    rigLights.add(light);
  }
  const loader=new T.GLTFLoader();
  const bytes=Uint8Array.from(atob($('#asset').textContent.trim()),letter=>letter.charCodeAt(0));
  $('#asset').remove();
  loader.parse(bytes.buffer,'',g=>{
    const clay=new T.MeshStandardMaterial({color:0xc6c8ca,roughness:.81,metalness:0,side:T.DoubleSide});
    scene.add(g.scene);
    const clip=g.animations[0], mixer=new T.AnimationMixer(g.scene),action=mixer.clipAction(clip);
    const start=Math.min(...clip.tracks.map(track=>track.times[0])),duration=clip.duration-start;
    action.setLoop(T.LoopOnce);
    action.clampWhenFinished=true;
    action.play();
    // Approximate pigment.py with the same base map, bands and live PBR mix.
    // Only the preview materials are cloned. The GLB resource remains unchanged.
    const paintCache=new Map();
    function preview(source){
      if(!config.painted)return clay;
      if(paintCache.has(source))return paintCache.get(source);
      const paint=source.clone(), role=source.name.split('__Local')[0];
      const skin=['skin','AT_Portrait'].includes(role),
            eyes=['Ivory','Ink','Lip','rose','AT_Halo','AT_Iris'].includes(role),
            hair=['AT_Crown','AT_Lock','AT_Shade','shadow','hair','highlight'].includes(role),
            shine=['boots','accent','ribbon','AT_Sash','AT_CuffR','AT_CuffL','AT_Skirt'].includes(role);
      const mix=role==='gold'?.60:eyes?.05:skin?.105:hair?.145:shine?.30:.24;
      const dark=skin?'.97,.74,.77':eyes?'.85,.85,.91':hair?'.47,.52,.66':'.58,.61,.73';
      const tint=skin?'1.,.93,.92':'.92,.93,.97';
      const edge=skin?'.70,.47,.54':'.37,.35,.44';
      const low=skin?.045:.16, high=skin?.58:.64;
      const code=`
        vec3 worldN=inverseTransformDirection(normal,viewMatrix);
        float key=dot(worldN,vec3(-.413,.585,.698));
        vec3 bands=mix(vec3(${dark}),vec3(${tint}),smoothstep(${low},${low+.085},key));
        bands=mix(bands,vec3(1.055,1.05,1.04),smoothstep(${high},${high+.095},key));
        float grazing=1.-abs(dot(normal,normalize(vViewPosition)));
        bands=mix(bands,vec3(${edge}),smoothstep(${skin?.76:.65},.89,grazing));
        outgoingLight=mix(diffuseColor.rgb*bands,outgoingLight,${mix});
        #include <opaque_fragment>`;
      paint.onBeforeCompile=shader=>{
        shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',code);
      };
      paint.customProgramCacheKey=()=>code;
      paintCache.set(source,paint);
      return paint;
    }
    const bones=new Set(),meshes=[];
    let mouth,eye,hand,finger,elbow,coatOff=false,neutral=false,pbr=false,playing=false,t=0,last=0,part='all',focus='',dirty=true;
    // Read the original node name. Three.js sanitizes punctuation and may
    // split the two material regions of SM_Body under a common parent.
    g.scene.traverse(o=>{
      if(o.isBone){
        const key=o.name.replaceAll('.','');
        if(key==='handR')hand=o;
        if(key==='forearmR')elbow=o;
        if(key==='middle_01R')finger=o;
      }
      if(!o.isSkinnedMesh)return;
      o.skeleton.bones.forEach(b=>bones.add(b));
      let node=o;
      while(node.parent && !node.userData.name)node=node.parent;
      const name=(node.userData.name||o.name).replace(/^Geo_(?=SM_)/,'');
      const family=name.split('.')[0].replace(/^SM_/,'');
      let layer='';
      if(['Body','Face','Shoe','Sole','Heel','Brow','Ear','Helix','InnerEar','Eye','Iris','Lid','Lip',
          'Mouth','Nose','Lash','Pupil','White','Waterline','BeautySpot','Freckle','Blush','Glint',
          'Halo','Fleck0','Fleck1','Fleck2'].includes(family)||/^SM_Wing\.[LR]$/.test(name))layer='body';
      if(['Crown','BackLock','CrownLayer','Feather','FringeTip','Sweep','Fringe','Temple','TempleFlare',
          'Veil','Whorl','TempleBase','Sideburn','FrontTress','Tendril','Pony','PonyEnd','Coil','Gather','SideSweep','SideWisp','Nape'].includes(family))layer='hair';
      if(['Front','Back','Underlap','Sleeve','Cuff','Tabard','Fold','Sash','SashEdge0','SashEdge1','ObiCord','HaoriEdge','SashBow','SashKnot'].includes(family))layer='coat';
      if(['Trousers','Skirt','Underhem','HemBinding0','HemBinding1','Kasane','LongBraid'].includes(family))layer='bottom';
      if(family==='Eye'&&o.morphTargetInfluences)eye=o;
      if(family==='Mouth')mouth=o;
      if(family==='Star')layer='body';
      if(config.painted){
        if(coatNames.has(name))layer='coat';
        else if(layer==='coat')layer='';
      }
      const material=o.material;
      if(!config.painted)o.material=clay;
      o.frustumCulled=false;
      meshes.push({o,name,layer,material,paint:preview(material)});
    });
    if(config.chibi)finger=hand;
    if(!hand || !elbow || !finger || !eye || !meshes.length){fail(new Error('Unsupported rig'));return}
    const present=new Set(meshes.map(m=>m.name));
    if(config.painted&&(present.size!==config.expected.length||config.expected.some(k=>!present.has(k))||
       (config.expressions&&mouth?.morphTargetDictionary?.Smile===undefined))){
      fail(new Error('Incomplete GLB preview'));return;
    }
    // FK diagnostic only. Touch neither the baked clip nor the master.
    const bootNames=new Set(config.boots||[]);
    const joints=new Map([...bones].map(b=>[b.name.replaceAll('.',''),b]));
    const feet=meshes.filter(m=>bootNames.has(m.name));
    const groundMeshes=feet.filter(m=>m.name.startsWith('SM_Sole.'));
    const footPanel=$('#footStudy');
    let baseBones=[],savedTime=0,footMode='right';
    if(bootNames.size && (new Set(feet.map(m=>m.name)).size!==bootNames.size ||
       !['footL','footR','toeL','toeR','shinL','shinR'].every(k=>joints.has(k)))){
      fail(new Error('Incomplete footwear'));return;
    }
    const angleLimit={left:27,right:27,rise:22,bend:78};
    const legNames=['shinL','shinR','footL','footR','toeL','toeR'];
    const rootPosition=g.scene.position.clone();
    const v3=(...xyz)=>new T.Vector3(...xyz);
    function restoreBoots(){
      for(const [bone,q] of baseBones)bone.quaternion.copy(q);
      g.scene.position.copy(rootPosition);
      g.scene.updateMatrixWorld(true);
    }
    function turnBone(key,deg){
      const bone=joints.get(key);
      const axis=v3(1,0,0).applyQuaternion(bone.parent.getWorldQuaternion(bone.quaternion.clone()).invert());
      bone.quaternion.premultiply(bone.quaternion.clone().setFromAxisAngle(axis,deg*Math.PI/180));
      bone.updateWorldMatrix(false,true);
    }
    function soleStats(){
      // Match the master on tread stations 60–77 and the mean position
      // of the toe ring. Deduplicate material and UV splits first.
      const data={L:{low:Infinity,heel:Infinity,tip:Infinity},R:{low:Infinity,heel:Infinity,tip:Infinity}};
      const v=v3(),ring={L:new Map(),R:new Map()};
      for(const {o,name} of groundMeshes){
        const side=data[name.slice(-1)];
        const attr=o.geometry.attributes.position;
        const {min,max}=o.geometry.boundingBox;
        for(let i=0;i<attr.count;++i){
          o.getVertexPosition(i,v).applyMatrix4(o.matrixWorld);
          side.low=Math.min(side.low,v.y);
          const u=(attr.getZ(i)-min.z)/(max.z-min.z);
          if(u<.147&&u>.003)side.heel=Math.min(side.heel,v.y);
          if(u>.9999)ring[name.slice(-1)].set([attr.getX(i),attr.getY(i),attr.getZ(i)].join(','),v.y);
        }
      }
      for(const s of ['L','R']){
        const points=Array.from(ring[s].values());
        data[s].tip=points.reduce((sum,val)=>sum+val,0)/points.length;
      }
      return data;
    }
    let standing;
    function bootPose(){
      const degrees=Math.round(angleLimit[footMode]*Number($('#flex').value)/100);
      restoreBoots();
      const pin=joints.get('footR').getWorldPosition(v3());
      for(const s of ['L','R']){
        if(footMode==='bend'){
          // Only the lower leg is shown. Its absolute rotation at full squat
          // is +35 degrees. Hold the ankle in place as in the Blender probe.
          turnBone('shin'+s,35*degrees/78);
          turnBone('foot'+s,-35*degrees/78);
        }else if(footMode==='rise'){
          turnBone('foot'+s,degrees);
          turnBone('toe'+s,-degrees);
        }else if(s===footMode[0].toUpperCase())turnBone('toe'+s,-degrees);
      }
      if(footMode==='bend')g.scene.position.add(pin.sub(joints.get('footR').getWorldPosition(v3())));
      g.scene.updateMatrixWorld(true);
      let result=soleStats();
      if(footMode==='rise'){
        g.scene.position.y-=Math.min(result.L.low,result.R.low);
        g.scene.updateMatrixWorld(true);
        result=soleStats();
      }
      $('#flexAngle').textContent=degrees+'°';
      box.dataset.boot=footMode;
      box.dataset.degrees=degrees;
      const lift=footMode==='rise';
      for(const s of ['L','R']){
        const d=lift?result[s].heel-standing[s].heel:result[s].tip-standing[s].tip;
        box.dataset['sole'+s]=Math.abs(d)<.000001?'0':(1000*d).toFixed(2);
      }
      $('#footMeasure').textContent=(lift?'后跟':'鞋尖')+'抬升　左 '+box.dataset.soleL+' mm　右 '+box.dataset.soleR+' mm';
      for(const b of footPanel.querySelectorAll('[data-step]'))b.setAttribute('aria-pressed',b.dataset.step===footMode);
      dirty=true;
    }
    function beginBoots(){
      savedTime=t;
      setPlay(false);
      seek(0);
      baseBones=legNames.map(key=>[joints.get(key),joints.get(key).quaternion.clone()]);
      for(const {o} of groundMeshes)o.geometry.computeBoundingBox();
      standing=soleStats();
      footMode='right';
      $('#flex').value=0;
      bootPose();
    }
    function endBoots(){
      restoreBoots();
      baseBones=[];
      delete box.dataset.boot;
      delete box.dataset.degrees;
      delete box.dataset.soleL;
      delete box.dataset.soleR;
      seek(savedTime);
    }
    if(footPanel){
      for(const btn of footPanel.querySelectorAll('[data-step]'))btn.onclick=()=>{
        footMode=btn.dataset.step;
        $('#flex').value=100;
        bootPose();
      };
      $('#flex').oninput=bootPose;
      $('#plant').onclick=()=>{$('#flex').value=0;bootPose()};
    }
    function updateMeshes(){
      for(const {o,layer,name,material,paint} of meshes){
        o.visible=part==='boots'?bootNames.has(name):part==='all'?!coatOff||!coatNames.has(name):
          layer===part||(part==='body'&&bootNames.has(name));
        o.material=!config.painted||neutral?clay:pbr?material:paint;
      }
      box.dataset.visible=new Set(meshes.filter(m=>m.o.visible).map(m=>m.name)).size;
      switchCoat.setAttribute('aria-pressed',coatOff);
      switchCoat.textContent=coatOff?'恢复外套':'隐藏外套';
      switchTone.setAttribute('aria-pressed',neutral);
      switchTone.textContent=neutral?'恢复分色':'看白模';
      original.setAttribute('aria-pressed',pbr);
      original.textContent=pbr?'恢复分色':'GLB 原色';
      box.dataset.tone=!config.painted||neutral?'clay':pbr?'glb':'painted';
      dirty=true;
    }
    switchCoat.onclick=()=>{
      coatOff=!coatOff;
      if(part!=='all')choose('all');else updateMeshes();
    };
    switchTone.onclick=()=>{neutral=!neutral;pbr=false;updateMeshes()};
    original.onclick=()=>{pbr=!pbr;neutral=false;updateMeshes()};
    let study,studyMesh,loading,zone='torso',lowStatus;
    const inspect=$('button[data-part="sculpt"]'),pair=$('#pair');
    inspect.hidden=!config.sculpt;
    async function getStudy(){
      if(study)return;
      const data=$('#sculpt');
      const raw=atob(data.textContent.trim());
      const input=new Uint8Array(raw.length);
      for(let i=0;i<raw.length;i++)input[i]=raw.charCodeAt(i);
      const inflate=new Blob([input]).stream().pipeThrough(new DecompressionStream('deflate'));
      const bytes=await new Response(inflate).arrayBuffer();
      const model=await new Promise((resolve,reject)=>loader.parse(bytes,'',resolve,reject));
      const item=model.scene.children[0];
      if(!item?.isMesh || item.geometry.attributes.position.count!==config.sculpt.vertices ||
         item.morphTargetDictionary?.Smooth!==0)throw Error('Unexpected comparison mesh');
      studyMesh=item;
      studyMesh.material=clay;
      study=model.scene;
      study.visible=false;
      scene.add(study);
      data.remove();
    }
    function surface(percent){
      if(!studyMesh||part!=='sculpt')return;
      const mode=percent===0?'smooth':percent===100?'detail':'blend';
      studyMesh.morphTargetInfluences[0]=1-percent/100;
      $('#strength').value=percent;
      $('#amount').textContent=percent+'%';
      for(const btn of document.querySelectorAll('button[data-mode]'))
        btn.setAttribute('aria-pressed',btn.dataset.mode===mode);
      box.dataset.surface=mode;
      report.textContent='静态对照　·　'+(mode==='smooth'?'同级细分，已去除雕刻位移':
        mode==='detail'?'三级高雕，原始位移':'雕刻位移预览 '+percent+'%')+
        '　·　'+config.sculpt.vertices.toLocaleString()+' 点';
      dirty=true;
    }
    function detail(area){
      if(!study || part!=='sculpt')return;
      zone=area;
      box.dataset.zone=zone;
      for(const btn of document.querySelectorAll('button[data-zone]'))
        btn.setAttribute('aria-pressed',btn.dataset.zone===area);
      rotate(false);
      facing(({torso:22,back:153,leg:22,nail:13,palm:165,all:12})[zone]);
    }
    for(const b of document.querySelectorAll('button[data-mode]'))b.onclick=()=>surface(b.dataset.mode==='detail'?100:0);
    $('#strength').oninput=e=>surface(+e.target.value);
    for(const b of document.querySelectorAll('button[data-zone]'))b.onclick=()=>detail(b.dataset.zone);
    function rotate(on){
      controls.autoRotate=on;
      auto.setAttribute('aria-pressed',on);
      dirty=true;
    }
    function follow(){
      if(!['hand','elbow','cuff'].includes(focus))return;
      const center=focus==='hand'?finger.getWorldPosition(new T.Vector3()):
        hand.getWorldPosition(new T.Vector3()).lerp(elbow.getWorldPosition(new T.Vector3()),focus==='elbow'?1:.19);
      camera.position.add(center.clone().sub(controls.target));
      controls.target.copy(center);
    }
    function facing(angle){
      const a=angle*Math.PI/180;
      let y=.505*stature;
      let extent=1.17*stature,width=.83*stature;
      if(part==='coat'){y=stature-2.3*unit;extent=3.94*unit;width=6.29*unit}
      if(part==='bottom'){y=stature*(['orbit','haori'].includes(config.outfit)?.45:.348);extent=stature*(['orbit','haori'].includes(config.outfit)?.415:.615);width=3.4*unit}
      if(config.outfit==='haori'&&part==='bottom'){y=stature*.409;extent=stature*.504}
      if(part==='hair'){
        y=stature-(['long','pony'].includes(config.hair)?1.66:.51)*unit;
        extent=(['long','pony'].includes(config.hair)?4.2:1.66)*unit;
        width=(['long','pony'].includes(config.hair)?2.72:1.33)*unit;
        if(config.hair==='pony'){extent=4.8*unit;width=3.38*unit}
        if(config.hair==='chignon'){extent=1.96*unit;width=1.66*unit}
      }
      if(focus==='face'){y=stature-.62*unit;extent=1.81*unit;width=1.45*unit}
      if(focus==='hand'){extent=1.31*unit;width=1.18*unit}
      if(focus==='elbow'){extent=2.52*unit;width=2.64*unit}
      if(focus==='cuff'){extent=1.62*unit;width=1.28*unit}
      if(focus==='tips'){
        y=stature-(['long','pony'].includes(config.hair)?2.66:.69)*unit;
        extent=(['long','pony'].includes(config.hair)?2.73:1.57)*unit;
        width=(['long','pony'].includes(config.hair)?2.32:1.43)*unit;
      }
      if(config.chibi){
        width=stature*.91;
        if(focus==='face'){y=config.faceCenter;extent=config.faceScale;width=config.faceScale*.84}
        if(focus==='hand'){extent=unit*.66;width=unit*.61}
      }
      let mark=new T.Vector3(0,y,0);
      if(part==='sculpt'){
        if(zone==='leg'){
          mark.set(0,config.sculpt.knee-.12*unit,0);extent=3.06*unit;width=2.1*unit;
        }else if(zone==='nail'||zone==='palm'){
          mark=finger.getWorldPosition(new T.Vector3());
          const far=hand.getWorldPosition(new T.Vector3());
          if(zone==='nail')mark.addScaledVector(mark.clone().sub(far),.42);
          else mark.addScaledVector(mark.clone().sub(far),.04);
          extent=(zone==='nail'?.73:1.12)*unit;width=extent*.91;
        }else if(zone==='all'){
          mark.y=.478*stature;extent=stature;width=.69*stature;
        }else{
          mark.y=stature-2.36*unit;extent=3.48*unit;width=3.08*unit;
        }
      }
      if(part==='boots'){
        const tall=['haori','orbit'].includes(config.outfit);
        mark.set(0,(tall?.84:.52)*unit,.30*unit);
        extent=(tall?2.28:1.5)*unit;
        width=1.91*unit;
      }
      const dist=Math.max(extent,width/camera.aspect)*.5/Math.tan(camera.fov*Math.PI/360);
      controls.target.copy(mark);
      camera.position.set(dist*Math.sin(a),.019*dist,dist*Math.cos(a)).add(mark);
      follow();
      box.dataset.near=(part!=='all'&&part!=='body')||!!focus;
      controls.update();
      dirty=true;
    }
    async function choose(newPart,look=''){
      const want=newPart==='sculpt';
      if(want&&!study){
        if(!config.sculpt)return;
        inspect.disabled=true;
        inspect.textContent='正在读取高雕…';
        try{
          loading=getStudy();
          await loading;
        }catch(err){
          if(loading!==null){
            report.textContent='无法展开三级对照。可以重试或打开多视角审阅，一级动作仍可用。';
            loading=null;
          }
          return;
        }finally{
          inspect.disabled=false;
          inspect.textContent='人体高雕';
        }
        if(loading===null)return;
      }
      loading=null;
      const boots=newPart==='boots';
      if(part==='boots'&&!boots)endBoots();
      if(boots&&part!=='boots')beginBoots();
      if(footPanel)footPanel.hidden=!boots;
      if(want){setPlay(false);seek(0)}
      if(study)study.visible=want;
      pair.hidden=!want;
      $('#motion').hidden=want||boots;
      for(const b of document.querySelectorAll('button[data-focus]'))
        b.hidden=want||boots||(config.simple&&!['hand','face'].includes(b.dataset.focus))||(!config.painted&&!config.sculpt&&['elbow','cuff','tips'].includes(b.dataset.focus))||(config.painted&&!coatNames.size&&b.dataset.focus==='cuff');
      if(!want){
        delete box.dataset.zone;
        delete box.dataset.surface;
        if(lowStatus)report.textContent=lowStatus;
      }
      part=newPart;
      focus=look;
      rotate(false);
      if(part==='coat')coatOff=false;
      updateMeshes();
      box.dataset.part=part;
      box.dataset.focus=focus;
      for(const b of document.querySelectorAll('button[data-part]'))b.setAttribute('aria-pressed',b.dataset.part===part);
      for(const b of document.querySelectorAll('button[data-focus]'))b.setAttribute('aria-pressed',b.dataset.focus===focus);
      $('#hint').textContent=focus==='hand'?(config.chibi?'镜头跟随右手。检查手掌和袖口，Q 版保持固定手型。':'镜头跟随右手。拖动进度条检查五指、虎口和袖口。'):
        focus==='face'?'切到眨眼，查看眼睑、眼尾和刘海之间的关系。':
        focus==='elbow'?'镜头跟随右肘。对照站立和挥手，检查肘窝内缘、袖山和斜褶。':
        focus==='cuff'?'镜头跟随右腕。观察袖口包边、手腕余量和转动时的堆褶。':
        focus==='tips'?'从背面转到斜侧，检查主发束与细发梢的走势和间距。':hints[part];
      if(want){
        box.dataset.visible=1;
        $('#measure').textContent='与同级光滑底面相比，'+config.sculpt.moved.toLocaleString()+' 个点的位移超过 0.03 毫米。';
        surface(100);
        detail(zone);
      }else facing(focus==='tips'?166:focus==='elbow'?-19:focus==='cuff'?-24:
          part==='boots'?-34:part==='hair'?148:part==='coat'?-24:14);
    }
    function seek(seconds){
      t=seconds;
      action.paused=false;
      mixer.setTime(Math.fround(start+t));
      scrub.value=Math.round(t*config.fps*2)/2;
      $('#frame').textContent=String(+scrub.value+1).padStart(2,'0')+' / '+config.frame_count;
      g.scene.updateMatrixWorld(true);
      follow();
      dirty=true;
    }
    function setPlay(on){
      playing=on;
      play.textContent=on?'暂停动作':'播放挥手';
      play.setAttribute('aria-pressed',on);
    }
    function fit(){
      const w=box.clientWidth,h=box.clientHeight;
      r.setSize(w,h);
      camera.aspect=w/h;
      camera.updateProjectionMatrix();
      facing(Math.atan2(camera.position.x-controls.target.x,camera.position.z-controls.target.z)*180/Math.PI);
    }
    controls.addEventListener('start',()=>rotate(false));
    controls.addEventListener('change',()=>{dirty=true});
    auto.onclick=()=>rotate(!controls.autoRotate);
    for(const btn of document.querySelectorAll('button[data-view]'))btn.onclick=()=>{rotate(false);facing(+btn.dataset.view)};
    for(const btn of document.querySelectorAll('button[data-part]'))btn.onclick=()=>choose(btn.dataset.part);
    for(const btn of document.querySelectorAll('button[data-focus]'))btn.onclick=()=>{
      const mode=btn.dataset.focus;
      if(focus===mode){choose(part);return}
      if(mode==='tips'){choose('hair',mode);return}
      if(mode==='elbow'||mode==='cuff'){
        choose(part==='coat'?'coat':'all',mode);
        return;
      }
      choose(part==='body'?'body':'all',mode);
    };
    scrub.oninput=()=>{setPlay(false);seek(+scrub.value/config.fps)};
    play.onclick=()=>{if(!playing&&t>=duration-1e-6)seek(0);setPlay(!playing)};
    for(const btn of document.querySelectorAll('[data-frame]'))btn.onclick=()=>{
      setPlay(false);seek((+btn.dataset.frame-1)/config.fps);
      if((btn.classList.contains('expression')||btn.dataset.frame==='17.5')&&(focus!=='face'||part!=='all'))choose('all','face');
    };
    $('#reset').onclick=()=>{pbr=neutral=coatOff=false;setPlay(false);if(part==='boots')savedTime=0;seek(0);choose('all')};
    document.addEventListener('keydown',e=>{
      if(part!=='sculpt'&&part!=='boots'&&e.code==='Space'&&!e.repeat&&!e.target.closest('button,input,a')){e.preventDefault();play.click()}
    });
    seek(0);
    fit();
    choose('all');
    new ResizeObserver(fit).observe(box);
    lowStatus=report.textContent=bones.size+' 根骨骼　·　'+new Set(meshes.map(m=>m.name)).size+
      ' 个蒙皮网格　·　'+(config.painted?(config.expressions?'表情与跟随 · GLB':'基础色预览 · GLB'):config.verified?(config.sculpt?'一级动作层 · 人体 '+config.sculpt.low.toLocaleString()+' 点':'中性 GLB 预览'):'检查有缺项，请看报告');
    document.body.classList.add('ready');
    function tick(now){
      const dt=Math.min(.09,(now-last)/1000);
      last=now;
      if(playing)seek((t+dt)%duration);
      controls.update(dt);
      if(dirty){
        rigLights.rotation.y=controls.getAzimuthalAngle();
        r.render(scene,camera);
        box.dataset.blink=eye.morphTargetInfluences[0];
        if(config.expressions)for(const shape of ['Smile','Curious','Focus']){
          box.dataset['morph'+shape]=mouth.morphTargetInfluences[mouth.morphTargetDictionary[shape]];
        }
        box.dataset.hand=hand.matrixWorld.elements.slice(12,15).join(',');
        dirty=false;
      }
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  },fail);
}
try{init(Atelier3D)}catch(error){fail(error)}
