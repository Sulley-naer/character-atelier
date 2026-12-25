(()=>{
'use strict';
const root=document.querySelector('#room'), q=s=>root.querySelector(s), cfg=JSON.parse(document.querySelector('#review-settings').textContent);
const screen=q('#surface'), stage=q('#workbench'), label=q('.r-label b'), notice=q('#r-notice');
const title=cfg.name||'角色审阅室', key='atelier.review.1:'+cfg.revision+':'+(cfg.model?'3d':'2d');
const svg={
 help:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M9 9a3 3 0 1 1 4 3q-1 .5-1 2 M12 17h.1',
 shot:'M3 7h4l2-3h6l2 3h4v13H3z M16 13a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
 pin:'M12 22S4 14 4 9a8 8 0 1 1 16 0c0 5-8 13-8 13z M15 9a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
 layers:'M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5',
 book:'M12 6Q8 3 2 5v15q6-2 10 1 4-3 10-1V5q-6-2-10 1v15',
 panel:'M3 4h18v16H3z M14 4v16',reset:'M3 4v6h6 M3 10a9 9 0 1 1 2 8',
 minus:'M5 12h14',plus:'M5 12h14 M12 5v14',full:'M3 9V3h6 M15 3h6v6 M21 15v6h-6 M9 21H3v-6',
 hand:'M7 12V5a1.5 1.5 0 0 1 3 0v6-8a1.5 1.5 0 0 1 3 0v8-7a1.5 1.5 0 0 1 3 0v8-5a1.5 1.5 0 0 1 3 0v8q-1 7-7 7-4 0-6-4l-4-6q1-3 5 1',
 expand:'M14 3h7v7 M21 3l-8 8 M10 21H3v-7 M3 21l8-8',image:'M3 3h18v18H3z M3 19l7-8 4 4 3-3 4 4 M15 7h1',
 x:'M5 5l14 14 M5 19L19 5', clay:'M12 2l9 5v10l-9 5-9-5V7z M3 7l9 5 9-5 M12 12v10',
 paint:'M12 2a10 10 0 1 0 0 20c4 0-2-6 4-6 9 0 7-14-4-14z M7 9h.5 M11 6h.5 M16 8h.5 M6 14h.5',
 wire:'M3 3h18v18H3z M3 3l18 18 M21 3L3 21 M12 3v18',
 front:'M3 3h18v18H3z M7 11h1 M16 11h1 M9 15q3 3 6 0',
 side:'M9 21v-4l-4-1 1-4H3l3-5a8 8 0 1 1 11 9v5',
 back:'M8 21v-4a8 8 0 1 1 8 0v4 M7 21h10',
 spin:'M6 9C-5 14 7 21 17 17q9-4 1-8 M13 15l4 2-2 4 M12 2v11'
};
function icon(btn,k){if(!k)return;btn.insertAdjacentHTML('afterbegin','<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+svg[k]+'"/></svg>')}
function button(parent,text,fn,k){
 const b=document.createElement('button');b.textContent=text;b.onclick=fn;icon(b,k);parent.append(b);return b
}
const press=(b,v)=>b.setAttribute('aria-pressed',String(!!v));
for(const b of root.querySelectorAll('[data-icon]')){
 icon(b,b.dataset.icon);if(b.title)b.setAttribute('aria-label',b.title);
}
for(let i=0;i<14;i++)q('.brand svg').insertAdjacentHTML('beforeend','<ellipse cx="20" cy="9" rx="2.55" ry="8.7" transform="rotate('+i*360/14+' 20 20)"/>');
q('.brand strong').textContent=title;q('.brand strong').title=title;
q('.r-label small').textContent=(cfg.model?'MODEL':'RENDER')+'  /  '+cfg.revision.slice(0,6).toUpperCase();
const small=matchMedia('(max-width:740px)');root.classList.toggle('compact',small.matches);
small.addEventListener('change',e=>root.classList.toggle('compact',e.matches));
const closeSide=()=>root.classList.add('compact');
function tab(id){
 root.classList.remove('compact');
 root.querySelectorAll('[data-tab]').forEach(b=>{press(b,b.dataset.tab===id);q('#'+b.dataset.tab+'-tab').hidden=b.dataset.tab!==id});
}
q('#r-close').onclick=closeSide;
q('#r-aside').onclick=()=>root.classList.toggle('compact');
root.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>tab(b.dataset.tab));
for(const dialog of ['#r-tips','#r-light'])q(dialog+' button').onclick=()=>q(dialog).close();
q('textarea').addEventListener('keydown',e=>e.stopPropagation());
q('#r-help').onclick=()=>q('#r-tips').showModal();
q('#r-full').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await root.requestFullscreen()}catch{say('浏览器不允许全屏')}};
let timer;
function say(msg,stay=false){clearTimeout(timer);notice.textContent=msg;notice.hidden=!msg;if(!stay)timer=setTimeout(()=>notice.hidden=true,2800)}
function download(url,name){const a=document.createElement('a');a.href=url;a.download=name;a.click()}
const refs=cfg.refs,angles={front:'正面',side:'侧面',back:'背面'},rtabs={},img=q('.art img');
let role;
function reference(next){
 role=next;
 const src=refs[role];img.hidden=q('#r-expand').hidden=!src;
 q('.missing').hidden=!!src;
 if(src)img.src=src;else img.removeAttribute('src');
 for(const [id,b] of Object.entries(rtabs))press(b,role===id);
}
for(const [id,t] of Object.entries({...angles,...(refs.sheet?{sheet:'合图'}:{})}))
 rtabs[id]=button(q('.sides'),t,()=>reference(id));
reference(Object.keys(rtabs).find(k=>refs[k])||'front');
img.onerror=()=>{delete refs[role];reference(role);say('原画无法解码，请重新选择')};
img.onclick=q('#r-expand').onclick=()=>{q('#r-light span').hidden=true;q('#r-light img').src=img.src;q('#r-light img').alt=img.alt;q('#r-light').showModal()};
q('#r-light img').onclick=()=>q('#r-light').close();
q('#r-import').onclick=()=>q('#r-file').click();
q('#r-file').onchange=e=>{
 const f=e.target.files[0];if(!f)return;
 if(!['image/jpeg','image/png','image/webp'].includes(f.type)){say('请选 PNG、JPEG 或 WebP');return}
 refs[role]=URL.createObjectURL(f);reference(role);e.target.value='';
};
const pin=q('#r-pin'),dot=q('#r-dot'),dialog=q('#r-notes'),input=q('textarea');
let api,mark=false,pending,editing=-1,items=[];
const mobile=()=>matchMedia('(max-width:740px)').matches;
function storageError(){q('#store-state').textContent='浏览器存储不可用，关闭前请导出本页清单。'}
try{
 const saved=JSON.parse(localStorage.getItem(key)||'[]');
 if(Array.isArray(saved))items=saved.filter(x=>x&&typeof x.note==='string'&&Number.isFinite(x.x)&&Number.isFinite(x.y)&&x.state);
}catch{storageError()}
function save(){try{localStorage.setItem(key,JSON.stringify(items))}catch{storageError()}list()}
function markMode(on){
 mark=on;press(pin,on);root.classList.toggle('marking',on);dot.hidden=true;
 if(on){if(mobile())closeSide();api.stop();say('点选需要修改的位置 · Esc 取消',true)}else say('')
}
function openNote(item,i){
 pending=item;editing=i;input.value=item.note||'';q('#r-delete').hidden=i<0;dialog.showModal();input.focus();
}
function point(entry,i){
 dot.hidden=false;dot.style.left=entry.x*100+'%';dot.style.top=entry.y*100+'%';
 dot.textContent=i+1;dot.onclick=()=>openNote(entry,i);
}
function list(){
 const el=q('.r-list');el.replaceChildren();q('.r-tabs output').textContent=items.length;
 q('#r-copy').disabled=q('#r-export').disabled=!items.length;
 if(!items.length)el.textContent='暂无问题。点击右上角「标记问题」后点选画面。';
 items.forEach((item,i)=>button(el,(i+1)+'  '+item.view+'\n'+item.note,async()=>{
   if(!api)return;
   try{markMode(false);if(mobile())closeSide();await api.restore(item.state);reference(item.role);point(item,i);say('点击画面编号可编辑标记')}
   catch{say('无法恢复这条标记的视角')}
 }));
}
pin.onclick=()=>{if(api)markMode(!mark)};
screen.addEventListener('click',e=>{
 if(!mark)return;
 const r=stage.getBoundingClientRect();markMode(false);
 openNote({x:(e.clientX-r.left)/r.width,y:(e.clientY-r.top)/r.height,role,view:label.textContent,state:api.snapshot()},-1)
});
function clearPin(){dot.hidden=true}
screen.addEventListener('pointerdown',clearPin);screen.addEventListener('wheel',clearPin);
root.addEventListener('click',e=>{
 if(e.target.closest('.dock,.rail,.locate,#modes,#more-tab'))clearPin()
},true);
q('#r-cancel').onclick=()=>dialog.close();
q('#r-save').onclick=()=>{
 const note=input.value.trim();if(!note){input.focus();return}
 pending.note=note;const i=editing<0?items.length:editing;items[i]=pending;
 dialog.close();save();tab('issues');point(pending,i)
};
q('#r-delete').onclick=()=>{items.splice(editing,1);dialog.close();clearPin();save()};
q('#r-copy').onclick=async()=>{
 const value=title+' / '+cfg.revision.slice(0,8)+'\n'+items.map((x,i)=>(i+1)+' '+x.view+' ('+Math.round(x.x*100)+'%, '+Math.round(x.y*100)+'%) '+x.note).join('\n');
 try{await navigator.clipboard.writeText(value);say('问题清单已复制')}catch{window.prompt('请复制问题清单',value)}
};
q('#r-export').onclick=()=>{
 const url=URL.createObjectURL(new Blob([JSON.stringify({title,revision:cfg.revision,items},null,2)],{type:'application/json'}));
 download(url,'review-'+cfg.revision.slice(0,8)+'.json');setTimeout(()=>URL.revokeObjectURL(url),10000)
};
list();
const scale=v=>q('#r-scale').textContent=Math.round(100*v)+'%';
let pan=false;
document.addEventListener('keydown',e=>{
 if(!api||root.querySelector('dialog[open]')||e.target.closest('input,textarea,select')||root.getBoundingClientRect().bottom<100)return;
 if(e.key==='Escape')markMode(false);
 if(!e.ctrlKey&&!e.metaKey&&e.key.toLowerCase()==='r')q('#r-reset').click();
});
function ready(driver){
 api=driver;
 q('#r-reset').onclick=()=>{markMode(false);api.reset();if(pan)q('#r-pan').click()};
 q('#r-out').onclick=()=>api.zoom(1/1.2);q('#r-in').onclick=()=>api.zoom(1.2);
 q('#r-pan').onclick=()=>{pan=!pan;press(q('#r-pan'),pan);api.pan(pan)};
 q('#r-shot').onclick=()=>api.shot();
 screen.ondblclick=()=>{if(!mark&&!dialog.open)api.zoom(1.5)};
 say('');
}
function locate(text,fn){
 return button(q('.locate>div'),text,()=>{if(mobile())closeSide();fn()})
}
const info=q('.r-info span'),help=q('#r-helptext');
if(cfg.model){
 document.body.classList.add('live-room');
 const panel=document.querySelector('main section');
 screen.append(document.querySelector('#stage'));q('#more-tab').append(panel);
 q('#r-layers').hidden=q('[data-tab=more]').hidden=false;
 q('#r-layers').onclick=()=>tab('more');
 q('#r-report').onclick=()=>panel.querySelector('nav a').click();
 q('#r-report').title=panel.querySelector('nav a').textContent;
 say('正在载入角色…',true);
 new MutationObserver(()=>{if(!api)say(q('#status').textContent,true)}).observe(q('#status'),{childList:true,subtree:true});
 info.textContent=cfg.painted?'配色为预览效果，最终材质请对照渲染图。':'白模预览，造型以本版检查记录为准。';
 q('.r-info div').textContent='拖动旋转 · 滚轮缩放 · 右键平移';
 help.textContent='拖动旋转，滚轮或双指缩放，右键拖动平移。工具面板可检查部件与动作。网格显示浏览器使用的三角面。';
 window.connectReview=fn=>fn({root,q,ready,button,press,locate,label,scale,reference,refs,download,clearPin,say,info,tab});
 return
}
document.body.prepend(root);
const report=document.querySelector('main');
if(!report){q('#r-report').hidden=true;document.title=title+' · 角色审阅室'}
q('#r-report').onclick=async()=>{if(document.fullscreenElement)await document.exitFullscreen();report.scrollIntoView()};
q('#r-shot').title='查看并另存渲染图';q('#r-shot').setAttribute('aria-label',q('#r-shot').title);q('#r-shot span').textContent='存图';
const picture=document.createElement('img');picture.id='still-img';picture.draggable=false;screen.append(picture);
const modes={},groupNames={colour:'配色预览',white:'白模',final:'最终版本'};
let group=cfg.groups.final?'final':cfg.groups.colour?'colour':'white',view='front',z=1,x=0,y=0,start;
function transform(){picture.style.transform='translate('+x+'px,'+y+'px) scale('+z+')';scale(z)}
function reset(){x=y=0;z=1;transform()}
function show(v){
 const views=cfg.groups[group];
 view=Object.hasOwn(views,v)?v:Object.keys(views)[0];picture.src=views[view];picture.alt=title+' · '+cfg.labels[view];
 label.textContent=cfg.labels[view];reset();
 for(const [k,b] of Object.entries(modes))press(b,k===group);
 if(angles[view]&&(refs[view]||!refs.sheet))reference(view);
 const rail=q('.rail'),quick=q('.locate>div');rail.replaceChildren();quick.replaceChildren();
 for(const [id,caption,ico] of [['front','正面','front'],[views.quarter?'quarter':'hero','斜前','clay'],['side','侧面','side'],['back','背面','back']]){
  if(views[id])press(button(rail,caption,()=>show(id),ico),view===id)
 }
 rail.hidden=!rail.children.length;
 const choices=[...new Set(['face','profile','hand','cuff','hair','blink','wave',...Object.keys(views)])];
 for(const id of choices.filter(k=>views[k]&&!['front','quarter','side','back',views.quarter?'quarter':'hero'].includes(k)).slice(0,report?5:Infinity))
  locate(cfg.labels[id],()=>show(id));
 if(report)locate('全部视图',q('#r-report').onclick);
 q('.locate').hidden=!quick.children.length;
 info.textContent=groupNames[group]+' · 静态渲染图'+(report?'，详见检查记录。':'，仅供对照。')
}
for(const k of ['colour','white','final'])if(cfg.groups[k])modes[k]=button(q('#modes'),groupNames[k],()=>{group=k;show(view)},k==='white'?'clay':'paint');
if(cfg.viewer){
 const a=document.createElement('a');a.className='r-button';a.href=cfg.viewer;a.textContent='3D 转台 ↗';q('#modes').append(a)
}
const zoom=f=>{z=Math.min(6,Math.max(.5,z*f));transform()};
picture.addEventListener('wheel',e=>{if(root.getBoundingClientRect().bottom<innerHeight*.55||(report&&!e.ctrlKey&&!pan&&z<=1&&e.deltaY>0))return;e.preventDefault();zoom(e.deltaY>0?.9:1.1)},{passive:false});
picture.onpointerdown=e=>{if(!pan&&e.button!==2&&z<=1)return;picture.setPointerCapture(e.pointerId);start=[e.clientX-x,e.clientY-y]};
picture.onpointermove=e=>{if(start&&picture.hasPointerCapture(e.pointerId)){x=e.clientX-start[0];y=e.clientY-start[1];transform()}};
picture.oncontextmenu=e=>e.preventDefault();
picture.onerror=()=>say('图片未载入，请核对工程路径或打开检查记录',true);
picture.onload=()=>say('');
q('.r-info div').textContent='滚轮缩放 · 拖动平移'+(report?' · 下方查看检查记录':'');
help.textContent='这里展示本版渲染图。选择视角或部位切换图片，点击存图后右键或长按另存。若本版带有模型，可点 3D 转台。';
show(view);
ready({zoom,stop(){},reset:()=>show('front'),pan:on=>picture.style.cursor=on?'move':'grab',
 shot:()=>{q('#r-light img').src=picture.src;q('#r-light img').alt=picture.alt;q('#r-light span').hidden=false;q('#r-light').showModal()},snapshot:()=>({group,view,z,x,y}),
 restore:s=>{if(!Object.hasOwn(cfg.groups,s.group))throw Error();group=s.group;show(s.view);x=+s.x;y=+s.y;z=+s.z;transform()}
});
})();
