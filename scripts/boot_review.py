"""Measure each boot, including its fasteners, sole and temporary FK turns."""
from contextlib import contextmanager
from math import radians
from sleeve_review import grid,rounded,between
from footwear import RIM,SECTION,SOLE_STEPS,seat_index

SCHEMA='atelier-boots-2'
PARTS={'sole':'Sole','upper':'Shoe','apron':'BootApron','vamp':'VampLine',
       'facing':'BootFacing','edge':'BootEdge','wrap':'AnkleWrap','piping':'WrapPiping',
       'clasp':'BootClasp','stud':'BootStud','quarter':'BootQuarter','stitch':'QuarterLine'}
NAMES={f'SM_{name}.{s}':(s,k) for k,name in PARTS.items() for s in 'LR'}
# Knee angle, ankle extension in addition to squat compensation, L/R toe flexion.
ANGLES={'rest':(0,0,0,0),'left':(0,0,-27,0),'right':(0,0,0,-27),
        'half':(39,0,0,0),'bend':(78,0,0,0),'rise':(0,22,-22,-22),'return':(0,0,0,0)}
VIEWS={'boot_pair':('rest',-28),'boot_rear':('rest',148),'boot_side':('rest',-92),
       'boot_lift':('right',-78),'boot_bend':('bend',-84),'boot_rise':('rise',-66)}
COLOUR={'boot_colour':(1,-27),'boot_turn':(1,-115)}
JOINS={'clasp':'wrap','stud':'clasp'}
TRIMS={'apron':'upper','vamp':'apron','facing':'upper','edge':'facing','wrap':'upper',
       'piping':'wrap','quarter':'upper','stitch':'quarter'}


def view_issues(views,count):
    errors=[]
    for key,(pose,angle) in VIEWS.items():
        row=views.get(key)
        if (not isinstance(row,dict) or row.get('pose')!=pose or row.get('angle')!=angle
                or row.get('frame')!=1 or not between(row.get('ortho_scale'),.24,.79)
                or type(count) is not int or row.get('excluded_meshes')!=count-(
                    len(NAMES) if key in ('boot_pair','boot_rear') else len(PARTS))):
            errors.append('靴子缺图、裁切或姿势不符 '+key)
    return errors


def issues(info,card=None):
    from design import BOOT_FORM
    if (not isinstance(info,dict) or info.get('schema')!=SCHEMA
            or info.get('outfit') not in ('orbit','haori','gi','courier','trousers')
            or not isinstance(info.get('controls'),dict) or info['controls'].keys()!=BOOT_FORM.keys()
            or any(not between(info['controls'][k],*v) for k,v in BOOT_FORM.items())
            or card is not None and (card.get('boot_form')!=info['controls']
                                    or card.get('outfit')!=info['outfit'])
            or not isinstance(info.get('poses'),dict) or info['poses'].keys()!=ANGLES.keys()):
        return ['靴型、下装或足部姿势记录不全']
    errors=[]
    for label,(knee,ankle,*toe) in ANGLES.items():
        row=info['poses'][label]
        if not isinstance(row,dict) or row.get('parts')!=len(NAMES):
            return ['缺少靴子分件 '+label]
        if not all(type(row.get(k)) is int and row[k]==0 for k in
                   ('self_hits','crossings','skin_hits','cloth_hits')):
            errors.append('靴面自交或与腿、衣物、其他分件穿插 '+label)
        joins=row.get('joins')
        if (not isinstance(joins,dict) or joins.keys()!={k+'.'+s for k in JOINS for s in 'LR'}
                or any(type(v) is not int or not 5<=v<=110 for v in joins.values())):
            errors.append('靴扣或铆钉没有正常嵌入 '+label)
        if (not between(row.get('lining_mm'),1.1,4.4) or row.get('welt_probes')!=2*RIM
                or not between(row.get('welt_mm'),0,0) or row.get('probes')!=7742
                or not between(row.get('min_gap_mm'),.015,1.3)
                or not between(row.get('max_gap_mm'),row.get('min_gap_mm'),2.6)):
            errors.append('靴内衬、沿条或贴边间距异常 '+label)
        for s,flex in zip('LR',toe):
            foot=row.get(s)
            if not isinstance(foot,dict):
                return ['缺少左右脚 '+label]
            if (not between(foot.get('low_mm'),-.005,.005)
                    or not between(foot.get('heel_mm'),25 if ankle else -.005,80 if ankle else .005)
                    or not between(foot.get('ball_mm'),-.005,.21 if flex and not ankle else .005)
                    or type(foot.get('heel_rows')) is not int or type(foot.get('ball_rows')) is not int
                    or not (foot['heel_rows']==0 if ankle else 12<=foot['heel_rows']<=18)
                    or not (0 if flex and not ankle else 1 if ankle else 6)<=foot['ball_rows']<=13):
                errors.append('鞋跟或前掌支撑异常 '+label+s)
            lo,hi=(2,10) if ankle else (28,71) if flex else (-.005,.005)
            active=bool(ankle or knee or flex)
            if (not between(foot.get('toe_mm'),lo,hi)
                    or not between(foot.get('peak_mm'),20 if active else 0,420 if active else .005)):
                errors.append('鞋尖未独立抬起、另一侧跟动或回位失败 '+label+s)
    return errors


