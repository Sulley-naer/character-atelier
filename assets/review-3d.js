    // Installed only on current rooms, after the verified rig has loaded.
    window.connectReview(({root,q,ready,button,press,locate,label,scale,reference,refs,download,clearPin,say,info,tab})=>{
      document.title=config.name+' · 角色审阅室';
      const modes={},angles=[],wire=clay.clone(),mouse=controls.mouseButtons.LEFT;
      wire.wireframe=true;wire.color.set(0xe0dcd9);
      const baseInfo=info.textContent;
      let fitDistance=controls.getDistance(),custom='',lastView='全身视图';
      controls.enablePan=true;
      function stop(){rotate(false);setPlay(false)}
      function apply(value){
        neutral=value==='clay';pbr=value==='glb';scene.overrideMaterial=value==='wire'?wire:null;
        updateMeshes();sync()
      }
      function look(){return scene.overrideMaterial?'wire':box.dataset.tone}
      function sync(){
        const mode=look();
        for(const [k,b] of Object.entries(modes))press(b,mode===k);
        for(const [angle,b] of angles){
          const delta=Math.abs(controls.getAzimuthalAngle()*180/Math.PI-angle)%360;
          press(b,!controls.autoRotate&&Math.min(delta,360-delta)<1);
        }
        press(spin,controls.autoRotate);
        scale(fitDistance/controls.getDistance());
        info.textContent=mode==='wire'?'显示当前预览网格的三角面。':mode==='clay'?'中性白模 · 检查轮廓和体块。':mode==='glb'?'GLB 原色 · 交换文件的材质。':baseInfo;
        const name=focus?q('[data-focus="'+focus+'"]')?.textContent:part==='all'?'全身视图':q('[data-part="'+part+'"]')?.textContent;
        lastView=label.textContent=custom||name||'全身视图'
      }
      for(const [k,text,ico] of [['painted','配色预览','paint'],['clay','白模','clay'],['wire','网格','wire']]){
        if(k==='painted'&&!config.painted)continue;
        const b=button(q('#modes'),text,()=>apply(k),ico);
        b.id={painted:'paint',clay:'white',wire:'wire'}[k];modes[k]=b
      }
      original.onclick=()=>apply(pbr?'painted':'glb');
      original.id='raw';
      for(const [angle,text,ico,ref] of [[0,'正面','front','front'],[45,'斜前','clay'],[90,'侧面','side','side'],[180,'背面','back','back']]){
        angles.push([angle,button(q('.rail'),text,()=>{
          rotate(false);custom='';facing(angle);fitDistance=controls.getDistance();
          if(ref&&(refs[ref]||!refs.sheet))reference(ref);sync()
        },ico)])
      }
      const spin=button(q('.rail'),'转台',()=>{auto.click();sync()},'spin');
      const zoom=f=>{
        const distance=controls.getDistance()/f;
        camera.position.sub(controls.target).setLength(Math.max(controls.minDistance,Math.min(controls.maxDistance,distance))).add(controls.target);
        controls.update();dirty=true;sync()
      };
      function focusAt(name,height,extent,angle){
        choose('all');custom=name;
        const d=Math.max(extent,extent/camera.aspect)*stature*.5/Math.tan(camera.fov*Math.PI/360);
        controls.target.set(0,height*stature,0);
        camera.position.set(d*Math.sin(angle),height*stature,d*Math.cos(angle));
        controls.update();dirty=true;fitDistance=controls.getDistance();sync()
      }
      function feature(f){
        const control=q('[data-focus="'+f+'"]');
        if(control&&!control.hidden)locate(f==='face'?'脸部':control.textContent,()=>control.click())
      }
      feature('face');
      locate('肩部',()=>focusAt('肩部',config.chibi?.57:.78,.43,0));
      feature('hand');locate('腰部',()=>focusAt('腰部',config.chibi?.36:.56,.37,0));
      locate('背部',()=>focusAt('背部',.59,.62,Math.PI));locate('足部',()=>focusAt('足部',.1,.30,.22));
      const hair=meshes.filter(m=>m.layer==='hair');
      if(hair.length){
        const hide=button(q('#parts'),'隐藏头发',()=>{
          if(part!=='all')choose('all');
          hairOff=!hairOff;updateMeshes();press(hide,hairOff);hide.textContent=hairOff?'恢复头发':'隐藏头发'
        });
        hide.id='hide-hair'
      }
      function restoreHair(v){if(!!v!==hairOff)q('#hide-hair')?.click()}
      const reset=()=>{restoreHair(false);custom='';scene.overrideMaterial=null;q('#reset').click();facing(0);fitDistance=controls.getDistance();sync()};
      controls.addEventListener('start',clearPin);
      controls.addEventListener('change',()=>{scale(fitDistance/controls.getDistance());if(!controls.autoRotate)sync()});
      new MutationObserver(()=>{custom='';fitDistance=controls.getDistance();sync()}).observe(box,{attributes:true,attributeFilter:['data-part','data-focus']});
      q('#more-tab').addEventListener('click',()=>{custom='';sync()});
      q('#more-tab').addEventListener('input',clearPin);
      function shot(){
        const c=document.createElement('canvas');c.width=r.domElement.width;c.height=r.domElement.height;
        const ctx=c.getContext('2d');ctx.fillStyle='#32323a';ctx.fillRect(0,0,c.width,c.height);
        r.render(scene,camera);ctx.drawImage(r.domElement,0,0);
        c.toBlob(blob=>{if(!blob){say('未能截图');return}
          const u=URL.createObjectURL(blob);download(u,'atelier-'+lastView+'.png');setTimeout(()=>URL.revokeObjectURL(u),10000)
        })
      }
      ready({stop,reset,zoom,shot,pan:on=>{controls.mouseButtons.LEFT=on?controls.mouseButtons.RIGHT:mouse;r.domElement.style.cursor=on?'move':'grab'},
        snapshot:()=>({part,focus,view:lastView,t,mode:look(),coatOff,hairOff,position:camera.position.toArray(),target:controls.target.toArray(),zone,strength:+q('#strength').value,
          step:footMode,flex:+(q('#flex')?.value||0)}),
        restore:async s=>{
          stop();restoreHair(s.hairOff);coatOff=!!s.coatOff;
          await choose(s.part,s.focus);if(part!==s.part)throw Error();
          if(part==='sculpt'){detail(s.zone);surface(s.strength)}
          else if(part==='boots'){footMode=s.step;q('#flex').value=s.flex;bootPose()}
          else seek(s.t);
          apply(s.mode);
          const damping=controls.enableDamping;controls.enableDamping=false;controls.update();
          camera.position.fromArray(s.position);controls.target.fromArray(s.target);controls.update();controls.enableDamping=damping;
          dirty=true;custom=s.view;sync()
        }
      });
      facing(0);fitDistance=controls.getDistance();sync()
    });
