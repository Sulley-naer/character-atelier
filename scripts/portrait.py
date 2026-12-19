"""Contoured face panels, fitted eye geometry, blink targets and sculpted locks."""
from math import sin,cos,pi,sqrt,exp
from couture import grid,oval,path,side0,collection,V,SIDES,H,Y,Z,TAU
from figure import CHIN as C

# Horizontal sections of the jaw, cheeks and skull. Front faces -Y.
PROFILE=[(0,.016,-.206,.021),(.028,.096,-.173,.107),(.098,.196,-.117,.202),
         (.184,.283,-.053,.279),(.25,.313,-.022,.327),(.334,.343,.002,.363),
         (.409,.351,.02,.383),(.485,.355,.028,.392),(.555,.36,.026,.406),
         (.662,.363,.037,.396),(.748,.347,.04,.378),(.83,.318,.046,.343),
         (.901,.268,.048,.294),(.96,.184,.055,.212),(.991,.088,.055,.101),(1,.014,.055,.017)]


def relief(x,z):
    return .048*exp(-((z-.303)/.044)**2-(x/.037)**2)+.017*exp(-((z-.369)/.074)**2-(x/.026)**2)


def front(x,z):
    for low,high in zip(PROFILE,PROFILE[1:]):
        if z<=high[0]:
            f=(z-low[0])/(high[0]-low[0])
            a,y,d=[u*(1-f)+v*f for u,v in zip(low[1:],high[1:])]
            return y-d*sqrt(max(0,1-(x/a)**2))-relief(x,z)
    return 0


def blink(o,lash=False):
    o.shape_key_add(name='Basis')
    key=o.shape_key_add(name='Blink')
    for pt in key.data:
        x,y,z=pt.co
        u=(abs(x)-.154)/.108
        h=.405+.018*u*u+.006*u
        if lash:
            h+=.52*(z-C-.491-.006*u+.05*u*u)
        else:
            h+=.018*(z-C-.435)
        pt.co.z=C+h
        pt.co.y=front(x,h)+(.055 if not lash else -.026)
    for f,v in [(1,0),(16,0),(19,1),(22,0),(49,0)]:
        key.value=v
        key.keyframe_insert('value',frame=f)


