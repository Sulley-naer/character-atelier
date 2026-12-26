"""Fixed perspective checks in the disposable clay worker. No dependency on bpy at import."""
import math
import re

LABELS = {
    'screen_rest':('透视 · 静置','对照正交图，检查透视下的比例、轮廓和辨识度。'),
    'screen_pose':('透视 · 动作','与透视静置同机位。查遮挡、出框及动作余量，诊断帧不代表目标动作。'),
    'toon_screen':('透视 · 试渲','同机位对照眼神、发束分组、明暗与线宽。仅为临时试渲。'),
}


def arguments(parser):
    parser.add_argument('--action-test',help='Representative movement and visible risk to check')
    parser.add_argument('--view-angle',type=float,help='Yaw in degrees, 0 front, 90 side, 180 back')
    parser.add_argument('--vfov',type=float,help='Vertical field of view in degrees, 10 to 100')


def requested(args):
    return any(getattr(args,k,None) is not None for k in ('action_test','view_angle','vfov'))


def spec(args, framing, *, rear=False):
    return dict(framing=framing,
                angle=args.view_angle if args.view_angle is not None else (150 if rear else 30),
                vfov=args.vfov if args.vfov is not None else (30 if framing=='portrait' else 40),
                action=args.action_test)


def for_goal(goal,kind,args=None):
    from types import SimpleNamespace
    defaults=SimpleNamespace(action_test=None,view_angle=None,vfov=None)
    rear=bool(re.search('跟拍|追尾|背后|背面|背影|over.the.shoulder',goal.get('purpose') or '',re.I))
    return spec(args or defaults,'portrait' if kind=='portrait' else 'full',rear=rear)


def number(x):
    return type(x) in (int,float) and math.isfinite(x)


def validate(s, dynamic=None):
    if not (isinstance(s,dict) and set(s)=={'framing','angle','vfov','action'}
            and s['framing'] in ('full','portrait') and number(s['angle']) and -180<=s['angle']<=180
            and number(s['vfov']) and 10<=s['vfov']<=100):
        raise ValueError('透视机位需要 full 或 portrait、水平角 -180～180°、垂直视场角 10～100°')
    action=s['action']
    if dynamic or action is not None:
        if (not isinstance(action,str) or len(re.sub(r'[\W_]','',action))<6
                or re.search('未定|待定|随便|看着办|待确认|用户满意|好看就行',action)):
            raise ValueError('制作者用 --action-test 记录一个代表动作和画面风险，例如抬臂时袖口不能盖住下巴。')


def prompts(screen):
    if not screen:
        return {}
    s=screen['spec']
    validate(s)
    checks={'screen_rest':'对照正交图和固定透视图，说明观看角度下的比例、剪影和角色辨识度'}
    if s['action']:
        checks['screen_pose']=('对照静置与第 '+str(screen['peak'])+' 帧，实测遮挡、关节轮廓和出框风险。'
                               '只认图中动作，诊断挥手不能替代目标动作。'+s['action'])
    if screen['cel']:
        checks['toon_screen']='对照同帧透视白模，检查发束分组、眉眼可读性和轮廓线粗细'
    return checks


def frame_for(screen,name):
    return screen['first'] if name=='screen_rest' or screen['peak'] is None else screen['peak']


def verify(info, screen):
    """Tie actual shot metadata to the approved task, frame samples and frozen comparisons."""
    goal=info.get('model_goal') or {}
    if not screen:
        if 'screen' in goal or 'screen' in info or LABELS.keys() & info['views'].keys():
            raise ValueError('缺少固定透视机位记录，请重新生成本版预览')
        return
    s=screen['spec']
    required=prompts(screen)
    target=screen['target']
    if not (screen==info.get('screen') and ('screen' not in goal or s==goal['screen'])
            and type(screen['cel']) is bool and (not goal.get('art') or screen['cel']==(goal['art']['route']=='cel'))
            and isinstance(target,list) and len(target)==3 and all(map(number,target))
            and number(screen['distance']) and screen['distance']>0 and type(screen['first']) is int
            and screen['first']==info['views']['front']['frame']
            and (screen['peak'] is None if not s['action'] else
                 type(screen['peak']) is int and screen['peak']==info.get('motion_frame')!=screen['first'])
            and set(required)==LABELS.keys() & info['views'].keys()):
        raise ValueError('透视机位、动作帧或试渲与本版记录不符')
    for name in required:
        v=info['views'][name]
        if not (v.get('projection')=='PERSP' and v.get('target')==target and v.get('distance')==screen['distance']
                and v.get('vfov')==s['vfov'] and v.get('angle')==s['angle']
                and v.get('frame')==frame_for(screen,name)
                and v.get('preview')==('cel-v1' if name=='toon_screen' else None)
                and number(v.get('contrast')) and v['contrast']>=.01):
            raise ValueError('固定透视图机位、姿势或内容不符 '+name)


def render(scene, folder, report, s, locked, frame, center, scale, face, face_scale, cel):
    import bpy
    from mathutils import Vector
    from mesh_review import pixels
    validate(s)
    first=report['first']
    peak=report['motion_frame'] if s['action'] else None
    if s['action'] and (peak is None or first==peak):
        raise ValueError('代表动作需要不同于静置的有效动作帧')
    target,extent=(face,face_scale) if s['framing']=='portrait' else (center,scale)
    tangent=math.tan(math.radians(s['vfov'])/2)
    # Fit once. Never re-centre on a moving extremity or on a revised face.
    distance=extent*(.5/tangent+.2)
    screen=locked or dict(spec=s,first=first,peak=peak,target=list(target),distance=distance,cel=cel)
    if (s,first,peak,cel)!=(screen['spec'],screen['first'],screen['peak'],screen['cel']):
        raise ValueError('迭代时请保留透视机位、动作帧及画风')
    report['screen']=screen
    target=Vector(screen['target'])
    camera=scene.camera
    original=camera.data
    camera.data=original.copy()
    try:
        def capture(name):
            scene.frame_set(frame_for(screen,name))
            frame(target,s['angle'],scale)
            cam=camera.data
            cam.type='PERSP'
            cam.sensor_fit='VERTICAL'
            cam.lens=cam.sensor_height/(2*tangent)
            direction=(camera.location-target).normalized()
            camera.location=target+direction*screen['distance']
            camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
            scene.render.filepath=str(folder/(name+'.png'))
            if bpy.ops.render.render(write_still=True)!={'FINISHED'}:
                raise RuntimeError('Render failed '+name)
            report['views'][name]=dict(projection='PERSP',distance=screen['distance'],target=list(target),
                angle=s['angle'],vfov=s['vfov'],frame=scene.frame_current,contrast=pixels(scene.render.filepath))
        capture('screen_rest')
        if peak is not None:
            capture('screen_pose')
        if cel:
            from toon_preview import diagnostic
            with diagnostic(scene):
                capture('toon_screen')
            report['views']['toon_screen']['preview']='cel-v1'
    finally:
        camera.data=original
        scene.frame_set(first)
