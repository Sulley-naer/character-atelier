"""Lasted walking boots. Pattern space uses head lengths, with -Y forward."""
from math import sin, cos, pi, sqrt, tau
from weave import ease, bump, interp, shell, influences

COLS=80
SOLE_STEPS=80
ANKLE=.343
TOP=.094
SHAFT=[(.445,.149,.182,.009),(.514,.141,.168,.017),(.603,.139,.164,.021),
       (.71,.146,.174,.025),(.815,.152,.179,.031),(.98,.161,.191,.037),
       (1.13,.174,.207,.043),(1.31,.194,.221,.030),(1.48,.202,.226,.011),
       (1.68,.197,.219,-.009),(1.81,.196,.215,-.027)]


def profile(y,spec):
    # Both support patches are coplanar. A spring at the toe leads into a
    # rounded tread, a recessed shank and a separate heel silhouette.
    w=spec['welt']
    arch=ease((y+.386)/.214)*(1-ease((y+.114)/.099))
    spring=ease((-y-.544)/.259)
    return (.046*arch+.039*spring,
            TOP*w+.013*arch+.029*ease((y+.474)/.36)+.029*spring)


def last(spec):
    return -.782+.042*(spec['toe']-1),.195


def span(t,spec):
    # t runs from the toe to the heel. More volume at the first metatarsal,
    # a hollow on the medial side, and a narrower seat under the heel.
    u=2*t-1
    toe=spec['toe']
    wide=1+(toe-1)*(.34+.66*(1-ease((t-.33)/.27)))
    envelope=sqrt(max(0.,1-u*u))*(1+.52*u*u)
    half=(.179+.017*bump((t-.29)/.15)-.027*bump((t-.615)/.145)
          +.016*bump((t-.87)/.12))*wide*envelope
    offset=-.028*bump(t/.225)+.019*bump((t-.595)/.187)
    return offset,half


def shoe_weight(p,side):
    _,y,z=p
    toe=ease((-y-.373)/.273)
    # Keep the gradient broad across the inside of a dorsiflexed ankle.
    # A forefoot mask here creates a second steep gradient below the shin.
    leg=ease((z-.166)/.376)*(1-ease((-y-.205)/.383)*(1-ease((z-.409)/.119)))
    # The front of the shaft must rotate with the shin even on wider legs.
    toe*=1-ease((z-.333)/.104)
    return influences({'toe'+side:toe,'foot'+side:(1-toe)*(1-leg),'shin'+side:(1-toe)*leg})


def shaft_top(a,pants,spec):
    crest=.5+.5*sin(a)
    if pants:
        return .850+.118*(spec['shaft']-1)+.013*crest-.011*cos(a)
    return 1.454*spec['shaft']+.074*crest-.027*cos(a)+.013*sin(2*a)


def upper(a,k,pants,spec,extra=0.):
    """A longitudinal station. k goes from the welt to the top of the shaft."""
    u,v=sin(a),-cos(a)
    t=(1+v)*.5
    lo,hi=last(spec)
    y=lo+(hi-lo)*t
    offset,half=span(t,spec)
    x=offset+(half if u>=0 else -half)
    sole=profile(y,spec)[1]
    # This is the reference surface for the overlays. seated() turns the
    # actual outer skin down onto the welt and the lining upward.
    entry=sole+.00018+.00122*(1-ease((y-.046)/.075))
    # Arrange the vamp in curves between the toe and heel. Keep its thickness
    # along the turn by moving the lining down as the surface turns upward.
    if k<=1:
        g=spec['instep']
        ztop=.445
        w,d,centre=SHAFT[0][1:]
        shrink=ease((k-.145)/.855)
        f=shrink if v<0 else ease(k)
        xx=x*(1-f)+w*u*f
        yy=y*(1-shrink)+(centre+d*v)*shrink
        rise=entry+(ztop-entry)*k
        drop=(.61-1.25*(g-1))*(1-ease((t-.01)/.62))
        rise+=.019*(1-ease(t/.415))*sin(pi*k)**2*(1-ease((k-.25)/.45))
        rise-=(ztop-entry)*drop*k*(1-k)
        rise+=.006*sin(3*a+.4)*sin(pi*k)**2*bump((v+.56)/.44)
        # Use a mostly vertical lining in the near-horizontal instep.
        slant=sin(pi*k)**2*max(0,-v)**2
        return (xx+extra*u, yy+extra*v*(1-.84*slant),rise+extra*slant)
    top=shaft_top(a,pants,spec)
    z=.445+(top-.445)*(k-1)
    w,d,cy=interp(SHAFT,z)
    fade=ease((z-.445)/.09)
    # Two asymmetrical break lines above the foot and an inset back stay.
    crinkle=.010*bump((z-.552-.051*u+.029*v)/.027)
    crinkle-=.006*bump((z-.6+.054*u-.028*v)/.035)
    crinkle+=.006*bump((z-.68-.061*u)/.033)*(.5+.5*u)
    extra+=crinkle*fade
    if pants:
        release=ease((z-.604)/.182)
        w+=.043*release
        d+=.051*release
        cy-=.006*release
    else:
        w+=.008*ease((z-1.28)/.22)
        d+=.009*ease((z-1.28)/.22)
    return ((w+extra)*u,cy+(d+extra)*v,z)


