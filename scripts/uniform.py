"""Tailored jacket, navigation insignia, flared skirt or trousers and walking boots."""
from math import sin,cos,pi,exp
from couture import X,Y,Z,V,H,B,S,TAU,SIDES,grid,oval,spindle,path,collection,side0
from figure import arm,palm,digits,WRIST,ELBOW
from sample import loft

WAIST='spine_02'
PELVIS='spine_01'


def smooth(x):
    f=max(0,min(1,x))
    return f*f*(3-2*f)


def blend(a,b,w):
    return {a:1-w,b:w}


def torso(p):
    if p.z<4.51:
        return blend(PELVIS,WAIST,smooth((p.z-4.13)/.38))
    return blend(WAIST,B,smooth((p.z-4.79)/.45))


def hands(s,t):
    bone='hand'+t
    a,v=arm(s)
    def weight(p):
        return blend('forearm'+t,bone,smooth(((p-a).dot(v)-WRIST+.06)/.14))
    rows=[]
    for d,w,h in [(-.095,.093,.071),(.03,.092,.069),(.118,.132,.065),
                  (.232,.148,.055),(.294,.148,.046),(.329,.115,.025)]:
        rows.append([palm(s,w*cos(i*TAU/32),h*sin(i*TAU/32),d) for i in range(32)])
    grid('Palm'+t,rows if s<0 else [list(reversed(r)) for r in rows],'skin',weight,sub=1)
    for j,(n,pts) in enumerate(digits(s)):
        def bind(p):
            d=(p-pts[0]).dot((pts[-1]-pts[0]).normalized())/(pts[-1]-pts[0]).length
            groups=[bone]+[f'{n}_{i:02}'+t for i in (1,2,3)]
            if d<.26:
                return blend(*groups[:2],smooth((d+.12)/.34))
            if d<.63:
                return blend(*groups[1:3],smooth((d-.34)/.27))
            return blend(*groups[2:],smooth((d-.64)/.26))
        controls=[(*p,k) for p,k in zip(pts,(1.12,1,.88,.67))]
        controls.append((*(pts[-1]+(pts[-1]-pts[-2])*.16),.08))
        path('Digit_'+n+t,controls,[.036,.036,.033,.03,.049][j],'skin',bind,.88,N=12,steps=5)


def sleeve(s,t):
    a,v=arm(s)
    rot=Z.rotation_difference(-v)
    upper='upper_arm'+t
    lower='forearm'+t
    def joint(p):
        d=(p-a).dot(v)
        if d<.34:
            return blend('clavicle'+t,upper,.48+.52*smooth((d+.15)/.42))
        return blend(upper,lower,smooth((d-ELBOW+.19)/.38))
    def tube(n,rings,mat,bone):
        def point(d,r,angle):
            x,y=cos(angle)*r,sin(angle)*r
            if S.get('atelier_physique'):
                # Lift the sleeve cap towards the neck, taper into the wrist
                # and keep the band on the curved surface of the same sleeve.
                bicep=exp(-((d-.61)/.32)**2)
                elbow=exp(-((d-ELBOW)/.20)**2)
                forearm=exp(-((d-1.56)/.28)**2)
                crown=exp(-((d-.02)/.29)**2)
                y=y*(1+.082*bicep+.064*forearm)+.042*elbow-.022*bicep
                x=x*(1-.055*forearm)+s*(.021*forearm-.057*crown)
                d+=.18*s*x*crown
            return a+v*d+rot@V((x,y,0))
        grid(n+t,[[point(d,r,k*TAU/36) for k in range(36)]
             for d,r in reversed(rings)],mat,bone,sub=1)
    tube('Sleeve',[(-.125,.043),(-.064,.157),(.116,.199),(.327,.174),(.658,.156),(.919,.144),
         (1.067,.131),(1.179,.15),(1.301,.141),(1.52,.153),(1.847,.146),(2.007,.154),(2.111,.097),
         (2.22,.088),(2.335,.087)],'dress',joint)
    tube('Cuff',[(2.027,.151),(2.06,.15),(2.243,.106),(2.277,.11)],'ribbon',lower)
    for d,r in [(2.046,.152),(2.215,.119)]:
        tube('CuffGuard',[(d,r),(d+.012,r+.003),(d+.03,r-.003)],'gold',lower)
    for i in range(2):
        oval('Stud'+t,a+v*(2.106+.059*i)-Y*(.143-.017*i),(.018,.014,.019),'gold',lower)
    tube('Epaulette',[(-.137,.064),(-.082,.143),(.068,.224),(.177,.225),(.192,.219)],'ribbon',joint)
    tube('Braid',[(.131,.222),(.151,.228),(.17,.226)],'gold',joint)
    if s==1:
        tube('Insignia',[(.415,.176),(.426,.18),(.595,.17),(.609,.166)],'accent',upper)
        for h in (.441,.56):
            tube('InsigniaLine',[(h,.179),(h+.015,.182),(h+.021,.179)],'gold',upper)
    hands(s,t)


