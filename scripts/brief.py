"""Small, deterministic rule lookup and project-record starter. No network or Blender calls."""
import argparse, json, re, unicodedata
from pathlib import Path
from datetime import datetime, timezone
from copy import deepcopy
import intent
import art_direction as art
import threeview
import screencheck

REFINEMENT=threeview.REFINEMENT

DB=json.loads((Path(__file__).resolve().parents[1]/'references'/'rules.json').read_text(encoding='utf8'))
RULE={item['id']:item for group in DB['groups'] for item in group['items']}
CASE={sc['case_id']:sc for sc in DB['scenarios']}
SIGNALS=[
('找优化|调优|提精度|加精度|提高精度|提升精度|精修|优化模型|优化一下|三视图|正侧背','G01 H06 A08 C14'),
('截图|录屏|只有视频|渲染图','A06 F01 H08 I08'),
('(?<![贴纹])图(?!案)|立绘|原画|照片|参考','A02 C14 G01 J03'),
('角色|人物|女孩|男孩|少女|从零|新建|想做|设计','A01 B01 C01 C03'),
('三渲二|赛璐璐|手办感|卡通渲染|插画感|画风|二次元','C03 E19'),
('白模|灰模|造型|精雕|高精度|高质量|精细|转面','C04 C08 C11 D04 G01 H06 I08'),
('已有|旧版|旧人|旧模型|模型|改|工程|blend|glb|fbx|vrm','A04 F01 H06'),
('套装|换装|换.{0,4}(衣服|外套)|新外套|能脱|脱下|穿上','D02 D03 D17 F12 F13 G04 K01 K02 A05'),
('衣服|外套|雨衣','D03 D04 K02'),
('映射|骨架|骨骼|绑定|蒙皮','F04 F19 G03 G04 M01'),
('左|右|袖','E01 F08 H06'),
('反光|光泽|亮|材质|颜色|粗糙|哑光','E01 E18 F06 F08 H06 K04 K05 L02'),
('脸|眼神|眼睛|发型|头发|发色','C04 C08 C11 K03'),
('表情|口型|微笑|眨眼|说话','G05 G06 F17 K06'),
('游戏|引擎|导出|可玩|操作|软件|转换|交付','B01 F22 G13 I02 M01 M06'),
('费用|扣(?:除|过|了|掉|走|过一次|了两次)?(?:费|款|钱|积分|点数|余额)|付费|收费|花钱|云端|上传|外传|超时|没响应','A10 H07 H09 L03 L06 I08'),
('昨天|上次|继续|先前|还原|手改|刚改|沿用','A08 J01 H10 L01 L05 H05 J06'),
('保留|别丢|别动','H06 J01'),
('混搭|拼|合并|换头|二改|合起来','A05 H03 L05'),
('圈|镜像|指的|箭头','H04 J02 J06 J05'),
('代选|你定|你决定|听你的|不懂','H01 J05')]

