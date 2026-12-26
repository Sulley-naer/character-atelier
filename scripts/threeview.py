"""Originals and revision evidence for character refinement. Local files only."""
import argparse
import hashlib
import html
import json
import math
from pathlib import Path
import re
import shutil
import screencheck
import unicodedata

VIEWS={'front':('正面',0),'side':('侧面',90),'back':('背面',180)}
ROLES=(*VIEWS,'sheet')
VERSION='atelier-three-view-1'
REFINEMENT=('每版优化前先打开真实预览，对照原画、首版、上版和本版正侧背。回查最初用途、画风和标准，'
            '查对应专项指南，自主找 5～10 个有证据的优化点。先 threeview.py review，再 threeview.py plan --review 清单 --pick 编号。'
            '不凑数，不一次全改。')


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def key(s):
    return ''.join(x for x in unicodedata.normalize('NFKC',s).casefold() if x.isalnum()) if isinstance(s,str) else ''


def concrete(note):
    from quality import resolved
    return resolved(note) and len(key(note))>=6 and not re.search(
        '用户满意|觉得好看|有进步|同上|随便|自行发挥|看着办|看起来不错|一切正常|looks good',note,re.I)


def anchor(refs):
    from quality import digest
    return {v:digest(Path(ref['file'])) for v,ref in refs.items()}


def card_fields(card):
    # Compare the actual control values, not the file location or the descriptive notes.
    result={}
    def walk(prefix,value):
        if isinstance(value,dict) and value:
            for k,x in value.items():
                walk(prefix+'.'+k if prefix else k,x)
        else:
            encoded=json.dumps(value,sort_keys=True,separators=(',',':')).encode()
            result[prefix]=hashlib.sha256(encoded).hexdigest()
    for name,value in card.items():
        if name not in ('request','inferred','references'):
            walk(name,value)
    for view,ref in card['references'].items():
        walk('references.'+view+'.samples',ref['samples'])
    return result


def check_fields(old,new,declared):
    changed={k for k in set(old)|set(new) if old.get(k)!=new.get(k)}
    need(changed,'设计卡没有实际变化，停止重复重建')
    need(changed==set(declared),'实际变更与计划 --field 不符，差异字段 '+', '.join(sorted(changed^set(declared))))


def valid_refs(refs):
    return (isinstance(refs,dict) and all(v in ROLES and isinstance(h,str) and
            re.fullmatch('[a-f0-9]{64}',h) for v,h in refs.items())
            and len(set(refs.values()))==len(refs))


def identity(goal):
    """Compare stable project fields only. Never store local paths in the portable review."""
    if not goal:
        return {}
    return {k:goal[k] for k in ('request_id','purpose','standard','art','criteria','three_view','screen') if k in goal}


def render_key(path):
    # For Studio's fixed 8-bit RGB PNG encoder, compare image data without time/path metadata.
    # Full file digests are retained independently by the review ledger.
    raw=path.read_bytes()
    if not raw.startswith(b'\x89PNG\r\n\x1a\n'):
        return hashlib.sha256(raw).hexdigest()
    h=hashlib.sha256()
    start=8
    found=False
    while start+12<=len(raw):
        size=int.from_bytes(raw[start:start+4],'big')
        tag=raw[start+4:start+8]
        end=start+12+size
        need(end<=len(raw),'渲染图已截断')
        if tag in (b'IHDR',b'IDAT'):
            h.update(raw[start+8:end-4])
            found=found or tag==b'IDAT'
        start=end
    need(found,'缺少渲染图内容')
    return h.hexdigest()


def camera(info):
    views=info['views']
    first=views.get('front',{})
    fields=('frame','target','ortho_scale')
    def number(n):
        return type(n) in (float,int) and math.isfinite(n)
    need(number(first.get('frame')) and first['frame']==int(first['frame']) and number(first.get('ortho_scale')) and first['ortho_scale']>0
         and isinstance(first.get('target'),list) and len(first['target'])==3 and all(map(number,first['target'])),
         '缺少正交机位或静置帧，请重新渲染三视图')
    for name,(_,angle) in VIEWS.items():
        view=views.get(name,{})
        need(view.get('angle')==angle and all(first[k]==view.get(k) for k in fields),
             '正侧背必须同姿态、中心和比例，检查 '+name)
    result={k:first[k] for k in fields}
    if 'screen' in info:
        result['screen']=info['screen']
    result['collection']=info.get('collection')
    result['size']=info.get('render_size')
    if 'render_samples' in info:
        result['samples']=info['render_samples']
    return result


