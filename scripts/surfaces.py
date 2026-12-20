"""Compare evaluated world positions in the two versions of an anime mesh."""
import tempfile
from pathlib import Path

import bpy
import numpy as np
from mathutils.kdtree import KDTree
from rig_audit import POSITION_EPS, imported_range


def meshes():
    result = {}
    from layers import excluded
    skip = excluded(bpy.context.scene)
    for obj in bpy.context.scene.objects:
        if obj.name in skip or obj.type != 'MESH' or not obj.find_armature():
            continue
        key = obj.name.removeprefix('Geo_') if obj.name.startswith('Geo_SM_') else obj.name
        if key in result:
            raise ValueError('Ambiguous mesh ' + key)
        result[key] = obj
    if not result:
        raise ValueError('No skinned meshes')
    return result


def sample(objects, frame):
    bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame))
    graph = bpy.context.evaluated_depsgraph_get()
    result = {}
    for name, obj in objects.items():
        evaluated = obj.evaluated_get(graph)
        points = evaluated.data.vertices
        coords = np.empty(3 * len(points), dtype='f')
        points.foreach_get('co', coords)
        matrix = np.asarray(evaluated.matrix_world)
        world = coords.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]
        if not len(world) or not np.isfinite(world).all():
            raise ValueError('Empty or invalid coordinates in ' + name)
        result[name] = world
    return result


def directed_distance(source, target):
    tree = KDTree(len(target))
    for i, point in enumerate(target):
        tree.insert(point, i)
    tree.balance()
    return max(tree.find(p)[2] for p in source)


def distance(a, b):
    if len(a) == len(b):
        peak = np.linalg.norm(a - b, axis=1).max()
        if peak <= POSITION_EPS:
            return float(peak)
    # Export can reorder or duplicate vertices at seams.
    return max(directed_distance(a, b), directed_distance(b, a))


def eye_samples(objects,first,*,gaze=False):
    """Compare the eye motion after factoring out whole-head interpolation."""
    from face_review import LAYERS
    from occlusion_review import FRAMES
    if gaze:
        from gaze_review import SUBFRAMES as FRAMES
        from gaze import LAYERS
    scene=bpy.context.scene
    eye={name:objects[name] for name in LAYERS}
    rig=objects['SM_Face'].find_armature()
    def head():
        deps=bpy.context.evaluated_depsgraph_get()
        arm=rig.evaluated_get(deps)
        return arm.matrix_world @ arm.pose.bones['head'].matrix
    scene.frame_set(first)
    initial=head()
    result={}
    for when in FRAMES:
        offset=float(when)-1
        if offset.is_integer():
            continue
        points=sample(eye,first+offset)
        mat=np.asarray(initial @ head().inverted())
        result[when]={name:xyz@mat[:3,:3].T+mat[:3,3] for name,xyz in points.items()}
    return result


def check(glb,folder=None):
    scene = bpy.context.scene
    objects = meshes()
    digits = ('thumb', 'index', 'middle', 'ring', 'little')
    fingers = {f'{d}_{i:02}.{s}' for d in digits for i in range(1, 4) for s in 'LR'}
    used = {o.vertex_groups[g.group].name for o in objects.values()
            for v in o.data.vertices for g in v.groups if g.weight > .05}
    weighted = len(fingers & used)
    first = scene.frame_start
    count=scene.frame_end-first+1
    if count<1:
        raise ValueError('Invalid source frame range')
    import json
    card=json.loads(scene.get('design','{}'))
    eyes=card.get('blink_mode')=='occlusion'
    boots='boot_form' in card
    if boots:
        import boot_review
        boots_source=boot_review.samples(scene,objects,first)
    glance='gaze_form' in card
    if glance:
        import gaze_review
        gaze_original=eye_samples(objects,first,gaze=True)
    if eyes:
        original=eye_samples(objects,first)
    # Retain a single full-body frame in RAM. The temporary buffer lives in the job
    # directory and closes on success, import failure and validation errors.
    with tempfile.TemporaryFile(dir=folder) as cache:
        lengths={}
        for frame in range(first,first+count):
            data=sample(objects,frame)
            sizes={name:len(points) for name,points in data.items()}
            if frame==first:
                lengths=sizes
            if lengths!=sizes:
                raise ValueError('Animated topology cannot be compared by skin')
            for name in lengths:
                cache.write(np.ascontiguousarray(data[name],dtype='<f8').tobytes())
            del data
        size=cache.tell()
        cache.seek(0)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if bpy.ops.import_scene.gltf(filepath=glb) != {'FINISHED'}:
            raise RuntimeError('Unable to import GLB')
        imported = meshes()
        if imported.keys()!=lengths.keys():
            raise ValueError('Unexpected mesh set')
        start,end=imported_range(list(bpy.data.actions),Path(glb))
        if end-start+1!=count:
            raise ValueError('Frame count changed')
        peak,worst=0,None
        for index in range(count):
            actual=sample(imported,start+index)
            for name,n in lengths.items():
                points=np.frombuffer(cache.read(n*24),dtype='<f8').reshape(n,3)
                delta=distance(points,actual[name])
                if delta>peak:
                    peak,worst=delta,[name,first+index]
        if cache.tell()!=size:
            raise ValueError('Unexpected coordinate cache length')
    passed = peak <= POSITION_EPS and weighted == len(fingers)
    detail={}
    if boots:
        boots_imported=boot_review.samples(bpy.context.scene,imported,start)
        detail['boots']=boot_review.compare(boots_source,boots_imported,distance)
        passed=passed and boot_review.exchange_ok(dict(surfaces=detail))
    if glance:
        exchange=eye_samples(imported,start,gaze=True)
        error={f:max(distance(points,exchange[f][k]) for k,points in row.items())
               for f,row in gaze_original.items()}
        detail['gaze']=dict(meshes=len(next(iter(gaze_original.values()))),
                            frame_error_m=error,space='first-pose head')
        passed=passed and gaze_review.exchange_ok(dict(surfaces=detail))
    if eyes:
        result=eye_samples(imported,start)
        deltas={when:max(distance(pts,result[when][name]) for name,pts in row.items())
                for when,row in original.items()}
        detail['eyelids']=dict(meshes=len(next(iter(original.values()))),
                               frame_error_m=deltas,space='first-pose head')
        passed=passed and max(deltas.values())<=POSITION_EPS
    return dict(status='pass' if passed else 'fail', blender=bpy.app.version_string,**detail,
                frames=count, weighted_finger_bones=weighted, skinned_meshes=len(imported),
                vertices_per_frame=sum(lengths.values()), max_observed_distance_m=peak,
                temporary_bytes=size, mesh_and_frame=worst, tolerance_m=POSITION_EPS,
                scope='Evaluated world positions by index or bidirectional nearest point per mesh. No topology or collision tests.')
