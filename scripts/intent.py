"""Collect the user's goals once, before starting a new character."""
import art_direction as art
import screencheck
import json
import math
from pathlib import Path
import re
import unicodedata


PURPOSE = '这个角色主要用来做什么？比如做游戏里跑动的主角、放大看脸的展示模型，或只想先转一圈看造型。'
STANDARD = '你最在意哪种效果？比如远看轮廓一眼能认出、拉近看脸像原画，或动起来衣服不穿帮。'
UNKNOWN = {'', '无', '略', '未知', '随便', '随意', '你定', '你决定', '你看着办', '不知道', '未定',
           '没想好', '待定', '待确认', '待补', '未确认', '未指定', '占位', '不清楚', '不确定',
           '都可以', '随你', '你来定', '听你的', '随便吧', '未说明', '未提供', '待沟通', '未明确', '未设置',
           'none', 'null', 'tbd', 'todo', 'pending', 'unknown', 'n/a', 'ok', 'pass'}
VAGUE = {'好', '好看', '好一点', '最好', '做得好', '精细', '高精度', '高质量', '完美', '逼真',
         '模型', '角色', '人物', '做模型', '建模', '做角色', '做人物', '用来建模', '一般', '还行', '很好看',
         '用户满意', '质量高', '顶级', '好看就行', '很精细', '高精细', '高品质', '做得好看', '高标准', '像', '做得像', '像原图', '照图做', '还原', '高还原', '越像越好', 'aaa', '3a', '3a级', '高清'}


def key(text):
    if not isinstance(text, str):
        return ''
    return ''.join(c for c in unicodedata.normalize('NFKC', text).casefold() if c.isalnum())


def specific(value):
    return key(value) not in UNKNOWN | VAGUE | {'na'} and not re.search(
        '未获授权|无授权|未确认|待确认|未沟通|未询问|暂未|尚未|没问过|没有确认|默认猜测',value)


def route(words):
    """Hints only. Keep explicit edit and diagnostic requests out of new-character intake."""
    if re.search(r'从零|新建|新做|全新制作',words) and not re.search(r'原模型|旧模型|现有模型|[.](?:blend|glb|fbx|vrm)\b',words,re.I):
        return 'new'
    if re.search(r'找优化任务|继续优化|再优化|优化这个|提升模型精度|给模型提精度|已有|旧模型|原模型|这个模型|导入|检查|诊断|修复|返修|二改|只改|只调|仅调|保留原|修改|局改|换装|换衣|改成|改一下|崩了|(?<!不)(?<!不能)(?<!不要)(?<!避免)穿模|[.](?:blend|glb|fbx|vrm)\b',words,re.I):
        return 'existing'
    if re.search(r'三渲二.{0,8}(?:角色|模型)|做.{0,6}(?:三渲二|赛璐璐)|建模|建个|做个人(?:$|[，。！ ])|做个小人|做个人偶|从零|新建|新做|建一个|做.{0,12}(?:角色|人物|姑娘|女孩|男孩|少女|模型|立体|三维|3d)|(?:按|照|根据).{0,8}(?:原画|图|照片)|(?:图|原画).{0,10}(?:做|立体|三维|3d)|生成.{0,8}(?:角色|人物|模型)',words,re.I):
        return 'new'
    return 'unsure'


def profile(goal):
    """Use the intended use, not an art-style word like '游戏风' in the raw prompt."""
    purpose=goal['purpose']
    if re.search('游戏|实机|可玩|引擎|战斗|game|unity|unreal|godot|ue[45]',purpose,re.I):
        return 'game'
    if re.search('动画|动作|跳舞|直播|动捕|表演|跑跳|走路|虚拟主播|动起来|运动|animation|vtuber|跑动|跑步|行走|挥手|抬臂|屈膝',purpose+goal['standard'],re.I):
        return 'motion'
    if re.search('特写|近景|近看|拉近|大头|头像|肖像|portrait|close.up',purpose+goal['standard'],re.I):
        return 'portrait'
    return 'display'


def questions(goal, *, require_art=True):
    if not isinstance(goal,dict):
        goal={}
    missing=[]
    if not specific(goal.get('purpose')):
        missing.append(PURPOSE)
    if not specific(goal.get('standard')):
        missing.append(STANDARD)
    direction=goal.get('art')
    if require_art and (not isinstance(direction,dict) or direction.get('route') not in tuple(art.NAMES)):
        missing.append(art.QUESTION)
    return missing


def issues(goal, *, require_basis=True, require_art=True):
    missing=questions(goal,require_art=require_art)
    if missing:
        return missing
    problems=[]
    if require_basis and not specific(goal.get('basis')):
        problems.append('请记录用途、画风和标准的用户原话或决策出处。')
    if require_art:
        direction=goal['art']
        if (not art.valid(direction) or not specific(direction.get('target')) or
                re.search('用户满意|任意风格|随意发挥|你看着办|未决定|照参考图即可',direction['target'])):
            problems.append('制作者用 --look 写明约定画风的可见特征，至少六个有效字符。')
        elif direction['route']!='cel' and re.search(r'^(?:日系|游戏|采用|目标为|做成|需要|希望是|使用|明确要)*(?:三渲二|赛璐璐)',direction['target'].strip()):
            problems.append('三渲二目标与所选方向冲突，按已确定的画风修正路线。')
    if 'screen' in goal:
        try:
            screencheck.validate(goal['screen'],profile(goal) in ('game','motion'))
        except ValueError as exc:
            problems.append(str(exc))
    criteria=goal.get('criteria')
    if (not isinstance(criteria,list) or len(criteria)<2 or
            any(not specific(c) or len(key(c))<4 for c in criteria) or
            len({key(c) for c in criteria})!=len(criteria)):
        problems.append('由制作者写出至少两项不同、可以从白模观察的具体标准。')
    return problems