def valid(info,card=None):
    return not issues(info,card) and info.get('status')=='pass' and info.get('blockers')==[]


def exchange_ok(rig):
    from rig_audit import POSITION_EPS
    if not isinstance(rig,dict) or not isinstance(rig.get('surfaces'),dict):
        return False
    result=rig['surfaces'].get('boots')
    if not isinstance(result,dict) or result.get('meshes')!=len(NAMES):
        return False
    rows=result.get('pose_error_m')
    response=result.get('toe_travel_m')
    seam_errors=result.get('seam_error_m')
    return (isinstance(rows,dict) and rows.keys()==ANGLES.keys()
            and all(between(v,0,POSITION_EPS) for v in rows.values())
            and isinstance(seam_errors,dict) and seam_errors.keys()==ANGLES.keys()
            and all(between(v,0,.0000001) for v in seam_errors.values())
            and isinstance(response,dict) and response.keys()=={'L','R'}
            and all(between(v,.028,.075) for v in response.values()))


def samples(scene,objects,first):
    import bpy
    boots={name:objects[name] for name in NAMES}
    result={}
    with turns(scene,boots,first) as pose:
        for label in ANGLES:
            pose(label)
            deps=bpy.context.evaluated_depsgraph_get()
            result[label]={name:grid(o,deps,(-1,)) for name,o in boots.items()}
    return result


def seam_copies(source,imported):
    """Associate every split GLB vertex with its original rest vertex.
    Adjacent welt rows can lie closer than the export tolerance. Use the
    nearest vertex of the *whole* part, then keep the assignment fixed
    throughout the animation so that a split copy cannot switch partners.
    """
    from mathutils.kdtree import KDTree
    from rig_audit import POSITION_EPS
    paired=[]
    for side in 'LR':
        pairs=seam(side)
        def copies(name,ids):
            key='SM_'+name+'.'+side
            original=source[key]
            tree=KDTree(len(original))
            for i,p in enumerate(original):
                tree.insert(p,i)
            tree.balance()
            matches={i:[] for i in ids}
            for i,p in enumerate(imported[key]):
                _,index,error=tree.find(p)
                if index in matches:
                    if error>POSITION_EPS:
                        raise ValueError('Displaced boot seam '+key)
                    matches[index].append((key,i))
            return matches.values()
        for upper,sole in zip(copies('Shoe',pairs),copies('Sole',pairs.values())):
            if not upper or not sole:
                raise ValueError('Missing imported boot seam '+side)
            paired.extend((a,b) for a in upper for b in sole)
    return paired


def seam_drift(row,paired):
    from math import dist
    return max(dist(row[a][i],row[b][j]) for (a,i),(b,j) in paired)


def compare(source,imported,dist):
    deltas={label:max(dist(pts,imported[label][name]) for name,pts in row.items())
            for label,row in source.items()}
    response={}
    for side,label in zip('LR',('left','right')):
        sole='SM_Sole.'+side
        moved=imported[label][sole]
        rest=imported['rest'][sole]
        if moved.shape!=rest.shape:
            raise ValueError('Animated sole topology')
        response[side]=float((moved[:,2]-rest[:,2]).max())
    paired=seam_copies(source['rest'],imported['rest'])
    gaps={label:seam_drift(row,paired) for label,row in imported.items()}
    return dict(meshes=len(NAMES),pose_error_m=deltas,toe_travel_m=response,seam_error_m=gaps)