def face(c):
    collection('02   FACE  |  Portrait')
    rows=[]
    for z,r,y,d in PROFILE:
        row=[]
        for j in range(96):
            a=TAU*j/96
            x=r*sin(a)
            row.append((x,y-d*cos(a)-max(0,cos(a))*relief(x,z),C+z))
        rows.append(row)
    grid('Face',rows,'skin',H)
    for s,t in SIDES:
        oval('Ear'+t,(s*.348,.017,C+.375),(.057,.051,.092),'skin',angle=-s*.16)
        oval('InnerEar'+t,(s*.367,-.015,C+.37),(.032,.022,.061),'rose')
        size=c['eye_scale']
        def disc(name,x,z,w,h,depth,m,almond=False,animated=True):
            circles=[]
            for r in (.016,.33,.66,.94,1):
                row=[]
                for j in range(40):
                    a=TAU*j/40
                    dx=r*cos(a)
                    px=s*(.154+(x-.154+w*dx)*size)
                    pz=.437+(z-.437+h*r*sin(a)*(1-.39*dx*dx if almond else 1)+(.011*dx if almond else 0))*size
                    row.append((px,front(px,pz)-depth+.002*r*r,C+pz))
                circles.append(row if s<0 else list(reversed(row)))
            o=grid(name+t,circles,m,H,caps=False)
            if animated:
                blink(o)
            return o
        disc('White',.154,.437,.114,.064,.006,'Ivory',True)
        disc('Eye',.15,.441,.058,.068,.010,'Ink')
        disc('Iris',.15,.438,.051,.061,.013,'eyes')
        disc('Halo',.15,.416,.045,.037,.016,'iris_light')
        disc('Pupil',.15,.449,.024,.045,.019,'Ink')
        disc('Star',.127,.473,.016,.014,.022,'Ivory')
        disc('Glint',.173,.411,.008,.007,.023,'Ivory')
        disc('Fleck',.137,.393,.005,.008,.022,'Ivory')
        def line(n,pts,w,m,eye=False):
            a=[]
            for x,z,k in pts:
                if eye:
                    x=.154+(x-.154)*size
                    z=.437+(z-.437)*size
                a.append((s*x,front(x,z)-(.026 if eye else .007),C+z,k))
            return path(n+t,a,w,m,H,.57,N=8)
        blink(line('Lash',[(.038,.423,.06),(.079,.473,.61),(.144,.499,.98),(.215,.495,1.1),
            (.257,.471,.96),(.284,.486,.02)],.011,'Ink',True),True)
        blink(line('Wing',[(.223,.49,.72),(.267,.493,.55),(.287,.507,.01)],.007,'Ink',True),True)
        blink(line('Waterline',[(.071,.393,.01),(.134,.372,.55),(.196,.383,.63),
                    (.246,.413,.97),(.264,.46,.075)],.004,'Ink',True))
        line('Lid',[(.078,.501,.04),(.141,.522,.85),(.211,.517,.01)],.003,'rose')
        line('Brow',[(.071,.548,.34),(.154,.571,1),(.217,.566,.7),(.248,.548,.02)],.009,'shadow')
        for i in range(3):
            x=.205+.018*i
            line('Blush',[(x,.331,.12),(x+.009,.346,1),(x+.014,.356,.02)],.0036,'rose')
    def lip(n,pts,r,m):
        path(n,[(x,front(x,z)-.005,C+z,k) for x,z,k in pts],r,m,H,.75,N=8)
    h=.185 if c['expression']=='smile' else .162
    lip('Mouth',[(-.078,h,.05),(-.037,.164,.94),(0,.159,.81),(.036,.164,.85),(.078,h,.04)],.0052,'Lip')
    lip('Lip',[(-.024,.14,.01),(.001,.139,1),(.025,.143,.01)],.004,'rose')
    lip('Nose',[(.001,.3,.1),(.009,.289,1),(.017,.288,.01)],.004,'rose')