def attribution(v,note,refs):
    if v in refs or re.search('推断|无原图|缺图',note):
        return
    need('sheet' in refs and re.search('合图可见|设定图可见|图中可见',note),
         '缺该面原画，先标记推断。合图有此角度时写明“合图可见” '+v)


def validate_plan(plan):
    refs=plan['originals']
    need(plan['schema']==VERSION and valid_refs(refs),'原图信息无效')
    before=plan['before']
    need(set(before)==set(VIEWS) and all(concrete(v) for v in before.values()) and
         len({key(v) for v in before.values()})==3,'逐面写出不同的观察，每面至少六个有效字符')
    for v,note in before.items():
        attribution(v,note,refs)
    need(key(plan['part']) and all(concrete(plan[k]) for k in ('issue','action','protect')),
         '先说明具体部位、差异、修改与保护范围')
    need(len({key(plan[k]) for k in ('issue','action','protect')})==3,'偏差、修改和保护范围不能重复')
    need(not re.search('无偏差|没有偏差|无需修改|没有差异|增加丰富度|更精细就好|自由发挥',plan['issue']),
         '回查首轮目标与专项指南，用实测偏差替换空泛条目，不得随意增加细节')
    kind,basis=plan['kind'],plan['basis']
    need(kind in ('correct','restore','technical') and basis in (*refs,'brief','technical'),
         '请引用实际存在的原图、明确需求或技术问题，缺图的角度不得充当原图')
    need((kind=='technical')==(basis=='technical'),'技术修复应单独列出实测问题和保护范围')
    for option in ('fields','remove_objects'):
        names=plan.get(option,[])
        need(isinstance(names,list) and len(set(names))==len(names) and
             all(isinstance(n,str) and n.strip() and '*' not in n for n in names),'不能用通配符指定优化范围')
    need(not plan.get('remove_objects') or kind=='correct','只有纠偏任务可明确移除原画多余件')
    allowed=plan['allow_objects']
    need(isinstance(allowed,list) and len(set(allowed))==len(allowed) and
         all(isinstance(n,str) and n.strip() and '*' not in n for n in allowed),'逐个指定允许补回的物件名')
    if kind=='restore':
        need(basis in refs and concrete(plan.get('visible')),'补回缺件必须引用原画与可见位置，不能根据推断新增')
    else:
        need(not allowed and not plan.get('visible') and not re.search(
            r'(?:新增|添加|加上|补上|多加|加一|添上|凭空设计|\badd\b)',plan['action'],re.I),
            '纠偏或技术优化不能顺便添加设计元素。原图确有缺件时单列 restore')
    return plan


def source(folder):
    import quality as q
    folder=folder.resolve()
    snap=q.read(folder/'quality.json')
    need(snap['schema']==q.SCHEMA and not snap['prior'],'从静置白模审阅目录发起，彩色工程先用 clay 在副本上出图')
    state=q.state(folder)  # Includes frozen evidence verification for this snapshot.
    for n in ('clay.json','report.json',snap['source'],*(v+'.png' for v in VIEWS)):
        need(n in snap['evidence'],'缺少可核查的证据 '+n)
    info=q.read(folder/'clay.json')
    goal=info.get('model_goal') or {}
    need(not goal.get('example'),'示例不能作为用户工程的优化母版')
    need(isinstance(info.get('objects'),list),'旧审阅缺少物件清单，请先用当前版本 clay 重新出图')
    board=q.read(folder/'three-view.json')
    need('three-view.json' in snap['evidence'],'缺少已冻结的三视图记录')
    need(len({snap['evidence'][v+'.png'] for v in VIEWS})==3,'不能用相同图片代替三视图')
    need(board['schema']==VERSION and valid_refs(board['originals']),'缺少有效的原图视角记录')
    need(board['originals']==goal.get('three_view',board['originals']),'原图与母版不一致')
    for role,h in board['originals'].items():
        need(snap['evidence'].get(board['files'][role])==h,'原图已丢失或发生变化')
    need(not board.get('inspection_only'),'只读复查不能重设首版，请从原有审阅目录制定计划')
    need(not board['blockers'],'该版本存在越界变更，请回到上一个有效版本')
    return dict(schema=VERSION,project=identity(goal),originals=board['originals'],first=board['first'],
                review_stage=state['rejected'] or state['pending'] or 'topology',
                source_sha256=snap['evidence'][snap['source']],manifest=q.digest(folder/'quality.json'),
                **({'screen_images':{k:snap['evidence'][k+'.png'] for k in screencheck.prompts(board['screen'])}}
                   if 'screen' in board else {}),
                camera=camera(info),images={v:snap['evidence'][v+'.png'] for v in VIEWS})


