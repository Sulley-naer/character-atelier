"""Small, deterministic rule lookup and project-record starter. No network or Blender calls."""
import argparse, json, re, sys
from pathlib import Path
from datetime import datetime, timezone
from copy import deepcopy

DB=json.loads((Path(__file__).resolve().parents[1]/'references'/'rules.json').read_text(encoding='utf8'))
RULE={item['id']:item for group in DB['groups'] for item in group['items']}
CASE={sc['case_id']:sc for sc in DB['scenarios']}
SIGNALS=[
('截图|录屏|只有视频|渲染图','A06 F01 H08 I08'),
('图|立绘|原画|照片|参考','A02 C14 G01 J03'),
('角色|人物|女孩|男孩|少女|从零|新建|想做|设计','A01 B01 C01'),
('白模|灰模|造型|精雕|高精度|高质量|精细|转面','C04 C08 C11 D04 G01 H06 I08'),
('已有|旧|模型|改|工程|blend|glb|fbx|vrm','A04 F01 H06'),
('套装|换装|外套|雨衣|衣服|能脱|脱下|穿上','D02 D03 D17 F12 F13 G04 K01 K02'),
('映射|骨架|骨骼|绑定|蒙皮','F04 F19 G03 G04 M01'),
('左|右|袖|反光|光泽|亮|材质|颜色','E01 E18 F06 F08 H06 K04 K05 L02'),
('脸|眼神|眼睛|发型|头发|发色','C04 C08 C11 K03'),
('表情|口型|微笑|眨眼|说话','G05 G06 F17 K06'),
('游戏|引擎|导出|可玩|操作|软件|转换|交付','B01 F22 G13 I02 M01 M06'),
('费用|扣|付费|云端|上传|外传|超时|没响应','A10 H07 H09 L03 L06'),
('昨天|上次|继续|先前|保留|还原|手改','A08 J01 H10 L01 L05'),
('混搭|拼|合并|换头|二改','A05 H03 L05'),
('圈|镜像|指的|箭头','H04 J02 J06'),
('代选|你定|你决定|听你的|不懂','H01 J05')]
def suggest(words):
    ids=[]
    for pattern,keys in SIGNALS:
        if re.search(pattern,words,re.I):ids+=keys.split()
    if any(k in ids for k in ['A04','A06','A02','A10','A08']):ids=[k for k in ids if k not in ['A01','C01']]
    if 'A06' in ids:ids=[k for k in ids if k not in ['A02','G01','C14']]
    if 'D02' in ids and 'A04' in ids:ids+=['A05','J01']
    return list(dict.fromkeys(ids or ['A01','B01','C01']))
def cli():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('terms',nargs='*',help='Rule IDs or case IDs')
    parser.add_argument('--request',help='User words in Chinese')
    parser.add_argument('--new',type=Path,help='Write a new draft JSON, never overwrite')
    args=parser.parse_args()
    ids=suggest(args.request) if args.request else []
    scenarios=[]
    for k in args.terms:
        k=k.upper()
        if k in CASE:
            ids+=CASE[k]['check'];scenarios.append(CASE[k])
        elif k in RULE:ids.append(k)
        else:parser.error('Unknown rule or case '+k)
    ids=list(dict.fromkeys(ids))
    if args.new:
        if not args.request:parser.error('--new requires --request')
        d=deepcopy(DB['task_template'])
        d['quality_stages']=['form','sculpt','topology','surface','rig','final']
        d.update(user_words=args.request,request_id=datetime.now(timezone.utc).isoformat(),suggested_rules=ids,selected_rules=[],scope_authorized=[],unverified=['本轮尚未执行'])
        with args.new.open('x',encoding='utf8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
    print(json.dumps({'notes':'候选条目，不自动确认、代选、上传或执行。','rules':[RULE[k] for k in ids],'cases':scenarios} if ids else DB['routes'],ensure_ascii=False,indent=2))
if __name__=='__main__':cli()
