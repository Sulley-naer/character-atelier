"""Sight-line evidence for the optional animated layered eye."""
from math import isfinite
import gaze

SCHEMA='atelier-gaze-1'
VIEWS={'gaze_home':(1,0),'gaze_right':(6,0),'gaze_left':(31,0),'gaze_return':(49,0)}
# Head-local quarter frames throughout the two glances, excluding the independent blink.
SUBFRAMES=tuple(f'{i/4:g}' for a,b in ((3,15),(28,42)) for i in range(a*4,b*4) if i%4)
FRAMES=tuple(f'{v:g}' for v in (1,4,4.5,5,6,9,11,12,13,14,15,28,29,30,30.5,31,34,37,40,42,49))
TRACKS={name+'/'+k for name in gaze.LAYERS for k in gaze.KEYS}


def bounded(x,a,b):
    return type(x) in (int,float) and isfinite(x) and a<=x<=b


def exchange_ok(rig):
    from rig_audit import POSITION_EPS
    s=rig.get('surfaces') if isinstance(rig,dict) else None
    data=s.get('gaze') if isinstance(s,dict) else None
    if not isinstance(data,dict) or data.get('space')!='first-pose head' or data.get('meshes')!=len(gaze.LAYERS):
        return False
    rows=data.get('frame_error_m')
    return (isinstance(rows,dict) and rows.keys()==set(SUBFRAMES)
            and all(bounded(v,0,POSITION_EPS) for v in rows.values()))


def verify_tracks(tracks,required=False):
    keys={k for k in tracks if k.rsplit('/',1)[-1] in gaze.KEYS}
    if not keys and not required:
        return
    if keys!=TRACKS:
        raise ValueError('Incomplete gaze channels')
    expected=[gaze.weights(*gaze.aim(i)) for i in range(1,50)]
    for name in keys:
        vec=tracks[name]
        k=name.rsplit('/',1)[-1]
        if not isinstance(vec,(tuple,list)) or len(vec)!=49 or any(not bounded(x,row[k]-2e-5,row[k]+2e-5) for x,row in zip(vec,expected)):
            raise ValueError('Unexpected gaze weight '+name)


def view_issues(views):
    return ['视线镜位或帧号不符 '+k for k,(frame,angle) in VIEWS.items()
            if not isinstance(views,dict) or not isinstance(views.get(k),dict)
            or not bounded(views[k].get('frame'),frame,frame)
            or not bounded(views[k].get('angle'),angle,angle)]


def issues(data,card=None):
    if not isinstance(data,dict) or data.get('schema')!=SCHEMA:
        return ['缺少视线检查']
    rows=data.get('frames')
    if not isinstance(rows,dict) or rows.keys()!=set(FRAMES):
        return ['缺少视线采样帧']
    if data.get('drivers')!=len(TRACKS) or not bounded(data.get('peak_weight_error'),0,.00002):
        return ['检查双眼控制器和视线驱动']
    if not trim_ok(data.get('trims')):
        return ['检查单眼微调、对侧静止和斜向视线']
    if not isinstance(data.get('settings'),dict) or (card is not None and data['settings']!=settings(card)):
        return ['视线参数与设计卡不符']
    opt=data['settings']
    if set(opt)!={'width','height','catchlight'} or not all(bounded(x,.0001,1.) for x in opt.values()):
        return ['视线幅度无效']
    errors=[]
    for f,row in rows.items():
        if not isinstance(row,dict) or row.keys()!=gaze.LAYERS:
            return ['缺少眼球分层数据 '+f]
        x,z=gaze.aim(float(f))
        for name,r in row.items():
            if not isinstance(r,dict):
                return ['视线数据无效 '+name]
            gloss=name.startswith(('SM_Star.','SM_Glint.'))
            dx=x*opt['width']*(opt['catchlight'] if gloss else 1.)
            dz=z*opt['height']*(opt['catchlight'] if gloss else 1.)
            # Central pupil is not edge-compressed. Other highlights tilt on the cap.
            mid=name.startswith(('SM_Eye.','SM_Iris.','SM_Pupil.'))
            if (not bounded(r.get('x'),dx-.00012 if mid else dx-.004,dx+.00012 if mid else dx+.004)
                    or (mid and not bounded(r.get('z'),dz-.00054,dz+.00054))
                    or not bounded(r.get('z'),-.045,.045)
                    or (dz!=0 and not bounded(r['z']/dz,.1,1.6))
                    or (x==z==0 and (abs(r['x'])>.00003 or abs(r['z'])>.00003))
                    or not bounded(r.get('gap'),.000015,.02)
                    or not bounded(r.get('skin'),.00005,.015)
                    or not bounded(r.get('leak'),0,.00045)
                    or not bounded(r.get('blocked'),0,.00045)
                    or not bounded(r.get('area_ratio'),.36,1.6)
                    or type(r.get('visible')) is not int or not (190 if mid else 0)<=r['visible']<=451
                    or type(r.get('clear')) is not int or r['clear']!=451
                    or type(r.get('overlap')) is not int or not 65<=r['overlap']<=451):
                errors.append('核对眼球朝向、遮挡与分层 '+f+' '+name)
    return errors


