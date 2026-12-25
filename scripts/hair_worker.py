"""Isolated HairMesh 1.2 adapter. No changes to persistent preferences or source assets."""
from pathlib import Path
import hashlib
import json
import math
import sys
import tomllib

import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hair_adapter import ADDON, VERSION, binding, label, read, require, validate, weights
import mesh_review

ctx = bpy.context
D = bpy.data


def save(path):
    require(not path.exists(), 'Refusing to replace '+path.name)
    result = bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, check_existing=False)
    require(result == {'FINISHED'}, 'Could not save '+path.name)


def write(path, obj):
    with path.open('x', encoding='utf8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def fresh():
    # Avoid resetting user preferences or unloading the optional extension.
    for obj in list(ctx.scene.objects):
        D.objects.remove(obj, do_unlink=True)


def reference(path, name, cutoff):
    with D.libraries.load(path, link=False) as (src, dest):
        require(name in src.objects, 'Missing reference mesh '+name)
        dest.objects = [name]
    ob = dest.objects[0]
    require(ob.type == 'MESH', 'Expected mesh reference')
    ctx.scene.collection.objects.link(ob)
    ctx.view_layer.update()
    vertices = [ob.matrix_world @ v.co for v in ob.data.vertices]
    faces = [p.vertices[:] for p in ob.data.polygons if cutoff is None or
             all(vertices[i].z >= cutoff for i in p.vertices)]
    require(faces, 'The reference crop contains no polygons')
    ids = {i: k for k, i in enumerate(sorted({i for f in faces for i in f}))}
    D.objects.remove(ob, do_unlink=True)
    D.orphans_purge(do_recursive=True)
    me = D.meshes.new('Hair fitting reference')
    me.from_pydata([vertices[i] for i in ids], [], [[ids[i] for i in f] for f in faces])
    me.update()
    obj = D.objects.new('Head reference', me)
    ctx.scene.collection.objects.link(obj)
    ctx.view_layer.objects.active = obj
    obj.select_set(True)
    ctx.view_layer.update()


def new_card(data, use_head):
    from bl_ext.user_default.hairmesh.core import edit, scene, walls
    from bl_ext.user_default.hairmesh.core.vec3 import Vec3
    from bl_ext.user_default.hairmesh.blender import session, live
    op = bpy.ops.hairmesh
    require(op.new_project(name=data['name'], use_head=use_head) == {'FINISHED'}, 'Cannot start HairMesh')
    root = session.find_root(ctx)
    p = session.get_project(root)
    require(bool(p.head) == use_head, 'Reference was not attached')
    p.settings.step = data['step_mm'] * .001
    p.settings.mergeTrunks = False
    for lock in data['locks']:
        group = edit.addItem(p, 'group', None, {'name': lock['name']})
        p.settings.convChecked.append(group.id)
        edges = []
        for side in ('left', 'right'):
            curve = edit.makeCurve(p, group.id)
            curve.anchors = [edit.newAnchor(p, Vec3(x,z,-y)) for x,y,z in lock[side]]
            edges.append(curve)
        wall = walls.makeSurface(p, *edges)
        wall.p.update(segs=lock['segments'], bulge=lock['bulge'])
        walls.setSecondSurface(p, wall, True)
    scene.settle(p)
    session.save_project(root, p)
    live.update(ctx, root)
    return root, p


def project(cfg, out):
    import importlib
    ext = importlib.import_module(ADDON)
    manifest = tomllib.loads(Path(ext.__file__).with_name('blender_manifest.toml').read_text('utf8'))
    require(manifest['id'] == 'hairmesh' and manifest['version'] == VERSION,
            'This adapter requires HairMesh '+VERSION+' in the user_default repository')
    from bl_ext.user_default.hairmesh.blender import session
    from bl_ext.user_default.hairmesh.core import hairmesh_io, conversion
    from bl_ext.user_default.hairmesh.blender.scene_build import build_project
    from bl_ext.user_default.hairmesh.blender import live
    fresh()
    files = cfg['files']
    path = Path(files['source'])
    if path.suffix.lower() == '.json':
        if 'head' in files:
            reference(files['head'], cfg['head_object'], cfg['minimum'])
        root, p = new_card(validate(read(path)), 'head' in files)
    else:
        p = hairmesh_io.read_project(str(path))
        require(not p.conv and conversion.viewOf(p) is None,
                'Start with live guides without baked meshes or a pending conversion')
        root, _ = build_project(ctx, p, scale=cfg['scale'], curve_objects=False)
        ctx.view_layer.objects.active = root
        root.select_set(True)
        live.update(ctx, root)
    ctx.view_layer.update()
    source = out/'guides.hairmesh'
    hairmesh_io.write_project(str(source), p)
    session.mark_saved(root, str(source))
    frame_view([root.matrix_world @ Vector((a.pos.x, -a.pos.z, a.pos.y)) for a in p.anchors.values()])
    save(out/'guides.blend')


def convert(cfg, out):
    from bl_ext.user_default.hairmesh.blender import session
    from bl_ext.user_default.hairmesh.core import hairmesh_io, conversion
    op = bpy.ops.hairmesh
    bpy.ops.wm.open_mainfile(filepath=str(out/'guides.blend'), load_ui=False, use_scripts=False)
    root = session.find_root(ctx)
    source = out/'guides.hairmesh'
    require(root and root.get('hairmesh_path') == str(source), 'Missing guide project or stale save path')
    p = session.get_project(root)
    reread = hairmesh_io.read_project(str(source))
    require(len(reread.anchors) == len(p.anchors) and len(reread.surfaces()) == len(p.surfaces())
            and p.settings.convChecked == reread.settings.convChecked, 'Guide data did not survive serialization')
    groups = [p.items[i] for i in p.settings.convChecked]
    names = {g.name for g in groups}
    require(1 <= len(groups) <= 256 and all(label(n) for n in names) and len(names) == len(groups), 'Select uniquely named HairMesh groups for conversion')
    starts = {}
    for g in groups:
        curves = [p.items[k] for k in g.children if p.items[k].type == 'curve']
        walls = [p.items[k] for k in g.children if p.items[k].type == 'surface']
        require(len(curves) == 2 and all(len(c.anchors) >= 2 for c in curves)
                and len(walls) == 1 and walls[0].p.get('b2on')
                and {walls[0].a, walls[0].b} == {c.id for c in curves},
                'Use one paired, double-sided strip per group: '+g.name)
        h = curves[0].anchors[0].pos
        starts[g.name] = root.matrix_world @ Vector((h.x, -h.z, h.y))
    require(op.convert() == {'FINISHED'} and p.conv and len(p.conv['entries']) == len(groups),
            'Missing or incomplete conversion')
    require(op.confirm_conversion() == {'FINISHED'} and not p.conv, 'Failed to finalize preview')
    ctx.view_layer.update()
    result = {}
    for ob in ctx.scene.objects:
        if (ob.get('hairmesh_type') != 'mesh' or ob.parent != root or ob.get('hairmesh_group') not in names):
            continue
        key = ob['hairmesh_group']
        require(not ob.get('hairmesh_pending') and key not in result, 'Unexpected or pending group '+key)
        verts = [ob.matrix_world @ v.co for v in ob.data.vertices]
        result[key] = (verts, [f.vertices[:] for f in ob.data.polygons], starts[key])
    require(result.keys() == names and conversion.viewOf(p) == 'baked', 'Baked groups differ from plan')
    return result, dict(version=VERSION, blender=bpy.app.version_string, curves=len(p.curves()),
                        anchors=len(p.anchors), walls=len(p.surfaces()), scale=cfg['scale'])


def unwrap(mesh, origin):
    """Walk the two open ends of a tubular quad strip and unwrap along arc length."""
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        require(bm.faces and all(len(f.verts) == 4 for f in bm.faces), 'Expected nonempty quad strips')
        require(all(e.is_boundary or e.is_manifold for e in bm.edges), 'Non-manifold strand')
        boundary = [v for v in bm.verts if v.is_boundary]
        require(boundary and all(len(v.link_edges) == (3 if v.is_boundary else 4) for v in bm.verts),
                'Use two unwelded ends with nonzero width')
        first = min(boundary, key=lambda v: (v.co-origin).length)
        rim = [first]
        while True:
            ns = [e.other_vert(rim[-1]) for e in rim[-1].link_edges if e.is_boundary]
            require(len(ns) == 2, 'Invalid end loop')
            nxt = min(ns, key=lambda v: v.index) if len(rim) == 1 else next(v for v in ns if v != rim[-2])
            if nxt == first:
                break
            require(nxt not in rim, 'Invalid root ring')
            rim.append(nxt)
        rows, seen = [rim], set(rim)
        while len(seen) < len(bm.verts):
            row = []
            for v in rows[-1]:
                choices = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) not in seen]
                require(len(choices) == 1, 'Unexpected branch or multiple locks in one group')
                row.append(choices[0])
            require(len(set(row)) == len(rim), 'Collapsed cross section')
            rows.append(row)
            seen.update(row)
        require(len(boundary) == 2*len(rim) and all(v.is_boundary for v in rows[-1]), 'Missing tip')
        centers = [sum((v.co for v in r), Vector()) / len(r) for r in rows]
        arc = [0.]
        for a,b in zip(centers, centers[1:]):
            require((a-b).length > 1e-8, 'Collapsed guide step')
            arc.append(arc[-1]+(a-b).length)
        uv = bm.loops.layers.uv.new('Root to tip')
        table = {v:(i, j) for j,row in enumerate(rows) for i,v in enumerate(row)}
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.normal_update()
        sign = 0.
        for face in bm.faces:
            cols = [table[v][0] for v in face.verts]
            seam = max(cols)-min(cols) > 1
            for loop in face.loops:
                i,j = table[loop.vert]
                loop[uv].uv = (1. if seam and i == 0 else i/len(rim), arc[j]/arc[-1])
                sign += face.normal.dot(loop.vert.co - centers[j])
            face.smooth = True
        if sign < 0:
            bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        for edge in bm.edges:
            edge.seam = all(table[v][0] == 0 for v in edge.verts)
        bm.to_mesh(mesh)
        mesh.update()
        return {v.index: arc[j]/arc[-1] for v, (_,j) in table.items()}
    finally:
        bm.free()