def legs(s,t,pants,straight=False,joined=False):
    x=.343*s
    shin='shin'+t
    foot='foot'+t
    def weight(p):
        if p.z>3.42:
            return blend('thigh'+t,PELVIS,smooth((p.z-3.45)/.57))
        return blend(shin,'thigh'+t,smooth((p.z-1.75)/.475))
    rows=[(.25,.122,.119,.01),(.571,.097,.105,.022),(.802,.112,.133,.03),
          (1.154,.163,.188,.043),(1.46,.183,.214,.02),(1.73,.144,.174,-.028),
          (1.914,.141,.166,-.047),(1.985,.146,.181,-.061),(2.101,.152,.164,-.043),
          (2.27,.187,.212,-.016),(2.789,.239,.246,.01),(3.181,.276,.304,.021),
          (3.581,.299,.319,.009),(3.789,.273,.297,0),(3.985,.196,.209,0)]
    if straight:
        rows=[(z,max(w,.193) if 1<z<2.5 else w,max(d,.216) if 1<z<2.5 else d,y) for z,w,d,y in rows]
    if not joined:
        loft('Trouser'+t if pants else 'Tight'+t,
             [(x,y,z,w+(.031 if pants and z>1 else 0),d+(.041 if pants and z>1 else 0)) for z,w,d,y in rows],
             'ribbon' if pants else 'Stocking',weight,N=40)
    top=.91 if pants else 1.49
    shaft=[(.152,.151,.192,-.039),(.312,.154,.177,.009),(.493,.133,.16,.017),
           (.713,.154,.179,.02)]
    if top>1:
        shaft+=[(1.184,.176,.202,.034),(1.386,.194,.222,.019)]
    r=.198 if top>1 else .182
    loft('RidingBoot'+t,[(x,y,z,w,d) for z,w,d,y in shaft]+[(x,.016,top,r,r+.036)],'boots',shin,N=36)
    for n,z,h,radius,mat in [('Fold',top,.086,r+.008,'ribbon'),('Trim',top+.027,.019,r+.018,'gold'),
                             ('Belt',.492,.079,.143,'ribbon'),('BootTrim',.46,.014,.146,'gold')]:
        spindle(n+t,[(z-h/2,radius,radius+.036),(z+h/2,radius,radius+.036)],mat,shin,x,.016,0)
    oval('Buckle'+t,(x+s*.088,-.152,.494),(.042,.024,.038),'gold',shin)
    spindle('Heel'+t,[(0,.129,.13),(.117,.135,.137),(.187,.138,.138)],'boots',foot,x,.024,0)
    # Dense sections keep the toe box low and the weight on the sole.
    def shoe(n,profile,m):
        rings=[]
        for z,r,d,yy in profile:
            rings.append([(x+r*sin(i*TAU/40)*(1+.10*cos(i*TAU/40)),yy-d*cos(i*TAU/40),z) for i in range(40)])
        grid(n+t,rings,m,foot,sub=1)
    shoe('Sole',[(0,.132,.364,-.254),(0,.152,.414,-.254),(.026,.162,.419,-.254),
                 (.072,.16,.418,-.254),(.092,.155,.411,-.254)],'Ink')
    shoe('Shoe',[(.063,.16,.417,-.254),(.097,.167,.422,-.254),(.193,.153,.392,-.223),
         (.242,.15,.273,-.115),(.306,.14,.174,-.014),(.357,.129,.14,.014)],'boots')
    for i in range(4):
        y=-.256-i*.05
        z=.301-.016*i
        path('Lace'+t,[(x-.074,y,z-.024),(x,y-.02,z-.002),(x+.074,y,z-.024)],.009,'gold',foot)