def welt_ok(mesh):
    """The contrast welt must form one continuous band around both ends."""
    # The two long strips must connect through both end caps, including
    # the toe. UV seams on the shared chord do not split the mesh.
    if len(mesh.materials)<2 or mesh.materials[1] is None or mesh.materials[0]==mesh.materials[1]:
        return False
    band=[p for p in mesh.polygons if p.material_index==1]
    if len(band)!=SOLE_STEPS*8+2 or sum(len(p.vertices)>4 for p in band)!=2:
        return False
    edges={}
    graph=[set() for _ in band]
    verts=set()
    for i,f in enumerate(band):
        verts.update(f.vertices)
        for edge in f.edge_keys:
            if edge in edges:
                j=edges[edge]
                graph[i].add(j)
                graph[j].add(i)
            else:
                edges[edge]=i
    if len(verts)-len(edges)+len(band)!=0:
        return False
    seen={0}
    pending=[0]
    while pending:
        for j in graph[pending.pop()]-seen:
            seen.add(j)
            pending.append(j)
    return len(seen)==len(band)


def parts(scene):
    objs={o.name:o for o in scene.objects if o.get('atelier_boot')}
    rig=scene.objects['SM_Body'].find_armature()
    if not rig or objs.keys()!=NAMES.keys():
        raise ValueError('缺少一只靴子、分件或腿部骨架')
    for name,(side,k) in NAMES.items():
        o=objs[name]
        if (o.get('atelier_boot')!=k or o.type!='MESH' or o.data.users!=1 or o.hide_render
                or not o.visible_get() or o.find_armature()!=rig):
            raise ValueError('靴子未绑定、不可见或分件异常 '+name)
        if k in (*TRIMS,'upper') and (o.get('atelier_layers')!=2 or
                len(o.data.vertices)!=2*o['atelier_rows']*o['atelier_cols']):
            raise ValueError('缺少双层靴面 '+name)
        if k=='sole' and not welt_ok(o.data):
            raise ValueError('鞋底沿条断开或缺少前后包边 '+name)
        permitted={bone+'.'+side for bone in ('shin','foot','toe')}
        groups={g.index:g.name for g in o.vertex_groups}
        used=set()
        for v in o.data.vertices:
            if abs(sum(g.weight for g in v.groups)-1)>1e-5:
                raise ValueError('靴子蒙皮未归一 '+name)
            used.update(groups[g.group] for g in v.groups if g.weight>0)
        if (not used<=permitted or k=='upper' and used!=permitted or
                k=='sole' and used!={'foot.'+side,'toe.'+side}):
            raise ValueError('靴子骨骼串侧或缺少足趾权重 '+name)
    for s in 'LR':
        if not seam_ok(objs['SM_Shoe.'+s],objs['SM_Sole.'+s],s):
            raise ValueError('鞋面与鞋底接缝或权重不一致 '+s)
    return objs


@contextmanager
def turns(scene,objects,first=1):
    """Restore even non-keyed channels and any input subframe on every exit."""
    import bpy
    from mathutils import Quaternion,Vector
    from lower_review import bend
    rig=objects['SM_Sole.R'].find_armature()
    saved=scene.frame_current,scene.frame_subframe
    bones=rig.pose.bones
    selected=[b for b in bones if b.name.split('.')[0] in ('root','spine_01','thigh','shin','foot','toe')]
    if any(b.rotation_mode!='QUATERNION' for b in selected):
        raise ValueError('脚踝检查需要四元数 FK 骨架')
    def capture():
        return [(b,b.rotation_quaternion.copy(),b.location.copy()) for b in selected]
    def restore(src):
        for b,q,v in src:
            b.rotation_quaternion=q
            b.location=v
        bpy.context.view_layer.update()
    original=capture()
    def apply(label,fraction=1.):
        if not between(fraction,0,1):
            raise ValueError('靴子动作幅度应在 0 至 1 之间')
        restore(rest)
        if label in ('rest','return'):
            return
        knee,ankle,left,right=(v*fraction for v in ANGLES[label])
        bend(rig,knee,knee)
        for s,t in zip('LR',(left,right)):
            for name,angle in (('toe',t),('foot',ankle-35*knee/78)):
                p=bones[name+'.'+s]
                q=p.bone.matrix_local.to_quaternion()
                p.rotation_quaternion=q.inverted()@Quaternion((1,0,0),radians(angle))@q
        bpy.context.view_layer.update()
        if knee or ankle:
            # Unlike the isolated knee diagnostic, compensate root motion.
            # A squat pins the ankle. A calf raise uses the actual forefoot.
            delta=anchor-bones['foot.R'].head
            if ankle:
                deps=bpy.context.evaluated_depsgraph_get()
                sole=grid(objects['SM_Sole.R'],deps,(-1,))
                delta=rig.matrix_world.to_3x3().inverted()@Vector((0,0,-sole[:,2].min()))
            root=bones['root']
            root.location+=root.bone.matrix_local.to_3x3().inverted()@delta
            bpy.context.view_layer.update()
    try:
        scene.frame_set(first)
        rest=capture()
        anchor=bones['foot.R'].head.copy()
        yield apply
    finally:
        scene.frame_set(saved[0],subframe=saved[1])
        restore(original)


