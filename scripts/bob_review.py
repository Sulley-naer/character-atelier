"""Check the actual separate bob panels, in neutral head units."""
from math import isfinite

SCHEMA='atelier-bob-1'
VIEWS={'bob_core':178,'bob_fall':-134,'bob_left':68,'bob_right':-68}
COLOUR={k:v for k,v in VIEWS.items() if k!='bob_core'}
# Each mesh must remain separately editable with consistent ring topology.
PARTS={'BackLock':('core',7,57,20),'Veil':('mantle',4,50,20),
       'Feather':('accent',2,37,18),'SideWisp':('accent',1,37,18),
       'Temple':('frame',1,50,20),'TempleBase':('bridge',1,43,20),
       'TempleFlare':('bridge',1,50,20)}
LOCKS={'SM_'+key+'.'+side+(f'.{j:03d}' if j else ''):(role,rings,width)
       for key,(role,count,rings,width) in PARTS.items() for side in 'LR' for j in range(count)}


def between(v,a,b):
    return type(v) in (int,float) and isfinite(v) and a<=v<=b


def issues(data):
    """Re-evaluate measurements. The status field alone is not evidence."""
    if (not isinstance(data,dict) or data.get('schema')!=SCHEMA
            or not isinstance(data.get('locks'),dict) or data['locks'].keys()!=LOCKS.keys()):
        return ['分层短发缺少独立发束或检查记录']
    errors=[]
    for name,expected in LOCKS.items():
        row=data['locks'][name]
        if (not isinstance(row,dict) or row.get('role')!=expected[0]
                or type(row.get('rings')) is not int or row['rings']!=expected[1]
                or type(row.get('section')) is not int or row['section']!=expected[2]
                or row.get('editable') is not True or row.get('bound') is not True):
            errors.append('核对分件、截面与头骨绑定 '+name)
            continue
        if not (between(row.get('root'),-.19,-.0002)
                and type(row.get('crossings')) is int and row['crossings']>0):
            errors.append('发根没有从发顶内侧接出 '+name)
        if not (between(row.get('tip_ratio'),.003,.09)
                and between(row.get('last_quarter'),.11,.97)
                and between(row.get('span'),.49,1.85)
                and between(row.get('width'),.009,.20)
                and between(row.get('min_step'),.0005,.07)
                and between(row.get('turn_cos'),.87,1.)
                and between(row.get('tip_z'),-.24,.45)):
            errors.append('检查折返、截面和发梢收束 '+name)
    if not errors:
        for s in 'LR':
            z=[row['tip_z'] for k,row in data['locks'].items() if k.startswith('SM_BackLock.'+s)]
            if max(z)-min(z)<.055:
                errors.append('后颈发尾缺少高低变化 '+s)
    return errors


def valid(data):
    return not issues(data) and data.get('status')=='pass' and data.get('blockers')==[]


def view_issues(views,count):
    for key,angle in VIEWS.items():
        row=views.get(key)
        if (not isinstance(row,dict) or row.get('angle')!=angle or row.get('frame')!=1
                or not between(row.get('ortho_scale'),.15,.58)):
            return ['缺少两侧鬓角、后颈或独立内层视图 '+key]
        if key=='bob_core' and (type(count) is not int or count<=15 or row.get('excluded_meshes')!=count-15):
            return ['只保留发顶和 14 束内层短发重新检查']
    return []


def motion(scene):
    """Measure each moving panel relative to the head in millimetres."""
    import bpy
    import numpy as np
    rig=scene.objects['SM_Crown'].find_armature()
    start,sub=scene.frame_current,scene.frame_subframe
    frames={}
    reference={}
    try:
        for frame in range(1,50):
            scene.frame_set(frame)
            graph=bpy.context.evaluated_depsgraph_get()
            arm=rig.evaluated_get(graph)
            head=arm.data.bones['head'].matrix_local @ (arm.matrix_world @ arm.pose.bones['head'].matrix).inverted()
            rows=frames[str(frame)]={}
            for name,(_,rings,section) in LOCKS.items():
                obj=scene.objects[name].evaluated_get(graph)
                m=np.asarray(head @ obj.matrix_world)
                raw=np.empty(3*rings*section,dtype='f')
                obj.data.vertices.foreach_get('co',raw)
                xyz=raw.reshape(rings,section,3)@m[:3,:3].T+m[:3,3]
                if frame==1:
                    reference[name]=xyz
                delta=np.linalg.norm(xyz-reference[name],axis=2)*1000
                rows[name]=[round(float(delta[:3].max()),6),round(float(delta[-1].max()),6)]
    finally:
        scene.frame_set(start,subframe=sub)
    return frames