# Prefer a symptom over a generic noun. These are cues, never a grant to act.
FOCUS = [
    (r'套用|合起来|混用|合并动作|合到一起', 'H03 F17 F18 H10 A08'),
    (r'刚改|手改|沿用|刚调好|刚选的', 'H05 H10 J01 J06 L05 A08'),
    (r'崩|闪退|强退|卡死|死机|断电|中断|磁盘满|空间不足|从头[再重]?做|找回进度', 'H07 L04 B12 I06'),
    (r'脚.{0,5}[滑漂飘]|滑[步脚]|溜冰|脚底打滑|动捕|套动作|换动作|重定向', 'F18 G10 G13'),
    (r'刺眼|扎眼|反射太强|反得|高光|亮斑|晃眼|晃得|反射|反光|闪光', 'K04 E18 E19 K05 J04'),
    (r'拷贝|拷一份|复制|副本|另存|外链|共享贴图|共用材质', 'L02 K05 I01 F06'),
    (r'外包|外发|发给乙方|给甲方|交给别人|发给美术|可商用|商用授权', 'I05 H09 L06 M05'),
    (r'存下来|存一下|保存|存档|选中|就要.{0,5}版|就用.{0,5}张|刚才那版|旧预览', 'L01 H05 H06 M06'),
    (r'不好看|没看上|看不上|不喜欢|不满意|廉价|都不要|都不行|感觉.{0,3}(怪|不对)|塑料感', 'A07 H02 H11 F05 J04'),
    (r'背面|背视|后视|背部.{0,4}(图|原画)|补.{0,4}(图|原画)', 'A02 A03 C14 J03 G01'),
    (r'两张|第[一二三四1234]张|多张|分别参考', 'A03 J03 H03'),
    (r'主角|能玩|能操作|实机|可玩|给策划|玩家控制|游戏里用', 'I02 I06 I08 M06 G13 B06'),
    (r'换台电脑|换电脑|不会用|命令行|自己.{0,5}(改|调|编辑)', 'M05 I01 I07 B11 L02'),
    (r'手机|移动端|文件.{0,4}(小|大)|压缩|减面|优化|掉帧|卡顿', 'F21 I03 B08 I08'),
    (r'远处|远了|跑远|远景|远镜头|LOD|闪烁', 'M02 B08 B09 I03 K05'),
    (r'联机|队友|上线|重连|复活|读档|多人', 'M03 B09 D16 G15'),
    (r'配色|多套|批量|每个人|所有人|每个角色', 'A09 F23 I04 D16'),
    (r'打印|手办|公仔|树脂', 'B10 D14 I08'),
    (r'直播|虚拟主播|视频通话', 'B05 G05 G06 I02'),
    (r'转着看|旋转看|转一圈|转台|展示用', 'B03 M06'),
    (r'自己摆|摆姿|没有骨架|没骨骼|没绑', 'G03 F19'),
    (r'穿模|穿帮|坐下|翻墙|攀爬|抬手|弯腰|穿裙|挡住', 'F16 G08 G12'),
    (r'开镜|瞄准|第一人称|准星', 'B07 G14 F16'),
    (r'拔剑|出鞘|挥剑|挡剑|战斗|攻击|打多远|手感|命中|打击感', 'G09 G13 G16 M04 H06'),
    (r'打断|中途取消|半路取消|收回去|没拔完', 'M04 G15'),
    (r'穿脱|脱下|摘下|摘了|能脱', 'D02 K01 K02'),
    (r'递给|递过|交给她|交给他|握手|牵手|接过|杯子', 'G11 C12 G14'),
    (r'机械翼|翅膀|机械臂|义肢|多条尾巴|兽耳', 'C13 G15 H12 I04'),
    (r'护肩|肩甲|护具|铠甲|盔甲', 'D10 G04 E03'),
    (r'扣子|纽扣|[木金铜搭卡按]扣|系带|带子|绑带|拉链', 'D11 E16 G04'),
    (r'木[质头制纹扣]|木头|骨质|羽毛|鳞片', 'E15 E08'),
    (r'黄铜|铜锈|金属|铁锈|镀金|银饰|金扣', 'E07 E02 E17 H06'),
    (r'雨淋|淋湿|弄湿|湿透|战损|脏污|破损', 'E17 F08 H06'),
    (r'厚.{0,6}(布|毛|呢|衣|绒)|加厚|厚度', 'D18 E03 D04 F07 F24'),
    (r'棉|呢子|毛呢|针织|牛仔|亚麻', 'E04 E16'),
    (r'皮衣|皮革|漆皮|仿皮|麂皮', 'E06 F07 D04'),
    (r'丝绸|丝缎|缎面|绒面|天鹅绒', 'E05 G12'),
    (r'透明|半透|薄纱|蕾丝|玻璃', 'E09 E10 D11'),
    (r'披风|飘带|丝巾|拖尾', 'D08 G12'),
    (r'背包|书包|挂件|剑鞘', 'D12 G12'),
    (r'鞋|靴|足底|脚跟', 'D09 C12 G10'),
    (r'裙|裤|开衩', 'D07'),
    (r'穿搭|穿着风格|服饰搭配', 'D01'),
    (r'帽子|帽兜|眼镜|面具|耳饰', 'D05 D13 G12 K02'),
    (r'花纹|纹样|徽章|标志|图案|印花', 'D15 K05'),
    (r'袖口|手套|护腕', 'D06 J01'),
    (r'身高|高一点|矮一点|腿长|头身|比例|体型', 'C05 F11 G03'),
    (r'长发|头发|发型|刘海|发梢', 'C11 F10 G12 H06'),
    (r'换头|换身|头.{0,6}换到|头身拼接', 'F14 F15 C10 K06'),
    (r'侧脸|下颌|眉形|鼻尖|五官', 'C07 F09 K03 J01'),
    (r'眼睛|视线|眼神|眼球|转头|看人', 'C08 E12 K03 B04 L01'),
    (r'脸.{0,5}脖子|肤色|皮肤|脖子|妆容|雀斑|纹身', 'C10 E11 E18 E20'),
    (r'说完|说话|嘴|讲话|口型|唱歌|微笑|表情|显凶|有点凶', 'F17 G05 G06 C09 K06 H06'),
    (r'精细|精雕|重拓扑|高清化', 'G02 F20 H06'),
    (r'塑料|贴图丢|变粉|黑脸|全黑', 'F03 F22 E18 E19'),
    (r'赶路|赶完|疲惫|疲倦|气喘|累了|走了很久|待机', 'G07 C06 C02 J04'),
    (r'先看看|先看样|画个草图|出设定|概念图', 'B02 C02 C06 J04 J05'),
    (r'都听你|你做主|你来定|你来选|你拿主意|帮我选', 'H01 J05'),
    (r'别动|别变|不要变|别改|不能动|保持原样|其他不变', 'H06 J01'),
    (r'只改|只动|只换|确认这次|核实一下', 'H06 I06 I08 L01'),
]
CLARIFY = '这轮想从零做角色、修改已有模型，还是先排查一个问题？'


