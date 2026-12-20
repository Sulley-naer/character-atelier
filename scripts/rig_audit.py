"""Compare animated characters in Blender, independent of the generator or character name."""
import math
from itertools import product


POSITION_EPS = 0.00001
WEIGHT_EPS = 0.0001


def skin_points(scene, rig, objects, frame):
    """Sample world position and named influences after evaluating subdivision in rest pose."""
    import bpy
    previous = rig.data.pose_position
    try:
        rig.data.pose_position = 'REST'
        scene.frame_set(frame)
        deps = bpy.context.evaluated_depsgraph_get()
        points = {}
        for key, obj in objects.items():
            ev = obj.evaluated_get(deps)
            bones = {g.index:g.name for g in ev.vertex_groups if g.name in rig.data.bones}
            matrix = ev.matrix_world
            rows = []
            for v in ev.data.vertices:
                weights = {bones[g.group]:round(g.weight, 7) for g in v.groups
                           if g.group in bones and g.weight > 0}
                rows.append([*(round(x, 8) for x in matrix @ v.co), weights])
            points[key] = rows
        return points
    finally:
        rig.data.pose_position = previous
        scene.frame_set(frame)


def unmatched(rows, candidates):
    """Seam splits may duplicate a vertex. Require coverage in both directions."""
    def cell(row):
        return tuple(math.floor(x / POSITION_EPS) for x in row[:3])

    cells = {}
    for q in candidates:
        cells.setdefault(cell(q), []).append(q)

    def exists(p):
        key = cell(p)
        weights = p[3]
        def match(bucket):
            for q in bucket:
                if math.dist(p[:3], q[:3]) > POSITION_EPS:
                    continue
                other = q[3]
                if all(abs(weights.get(k, 0) - other.get(k, 0)) <= WEIGHT_EPS
                       for k in weights.keys() | other.keys()):
                    return True
            return False
        if match(cells.get(key, ())):
            return True
        x, y, z = key
        for i, j, k in product((-1, 0, 1), repeat=3):
            if (i or j or k) and match(cells.get((x+i, y+j, z+k), ())):
                return True
        return False

    return sum(not exists(p) for p in rows)


def compare_skin(a, b):
    missing = {}
    for key in sorted(a.keys() | b.keys()):
        src, dst = a.get(key, []), b.get(key, [])
        n, m = unmatched(src, dst), unmatched(dst, src)
        if n or m or not src or not dst:
            missing[key] = dict(source=n, imported=m)
    return dict(source_vertices=sum(map(len, a.values())), imported_vertices=sum(map(len, b.values())),
                position_tolerance=POSITION_EPS, weight_tolerance=WEIGHT_EPS, mismatched_meshes=missing)


def imported_range(actions, glb):
    """Count clips in the GLB. Older Blender builds split one clip by animated owner."""
    from surface_review import read_glb
    doc, _ = read_glb(glb)
    clips = doc.get('animations', [])
    if len(clips)!=1 or not clips[0].get('channels') or not actions:
        raise ValueError('Expected a single imported animation clip')
    if len(actions)>1 and any(hasattr(a, 'layers') for a in actions):
        raise ValueError('Unexpected split layered actions')
    times = [min(a.frame_range[0] for a in actions), max(a.frame_range[1] for a in actions)]
    if any(not math.isfinite(t) or abs(t-round(t))>.0001 for t in times):
        raise ValueError('Expected integer frame boundaries')
    return tuple(map(round,times))