def make_plan(folder,out,review=None,pick=None,**notes):
    import quality as q
    import refinement
    spec=source(folder)
    chosen=refinement.selected(folder,spec,review,pick)
    need(set(notes)<={'fields','allow_objects','remove_objects'},'计划内容须来自本版复盘，不得手工替换')
    notes.setdefault('allow_objects',[])
    plan=validate_plan(dict(spec,base=q.label(folder.resolve(),out.resolve().parent),
                            review_file=q.label(review.resolve(),out.resolve().parent),
                            **chosen,**notes))
    q.write(out,plan)
    return plan


def load_plan(path):
    import quality as q
    p=validate_plan(q.read(path))
    base=(path.parent/p['base']).resolve()
    spec=source(base)
    need(all(p.get(k)==v for k,v in spec.items()),'优化依据已过期，重新打开原图和当前三视图')
    import refinement
    need(p.get('review_file') and isinstance(p.get('review'),dict),'旧计划缺少本版清单，请先做 threeview.py review')
    chosen=refinement.selected(base,spec,(path.parent/p['review_file']).resolve(),p['review'].get('rank'))
    need(all(p.get(k)==v for k,v in chosen.items()),'清单或选中项已变动，不能执行旧计划')
    return base,p


def ledger(task):
    return task.with_name(task.name+'.three-view.json')


def preflight(args,goal=None,card=None):
    import quality as q
    plan=None
    if args.plan:
        need(not args.no_render,'优化必须重渲正侧背')
        base,plan=load_plan(args.plan.resolve())
        need(args.size==plan['camera']['size'],'复测需沿用原来的 --size')
        if 'samples' in plan['camera']:
            need(args.samples==plan['camera']['samples'],'复测需沿用原来的 --samples')
        need(getattr(args,'collection',None)==plan['camera']['collection'],'不能改变审阅集合')
        need(getattr(args,'rest_frame',None) in (None,plan['camera']['frame']),'不能改变三视图的静置帧')
        if args.cmd=='clay':
            args.rest_frame=int(plan['camera']['frame'])
            shot=plan['camera'].get('screen')
            if shot and shot['peak'] is not None:
                need(getattr(args,'motion_frame',None) in (None,shot['peak']),'不能更换动作对照帧')
                args.motion_frame=shot['peak']
    if args.cmd=='create':
        if args.example:
            need(not plan,'示例模式不接受优化计划')
            return
        refs=anchor(card['references'])
        need(valid_refs(refs),'不要用同一张图冒充多个视角。合并图请使用 sheet')
        goal['three_view']=refs
        lock=ledger(args.task)
        if lock.exists():
            need(plan is not None,'任务已有首版，请先做 threeview.py review 和 threeview.py plan 再传 --plan')
            original=q.read(lock)
            need(original['project']==identity(goal),'任务目标或原始参考图已改变，保留原任务并另存新设计')
            need(original['first']==plan['first'],'不能跨任务或更换最初的三视图基准')
        elif plan:
            raise ValueError('缺少同一任务的首版记录，不能将其他任务的计划用于重建')
        args.tri_fields=card_fields(card)
        if plan:
            need(plan['project']==identity(goal) and plan['originals']==refs,'优化计划与新建目标不同')
            prior=q.read(base/'three-view.json')
            if prior.get('fields'):
                check_fields(prior['fields'],args.tri_fields,plan.get('fields',[]))
            else:
                raise ValueError('上版是手改工程，请继续修改副本并用 clay --plan 复测，避免模板重建丢失手改')
    if args.cmd=='clay' and plan and plan.get('fields'):
        raise ValueError('设计卡计划只能用于 create。手改请独立制定不含 --field 的计划')
    if args.cmd=='clay' and args.ref and plan:
        raise ValueError('迭代时自动沿用首版原图，不要重设 --ref')
    return plan


