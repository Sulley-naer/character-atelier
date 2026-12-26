"""Make a lightweight offline, synchronized review sheet from one or more runs."""
from pathlib import Path
from urllib.parse import quote
import argparse
import json
import math
import quality


from screencheck import LABELS as SCREEN_LABELS

LABELS = {
    'front':('正面','比较肩宽、腰线、腿长与站姿，留意对称部位的高低。'),
    'quarter':('斜侧','沿额头、颧骨、下颌到肩袖看体块转折。'),
    'side':('侧面','看颈部前倾、胸廓、骨盆和重心，检查脚底。'),
    'back':('背面','看后脑、发尾与衣领的关系，复核背部接缝。'),
    'face':('正脸','核对眼距、眉弓、鼻翼、唇线、脸宽和标志性特征。'),
    'cheek':('斜侧脸','看远侧眼睛的遮挡，核对鬓发与下颌。'),
    'profile':('侧脸','沿鼻梁、嘴唇到下巴检查轮廓，注意眼睑和刘海。'),
    **SCREEN_LABELS,
    'toon_front':('试渲 · 全身','同机位比较剪影和线条。临时明暗与描边，不代表最终材质。'),
    'toon_face':('试渲 · 正脸','看鼻影、额发下缘、眼睑和下颌的明暗分区。'),
    'toon_cheek':('试渲 · 斜侧','看脸颊阴影、远侧眼睛和鬓发遮挡。'),
    'toon_profile':('试渲 · 侧脸','比较鼻尖、唇线、下巴与头发轮廓。'),
    'temple':('鬓角与发夹','确认发夹固定端靠近主发束，月牙、链坠和耳饰的轮廓可读。无发夹时看鬓角与耳侧。'),
    'skin_form':('独立脸部曲面','隐藏发束、描线和眼片，检查额头、眉弓、颧颊与下巴的面转折。'),
    'skin_profile':('鼻唇侧影','仅看皮肤轮廓。复查鼻尖、鼻底、上唇到下唇和颏部的过渡。'),
    'skin_lips':('鼻翼与双唇','关闭唇线和鼻部描线，检查两侧鼻翼、人中、唇峰和嘴角。'),
    'gaze_home':('正视','第 1 帧。对比双眼瞳孔、虹膜和眼睑的初始位置。'),
    'gaze_right':('向右上看','第 6 帧。方向按角色本人计算，观察虹膜上缘和高光的遮挡。'),
    'gaze_left':('向左下看','第 31 帧。检查下睑附近的光点、瞳孔位置和眼白留量。'),
    'gaze_return':('视线回正','第 49 帧。和正视对照，复核双眼是否完整回位。'),
    'lid_open':('睁眼近景','观察眼睑边缘、眼线起收、瞳孔与泪线。'),
    'lid_half':('半闭眼近景','看眼睑随动、眼片边缘与双眼皮褶线的相对位置。'),
    'lid_early':('开始合眼','观察眼皮滑下时瞳孔上缘和主高光的形状。'),
    'lid_late':('即将闭合','确认上方的高光没穿过眼睑，留意下方小光点。'),
    'lid_reopen':('重新睁眼','与半闭眼近景对照，观察眼睑是否沿原路径回位。'),
    'lid_angle':('斜侧半闭','从另一侧观察虹膜、泪线、睫毛和上眼皮的相对位置。'),
    'lid_seal':('斜侧闭合','换角度查看闭合处是否露出眼白、瞳孔或高光。'),
    'lid_shut':('闭眼近景','沿内外眼角检查闭合和睫毛厚度，留意碎点与穿插。'),
    'features':('眉眼与鼻唇','核对眼线与脸颊间隙、鼻尖和嘴角过渡、侧面的远眼。'),
    'bob_core':('短发内层','只看头顶和最里侧的主发束，确认发根接住、颈后没有断层。'),
    'bob_fall':('后颈层次','从另一侧看外层弧线、长短交错和发梢与衣领的间隙。'),
    'bob_left':('左侧鬓发','看人物左侧太阳穴到耳后过渡、发梢内扣和耳饰。'),
    'bob_right':('右侧鬓发','从人物右侧核对鬓发、发夹和下颌线是否挤在一起。'),
    'nape':('后脑','看发旋、后脑体积和发尾收束，注意发束与衣领的距离。'),
    'foundation':('衣下基础层','和正面切换，查看贴身基础层、肩胯宽度和膝踝走向。头和鞋独立。'),
    'shoulders':('肩背曲面','隐藏头发和外衣，检查颈根、肩胛、腋下和上臂连接。'),
    'clavicle':('锁骨与躯干','查看颈根、锁骨和肩胸转折，留意腋下与腰腹的衔接。'),
    'knees':('膝关节','沿股四头肌到髌骨、胫骨检查体积，留意膝盖两侧的高低。'),
    'calves':('小腿后侧','看腘窝和小腿内外两侧的曲线如何收向脚踝。'),
    'reach':('抬臂基础层','检查腋下是否有尖折，观察肩峰、上臂和弯曲的肘窝。'),
    'nails':('指甲与指节','看甲缘、指节和指尖轮廓，指甲与手指共用连续曲面。'),
    'palm':('掌心','核对掌弓、指腹、虎口和掌纹，观察五指长度。'),
    'boot_pair':('靴型与鞋楦','单看左右脚的内外侧轮廓、靴口、鞋头与包边。'),
    'boot_rear':('靴筒后侧','检查开口内衬、跟座、侧片与脚踝的松量。'),
    'boot_side':('平站足弓','核对后跟和前掌两个支撑区，检查鞋头上翘和足弓起伏。'),
    'boot_lift':('右脚抬趾','脚跟保持原位，独立抬起右脚前掌 27°。'),
    'boot_bend':('屈膝靴面','双膝弯到 78°，检查靴口、踝部压折与鞋底支撑。'),
    'boot_rise':('踮脚','脚踝转动 22°，脚趾反向转动。核对前掌与后跟高度。'),
    'boot_colour':('鞋头与靴口','看鞋尖包片、靴筒拼接和双脚着地。'),
    'boot_turn':('靴侧配色','检查靴侧滚边、踝带扣件和鞋底分色。'),
    'lower_front':('下装前侧','单独看裙褶从腰到摆的释放，或裤线、膝盖和小腿放量。'),
    'lower_back':('下装后侧','检查后片垂坠、外侧轮廓、膝窝和左右褶皱的差别。'),
    'lower_edge':('裙边与裤脚','看两道裙边、里层与饰线。裤装看靴口上方的堆褶。'),
    'lower_bend':('下装屈膝','弯曲 78°，检查膝盖外弧、膝窝和裙摆折转。'),
    'lower_reverse':('屈膝背面','检查内侧压褶、后片与里层，留意局部扭转和重叠。'),
    'lower_colour':('下装配色','看衣料明暗与滚边是否跟随下装轮廓。'),
    'lower_turn':('后片配色','检查后侧裁片、褶皱和裙边或靴口的色彩衔接。'),
    'cap_front':('袖山正侧','看肩峰到上臂的弧线、前袖窿和斜向牵拉。'),
    'cap_back':('袖山背侧','从背面查肩胛外缘、接缝与腋下余量。'),
    'gather':('袖口收褶','观察袖身向袖箍收束的疏密，留意穿帮和空隙。'),
    'compression':('肘窝压褶','看内弯的布料是否挤在一起，检查上下臂的过渡。'),
    'extension':('肘尖外侧','从反面看弯肘的厚度和拉伸，核对外侧轮廓。'),
    'sleeve_fold':('挥手肘部','抬手后检查袖管厚度、折线和明暗。'),
    'sleeve_band':('袖箍上色','检查接缝、袖扣和滚边，留意布料穿插。'),
    'thenar':('拇指与虎口','看拇指根和掌垫是否连贯，虎口张开后皮肤是否折回。'),
    'knuckles':('掌骨与指节','检查手背弧线、掌指关节和指尖的长短关系。'),
    'left_palm':('左手掌心','从另一边看左手的内弧、指蹼和拇指方向。'),
    'grip_side':('半握侧面','检查远近指节弯曲和指腹厚度，留意关节是否挤扁。'),
    'grip_left':('左手半握','换一侧检查指尖朝向与虎口形状。'),
    'hand_back':('手背上色','在角色灯光下检查手指、甲床与袖口。'),
    'hand_palm':('掌心上色','核对掌垫、指根和腕部的明暗过渡。'),
    'grip':('半握手','检查拇指与食指根部的间距，观察其余四指弯曲时的指节和指腹。'),
    'elbow':('肘部褶皱','抬臂时留意袖山的拉力方向与肘部挤压。'),
    'cuff':('袖口','沿前臂检查褶皱、袖口的包边和手腕松量。'),
    'tips':('发梢分层','只看发束，核对主次、发梢弧线和长短变化。'),
    'panel':('外套裁片','只看前后片、内襟、袖子和袖口，检查开口、接缝和松量。'),
    'jacket':('穿着近景','检查领口、袖窿、前襟和腰间的受力与穿插。'),
    'drape':('下装垂坠','核对腰胯余量、膝部或裙摆的褶皱节奏、布料厚度和靴子衔接。'),
    'hand':('手部近景','观察虎口、指根和指节轮廓，切到抬臂近景查看手腕。'),
    'sleeves':('抬臂近景','看肘窝是否折穿，袖山是否拉断，袖口是否贴合手腕。'),
    'halfblink':('半闭眼','观察虹膜边缘、眼白开口和睫毛位置，留意高光是否穿出眼皮。'),
    'blink':('闭眼','看上下眼睑是否闭合，有没有露出眼白或断线。'),
    'motion':('动作','检查抬臂时肩袖、手腕和头发的间隙。'),
    'bend':('屈膝转头','观察肩胯、袖口、膝部和鞋筒。临时姿势只用于暴露问题。'),
    'hero':('全身斜侧','查看照明下的整体轮廓与主次。'),
    'bust':('半身','复查领口、肩部和饰品。'),
    'wave':('挥手','检查肩袖和手指。'),
    'cloth':('服装','核对腰封、袖口、裁片边缘和纹样走向。'),
    'fringe':('发饰','近看刘海分束、发饰和发根渐变。'),
    'neutral':('中性侧光','和正面图比较相同构图下换光后的分色和反射。'),
    'calm':('原表情','第一帧。保持角色本来的神态，和回位对照。'),
    'curious':('好奇','第 8 帧。观察两侧眉形、嘴角和鬓发。'),
    'smile':('微笑','第 24 帧。观察嘴角、下唇与脸颊。'),
    'focus':('专注','第 40 帧。查看内眉、眼睑和唇线。'),
    'return':('回位','第 49 帧。与原表情对照，逐帧检查眼、眉与嘴角。'),
    'flow':('后发','第 19 帧。查看后脑、鬓发与发梢。'),
    'flutter':('摆动','第 40 帧。核对层叠裙边和镶条的走向。'),
    'before-hero':('原全身','与全身斜侧对照，检查未修改的部位。'),
    'before-local':('原局部','正面侧光下的原始高光。'),
    'local':('修改后','同镜头比较局部反射与纹样。'),
    'before-turn':('原转面','挥手时的原始反射。'),
    'turn':('修改后转面','挥手时复查反射位置和宽度。'),
    'checker':('UV 格纹','按分件看格纹的方向和拉伸。各分件可独立设置纹理密度。')
}