def star(n,p,r,mat,bone):
    x,y,z=p
    for i in range(4):
        a=TAU*i/4
        path(n,[(x,y,z,1),(x+r*.29*sin(a),y,z+r*.39*cos(a),.57),
              (x+r*.78*sin(a),y,z+r*cos(a),.02)],r*.22,mat,bone,.27,N=8)


def skirt():
    collection('08   ORBIT  |  Knife pleats')
    def point(a,h,offset=0):
        r=.45+.477*h+.037*h*sin(20*a)+offset
        return V((r*sin(a),-r*.76*cos(a),4.47-1.932*h+.181*h*cos(a)+.01*h*cos(20*a)))
    def ring(n,keys,mat):
        grid(n,[[point(TAU*i/180,h,d) for i in range(180)] for h,d in keys],mat,PELVIS,False,1)
    ring('Petticoat',[(1.069,-.076),(1.056,-.063),(1.02,-.05),(.692,-.048)],'dress')
    ring('Underskirt',[(1.039,-.034),(1.035,-.03),(.927,-.022),(.801,-.057)],'accent')
    ring('Skirt',[(1,0),(.994,0),(.83,0),(.544,0),(.29,.048),(.044,.014),(0,0)],'ribbon')
    for h in (.974,.952,.816):
        ring('HemBraid',[(h+.008,.008),(h+.005,.009),(h,.008)],'gold')
    for i in range(20):
        a=TAU*i/20
        line=[]
        for j in range(9):
            f=j/8
            u=a+TAU*f/20
            line.append(point(u,.828+.089*sin(f*pi),.014))
        path('Orbit',line,.0042,'gold',PELVIS,N=6,steps=2)
        p=point(a,.838,.016)
        oval('Seed',p,(.014,.014,.024),'gold',PELVIS,N=10)
        p=point(a+TAU/40,.902,.022)
        oval('Dew',p,(.012,.012,.023),'accent',PELVIS,N=10)
    for s,t in SIDES:
        path('Gore'+t,side0(s,[(.272,-.319,4.286,.31),(.443,-.403,3.943,.92),
            (.592,-.471,3.268,1),(.714,-.457,2.716,.66),(.741,-.441,2.632,.04)]),.094,'accent',PELVIS,.18)