def collect(imported=False, *, glb=None):
    import bpy as b
    scene = b.context.scene
    rigs = [o for o in scene.objects if o.type=='ARMATURE']
    if len(rigs)!=1:
        raise ValueError('Expected exactly one armature')
    rig = rigs[0]
    meshes = {}
    objects = {}
    morphs = {}
    invalid = {}
    from layers import excluded
    skip=excluded(scene)
    for obj in scene.objects:
        if obj.name in skip or obj.type!='MESH' or obj.find_armature()!=rig:
            continue
        # The GLB importer may use the data name instead for a morph mesh.
        key = obj.name.removeprefix('Geo_') if obj.name.startswith('Geo_SM_') else obj.name
        if key in meshes:
            raise ValueError('Ambiguous mesh '+key)
        bones = {g.index:g.name for g in obj.vertex_groups if g.name in rig.data.bones}
        assigned = set()
        bad = 0
        for v in obj.data.vertices:
            weights = [g for g in v.groups if g.group in bones and g.weight>0]
            if not 1<=len(weights)<=4 or abs(sum(g.weight for g in weights)-1)>1e-4:
                bad += 1
            assigned.update(bones[g.group] for g in weights)
        if bad:
            invalid[key] = bad
        meshes[key] = sorted(assigned)
        objects[key] = obj
        keys = obj.data.shape_keys
        if keys:
            for k in list(keys.key_blocks)[1:]:
                morphs[key+'/'+k.name] = k
    if not meshes or not rig.data.bones:
        raise ValueError('Missing rigged meshes or bones')
    start,end=scene.frame_start,scene.frame_end
    if imported:
        # Import leaves the new scene's default timeline intact. Use actual action keys.
        start,end=imported_range(list(b.data.actions),glb)
    if end < start or end-start>599:
        raise ValueError('Split long actions into clips of at most 600 frames')
    def flatten(m):
        return [round(float(x),7) for row in m for x in row]
    points = skin_points(scene, rig, objects, start)
    frames = {}
    for f in range(start,end+1):
        scene.frame_set(f)
        deps = b.context.evaluated_depsgraph_get()
        ev = rig.evaluated_get(deps)
        frames[str(f)] = dict(pose={p.name:flatten(ev.matrix_world @ p.matrix) for p in ev.pose.bones},
                              morph={name:round(k.value,6) for name,k in morphs.items()})
    return dict(blender=b.app.version_string, fps=scene.render.fps/scene.render.fps_base,
                hierarchy={x.name:x.parent.name if x.parent else None for x in rig.data.bones},
                rest={x.name:flatten(x.matrix_local) for x in rig.data.bones},
                meshes=meshes,invalid=invalid,frames=frames,skin=points,anime=bool(scene.get('atelier_anime')))


def compare(a,b):
    errors=[]
    maxima={}
    def compare_values(group,x,y,frame=None):
        if x.keys()!=y.keys():
            errors.append(f'{group} names changed at {frame}')
            return
        for name,v in x.items():
            w=y[name]
            if not isinstance(v,list):
                v,w=[v],[w]
            if len(v)!=len(w) or not all(math.isfinite(k) for k in v+w):
                raise ValueError('Malformed pose or morph')
            error=max(abs(i-j) for i,j in zip(v,w))
            if group not in maxima or error>maxima[group]['error']:
                maxima[group]=dict(error=error,frame=frame,name=name)
    for k in ['hierarchy','meshes']:
        if a[k]!=b[k]:
            errors.append(k+' changed: '+', '.join(sorted(n for n in a[k].keys()|b[k].keys() if a[k].get(n)!=b[k].get(n))[:12]))
    skin = compare_skin(a['skin'], b['skin'])
    if skin['mismatched_meshes'] or any(t['skin'].keys()!=t['meshes'].keys() for t in (a,b)):
        errors.append('Rest vertex positions or named weights changed')
    if not a['meshes'] or not a['hierarchy'] or not a['frames']:
        errors.append('Missing data')
    if a['invalid'] or b['invalid']:
        errors.append('Invalid skin weights')
    if abs(a['fps']-b['fps'])>1e-4:
        errors.append('Frame rate changed')
    if a['frames'].keys()!=b['frames'].keys():
        errors.append('Frame range changed')
    compare_values('rest',a['rest'],b['rest'])
    for f,v in a['frames'].items():
        if f in b['frames']:
            for group in ('pose','morph'):
                compare_values(group,v[group],b['frames'][f][group],f)
    for group,peak in maxima.items():
        if peak['error']>0.0005:
            errors.append(group+' exceeds tolerance')
    return dict(status='fail' if errors else 'pass',errors=errors[:20],blender=a['blender'],
                frames=len(a['frames']),fps=a['fps'],bones=len(a['hierarchy']),skinned_meshes=len(a['meshes']),
                morph_channels=len(next(iter(a['frames'].values()))['morph']) if a['frames'] else 0,
                max_abs_delta=maxima,skin=skin,tolerance=.0005,scope='Blender round trip only')