def framing(view):
    """Orthographic alignment only depends on the two screen axes and scale."""
    if not all(view.get(k) is not None for k in ('angle','ortho_scale','target','frame')):
        return None
    x,y,z=view['target']
    angle=math.radians(view['angle'])
    return [view['angle'],view['frame'],view['ortho_scale'],x*math.cos(angle)+y*math.sin(angle),z]


def variant_entry(folder,base):
    data,look=quality.verified_variant(folder)
    card=quality.read(folder/'design.json')
    def link(file):
        return quote(quality.label(folder/file,base),safe='/:')
    key=data['operation']
    kind={'perform':'表情与跟随','jacket':'外套开启' if look['state']=='on' else '外套关闭',
          'finish':'局部粗糙度','replay':'复用材质调整','undo-finish':'撤回局改'}[key]
    details=[f"{data['visible']} 个可见分件",f"{data['morph_channels']} 条形态通道",
             f"{data['paint']['images']} 张内嵌贴图"]
    if key=='perform':
        details.append('49 帧双层穿插检查通过')
    outcome='副本 · 外观待复核'
    if (folder/'selection.json').exists():
        import selection
        verdict=selection.status(folder)['art_review']
        outcome={'delegated':'副本 · 授权代选','confirmed':'副本 · 本人确认','rejected':'副本 · 已退回'}[verdict]
    return dict(name=card['name']+' · '+kind,metrics=[str(card['height_cm'])+' cm',str(card['heads'])+' 头身'],
                detail=details,traits={},frames={},review=outcome,rig='骨骼往返通过',
                report=link('report.json'),clay=False,checklist=['检查同角度细节与回位，保留上个版本。'],
                geometry=link('rig-report.json'),views={k:link(k+'.png') for k in data['views'] if k in LABELS},
                viewer=link('viewer.html') if (folder/'viewer.html').is_file() else None)