def camera(scene,key):
    import bpy
    import numpy as np
    from mathutils import Vector
    unit=scene['height_m']/scene['head_count']
    angle=VIEWS[key][1] if key in VIEWS else COLOUR[key][1]
    deps=bpy.context.evaluated_depsgraph_get()
    pts=np.concatenate([grid(scene.objects['SM_Shoe.'+s],deps,(-1,)) for s in 'LR'])
    if key in ('boot_pair','boot_rear','boot_colour','boot_turn'):
        mid=(pts.min(0)+pts.max(0))*.5
        mid[2]=pts[:,2].max()*.5
        return Vector(mid),angle,max(unit*2.08,pts[:,2].max()*1.22)
    sole=grid(scene.objects['SM_Sole.R'],deps,(-1,))
    mid=(sole.min(0)+sole.max(0))*.5
    mid[2]+=.45*unit
    return Vector(mid),angle,unit*1.55


def tree(obj,deps,coords):
    from mathutils.bvhtree import BVHTree
    faces=[p.vertices[:] for p in obj.evaluated_get(deps).data.polygons]
    return BVHTree.FromPolygons(coords.tolist(),faces),faces


def seam(side):
    return {2*i:seat_index(i,side=='L') for i in range(RIM)}


def seam_ok(upper,sole,side):
    """Equal coordinates, edges and named weights. Mesh order may differ."""
    if (upper.get('atelier_cols')!=RIM or len(sole.data.vertices)!=(SOLE_STEPS+1)*SECTION
            or sole.get('atelier_sections')!=SOLE_STEPS+1):
        return False
    def weights(obj,i):
        return {obj.vertex_groups[g.group].name:g.weight for g in obj.data.vertices[i].groups}
    pairs=seam(side)
    for a,b in pairs.items():
        if (tuple(upper.data.vertices[a].co)!=tuple(sole.data.vertices[b].co)
                or weights(upper,a)!=weights(sole,b)):
            return False
    for o,ids in ((upper,list(pairs)),(sole,list(pairs.values()))):
        edges={e.key for e in o.data.edges}
        if any(tuple(sorted((i,j))) not in edges for i,j in zip(ids,ids[1:]+ids[:1])):
            return False
    return True


def penetrations(side,upper,base,faces,sole_faces,vertices):
    """Only paired boundary contact is intentional. A return cut below
    the welt can share this same edge. Check again after lifting just
    the seam by two micrometres, leaving all free vertices unchanged.
    """
    from mathutils.bvhtree import BVHTree
    pairs=seam(side)
    bad={(i,j) for i,j in upper.overlap(base)
         if not any(pairs.get(v) in sole_faces[j] for v in faces[i])}
    near=[i for i,f in enumerate(faces) if any(v in pairs for v in f)]
    lifted=vertices.copy()
    lifted[:2*RIM:2,2]+=.000002
    test=BVHTree.FromPolygons(lifted.tolist(),[faces[i] for i in near])
    bad.update((near[i],j) for i,j in test.overlap(base))
    return len(bad)