def local_refs(values):
    refs={}
    for item in values:
        role,sep,name=item.partition('=')
        path=Path(name).resolve()
        need(sep and role in ROLES and role not in refs and path.suffix.lower() in ('.png','.jpg','.jpeg')
             and path.is_file() and 0<path.stat().st_size<=32*1024**2,'用 --ref front=本地图片 等指定不同的原图')
        refs[role]=dict(file=str(path))
    need(valid_refs(anchor(refs)),'重复的原图请只用一次，合并图使用 sheet')
    return refs


def packed(scene,images,root):
    """Copy original bytes, never a render or a re-encoded proxy."""
    card=json.loads(scene['design']) if scene.get('design') and scene.get('atelier_review_goal') else {}
    refs={}
    for role,ref in card.get('references',{}).items():
        need(role in ROLES,'原图视角无效')
        image=images.get('Reference.'+role)
        need(image and image.packed_file,'工程缺少打包原图 '+role)
        raw=image.packed_file.data
        need(hashlib.sha256(raw).hexdigest()==ref['sha256'],'工程内打包原图已改变 '+role)
        suffix=Path(ref['file']).suffix.lower()
        need(suffix in ('.png','.jpg','.jpeg'),'原图格式无效')
        name='original-'+role+suffix
        (root/name).write_bytes(raw)
        refs[role]=name
    return refs


def freeze(folder,args,info,source_hash):
    import quality as q
    goal=info.get('model_goal') or {}
    if goal.get('example') or not info['views']:
        need(not args.plan,'缺少优化结果或使用了内置示例')
        return
    files=dict(info.get('original_files',{}))
    plan=None
    extra={}
    if args.plan:
        base,plan=load_plan(args.plan.resolve())
        need(plan==args.tri_plan,'渲染期间计划发生变化')
        need(plan['project']==identity(goal),'目标或母版不属于本次优化')
        need(plan['camera']==camera(info),'相机、范围或姿势发生了变化')
        previous=q.read(base/'three-view.json')
        extra={k:dict(file=str(base/v)) for k,v in previous['files'].items() if k not in files}
    elif args.cmd=='clay' and args.ref:
        need(not files and 'three_view' not in goal,'已有原图记录，不能用其他原图替换')
        extra=local_refs(args.ref)
    for role,ref in extra.items():
        path=Path(ref['file'])
        files[role]='original-'+role+path.suffix.lower()
        shutil.copyfile(path,folder/files[role])
    refs={role:q.digest(folder/name) for role,name in files.items()}
    need(valid_refs(refs) and refs==goal.get('three_view',refs),'打包原图与初始记录不符')
    view_hashes={v:q.digest(folder/(v+'.png')) for v in VIEWS}
    first=plan['first'] if plan else view_hashes
    board=dict(schema=VERSION,originals=refs,files=files,first=first,blockers=[],added=[],removed=[])
    if args.cmd=='create':
        board['fields']=args.tri_fields
    rendered={v:render_key(folder/(v+'.png')) for v in VIEWS}
    screencheck.verify(info,info.get('screen'))
    if 'screen' in info:
        board['screen']=info['screen']
        seen=set(rendered.values())
        for name in screencheck.prompts(info['screen']):
            key=render_key(folder/(name+'.png'))
            if key in seen:
                board['blockers'].append('透视图重复，检查相机和实际动作 '+name)
            seen.add(key)
            if plan:
                dst=folder/('before-'+name+'.png')
                shutil.copyfile(base/(name+'.png'),dst)
                need(q.digest(dst)==plan['screen_images'][name],'上一版透视图已改变')
    if len(set(rendered.values()))!=3:
        board['blockers'].append('不同角度的三视图完全重复，重新核对机位和图片')
    if plan:
        need(refs==plan['originals'],'禁止切换原图')
        before=set(q.read(base/'clay.json')['objects'])
        after=set(info['objects'])
        board['added']=sorted(after-before)
        board['removed']=sorted(before-after)
        if set(board['added'])-set(plan['allow_objects']):
            board['blockers'].append('出现计划外物件，请回退或核对 '+', '.join(board['added'][:8]))
        if set(board['removed'])!=set(plan.get('remove_objects',[])):
            board['blockers'].append('物件移除或改名与计划不符，请回退核对 '+', '.join(board['removed'][:8]))
        if plan['kind']!='technical' and all(render_key(base/(v+'.png'))==rendered[v] for v in VIEWS):
            board['blockers'].append('三张图完全未变，不能证明造型改善')
        if plan['source_sha256']==source_hash:
            board['blockers'].append('输入母版未改变，不能作为优化结果')
        for v in VIEWS:
            for prefix,expected,path in [('before-',plan['images'][v],base/(v+'.png')),
                        ('first-',first[v],base/(('first-' if 'plan' in previous else '')+v+'.png'))]:
                dst=folder/(prefix+v+'.png')
                shutil.copyfile(path,dst)
                need(q.digest(dst)==expected,'原始基准或上一版图已改变')
        board['plan']={k:v for k,v in plan.items() if k not in ('base','review_file')}
    elif args.cmd=='clay' and 'three_view' in goal:
        board['inspection_only']=True
    q.write(folder/'three-view.json',board)
    page(folder,board)
    return board


