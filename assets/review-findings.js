// Keep the signed-off room template and the user's editable marks independent.
(()=>{
'use strict';
const root=document.querySelector('#room'),q=s=>root.querySelector(s);
const cfg=JSON.parse(document.querySelector('#review-settings').textContent),doc=cfg.review;
const stages={form:'白模',sculpt:'形体精修',topology:'拓扑',surface:'材质',rig:'绑定',final:'终验'};
const results={met:'已达到',gap:'有差距',unknown:'缺证据'};
const panel=document.createElement('section'),marks=q('.r-list'),goals=Object.values(doc.goals);
panel.className='agent-items';
q('#issues-tab').prepend(panel);
function add(parent,tag,text){
 const el=document.createElement(tag);el.textContent=text;parent.append(el);return el
}
add(document.head,'style',`
 #room .agent-items{overflow-wrap:anywhere;line-height:1.6}
 #room .agent-items details{background:var(--soft);padding:11px 13px;border-radius:10px;margin:9px 0}
 #room .agent-items summary{cursor:pointer;font-size:13px}
 #room .agent-items summary::marker,#room .agent-items a,#room .agent-items b{color:var(--accent)}
 #room .agent-items summary span{display:block;margin-top:4px;color:#f5f5f6}
 #room .agent-items a{font-size:12px;display:inline-block;margin:0 12px 5px 0}
 #room .agent-items h3{font-size:14px;margin:0 0 6px}
 #room .agent-items h3:last-child{margin:20px 0 12px;padding-top:16px;border-top:1px solid var(--line)}
`);
add(panel,'h3','Agent 复盘 · '+doc.items.length+' 项优化');
const link=add(panel,'a','打开版本与原画对照 ↗');
link.href=cfg.comparison;link.target='_blank';link.rel='noopener';
const file=add(panel,'a','保存清单 ↓');file.href='issues.json';file.download='issues.json';
const progress=add(panel,'details','');
add(progress,'summary','初始目标已达到 '+goals.filter(g=>g.result==='met').length+' / '+goals.length+' 项');
add(progress,'p','用途 · '+doc.purpose);
for(const g of goals){
 add(progress,'b',results[g.result]+' · '+g.target);
 add(progress,'p',g.evidence)
}
for(const v of ['front','side','back'])add(progress,'p',cfg.labels[v]+' · '+doc.before[v]);
for(const [v,observation] of Object.entries(doc.screen_notes||{}))add(progress,'p',cfg.labels[v]+' · '+observation);
if(doc.last.part){
 add(progress,'b','上轮修改 · '+doc.last.part);
 add(progress,'p',doc.last.action+'。'+doc.last.protect);
 if(doc.last.check)add(progress,'p','复测 · '+doc.last.check)
}
add(panel,'p',doc.delta);
doc.items.forEach((row,i)=>{
 const card=add(panel,'details','');
 const head=add(card,'summary',(i+1)+' · '+row.part+' · '+cfg.labels[row.view]);
 add(head,'b',row.scope==='now'?' · 可执行':' · 后续');
 add(head,'span',row.issue);
 add(card,'p','目标 · '+doc.goals[row.goal].target);
 add(card,'p','修改 · '+row.action);
 add(card,'p','保护 · '+row.protect);
 add(card,'p','复测 · '+row.check);
 add(card,'p',stages[row.stage]+' / '+row.guide+' · '+row.basis+(row.visible?' · '+row.visible:''));
 card.addEventListener('toggle',()=>{
  if(!card.open)return;
  const index=['front','side','back'].indexOf(row.view);
  if(index>=0)root.querySelectorAll('.rail button')[index].click();
  else [...root.querySelectorAll('.locate button')].find(b=>b.textContent===cfg.labels[row.view])?.click()
 })
});
add(panel,'h3','我的标记');
function count(){
 const n=marks.querySelectorAll('button').length;
 q('.r-tabs output').textContent=doc.items.length+(n?'+'+n:'');
 if(!n)marks.textContent='点击「标记问题」可另存个人反馈。'
}
const observer=new MutationObserver(()=>{observer.disconnect();count();observer.observe(marks,{childList:true})});
count();observer.observe(marks,{childList:true});
if(!matchMedia('(max-width:740px)').matches)q('[data-tab="issues"]').click()
})();
