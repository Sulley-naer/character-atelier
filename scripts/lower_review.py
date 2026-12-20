"""Measure draped trims, lining and independently driven knee sections."""
from math import sin,radians
from sleeve_review import between,grid,rounded
import lower_form as pattern

SCHEMA='atelier-lower-1'
VIEWS={'lower_front':('rest',-23),'lower_back':('rest',151),
       'lower_edge':('rest',-16),'lower_bend':('bend',-63),'lower_reverse':('bend',154)}
COLOUR={'lower_colour':(1,-18),'lower_turn':(1,142)}
KNEES={f'SM_Trousers/KneeFlex.{side}' for side in 'LR'}
ANGLES={'rest':(0,0),'half':(39,39),'bend':(78,78),'left':(39,0),'right':(0,39),'return':(0,0)}




def view_issues(views,count):
    errors=[]
    for key,(pose,angle) in VIEWS.items():
        row=views.get(key)
        if (not isinstance(row,dict) or row.get('pose')!=pose or row.get('angle')!=angle
                or not between(row.get('ortho_scale'),.19,1.55)
                or type(count) is not int or not between(row.get('excluded_meshes'),1,count-1)):
            errors.append('缺少下装裁片、边缘或屈膝特写 '+key)
    return errors


def common(row,outfit,skin=True):
    skirt=outfit in ('haori','orbit')
    if not isinstance(row,dict) or row.get('parts')!=({'haori':6,'orbit':17}.get(outfit,1)):
        return ['下装分件不完整']
    errors=[]
    if not between(row.get('lining_mm'),.38,4.6):
        errors.append('下装内衬厚度异常')
    if not all(type(row.get(k)) is int and row[k]==0 for k in
               (('skin_hits',) if skin else ())+('self_hits','crossings')):
        errors.append('下装或边饰发生穿插')
    if skirt and (row.get('probes')!=2*len(pattern.BINDINGS)*pattern.COLS or
                  not between(row.get('trim_min_mm'),.045,2.2) or
                  not between(row.get('trim_max_mm'),row.get('trim_min_mm'),4.4)):
        errors.append('裙边埋入、悬空或检查不全')
    return errors


def issues(info,card=None):
    if (not isinstance(info,dict) or info.get('schema')!=SCHEMA
            or info.get('outfit') not in ('haori','orbit','trousers','gi','courier')
            or card is not None and info['outfit']!=card.get('outfit')
            or not isinstance(info.get('poses'),dict) or info['poses'].keys()!=ANGLES.keys()):
        return ['下装缺少完整姿势或服装不符']
    skirt=info['outfit'] in ('haori','orbit')
    errors=[]
    if not skirt:
        import re
        keys=info.get('shapes')
        if (not isinstance(keys,dict) or set(keys)!={'L','R'} or
                not all(isinstance(t,dict) and type(t.get('count')) is int and t['count']==3072
                        and isinstance(t.get('sha256'),str) and re.fullmatch('[a-f0-9]{64}',t['sha256'])
                        for t in keys.values()) or keys['L']==keys['R']):
            errors.append('缺少左右独立的膝部补形数据')
    elif 'shapes' in info:
        errors.append('裙装不应包含裤腿补形')
    for name,angles in ANGLES.items():
        row=info['poses'][name]
        if not isinstance(row,dict):
            return ['缺少姿势 '+name]
        errors.extend(e+' '+name for e in common(row,info['outfit']))
        if name=='return' and not between(row.get('return_mm'),0,.005):
            errors.append('下装没有回位')
        if skirt:
            rest=not any(angles)
            if (not between(row.get('drop_mm'),25,1200)
                    or not between(row.get('hem_mm'),0 if rest else 25,.005 if rest else 1200)):
                errors.append('裙摆没有起伏、跟随或回位 '+name)
        else:
            for side,deg in zip('LR',angles):
                leg=row.get(side)
                if not isinstance(leg,dict):
                    return ['缺少裤腿检查 '+name+side]
                value=(sin(radians(deg*.5))/sin(radians(39)))**2
                if (not between(leg.get('flex'),value-.00001,value+.00001)
                        or not between(leg.get('moved_mm'),30 if deg else 0,700 if deg else .005)):
                    errors.append('独立膝部补形与屈膝不同步 '+name+side)
                if (leg.get('count')!=21 or not between(leg.get('min_area'),.89,1.14)
                        or not between(leg.get('max_area'),leg.get('min_area'),1.17)
                        or not between(leg.get('signed_mm'),.30,4.4)
                        or not deg and not all(between(leg[k],.9999,1.0001) for k in ('min_area','max_area'))):
                    errors.append('膝部截面或内衬方向异常 '+name+side)
    return errors