def courier():
    collection('06   JACKET  |  Airmail')
    spindle('Neck',[(5.784,.222,.214),(5.992,.151,.155),(6.201,.142,.14),(6.533,.207,.196)],'skin','neck')
    spindle('Jacket',[(3.948,.627,.387),(4.024,.644,.408),(4.263,.561,.369),
        (4.626,.521,.333),(4.98,.539,.356),(5.375,.625,.416),(5.641,.702,.386),
        (5.813,.781,.299),(5.905,.677,.248),(5.994,.363,.186),(6.032,.198,.166)],'dress',torso)
    spindle('Hem',[(3.926,.635,.404),(3.955,.641,.417),(4.06,.647,.42),(4.079,.642,.415)],'ribbon',torso)
    spindle('Belt',[(4.206,.603,.402),(4.23,.606,.406),(4.395,.556,.381),(4.42,.551,.376)],'boots',torso)
    for z,w,r in [(4.207,.607,.41),(4.389,.563,.39)]:
        spindle('Edge',[(z,w,r),(z+.014,w,r)],'gold',torso,sub=0)
    oval('Buckle',(0,-.406,4.307),(.133,.032,.094),'gold',torso)
    oval('BuckleInset',(0,-.434,4.307),(.093,.018,.062),'ribbon',torso)
    star('Compass',(0,-.457,4.307),.06,'gold',torso)
    # The fly runs diagonally up to the scarf clasp.
    for offset,w,m in [(0,.051,'ribbon'),(.036,.009,'gold')]:
        path('Fly',[(.057+offset,-.362,4.387),(.082+offset,-.349,4.68),(.129+offset,-.363,4.987),
            (.193+offset,-.397,5.374),(.249+offset,-.367,5.626),(.324+offset,-.266,5.828)],w,m,torso,.29)
    for i,(x,y,z) in enumerate([(.073,-.367,4.673),(.121,-.377,4.997),(.176,-.417,5.315),(.237,-.381,5.62)]):
        oval('Clasp',(x,y,z),(.026,.016,.026),'gold',torso)
    for s,t in SIDES:
        path('Pocket'+t,side0(s,[(.251,-.322,4.581,.56),(.366,-.257,4.735,1),
             (.438,-.214,4.859,.61)]),.041,'ribbon',torso,.56)
        path('Yoke'+t,side0(s,[(.203,-.23,5.922),(.423,-.229,5.832),(.612,-.193,5.72)]),.042,'ribbon',B,.46)
    for i in range(3):
        x=-.487+i*.039
        path('WingBadge',[(x,-.277-.023*i,5.614-.053*i,.08),(-.352,-.342-.004*i,5.554-.047*i,1),
            (-.253,-.376-.005*i,5.578-.042*i,.28)],.023,'gold',B,.42)
    oval('Badge',(-.244,-.369,5.544),(.078,.03,.079),'ribbon',B)
    star('Polaris',(-.241,-.402,5.543),.074,'gold',B)
    path('BackYoke',[(-.612,.145,5.726),(-.41,.307,5.628),(0,.412,5.548),
        (.41,.307,5.628),(.612,.145,5.726)],.038,'ribbon',B,.66)
    for s,t in SIDES:
        path('BackSeam'+t,side0(s,[(.348,.298,5.65,.26),(.329,.359,5.325,1),
            (.258,.306,4.83,1),(.24,.322,4.405,.16)]),.012,'ribbon',torso)
    spindle('Collar',[(5.805,.328,.306),(5.93,.299,.298),(6.083,.25,.256)],'ribbon',B)
    spindle('Scarf',[(5.756,.266,.369),(5.852,.413,.375),(5.973,.365,.32),
             (6.082,.269,.267),(6.108,.221,.213)],'accent',B)
    path('Fold',[(-.319,-.109,5.949,.26),(-.164,-.301,5.889,1),(.089,-.362,5.83,1),
         (.284,-.28,5.824,.18)],.061,'accent',B,.67)
    oval('Knot',(.313,-.241,5.851),(.119,.125,.118),'accent',B,angle=.45)
    path('ScarfEnd',[(.323,-.247,5.859,.6),(.412,-.324,5.661,1),(.389,-.366,5.342,.85),
         (.458,-.323,5.074,.55),(.493,-.239,5.017,.03)],.105,'accent',torso,.29)
    path('Band',[(.342,-.382,5.319),(.407,-.397,5.284),(.484,-.368,5.301)],.014,'gold',torso)
    collection('07   ARMS  |  Articulated hands')
    for s,t in SIDES:
        sleeve(s,t)


