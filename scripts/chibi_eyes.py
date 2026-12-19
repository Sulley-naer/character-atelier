"""Surface-fitted eye patches and curved lids for new chibi masters."""
from math import pi, sin, sqrt

PARTS = ('White','Eye','Iris','Honey','Pupil','Gleam','Star','Dot')
LIDS = ('Lash','Wing')
VERSION = 'fitted-1'


def aperture(u, size):
    """Upper, lower and closed lid heights for a signed inner-to-outer coordinate."""
    cap = max(.00001, 1-u*u)**.57
    mid = 2.067 + .009*size*u
    return (mid + .106*size*cap, mid - .086*size*cap, mid - .020*size*cap)


def projector(skin):
    import bpy
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    surface = BVHTree.FromObject(skin, deps)

    def front(x, z):
        hit = surface.ray_cast((x, -2., z), (0, 1, 0), 4.)[0]
        if hit is None:
            raise ValueError('Eye outside face')
        return hit.y
    return front


def eyes(skin, size):
    from couture import SIDES, S, H, mesh, path
    front = projector(skin)
    width = .141 * size
    gap = .226

    def animate(obj, lid=False):
        obj.shape_key_add(name='Basis')
        key = obj.shape_key_add(name='Blink')
        for pt in key.data:
            x, y, z = pt.co
            u = (abs(x)-gap)/width
            top, _, h = aperture(u, size)
            # The top line keeps its thickness. All the colour patches meet
            # at the same curved crease, in the same depth order as at rest.
            if lid:
                h += .62*(z-top)
            depth = front(x, z)-y
            pt.co.z = h
            pt.co.y = front(x, h)-depth
        for frame, value in ((1,0),(16,0),(19,1),(22,0),(49,0)):
            key.value = value
            key.keyframe_insert('value', frame=frame)

    for side, suffix in SIDES:
        def patch(name, dx, dz, rx, rz, depth, material):
            vertices = []
            cols, rows = 41, 11
            for j in range(rows):
                for i in range(cols):
                    t = side*(2*i/(cols-1)-1)*.9998
                    x = side*(gap+(dx+rx*t)*size)
                    u = (abs(x)-gap)/width
                    high, low, _ = aperture(u,size)
                    if name != 'White':
                        dz0 = size*rz*sqrt(1-t*t)
                        low = max(low, 2.067+dz*size-dz0)
                        high = min(high, 2.067+dz*size+dz0)
                    if high <= low:
                        raise ValueError('Eye patch not contained by lids ' + name)
                    z = low+(high-low)*j/(rows-1)
                    y = front(x,z)-depth-.005*(1-u*u)
                    vertices.append((x,y,z))
            faces = [(k,k+1,k+cols+1,k+cols) for j in range(rows-1) for i in range(cols-1)
                     for k in (j*cols+i,)]
            animate(mesh(name+suffix,vertices,faces,material,H))

        patch('White',0,0,.141,.100,.005,'Ivory')
        patch('Eye',-.004,.007,.095,.105,.008,'Ink')
        patch('Iris',-.004,.005,.081,.094,.010,'eyes')
        patch('Honey',-.004,-.030,.066,.051,.012,'Amber')
        patch('Pupil',-.004,.016,.035,.054,.014,'Ink')
        patch('Gleam',-.004,-.040,.019,.022,.016,'gold')
        patch('Star',-.004-side*.031,.047,.019,.021,.018,'Ivory')
        patch('Dot',-.004+side*.048,-.020,.010,.011,.019,'Ivory')
        for label, lo, hi, radius in [('Lash',-.9997,.9997,.014),('Wing',.61,1.175,.012)]:
            knots = []
            for j in range(31):
                t = j/30
                u = lo+(hi-lo)*t
                x = side*(gap+width*u)
                top, _, _ = aperture(u, size)
                z = top
                if label == 'Lash':
                    taper = .07+sin(pi*t)**.53*(.76+.60*t)
                else:
                    z = max(top, 2.131+size*.040*t)
                    taper = .04+sin(pi*t)**.65
                knots.append((x,front(x,z)-.026,z,taper))
            obj = path(label+suffix,knots,radius*size,'Ink',H,.15,N=10,steps=3)
            animate(obj,True)
        brow = []
        for x, z, w in ((.111,2.251,.14),(.218,2.298,1),(.329,2.299,.1)):
            brow.append((side*x, front(side*x,z)-.009, z, w))
        path('Brow'+suffix,brow,.009,'Cinnamon',H,.48)
    S['atelier_eyes'] = VERSION
