"""Check hand shape on evaluated surfaces, independently of the design guides."""
from math import isfinite

SCHEMA='atelier-hand-1'
NAMES=('index','middle','ring','little','thumb')
VIEWS={'thenar':-157,'knuckles':-24,'left_palm':-163,'grip_side':-70,'grip_left':158}
COLOUR={'hand_back':-19,'hand_palm':-165}
POSES=('open','half','grip')


def between(x,a,b):
    return type(x) in (float,int) and isfinite(x) and a<=x<=b


def issues(data):
    if (not isinstance(data,dict) or data.get('schema')!=SCHEMA
            or not isinstance(data.get('sides'),dict) or set(data['sides'])!={'L','R'}):
        return ['缺少左右手部检查']
    errors=[]
    for side,palm in data['sides'].items():
        if (not isinstance(palm,dict) or not between(palm.get('radial'),.009,.112)
                or not between(palm.get('ulnar'),.006,.104)
                or not between(palm.get('opposition'),.077,.19)):
            errors.append('检查鱼际、掌心深度和拇指对掌 '+side)
            continue
        rows=palm.get('digits')
        if not isinstance(rows,dict) or set(rows)!=set(NAMES):
            errors.append('缺少手指 '+side)
            continue
        for digit,row in rows.items():
            label=digit+'.'+side
            if (not isinstance(row,dict) or row.get('bound') is not True
                    or type(row.get('loops')) is not int or row['loops']!=(15 if digit=='thumb' else 18)
                    or not between(row.get('length'),.213,.45)
                    or not between(row.get('tip_ratio'),.10,.27)
                    or not between(row.get('joint_error'),0,.009)
                    or not between(row.get('min_turn'),.74,1.)):
                errors.append('检查指骨、关节中心与指尖截面 '+label)
                continue
            if not between(row.get('nail_mm'),.045,.65):
                errors.append('检查甲床起伏 '+label)
            poses=row.get('poses')
            if (not isinstance(poses,dict) or set(poses)!=set(POSES) or any(
                    not isinstance(p,dict) or not between(p.get('pulp'),.026,.102)
                    or not between(p.get('cap'),.005,.034)
                    or not between(p.get('travel'),0,.562)
                    for p in poses.values())):
                errors.append('缺少实际指腹或指尖测量 '+label)
                continue
            open_,half,grip=[poses[k]['travel'] for k in POSES]
            if (open_!=0 or not (.061 if digit=='thumb' else .177)<grip
                    or not .32<half/grip<.72):
                errors.append('指尖半程与半握姿势不符 '+label)
        if all(isinstance(r,dict) and between(r.get('length'),.213,.45) for r in rows.values()):
            idx,mid,ring,little=[rows[k]['length'] for k in NAMES[:4]]
            if not (little<idx<mid and little<ring<mid):
                errors.append('手指长短次序异常 '+side)
    if (not isinstance(data.get('contacts'),dict) or set(data['contacts'])!=set(POSES)
            or any(v!={'low':[],'high':[]} for v in data['contacts'].values())):
        errors.append('张开、过渡或半握缺少双层自相交检查，或存在穿插')
    return errors


def valid(data):
    return not issues(data) and data.get('status')=='pass' and data.get('blockers')==[]


def view_issues(views,count):
    for key,angle in VIEWS.items():
        row=views.get(key)
        if (not isinstance(row,dict) or row.get('angle')!=angle or row.get('frame')!=1
                or not between(row.get('ortho_scale'),.093,.36)
                or type(count) is not int or count<=1 or row.get('excluded_meshes')!=count-1
                or row.get('pose')!=('grip' if key.startswith('grip_') else 'rest')):
            return ['需要重新检查双手与半握的隔离视图 '+key]
    return []


def rings(body,rig,unit):
    """Read the actual weighted sections. No generated chart or saved pass flags."""
    import numpy as np
    from mathutils import Vector
    lookup={}
    samples={}
    for side in 'LR':
        for digit in NAMES:
            key=digit+'.'+side
            samples[key]=[]
            for j in (1,2,3):
                lookup[body.vertex_groups[f'{digit}_{j:02}.{side}'].index]=key
    for v in body.data.vertices:
        keys={lookup[w.group] for w in v.groups if w.group in lookup and w.weight>0}
        for key in keys:
            samples[key].append(v)
    result={s:dict(digits={}) for s in 'LR'}
    probes={}
    for key,verts in samples.items():
        digit,side=key.split('.')
        thumb=digit=='thumb'
        n=15 if thumb else 18
        if len(verts)!=14*n:
            raise ValueError('Unexpected hand topology '+key)
        bones=[rig.data.bones[f'{digit}_{j:02}.{side}'] for j in (1,2,3)]
        groups={body.vertex_groups[b.name].index for b in bones}
        parent=rig.data.bones['hand.'+side]
        hand=body.vertex_groups[parent.name].index
        points=np.array([body.matrix_world@v.co for v in verts]).reshape(n,14,3)
        centres=points.mean(1)
        radii=np.linalg.norm(points-centres[:,None,:],axis=2).mean(1)
        steps=np.diff(centres,axis=0)
        tangent=steps/np.maximum(np.linalg.norm(steps,axis=1)[:,None],1e-12)
        measure=lambda value:round(float(value),6)
        offsets=[(Vector(centres[i])-rig.matrix_world@b.tail_local).length/unit
                 for i,b in zip((0,5,11) if thumb else (4,9,14),bones)]
        bound=(all(b.use_deform and b.parent==p for b,p in zip(bones,[parent,*bones[:2]]))
               and all((a.tail_local-b.head_local).length<.00001 for a,b in zip(bones,bones[1:]))
               and all(any(g.group==index and g.weight>.56 for v in verts for g in v.groups)
                       for index in groups)
               and all(abs(sum(g.weight for g in v.groups)-1)<1e-5 and
                       all(g.group in groups or g.group==hand for g in v.groups) for v in verts))
        result[side]['digits'][digit]=dict(
            bound=bound,loops=n,tip_ratio=measure(radii[-1]/max(radii)),
            min_turn=measure(np.min(np.sum(tangent[1:]*tangent[:-1],axis=1))),
            length=measure(sum(b.length for b in bones)/unit),joint_error=measure(max(offsets)),poses={})
        # Use two adjoining landmarks to find the actual dorsal surface.
        station=8 if thumb else 12
        v=points[station]
        direction=(v[13] if thumb else (v[1]+v[2])*.5)-centres[station]
        probes[key]=(Vector(centres[station]),Vector(direction).normalized())
    return result,probes


