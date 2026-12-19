"""Three-dimensional chibi dress pattern. Coordinates are in Blender space, facing -Y."""
from math import sin, cos, pi, sqrt, radians
from mathutils import Vector as V, Quaternion as Q
import bpy as b
import sample as core
from sample import collection, material, mesh, loft, S, D, B, H

SIDES = [(1,'.L'), (-1,'.R')]
Z, Y, X = V((0,0,1)), V((0,1,0)), V((1,0,0))
TAU = pi*2


def grid(n, rows, mat, bone, caps=True, sub=0):
    m = len(rows[0])
    verts = [p for row in rows for p in row]
    faces = [(a+j,a+(j+1)%m,a+m+(j+1)%m,a+m+j)
             for a in range(0,len(verts)-m,m) for j in range(m)]
    if caps:
        faces.extend([tuple(reversed(range(m))), tuple(range(len(verts)-m,len(verts)))])
    return mesh(n,verts,faces,mat,bone,sub)


def oval(n,p,scale,mat,bone=H,angle=0,N=16,tilt=0):
    rot = Q(Z,tilt) @ Q(Y,angle)
    a,d,h = scale
    rows = []
    for k in range(N//2+1):
        t = pi*(.002+.996*k/(N//2)-.5)
        rows.append([V(p)+rot@V((a*cos(t)*cos(j*TAU/N),d*cos(t)*sin(j*TAU/N),h*sin(t)))
                     for j in range(N)])
    return grid(n,rows,mat,bone)


def path(n,points,r,mat,bone=H,depth=1,N=10,steps=4,guide=Y):
    """Variable elliptical cross section. Each control point may specify a width factor."""
    controls = [V((*p[:3],p[3] if len(p)>3 else 1)) for p in points]
    c = [controls[0], *controls, controls[-1]]
    curve = []
    for i in range(len(controls)-1):
        a,p,q,d = c[i:i+4]
        for k in range(steps):
            t = k/steps
            curve.append(p + .5*t*((q-a)+t*((2*a-5*p+4*q-d)+t*(3*(p-q)+d-a))))
    curve.append(controls[-1])
    rows = []
    for j,p in enumerate(curve):
        t = (curve[min(j+1,len(curve)-1)].xyz-curve[max(0,j-1)].xyz).normalized()
        u = guide.cross(t).normalized()
        if u.length < .01:
            u = X.cross(t).normalized()
        v = t.cross(u)
        w = r*max(.018,p.w)
        rows.append([p.xyz + u*(w*cos(k*TAU/N))+v*(w*depth*sin(k*TAU/N)) for k in range(N)])
    return grid(n,rows,mat,bone)


def spindle(n, profile, mat, bone=B, x=0, y=0, sub=1):
    return loft(n,[(x,y,z,a,d) for z,a,d in profile],mat,bone,sub,N=40)


def arm(s):
    start = V((s*.218,0,1.603))
    v = V((s*.427,-.22,-.881)).normalized()
    return start, v


def rig(c):
    from fit import point
    name=c['name']
    collection('01   RIG  |  '+name)
    ar = D.armatures.new('Atelier.FK')
    obj = D.objects.new('ARM_'+name,ar)
    core.col.objects.link(obj)
    b.context.view_layer.objects.active = obj
    obj.select_set(True)
    b.ops.object.mode_set(mode='EDIT')
    def bone(n,a,end,parent=None):
        x=ar.edit_bones.new(n)
        x.head=point(a,c,n=='head')
        x.tail=point(end,c,n in ('head','neck'))
        if parent:
            x.parent=ar.edit_bones[parent]
    bone('root',(0,0,0),(0,0,.98))
    bone('spine_01',(0,0,.98),(0,0,1.24),'root')
    bone('spine_02',(0,0,1.24),(0,0,1.44),'spine_01')
    bone(B,(0,0,1.44),(0,0,1.69),'spine_02')
    bone('neck',(0,0,1.69),(0,0,1.86),B)
    bone(H,(0,0,1.86),(0,0,2.64),'neck')
    for s,t in SIDES:
        a,v=arm(s)
        bone('clavicle'+t,(0,0,1.61),a,B)
        bone('upper_arm'+t,a,a+v*.316,'clavicle'+t)
        bone('forearm'+t,a+v*.316,a+v*.653,'upper_arm'+t)
        bone('hand'+t,a+v*.653,a+v*.785,'forearm'+t)
        x=.138*s
        bone('thigh'+t,(x,0,1.029),(x,-.025,.58),'root')
        bone('shin'+t,(x,-.025,.58),(x,0,.148),'thigh'+t)
        bone('foot'+t,(x,0,.148),(x,-.118,.08),'shin'+t)
        bone('toe'+t,(x,-.118,.08),(x,-.196,.08),'foot'+t)
    b.ops.object.mode_set(mode='OBJECT')
    ar.display_type='STICK'
    S.frame_start=1
    S.frame_end=49
    S.render.fps=24
    for f,k,w in [(1,0,0),(10,.48,0),(17,1,-1),(23,1,1),(29,1,-1),(34,1,.9),(42,.46,0),(49,0,0)]:
        for n,q in [
            ('upper_arm.R',Q(X,radians(-27*k))@Q(Y,radians(47*k))),
            ('forearm.R', Q(Y,radians(63*k+9*w))),
            ('hand.R', Q(Y,radians(10*k+12*w))),
            ('forearm.L',Q(X,radians(-29*k))),
            (H,Q(Z,radians(-4*k))@Q(Y,radians(-6*k)))]:
            p=obj.pose.bones[n]
            basis=p.bone.matrix_local.to_quaternion()
            p.rotation_quaternion=basis.inverted()@q@basis
            p.keyframe_insert('rotation_quaternion',frame=f)
    obj.animation_data.action.name=name+'_Greeting'
    for f,n in [(1,'Rest'),(17,'Hello'),(19,'Blink'),(23,'Wave'),(49,'Restored')]:
        S.timeline_markers.new(n,frame=f)
    S.frame_set(1)
    obj.select_set(False)


def blink(obj, lash=False):
    obj.shape_key_add(name='Basis')
    key=obj.shape_key_add(name='Blink')
    for pt in key.data:
        x,y,z=pt.co
        pt.co.z=2.071 + .048*(z-2.07) + (1.35 if lash else .5)*(abs(x)-.218)**2
        if lash:
            pt.co.z += .54*(z-2.165)
            pt.co.y -= .01
        else:
            pt.co.y += .165
    for f,k in [(1,0),(16,0),(19,1),(22,0),(49,0)]:
        key.value=k
        key.keyframe_insert('value',frame=f)


def face(c):
    collection('02   FACE  |  Amber')
    spindle('Face',[(1.788,.048,.107),(1.796,.195,.202),(1.823,.318,.322),
        (1.89,.457,.417),(2.015,.549,.477),(2.205,.589,.522),
        (2.45,.58,.536),(2.76,.48,.45),(2.903,.245,.24),(2.929,.05,.05)],'skin',H,sub=2)
    for s,t in SIDES:
        oval('Ear'+t,(s*.557,-.014,2.077),(.074,.052,.105),'skin')
        oval('EarRose'+t,(s*.586,-.055,2.072),(.029,.018,.055),'Blush')
        size=c['eye_scale']
        for n,x,y,z,a,d,h,mat in [
            ('White',.226,-.448,2.066,.14,.035,.09,'Ivory'),
            ('Eye',.224,-.478,2.071,.096,.022,.099,'Ink'),
            ('Iris',.224,-.492,2.067,.081,.019,.09,'eyes'),
            ('Honey',.224,-.505,2.033,.066,.012,.052,'Amber'),
            ('Pupil',.224,-.516,2.082,.030,.008,.053,'Ink'),
            ('Gleam',.224,-.522,2.027,.017,.007,.023,'gold'),
            ('Star',.196,-.528,2.114,.017,.006,.019,'Ivory'),
            ('Dot',.269,-.5,2.044,.01,.007,.011,'Ivory')]:
            blink(oval(n+t,(x*s,y,z),(a*size,d,h*size),mat,H,N=28,tilt=s*.34))
        def line(n,points,r,mat):
            return path(n+t,[(s*x,y,z,k) for x,y,z,k in points],r,mat)
        blink(line('Lash',[(.088,-.505,2.105,.08),(.152,-.526,2.157,.76),
              (.24,-.506,2.173,1),(.327,-.464,2.158,.91),(.389,-.438,2.189,.03)],.017,'Ink'),True)
        blink(line('Wing',[(.288,-.476,2.159,1),(.352,-.456,2.155,.72),(.38,-.447,2.164,.02)],.012,'Ink'),True)
        line('Brow',[(.111,-.519,2.251,.14),(.218,-.492,2.298,1),(.329,-.438,2.299,.1)],.009,'Cinnamon')
        oval('Blush'+t,(s*.335,-.356,1.964),(.087,.014,.029),'Blush',H,tilt=s*.64)
    pts=[(-.048,-.422,1.924,.16),(-.024,-.425,1.917,1),(0,-.426,1.924,.8),(.024,-.425,1.917,1),(.048,-.422,1.924,.16)]
    pts=[(x,y-.004,z+abs(x)*.19,w) for x,y,z,w in pts]
    if c['expression']=='quiet':
        pts=[(-.036,-.424,1.921,.15),(0,-.426,1.926,1),(.036,-.424,1.921,.15)]
    path('Smile',pts,.0058,'Cinnamon')


def hair(c):
    collection('03   HAIR  |  Crown & bangs')
    oval('Crown',(0,.114,2.395),(.642,.557,.632),'hair',N=56)
    oval('Top',(0,.012,2.61),(.581,.508,.414),'hair',N=48)
    def lock(name,pts,r,mat='hair',depth=.58,glint=False):
        path(name,pts,r,mat,H,depth,14,6)
        if glint:
            stripes=[(x+.021,y-r*depth*w,z,k) for (x,y,z,w),k in zip(pts,[.05,.4,1,.48,.19,.04])]
            path('Sheen',stripes,.009,'highlight',H,.55,8)
    if c['hair'] in ('crop','buns'):
        from patterns import haircut
        haircut(c,lock)
        return
    for s,t in SIDES:
        def side(pts):
            return [(s*p[0],*p[1:]) for p in pts]
        lock('Frame'+t,side([(.06,-.013,2.959,.43),(.318,-.278,2.848,1),(.477,-.353,2.563,1),
              (.48,-.349,2.245,.91),(.405,-.363,2.009,.59),(.292,-.398,1.923,.01)]),.139,glint=True)
        lock('Outside'+t,side([(.23,.02,2.937,.04),(.478,-.182,2.739,.89),(.578,-.198,2.448,1),
              (.55,-.245,2.149,.81),(.473,-.279,1.928,.6),(.351,-.284,1.82,.02)]),.112)
        lock('Fine'+t,side([(.156,-.182,2.942,.01),(.506,-.265,2.765,.8),(.623,-.313,2.435,1),
              (.73,-.277,2.116,.52),(.65,-.176,2.012,.03)]),.014,'hair')
        lock('Sideburn'+t,side([(.528,-.116,2.406,.13),(.5,-.162,2.101,.86),
              (.403,-.226,1.826,.93),(.319,-.269,1.574,.7),(.364,-.298,1.351,.48),
              (.31,-.308,1.168,.03)]),.057,glint=True)
    for j,(x0,x1,x2,z,w) in enumerate([(-.08,-.3,-.416,2.081,.115),(.05,.24,.409,2.196,.148),
                                           (.018,.057,-.008,2.117,.14),(-.038,-.123,.078,2.042,.119)]):
        lock('Bangs',[(x0,-.133,2.984,.25),(x0*.62+x1*.38,-.362,2.863,.79),
              (x1,-.505+abs(x1)*.22,2.628,1.08),(x1,-.563+abs(x1)*.25,2.369,.92),
              (x1*.64+x2*.36,-.57+abs(x1)*.25,z+.088,.55),(x2,-.545+abs(x2)*.27,z,.015)],
              w,glint=True)
    lock('Flyaway',[(-.013,-.11,2.956,.25),(-.277,-.34,2.966,1),(-.591,-.31,2.713,.78),
                    (-.743,-.224,2.409,.47),(-.679,-.22,2.318,.02)],.015)
    if c['hair']=='bob':
        return
    collection('04   HAIR  |  Cascade')
    for s,t in SIDES:
        for j in range(6):
            u=j/5
            x=.097+.456*u
            y=.55-.395*u*u
            tip=1.018-.55*sin(pi*u*.88)
            lock('Cascade'+t,side0(s,[
                (x*.31,.256,2.92,.31),(x*.85,y*.95,2.645,.94),(x,y,2.201,1),
                (x+.021,y+.014,1.766,1.02),(x+.139+.053*u,y+.044,1.379,1.08),
                (x+.287,y+.06,tip+.32,.91),(x+.259,y+.055,tip+.061,.51),
                (x+.094,y+.071,tip-.039,.013)]),.147-.032*u,'shadow' if j==4 else 'hair',.85)
        for j in range(3):
            z=1.045-j*.219
            y=-.035+j*.12
            lock('RibbonCurl'+t,side0(s,[
                (.592,y,1.989-j*.157,.08),(.654,y,1.72-j*.187,.81),
                (.932,y-.055,z+.431,1), (1.06-j*.042,y-.088,z+.194,.97),
                (.891-j*.044,y-.102,z-.026,.7),(.901-j*.044,y-.089,z-.137,.5),
                (1.023-j*.044,y-.085,z-.106,.29),(.984-j*.044,y,z-.019,.018)]),.045,'hair',.8)
        for j in range(4):
            y=.061+.12*j
            drop=j*.089
            lock('Curl'+t,side0(s,[
                (.471,y,2.344,.18),(.531,y,1.976,.9),(.562+.035*j,y,1.651,1),
                (.769+.055*sin(j),y-.079,1.344-drop,.92),(.917-.048*j,y-.123,1.056-drop,.82),
                (.895-.053*j,y-.125,.831-drop,.6),(.729-.036*j,y-.135,.768-drop,.42),
                (.675-.03*j,y-.087,.84-drop,.01)]),.079,'hair' if j!=2 else 'accent',.78)
        for j in range(4):
            z=.714-.095*j
            y=-.111+j*.101
            lock('Tendril'+t,side0(s,[
                (.57,y,2.283-.14*j,.02),(.679,y,1.794-.157*j,.72),(.819,y,1.582-.19*j,1),
                (.99+.045*sin(j),y-.044,1.237-.13*j,1),(.894,y-.093,z+.237,.91),
                (.98-.074*j,y-.101,z+.035,.83),(.874-.084*j,y-.111,z-.05,.61),
                (.774-.053*j,y-.09,z+.032,.04)]),.018+.006*j,'hair' if j%2 else 'accent')


def side0(s,pts):
    return [(s*p[0],*p[1:]) for p in pts]


def flower(name,p,r,bone=H,tilt=0,pairs=7):
    center=V(p)
    rot=Q(Z,tilt)
    for j in range(pairs*2):
        f=j*pi/pairs
        d=rot@V((sin(f),0,cos(f)))
        oval(name+'Petal',center+d*(r*.585)+rot@Y*(.013*(j%2)),
             (r*.126,r*.095,r*(.47 if j%2 else .412)),'accent' if j%2 else 'hair',bone,f,12,tilt)
    oval(name+'Rim',center-rot@Y*(.09*r),(r*.332,r*.146,r*.332),'gold',bone,N=20,tilt=tilt)
    oval(name+'Gem',center-rot@Y*(.17*r),(r*.243,r*.133,r*.243),'Amber',bone,N=20,tilt=tilt)
    oval(name+'Light',center+rot@V((-.079,-.292,.08))*r,(r*.069,r*.039,r*.069),'Ivory',bone,tilt=tilt)


def bow(n,p,r,mat,bone=B,back=False):
    x,y,z=p
    d=1 if back else -1
    for s,t in SIDES:
        pts=[(x+s*u*r,y+d*v*r,z+w*r,k) for u,v,w,k in
             [(.04,0,0,.29),(.46,.062,.09,.8),(.92,.013,.14,1),(1,0,.131,.85)]]
        path(n+t,pts,.406*r,mat,bone,.47,N=12)
    oval(n+'Center',p,(.269*r,.245*r,.288*r),mat,bone)


def ornament(c):
    if c['pin']=='goggles':
        from patterns import goggles
        goggles()
        return
    if c['pin']=='none':
        return
    collection('05   FLOWER  |  '+c['pin'])
    s=1 if c['pin']=='left' else -1
    for j in range(3):
        x=.617+.046*j
        z=1.903-j*.104
        y=-.199+j*.044
        path('Lace',side0(s,[(.497,y,2.53,.34),(x,y,2.252,.78),(x+.017,y,z,1.1)]),
             .077,'dress',H,.21)
        path('Velvet',side0(s,[(.484,y-.095,2.55,.59),(x,y-.069,2.376,1),
             (x+.042,y-.066,2.189+.04*j,.87)]),.072,'ribbon',H,.42)
    bow('TempleBow',(s*.59,-.381,2.407),.165,'ribbon',H)
    flower('Sun',(s*.565,-.469,2.59),.215,H,s*.603,9)
    for j in range(2):
        x=s*(.567+j*.088)
        y=-.246+.038*j
        z=1.96-.105*j
        path('Chain',[(x,y,2.295),(x,y,z)],.004,'gold')
        for k in range(3):
            oval('Bead',(x,y,z+.044*k),(.014,.014,.019),'gold')
        spindle('Tassel',[(z-.104,.029,.026),(z-.095,.036,.031),(z-.015,.018,.018),(z,.008,.008)],'gold',H,x,y)


def skirts(c):
    collection('06   GOWN  |  Petticoat & embroidered hem')
    def ring(n,rows,mat,folds,depth):
        rings=[]
        for z,r in rows:
            row=[]
            for i in range(192):
                a=TAU*i/192
                d=r+depth*sin(folds*a)*min(1,r*r*3)
                row.append((sin(a)*d,-cos(a)*d*.795,z+.076*cos(a)*r+.013*sin(folds*a)*r))
            rings.append(row)
        grid(n,rings,mat,'spine_01',caps=False,sub=1)
    for h,w in [(0,0),(.052,-.013)]:
        ring('Flounce',[(.427+h,.674+w),(.431+h,.691+w),(.452+h,.695+w),(.54+h,.599+w),(.619+h,.56+w)],
             'dress',48,.024)
    ring('Petticoat',[(.521,.649),(.526,.684),(.551,.69),(.67,.613),(.95,.414),(1.26,.155)],'ribbon',24,.009)
    for h in [.545,.573]:
        ring('ChainStitch',[(h,.687),(h+.006,.687),(h+.01,.681)],'gold',24,.009)
    ring('Skirt',[(.619,.648),(.623,.68),(.645,.679),(.786,.6),(.985,.475),(1.167,.326),(1.252,.198),(1.27,.184)],'dress',16,.021)
    for h in [.63,.653]:
        ring('Piping',[(h,.681),(h+.005,.681),(h+.009,.678)],'gold',16,.021)
    for i in range(32):
        a=TAU*i/32
        def stalk(u,h,w):
            k=a+u
            r=.685-h*.545+.022*sin(16*k)
            return (sin(k)*r,-cos(k)*r*.795,.662+h+.076*cos(k)*r+.013*sin(16*k)*r,w)
        path('Sprig',[stalk(0,0,1),stalk(0,.047,1),stalk(0,.104,.01)],.0039,'gold','spine_01',N=6,steps=2)
        for s,t in SIDES:
            path('Leaf',[stalk(0,.014,.3),stalk(s*.026,.043,1),stalk(s*.039,.072,.01)],.0073,'gold','spine_01',N=6,steps=2)
    for s,t in SIDES:
        for j in range(2):
            path('Panel'+t,side0(s,[(.058+.046*j,-.163,1.273,.43),(.19+.046*j,-.327,1.053,.79),
                (.312+.046*j,-.412,.821,1),(.368+.046*j,-.474,.598+.1*j,1.1)]),
                .064,'accent' if j==0 else 'ribbon','spine_01',.23)
        bow('SkirtBow'+t,(s*.345,-.454,.852),.115,'ribbon','spine_01')
        flower('SkirtBloom'+t,(s*.345,-.484,.896),.073,'spine_01',s*.28,6)
    if c['back']=='bow':
        collection('07   BOW  |  Back')
        bow('Sash',(0,.259,1.228),.253,'ribbon','spine_01',True)
        for s,t in SIDES:
            path('SashTail'+t,side0(s,[(.02,.255,1.22,.4),(.087,.361,1.06,.9),(.145,.464,.902,1),
                 (.195,.532,.707,1.12)]),.105,'ribbon','spine_01',.2)
            oval('EndCap'+t,(s*.195,.538,.678),(.024,.018,.064),'gold','spine_01')


def sleeves(s,t):
    a,v=arm(s)
    rot=Z.rotation_difference(-v)
    def weights(p):
        f=max(0,min(1,((p-a).dot(v)-.262)/.115))
        return {'upper_arm'+t:1-f,'forearm'+t:f}
    def tube(n,prof,mat,bone=weights,frill=0):
        rows=[]
        for d,r in reversed(prof):
            rows.append([a+v*d+rot@V((cos(k*TAU/48),sin(k*TAU/48),0))*(r+frill*sin(k*TAU/4)) for k in range(48)])
        grid(n+t,rows,mat,bone,sub=1)
    bone='forearm'+t
    tube('Puff',[(0,.084),(.241,.08),(.317,.104),(.393,.159),(.462,.143),(.509,.075),(.56,.063)],'dress')
    tube('Cape',[(-.079,.014),(-.055,.083),(.04,.115),(.192,.133),(.284,.167),(.294,.16)],'dress','upper_arm'+t)
    tube('SleeveEdge',[(.266,.16),(.27,.168),(.281,.168)],'gold','upper_arm'+t)
    tube('Cuff',[(.494,.079),(.507,.085),(.577,.08),(.583,.071)],'dress',bone)
    for d in [.505,.569]:
        tube('LaceEdge',[(d,.082),(d+.008,.089),(d+.015,.085)],'gold',bone)
    tube('Frill',[(.565,.064),(.58,.071),(.65,.107),(.657,.112)],'dress',bone,.012)
    flower('SleeveBloom',a+v*.175-Y*.132,.054,'upper_arm'+t,pairs=6)
    hands(s,t)


def hands(s,t):
    a,v=arm(s)
    p=a+v*.687
    hand='hand'+t
    oval('Hand'+t,p,(.056,.043,.081),'skin',hand,-s*.74)
    for j in range(4):
        start=p+V((s*(j-1.2)*.023,-.008,.014*(j-1.2)))+v*.034
        end=start+V((s*(.025+.016*j),-.009,-.065+.012*j))
        path('Finger'+t,[(*start,.95),(*(start.lerp(end,.6)),1),(*end,.72),(*(end+(end-start)*.11),.08)],.013,'skin',hand)
    oval('Thumb'+t,p+V((-s*.042,-.016,-.029)),(.021,.021,.054),'skin',hand,s*.28)


def clothes(c):
    collection('08   BODICE  |  Collar & sash')
    spindle('Blouse',[(1.208,.189,.141),(1.33,.194,.146),(1.529,.253,.175),(1.651,.265,.151),(1.706,.106,.107)],'dress')
    spindle('Neck',[(1.65,.094,.087),(1.874,.105,.101)],'skin','neck')
    spindle('Collar',[(1.65,.169,.134),(1.677,.162,.14),(1.762,.136,.121),(1.801,.174,.147)],'dress')
    spindle('Corset',[(1.225,.218,.17),(1.24,.22,.169),(1.304,.2,.159),(1.391,.216,.165),(1.398,.213,.164)],'ribbon','spine_02')
    for h in [1.253,1.351]:
        path('Braid',[(-.09,-.157,h),(0,-.166,h),(.09,-.157,h)],.004,'gold','spine_02')
        for s,t in SIDES:
            oval('Button'+t,(s*.081,-.157,h),(.015,.012,.015),'gold','spine_02')
    for h in [1.446,1.497,1.551]:
        oval('Pearl',(0,-.178,h),(.012,.011,.012),'gold',B)
    for s,t in SIDES:
        path('Bib'+t,side0(s,[(.014,-.169,1.675,.7),(.077,-.191,1.58,1),
             (.104,-.191,1.519,.88)]),.041,'ribbon',B,.28)
        sleeves(s,t)
    bow('NeckBow',(0,-.19,1.631),.126,'ribbon')
    flower('Brooch',(0,-.212,1.675),.059,B,pairs=6)
    skirts(c)
    collection('09   BOOTS  |  Laces')
    for s,t in SIDES:
        x=s*.138
        foot='foot'+t
        leg='shin'+t
        spindle('Leg'+t,[(.165,.056,.065),(.295,.066,.072),(.518,.086,.086),(.71,.097,.11),(1.049,.114,.118)],'skin',
                lambda p:{leg:min(1,max(0,(.65-p.z)/.14)),'thigh'+t:min(1,max(0,(p.z-.51)/.14))},x)
        spindle('Boot'+t,[(.062,.083,.082),(.16,.078,.078),(.235,.089,.085),(.268,.094,.086)],'boots',leg,x)
        oval('Shoe'+t,(x,-.058,.091),(.091,.161,.078),'boots',foot,N=24)
        spindle('Sole'+t,[(.009,.083,.144),(.017,.094,.162),(.041,.095,.163),(.051,.091,.157)],'Cinnamon',foot,x,-.058)
        bow('BootBow'+t,(x,-.083,.246),.082,'dress',leg)
        for i in range(3):
            for sign in [-1,1]:
                p=V((x+sign*.03,-.093-.019*i,.225-.033*i))
                oval('Stud',p,(.011,.008,.011),'gold',leg)
                path('Shoelace',[p,p+V((-sign*.03,-.015,-.013)),p+V((-sign*.06,-.017,-.034))],.005,'Cinnamon',leg,N=6)


def view(key):
    if S.get('atelier_anime'):
        import anime
        return anime.view(key)
    angle,el,scale={'hero':(13,.085,3.48),'front':(0,0,3.42),'side':(90,0,3.42),
                    'back':(180,0,3.42),'wave':(-9,.039,3.52),'blink':(0,0,3.5)}[key]
    cam=S.camera
    cam.data.type='ORTHO'
    factor=S.get('portrait_scale',1.0)
    cam.data.ortho_scale=scale*factor
    ctr=V((0,0,1.51*factor))
    cam.location=ctr+7*V((sin(radians(angle)),-cos(radians(angle)),el))
    cam.rotation_euler=(ctr-cam.location).to_track_quat('-Z','Y').to_euler()


def create(c):
    if c.get('style')=='anime':
        import anime
        return anime.create(c)
    for name,color in {**c['palette'],'Amber':c['palette'].get('iris_light','FFAC38'),'Ivory':'FFFEF8','Cinnamon':'7E3D2E',
                       'Blush':'FFAC97','Ink':'371619','Porcelain':'FFF9EB','Ground':'EFE3D5'}.items():
        material(name,color,.34 if name in ('eyes','Amber','gold') else .62,.48 if name=='gold' else 0)
    from fit import height,fit_meshes
    S['portrait_scale']=height(c)/3.04
    rig(c)
    face(c)
    hair(c)
    ornament(c)
    if c['outfit']=='gown':
        clothes(c)
    else:
        from patterns import uniform
        uniform(c)
    fit_meshes(c,list(S.objects))
    collection('90   STUDIO  |  Cream')
    core.band('Base',-.045,1.067,1.067,.105,'Porcelain',None)
    core.band('Gilding',-.052,1.071,1.071,.012,'gold',None)
    b.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.103))
    core.mount(b.context.object,'Floor','Ground',None)
    core.studio()
    S.view_settings.view_transform='Khronos PBR Neutral'
    S.view_settings.look='None'
    S.view_settings.exposure=-.43
    S.render.resolution_x=800
    S.render.resolution_y=960
    view('hero')
    S.frame_set(1)


def align_sheet(image):
    """Set up optional viewport guides for a front/right-facing camera/back sheet."""
    if abs(image.size[0]/image.size[1]-2)>.01:
        raise ValueError('Sheet guide expects 2:1 front/side/back art')
    hero=S.camera
    for key,center in [('front',.173),('side',.496),('back',.847)]:
        col=collection('91   GUIDE  |  '+key)
        S.camera=b.data.objects.new('Compare.'+key,b.data.cameras.new('Guide.'+key))
        col.objects.link(S.camera)
        view(key)
        guide=b.data.objects.new('Drawing.'+key,None)
        col.objects.link(guide)
        guide.empty_display_type='IMAGE'
        guide.data=image
        span=6.4*S.get('portrait_scale',1.0)
        guide.empty_display_size=span
        guide.color[3]=.52
        guide.use_empty_image_alpha=True
        guide.rotation_euler=S.camera.rotation_euler
        guide.location=V((0,0,1.51*S.get('portrait_scale',1.0)))+guide.rotation_euler.to_quaternion()@V(((.5-center)*span,-.03,-1.22))
        guide.hide_render=True
        col.hide_render=True
        col.hide_viewport=True
    S.camera=hero
