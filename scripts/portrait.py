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


def surface(x,z,profile,nose):
    for low,high in zip(profile,profile[1:]):
        if z<=high[0]:
            f=(z-low[0])/(high[0]-low[0])
            a,y,d=[u*(1-f)+v*f for u,v in zip(low[1:],high[1:])]
            return y-d*sqrt(max(0,1-(x/a)**2))-nose*relief(x,z)
    return 0


def blink(o,front,shape,lash=False):
    o.shape_key_add(name='Basis')
    key=o.shape_key_add(name='Blink')
    for pt in key.data:
        x,y,z=pt.co
        u=(abs(x)-.154*shape["eye_gap"])/.108
        h=.405+.018*u*u+.006*u
        if lash:
            h+=.52*(z-C-.491-.006*u+.05*u*u)
        else:
            h+=.018*(z-C-.435)
        h=.437+(h-.437)*shape["eye_open"]+shape["eye_tilt"]*u
        pt.co.z=C+h
        pt.co.y=front(x,h)+(.055 if not lash else -.026)
    for f,v in [(1,0),(16,0),(19,1),(22,0),(49,0)]:
        key.value=v
        key.keyframe_insert('value',frame=f)


def face(c):
    collection('02   FACE  |  Portrait')
    rows=[]
    shape=c['identity']
    profile=[]
    sections=PROFILE
    if shape['nose']!=1:
        # Sample the bridge and tip near the nose ink, also in profile.
        sections=PROFILE[:5]+[(.278,.323,-.014,.339),(.291,.328,-.01,.345),
            (.303,.332,-.006,.35),(.317,.337,-.003,.356)]+PROFILE[5:]
    for z,r,y,d in sections:
        # Retain the hairline and skull. Broaden the mandibular angle and
        # chin separately, smoothly merging back into the cheek contour.
        jaw=max(0,1-abs(z-.122)/.227)
        chin=max(0,1-z/.133)
        width=1+(shape['jaw']-1)*jaw+(shape['chin']-1)*chin
        profile.append((z,r*width,y-.036*chin*(shape['chin']-1),d))
    def front(x,z):
        return surface(x,z,profile,shape['nose'])
    def eye(x,z):
        u=(x-.154)*size
        return (.154*shape['eye_gap']+u,
                .437+(z-.437)*size*shape['eye_open']+shape['eye_tilt']*u/.108)
    for z,r,y,d in profile:
        row=[]
        for j in range(96):
            a=TAU*j/96
            x=r*sin(a)
            row.append((x,y-d*cos(a)-max(0,cos(a))*shape["nose"]*relief(x,z),C+z))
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
                    px,pz=eye(x+w*dx,z+h*r*sin(a)*(1-.39*dx*dx if almond else 1)+(.011*dx if almond else 0))
                    px*=s
                    row.append((px,front(px,pz)-depth+.002*r*r,C+pz))
                circles.append(row if s<0 else list(reversed(row)))
            o=grid(name+t,circles,m,H,caps=False)
            if animated:
                blink(o,front,shape)
            return o
        disc('White',.154,.437,.114,.064,.006,'Ivory',True)
        disc('Eye',.15,.441,.058,.068,.010,'Ink')
        disc('Iris',.15,.438,.051,.061,.013,'eyes')
        disc('Halo',.15,.416,.045,.037,.016,'iris_light')
        disc('Pupil',.15,.449,.024,.045,.019,'Ink')
        disc('Star',.127,.473,.016,.014,.022,'Ivory')
        disc('Glint',.173,.411,.008,.007,.023,'Ivory')
        disc('Fleck',.137,.393,.005,.008,.022,'Ivory')
        def line(n,pts,w,m,on_eye=False):
            a=[]
            for x,z,k in pts:
                if on_eye or (n=='Lid' and (shape['eye_gap']!=1 or shape['eye_open']!=1 or shape['eye_tilt'])):
                    x,z=eye(x,z)
                elif n=='Brow':
                    z+=shape['brow_angle']*(x-.155)/.1+.082*(shape['eye_open']-1)
                    x+=.154*(shape['eye_gap']-1)
                a.append((s*x,front(x,z)-(.026 if on_eye else .007),C+z,k))
            return path(n+t,a,w,m,H,.57,N=8)
        blink(line('Lash',[(.038,.423,.06),(.079,.473,.61),(.144,.499,.98),(.215,.495,1.1),
            (.257,.471,.96),(.284,.486,.02)],.011*shape['eye_open']**.7,'Ink',True),front,shape,True)
        blink(line('Wing',[(.223,.49,.72),(.267,.493,.55),(.287,.507,.01)],.007*shape['eye_open'],'Ink',True),front,shape,True)
        blink(line('Waterline',[(.071,.393,.01),(.134,.372,.55),(.196,.383,.63),
                    (.246,.413,.97),(.264,.46,.075)],.004,'Ink',True),front,shape)
        line('Lid',[(.078,.501,.04),(.141,.522,.85),(.211,.517,.01)],.003,'rose')
        line('Brow',[(.071,.548,.34),(.154,.571,1),(.217,.566,.7),(.248,.548,.02)],.009*shape['brow_weight'],'shadow')
        if c['blush']=='none':
            continue
        for i in range(3):
            x=.205+.018*i
            line('Blush',[(x,.331,.12),(x+.009,.346,1),(x+.014,.356,.02)],.0036,'rose')
    def lip(n,pts,r,m):
        if n!='Nose':
            pts=[(x*shape['mouth_width'],z,k) for x,z,k in pts]
        path(n,[(x,front(x,z)-.005,C+z,k) for x,z,k in pts],r,m,H,.75,N=8)
    h=.185 if c['expression']=='smile' else .162
    lip('Mouth',[(-.078,h,.05),(-.037,.164,.94),(0,.159,.81),(.036,.164,.85),(.078,h,.04)],.0052,'Lip')
    lip('Lip',[(-.024,.14,.01),(.001,.139,1),(.025,.143,.01)],.004,'rose')
    lip('Nose',[(.001,.3,.1),(.009,.289,1),(.017,.288,.01)],.004,'rose')


