"""Local Agent review of one frozen preview, separate from visual acceptance."""
from pathlib import Path
from urllib.parse import quote
import json
import hashlib
import re

import quality as q
import threeview as tv
import screencheck

SCHEMA = 'atelier-preview-review-1'
GUIDES = Path(__file__).resolve().parents[1]/'references'
FIELDS = ('part','issue','action','protect','kind','basis')
need = tv.need


def targets(project):
    goals = {'standard':project.get('standard', '')}
    if project.get('art'):
        goals['art'] = project['art']['target']
    for i, value in enumerate(project.get('criteria', []), 1):
        goals['focus_'+str(i)] = value
    return goals


def binding(folder, spec):
    page = folder/'three-view.html'
    need(page.is_file() and not page.is_symlink(), '缺少本版 three-view.html，不能只根据文件清单评图')
    return dict(manifest=spec['manifest'], preview=q.digest(page), images=spec['images'])


def draft(folder, spec):
    prior = q.read(folder/'three-view.json').get('plan',{})
    review = prior.get('review',{})
    project = {**review.get('intake',{}), **spec['project']}
    screen = spec['camera'].get('screen')
    extra = {'screen_notes':dict.fromkeys(screencheck.prompts(screen),'')} if screen else {}
    last = {k:prior[k] for k in ('part','issue','action','protect')} if prior else {}
    if 'check' in review:
        last['check'] = review['check']
    return dict(**extra,schema=SCHEMA, source=binding(folder,spec), last=last,
                purpose=project.get('purpose',''),
                goals={k:dict(target=t, result='', evidence='') for k,t in targets(project).items()},
                before=dict.fromkeys(tv.VIEWS, ''), delta='', items=[])


def unique(values, label):
    # A copied sentence with a different serial number is still a single finding.
    keys = {re.sub(r'\d+', '', tv.key(v)) for v in values}
    need(len(keys)==len(values) and all(keys), label+'不能仅用编号或标点拆成多条')


def progress_key(note):
    # Keep private progress text out of the portable record.
    return hashlib.sha256(tv.key(note).encode('utf8')).hexdigest()


def validate(folder, spec, doc):
    expected = draft(folder,spec)
    need(isinstance(doc, dict) and doc.get('schema')==SCHEMA and doc.get('source')==expected['source']
         and doc.get('last')==expected['last'],
         '清单与当前版本或预览不符，请重新对图')
    purpose = doc['purpose']
    need(tv.key(purpose) and (not expected['purpose'] or purpose==expected['purpose']), '请按首轮记录核对用途')
    goals = doc['goals']
    fixed = expected['goals']
    need(isinstance(goals,dict) and set(goals)==set(fixed), '必须逐项复核最初标准、画风和可见目标')
    for name, fixed_row in fixed.items():
        target = fixed_row['target']
        row = goals[name]
        need(isinstance(row,dict) and tv.key(row.get('target')) and (not target or row['target']==target),
             '不能替换最初目标 '+name)
        need(row.get('result') in ('met','gap','unknown') and len(tv.key(row.get('evidence')))>=6,
             name+' 请填写 met、gap 或 unknown 及本版实测结果或缺少的证据')
    notes = doc.get('screen_notes',{})
    need(isinstance(notes,dict) and set(notes)==set(expected.get('screen_notes',{})) and
         all(len(tv.key(v))>=6 for v in notes.values()),'请逐张记录本版透视静置、动作及试渲的实际观察')
    before = doc['before']
    need(isinstance(before,dict) and set(before)==set(tv.VIEWS) and all(tv.concrete(x) for x in before.values()),
         '先写本版正侧背与原图的实际比较')
    unique([*before.values(),*notes.values()], '逐图观察')
    for view, note in before.items():
        tv.attribution(view,note,spec['originals'])
    need(len(tv.key(doc.get('delta')))>=6, '首版说明与目标的差距，迭代版说明首版、上版与本版的变化')
    previous = q.read(folder/'three-view.json').get('plan',{}).get('review',{})
    need(progress_key(doc['delta'])!=previous.get('progress_key'),'请重新看图，不能照抄上一版的进度结论')
    items = doc['items']
    need(isinstance(items,list) and 5<=len(items)<=10,
         '每版需 5～10 个优化点。回查原始目标及相关专业指南，证据不足不能凑数或开工')
    stage = spec['review_stage']
    for number, item in enumerate(items,1):
        label = '优化点 '+str(number)+' '
        need(isinstance(item,dict) and item.get('view') in (*tv.VIEWS,*notes), label+'定位到本版三视图或实际透视图')
        need(isinstance(item.get('goal'),str) and goals.get(item['goal'],{}).get('result')=='gap',
             label+'必须对应一项有证据的目标差距，已满足和未知项不能凑数')
        guide = item.get('guide')
        need(isinstance(guide,str) and re.fullmatch('[a-z-]+',guide)
             and (GUIDES/(guide+'.md')).is_file(), label+'请引用实际查阅的专项指南名')
        need(item.get('stage') in q.ORDER and item.get('scope') in ('now','later'),
             label+'标明所属阶段及本轮能否实施')
        need(item['scope']=='later' or q.ORDER.index(item['stage'])<=q.ORDER.index(stage),
             label+'超出当前阶段，只能标 later')
        need(tv.concrete(item.get('check')) and tv.key(item['check']) not in
             {tv.key(item[k]) for k in ('issue','action','protect')},label+'需要独立的复验方法')
        need(not re.search('待验证|待检查|仅猜测|凑数|无问题|没有问题|无差异|无需调整',item['issue']),
             label+'不能把待查或无问题项当成优化需求')
        tv.validate_plan(dict(spec,before=before,allow_objects=[],visible=item.get('visible'),
                              **{k:item[k] for k in FIELDS}))
    for k in ('issue','action'):
        unique([row[k] for row in items],k)
    return doc


