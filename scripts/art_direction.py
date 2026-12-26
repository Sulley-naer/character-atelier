"""Versioned art-direction checks shared by intake, Blender and portable reviews."""
import re

QUESTION='你想让成品看起来更像哪一种？有清楚明暗和轮廓线的动画、柔和渐变的插画、有光泽的实体手办，还是另一种效果？也可以指定一张图作为画风标准。'
NAMES={'cel':'三渲二','soft':'柔光插画','figure':'手办质感','custom':'其他指定画风'}
PREVIEWS={'toon_front':'front','toon_face':'face','toon_cheek':'cheek','toon_profile':'profile'}
STEPS={
    'cel':{
        'form':'同机位对照白模和试渲，检查刘海压眼、轮廓线和侧脸',
        'sculpt':'转面看鼻唇阴影和发束分组，去掉干扰明暗分区的小起伏',
        'topology':'检查法线接缝、描边边界和关节弯曲后的线条连续性',
        'surface':'对照目标图和实际材质，观察眼线与刘海的遮挡、发束高光分组、布料与硬件反光差别，注明部位和灯光',
        'rig':'用 wave 或 blink 等实际视图复查刘海遮眼、发束滞后、暗面跳变与描边闪动，另测转头与回位',
        'final':'按约定环境分别观察近景和实际游玩或展示距离，查色阶、线宽与身份特征。试渲不能证明引擎效果'},
    'soft':{
        'form':'对照脸颊、下颌和发型的大轮廓与柔和转折',
        'sculpt':'检查鼻颊过渡和衣褶体积，避免生硬转折',
        'topology':'转面和弯曲时检查曲面渐变、平滑接缝和高光连续性',
        'surface':'换光检查脸部渐变、发束亮带和衣料明度层次',
        'rig':'转头和回位时检查五官、柔和暗部和关节连续性',
        'final':'在目标远近景下核对轮廓、柔和色阶与插画参考'},
    'figure':{
        'form':'旋转检查侧背体积、发梢厚度和衣片间隙',
        'sculpt':'核对硬边倒角、手指间隙和实体接合处',
        'topology':'检查轮廓连续性、薄片、接缝和反光断裂',
        'surface':'换光检查皮肤、发束、布料和配件的光泽差异',
        'rig':'按约定姿态或转台范围检查部件遮挡、贴合和高光滑动',
        'final':'按目标镜头转面核对体积与反光。打印可制造性要单独验证'},
    'custom':{
        'form':'按指定画风核对关键比例、剪影和脸部特征',
        'sculpt':'对照约定的细节密度检查局部起伏和边缘处理',
        'topology':'转面检查目标造型的布线、法线及接缝',
        'surface':'按指定目标复核色彩、光照与各部位反射',
        'rig':'检查代表姿态下标志性造型与受光是否保持',
        'final':'按目标环境复核约定的视觉特征与剩余差异'}
}


def valid(art):
    return (isinstance(art,dict) and set(art)=={'route','target'} and
            isinstance(art['route'],str) and art['route'] in NAMES and
            isinstance(art['target'],str) and len(re.sub(r'[\W_]','',art['target']))>=6)


def checks(art,stage):
    if art is None:
        return {}
    if not valid(art):
        raise ValueError('缺少美术方向或可见特征')
    route=art['route']
    instruction=STEPS[route][stage]
    result={'art_'+route:f"{NAMES[route]} · {art['target']}。{instruction}"}
    if stage=='form' and route=='cel':
        result['toon_shadow']='比较正脸、斜侧与侧面试渲的明暗交界、鼻影和眼部遮挡'
    return result


def validate(art,stage,observations,views,resolved):
    """Only accept specific observations tied to rendered views of this revision."""
    if not isinstance(observations,dict) or not isinstance(views,(list,dict,tuple,set)):
        raise ValueError('缺少画风观察或本版视图')
    seen=set()
    for name,prompt in checks(art,stage).items():
        value=observations.get(name)
        view,sep,note=(value[5:] if isinstance(value,str) and value.startswith('pass:') else '').partition('|')
        norm=re.sub(r'[\W_]','',note).casefold()
        if (not sep or view not in views or not resolved(note) or len(norm)<6 or norm in seen or
            norm in {re.sub(r'[\W_]','',s).casefold() for s in (art['target'],prompt,STEPS[art['route']][stage])} or
            re.search('(?:用户|客户|我).{0,4}(?:满意|觉得|喜欢|说好)|觉得好看|想试|有进步|偏离目标|不达标'
                      '|仍有穿插|尚未复核|还需调整|需要修改|looks good|user approved',note,re.I)):
            raise ValueError(f'{name} 需要本版 pass:视图名|实际画风观察')
        if stage=='form' and art['route']=='cel':
            allowed={'toon_front','toon_profile'} if name=='art_cel' else {'toon_face','toon_cheek'}
            if view not in allowed:
                raise ValueError(f'{name} 请引用对应的三渲二试渲图 '+', '.join(sorted(allowed)))
        seen.add(norm)


def review_notes(previous,art,checks):
    # Compare the observation itself, even if the view label has changed.
    notes=list(previous)
    if art is not None:
        for name in ('art_'+art['route'],'toon_shadow'):
            if name in checks:
                note=checks[name].partition('|')[2]
                key=re.sub(r'[\W_]','',note).casefold()
                if key in notes:
                    raise ValueError('本阶段需单独复核画风，请勿复制已使用的观察。')
                notes.append(key)
    return notes


def preview_issues(info):
    """Pair real render metadata with the original neutral cameras."""
    views=info.get('views',{})
    if not isinstance(views,dict):
        return ['缺少三渲二试渲元数据']
    for name,base in PREVIEWS.items():
        v=views.get(name,{})
        source=views.get(base,{})
        if (not isinstance(v,dict) or not isinstance(source,dict) or v.get('preview')!='cel-v1' or
                any(key not in source or v.get(key)!=source[key] for key in ('frame','angle','target','ortho_scale')) or
                not isinstance(v.get('contrast'),(float,int)) or not v['contrast']>=.01):
            return ['三渲二缺少同机位明暗和描边试渲，需重新生成 '+name]
    return []