def sole_ring(t,spec):
    """Rounded transverse sections with a raised welt and a flat sole."""
    lo,hi=last(spec)
    y=lo+(hi-lo)*t
    offset,half=span(t,spec)
    bottom,top=profile(y,spec)
    h=top-bottom
    width=half*(1+.078*spec['welt'])
    section=[(-.95,.025),(-.888,0),(-.70,0),(-.43,0),(0,0),
             (.43,0),(.70,0),(.888,0),(.95,.025),(.987,.097),(1,.24),
             (1,.59),(.984,.68),(.967,.72),(.983,.76),(1,.83),(1,.93),
             (.984,.978),(.964,1),(.89,1),(.55,1),(0,1),(-.55,1),(-.89,1),
             (-.964,1),(-.984,.978),(-1,.93),(-1,.83),(-.983,.76),
             (-.967,.72),(-.984,.68),(-1,.59),(-1,.24),(-.987,.097)]
    row=[(offset+width*x,y,bottom+z*h) for x,z in section]
    # Paired contact edges. The lining turns up inside the seam, clear
    # of both the shank and the sole even when the toes are flexed.
    for s in (-1,1):
        row[21+s]=(offset-s*half,y,top)
        row[21+2*s]=(offset-s*(half+width*.964)*.5,y,top)
    return row


RIM=2*(SOLE_STEPS+2)
SECTION=34


def station(j):
    # Stop just short of the tips. Each tip is closed by a small flat cap.
    return .5-.499952*cos(pi*j/SOLE_STEPS)


def seat_index(i,reverse=False):
    """Follow the outer ankle shell around both sides and across both caps."""
    if i==0:
        j,h=0,21
    elif i<RIM//2:
        j,h=i-1,20
    elif i==RIM//2:
        j,h=SOLE_STEPS,21
    else:
        j,h=RIM-1-i,22
    return j*SECTION+(SECTION-1-h if reverse else h)


def seated(i,k,pants,spec,sole):
    from math import acos
    # The first course shares exact coordinates and skin weights with
    # the raised seat. Gradually spread the pattern around the ankle.
    idx=seat_index(i)
    j=idx//SECTION
    a=acos(1-2*station(j))
    if i==0:a=0.
    elif i==RIM//2:a=pi
    elif i>RIM//2:a=tau-a
    a+=(tau*i/RIM-a)*ease(k/.39)
    outer=upper(a,k,pants,spec)
    inner=upper(a,k,pants,spec,-.012)
    if k<.13:
        fade=1-ease(k/.13)
        edge=sole[idx]
        ref=upper(a,0.,pants,spec)
        outer=edge if k==0. else tuple(o+(v-r)*fade for o,v,r in zip(outer,edge,ref))
        inner=tuple(o+(v-r)*fade for o,v,r in zip(inner,edge,ref))
        inner=(*inner[:2],inner[2]+.004*fade)
    return outer,inner


