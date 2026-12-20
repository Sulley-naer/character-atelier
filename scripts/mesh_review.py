"""Read-only checks on editable mesh data. Boundary edges can be intentional."""
from collections import Counter
from math import isfinite


def audit(objects, template):
    import bmesh
    import bpy
    summary = Counter()
    findings, blockers = {}, []
    for ob in objects:
        m = ob.data
        if not m.vertices or not m.polygons:
            blockers.append([ob.name,'empty_mesh'])
            continue
        bm=bmesh.new()
        try:
            bm.from_mesh(m)
            counts=dict(vertices=len(bm.verts),faces=len(bm.faces),
                        triangles=sum(len(f.verts)-2 for f in bm.faces),
                        quads=sum(len(f.verts)==4 for f in bm.faces),
                        boundary=sum(e.is_boundary for e in bm.edges),
                        loose_vertices=sum(not v.link_edges for v in bm.verts),
                        loose_edges=sum(e.is_wire for e in bm.edges),
                        overused_edges=sum(len(e.link_faces)>2 for e in bm.edges),
                        winding=sum(e.is_manifold and not e.is_contiguous for e in bm.edges),
                        zero_faces=sum(f.calc_area()<=0 for f in bm.faces),
                        invalid_positions=sum(not all(isfinite(c) for c in v.co) for v in bm.verts))
        finally:
            bm.free()
        if template:
            rig=ob.find_armature()
            if not rig:
                blockers.append([ob.name,'no_armature'])
            else:
                bones={g.index for g in ob.vertex_groups if g.name in rig.data.bones}
                def invalid(v):
                    w=[g.weight for g in v.groups if g.group in bones and g.weight>0]
                    return not 1<=len(w)<=4 or not abs(sum(w)-1)<=1e-4
                counts['invalid_weights']=sum(invalid(v) for v in m.vertices)
        summary.update(counts)
        issues={k:n for k,n in counts.items() if n and k not in ('vertices','faces','triangles','quads')}
        if issues:
            findings[ob.name]=issues
            for k in issues:
                if k!='boundary' or ob.get('atelier_role') or ob.get('atelier_boot') or ob.name in ('SM_Trousers','SM_Face'):
                    blockers.append([ob.name,k])
    if template:
        rig=next((o for o in bpy.context.scene.objects if o.type=='ARMATURE'),None)
        if rig:
            for bone in rig.data.bones:
                if bone.parent and bone.name.split('.')[0] in ('upper_arm','forearm','hand','shin','foot','toe'):
                    if (bone.head_local-bone.parent.tail_local).length>1e-5:
                        blockers.append([bone.name,'joint_gap'])
    return dict(status='fail' if blockers else 'pass',totals=dict(summary),findings=findings,
                blockers=blockers,scope='Editable mesh only. Open sheets listed. No collision, artistic or UV approval.')


def pixels(path):
    import bpy
    import numpy as np
    from pathlib import Path
    path = Path(path)
    img=bpy.data.images.load(str(path), check_existing=False)
    try:
        arr=np.empty(len(img.pixels),dtype=np.float32)
        img.pixels.foreach_get(arr)
        rgb=arr.reshape(-1,4)[:,:3]
        span=float(np.max(np.ptp(rgb,axis=0)))
        if not np.isfinite(rgb).all() or span<.01:
            raise ValueError('Blank or invalid render: '+path.name)
        return round(span,5)
    finally:
        bpy.data.images.remove(img)