def settings(c):
    v=c['gaze_form']
    return dict(width=.0305*c['eye_scale']*v['horizontal'],
                height=.266*.064*c['identity']['eye_open']*c['eye_scale']*v['vertical'],
                catchlight=v['catchlight'])


# The paired clip deliberately avoids many of the corner directions.
# Exercise them on just one eye, including the curvature correctives.
TRIMS={s+'/'+key:(s,x,z) for s in 'LR'
       for key,(x,z) in {**gaze.DIRECTIONS,'Inner':(-.5,.25),'Outer':(.25,-.5)}.items()}


def trim_ok(rows):
    return (isinstance(rows,dict) and rows.keys()==TRIMS.keys() and
            all(isinstance(v,dict) and bounded(v.get('weights'),0,.00002)
                and bounded(v.get('idle'),0,.00003)
                and bounded(v.get('iris'),0,.00012)
                and bounded(v.get('layers'),0,.002) for v in rows.values()))


def trims(scene,card,pairs):
    """Measure both the driven and idle eye in head space. Never key a trim."""
    import bpy
    scene.frame_set(1)
    rig=scene.objects['SM_Face'].find_armature()
    props={k:rig[k] for k in ('GazeX.L','GazeZ.L','GazeX.R','GazeZ.R')}
    unit=.01*card['height_cm']/card['heads']
    opt=settings(card)
    def centres():
        rig.update_tag()
        bpy.context.view_layer.update()
        deps=bpy.context.evaluated_depsgraph_get()
        arm=rig.evaluated_get(deps)
        local=arm.data.bones['head'].matrix_local @ (arm.matrix_world @ arm.pose.bones['head'].matrix).inverted()
        out={}
        for name in sorted(gaze.LAYERS):
            ev=scene.objects[name].evaluated_get(deps)
            p=(local @ ev.matrix_world @ ev.data.vertices[225].co)/unit
            if not all(map(isfinite,p)):
                raise ValueError('Invalid eye centre '+name)
            out[name]=p
        return out
    rows={}
    try:
        for k in props:
            rig[k]=0.
        base=centres()
        rest=gaze.weights(0,0)
        for label,(side,x,z) in TRIMS.items():
            for k in props:
                rig[k]=float((x if k.startswith('GazeX') else z) if k.endswith(side) else 0)
            where=centres()
            weights=gaze.weights(x,z)
            errors=dict(weights=0.,idle=0.,iris=0.,layers=0.)
            for (name,k),(key,curve) in pairs.items():
                if not curve.driver.is_valid or not isfinite(key.value):
                    raise ValueError('Bad trim driver '+name+'/'+k)
                target=weights if name.endswith(side) else rest
                errors['weights']=max(errors['weights'],abs(key.value-target[k]))
            for name,p in where.items():
                d=p-base[name]
                if not name.endswith(side):
                    errors['idle']=max(errors['idle'],d.length)
                    continue
                gain=opt['catchlight'] if name.startswith(('SM_Glint.','SM_Star.')) else 1.
                dx=abs(d.x-x*opt['width']*gain)
                errors['layers']=max(errors['layers'],dx)
                if name.startswith(('SM_Iris.','SM_Eye.','SM_Pupil.')):
                    errors['iris']=max(errors['iris'],dx,abs(d.z-z*opt['height']))
            rows[label]=errors
        return rows
    finally:
        for k,v in props.items():
            rig[k]=v
        rig.update_tag()
        bpy.context.view_layer.update()


def measure(scene,card):
    import occlusion_review
    first,sub=scene.frame_current,scene.frame_subframe
    peak=0.
    pairs={}
    for name in sorted(gaze.LAYERS):
        keys=scene.objects[name].data.shape_keys
        for k in gaze.KEYS:
            block=keys.key_blocks[k]
            curve=keys.animation_data.drivers.find(block.path_from_id('value'))
            if not curve or curve.mute or block.mute or not curve.driver.is_simple_expression:
                raise ValueError('Disabled gaze driver '+name+'/'+k)
            pairs[(name,k)]=(block,curve)
    try:
        for i in range(1,50):
            scene.frame_set(i)
            ref=gaze.weights(*gaze.aim(i))
            for (name,k),(key,curve) in pairs.items():
                if not curve.driver.is_valid or not isfinite(key.value):
                    raise ValueError('Invalid gaze driver '+name+'/'+k)
                peak=max(peak,abs(key.value-ref[k]))
        geometry=occlusion_review.measure(scene,card,sight=FRAMES)
        individual=trims(scene,card,pairs)
    finally:
        scene.frame_set(first,subframe=sub)
    result=dict(schema=SCHEMA,settings=settings(card),trims=individual,frames={},drivers=len(pairs),peak_weight_error=peak)
    for f in FRAMES:
        row=result['frames'][f]={}
        for name in sorted(gaze.LAYERS):
            v=geometry[f][name]
            start=geometry['1'][name]
            row[name]=dict(x=v['center'][0]-start['center'][0],z=v['center'][1]-start['center'][1],
                           gap=v['layer_gap'],skin=v['min_depth'],visible=v['visible'],
                           blocked=v['blocked'],leak=v['leak'],clear=v['clear'],overlap=v['overlap'],
                           area_ratio=v['area']/max(start['area'],1e-12))
    result['blockers']=issues(result,card)
    result['status']='fail' if result['blockers'] else 'pass'
    return result