def valid(info,card=None):
    return not issues(info,card) and info.get('status')=='pass' and info.get('blockers')==[]


def motion_ok(frames,outfit):
    return (outfit in ('orbit','haori') and isinstance(frames,dict)
            and set(frames)=={str(i) for i in range(1,50)}
            and all(not common(row,outfit,False) and
                    between(row.get('peak_mm'),0,.005 if f in ('1','49') else 65)
                    for f,row in frames.items()) and max(row['peak_mm'] for row in frames.values())>.05)


def exchange_ok(path,tracks,info):
    import knee_exchange
    if not valid(info):
        return False
    if 'shapes' in info:
        return (KNEES<=tracks.keys() and all(len(tracks[k])==49 and not any(tracks[k]) for k in KNEES)
                and knee_exchange.matches(path,info['shapes']))
    return KNEES.isdisjoint(tracks)


def camera(scene,key):
    from mathutils import Vector
    from sleeve_review import grid
    import bpy
    import lower_form as pattern
    arm=scene.objects['SM_Body'].find_armature()
    knee=arm.matrix_world@arm.pose.bones['shin.R'].head
    unit=scene['height_m']/scene['head_count']
    angle=(VIEWS[key][1] if key in VIEWS else COLOUR[key][1])
    skirt=scene.objects.get('SM_Skirt')
    if skirt:
        deps=bpy.context.evaluated_depsgraph_get()
        points=grid(skirt,deps,(-1,pattern.COLS,2))[:,:,0]
        hem=points[-1]
        if key in ('lower_front','lower_back','lower_colour','lower_turn'):
            centre=(points.max(axis=(0,1))+points.min(axis=(0,1)))*.5
            size=max(3.50,1.25*(points[:,:,0].max()-points[:,:,0].min())/unit,
                     1.18*(points[:,:,2].max()-points[:,:,2].min())/unit)
        elif key=='lower_edge':
            centre=hem[0]+Vector((0,0,.14*unit))
            size=1.36
        else:
            centre=(hem.mean(0)+points[12].mean(0))*.5
            size=max(3.45,1.23*(points[:,:,2].max()-points[:,:,2].min())/unit)
        return Vector(centre),angle,size*unit
    if key=='lower_edge':
        ankle=arm.matrix_world@arm.pose.bones['shin.R'].tail
        return ankle.lerp(knee,.53),angle,unit*1.39
    if key in ('lower_front','lower_back','lower_colour','lower_turn'):
        return Vector((0,0,knee.z+.47*unit)),angle,unit*3.53
    mid=arm.matrix_world@arm.pose.bones['thigh.R'].head.lerp(arm.pose.bones['shin.R'].tail,.5)
    return knee.lerp(mid,.30),angle,unit*1.91


def garment_parts(scene,outfit):
    if outfit not in ('orbit','haori'):
        names={'SM_Trousers'}
    else:
        names={'SM_Skirt','SM_Underhem','SM_HemBinding0','SM_HemBinding1'}
        if outfit=='haori':
            names.update(('SM_Kasane','SM_LongBraid'))
        else:
            names.add('SM_Orbit')
            names.update(f'SM_Orbit.{i:03d}' for i in range(1,13))
    actual={o.name:o for o in scene.objects if o.get('atelier_role') in ('skirt','trousers')
            or o.name.startswith('SM_Orbit')}
    arm=scene.objects['SM_Body'].find_armature()
    if (set(actual)!=names or not arm or any(o.hide_render or not o.visible_get() or
            o.find_armature()!=arm or o.data.users!=1 or
            (not name.startswith('SM_Orbit') and o.get('atelier_layers')!=2)
            for name,o in actual.items())):
        raise ValueError('缺少下装分件、内衬或骨骼绑定')
    return actual


