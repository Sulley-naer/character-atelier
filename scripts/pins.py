"""Shape a curved hair ornament against the actual front of the stylized locks."""
from math import sin, cos, pi
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
from couture import S, H, TAU, path, oval
from figure import CHIN


def hair_front():
    xyz,faces=[],[]
    for ob in S.objects:
        if ob.get('atelier_role')!='hair':
            continue
        offset=len(xyz)
        xyz.extend(v.co.copy() for v in ob.data.vertices)
        faces.extend([offset+j for j in f.vertices] for f in ob.data.polygons)
    tree=BVHTree.FromPolygons(xyz,faces)
    def front(x,z):
        hit=tree.ray_cast((x,-1,CHIN+z),(0,1,0),2.)[0]
        return None if hit is None else hit.y
    return front


def moon(side):
    """Fit a tangent arc to the hair envelope, with a real mounting pin."""
    front=hair_front()
    cx,cz=.333,.692
    # Smooth a local envelope over many strands. A point-by-point projection
    # would fold the metal into every gap between two locks.
    support=[]
    for i in range(-15,16):
        for j in range(-15,16):
            x,z=cx+.009*i,cz+.009*j
            y=front(side*x,z)
            if y is not None:
                support.append((x,z,y))
    if not support:
        raise ValueError('No temple locks under the hairpin')
    # A locally supported paraboloid bridges individual partings without
    # forcing the whole crescent to stand off from the thickest lock.
    def height(x,z):
        return min(v+.69*(x-u)+.15*(z-w)+11*((x-u)**2+(z-w)**2)
                   for u,w,v in support)-.016
    offset=0.
    def place(x,z,lift=0.):
        return V((side*x,height(x,z)-lift-offset,CHIN+z))
    pts=[]
    for i in range(37):
        a=.62+i*(TAU-1.24)/36
        pts.append((*place(cx+.082*cos(a),cz+.098*sin(a)),.026+sin(i*pi/36)**.8))
    for _ in range(3):
        pts=[pts[0]]+[(p[0],.26*a[1]+.48*p[1]+.26*b[1],*p[2:])
                      for a,p,b in zip(pts,pts[1:],pts[2:])]+[pts[-1]]
    rim=path('Crescent',pts,.021,'gold',H,.61,N=14,steps=2)
    # Measure the completed rim, including its thickness. Move the socket
    # and the rest of the ornament with it if a strand covers the edge.
    gaps=[]
    for v in rim.data.vertices:
        y=front(v.co.x,v.co.z-CHIN)
        if y is not None:
            gaps.append(y-v.co.y)
    if gaps and sum(g<=0 for g in gaps)>.005*len(gaps):
        offset=max(0.,.001-sorted(gaps)[len(gaps)//250])
        for v in rim.data.vertices:
            v.co.y-=offset
        rim.data.update()
        pts=[(x,y-offset,z,r) for x,y,z,r in pts]
    # A short bar fixes the gold crescent and the four-pointed star.
    x0=cx-.070
    seen=front(side*x0,cz)
    if seen is None:
        raise ValueError('Pin anchor missed the fringe')
    p=place(x0,cz)
    stud=V((p.x,seen+.018,p.z))
    oval('PinPost',(p+stud)*.5,(.011,abs(p.y-stud.y)*.5+.003,.011),'gold')
    path('PinRail',[place(cx-.081+.106*i/6,cz,-.006) for i in range(7)],
         .005,'gold',N=10)
    x=cx+.026
    oval('PinJewel',place(x,cz,.003),(.016,.016,.022),'accent',N=18)
    for i in range(4):
        a=TAU*i/4
        path('StarPin',[(*place(x,cz,.009),1),(*place(x+.042*cos(a),cz+.063*sin(a),.009),.02)],
             .013,'Ivory',N=10)
    # Start both chains on the lower rim, rounding the side of the temple.
    for j in (0,1):
        a=4.64+.44*j
        start=V(pts[round((a-.62)*36/(TAU-1.24))][:3])
        x=.412+.034*j
        z=.215+.12*j
        end=V((side*x,start.y+.063+.017*j,CHIN+z))
        mid=(start+end)*.5+V((side*.01,-.007,.0))
        path('Chain',[start, mid, end],.0038,'gold',steps=6)
        oval('PinLink',start,(.010,.011,.012),'gold')
        oval('Pendant',end-V((0,0,.04)),(.014,.014,.049),'gold' if j else 'accent',N=18)
