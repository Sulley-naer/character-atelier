"""Measure the evaluated face, eye margins and linework in head space."""
from math import isfinite
from blink_review import FRAMES

SCHEMA='atelier-face-1'
ISOLATED={'skin_form','skin_profile','skin_lips'}
DETAILS={'lid_open':1.,'lid_half':17.5,'lid_shut':19.}
VIEWS=ISOLATED|DETAILS.keys()
PARTS={f'SM_{name}.{side}' for side in 'LR'
       for name in ('UpperRim','LowerRim','Lash','Wing','Waterline','Lid')}
CORRECTIONS={'SlideEarly':(17,21),'SlideLate':(18,20)}
LAYERS=PARTS|{f'SM_{name}.{side}' for side in 'LR' for name in (
    'White','Eye','Iris','Halo','Pupil','Star','Glint','Fleck0','Fleck1','Fleck2')}


def correctives(tracks,required=False):
    """Check every exported corrective sample, including negative space."""
    curves={k:v for k,v in tracks.items() if k.rsplit('/',1)[-1] in CORRECTIONS}
    if not curves and not required and not any(k.startswith(('SM_UpperRim.','SM_LowerRim.')) for k in tracks):
        return set()
    if (curves.keys()!={name+'/'+kind for name in LAYERS for kind in CORRECTIONS}
            or not {name+'/Blink' for name in LAYERS}<=tracks.keys()):
        raise ValueError('Incomplete eye slide channels')
    for path,values in curves.items():
        peaks=CORRECTIONS[path.rsplit('/',1)[-1]]
        if not isinstance(values,(list,tuple)) or len(values)!=49 or any(not valid(v,int(i in peaks)-.000002,int(i in peaks)+.000002)
                                  for i,v in enumerate(values,1)):
            raise ValueError('Invalid eye slide samples '+path)
    return set(curves)


BANDS={'upper_lip':(.0015,.045),'lower_lip':(.0015,.045),
       'nose_tip':(.009,.14),'left_ala':(.0006,.035),'right_ala':(.0006,.035),
       'chin':(.002,.09),'mouth_ink':(-.001,.008)}


STROKES={'SM_Brow.L':.008,'SM_Brow.R':.008,'SM_Mouth':.005,'SM_Lip':.003,'SM_Nose':.003}


def stroke_issues(rows):
    """Check all five stroke centres independently of the expression peaks."""
    if not isinstance(rows,dict) or rows.keys()!={str(i) for i in range(1,50)}:
        return ['缺少逐帧眉、鼻、唇检查']
    errors=[]
    for frame,row in rows.items():
        if not isinstance(row,dict) or row.keys()!=STROKES.keys():
            errors.append('缺少眉、鼻、唇线 '+frame)
            continue
        for name,limit in STROKES.items():
            d=row[name]
            if (not isinstance(d,list) or len(d)!=2 or not valid(d[0],.0001,limit)
                    or not valid(d[1],d[0],limit)):
                errors.append('眉鼻唇线未贴合 '+frame+' '+name)
    return errors


def strokes(scene,card,whites=None):
    """Ray-test ring centres in head coordinates on the animated, evaluated mesh."""
    import bpy
    import numpy as np
    from mathutils.bvhtree import BVHTree
    first,sub=scene.frame_current,scene.frame_subframe
    rig=scene.objects['SM_Face'].find_armature()
    unit=.01*card['height_cm']/card['heads']
    rows={}
    try:
        for frame in range(1,50):
            scene.frame_set(frame)
            deps=bpy.context.evaluated_depsgraph_get()
            arm=rig.evaluated_get(deps)
            local=arm.data.bones['head'].matrix_local @ (
                arm.matrix_world @ arm.pose.bones['head'].matrix).inverted()
            def points(name):
                ob=scene.objects[name].evaluated_get(deps)
                mat=np.array(local @ ob.matrix_world)
                coords=np.empty(len(ob.data.vertices)*3,dtype='f')
                ob.data.vertices.foreach_get('co',coords)
                return (coords.reshape(-1,3)@mat[:3,:3].T+mat[:3,3])/unit
            if frame==1:
                polys=[p.vertices[:] for p in scene.objects['SM_Face'].evaluated_get(deps).data.polygons]
            skin=BVHTree.FromPolygons(points('SM_Face').tolist(),polys)
            if whites is not None:
                exposed=whites[str(frame)]={}
                for side in 'LR':
                    name='SM_White.'+side
                    gaps=[]
                    for x,y,z in points(name):
                        hit=skin.ray_cast((x,-2,z),(0.,1.,0.),4.)[0]
                        if hit is not None:
                            gaps.append(hit.y-y)
                    if len(gaps)==451 and np.isfinite(gaps).all():
                        exposed[name]=[len(gaps),round(float(min(gaps)),9),round(float(max(gaps)),9)]
            row=rows[str(frame)]={}
            for name in STROKES:
                ob=scene.objects.get(name)
                if not ob or ob.hide_render or not ob.visible_get():
                    continue
                gaps=[]
                for x,y,z in points(name).reshape(-1,8,3).mean(1):
                    hit=skin.ray_cast((x,-2,z),(0.,1.,0.),4.)[0]
                    if hit is None:
                        raise ValueError('Missing skin under '+name)
                    gaps.append(hit.y-y)
                if gaps and np.isfinite(gaps).all():
                    row[name]=[round(float(min(gaps)),7),round(float(max(gaps)),7)]
    finally:
        scene.frame_set(first,subframe=sub)
    return rows