def build(card,sign,side,pants):
    from couture import oval
    from sample import mesh
    from mathutils import Vector
    spec=card['boot_form']
    parts=[]
    def point(p):
        x,y,z=p
        return (sign*(ANKLE+x),y,z)
    def flag(obj,key):
        # Keep these outside the contact filter for sewn jacket pieces.
        if 'atelier_role' in obj:del obj['atelier_role']
        obj['atelier_boot']=key
        parts.append(obj)
        return obj
    def weight(p):
        return shoe_weight(p,side)
    # Keep the undeformed sections to cut the matching edge of the upper.
    last_rows=[sole_ring(station(j),spec) for j in range(SOLE_STEPS+1)]
    sole=[]
    for section in last_rows:
        row=[point(p) for p in section]
        if sign>0:row.reverse()
        sole.append(row)
    # Keep the toe bend across the tread. The left section order is reversed
    # for winding, so assign the accent by the original edge index.
    n=len(sole[0])
    faces=[(a+j,a+(j+1)%n,a+n+(j+1)%n,a+n+j)
           for a in range(0,SOLE_STEPS*n,n) for j in range(n)]
    # Split both caps at the welt. A single dark cap would interrupt the
    # contrast band along the front of the toe and the back of the heel.
    for end in (0,SOLE_STEPS*n):
        for loop in (list(range(28,n))+list(range(15)),list(range(14,29))):
            ids=[end+(n-1-j if sign>0 else j) for j in loop]
            faces.append(tuple(reversed(ids)) if (end==0)==(sign<0) else tuple(ids))
    base=flag(mesh('Sole'+side,[p for row in sole for p in row],faces,'Ink',weight),'sole')
    base['atelier_sections']=len(sole)
    for f in base.data.polygons:
        if len(f.vertices)>4:
            f.use_smooth=False
            f.material_index=f.index%2
        else:
            edge=(-2-f.index)%n if sign>0 else f.index%n
            if 14<=edge<=17 or 24<=edge<=27:
                f.material_index=1
    import bpy
    base.data.materials.append(bpy.data.materials['boots' if pants else 'gold'])
    def layer(name,key,ks,low,high,mat,span=None,cols=COLS):
        rings=[]
        for k in ks:
            row=[]
            for i in range(cols):
                a=(span[0]+(span[1]-span[0])*i/(cols-1) if span else tau*i/cols)
                coord=k(a) if callable(k) else k
                out=point(upper(a,coord,pants,spec,high))
                inside=point(upper(a,coord,pants,spec,low))
                row.append((out,inside,weight(out)))
            rings.append(row)
        return flag(shell(name+side,rings,mat,'boot',loop=span is None),key)
    steps=[i/28 for i in range(29)]+[1+i/44 for i in range(1,45)]
    seat=[v for section in last_rows for v in section]
    rings=[]
    for k in steps:
        ring=[]
        for i in range(RIM):
            outer,inner=seated(i,k,pants,spec,seat)
            out=point(outer)
            ring.append((out,point(inner),weight(Vector(out))))
        rings.append(ring)
    flag(shell('Shoe'+side,rings,'boots','boot'),'upper')
    # A shaped reinforcement over the toe box, with a crescent seam.
    # Its boundary curves around the first joint, away from the bending line.
    arc=1.01 if pants else .942
    def cap(a):
        u=a/arc
        return .117+.347*max(0.,1-u*u)**.86+.025*u+.045*cos(5*a)*(not pants)
    def apron(t):
        return lambda a:.058+(cap(a)-.058)*t
    layer('BootApron','apron',[apron(i/17) for i in range(18)],.004,.011,
          'boots' if pants else 'ribbon',(-arc,arc),39)
    def seam(k):
        return lambda a:cap(a)-k
    layer('VampLine','vamp',[seam(.034-.004*i) for i in range(5)],.014,.017,
          'accent' if pants else 'gold',(-arc*.952,arc*.952),41)
    # Work around the ankle horizontally. Short gaiters have a wider rolled
    # facing. Riding boots carry a contrasting lip and a curved side panel.
    def strip(name,key,a,b,lo,hi,mat,cols=COLS):
        return layer(name,key,[a+(b-a)*i/6 for i in range(7)],lo,hi,mat,cols=cols)
    strip('BootFacing','facing',1.753 if pants else 1.893,1.985 if pants else 1.993,.003,.016,
          'accent' if pants else 'ribbon')
    strip('BootEdge','edge',1.890 if pants else 1.956,1.931 if pants else 1.973,.0185,.0235,'gold')
    def strap(a):
        return 1.+(.128+.034*sin(a+.3))/(shaft_top(a,pants,spec)-.445)
    def band(k):
        return lambda a:strap(a)+k/(shaft_top(a,pants,spec)-.445)
    layer('AnkleWrap','wrap',[band(i*.0075) for i in range(-5,6)],.004,.015,
          'boots' if pants else 'accent')
    layer('WrapPiping','piping',[band(i*.002) for i in range(-16,-10)],.0175,.0215,
          'accent' if pants else 'gold')
    # The clasp shank seats in the wrap and the stud presses into its bezel.
    # Both attachments must remain seated, separate from piping and lining.
    angle=1.04
    anchor=Vector(point(upper(angle,strap(angle),pants,spec,.031)))
    flag(oval('BootClasp'+side,anchor,(.031,.019,.029),'gold',weight,
              tilt=sign*angle,N=24),'clasp')
    centre=anchor+Vector((sign*sin(angle),-cos(angle),0))*.014
    flag(oval('BootStud'+side,centre,(.024,.012,.024),'accent',weight,
              tilt=sign*angle,N=20),'stud')
    # Panel piping follows the outer side, distinct from the top binding.
    high=1.708 if pants else 1.852
    def panel(a):
        return 1+(.223+.014*cos(a))/(shaft_top(a,pants,spec)-.445)
    def fluted(t):
        return lambda a:(1-t)*panel(a)+t*(high-.040*cos(2*(a-1.64)))
    layer('BootQuarter','quarter',[fluted(j/21) for j in range(22)],.003,.009,
          'boots' if pants else 'ribbon',(.89,2.22),19)
    layer('QuarterLine','stitch',[fluted(.048+.904*j/21) for j in range(22)],.011,.014,
          'accent' if pants else 'gold',(.955,1.008),3)
    return parts