def page(folder, base, doc):
    import review_room
    # Same offline room; only this new, private page gets the additional review panel.
    def url(name):
        return quote(q.label(folder/name,base),safe='/:')
    labels = {**tv.VIEWS, **{k:screencheck.LABELS[k] for k in doc.get('screen_notes',{})}}
    options = dict(name='本版优化复盘', model=False, revision=doc['source']['manifest'],
                   viewer=None, groups={'white':{v:url(v+'.png') for v in labels}}, labels={v:t[0] for v,t in labels.items()},
                   refs=review_room.originals(folder, base), review=doc,
                   comparison=url('three-view.html'))
    room = review_room.component(options)
    extra = (review_room.ASSETS/'review-findings.js').read_text(encoding='utf8')
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>本版优化复盘</title></head><body>'+room+'<script>'+extra+'</script></body></html>')


def submit(folder, notes, out):
    spec = tv.source(folder)
    data = validate(folder,spec,q.read(notes))
    rendered = page(folder,out.resolve(),data)
    out.mkdir(parents=True,exist_ok=False)
    with (out/'issues.html').open('x',encoding='utf8',newline='\n') as stream:
        stream.write(rendered)
    q.write(out/'issues.json',data)
    return dict(preview=str(out/'issues.html'),review=str(out/'issues.json'),
                goals_met=sum(g['result']=='met' for g in data['goals'].values()),
                goals_total=len(data['goals']),count=len(data['items']),
                selectable=[n for n,i in enumerate(data['items'],1) if i['scope']=='now'])


def selected(folder, spec, review, pick):
    need(review and type(pick) is int, '先做 threeview.py review，再用 --review 清单 --pick 编号')
    need(review.name=='issues.json' and (review.parent/'issues.html').is_file(),'请选择已生成的复盘清单 issues.json')
    doc = validate(folder,spec,q.read(review))
    html = (review.parent/'issues.html').read_text(encoding='utf8')
    embedded = re.search(r'<script id="review-settings" type="application/json">(.*?)</script>',html,re.S)
    need(embedded and json.loads(embedded[1]).get('review')==doc,'预览与清单不一致，请重新生成复盘')
    need(1<=pick<=len(doc['items']), '编号从 1 开始且不能超过清单长度')
    item = doc['items'][pick-1]
    need(item['scope']=='now', '后续阶段或范围外的事项不能在本轮修改')
    receipt = dict(rank=pick,count=len(doc['items']),sha256=q.digest(review),
                   check=item['check'],progress_key=progress_key(doc['delta']))
    if doc.get('screen_notes'):
        receipt['view']=item['view']
    if not spec['project'].get('standard'):
        receipt['intake'] = dict(purpose=doc['purpose'],standard=doc['goals']['standard']['target'])
    return dict(before=doc['before'],visible=item.get('visible'),review=receipt,
                **{k:item[k] for k in FIELDS})
