'use strict';
const $=q=>document.querySelector(q);
const config=JSON.parse($('#config').textContent);
const box=$('#stage'), scrub=$('#scrub'), report=$('#status');
const play=$('#play'), auto=$('#auto');
const stature=config.height, unit=stature/config.heads;
const hairNames={swept:'偏分短发',bob:'齐颈短发',long:'长发'};
const outfitNames={orbit:'星轨裙',courier:'邮差制服',trousers:'翻领外套与长裤'};
document.title=$('#title').textContent=config.name;
document.title+=' · Character Atelier 白模';
$('#details').textContent=+(stature*100).toFixed(2)+' cm　·　'+config.heads+' 头身　·　'+
  hairNames[config.hair]+' / '+outfitNames[config.outfit];
const hints={
  all:'先看全身的比例和轮廓，再切到基础层比较肩胯与衣物松量。',
  body:'隐藏外衣和头发。转到背面看肩胛，播放挥手看肩肘、腕部和指根。',
  coat:'显示前后片、内襟、两袖与袖口。切到挥手，观察袖山和腋下的接缝。',
  bottom:config.outfit==='orbit'?'转动查看前后落差、褶深和独立下摆层。':'从腰口、裆缝看到裤脚。留意膝部褶皱和两侧的差异。',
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
    const bones=new Set(),meshes=[];
    let eye,hand,finger,playing=false,t=0,last=0,part='all',focus='',dirty=true;
    // Read the original node name. Three.js sanitizes punctuation and may
    // split the two material regions of SM_Body under a common parent.
    g.scene.traverse(o=>{
      if(o.isBone){
        const key=o.name.replaceAll('.','');
        if(key==='handR')hand=o;
        if(key==='middle_01R')finger=o;
      }
      if(!o.isSkinnedMesh)return;
      o.skeleton.bones.forEach(b=>bones.add(b));
      let node=o;
      while(node.parent && !node.userData.name)node=node.parent;
      const name=node.userData.name||o.name;
      const family=name.split('.')[0].replace(/^SM_/,'');
      let layer='';
      if(['Body','Face','Shoe','Sole','Heel','Brow','Ear','Helix','InnerEar','Eye','Iris','Lid','Lip',
          'Mouth','Nose','Lash','Pupil','White','Waterline','BeautySpot','Freckle','Blush','Glint',
          'Halo','Fleck0','Fleck1','Fleck2'].includes(family)||/^SM_Wing\.[LR]$/.test(name))layer='body';
      if(['Crown','BackLock','CrownLayer','Feather','FringeTip','Sweep','Fringe','Temple','TempleFlare',
          'Veil','Whorl','Sideburn','FrontTress','Tendril'].includes(family))layer='hair';
      if(['Front','Back','Underlap','Sleeve','Cuff'].includes(family))layer='coat';
      if(['Trousers','Skirt','Underhem','HemBinding0','HemBinding1'].includes(family))layer='bottom';
      if(family==='Eye'&&o.morphTargetInfluences)eye=o;
      o.material=clay;
      o.frustumCulled=false;
      meshes.push({o,name,layer});
    });
    if(!hand || !finger || !eye || !meshes.length){fail(new Error('Unsupported rig'));return}
    function rotate(on){
      controls.autoRotate=on;
      auto.setAttribute('aria-pressed',on);
      dirty=true;
    }
    function follow(){
      if(focus!=='hand')return;
      const center=finger.getWorldPosition(new T.Vector3());
      camera.position.add(center.clone().sub(controls.target));
      controls.target.copy(center);
    }
    function facing(angle){
      const a=angle*Math.PI/180;
      let y=.505*stature;
      let extent=1.17*stature,width=.83*stature;
      if(part==='coat'){y=stature-2.3*unit;extent=3.94*unit;width=6.29*unit}
      if(part==='bottom'){y=stature*(config.outfit==='orbit'?.45:.348);extent=stature*(config.outfit==='orbit'?.415:.615);width=3.4*unit}
      if(part==='hair'){
        y=stature-(config.hair==='long'?1.66:.51)*unit;
        extent=(config.hair==='long'?4.2:1.66)*unit;
        width=(config.hair==='long'?2.72:1.33)*unit;
      }
      if(focus==='face'){y=stature-.62*unit;extent=1.81*unit;width=1.45*unit}
      if(focus==='hand'){extent=1.31*unit;width=1.18*unit}
      const dist=Math.max(extent,width/camera.aspect)*.5/Math.tan(camera.fov*Math.PI/360);
      controls.target.set(0,y,0);
      camera.position.set(dist*Math.sin(a),y+.019*dist,dist*Math.cos(a));
      follow();
      box.dataset.near=(part!=='all'&&part!=='body')||!!focus;
      controls.update();
      dirty=true;
    }
    function choose(newPart,look=''){
      part=newPart;
      focus=look;
      rotate(false);
      for(const {o,layer} of meshes)o.visible=part==='all'||layer===part;
      box.dataset.part=part;
      box.dataset.focus=focus;
      box.dataset.visible=new Set(meshes.filter(m=>m.o.visible).map(m=>m.name)).size;
      for(const b of document.querySelectorAll('[data-part]'))b.setAttribute('aria-pressed',b.dataset.part===part);
      for(const b of document.querySelectorAll('button[data-focus]'))b.setAttribute('aria-pressed',b.dataset.focus===focus);
      $('#hint').textContent=focus==='hand'?'镜头跟随右手。拖动进度条检查五指、虎口和袖口。':
        focus==='face'?'切到眨眼，查看眼睑、眼尾和刘海之间的关系。':hints[part];
      facing(part==='hair'?148:part==='coat'?-24:14);
    }
    function seek(seconds){
      t=seconds;
      action.paused=false;
      mixer.setTime(Math.fround(start+t));
      scrub.value=Math.round(t*config.fps);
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
      choose(part==='body'?'body':'all',focus===mode?'':mode);
    };
    scrub.oninput=()=>{setPlay(false);seek(+scrub.value/config.fps)};
    play.onclick=()=>{if(!playing&&t>=duration-1e-6)seek(0);setPlay(!playing)};
    for(const btn of document.querySelectorAll('[data-frame]'))btn.onclick=()=>{
      setPlay(false);seek((+btn.dataset.frame-1)/config.fps);
    };
    $('#reset').onclick=()=>{setPlay(false);seek(0);choose('all')};
    document.addEventListener('keydown',e=>{
      if(e.code==='Space'&&!e.repeat&&!e.target.closest('button,input,a')){e.preventDefault();play.click()}
    });
    seek(0);
    fit();
    choose('all');
    new ResizeObserver(fit).observe(box);
    report.textContent=bones.size+' 根骨骼　·　'+new Set(meshes.map(m=>m.name)).size+
      ' 个蒙皮网格　·　'+(config.verified?'中性 GLB 预览':'检查有缺项，请看报告');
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
        box.dataset.hand=hand.matrixWorld.elements.slice(12,15).join(',');
        dirty=false;
      }
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  },fail);
}
try{init(Atelier3D)}catch(error){fail(error)}