def drift_ok(frames):
    if not isinstance(frames,dict) or frames.keys()!={str(i) for i in range(1,50)}:
        return False
    for frame,rows in frames.items():
        if not isinstance(rows,dict) or rows.keys()!=LOCKS.keys():
            return False
        for name,row in rows.items():
            stationary=name.startswith(('SM_Temple.','SM_TempleBase.'))
            limit=.005 if stationary or frame in ('1','49') else 25
            if not (isinstance(row,list) and len(row)==2 and between(row[0],0,.005)
                    and between(row[1],0,limit)):
                return False
    return all(max(rows[name][1] for rows in frames.values())>.012 for name in LOCKS
               if not name.startswith(('SM_Temple.','SM_TempleBase.')))


def motion_ok(tracks,animated):
    """Verify the actual GLB morph names and synchronized left/right impulses."""
    if not isinstance(tracks,dict):
        return False
    expected={}
    for name in LOCKS:
        if name.startswith(('SM_BackLock.','SM_Feather.','SM_Veil.')):
            group='Lock'
        elif name.startswith(('SM_SideWisp.','SM_TempleFlare.')):
            group='Wisp'
        else:
            continue
        for direction in ('Left','Right'):
            expected[name+'/'+group+direction]=group+direction
    found={k for k in tracks if isinstance(k,str) and k.split('/')[0] in LOCKS}
    if not animated:
        return not found
    if found!=expected.keys():
        return False
    reference={}
    for k,target in expected.items():
        values=tracks[k]
        if not (isinstance(values,(tuple,list)) and len(values)==49
                and all(between(x,0,1.000001) for x in values)
                and values[0]==values[-1]==0 and max(values)>.001):
            return False
        if target in reference and reference[target]!=values:
            return False
        reference[target]=values
    return all(x*y==0 for group in ('Lock','Wisp')
               for x,y in zip(reference[group+'Left'],reference[group+'Right']))


def check(objects,card):
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from collections import Counter
    unit=card['height_cm']*.01/card['heads']
    parts={o.name:o for o in objects if o.type=='MESH'}
    owners=Counter(o.data.as_pointer() for o in parts.values())
    cap=parts.get('SM_Crown')
    def points(ob):
        return [ob.matrix_world @ v.co for v in ob.data.vertices]
    def surface(ob,pts):
        return BVHTree.FromPolygons(pts,[p.vertices[:] for p in ob.data.polygons])
    tree=surface(cap,points(cap)) if cap and cap.get('atelier_lock')=='cap' else None
    rig=cap.find_armature() if cap else None
    rows={}
    for name,ob in sorted(parts.items()):
        tag=ob.get('atelier_bob')
        if tag is None:continue
        row=rows[name]=dict(role=tag)
        m=ob.data
        section=ob.get('atelier_section')
        if (not tree or name not in LOCKS or section!=LOCKS[name][2]
                or len(m.vertices)!=section*LOCKS[name][1]):
            continue
        pts=points(ob)
        rings=np.array(pts).reshape(-1,section,3)
        line=rings.mean(axis=1)
        widths=np.linalg.norm(rings-line[:,None,:],axis=2).max(axis=1)/unit
        delta=np.diff(line,axis=0)/unit
        steps=np.linalg.norm(delta,axis=1)
        if not np.isfinite(rings).all() or min(steps)<1e-8 or max(widths)<1e-8:continue
        tangent=delta/steps[:,None]
        turn=(tangent[:-1]*tangent[1:]).sum(axis=1)
        centre=Vector(line[0])
        near,normal,index,distance=tree.find_nearest(centre)
        if near is None:continue
        # A grazing contact near the tip cannot support the lock.
        hits=tree.overlap(surface(ob,pts))
        crossings=sum(j<section*(len(rings)//2) for i,j in hits)
        head=ob.vertex_groups.get('head')
        def number(value):
            return round(float(value),7)
        row.update(rings=len(rings),section=section,
                   editable=owners[m.as_pointer()]==1 and ob.get('atelier_role')=='hair'
                            and ob.get('atelier_lock')==name.split('.')[0][3:]
                            and not ob.hide_render and not ob.hide_viewport,
                   bound=bool(rig and ob.find_armature()==rig and head
                              and all(len(v.groups)==1 and v.groups[0].group==head.index
                                      and v.groups[0].weight>.999 for v in m.vertices)),
                   root=number((centre-near).dot(normal)/unit),crossings=crossings,
                   span=number(steps.sum()),width=number(max(widths)),min_step=number(min(steps)),
                   tip_ratio=number(widths[-1]/max(widths)),
                   last_quarter=number(widths[int(.75*len(widths))]/max(widths)),
                   turn_cos=number(min(turn)),tip_z=number(line[-1,2]/unit-card['heads']+1))
    result=dict(schema=SCHEMA,locks=rows,
                scope='Neutral base mesh. Head units. The crown must intersect the root half. '
                      'Intentional overlaps between hair layers and styling are reviewed visually.')
    result['blockers']=issues(result)
    result['status']='fail' if result['blockers'] else 'pass'
    return result