def inspect(goal):
    missing=questions(goal)
    blockers=issues(goal)
    return dict(screen=goal.get('screen') if isinstance(goal,dict) else None,
                next_action='ask_user' if missing else 'prepare_checks' if blockers else 'make_clay',
                ready=not blockers,questions=missing,blockers=blockers,
                guidance='先读用户原话、已定记录与参考。只补问缺失的用途、效果或画风。制作者自行拆出检查项，不能借模板猜画风。')


def task_goal(data,path):
    """Keep sealed legacy tasks on their original cameras. Cover drafts completed by hand."""
    goal=data.get('model_goal')
    if not isinstance(goal,dict) or 'screen' in goal or questions(goal):
        return goal
    import threeview
    if threeview.ledger(Path(path)).exists():
        return goal
    kind=profile(goal)
    if kind!='display':
        return dict(goal,screen=screencheck.for_goal(goal,kind))
    return goal


def load_task(path):
    data=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(data,dict) or not key(data.get('request_id')) or not key(data.get('user_words')):
        raise ValueError('使用 brief.py --mode new 保存独立任务，保留原话与请求编号。')
    if data.get('mode')!='new':
        raise ValueError('这份记录未选择新建。旧模型修改请先盘点工程。')
    goal=task_goal(data,path)
    problems=issues(goal)
    if problems:
        raise ValueError(' '.join(problems))
    return dict(**({'screen':goal['screen']} if 'screen' in goal else {}),
                request_id=data['request_id'],purpose=goal['purpose'],standard=goal['standard'],
                criteria=goal['criteria'],profile=profile(goal),art=goal['art'],
                from_image=bool(data.get('from_image') or re.search(
                    r'按.{0,6}(?:图|原画)|照.{0,5}(?:图|原画)|根据.{0,6}(?:图|原画)|这张图|参考图|三视图|原图',
                    data['user_words'])))


def checks(goal):
    extra={f'focus_{i}':text for i,text in enumerate(goal['criteria'],1)}
    for i,view in enumerate(goal.get('reference_views',[])):
        if 'three_view' in goal and view!='sheet':
            continue
        extra['reference' if i==0 else 'reference_'+view]=f'{view} 同机位对照原图，写明相符特征、残余差异和不可见处的推断'
    extra.update(art.checks(goal.get('art'),'form'))
    return extra


def valid_goal(goal):
    if not isinstance(goal,dict) or issues(goal,require_basis=False,require_art='art' in goal) or not key(goal.get('request_id')) or goal.get('profile')!=profile(goal):
        return False
    refs=goal.get('reference_views',[])
    if 'three_view' in goal:
        import threeview
        if not threeview.valid_refs(goal['three_view']) or not isinstance(refs,list) or not all(isinstance(r,str) for r in refs) or set(goal['three_view'])!=set(refs):
            return False
    return (isinstance(refs,list) and all(v in ('front','back','side','sheet') for v in refs)
            and len(set(refs))==len(refs) and goal.get('from_image') is bool(refs))


def validate_matches(goal, observations, views, resolved, expected):
    """An acceptance must cite actual views. Feedback alone cannot supply evidence."""
    if not isinstance(views,list) or not all(isinstance(v,str) and v for v in views):
        raise ValueError('缺少白模审阅图')
    allowed={'silhouette':{'front','back','side','quarter'},'portrait':{'face','cheek','profile'}}
    if goal['profile'] in ('game','motion'):
        allowed['movement']={'motion','bend'}
    for i,view in enumerate(goal.get('reference_views',[])):
        if view!='sheet':
            allowed['reference' if i==0 else 'reference_'+view]={view}

    seen=set()
    for name,value in observations.items():
        view,sep,note=(value[5:] if isinstance(value,str) and value.startswith('pass:') else '').partition('|')
        if (not sep or view not in views or view not in allowed.get(name,views) or
                not resolved(note) or len(key(note))<6 or
                key(note) in seen or key(note)==key(expected[name]) or
                re.search('(?:用户|客户|我).{0,4}(?:满意|觉得|喜欢|说好)|试试|想试|试一下|有进步|好看了|挺好的|更像了|满意了|感觉不错'
                          '|不符合|未达到|不达标|仍有穿插|仍然穿模|还需调整|需要修改|looks good|user approved',note,re.I)):
            raise ValueError(f'{name} 需要 pass:视图名|实测结果，不能用满意度或待测项代替')
        seen.add(key(note))


def motion_proof(report, digest):
    """Require a clear pair check including start, interior, subframe and return."""
    if (not isinstance(report,dict) or report.get('schema')!='atelier-layercheck-1' or
            report.get('source_sha256')!=digest or report.get('status')!='clear'):
        return False
    plan=report.get('plan') or {}
    if not isinstance(plan,dict):
        return False
    frames=plan.get('frames')
    pairs=plan.get('pairs')
    names=plan.get('names')
    if (not isinstance(names,list) or not isinstance(pairs,list) or not pairs or
            not all(isinstance(pair,list) and len(pair)==2 and pair[0]!=pair[1] and
                    all(isinstance(n,str) and n and n in names for n in pair) for pair in pairs)):
        return False
    return (isinstance(frames,list) and all(type(f) in (int,float) and math.isfinite(f) and 1<=f<=49 for f in frames)
            and 1 in frames and 49 in frames and any(1<f<49 and f%1 for f in frames)
            and report.get('samples')==[dict(frame=f,hits=[]) for f in frames])
