"""Template-space proportions shared by the rig, rest meshes and removable pieces."""
from mathutils import Vector
from sample import H


def rise(c):
    return .76*(c.get('leg_scale',1)-1)


def height(c):
    return 1.79+rise(c)+(1.45 if c['hair']=='buns' else 1.25)*c.get('head_scale',1)


def point(p,c,head=False):
    x,y,z=p
    if head:
        scale=c.get('head_scale',1)
        return Vector((x*scale,y*scale,1.79+(z-1.79)*scale+rise(c)))
    k=min(1,max(0,(z-.27)/.76))
    return Vector((x*c.get('width_scale',1),y,z+rise(c)*k))


def fit_meshes(c,objects):
    if not any(c.get(k,1)!=1 for k in ('head_scale','leg_scale','width_scale')):
        return
    from mathutils import Matrix
    h=c.get('head_scale',1)
    tr=Matrix.Diagonal((h,h,h,1.0))
    tr.translation.z=rise(c)+1.79*(1-h)
    for o in objects:
        if o.type!='MESH' or not o.find_armature():
            continue
        if H in o.vertex_groups:
            o.data.transform(tr,shape_keys=True)
        else:
            for v in o.data.vertices:
                v.co=point(v.co,c)
        o.data.update()