def measure(scene,card):
    import bpy
    import numpy as np
    from mathutils.bvhtree import BVHTree
    from face_form import mouth_line
    first,sub=scene.frame_current,scene.frame_subframe
    face=scene.objects['SM_Face']
    rig=face.find_armature()
    unit=.01*card['height_cm']/card['heads']
    chin=card['heads']-1
    report=dict(schema=SCHEMA,features={},frames={},
                scope='Facial relief, lid margins and lash sections in chin-to-crown lengths. '
                      'No likeness score, gaze, speech or hair assessment.')
    try:
        for when in FRAMES:
            f=float(when)
            scene.frame_set(int(f),subframe=f-int(f))
            deps=bpy.context.evaluated_depsgraph_get()
            arm=rig.evaluated_get(deps)
            local=arm.data.bones['head'].matrix_local @ (
                arm.matrix_world @ arm.pose.bones['head'].matrix).inverted()
            def points(name):
                ob=scene.objects[name].evaluated_get(deps)
                mat=np.array(local @ ob.matrix_world)
                coords=np.empty(len(ob.data.vertices)*3,dtype='f')
                ob.data.vertices.foreach_get('co',coords)
                return (coords.reshape(-1,3)@mat[:3,:3].T+mat[:3,3])/unit-(0,0,chin)
            vertices=points(face.name)
            polygons=face.evaluated_get(deps).data.polygons
            tree=BVHTree.FromPolygons(vertices.tolist(),[p.vertices[:] for p in polygons])
            def depth(x,z):
                hit=tree.ray_cast((x,-1.5,z),(0.,1.,0.),3.)[0]
                if hit is None:
                    raise ValueError('Missing face under a facial landmark')
                return -hit.y
            if when=='1':
                # Subtract the slow slope across the lip plane before testing
                # the protrusion of each lip relative to the mouth groove.
                shape=report['features']
                half=.078*card['identity']['mouth_width']
                samples=[]
                for u in (-.31,0,.31):
                    x=half*u
                    z=mouth_line(card,u)
                    mid=depth(x,z)
                    slope=(depth(x,z+.033)-depth(x,z-.033))/.066
                    samples.append([depth(x,z+h)-mid-slope*h for h in (.011,-.013)])
                for j,k in enumerate(('upper_lip','lower_lip')):
                    shape[k]=round(float(min(pair[j] for pair in samples)),7)
                shape['nose_tip']=round(depth(0,.298)-depth(0,.248),7)
                for sign,k in ((1,'left_ala'),(-1,'right_ala')):
                    x=sign*.029*card['face_form']['nose_wing']
                    shape[k]=round((depth(x,.28)+depth(x,.258))*.5-depth(x,.269),7)
                shape['chin']=round(depth(0,.061)-.5*(depth(0,.022)+depth(0,.100)),7)
                # Each section centre should be just outside the mouth groove.
                ink=points('SM_Mouth').reshape(-1,8,3).mean(1)
                gaps=[-y-depth(x,z) for x,y,z in ink]
                shape['mouth_ink']=round(float(min(gaps)),7)
                shape['ink_max']=round(float(max(gaps)),7)
            row=report['frames'][when]={}
            slides=report.setdefault('slides',{}).setdefault(when,{})
            for name in sorted(LAYERS):
                obj=scene.objects.get(name)
                keys=obj.data.shape_keys if obj and not obj.hide_render and obj.visible_get() else None
                if keys:
                    for kind in CORRECTIONS:
                        key=keys.key_blocks.get(kind)
                        if key and not key.mute:
                            slides[name+'/'+kind]=round(key.value,6)
            for side in 'LR':
                white=points('SM_White.'+side).reshape(11,41,3)
                for label in ('UpperRim','LowerRim','Lash','Wing','Waterline','Lid'):
                    name='SM_'+label+'.'+side
                    ob=scene.objects.get(name)
                    if not ob or ob.hide_render or not ob.visible_get():
                        continue
                    keys=ob.data.shape_keys
                    key=keys.key_blocks.get('Blink') if keys else None
                    if not key or key.mute:
                        continue
                    p=points(name)
                    entry=row[name]=dict(weight=round(key.value,6),vertices=len(p))
                    if label.endswith('Rim'):
                        if len(p)!=9*49:
                            continue
                        edge=p.reshape(9,49,3)
                        inner,outer=edge[0],edge[-1]
                        high=label=='UpperRim'
                        ref=white[-1 if high else 0]
                        order=ref[:,0].argsort()
                        # Ignore only the short end caps for z interpolation.
                        # The corner positions still have to match in x.
                        curve=np.interp(inner[:,0],ref[order,0],ref[order,2])
                        error=max(abs(inner[:,2]-curve)[2:-2].max(),
                                  abs(inner[:,0].min()-ref[:,0].min()),
                                  abs(inner[:,0].max()-ref[:,0].max()))
                        span=(outer[:,2]-inner[:,2])*(1 if high else -1)
                        front=[-y-depth(x,z) for x,y,z in inner]
                        back=[-y-depth(x,z) for x,y,z in outer]
                        entry.update(error=round(float(error),7),span=round(float(span.min()),7),
                                     reveal=round(float(min(front)),7),lift=round(float(max(front)),7),
                                     root=round(float(max(map(abs,back))),7))
                    else:
                        if len(p)%12 or len(p)<60:
                            continue
                        rings=p.reshape(-1,12,3)[2:-2]
                        # Correct for the slope of the face. A flattened lash can
                        # have a large bounding box despite a zero cross section.
                        thickness=rings[:,6,1]-rings[:,0,1]
                        height=np.ptp(rings[:,:,2],axis=1)
                        line=rings.mean(1)
                        d=[-y-depth(x,z) for x,y,z in line]
                        entry.update(section=round(float(thickness.min()),8),
                                     height=round(float(height.min()),8),
                                     reveal=round(float(min(d)),7),lift=round(float(max(d)),7))
    finally:
        scene.frame_set(first,subframe=sub)
    report['blockers']=issues(report)
    report['status']='fail' if report['blockers'] else 'pass'
    return report


