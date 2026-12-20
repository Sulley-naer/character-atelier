"""Independent eye audit. All lengths in chin-to-crown units, not pixels."""
from math import isfinite

SCHEMA='atelier-occlusion-1'
PARTS=('White','Eye','Iris','Halo','Pupil','Star','Glint','Fleck0','Fleck1','Fleck2')
LAYERS={f'SM_{key}.{side}' for side in 'LR' for key in PARTS}
VIEWS={'lid_early':(17.,-24),'lid_late':(18.,-24),'lid_reopen':(20.5,-24),
       'lid_angle':(17.5,36),'lid_seal':(19.,36)}


COLOUR={'lid_open':(1.,-24),'lid_half':(17.5,-24),'lid_shut':(19.,-24),**VIEWS}


def weight(time):
    # Interpolate the exchange samples independently of Blender's easing.
    values=(0.,7/27,20/27,1.)
    t=max(0.,3-abs(time-19))
    i=min(2,int(t))
    return values[i]+(values[i+1]-values[i])*(t-i)


FRAMES={f'{f:g}':weight(f) for f in [1,*(i/4 for i in range(64,89)),49]}


def valid(v,a,b):
    return type(v) in (int,float) and isfinite(v) and a<=v<=b


def whites_ok(rows):
    """Both eye whites must stay in front of the cheeks throughout a greeting."""
    if not isinstance(rows,dict) or rows.keys()!={str(i) for i in range(1,50)}:
        return False
    for frame in rows.values():
        if not isinstance(frame,dict) or frame.keys()!={'SM_White.L','SM_White.R'}:
            return False
        for value in frame.values():
            if (not isinstance(value,list) or len(value)!=3 or type(value[0]) is not int
                    or value[0]!=451 or not valid(value[1],.00005,.015)
                    or not valid(value[2],value[1],.015)):
                return False
    return True


def exchange_ok(rig):
    from face_review import LAYERS as parts
    from rig_audit import POSITION_EPS
    if not isinstance(rig,dict) or not isinstance(rig.get('surfaces'),dict):
        return False
    data=rig['surfaces'].get('eyelids')
    if not isinstance(data,dict) or data.get('space')!='first-pose head' or data.get('meshes')!=len(parts):
        return False
    values=data.get('frame_error_m')
    expected={k for k in FRAMES if not float(k).is_integer()}
    return (isinstance(values,dict) and values.keys()==expected
            and all(valid(v,0,POSITION_EPS) for v in values.values()))


def view_issues(views):
    return [f'缺少眼睑视图或取帧、角度错误 {name}' for name,(frame,angle) in VIEWS.items()
            if not isinstance(views.get(name),dict) or views[name].get('frame')!=frame
            or views[name].get('angle')!=angle]


def issues(data):
    if (not isinstance(data,dict) or data.get('schema')!=SCHEMA
            or not isinstance(data.get('frames'),dict) or data['frames'].keys()!=FRAMES.keys()
            or any(not isinstance(row,dict) or row.keys()!=LAYERS or
                   not all(isinstance(entry,dict) for entry in row.values())
                   for row in data['frames'].values())):
        return ['缺少双眼眼睑、虹膜或高光的帧间遮挡记录']
    errors=[]
    for name in sorted(LAYERS):
        white=name.startswith('SM_White.')
        label=name[3:-2]
        frames=data['frames']
        area=frames['1'][name].get('area')
        minimum=.00025 if label in ('White','Eye','Iris','Pupil','Halo') else .000002
        if not valid(area,minimum,.05):
            errors.append('睁眼面积不足 '+name)
            continue
        last=None
        for when,w in FRAMES.items():
            r=frames[when][name]
            vis=r.get('visible')
            if (type(r.get('count')) is not int or r['count']!=451
                    or not valid(r.get('weight'),w-.00001,w+.00001)
                    or not valid(r.get('area'),0,.05)
                    or abs(r['area']/area-((1-w) if white else 1))>.001
                    or not valid(r.get('drift'),0,.00004)
                    or not valid(r.get('depth_error'),0,.000035)
                    or not valid(r.get('min_depth'),.00005,.015)
                    or not valid(r.get('max_depth'),r['min_depth'],.015)
                    or r.get('clear')!=451):
                errors.append(f'检查第 {when} 帧的轮廓、位置或贴合 {name}')
                break
            if white:
                if not valid(r.get('seam'),0,.00008) or not valid(r.get('edge'),0,.0015):
                    errors.append(f'眼白与眼睑未对齐 {when} {name}')
                    break
                continue
            if (type(vis) is not int or not 0<=vis<=451
                    or not valid(r.get('layer_gap'),.000015,.02)
                    or type(r.get('overlap')) is not int or not 0<=r['overlap']<=451
                    or (w==0 and (r['overlap']<120 or vis<240))
                    or not valid(r.get('leak'),0,.00042)
                    or not valid(r.get('blocked'),0,.00042)
                    or (w==1 and (vis!=0 or r.get('sealed')!=3*(451+800)))
                    or (w==0 and abs(vis-frames['1'][name]['visible'])>5)
                    or (last is not None and ((float(when)<=19 and vis>last+5) or
                                              (float(when)>19 and vis<last-5)))):
                errors.append(f'检查第 {when} 帧的遮挡、分层或回位 {name}')
                break
            last=vis
    return errors