def create_meshes(data, cfg):
    files = cfg['files']
    rig = plan = None
    if 'target' in files:
        plan = binding(read(files['bind']))
        require(plan['chains'].keys() == data.keys(), 'Joint mapping must cover exactly the baked groups')
        bpy.ops.wm.open_mainfile(filepath=files['target'], load_ui=False, use_scripts=False)
        rig = ctx.scene.objects.get(plan['rig'])
        require(rig is not None and rig.type == 'ARMATURE', 'Missing target armature')
        require(not ctx.scene.get('atelier_hairmesh') and not any(o.get('atelier_lock') for o in ctx.scene.objects),
                'Use the original target, not a previously attached copy')
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    collection = D.collections.new('Atelier | HairMesh')
    ctx.scene.collection.children.link(collection)
    ctx.scene['atelier_hairmesh'] = collection.name
    ctx.scene['atelier_lock_names'] = json.dumps(sorted(data))
    objects = []
    for name, (points, faces, root) in data.items():
        mesh = D.meshes.new('Lock '+name)
        mesh.from_pydata(points, [], faces)
        mesh.update()
        t = unwrap(mesh, root)
        ob = D.objects.new('SM_HM_'+name, mesh)
        ob['atelier_lock'] = name
        collection.objects.link(ob)
        objects.append(ob)
        if rig:
            chain = plan['chains'][name]
            for joint in dict(chain).values():
                bone = rig.data.bones.get(joint)
                require(bone and bone.use_deform, 'Missing deform bone '+joint)
                if not ob.vertex_groups.get(joint):
                    ob.vertex_groups.new(name=joint)
            for i,u in t.items():
                for joint, value in weights(chain,u).items():
                    ob.vertex_groups[joint].add([i], value, 'REPLACE')
            ob.parent = rig
            ob.matrix_parent_inverse = rig.matrix_world.inverted()
            ob.modifiers.new('Lock skin', 'ARMATURE').object = rig
    ctx.view_layer.update()
    return objects