def valid(x,low,high):
    return type(x) in (float,int) and isfinite(x) and low<=x<=high


def issues(data):
    if (not isinstance(data,dict) or data.get('schema')!=SCHEMA
            or not isinstance(data.get('frames'),dict) or data['frames'].keys()!=FRAMES.keys()
            or not isinstance(data.get('features'),dict)):
        return ['缺少头脸曲面或动态眼睑检查']
    errors=[]
    slides=data.get('slides')
    if not isinstance(slides,dict) or slides.keys()!=FRAMES.keys():
        errors.append('缺少眼睑贴合修正记录')
    else:
        for when,row in slides.items():
            if not isinstance(row,dict) or row.keys()!={name+'/'+k for name in LAYERS for k in CORRECTIONS}:
                errors.append('眼睑贴合记录不完整 '+when)
                continue
            for path,value in row.items():
                peaks=CORRECTIONS[path.rsplit('/',1)[1]]
                target=.5 if when in ('17.5','20.5') else int(float(when) in peaks)
                if not valid(value,target-.0001,target+.0001):
                    errors.append('眼睑贴合修正不同步 '+when+' '+path)
                    break
    shape=data['features']
    for k,(a,b) in BANDS.items():
        if not valid(shape.get(k),a,b):
            errors.append('检查去描线后的脸部起伏和唇线位置 '+k)
    if not valid(shape.get('ink_max'),-.001,.009) or (
            valid(shape.get('mouth_ink'),-.001,.008) and shape['ink_max']<shape['mouth_ink']):
        errors.append('唇线与皮肤不贴合')
    for frame,expected in FRAMES.items():
        row=data['frames'][frame]
        if not isinstance(row,dict) or row.keys()!=PARTS:
            errors.append('缺少双侧眼睑或睫毛记录 '+frame)
            continue
        for name in sorted(PARTS):
            r=row[name]
            rim='Rim.' in name
            count={'UpperRim':441,'LowerRim':441,'Lash':876,'Wing':300,'Lid':492,'Waterline':684}
            if (not isinstance(r,dict) or type(r.get('vertices')) is not int
                    or r.get('vertices')!=count[name[3:-2]]
                    or not valid(r.get('weight'),expected-.0001,expected+.0001)
                    or not valid(r.get('reveal'),-.0035 if rim else -.001,.019)
                    or not valid(r.get('lift'),r['reveal'],.023)
                    or (rim and (not valid(r.get('error'),0,.0015) or not valid(r.get('span'),.002,.04)
                                 or not valid(r.get('root'),0,.009)))
                    or (not rim and (not valid(r.get('section'),.00001,.014)
                                     or not valid(r.get('height'),.00002,.035)))):
                errors.append(f'复查第 {frame} 帧的眼睑或睫毛 {name}')
    return errors


def view_issues(views,meshes):
    errors=[]
    for name in ISOLATED:
        row=views.get(name)
        if (not isinstance(row,dict) or type(meshes) is not int or meshes<2
                or type(row.get('excluded_meshes')) is not int or row['excluded_meshes']!=meshes-1
                or row.get('frame')!=1 or row.get('isolated')!='SM_Face'):
            errors.append('缺少独立脸部曲面视图 '+name)
    for name,frame in DETAILS.items():
        row=views.get(name)
        if not isinstance(row,dict) or row.get('frame')!=frame:
            errors.append('缺少正确帧的眼睑特写 '+name)
    return errors
