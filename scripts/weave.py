"""Tools for building editable garment shells and weighted continuous body surfaces."""
from math import exp, pi, cos, sin
from bisect import bisect_right

TAU = 2*pi


def ease(x):
    t = min(1.,max(0.,x))
    return t*t*(3-2*t)


def bump(t):
    return exp(-t*t)


def interp(rows, level):
    """Smooth non-uniform section interpolation without extrapolating end slopes."""
    if level <= rows[0][0]:
        return rows[0][1:]
    if level >= rows[-1][0]:
        return rows[-1][1:]
    i = bisect_right([row[0] for row in rows],level)-1
    a,b = rows[i:i+2]
    before,after = rows[max(0,i-1)],rows[min(i+2,len(rows)-1)]
    length = b[0]-a[0]
    t = (level-a[0])/length
    vals = []
    for j in range(1,len(a)):
        u = length*(b[j]-before[j])/(b[0]-before[0])
        v = length*(after[j]-a[j])/(after[0]-a[0])
        vals.append(a[j]+t*(u+t*(3*(b[j]-a[j])-2*u-v+t*(2*(a[j]-b[j])+u+v))))
    return tuple(vals)


def mix(a,b,k):
    return tuple(x+(y-x)*k for x,y in zip(a,b))


def influences(weights):
    """Validate the raw values, then use the same cutoff as Blender glTF."""
    from math import isfinite, isclose
    if (not weights or any(not isfinite(v) or v<0 for v in weights.values())
            or not isclose(sum(weights.values()),1.,abs_tol=1e-5)
            or sum(v>0 for v in weights.values())>4):
        raise ValueError('Invalid skin weights')
    kept={k:v for k,v in weights.items() if v>.0001}
    total=sum(kept.values())
    return {k:v/total for k,v in kept.items()}


def blend(a,b,k):
    if k<=0:return {a:1.}
    if k>=1:return {b:1.}
    return {a:1.-k,b:k}


def spine(z):
    if z<4.55:
        return blend('spine_01','spine_02',ease((z-4.13)/.38))
    return blend('spine_02','spine_03',ease((z-4.79)/.45))


def sleeve_bind(d,side,radial=None):
    if d<.38:
        return blend('clavicle'+side,'upper_arm'+side,.30+.70*ease((d+.12)/.48))
    if d>2.15:
        return blend('forearm'+side,'hand'+side,ease((d-2.245)/.14))
    if radial is not None:
        # The compression side begins flexing earlier. A quintic profile
        # joins the rigid shaft without a curvature step at either end.
        t=min(1.,max(0.,.5+(d-1.20)/(1.34+.147*radial)))
        weight=t**3*(10+t*(-15+6*t))
        if weight<.001:weight=0.
        if weight>.999:weight=1.
        return blend('upper_arm'+side,'forearm'+side,weight)
    return blend('upper_arm'+side,'forearm'+side,ease((d-.69)/1.02))


def arm_point(s,d,u,v):
    # Perpendicular axes, positive u towards the outside of either arm.
    from figure import arm
    from mathutils import Vector
    origin,axis = arm(s)
    width = Vector((s*.959,0,.276)).normalized()
    depth = width.cross(axis)*s
    return origin+axis*d+width*u+depth*v


class Net:
    def __init__(self):
        self.points=[]
        self.weights=[]
        self.faces=[]
        self.landmarks={}

    def add(self,co,weights,landmark=None):
        if landmark is not None:
            self.landmarks[len(self.points)]=landmark
        self.points.append(tuple(co))
        self.weights.append({weights:1.} if isinstance(weights,str) else weights)
        return len(self.points)-1

    def bridge(self,a,b,loop=True):
        if len(a)!=len(b):
            raise ValueError('Different edge counts')
        for i in range(len(a) if loop else len(a)-1):
            j=(i+1)%len(a)
            self.faces.append((a[i],a[j],b[j],b[i]))

    def finish(self,name,material,role,sub=0,ready=False):
        import bpy
        import bmesh
        import sample
        if not self.points or not self.faces:
            raise ValueError('Empty surface '+name)
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.points,[],self.faces)
        mesh.update()
        bm=bmesh.new()
        try:
            bm.from_mesh(mesh)
            if any(not e.is_manifold for e in bm.edges):
                raise ValueError('Open shell '+name)
            bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
            if bm.calc_volume(signed=True)<0:
                bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
            bm.to_mesh(mesh)
        finally:
            bm.free()
        layer=iter(self.weights)
        def bind(_):
            return influences(next(layer))
        obj=sample.mount(bpy.data.objects.new(name,mesh),name,material,bind)
        obj['atelier_role']=role
        if ready:
            obj['atelier_fitted']=True
        if sub:
            mod=obj.modifiers.new('Contour','SUBSURF')
            mod.levels=mod.render_levels=sub
            obj.modifiers.move(1,0)
        return obj


def shell(name,rows,mat,role,loop=True,sub=0,ready=False):
    """Join offset skins at every free edge, including side returns on open panels."""
    net=Net()
    pairs=[]
    for row in rows:
        outer,inner=[],[]
        for o,i,w in row:
            outer.append(net.add(o,w))
            inner.append(net.add(i,w))
        if pairs:
            for k,ring in enumerate((outer,inner)):
                net.bridge(pairs[-1][k],ring,loop)
        pairs.append((outer,inner))
    for end in (pairs[0],pairs[-1]):
        net.bridge(*end,loop=loop)
    if not loop:
        for end in (0,-1):
            net.bridge([r[0][end] for r in pairs],[r[1][end] for r in pairs],False)
    obj=net.finish(name,mat,role,sub,ready)
    obj['atelier_layers']=2
    obj['atelier_rows']=len(pairs)
    obj['atelier_cols']=len(pairs[0][0])
    return obj