def measure(objects, bound):
    result = {}
    for ob in objects:
        me = ob.data
        require(ob.type == 'MESH' and len(me.uv_layers) == 1 and not ob.get('hairmesh_type'),
                'Baked geometry still depends on the extension')
        uv = me.uv_layers[0].data
        for poly in me.polygons:
            a,b,c,d = [uv[i].uv for i in poly.loop_indices]
            require(math.isfinite((b-a).cross(d-a)) and abs((b-a).cross(d-a)) > 1e-10,
                    'Collapsed UV in '+ob.name)
        arm = ob.find_armature()
        require(bool(arm) == bound, 'Armature binding mismatch')
        groups = []
        if arm:
            groups = [g.name for g in ob.vertex_groups]
            require(all(arm.data.bones[name].use_deform for name in groups), 'Lost deform bone')
            require(all(1 <= len(v.groups) <= 2 and abs(sum(w.weight for w in v.groups)-1)<1e-5
                        for v in me.vertices), 'Broken hair weights')
        payload = ([list(v.co) for v in me.vertices], [list(p.vertices) for p in me.polygons],
                   [list(v.uv) for v in uv], [[(g.group,g.weight) for g in v.groups] for v in me.vertices],
                   [list(row) for row in ob.matrix_world], groups, arm.name if arm else None)
        key = ob['atelier_lock']
        require(key not in result, 'Duplicate baked lock')
        result[key] = dict(vertices=len(me.vertices), faces=len(me.polygons), joints=groups,
                           sha256=hashlib.sha256(json.dumps(payload, allow_nan=False).encode()).hexdigest())
    audit = mesh_review.audit(objects, False)
    require(audit['status']=='pass', str(audit['blockers'][:6]))
    return dict(meshes=result, audit=audit)