def measure(scene,card):
    """Pose a disposable linked copy. Never clear the master's action or sculpt."""
    import bpy
    import clay
    import figure
    import sculpt_review
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    body=scene.objects['SM_Body']
    if not sculpt_review.valid_stack(body):
        raise ValueError('Missing multires body')
    unit=.01*card['height_cm']/card['heads']*card['physique']['hands']
    original=body.find_armature()
    sides,probes=rings(body,original,unit)
    arm=original.copy()
    copy=body.copy()
    try:
        scene.collection.objects.link(arm)
        scene.collection.objects.link(copy)
        copy.parent=arm
        copy.modifiers[1].object=arm
        if copy.matrix_world.is_identity is False:
            raise ValueError('Expected untransformed foundation')
        contacts={}
        baseline={}
        def surface(level,record=None):
            copy.modifiers[0].levels=level
            bpy.context.view_layer.update()
            deps=bpy.context.evaluated_depsgraph_get()
            mesh=copy.evaluated_get(deps).data
            bvh=BVHTree.FromObject(copy,deps)
            if record is not None:
                count=sum(1 for i,j in bvh.overlap(bvh) if i<j and
                          set(mesh.polygons[i].vertices).isdisjoint(mesh.polygons[j].vertices))
                record['low' if level==1 else 'high']=[count] if count else []
            return bvh
        def hit(tree,origin,axis):
            pos=tree.ray_cast(origin,axis,.25*unit)[0]
            if pos is None:
                raise ValueError('Missing hand surface')
            return pos
        def mm(tree,point,normal):
            return (hit(tree,point,normal)-point).length*1000
        for pose,factor in zip(POSES,(0.,.5,1.)):
            clay.curl(arm,True,factor)
            record=contacts[pose]={}
            surface(1,record)
            tree=surface(3,record)
            for side,sign in (('L',1),('R',-1)):
                palm=sides[side]
                if pose=='open':
                    def pad(u):
                        point=figure.mapped(figure.palm(sign,u,.202,.163),card,region='arm')
                        return hit(tree,point,Vector((0,-1,0))).y
                    centre=pad(0)
                    palm['radial']=round((pad(-.075)-centre)/unit,6)
                    palm['ulnar']=round((pad(.081)-centre)/unit,6)
                    thumb=arm.pose.bones['thumb_03.'+side]
                    index=arm.pose.bones['index_01.'+side]
                    palm['opposition']=round((thumb.tail.y-index.head.y)/unit,6)
                for digit,row in palm['digits'].items():
                    key=digit+'.'+side
                    b=arm.pose.bones[f'{digit}_03.{side}']
                    axis=(b.tail-b.head).normalized()
                    point=b.head.lerp(b.tail,.58)
                    direction=b.matrix.to_quaternion() @ b.bone.matrix_local.to_quaternion().inverted() @ probes[key][1]
                    tip=hit(tree,point,axis)
                    cap=(tip-b.tail).dot(axis)/unit
                    if pose=='open':
                        baseline[key]=tip
                        row['nail_mm']=mm(tree,*probes[key])
                    travel=(tip-baseline[key]).length/unit
                    pulp=(hit(tree,point,direction)-hit(tree,point,-direction)).length/unit
                    row['poses'][pose]=dict(pulp=round(pulp,6),cap=round(cap,6),travel=round(travel,6))
        # Rebuild only the smooth limit surface, preserving the neutral cage.
        clay.curl(arm,True,0.)
        copy.modifiers.remove(copy.modifiers[0])
        mod=copy.modifiers.new('Smooth probe','SUBSURF')
        copy.modifiers.move(1,0)
        ref=surface(3)
        for key,probe in probes.items():
            name,side=key.split('.')
            row=sides[side]['digits'][name]
            row['nail_mm']=round(row['nail_mm']-mm(ref,*probe),4)
        return dict(schema=SCHEMA,sides=sides,contacts=contacts)
    finally:
        bpy.data.objects.remove(copy,do_unlink=True)
        bpy.data.objects.remove(arm,do_unlink=True)
        bpy.context.view_layer.update()


def check(scene,card):
    try:
        data=measure(scene,card)
        problems=issues(data)
    except (ValueError,KeyError,IndexError,RuntimeError) as exc:
        data=dict(schema=SCHEMA)
        problems=[str(exc)]
    return dict(data,status='fail' if problems else 'pass',blockers=problems)