def measure(scene,card,*,sight=None):
    """Read evaluated vertices. Rays target the actual covering triangles.

    The white edge predicts the exposed portion, independently of the lid
    mesh. Occlusion does not include the linework or hair. Check the closed
    lid alone at vertices and triangle centres from the front and both sides.
    """
    import bpy
    import numpy as np
    from mathutils.bvhtree import BVHTree
    first,sub=scene.frame_current,scene.frame_subframe
    rig=scene.objects['SM_Face'].find_armature()
    unit=.01*card['height_cm']/card['heads']
    separation=.48*card['portrait']['eye_depth']
    rows={}
    base={}
    shut={}
    faces={}

    def rounded(v):
        return round(float(v),9)

    def line(row,x):
        idx=row[:,0].argsort()
        return np.interp(x,row[idx,0],row[idx,2])

    def tree(parts):
        pts=[]
        polys=[]
        for name,xyz in parts:
            polys.extend((faces[name]+len(pts)).tolist())
            pts.extend(xyz.tolist())
        return BVHTree.FromPolygons(pts,polys,all_triangles=True)

    def gaps(bvh,pts):
        out=[]
        for x,y,z in pts:
            hit=bvh.ray_cast((x,-2,z),(0.,1.,0.),4.)[0]
            out.append(hit.y-y if hit is not None else np.nan)
        return np.asarray(out)

    def covered(bvh,pts,direction):
        return np.fromiter((bvh.ray_cast(p,direction,.09)[0] is not None for p in pts.tolist()),
                           dtype=bool,count=len(pts))

    def frame(when):
        f=float(when)
        scene.frame_set(int(f),subframe=f-int(f))
        deps=bpy.context.evaluated_depsgraph_get()
        arm=rig.evaluated_get(deps)
        local=arm.data.bones['head'].matrix_local @ (
            arm.matrix_world @ arm.pose.bones['head'].matrix).inverted()

        def points(name):
            obj=scene.objects[name]
            if obj.hide_render or not obj.visible_get():
                raise ValueError('Hidden eye component '+name)
            ev=obj.evaluated_get(deps)
            mat=np.array(local @ ev.matrix_world)
            coords=np.empty(3*len(ev.data.vertices),dtype='f')
            ev.data.vertices.foreach_get('co',coords)
            pts=(coords.reshape(-1,3)@mat[:3,:3].T+mat[:3,3])/unit
            if not np.isfinite(pts).all():
                raise ValueError('Invalid eye vertices '+name)
            tris=ev.data.loop_triangles
            ids=np.empty(3*len(tris),dtype='i')
            tris.foreach_get('vertices',ids)
            faces[name]=ids.reshape(-1,3)
            return pts

        # Sample the seam before interpolation. Each other sample is checked
        # against the same rest and shut pair, including the reverse stroke.
        skin=tree([('SM_Face',points('SM_Face'))])
        row=rows[when]={}
        w=weight(f) if sight is not None else FRAMES[when]
        t=max(0.,3-abs(f-19))
        i=min(2,int(t))
        shift=separation*.0011*((1-t+i)*weight(16+i)**2+(t-i)*weight(17+i)**2)
        for side in 'LR':
            def mesh(k):
                return 'SM_'+k+'.'+side
            rims=[(mesh(k),points(mesh(k))) for k in ('LowerRim','UpperRim')]
            cover=tree(rims)
            edges=[pts.reshape(9,49,3)[0] for _,pts in rims]
            under=[]
            for k in PARTS:
                name=mesh(k)
                pts=points(name)
                keys=scene.objects[name].data.shape_keys
                blink=keys.key_blocks.get('Blink') if keys else None
                if not blink or blink.mute or len(pts)!=451 or len(faces[name])!=800:
                    raise ValueError('Missing eye grid or Blink key '+name)
                if when=='1':
                    base[name]=pts
                if when=='19':
                    shut[name]=pts
                ref=base[name]
                tri=pts[faces[name]]
                a,b=tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]
                area=np.abs(a[:,0]*b[:,2]-a[:,2]*b[:,0]).sum()*.5
                depth=gaps(skin,pts)
                r=row[name]=dict(count=len(pts),weight=round(blink.value,7),area=rounded(area),
                                 clear=int(sum(depth>0)),min_depth=rounded(np.nanmin(depth)),
                                 max_depth=rounded(np.nanmax(depth)))
                if sight is not None:
                    r['center']=[float(x) for x in pts[225,[0,2]]]
                if k=='White':
                    grid=pts.reshape(11,41,3)
                    low,high=grid[0],grid[-1]
                    edge=max(np.max(abs(line(ring,lid[:,0])-lid[:,2])[2:-2])
                             for ring,lid in zip((low,high),edges))
                    # At closure the two independently animated strips must
                    # meet in all three dimensions, including the corners.
                    seam=np.abs(edges[0]-edges[1][::-1]).max() if when=='19' else 0.
                    ideal=ref if w==0 else ref+(shut[name]-ref)*w
                    drift=np.abs((pts-ideal)[:,[0,2]]).max()
                    if when=='19':
                        drift=max(drift,np.ptp(grid[:,:,2],axis=0).max())
                    r.update(edge=rounded(edge),seam=rounded(seam),drift=rounded(drift),
                             depth_error=rounded(np.abs(pts[:,1]-ref[:,1]).max() if w==0 else 0.))
                else:
                    # Compare against every earlier layer where it is present.
                    # Co-planar flecks of the same material do not occlude each other.
                    if k not in ('Fleck1','Fleck2'):
                        stack=tree(under)
                    dz=np.maximum(line(low,pts[:,0])-pts[:,2],pts[:,2]-line(high,pts[:,0]))
                    hidden=covered(cover,pts,(0,-1,0))
                    stack_depth=gaps(stack,pts)
                    overlap=np.isfinite(stack_depth)
                    r.update(visible=int(sum(~hidden)),leak=rounded(dz[~hidden].max(initial=0)),
                             blocked=rounded((-dz[hidden]).max(initial=0)),
                             drift=rounded(np.abs((pts-ref)[:,[0,2]]).max()),
                             depth_error=rounded(np.abs(pts[:,1]-ref[:,1]-shift).max()),
                             overlap=int(sum(overlap)),layer_gap=rounded(stack_depth[overlap].min(initial=.02)))
                    if when=='19':
                        samples=np.concatenate((pts,tri.mean(1)))
                        r['sealed']=sum(int(covered(cover,samples,(x,-1,0)).sum()) for x in (-.625,0,.625))
                under.append((name,pts))
    try:
        if sight is not None:
            for when in sight:
                frame(when)
            return rows
        for when in ('1','19',*(k for k in FRAMES if k not in ('1','19'))):
            frame(when)
    finally:
        scene.frame_set(first,subframe=sub)
    report=dict(schema=SCHEMA,frames={k:rows[k] for k in FRAMES},
                scope='Evaluated eye grids and lid surfaces in head space. 27 samples. '
                      'Closed rays at vertices and triangle centres, front and approximately +/-32 degrees. '
                      'Excludes hair and lash silhouettes. No gaze or likeness verdict.')
    report['blockers']=issues(report)
    report['status']='fail' if report['blockers'] else 'pass'
    return report