def hair(c):
    collection('03   HAIR  |  Crown')
    rows=[]
    for j in range(15):
        row=[]
        for k in range(80):
            a=TAU*k/80
            f=(.014+.986*j/14)*(1.2+1.54*(1-max(0,cos(a))**2))
            row.append((.398*sin(a)*sin(f),.046-.449*sin(f)*cos(a),C+.515+.548*cos(f)))
        rows.append(list(reversed(row)))
    grid('Crown',rows,'hair',H,caps=False)
    def lock(n,pts,w,m='hair',depth=.52):
        return path(n,[(x,y,C+z,r) for x,y,z,r in pts],w,m,H,depth,14,6)
    short=c['hair']=='bob'
    for s,t in SIDES:
        for i in range(6):
            a=.084+i*.268
            x=.364*sin(a)
            y=.07+.41*cos(a)
            end=-.214+.12*cos(2*a) if short else -2.268+.36*cos(2.6*a)+.1*sin(9*a)
            pts=[(x*.255,.142,1.039,.28),(x*.79,y*.794,.866,.87),(x,y,.593,1.12),(x*1.05,y+.01,.305,1)]
            if short:
                pts.extend([(x*1.091,y+.013,.05,.99),(x*.953,y-.068,end+.084,.71),(x*.759,y-.118,end,.025)])
            else:
                pts.extend([(x*1.14,y+.136,-.17,1.05),(x*1.28,y+.266,-.67,1.14),
                    (x*1.62,y+.32,-1.183,1.22),(x*1.985+.041,y+.285,end+.43,.99),
                    (x*1.932+.155,y+.26,end+.106,.52),(x*1.89+.188,y+.237,end,.018)])
            lock('BackLock'+t,side0(s,pts),.11,'shadow' if i in (1,4) else 'hair',.86)
        if not short:
            for k in range(3):
                x=.13+.097*k
                y=.546-.069*k
                lock('Silk'+t,side0(s,[(x*.34,.325,.93,.04),(x*.79,y-.013,.74,.57),
                    (x,y,.462,.91),(x*1.21,y+.066,.102,.6),(x*1.28,y+.128,-.14,.021)]),.007,'highlight')
        lock('Temple'+t,side0(s,[(.12,-.08,1,.41),(.302,-.204,.854,1.05),(.355,-.212,.616,1),
            (.329,-.216,.39,.76),(.299,-.218,.14,.56),(.326,-.246,-.039,.018)]),.075)
        lock('SideLight'+t,side0(s,[(.296,-.273,.818,.01),(.338,-.258,.664,.91),
            (.34,-.253,.528,1),(.321,-.254,.362,.02)]),.007,'highlight')
        if not short:
            lock('FrontTress'+t,side0(s,[(.257,-.019,.91,.32),(.36,-.121,.649,.94),
                (.385,-.128,.288,1),(.394,-.173,-.024,.68),(.426,-.305,-.394,.94),
                (.393,-.408,-.793,.7),(.465,-.414,-1.049,.03)]),.064)
            lock('Flyaway'+t,side0(s,[(.39,.154,.475,.11),(.48,.23,.013,.78),
                (.711,.41,-.57,1),(.95,.611,-1.38,.91),(1.09,.556,-2.041,.55),
                (.952,.482,-2.368,.21),(.836,.46,-2.361,.025)]),.024)
    for i,(origin,mid,x,z,w) in enumerate([(-.06,-.235,-.33,.379,.086),(.067,.227,.309,.487,.093),
               (-.05,-.116,-.234,.503,.094),(.058,.128,.204,.546,.09),
               (.035,.048,-.062,.404,.082),(-.036,-.056,.014,.524,.06)]):
        def yy(x):return -.422+x*x*1.02
        lock('Fringe',[(origin,-.087,1.043,.23),(mid*.73,-.29+mid*mid*.58,.94,.89),
             (mid,yy(mid)+.037,.779,1),(mid,yy(mid)-.007,.644,.93),
             (.55*mid+.45*x,yy(mid)-.011,z+.071,.55),(x,yy(x)+.004,z,.017)],w)
        lock('Light',[(mid*.85,yy(mid)+.014,.846,.02),(mid,yy(mid)-w*.51+.014,.748,.98),
             (mid,yy(mid)-w*.52-.01,.667,.8),(.89*mid+.11*x,yy(mid)-w*.42-.012,.615,.025)],.008,'highlight')
    lock('Ahoge',[(-.048,.094,.982,.45),(.056,.032,1.095,.86),
        (.156,-.038,1.088,.79),(.221,-.11,1.009,.01)],.017)


def ornaments(c):
    collection('04   ORBIT  |  Hairpin & earrings')
    for s,t in SIDES:
        x=s*.391
        path('Earring'+t,[(s*.365,-.019,C+.351),(s*.414,-.079,C+.231)],.007,'gold')
        oval('Drop'+t,(s*.414,-.079,C+.189),(.022,.023,.063),'accent')
    if c['pin']=='none':
        return
    s=1 if c['pin']=='left' else -1
    center=V((s*.348,-.283,C+.655))
    pts=[]
    for i in range(27):
        a=.63+i*(TAU-1.28)/26
        pts.append((center.x+s*.103*cos(a),center.y+.03*cos(a),center.z+.103*sin(a),.017+sin(i*pi/26)))
    path('Crescent',pts,.024,'gold',H,.55,N=10,steps=2)
    for i in range(4):
        a=TAU*i/4
        path('StarPin',[(center.x+s*.042,center.y-.011,center.z,1),
             (center.x+s*.042+.042*cos(a),center.y-.014,center.z+.069*sin(a),.01)],.015,'Ivory')
    for j in (0,1):
        x=s*(.414+.039*j)
        path('Chain',[(s*.35,-.279,C+.574),(x,-.218,C+.398),(x,-.174,C+.24-.14*j)],.0048,'gold')
        oval('Pendant',(x,-.174,C+.21-.14*j),(.013,.015,.057),'gold')