def entry(folder, base):
    folder=folder.resolve()
    if (folder/'variant.json').is_file():
        return variant_entry(folder,base)
    status=quality.state(folder)
    data=quality.read(folder/'report.json')
    card=quality.read(folder/'design.json') if (folder/'design.json').exists() else {}
    info=quality.read(folder/'clay.json') if (folder/'clay.json').exists() else {}
    dims=data.get('measurements') or {}
    traits=dims.get('traits',{})
    def link(file):
        return quote(quality.label(folder/file,base),safe='/:')
    def pretty(number):
        return f'{number:g}'
    metrics=[f"{pretty(dims['height_cm'])} cm",f"{pretty(dims['heads'])} 头身"] if dims else []
    for key,name in [('shoulder_joints_cm','肩距'),('hip_height_cm','髋高'),('arm_length_cm','臂长')]:
        if key in traits:
            metrics.append(f'{name} {traits[key]:.1f} cm')
    if status.get('art'):
        from art_direction import NAMES
        metrics.append(NAMES[status['art']['route']]+' · '+status['art']['target'])
    phase=status['rejected'] or status['pending']
    title=quality.STAGES[phase][0] if phase else ''
    review=('退回 · ' if status['rejected'] else '待审 · ')+title if title else (
        '六项已复核' if status['delivery']=='review_complete' else '前三项已复核')
    if not status['evidence_ready']:
        review='检查未通过，展开查看原因'
    rig='骨骼往返通过' if status['technical']=='pass' else '骨骼往返未测'
    detail=[]
    if info and 'meshes' in info:
        detail=[f"{info['meshes']} 个网格",f"{info['vertices']:,} 个编辑顶点",
                f"{info['with_uv']} 个网格带 UV"]
    if 'blink_geometry' in info:
        eyes=info.get('blink_geometry') or {}
        frames=len(eyes.get('frames',{}))
        detail.append(f'双眼开合与贴合通过 · {frames} 个时点' if eyes.get('status')=='pass' else '双眼开合待复查')
    if 'gaze_form' in info:
        sight=info.get('gaze_form') or {}
        frames=len(sight.get('frames',{}))
        detail.append(f'双眼视线与分层通过 · {frames} 个时点' if sight.get('status')=='pass' and
                      status['evidence_ready'] else '双眼视线待复核')
    if 'construction' in info:
        record=info['construction']
        pieces=record['parts']
        detail.extend([f"{pieces.get('hair',0)} 个头发部件",f"{len(record['paired_span_mm'])} 件双层衣片"])
        seams=[item['max_mm'] for pose in record.get('poses',{}).values()
               for item in pose.get('armholes',{}).values()]
        if seams:
            detail.append(f"袖窿最大间隙 {max(seams):.4f} mm")
        detail.append('结构抽查通过' if record['status']=='pass' and status['evidence_ready'] else '结构待复核')
    if 'relief' in info and info['relief'].get('high'):
        layer=info['relief']
        detail.extend([f"人体三级高雕 {layer['high']:,} 点",f"一级动作层 {layer['low']:,} 点",
                       f"较光滑底面偏移超过 0.03 mm 的点有 {layer['moved']:,} 个"])
    cameras = info.get('views', {})
    frames = {k:framing(v) for k,v in cameras.items()} if isinstance(cameras,dict) else {}
    return dict(name=card.get('name') or folder.name,metrics=metrics,detail=detail,
                traits=traits,frames=frames,
                review=review,rig=rig,report=link('report.json'),clay=bool(info),
                checklist=status['blockers']+list(status['next_checks'].values()),
                geometry=link('clay.json') if info else link('rig-report.json'),
                views={k:link(k+'.png') for k in data['views'] if k in LABELS},
                viewer=link('viewer.html') if (folder/'viewer.html').is_file() else None)


