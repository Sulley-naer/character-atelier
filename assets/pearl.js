const board=add($('main'),'div');
board.id='board';
$('#studio').before(board);
$('.mark').textContent=data.name+' · '+data.version;
const preview=add($('header nav'),'a','打开 3D 预览 ↗');
preview.href='viewer.html';
preview.className='primary';
const picks=new Set(['hero','face','wave','side','back',...data.views[group]]);
for(const k of picks){
 if(!data.views[group].includes(k))continue;
 const link=add(board,'a');
 link.href=k==='hero'?'viewer.html':'#studio';
 if(k!=='hero'){
  const stage=group;
  link.onclick=()=>change(stage,k);
 }
 const image=add(link,'img');
 image.src=path(group,k);
 image.alt=title(group,k);
 add(link,'span',image.alt);
 if(board.children.length===5)break;
}
