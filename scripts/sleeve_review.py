"""Independent checks on both evaluated sleeves, from cap to cuff, for the greeting."""
from math import isfinite
from construction_review import armhole_indices

SCHEMA='atelier-sleeve-1'
CHANNEL='SM_Sleeve.R/SleeveFlex'
VIEWS={'cap_front':(1,-32),'cap_back':(1,148),'gather':(1,153),
       'compression':(23,-38),'extension':(23,148)}
COLOUR={'sleeve_fold':(23,-24),'sleeve_band':(1,-22)}
FRAMES={str(i) for i in range(1,50)}
CLEARANCE={'1','11','19','23','29','49'}


def between(x,a,b):
    return type(x) in (float,int) and isfinite(x) and a<=x<=b


def view_issues(views,count):
    errors=[]
    for key,(frame,angle) in VIEWS.items():
        row=views.get(key)
        if (not isinstance(row,dict) or row.get('angle')!=angle or row.get('frame')!=frame
                or not between(row.get('ortho_scale'),.17,.61)
                or type(count) is not int or not between(row.get('excluded_meshes'),1,count-2)):
            errors.append('需要隔离检查袖山、袖口与弯肘 '+key)
    return errors


def issues(data):
    if (not isinstance(data,dict) or data.get('schema')!=SCHEMA
            or not isinstance(data.get('frames'),dict) or set(data['frames'])!=FRAMES):
        return ['缺少双袖逐帧检查']
    errors=[]
    for f,record in data['frames'].items():
        if not isinstance(record,dict) or not all(isinstance(record.get(k),dict) for k in 'LR'):
            return ['缺少左右袖管 '+f]
        if (not between(record.get('flex'),0,1)
                or f in ('1','49') and record['flex']!=0
                or f=='23' and record['flex']<.995
                or not between(record.get('key_error'),0,.0001)):
            errors.append('弯肘补形与骨骼动作不符 '+f)
        for side in 'LR':
            item=record[side]
            label=side+' '+f
            if (not between(item.get('seam_mm'),0,.05) or not between(item.get('cap_mm'),0,.10)
                    or item.get('cuff_points')!=36 or item.get('cap_points')!=38):
                errors.append('肩袖或袖口开缝 '+label)
            if (not between(item.get('min_area'),.77,1.14)
                    or not between(item.get('max_area'),.85,1.16)
                    or item['max_area']<item['min_area']
                    or not between(item.get('width'),.72,1.14)
                    or not between(item.get('lining_mm'),.49,4.7)
                    or not between(item.get('cuff_mm'),.64,4.6)
                    or not between(item.get('signed_mm'),.06,4.6)):
                errors.append('检查弯肘体积、内衬方向或袖箍厚度 '+label)
            if (type(item.get('crossings')) is not int or item['crossings']!=0
                    or type(item.get('self_hits')) is not int or item['self_hits']!=0):
                errors.append('袖口或袖管发生穿插 '+label)
            if f in CLEARANCE and (not between(item.get('skin_mm'),.15,42.)
                    or type(item.get('skin_hits')) is not int or item['skin_hits']!=0):
                errors.append('袖管和手臂间距异常 '+label)
            if f=='49' and not between(item.get('return_mm'),0,.005):
                errors.append('袖管没有回位 '+label)
            if f in ('1','49') and any(not between(item.get(k),.9999,1.0001)
                                         for k in ('width','min_area','max_area')):
                errors.append('回位截面异常 '+label)
    return errors


def valid(data):
    return not issues(data) and data.get('status')=='pass' and data.get('blockers')==[]


def motion_ok(tracks,data,on=True):
    if not on:
        return CHANNEL not in tracks
    values=tracks.get(CHANNEL,[])
    return (valid(data) and isinstance(values,(list,tuple)) and len(values)==49 and
            all(between(x,0,1) and abs(x-data['frames'][str(i)]['flex'])<=.000002
                for i,x in enumerate(values,1)))


def toggle_ok(before,after,data,state):
    if state not in ('on','off') or not valid(data):
        return False
    visible,hidden=(before,after) if state=='off' else (after,before)
    return (motion_ok(visible,data) and CHANNEL not in hidden
            and {k:v for k,v in visible.items() if k!=CHANNEL}==hidden)


def grid(obj,deps,shape):
    import numpy as np
    obj=obj.evaluated_get(deps)
    coords=np.empty(len(obj.data.vertices)*3,dtype='f')
    obj.data.vertices.foreach_get('co',coords)
    matrix=np.asarray(obj.matrix_world)
    xyz=coords.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3]
    if not np.isfinite(xyz).all():
        raise ValueError('Invalid surface '+obj.name)
    return xyz.reshape(*shape,3)


def rounded(value):
    return round(float(value),6)