def paths(board):
    result=['three-view.json',*board['files'].values()]
    if 'plan' in board:
        result.extend(prefix+v+'.png' for v in VIEWS for prefix in ('before-','first-'))
        result.extend('before-'+k+'.png' for k in screencheck.prompts(board.get('screen')))
    return result


def policy(board):
    public=dict(originals=board['originals'],first=board['first'])
    if 'screen' in board:
        public['screen']=board['screen']
    if 'plan' in board:
        public['plan']=board['plan']
    return public


def checks(tri,stage):
    if not tri:
        return {}
    need(valid_refs(tri['originals']) and set(tri['first'])==set(VIEWS),'三视图原始记录不完整')
    result={}
    for v,(title,_) in VIEWS.items():
        basis='原图' if v in tri['originals'] else ('合图中确实可见的部分，缺面记推断' if 'sheet' in tri['originals'] else '缺该面原图，写明推断，禁止新增设计')
        result['tri_'+v]=title+' · '+basis+'。对照首版和本版，记录本阶段部位、差异或保护结果'
    if stage=='form':
        result.update(screencheck.prompts(tri.get('screen')))
    if 'plan' in tri:
        p=validate_plan(tri['plan'])
        need(p['originals']==tri['originals'] and p['first']==tri['first'],'计划偏离原始参考')
        if stage=='form':
            result['correction']=(p['part']+' · '+p['issue']+'。核实改善与未改范围。退步或无效不得通过。'
                                  +p.get('review',{}).get('check',''))
    return result


def validate(tri,stage,observations,views,prior=()):
    seen=list(prior)
    for name,prompt in checks(tri,stage).items():
        value=observations.get(name)
        v,sep,note=(value[5:] if isinstance(value,str) and value.startswith('pass:') else '').partition('|')
        if name in screencheck.LABELS:
            match=v==name
        elif name=='correction':
            source=tri['plan'].get('review',{}).get('view')
            match=(v==source) if source in screencheck.LABELS else v in VIEWS
        else:
            match=v in VIEWS and name=='tri_'+v
        need(sep and match and v in views,
             name+' 需要本版对应的 pass:视图名|具体观察')
        need(concrete(note) and key(note) not in seen and key(note)!=key(prompt) and
             not re.search('退步|恶化|变差|待修|偏离目标|无改善|仍需修|未改善|仍有穿插|不达标|计划外新增',note),
             name+' 请写出实际结果，重复、未解决或退步不得通过')
        if name in screencheck.LABELS:
            need(not re.search('出框未解决|仍然穿模|仍有遮挡|未达到|看不清|还需调整|需要修改|无法判断|无法确认',note),
                 '发现问题请返修，不能按通过记录')
        if name.startswith('tri_'):
            attribution(v,note,tri['originals'])
        if 'plan' in tri:
            need(key(note) not in {key(t) for t in tri['plan']['before'].values()},'不要照抄改前观察')
        seen.append(key(note))
    return seen