def outfit(c):
    pants=c['outfit'] in ('trousers','courier')
    collection('05   LOWER  |  '+('Trousers' if pants else 'Tights'))
    joined=pants and 'physique' in c
    if joined:
        from tailor import trousers,bind
        from sample import mesh
        mesh('Trousers',*trousers(c['outfit']=='courier'),'ribbon',bind,sub=1)
    else:
        spindle('Hip',[(3.437,.362,.224),(3.563,.599,.32),(3.828,.626,.368),
                (4.125,.55,.331),(4.511,.419,.265)],'ribbon',PELVIS)
    for s,t in SIDES:
        legs(s,t,pants,c['outfit']=='courier',joined)
    if c['outfit']=='courier':
        return courier()
    if not pants:
        skirt()
    collection('06   JACKET  |  Meridian')
    spindle('Neck',[(5.784,.222,.214),(5.992,.151,.155),(6.201,.142,.14),(6.533,.207,.196)],'skin','neck')
    loft('Jacket',[(0,y,z,w,r) for z,w,r,y in [(4.19,.565,.346,0),(4.254,.56,.352,0),(4.501,.43,.302,0),
         (4.639,.418,.271,0),(4.936,.495,.312,0),(5.21,.565,.361,-.018),(5.463,.598,.392,-.069),
         (5.631,.589,.351,-.04),(5.774,.751,.272,0),(5.882,.771,.225,.009),
         (5.978,.32,.211,0),(6.014,.194,.159,0)]],'dress',torso,N=52)
    spindle('Corsage',[(4.263,.537,.379),(4.302,.559,.382),(4.482,.462,.324),
            (4.672,.455,.306),(4.728,.474,.312)],'ribbon',torso)
    for h,w,d in [(4.319,.544,.382),(4.687,.477,.316)]:
        spindle('Rim',[(h,w,d),(h+.018,w-.003,d)],'gold',torso,sub=0)
    spindle('Belt',[(4.413,.503,.359),(4.427,.511,.364),(4.536,.47,.343),(4.571,.459,.33)],'boots',torso)
    oval('Dial',(0,-.363,4.491),(.099,.025,.099),'gold',torso,N=32)
    oval('DialInset',(0,-.384,4.491),(.076,.021,.076),'ribbon',torso,N=28)
    star('Compass',(0,-.406,4.491),.074,'gold',torso)
    spindle('Collar',[(5.812,.316,.317),(5.911,.29,.286),(6.012,.203,.208),(6.145,.191,.199),(6.155,.19,.193)],'ribbon')
    spindle('CollarPiping',[(6.126,.198,.205),(6.15,.198,.204)],'gold',B,sub=0)
    for s,t in SIDES:
        for j in range(3):
            z=4.84+.163*j
            oval('Button'+t,(s*.135,-.305-.049*j,z),(.032,.02,.032),'gold',torso)
        path('Facing'+t,side0(s,[(.22,-.158,5.992,.66),(.394,-.225,5.807,1),(.251,-.43,5.54,.89),
             (.075,-.417,5.286,.55),(.012,-.378,5.156,.018)]),.119,'ribbon',torso,.245)
        path('LapelTrim'+t,side0(s,[(.218,-.201,5.972,.41),(.418,-.276,5.805,1),
             (.299,-.476,5.541,1),(.083,-.458,5.299,.69),(.013,-.401,5.17,.02)]),.013,'gold',torso)
        path('TieTail'+t,side0(s,[(.025,-.392,5.742,.68),(.094,-.508,5.544,1),
             (.131,-.463,5.347,.82),(.053,-.406,5.176,.035)]),.058,'accent',torso,.25)
        path('Cravat'+t,side0(s,[(.014,-.409,5.75,.47),(.108,-.431,5.787,.93),
             (.219,-.377,5.831,1),(.254,-.33,5.793,.782)]),.095,'accent',B,.36)
        path('Seam'+t,side0(s,[(.303,-.227,4.715,.09),(.346,-.243,5.008,.99),
             (.416,-.325,5.459,.82),(.483,-.206,5.781,.03)]),.006,'gold',torso)
    oval('Brooch',(0,-.46,5.724),(.08,.038,.113),'gold',B)
    oval('Stone',(0,-.489,5.724),(.06,.024,.083),'eyes',B)
    star('Polar',(0,-.515,5.738),.041,'Ivory',B)
    for j in range(2):
        path('WatchChain',[(.031,-.398,4.481),(.166,-.433,4.326-.11*j),(.359,-.39,4.316-.11*j),
             (.483,-.178,4.473)],.007,'gold',torso,N=8)
    collection('07   ARMS  |  Articulated hands')
    for s,t in SIDES:
        sleeve(s,t)