def frame_view(points):
    lo, hi = (Vector(fn(p[k] for p in points) for k in range(3)) for fn in (min,max))
    center = (hi+lo)*.5
    span = (hi-lo).length
    require(span>0 and math.isfinite(span), 'Empty bounds')
    for screen in D.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.region_3d.view_location = center
                space.region_3d.view_distance = span*1.76
                space.clip_start = min(.001, span*.008)
    return center, span


def preview(objects, folder):
    scene = ctx.scene
    keep = {o.name for o in objects}
    for ob in scene.objects:
        if ob.type in {'MESH','CURVE','SURFACE','FONT','META','VOLUME','CURVES'}:
            ob.hide_render = ob.name not in keep
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.use_compositing = scene.render.use_sequencer = scene.render.use_border = False
    scene.render.film_transparent = False
    scene.render.resolution_x = scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.use_file_extension = True
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'SINGLE'
    scene.display.shading.single_color = (.7,.69,.68)
    scene.display.shading.show_cavity = True
    scene.world = D.worlds.new('Review')
    scene.world.color = (.08,.089,.1)
    cam = D.objects.new('Review', D.cameras.new('Orthographic'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type = 'ORTHO'
    graph = ctx.evaluated_depsgraph_get()
    evaluated = [o.evaluated_get(graph) for o in objects]
    points = [o.matrix_world @ v.co for o in evaluated for v in o.data.vertices]
    center, span = frame_view(points)
    cam.data.ortho_scale = span*1.08
    cam.data.clip_start = .0001
    cam.data.clip_end = max(100.,span*10)
    contrast = {}
    for key,a in [('front',0), ('quarter',45), ('side',90), ('back',180)]:
        angle = math.radians(a)
        cam.location = center + Vector((math.sin(angle), -math.cos(angle), .07))*max(1.,2*span)
        cam.rotation_euler = (center-cam.location).to_track_quat('-Z','Y').to_euler()
        path = folder/(key+'.png')
        scene.render.filepath = str(path)
        require(bpy.ops.render.render(write_still=True) == {'FINISHED'}, 'Hair preview failed')
        contrast[key] = mesh_review.pixels(path)
    return contrast


def contact_test(cfg):
    from mathutils.bvhtree import BVHTree
    bpy.ops.wm.open_mainfile(filepath=cfg['source'], load_ui=False, use_scripts=False)
    scene = ctx.scene
    collection = D.collections.get(scene.get('atelier_hairmesh', ''))
    require(collection and collection.objects, 'No generated hair collection in this scene')
    locks = list(collection.objects)
    require(all(ob.get('atelier_lock') and ob.name in scene.objects for ob in locks), 'Unexpected hair object')
    require(sorted(ob['atelier_lock'] for ob in locks) == json.loads(scene['atelier_lock_names']),
            'Incomplete or renamed lock set')
    colliders = [scene.objects[n] for n in cfg['against']]
    require(not set(colliders).intersection(locks), 'Choose external contact meshes')
    report = dict(technical='pass', against=cfg['against'], groups=len(locks), samples={})
    for f in cfg['frames']:
        require(scene.frame_start <= f <= scene.frame_end, 'Frame outside playback range')
        scene.frame_set(f)
        graph = ctx.evaluated_depsgraph_get()

        def mesh(ob):
            ev = ob.evaluated_get(graph)
            require(ev.type == 'MESH' and ev.data.polygons, 'Expected evaluated mesh '+ob.name)
            vertices = [ev.matrix_world @ v.co for v in ev.data.vertices]
            faces = [p.vertices[:] for p in ev.data.polygons]
            return BVHTree.FromPolygons(vertices, faces), faces

        env = {ob.name: mesh(ob)[0] for ob in colliders}
        issues = []
        for ob in locks:
            tree, faces = mesh(ob)
            hits = sum(1 for i,j in tree.overlap(tree) if i < j and not set(faces[i]).intersection(faces[j]))
            if hits:
                issues.append(dict(lock=ob['atelier_lock'], kind='self', pairs=hits))
            for name, other in env.items():
                pairs = tree.overlap(other)
                if pairs:
                    issues.append(dict(lock=ob['atelier_lock'], kind='external', mesh=name,
                                       pairs=len(pairs), example_faces=list(pairs[0])))
        if issues:
            report['technical'] = 'review'
        report['samples'][str(f)] = issues
    return report


def main():
    require(bpy.app.background and {'--offline-mode', '--factory-startup', '--disable-autoexec'} <= set(sys.argv),
            'Use atelier.py in an offline background worker')
    mode, arg = sys.argv[sys.argv.index('--')+1:]
    cfg = read(arg)
    folder = Path(arg).parent
    path = folder/'baked.blend'
    if mode == 'contacts':
        write(folder/'contacts.json', contact_test(cfg))
        return
    bound = 'target' in cfg['files']
    if mode in ('guides', 'build'):
        require('convert' in dir(bpy.ops.hairmesh),
                'HairMesh is unavailable. Install HairMesh '+VERSION+' in the local user_default repository.')
        if mode == 'guides':
            project(cfg, folder)
            return
        data, info = convert(cfg, folder)
        objects = create_meshes(data, cfg)
        if not bound:
            frame_view([v.co for ob in objects for v in ob.data.vertices])
        info.update(measure(objects, bound))
        save(path)
        write(folder/'conversion.json', info)
    else:
        require('convert' not in dir(bpy.ops.hairmesh), 'Independent reopen requires a clean session')
        bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
        objects = list(D.collections[ctx.scene['atelier_hairmesh']].objects)
        if not bound:
            require(not D.texts and not D.curves and len(objects) == len(D.objects), 'Guide remnants found')
        proof = measure(objects, bound)
        proof['contrast'] = preview(objects, folder)
        write(folder/'reopened.json', proof)


if __name__ == '__main__':
    main()