def suggest(words):
    words=unicodedata.normalize('NFKC',words)
    ids=[]
    for pattern,keys in FOCUS+SIGNALS:
        if re.search(pattern,words,re.I):
            ids.extend(keys.split())
    if set(ids).intersection(('A04','A06','A02','A10','A08','H07','A07','F18','L01','F21','F14')):
        ids=[k for k in ids if k not in ('A01','C01')]
    if 'A06' in ids:
        ids=[k for k in ids if k not in ('A02','G01','C14')]
    if 'D02' in ids and 'A04' in ids:
        ids+=['A05','J01']
    # Surface blocking decisions first, including fees hidden in a long request.
    unique=list(dict.fromkeys(ids))
    return sorted(unique,key=lambda k:RULE[k]['decision']!='停')


def cli():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('terms',nargs='*',help='Rule IDs or case IDs')
    parser.add_argument('--request',help='User words in Chinese')
    parser.add_argument('--new',type=Path,help='Write a new draft JSON, never overwrite')
    parser.add_argument('--mode',choices=['new','existing','unsure'],help='Route a task after reading the conversation')
    parser.add_argument('--art',choices=tuple(art.NAMES),help='Agreed art direction, independent of proportions')
    parser.add_argument('--look',help='Visible traits of the chosen art direction')
    parser.add_argument('--purpose',help='Where and how will the character be seen or used?')
    parser.add_argument('--standard',help='Quality priority agreed with the user')
    parser.add_argument('--basis',help='User statement or project decision supporting both answers')
    parser.add_argument('--criterion',action='append',default=[],help='Observable clay test, repeat for each test')
    parser.add_argument('--from-image',action='store_true',help='Require an actual reference on the design card')
    screencheck.arguments(parser)
    parser.add_argument('--status',type=Path,help='Read an existing task without starting Blender')
    args=parser.parse_args()
    if args.status:
        if screencheck.requested(args) or args.request or args.new or args.terms or args.mode or args.art or args.look or args.purpose or args.standard or args.basis or args.criterion or args.from_image:
            parser.error('--status only reads an existing task')
        try:
            task=json.loads(args.status.read_text(encoding='utf-8-sig'))
            if not isinstance(task,dict):
                raise ValueError('Expected a task object')
            status=dict(mode=task.get('mode'),request_id=task.get('request_id'),model_goal=task.get('model_goal'))
            if status['mode']=='new':
                status['model_goal']=intent.task_goal(task,args.status)
                status.update(intent.inspect(status['model_goal']))
                if status['ready']:
                    intent.load_task(args.status)
                    if threeview.ledger(args.status).is_file():
                        status.update(next_action='review_three_views',guidance=REFINEMENT)
            else:
                status['next_action']='inspect_existing' if status['mode']=='existing' else 'clarify_route'
            print(json.dumps(status,ensure_ascii=False,indent=2))
            return
        except (OSError,ValueError) as error:
            parser.error(str(error))
    mode=args.mode or intent.route(args.request or '')
    if (screencheck.requested(args) or args.art or args.look or args.purpose or args.standard or args.criterion or args.basis or args.from_image) and (not args.request or mode!='new'):
        parser.error('Provide --request and --mode new for new-character goals')
    goal=dict(purpose=args.purpose,standard=args.standard,basis=args.basis,criteria=args.criterion)
    if mode=='new':
        goal['art']=dict(route=args.art,target=args.look)
        kind=intent.profile(dict(purpose=args.purpose or '',standard=args.standard or ''))
        if kind!='display' or screencheck.requested(args):
            goal['screen']=screencheck.for_goal(goal,kind,args)
    intake=intent.inspect(goal) if mode=='new' else None
    candidates=suggest(args.request) if args.request else []
    ids=candidates[:12]
    scenarios=[]
    for k in args.terms:
        k=k.upper()
        if k in CASE:
            ids+=CASE[k]['check'];scenarios.append(CASE[k])
        elif k in RULE:ids.append(k)
        else:parser.error('Unknown rule or case '+k)
    ids=list(dict.fromkeys(ids))
    remaining=[k for k in candidates if k not in ids]
    clarify = CLARIFY if args.request is not None and not ids else None
    if intake:
        clarify=' '.join(intake['questions']) or None
    if args.new:
        if not args.request:parser.error('--new requires --request')
        d=deepcopy(DB['task_template'])
        d['quality_stages']=['form','sculpt','topology','surface','rig','final']
        d.update(user_words=args.request,request_id=datetime.now(timezone.utc).isoformat(),suggested_rules=ids,selected_rules=[],scope_authorized=[],unverified=['本轮尚未执行'])
        d['edit_scope']=None
        d['additional_rules']=remaining
        d['mode']=mode
        if mode in ('new','existing'):
            d['refinement_rule']=REFINEMENT
        if intake:
            d['model_goal']=goal
            d['from_image']=args.from_image
            d['direction_feedback']=[]
            d['clay_iterations']=[]
            d['open_questions'].extend(intake['questions'])
        elif clarify:
            d['open_questions'].append(clarify)
        with args.new.open('x',encoding='utf8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
    result=dict(mode=mode,intake=intake,refinement_rule=REFINEMENT,clarification=clarify,additional_rules=remaining,
                notes='候选条目，不自动确认、代选、上传或执行。',rules=[RULE[k] for k in ids],cases=scenarios)
    print(json.dumps(result if ids or args.request is not None else DB['routes'],ensure_ascii=False,indent=2))
if __name__=='__main__':cli()