def swept(lock,sculpt=None):
    """Short cut with an exposed temple, tapered nape and broken part."""
    for s,t in SIDES:
        for i in range(7):
            a=.094+.236*i
            x=.38*sin(a)
            y=.053+.428*cos(a)
            lock('Nape'+t,side0(s,[(.13,.112,1.01,.39),(.79*x,.84*y,.84,.95),
                (x,y,.604,1.08),(x*1.018,y,.443,1),(x*.94,y-.055,.187+.18*sin(a),.74),
                (x*1.08,y-.114,-.007+.231*sin(a)+.113*(i%2),.014)]),.09,'shadow' if i%3==1 else 'hair',.82)
        lock('Temple'+t,side0(s,[(.12,-.128,.995,.53),(.304,-.18,.861,1),
            (.35,-.192,.664,1),(.344,-.17,.49,.61),(.323,-.179,.346,.02)]),.072)
        for i in range(3):
            h=.782-i*.134
            lock('Taper'+t,side0(s,[(.269,-.191,h+.121,.31),(.364,-.14,h,.96),
                (.409,-.086,h-.084,.74),(.486-.013*i,-.028,h-.077,.013)]),.071)
    # Sweep from the character's left to the right, leaving one brow visible.
    for i,(root,mid,end,z,w) in enumerate([
            (.05,-.247,-.37,.446,.091),(.119,-.132,-.291,.515,.091),
            (.153,.004,-.191,.468,.079),(.116,.078,-.061,.584,.066),
            (.194,.245,.34,.535,.082),(.156,.189,.302,.616,.056)]):
        if sculpt and i in (1,2):
            # Keep the tips clear of the moving lashes on raised eyes.
            z=max(z,.524+sculpt['eye_level']+.026*(i==1))
            end+=.032 if i==2 else -.016
        def y(x): return -.422+1.13*x*x
        lock('Sweep',[(root,-.114,1.031,.35),(.6*mid+.4*root,-.283,.968,.95),
            (mid,y(mid)+.038,.795+.008*i,1.12),(.64*mid+.36*end,y(.64*mid+.36*end),.695,.87),
            (end,y(end)-.006,z,.018)],w,'hair',.69)
        x=.86*mid+.14*end
        lock('Sheen',[(mid,y(mid)+.006,.848,.015),(x,y(x)-w*.68+.018,.784,1),
            (.68*mid+.32*end,y(.68*mid+.32*end)-w*.6,.714,.01)],.009,'highlight')
    lock('Forelock',[(.16,-.22,.955,.18),(.103,-.384,.795,1),
         (.026,-.459,.646,.71),(-.018,-.457,.529,.01)],.033)
    for i in range(3):
        lock('Wind',[(.159,-.027,.937,.37),(.006,-.096,1.048,.99),
            (-.151-i*.061,-.098,1.118-i*.063,.64),(-.272-i*.067,-.098,1.062-i*.061,.014)],.04)


def hair(c):
    collection('03   HAIR  |  Crown')
    rows=[]
    for j in range(15):
        row=[]
        for k in range(80):
            a=TAU*k/80
            f=(.014+.986*j/14)*(1.2+1.54*(1-max(0,cos(a))**2))
            if c['hair']=='swept':
                # Raise the hairline in front of the ear and taper the nape.
                f=(.014+.986*j/14)*(1.19+.48*sin(a)**2+1.03*max(0,-cos(a)))
            row.append((.398*sin(a)*sin(f),.046-.449*sin(f)*cos(a),C+.515+.548*cos(f)))
        rows.append(list(reversed(row)))
    grid('Crown',rows,'hair',H,caps=False)
    def lock(n,pts,w,m='hair',depth=.52):
        return path(n,[(x,y,C+z,r) for x,y,z,r in pts],w,m,H,depth,14,6)
    if c['hair']=='swept':
        return swept(lock,c.get('sculpt'))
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
        if 'sculpt' in c and i in (2,3,4):
            z=max(z,(.49 if i==4 else .55)+c['sculpt']['eye_level'])
            if i==4:x=-.046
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
        if c['earrings']=='none':
            continue
        if c['earrings']=='stud':
            oval('StudEar'+t,(x,-.035,C+.313),(.023,.023,.023),'gold')
            continue
        path('Earring'+t,[(s*.365,-.019,C+.351),(s*.414,-.079,C+.231)],.007,'gold')
        oval('Drop'+t,(s*.414,-.079,C+.189),(.022,.023,.063),'accent')
    if c['pin']=='none':
        return
    s=1 if c['pin']=='left' else -1
    if 'portrait' in c:
        from pins import moon
        moon(s)
        return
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