def bend(rig,left,right):
    """Temporary local FK turns, without detaching the saved action."""
    from mathutils import Quaternion
    import bpy
    def turn(name,angle):
        p=rig.pose.bones[name]
        if p.rotation_mode!='QUATERNION':
            raise ValueError('下装测试需要四元数 FK 骨架')
        base=p.bone.matrix_local.to_quaternion()
        p.rotation_quaternion=base.inverted()@Quaternion((1,0,0),radians(angle))@base
    turn('spine_01',13*min(left,right)/78)
    for side,deg in zip(('.L','.R'),(left,right)):
        turn('thigh'+side,-43*deg/78)
        turn('shin'+side,deg)
        turn('foot'+side,-35*deg/78)
    bpy.context.view_layer.update()


def surfaces(scene,objs,skin=True):
    import bpy
    import numpy as np
    from mathutils.bvhtree import BVHTree
    deps=bpy.context.evaluated_depsgraph_get()
    body=BVHTree.FromObject(scene.objects['SM_Body'],deps) if skin else None
    coords={}
    trees={}
    hits=internal=against=0
    margin=float('inf')
    for name,obj in objs.items():
        mesh=obj.evaluated_get(deps).data
        xyz=coords[name]=grid(obj,deps,(-1,))
        faces=[p.vertices[:] for p in mesh.polygons]
        tree=BVHTree.FromPolygons(xyz.tolist(),faces)
        # Adjacent cord ends meet intentionally. Every cord is checked
        # against all four skirt layers as well as its own surface.
        for key,other in trees.items():
            if key.startswith('SM_Orbit') and name.startswith('SM_Orbit'):
                continue
            hits+=len(tree.overlap(other))
        trees[name]=tree
        internal+=sum(i<j and set(faces[i]).isdisjoint(faces[j]) for i,j in tree.overlap(tree))
        if skin:
            against+=len(body.overlap(tree))
        if not name.startswith('SM_Orbit'):
            if name=='SM_Trousers':
                spans=xyz[:pattern.INSIDE]-xyz[pattern.INSIDE:]
            else:
                spans=xyz[::2]-xyz[1::2]
            margin=min(margin,np.linalg.norm(spans,axis=1).min()*1000)
    row=dict(parts=len(objs),lining_mm=rounded(margin),self_hits=internal,crossings=hits)
    if skin:
        row['skin_hits']=against
    if 'SM_Skirt' in objs:
        mesh=trees['SM_Skirt']
        gaps=[]
        for label in ('SM_HemBinding0','SM_HemBinding1'):
            band=coords[label].reshape(len(pattern.BINDINGS),pattern.COLS,2,3)
            for p in band[:,:,1].reshape(-1,3):
                q,no,_,distance=mesh.find_nearest(p)
                gaps.append(1000*distance*(1 if no.dot(p-q)>0 else -1))
        row.update(trim_min_mm=rounded(min(gaps)),trim_max_mm=rounded(max(gaps)),probes=len(gaps))
    return row,coords


