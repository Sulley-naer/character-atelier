    // Controls only affect the loaded GLB. The animation resumes on seek.
    const eyeLayers=meshes.filter(m=>config.gaze.includes(m.name));
    const lookX=$('#lookX'),lookZ=$('#lookZ'),gazePanel=$('#gazePanel');
    const directions={LookLeft:[1,0],LookRight:[-1,0],LookUp:[0,1],LookDown:[0,-1],
      LookLU:[1,1],LookLD:[1,-1],LookRU:[-1,1],LookRD:[-1,-1]};
    const channels=[...Object.keys(directions),'LookArcX','LookArcZ'];
    if(new Set(eyeLayers.map(m=>m.name)).size!==config.gaze.length ||
       eyeLayers.some(({o})=>channels.some(k=>!Number.isInteger(o.morphTargetDictionary?.[k])))){
      fail(new Error('Missing eye layers'));return;
    }
    const savedEyes=new Map();
    let returnTime=null;
    function restoreLook(){
      for(const [obj,old] of savedEyes)for(const [k,v] of old)obj.morphTargetInfluences[k]=v;
      savedEyes.clear();
      returnTime=null;
      delete box.dataset.manualLook;
    }
    function gazeReadout(){
      const {morphTargetDictionary:map,morphTargetInfluences:values}=eyeLayers[0].o;
      let x=0,z=0;
      for(const [k,[i,j]] of Object.entries(directions)){x+=i*values[map[k]];z+=j*values[map[k]]}
      for(const [input,val,out,positive,negative] of [[lookX,x,$('#lookXValue'),'左','右'],[lookZ,z,$('#lookZValue'),'上','下']]){
        const percent=Math.round(100*val);
        input.value=percent;
        out.textContent=percent===0?'居中':(percent>0?positive:negative)+' '+Math.abs(percent)+'%';
      }
      box.dataset.gaze=[lookX.value,lookZ.value].join(',');
    }
    function setLook(){
      const x=+lookX.value/100,z=+lookZ.value/100;
      const arc=a=>.5*Math.min(Math.abs(a),1-Math.abs(a));
      const w={LookArcX:arc(x),LookArcZ:arc(z)};
      for(const [key,[i,j]] of Object.entries(directions))
        w[key]=Math.max(0,i&&j?Math.min(i*x,j*z):i*x+j*z-Math.abs(i?z:x));
      setPlay(false);
      // Inspect a manual look on open eyes. Restore the original blink
      // on reset or play and leave explicit timeline seeking untouched.
      if(!savedEyes.size){
        const originalTime=t;
        if(eye.morphTargetInfluences[eye.morphTargetDictionary.Blink]>.0001)seek(0);
        returnTime=originalTime;
      }
      if(part!=='all'||focus!=='face')choose('all','face');
      for(const {o} of eyeLayers){
        const map=o.morphTargetDictionary,values=o.morphTargetInfluences;
        if(!savedEyes.has(o))savedEyes.set(o,channels.map(k=>[map[k],values[map[k]]]));
        for(const k of channels)values[map[k]]=w[k];
      }
      box.dataset.manualLook='true';gazeReadout();dirty=true;
    }
    lookX.oninput=lookZ.oninput=setLook;
    $('#lookRight').onclick=()=>{setPlay(false);seek(5/config.fps);choose('all','face')};
    $('#lookLeft').onclick=()=>{setPlay(false);seek(30/config.fps);choose('all','face')};
    $('#lookReset').onclick=()=>{setPlay(false);seek(returnTime??t)};