def build(folders,out,labels=None,*,links=()):
    entries=[entry(d,out.parent.resolve()) for d in folders]
    if labels:
        if len(labels)!=len(entries):raise ValueError('One label per folder required')
        for item,name in zip(entries,labels):item['name']=name
    shared={k:v for k,v in LABELS.items() if all(k in rec['views'] for rec in entries)}
    if not shared:
        raise ValueError('No shared views, render the models first')
    if len({item['clay'] for item in entries})!=1:
        raise ValueError('Compare clay to clay or color to color')
    # Model names can contain arbitrary markup. Keep them in JSON and textContent.
    related=[(quote(quality.label(p.resolve(),out.parent.resolve()),safe='/:'),text) for p,text in links]
    payload=json.dumps(dict(entries=entries,views=shared,related=related,stages=[x[0] for x in quality.STAGES.values()]),
                       ensure_ascii=False).replace('<',r'\u003c')
    css=(Path(__file__).resolve().parents[1]/'assets'/'pearl.css').read_text('utf8')
    page=PAGE.replace('</style>',css+'</style>').replace('__DATA__',payload)
    if len(entries)==1:
        import review_room
        page=review_room.gallery(page,folders[0].resolve(),entries[0],LABELS,out.parent.resolve())
    with out.open('x',encoding='utf8') as f:
        f.write(page)


