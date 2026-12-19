"""Measure projected apertures and skin clearance in head space on a reopened scene."""
from math import isfinite

FRAMES = {'1':0., '17':.259259, '17.5':.5, '18':.740741, '19':1., '20':.740741,
          '20.5':.5, '21':.259259, '22':0., '49':0.}
PARTS = {f'SM_{part}.{side}' for side in 'LR' for part in ('White','Eye','Iris','Pupil')}


def protocol(card):
    if card.get('blink_mode')=='occlusion':
        import occlusion_review
        return occlusion_review.SCHEMA
    return 'atelier-aperture-2'


def measure(scene):
    import json
    card=json.loads(scene.get('design','{}'))
    if card.get('blink_mode')=='occlusion':
        import occlusion_review
        return occlusion_review.measure(scene,card)
    import bpy
    import numpy as np
    from mathutils.bvhtree import BVHTree
    first, sub = scene.frame_current, scene.frame_subframe
    result = {}
    skin = scene.objects['SM_Face']
    rig = skin.find_armature()
    try:
        for when in FRAMES:
            f = float(when)
            scene.frame_set(int(f), subframe=f-int(f))
            deps = bpy.context.evaluated_depsgraph_get()
            arm = rig.evaluated_get(deps)
            # Eliminate the head tilt of the greeting before measuring visible height.
            local = arm.data.bones['head'].matrix_local @ (
                arm.matrix_world @ arm.pose.bones['head'].matrix).inverted()

            def points(ob):
                matrix = local @ ob.matrix_world
                return [matrix @ v.co for v in ob.data.vertices]

            face = skin.evaluated_get(deps)
            vertices = points(face)
            span = max(v.z for v in vertices)-min(v.z for v in vertices)
            bvh = BVHTree.FromPolygons(vertices,[p.vertices[:] for p in face.data.polygons])
            row = result[when] = {}
            closed = {}
            for name in sorted(PARTS):
                obj = scene.objects[name].evaluated_get(deps)
                pts = points(obj)
                obj.data.calc_loop_triangles()
                triangles = np.array([p.vertices[:] for p in obj.data.loop_triangles])
                xz = np.array([(v.x,v.z) for v in pts])[triangles]
                a, b = xz[:,1]-xz[:,0], xz[:,2]-xz[:,0]
                area = float(np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0]).sum())*.5/(span*span)
                if when == '19':
                    closed[name] = np.array([(v.x,v.z) for v in pts]) / span
                depths = []
                for p in pts:
                    loc = bvh.ray_cast((p.x,p.y-2*span,p.z),(0.,1.,0.),4*span)[0]
                    if loc is not None:
                        depths.append((loc.y-p.y)/span)
                row[name] = dict(area=round(area,9), count=len(pts),
                    clear=sum(v>0 for v in depths), max_gap=round(max(depths,default=0),7),
                    weight=round(scene.objects[name].data.shape_keys.key_blocks['Blink'].value,6))
            if when == '19':
                # A wholly misplaced, flattened pupil can have zero projected
                # area. Check every closed point against the white's crease.
                for name, xz in closed.items():
                    ref = closed['SM_White.' + name[-1]]
                    order = ref[:,0].argsort()
                    line = np.interp(xz[:,0], ref[order,0], ref[order,1])
                    gap = np.maximum(abs(xz[:,1]-line), np.maximum(
                        xz[:,0]-ref[:,0].max(), ref[:,0].min()-xz[:,0]))
                    row[name]['crease_error'] = round(float(gap.max()),7)
    finally:
        scene.frame_set(first,subframe=sub)
    report = dict(schema='atelier-aperture-2',frames=result, scope='Front projection in head space, core eye layers against skin. '
                  'Does not judge the hair, highlights, lash silhouette or appearance.')
    report['blockers'] = issues(report)
    report['status'] = 'fail' if report['blockers'] else 'pass'
    return report


def issues(data):
    import occlusion_review
    if isinstance(data,dict) and data.get('schema')==occlusion_review.SCHEMA:
        return occlusion_review.issues(data)
    def number(x):
        return type(x) in (float, int) and isfinite(x)
    if (not isinstance(data,dict) or not isinstance(data.get('frames'),dict)
            or data['frames'].keys()!=FRAMES.keys() or any(
                not isinstance(row,dict) or row.keys()!=PARTS for row in data['frames'].values())):
        return ['缺少双眼的睁眼、半闭、闭眼或回位数据']
    results = []
    for name in sorted(PARTS):
        frames = data['frames']
        first = frames['1'][name]
        if (not isinstance(first,dict) or not number(first.get('area')) or first['area'] < .00025):
            results.append('眼片缺少有效的睁眼面积 '+name)
            continue
        for key, value in FRAMES.items():
            r = frames[key][name]
            if (not isinstance(r,dict) or type(r.get('count')) is not int or r['count']<30
                    or r['count']!=first.get('count') or r.get('clear')!=r['count']
                    or not number(r.get('max_gap')) or not 0<r['max_gap']<.035
                    or not number(r.get('weight')) or abs(r['weight']-value)>.0001
                    or not number(r.get('area')) or r['area']<0
                    or (key=='19' and data.get('schema')=='atelier-aperture-2'
                        and (not number(r.get('crease_error')) or not 0<=r['crease_error']<=.0015))
                    or abs(r['area']/first['area']-(1-value))>.005):
                results.append(f'检查 {name} 在第 {key} 帧的眼片面积与脸部遮挡')
                break
    return results