def sections(points,base,side):
    import numpy as np
    first=0 if side=='L' else pattern.NEXT_LEG
    layers=points.reshape(2,pattern.INSIDE,3)
    leg=layers[:,first:first+pattern.LEG].reshape(2,pattern.LEG_ROWS,pattern.LEG_COLS,3)
    cloth=leg[0,30:51]
    outer=cloth-cloth.mean(1,keepdims=True)
    projected=np.cross(outer,np.roll(outer,1,axis=1)).sum(axis=1)
    area=np.linalg.norm(projected,axis=1)*.5
    if area.min()<=1e-6:
        raise ValueError('膝部截面坍缩')
    baseline=base.setdefault(side,(area,cloth))
    ratio=area/baseline[0]
    signed=np.sum(outer*(cloth-leg[1,30:51]),axis=-1)/np.maximum(1.e-7,np.linalg.norm(outer,axis=-1))
    distance=np.linalg.norm(cloth-baseline[1],axis=-1).max()
    return dict(min_area=rounded(ratio.min()),max_area=rounded(ratio.max()),
                signed_mm=rounded(1000*signed.min()),moved_mm=rounded(1000*distance),count=len(area))


def measure(scene,card):
    import bpy
    import numpy as np
    import knee_exchange
    objs=garment_parts(scene,card['outfit'])
    rig=scene.objects['SM_Body'].find_armature()
    saved=(scene.frame_current,scene.frame_subframe)
    poses={}
    base={}
    result=dict(schema=SCHEMA,outfit=card['outfit'],poses=poses)
    pants=objs.get('SM_Trousers')
    if pants:
        keys=pants.data.shape_keys
        if not keys or not keys.animation_data or len(keys.animation_data.drivers)!=2:
            raise ValueError('缺少膝部补形驱动')
        result['shapes']={s:knee_exchange.basis(keys.key_blocks['KneeFlex.'+s]) for s in 'LR'}
    scene.frame_set(1)
    original={p.name:p.rotation_quaternion.copy() for p in rig.pose.bones
              if p.name.split('.')[0] in ('spine_01','thigh','shin','foot')}
    try:
        for label,angles in ANGLES.items():
            if label not in ('rest','return'):
                bend(rig,*angles)
            elif label=='return':
                for name,q in original.items():
                    rig.pose.bones[name].rotation_quaternion=q
                bpy.context.view_layer.update()
            item,coords=surfaces(scene,objs)
            poses[label]=item
            if label=='rest':
                rest=coords
            if pants:
                for side in 'LR':
                    row=sections(coords[pants.name],base,side)
                    key=keys.key_blocks['KneeFlex.'+side]
                    row['flex']=rounded(key.value) if not key.mute else None
                    item[side]=row
            else:
                grid_shape=(len(pattern.SKIRT_ROWS),pattern.COLS,2,3)
                hem=coords['SM_Skirt'].reshape(grid_shape)[-1,:,0]
                origin=rest['SM_Skirt'].reshape(grid_shape)[-1,:,0]
                item['hem_mm']=rounded(1000*np.linalg.norm(hem-origin,axis=1).max())
                item['drop_mm']=rounded(1000*(hem[:,2].max()-hem[:,2].min()))
            if label=='return':
                item['return_mm']=rounded(1000*max(np.linalg.norm(v-rest[k],axis=1).max()
                                                   for k,v in coords.items()))
    finally:
        for name,q in original.items():
            rig.pose.bones[name].rotation_quaternion=q
        scene.frame_set(saved[0],subframe=saved[1])
    return result


def check(scene,card):
    try:
        info=measure(scene,card)
        errors=issues(info,card)
    except (ValueError,KeyError,IndexError,RuntimeError) as error:
        info=dict(schema=SCHEMA,outfit=card['outfit'])
        errors=[str(error)]
    return dict(info,status='fail' if errors else 'pass',blockers=errors)


def motion(scene,card):
    """Test every evaluated flutter in the original greeting, including return."""
    import numpy as np
    saved=(scene.frame_current,scene.frame_subframe)
    objs=garment_parts(scene,card['outfit'])
    frames={}
    try:
        for i in range(1,50):
            scene.frame_set(i)
            row,coords=surfaces(scene,objs,False)
            if i==1:
                rest=coords
            row['peak_mm']=rounded(1000*max(np.linalg.norm(v-rest[k],axis=1).max()
                                           for k,v in coords.items()))
            frames[str(i)]=row
    finally:
        scene.frame_set(saved[0],subframe=saved[1])
    return frames