def assembly(scene,objs,deps,coords):
    import numpy as np
    trees={}
    polygons={}
    against={}
    for k in ('SM_Body','SM_Trousers','SM_Skirt','SM_Underhem'):
        if k in scene.objects:
            o=scene.objects[k]
            against[k]=tree(o,deps,grid(o,deps,(-1,)))[0]
    internal=cross=skin=cloth=0
    joins={}
    for name,(side,k) in NAMES.items():
        mesh,faces=tree(objs[name],deps,coords[name])
        internal+=sum(i<j and set(faces[i]).isdisjoint(faces[j]) for i,j in mesh.overlap(mesh))
        for other,t in against.items():
            hits=len(mesh.overlap(t))
            if other=='SM_Body':
                skin+=hits
            else:
                cloth+=hits
        for (s,part),prev in trees.items():
            if s==side and k=='upper' and part=='sole':
                cross+=penetrations(side,mesh,prev,faces,polygons[s],coords[name])
                continue
            hits=len(mesh.overlap(prev))
            if s==side and JOINS.get(k)==part:
                joins[k+'.'+side]=hits
            else:
                cross+=hits
        trees[side,k]=mesh
        if k=='sole':polygons[side]=faces
    # Measure all lower welt seams, and the inner border of each applied
    # panel. Intersections cannot detect a detached panel floating in air.
    welt=[]
    gaps=[]
    lining=[]
    for s in 'LR':
        def points(k):
            return coords['SM_'+PARTS[k]+'.'+s]
        boot=points('upper').reshape(-1,RIM,2,3)
        lining.extend(np.linalg.norm(boot[:,:,0]-boot[:,:,1],axis=2).ravel())
        welt.extend(np.linalg.norm(boot[0,:,0]-points('sole')[list(seam(s).values())],axis=1))
        for k,base in TRIMS.items():
            inside=points(k)[1::2]
            for p in inside:
                q,no,_,dist=trees[s,base].find_nearest(p)
                gaps.append(dist*(1 if no.dot(p-q)>=0 else -1))
    return dict(parts=len(objs),self_hits=internal,crossings=cross,skin_hits=skin,
                cloth_hits=cloth,joins=joins,lining_mm=rounded(min(lining)*1000),
                welt_mm=rounded(max(welt)*1000),welt_probes=len(welt),
                min_gap_mm=rounded(min(gaps)*1000),max_gap_mm=rounded(max(gaps)*1000),probes=len(gaps))


def support(s,coords,ref):
    import numpy as np
    name='SM_Sole.'+s
    sole=coords[name].reshape(SOLE_STEPS+1,SECTION,3)
    old=ref[name].reshape(sole.shape)
    # The same physical patches are measured in all poses. The tread
    # stations run from the spring to the heel on both sides.
    z=sole[:,:,2].min(1)
    fore=z[25:38]
    heel=z[60:78]
    toe=1000*(sole[0,:,2]-old[0,:,2]).mean()
    peak=max(np.linalg.norm(coords[k]-ref[k],axis=1).max() for k in coords if k.endswith('.'+s))
    return dict(heel_mm=rounded(1000*heel.min()),ball_mm=rounded(1000*fore.min()),
                low_mm=rounded(1000*z.min()),toe_mm=rounded(toe),peak_mm=rounded(1000*peak),
                heel_rows=int((np.abs(heel)<.00002).sum()),ball_rows=int((np.abs(fore)<.00002).sum()))


def measure(scene,card):
    import bpy
    objs=parts(scene)
    if (card['outfit'] in ('orbit','haori'))!=('SM_Skirt' in scene.objects) or (
            card['outfit'] not in ('orbit','haori'))!=('SM_Trousers' in scene.objects):
        raise ValueError('靴筒与下装类型不匹配')
    poses={}
    with turns(scene,objs) as pose:
        for label in ANGLES:
            pose(label)
            deps=bpy.context.evaluated_depsgraph_get()
            coords={k:grid(o,deps,(-1,)) for k,o in objs.items()}
            row=poses[label]=assembly(scene,objs,deps,coords)
            if label=='rest':
                rest=coords
            for s in 'LR':
                row[s]=support(s,coords,rest)
    return dict(schema=SCHEMA,outfit=card['outfit'],controls=card['boot_form'],poses=poses)


def check(scene,card):
    try:
        result=measure(scene,card)
        errors=issues(result,card)
    except (ValueError,KeyError,IndexError,RuntimeError) as e:
        result=dict(schema=SCHEMA)
        errors=[str(e)]
    return dict(result,status='fail' if errors else 'pass',blockers=errors)