PAGE="""<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Character Atelier · 角色审阅</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f0e8;color:#172c34;font:15px/1.6 'Microsoft YaHei',sans-serif}
main{max-width:1440px;width:94%;margin:auto;padding:26px 0}header,nav,footer,.row{display:flex;align-items:center;justify-content:space-between;gap:9px;flex-wrap:wrap}
header{border-bottom:1px solid #a4aba4;padding-bottom:12px}small{font:12px Georgia,serif;letter-spacing:.21em;color:#925630}
h1,h2,p{margin:0}h1{font:600 clamp(21px,2.7vw,35px)/1.4 'Songti SC',SimSun,serif;letter-spacing:.07em}h2{font:normal 28px/1.3 Georgia,serif}
nav{justify-content:start;gap:5px;padding:13px 0 8px}button,a{color:inherit;font:inherit;cursor:pointer}a{color:#195b57;text-underline-offset:4px}
button{border:1px solid #c4c5bc;padding:6px 12px;background:none;border-radius:4px}
button:hover{border-color:#125e56}button[aria-pressed=true]{background:#164b46;color:#fff;border-color:#164b46}
#related{display:flex;gap:8px 20px;flex-wrap:wrap;font-size:13px}#related:not(:empty){margin-top:10px}
#tip{color:#675445;font-size:14px;margin:0 0 12px}
#grid{display:flex;justify-content:center;align-items:flex-start;flex-wrap:wrap;gap:15px}
article{flex:1 1 245px;max-width:min(100%,58vh);min-width:0}article[hidden]{display:none}
img{width:100%;display:block;aspect-ratio:5/6;object-fit:contain;cursor:zoom-in;border-radius:4px;background:#454c52}
.row{margin:8px 0}article p,footer,article a,article span{font-size:13px}article p{color:#465557}article span{color:#924824}
details{border-top:1px solid #c4c5bc;margin-top:10px;padding-top:8px;font-size:13px}summary{cursor:pointer;color:#195b57}details p{margin:5px 0}.datum{display:inline-block;font-style:normal;margin-right:12px}
footer{padding-top:13px;border-top:1px solid #c4c5bc;margin-top:20px;color:#57605e}
dialog{padding:0;border:none;background:transparent;max-width:98vw;max-height:98vh}dialog::backdrop{background:#12232ee8}
dialog img{height:95dvh;max-width:94vw;cursor:zoom-out}#select{display:flex;flex-wrap:wrap;gap:5px}
#grid[hidden],#pair[hidden]{display:none}
#pair{max-width:810px;margin:0 auto}#pair .row{justify-content:center}
#pair select{background:#fffdf6;border:1px solid #bbbbb1;border-radius:4px;color:inherit;font:inherit;max-width:32%;padding:5px}
#split{width:min(100%,53vh);margin:auto;position:relative;overflow:hidden;--cut:50%;cursor:ew-resize;touch-action:pan-y}
#split img{pointer-events:none;user-select:none}#left{position:absolute;inset:0;clip-path:inset(0 calc(100% - var(--cut)) 0 0)}
#split:after{content:"";position:absolute;inset:0 auto 0 var(--cut);width:2px;background:#fff9dd;box-shadow:0 0 3px #253333}
#position{display:block;margin:6px auto;width:min(100%,53vh);accent-color:#164b46}
#framing,#difference{font-size:14px;text-align:center}#framing{color:#805234}#difference{font-variant-numeric:tabular-nums}
@media(min-width:826px){#grid.four:not(.single) article{flex:0 1 calc((100% - 45px)/4)}}
@media(max-width:825px){#grid{gap:10px}article{flex:0 1 calc((100% - 10px)/2)}#grid.single article,article:only-child{flex-basis:100%}}
@media(max-width:690px){main{padding-top:12px}article span{font-size:12px}button{font-size:13px;padding:6px 9px}h2{font-size:22px}.row{gap:4px}article p,footer{font-size:12px}}
</style>
<main><header><div><small>CHARACTER ATELIER　 /　 REVIEW</small><h1 id="title"></h1></div><div class="row"><div id="select"></div><button id="wipe" aria-pressed="false" hidden>拖动对比</button></div></header>
<div id="related"></div>
<nav aria-label="同步切换视角"></nav><p id="tip" aria-live="polite"></p><section id="grid"></section>
<section id="pair" aria-label="同视角对比" hidden>
<div class="row">左<select id="a" aria-label="左侧版本"></select><button id="swap">互换</button>右<select id="b" aria-label="右侧版本"></select></div>
<div id="split"><img id="right" alt=""><img id="left" alt=""></div>
<input id="position" aria-label="左侧画面占比" type="range" min="0" max="100" value="50">
<p id="difference"></p><p id="framing"></p></section>
<footer><div id="flow"></div><div>审阅页保存生成时的状态。选择图片可放大，方向键可切换视角。</div></footer></main>
<dialog aria-label="放大查看"><img alt="放大查看"></dialog>
<script>
const data=__DATA__, $=s=>document.querySelector(s), keys=Object.keys(data.views);
const add=(parent,tag,txt='')=>{const e=document.createElement(tag);e.textContent=txt;parent.append(e);return e};
$('#title').textContent=data.entries[0].clay?'白模审阅':'材质候选审阅';
$('#flow').textContent=data.stages.join('　/　');
for(const [url,title] of data.related)add($('#related'),'a',title).href=url;
if(data.entries.length===4)$('#grid').classList.add('four');
let view=keys.includes(location.hash.slice(1))?location.hash.slice(1):(keys.includes('front')?'front':keys[0]), zoom=0;
const dlg=$('dialog'), large=$('dialog img');
dlg.onclick=()=>dlg.close();
const cards=data.entries.map((rec,i)=>{
 const el=add($('#grid'),'article'),img=add(el,'img'),row=add(el,'div');row.className='row';
 img.tabIndex=0;img.setAttribute('role','button');
 function open(){zoom=i;large.src=img.src;large.alt=img.alt;dlg.showModal()}
 img.onclick=open;img.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();open()}};
 add(row,'h2',rec.name);add(row,'span',rec.review);
 for(const arr of [rec.metrics,rec.detail])if(arr.length){
  const line=add(el,'p');arr.forEach(txt=>add(line,'em',txt).className='datum')
 }
 const ops=add(el,'div');ops.className='row';
 add(ops,'p',rec.rig);add(ops,'a','报告').href=rec.report;
 if(rec.viewer)add(ops,'a','旋转查看').href=rec.viewer;
 const detail=add(el,'details');add(detail,'summary','本阶段检查项');
 rec.checklist.forEach(t=>add(detail,'p',t));add(detail,'a',rec.clay?'网格与机位记录':'骨骼检查记录').href=rec.geometry;
 return {el,img,rec};
});
const pair=$('#pair'), wipe=$('#wipe'), a=$('#a'), b=$('#b'), slider=$('#position'), split=$('#split');
function overlay(){
 if(pair.hidden)return;
 const first=cards[+a.value].rec, second=cards[+b.value].rec;
 for(const [id,rec] of [['#left',first],['#right',second]]){
  $(id).src=rec.views[view];$(id).alt=rec.name+' · '+data.views[view][0];
 }
 const f=first.frames[view],g=second.frames[view];
 const match=f&&g&&f[0]===g[0]&&f[1]===g[1]&&f.slice(2).every((v,i)=>Math.abs(v-g[i+2])<=f[2]*1e-5);
 $('#framing').textContent=match?'正交取景与帧号一致。可直接拖动画面。':
  (f&&g?'取景或帧号不同，请按实测尺寸比较。':'缺少机位记录，画面可能未对齐。');
 const labels=['face','cheek','profile','halfblink','blink','nape'].includes(view)?
    {jaw_cm:'下颌宽',eye_height_cm:'眼白高',mouth_width_cm:'嘴宽'}:
    {shoulder_joints_cm:'肩距',hip_height_cm:'髋高',arm_length_cm:'臂长',ankle_span_cm:'踝距'};
 const diff=[];
 for(const [key,name] of Object.entries(labels)){
  const delta=second.traits[key]-first.traits[key];
  if(Number.isFinite(delta))diff.push(name+' '+(delta>=.005?'+':'')+(Math.abs(delta)<.005?0:delta).toFixed(2)+' cm');
 }
 $('#difference').textContent=diff.length?'静置尺寸（右减左）　'+diff.join('　'):'';
}
function togglePair(on){
 pair.hidden=!on;$('#grid').hidden=on;wipe.setAttribute('aria-pressed',on);
 wipe.textContent=on?'返回并排':'拖动对比';overlay();
}
if(cards.length>1){
 wipe.hidden=false;wipe.onclick=()=>togglePair(pair.hidden);
 for(const s of [a,b]){
  cards.forEach((c,i)=>add(s,'option',c.rec.name).value=i);
  s.onchange=()=>{if(a.value===b.value)(s===a?b:a).value=(+s.value+1)%cards.length;overlay()};
 }
 b.value=1;
 $('#swap').onclick=()=>{[a.value,b.value]=[b.value,a.value];overlay()};
 slider.oninput=()=>split.style.setProperty('--cut',slider.value+'%');
 function drag(e){
  const box=split.getBoundingClientRect();
  slider.value=100*(e.clientX-box.left)/box.width;slider.oninput();
 }
 split.onpointerdown=e=>{split.setPointerCapture(e.pointerId);drag(e)};
 split.onpointermove=e=>{if(split.hasPointerCapture(e.pointerId))drag(e)};
 const options=['全部',...data.entries.map(r=>r.name)];
 options.forEach((name,i)=>{const b=add($('#select'),'button',name);b.setAttribute('aria-pressed',i===0);
 b.onclick=()=>{togglePair(false);for(const x of $('#select').children)x.setAttribute('aria-pressed',x===b);
 $('#grid').classList.toggle('single',i>0);cards.forEach((c,j)=>c.el.hidden=i>0&&j!==i-1)}});
}
const switchLook=add($('#select').parentElement,'button');
switchLook.hidden=true;
function show(key){
 const preview=key.startsWith('toon_');
 const neutral=keys.includes('screen_pose')?'screen_pose':'screen_rest';
 const peer=key==='toon_screen'?neutral:key===neutral?'toon_screen':preview?key.slice(5):'toon_'+key;
 switchLook.hidden=!keys.includes(peer);
 switchLook.textContent=preview?'对照同角度白模':'同角度看明暗与描边';
 switchLook.onclick=()=>show(peer);
 view=key;for(const b of $('nav').children)b.setAttribute('aria-pressed',b.dataset.view===key);
 $('#tip').textContent=data.views[key][1];
 cards.forEach(({img,rec})=>{img.src=rec.views[key];img.alt=rec.name+' · '+data.views[key][0]});
 if(dlg.open){large.src=cards[zoom].img.src;large.alt=cards[zoom].img.alt}
 overlay();
}
keys.forEach(k=>{const b=add($('nav'),'button',data.views[k][0]);b.dataset.view=k;b.onclick=()=>show(k)});
document.onkeydown=e=>{if(e.key==='Escape'&&!pair.hidden)togglePair(false);
 if(e.target.matches('select,input'))return;
 if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();
 show(keys[(keys.indexOf(view)+(e.key==='ArrowLeft'?-1:1)+keys.length)%keys.length])}};
show(view);
</script></html>"""


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders',nargs='+',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--label',action='append',help='One per folder, in input order')
    args=parser.parse_args()
    build(args.folders,args.out,args.label)