def page(folder,board):
    esc=html.escape
    def cell(path,label):
        return ('<figure><a href="'+esc(path)+'"><img src="'+esc(path)+'" alt="'+esc(label)+'"></a><figcaption>'
                +esc(label)+'</figcaption></figure>') if path else '<p>缺该面原图<br>仅作推断</p>'
    rows=[]
    for v,(title,_) in VIEWS.items():
        ref=board['files'].get(v)
        cells=cell(ref or board['files'].get('sheet'),'原图' if ref else '合图 · 仅认实际可见部分')
        if 'plan' in board:
            cells+=cell('first-'+v+'.png','首版基准')+cell('before-'+v+'.png','改前')
        rows.append('<h2>'+title+'</h2><section>'+cells+cell(v+'.png','本版')+'</section>')
    if 'screen' in board:
        shot=board['screen']
        s=shot['spec']
        names=screencheck.prompts(shot)
        rows.append('<h2>固定透视 · Blender 预演</h2><p>水平角 %g° · 垂直视场角 %g° · %s</p>'%
                    (s['angle'],s['vfov'],esc(s['action'] or '静置比例与轮廓')))
        for prefix,label in ([('before-','改前'),('','本版')] if 'plan' in board else [('','本版')]):
            cells=''.join(cell(prefix+k+'.png',label+' · '+screencheck.LABELS[k][0]+
                               ' · 帧 '+str(screencheck.frame_for(shot,k))) for k in names)
            rows.append('<section>'+cells+'</section>')
        rows.append('<p>白模诊断与临时试渲。需另验目标动作、游戏相机和正式材质。</p>')
    heading='三视图复核'
    detail=''
    if 'plan' in board:
        p=board['plan']
        heading+=' · '+esc(p['part'])
        detail='<p>'+esc(p['issue']+' → '+p['action']+'。保护 '+p['protect'])+'</p>'
    markup='''<!doctype html><html lang="zh"><meta charset="utf-8"><title>三视图复核</title>
<style>body{max-width:1480px;margin:auto;padding:2rem;font:16px system-ui;color:#e9eff6;background:#19202b}
section{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:1rem;align-items:center;text-align:center}
img{width:100%;height:42vh;object-fit:contain}figure{margin:0;background:#273343;padding:.5rem}p{color:#ffd798}</style>
<h1>'''+heading+'</h1>'+detail+'<p>每轮先看最初原图。原图可能有透视，首版白模不是原画。点图放大。</p>'
    (folder/'three-view.html').write_text(markup+esc(' / '.join(board['blockers']))+''.join(rows)+'</html>',encoding='utf8')


def cli():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    r=sub.add_parser('review',help='Compare previews, then report 5–10 goal gaps before planning')
    r.add_argument('folder',type=Path)
    mode=r.add_mutually_exclusive_group(required=True)
    mode.add_argument('--draft',action='store_true',help='Write a version-bound JSON draft to --out')
    mode.add_argument('--notes',type=Path,help='Submit completed draft to a new --out directory')
    r.add_argument('--out',type=Path,required=True)
    p=sub.add_parser('plan',help='Select one actionable finding from this version')
    p.add_argument('folder',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--review',type=Path,required=True,help='issues.json from threeview.py review')
    p.add_argument('--pick',type=int,required=True,help='One-based finding number')
    p.add_argument('--field',dest='fields',action='append',default=[],help='Exact changed design control, e.g. width_scale')
    p.add_argument('--remove-object',dest='remove_objects',action='append',default=[])
    p.add_argument('--allow-object',dest='allow_objects',action='append',default=[])
    a=vars(parser.parse_args())
    cmd=a.pop('cmd')
    try:
        if cmd=='review':
            import refinement
            import quality as q
            if a.pop('draft'):
                result=refinement.draft(a['folder'],source(a['folder']))
                q.write(a['out'],result)
            else:
                result=refinement.submit(**a)
        else:
            result=make_plan(**a)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (ValueError,KeyError,TypeError,OSError) as exc:
        parser.error(str(exc))


if __name__=='__main__':
    cli()