def surfaces(sleeve,cuff):
    """Count penetrations with no topologically shared seam vertex."""
    from mathutils.bvhtree import BVHTree
    polys=[]
    trees=[]
    self_hits=0
    for obj in (sleeve,cuff):
        mesh=obj.data
        faces=[p.vertices[:] for p in mesh.polygons]
        tree=BVHTree.FromPolygons([obj.matrix_world@v.co for v in mesh.vertices],faces)
        self_hits+=sum(i<j and set(faces[i]).isdisjoint(faces[j]) for i,j in tree.overlap(tree))
        trees.append(tree)
        polys.append(faces)
    crossings=0
    for i,j in trees[0].overlap(trees[1]):
        rim={v-79*72+1 for v in polys[0][i] if v>=79*72 and v%2==0}
        if rim.isdisjoint(polys[1][j]):
            crossings+=1
    return self_hits,crossings,trees


def measure(scene,deps,side,base,skin,finish):
    import numpy as np
    parts=scene.objects
    sleeve=parts['SM_Sleeve.'+side]
    cuff=parts['SM_Cuff.'+side]
    front=parts['SM_Front.'+side]
    back=parts['SM_Back']
    s=grid(sleeve,deps,(80,36,2))
    c=grid(cuff,deps,(10,36,2))
    edge={'front':grid(front,deps,(-1,)),'back':grid(back,deps,(-1,))}
    seam=armhole_indices(front['atelier_cols'],back['atelier_cols'],front['atelier_armhole_row'],36,side)
    cap=[np.linalg.norm(edge[key][i]-s[0,j//2,0]) for key,i,j in seam]
    gap=np.linalg.norm(s[-1,:,0]-c[0,:,1],axis=-1)
    ring=s[26:48,:,0]
    radial=ring-ring.mean(1,keepdims=True)
    area=np.linalg.norm(np.cross(radial,np.roll(radial,1,axis=1)).sum(axis=1),axis=1)*.5
    across=np.linalg.norm(ring[:,0]-ring[:,18],axis=1)
    if area.min()<1e-8 or across.min()<1e-6:
        raise ValueError('Collapsed sleeve section '+side)
    if side not in base:
        base[side]=(area,across,s,c)
    old,wide,rest,band=base[side]
    spans=s[:,:,0]-s[:,:,1]
    cloth=s[15:,:,0]
    normals=cloth-cloth.mean(1,keepdims=True)
    normals/=np.maximum(np.linalg.norm(normals,axis=-1,keepdims=True),1e-9)
    signed=np.sum(spans[15:]*normals,axis=-1)
    self_hits,crossings,trees=surfaces(sleeve.evaluated_get(deps),cuff.evaluated_get(deps))
    record=dict(cuff_points=len(gap),cap_points=len(cap),cap_mm=rounded(max(cap)*1000),
                seam_mm=rounded(gap.max()*1000),min_area=rounded((area/old).min()),
                max_area=rounded((area/old).max()),width=rounded((across/wide).min()),
                lining_mm=rounded(np.linalg.norm(spans,axis=-1).min()*1000),
                cuff_mm=rounded(np.linalg.norm(c[:,:,0]-c[:,:,1],axis=-1).min()*1000),
                signed_mm=rounded(signed.min()*1000),self_hits=self_hits,crossings=crossings)
    if skin is not None:
        probes=np.concatenate((s[12::3,:,1],c[::2,:,1])).reshape(-1,3)
        record['skin_mm']=rounded(min(skin.find_nearest(p)[3] for p in probes)*1000)
        record['skin_hits']=sum(len(skin.overlap(tree)) for tree in trees)
    if finish:
        record['return_mm']=rounded(max(np.linalg.norm(s-rest,axis=-1).max(),
                                        np.linalg.norm(c-band,axis=-1).max())*1000)
    return record


def check(scene):
    """In a disposable worker, also evaluate the concealed jacket of a variant."""
    from math import cos,pi
    from mathutils.bvhtree import BVHTree
    import bpy
    import layers
    first,sub=scene.frame_current,scene.frame_subframe
    group=scene.collection.children[layers.JACKET]
    hidden=group.hide_viewport
    result=dict(schema=SCHEMA,frames={})
    base={}
    arm=scene.objects['SM_Body'].find_armature()
    try:
        if hidden:
            group.hide_viewport=False
            bpy.context.view_layer.update()
        for f in range(1,50):
            scene.frame_set(f)
            deps=bpy.context.evaluated_depsgraph_get()
            skin=None
            if str(f) in CLEARANCE:
                body=scene.objects['SM_Body'].evaluated_get(deps)
                skin=BVHTree.FromPolygons([body.matrix_world@v.co for v in body.data.vertices],
                                          [p.vertices[:] for p in body.data.polygons])
            angle=arm.pose.bones['forearm.R'].rotation_quaternion.normalized().angle
            desired=min(1.,(1-cos(angle*.5))/(1-cos(109*pi/360)))
            keys=scene.objects['SM_Sleeve.R'].data.shape_keys
            key=keys and keys.key_blocks.get('SleeveFlex')
            flex=key.value if key and not key.mute else 0
            row=result['frames'][str(f)]=dict(flex=rounded(flex),key_error=rounded(abs(desired-flex)))
            for side in 'LR':
                row[side]=measure(scene,deps,side,base,skin,f==49)
    finally:
        if hidden:
            group.hide_viewport=hidden
            bpy.context.view_layer.update()
        scene.frame_set(first,subframe=sub)
    result['blockers']=issues(result)
    result['status']='fail' if result['blockers'] else 'pass'
    return result
