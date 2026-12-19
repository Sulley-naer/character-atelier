"""Alternate cuts and garments in the same rest space as couture.py."""
from math import cos, sin
from couture import SIDES, TAU, Z, Y, V, H, B, grid, oval, path, spindle, arm, hands, side0, bow, collection

WAIST='spine_01'


def haircut(c,lock):
    buns=c['hair']=='buns'
    collection('04   HAIR  |  '+('Knots' if buns else 'Feather cut'))
    # Cut a soft neckline, keeping the ears and the brows clear.
    for s,t in SIDES:
        for i in range(5):
            a=.14+i*.316
            x=.585*sin(a)
            y=.115+.51*cos(a)
            lock('Nape'+t,side0(s,[(.27*x,.21+.24*(y-.11),2.985,.08),(.73*x,.077+.792*(y-.11),2.778,.83),(x,y,2.414,1),
                 (.954*x,y,2.137,.96),(.953*x,y-.037,1.98+.022*i,.59),
                 ((.82 if buns else 1.15)*x,y-.116,1.835+.032*i,.02)]),.142,depth=.76)
        lock('Temple'+t,side0(s,[(.19,-.1,2.897,.3),(.465,-.267,2.716,.96),
             (.556,-.24,2.437,1),(.515,-.286,2.166,.66),(.461,-.304,2.027,.015)]),.125)
        if buns:
            x=s*.533
            oval('Bun'+t,(x,.125,2.897),(.273,.252,.275),'hair',N=40)
            for i in range(4):
                z=2.822+.063*i
                lock('Coil'+t,side0(s,[(.308,-.004,z-.10,.15),(.47,-.108,z-.056,.76),
                    (.621,-.102,z,.93),(.747,.02,z+.063,.78),(.722,.249,z+.121,.05)]),
                    .045,'shadow' if i==0 else 'hair',.7)
            bow('Knot'+t,(s*.609,-.146,2.764),.138,'accent',H)
            oval('Clasp'+t,(s*.609,-.184,2.764),(.025,.018,.025),'gold')
            lock('Wisp'+t,side0(s,[(.493,-.206,2.387,.1),(.585,-.198,2.187,.87),
                (.606,-.209,1.979,.87),(.516,-.287,1.816,.58),(.525,-.31,1.724,.015)]),.046)
        else:
            for i in range(3):
                z=2.595-.15*i
                lock('Flick'+t,side0(s,[(.357,-.113,z+.19,.3),(.536,-.178,z+.05,1),
                    (.626,-.113,z-.057,.6),(.732-.017*i,-.045,z-.092,.015)]),.079)
    if buns:
        ends=[(-.428,2.211),(-.266,2.272),(-.09,2.248),(.068,2.264),(.247,2.232),(.422,2.219)]
    else:
        ends=[(-.488,2.256),(-.365,2.293),(-.201,2.237),(-.031,2.18),(.149,2.275),(.445,2.231)]
    for i,(x,z) in enumerate(ends):
        start=.36*x if buns else .167+.24*x
        u=x+.035 if buns else x+(.116 if i<5 else -.125)
        lock('CropFringe',[(start,-.168,2.976,.32),(.62*start+.38*u,-.381,2.808,.96),
             (u,-.509+u*u*.78,2.566,1.07),(u,-.535+u*u*.76,2.406,.94),
             (.48*u+.52*x,-.548+x*x*.73,z+.062,.67),(x,-.554+x*x*.82,z,.04)],
             .117 if buns else .142,glint=True)
    if not buns:
        lock('Quiff',[(.181,-.068,2.869,.66),(.097,-.185,3.004,1),
             (-.046,-.208,3.064,.64),(-.168,-.131,3.035,.025)],.051)


def goggles():
    collection('05   GOGGLES  |  Brass & glass')
    pts=[(.657*sin(a),.055-.672*cos(a),2.586-.041*cos(a)) for a in (TAU*i/64 for i in range(65))]
    path('Strap',pts,.022,'boots',H,2.1,guide=Z)
    for s,t in SIDES:
        for name,y,r,dep,shade in [('Frame',-.581,.166,.052,'boots'),('Bezel',-.609,.15,.044,'gold'),
                                    ('Seal',-.63,.127,.034,'ribbon'),('Lens',-.642,.109,.034,'eyes')]:
            oval('Optic'+name+t,(s*.209,y,2.564),(r,dep,r),shade,H,N=36,tilt=s*.31)
        path('Reflection'+t,side0(s,[(.137,-.681,2.579,.1),(.162,-.683,2.618,1),(.214,-.664,2.644,.1)]),.011,'Ivory')
        oval('Bolt'+t,(s*.399,-.493,2.553),(.043,.034,.065),'gold')
    path('Bridge',[(-.081,-.656,2.564),(0,-.668,2.592),(.081,-.656,2.564)],.023,'gold')


def jacket_sleeve(s,t,pilot):
    a,v=arm(s)
    rot=Z.rotation_difference(-v)
    def bind(p):
        k=min(1,max(0,((p-a).dot(v)-.24)/.15))
        return {'upper_arm'+t:1-k,'forearm'+t:k}
    def tube(n,rows,mat,bone):
        grids=[[a+v*d+rot@V((r*cos(i*TAU/32),r*sin(i*TAU/32),0)) for i in range(32)]
               for d,r in reversed(rows)]
        grid(n+t,grids,mat,bone,sub=1)
    fore='forearm'+t
    tube('JacketSleeve',[(-.086,.04),(-.047,.095),(.06,.124),(.22,.111),(.306,.089),
        (.371,.106),(.426,.092),(.491,.108),(.548,.095),(.588,.072),(.598,.063)],'dress',bind)
    tube('Wristband',[(.556,.074),(.564,.084),(.63,.069),(.647,.066)],'ribbon',fore)
    for d in (.571,.601):
        r=.084-(d-.57)*.21
        tube('CuffStripe',[(d,r),(d+.004,r+.002),(d+.012,r)],'gold' if pilot else 'Ivory',fore)
    if pilot:
        tube('SquadBand',[(.119,.12),(.132,.125),(.176,.12),(.19,.117)],'accent','upper_arm'+t)
    hands(s,t)


def lower(s,t,pilot):
    x=s*.138
    shin='shin'+t
    foot='foot'+t
    def bind(p):
        k=min(1,max(0,(p.z-.51)/.14))
        return {shin:1-k,'thigh'+t:k}
    if pilot:
        profile=[(.301,.067,.072),(.37,.078,.087),(.447,.117,.127),(.532,.12,.135),
                 (.581,.096,.111),(.681,.133,.14),(.806,.142,.151),(.994,.134,.161),(1.15,.112,.132)]
    else:
        profile=[(.161,.073,.076),(.335,.071,.078),(.48,.092,.096),(.557,.081,.091),
                 (.686,.101,.11),(.844,.117,.125),(1.108,.126,.128)]
    spindle(('Trouser' if pilot else 'Stocking')+t,profile,'ribbon' if pilot else 'Ivory',bind,x)
    h=.362 if pilot else .228
    spindle('Boot'+t,[(.049,.092,.088),(.099,.1,.093),(h-.054,.088,.094),(h,.104,.109)],'boots',shin,x)
    spindle('Turnover'+t,[(h-.029,.104,.109),(h-.022,.11,.114),(h+.027,.106,.11)],'boots' if pilot else 'ribbon',shin,x)
    spindle('Welt'+t,[(h-.003,.111,.114),(h+.011,.111,.117)],'gold',shin,x,sub=0)
    oval('ToeCap'+t,(x,-.066,.096),(.107,.169,.086),'boots',foot,N=28)
    spindle('Sole'+t,[(.009,.102,.159),(.017,.114,.179),(.048,.112,.181),(.05,.106,.174)],'ribbon',foot,x,-.06)
    if pilot:
        for z in (.181,.232,.283):
            path('Lacing'+t,[(x-.046,-.083,z),(x,-.103,z+.011),(x+.046,-.083,z)],.007,'gold',shin)
    else:
        bow('ShoeTie'+t,(x,-.129,.166),.065,'accent',foot)


def pleats():
    def ring(n,profile,shade):
        rows=[]
        for z,r in profile:
            row=[]
            for j in range(144):
                a=TAU*j/144
                d=r+.041*(1.27-z)*sin(18*a)
                row.append((sin(a)*d,-.8*cos(a)*d,z+.006*cos(18*a)))
            rows.append(row)
        grid(n,rows,shade,WAIST,caps=False,sub=1)
    ring('Pleats',[(.713,.408),(.72,.408),(.83,.378),(1.04,.31),(1.23,.212),(1.26,.202)],'ribbon')
    for h in (.745,.779):
        d=.408-(h-.72)*.284+.005
        ring('Hem',[(h,d),(h+.006,d-.001),(h+.013,d-.003)],'Ivory')


def uniform(c):
    pilot=c['outfit']=='pilot'
    collection('06   LOWER  |  '+('Flight trousers' if pilot else 'Pleats'))
    spindle('Hip',[(.926,.208,.12),(.969,.263,.162),(1.18,.241,.167),(1.254,.186,.142)],'ribbon',WAIST)
    if not pilot:
        pleats()
    for s,t in SIDES:
        lower(s,t,pilot)
    collection('08   JACKET  |  '+c['outfit'].title())
    spindle('Neck',[(1.626,.107,.095),(1.913,.109,.106)],'skin','neck')
    spindle('Jacket',[(1.134,.226,.172),(1.16,.251,.198),(1.25,.262,.2),(1.386,.249,.188),
             (1.531,.286,.19),(1.623,.279,.165),(1.683,.198,.149),(1.704,.099,.096)],'dress',B)
    spindle('WaistBand',[(1.112,.249,.181),(1.128,.249,.194),(1.171,.262,.209),(1.199,.255,.198)],
            'ribbon','spine_02')
    for s,t in SIDES:
        jacket_sleeve(s,t,pilot)
    if pilot:
        # Winged navigation patch follows the jacket across the shoulder blades.
        for s,t in SIDES:
            for j in range(3):
                path('WingPatch'+t,side0(s,[(.037,.202,1.473-.019*j,.62),(.092,.186,1.489-.024*j,1),
                     (.167-.023*j,.161+.011*j,1.54-.047*j,.04)]),.012,'gold',B,.42)
        oval('Compass',(0,.2,1.475),(.047,.012,.047),'gold',B)
        oval('CompassCore',(0,.212,1.475),(.034,.008,.034),'eyes',B)
        path('Needle',[(-.017,.224,1.452,.04),(0,.226,1.475,1),(.016,.224,1.498,.04)],.009,'Ivory',B)
        path('Fastener',[(0,-.199,1.154),(0,-.204,1.241),(0,-.194,1.479),(0,-.183,1.62)],.012,'gold',B)
        for s,t in SIDES:
            path('Pocket'+t,side0(s,[(.084,-.192,1.244),(.146,-.164,1.299),(.193,-.127,1.363)]),.022,'ribbon',B,.45)
            path('Seam'+t,side0(s,[(.09,-.192,1.501),(.151,-.166,1.509),(.207,-.133,1.534)]),.009,'gold',B)
        spindle('Scarf',[(1.58,.162,.177),(1.621,.229,.207),(1.693,.218,.194),
                (1.746,.18,.168),(1.778,.147,.139)],'accent',B)
        oval('ScarfKnot',(-.155,-.163,1.626),(.068,.059,.063),'accent',B)
        path('ScarfEnd',[(-.159,-.17,1.626,.67),(-.171,-.207,1.547,1),
             (-.138,-.234,1.426,1),(-.111,-.248,1.322,.04)],.051,'accent',B,.32)
        path('ShortEnd',[(-.155,-.18,1.626,.55),(-.103,-.234,1.545,.87),
             (-.073,-.247,1.479,.93),(-.036,-.248,1.422,.04)],.043,'accent',B,.3)
        path('ScarfTrim',[(-.174,-.251,1.401),(-.14,-.256,1.393),(-.099,-.254,1.394)],.004,'gold',B)
        oval('Badge',(.134,-.176,1.481),(.046,.014,.046),'gold',B,tilt=.26)
        oval('Enamel',(.134,-.187,1.481),(.028,.012,.028),'eyes',B,tilt=.26)
    else:
        for s,t in SIDES:
            path('CollarEdge'+t,side0(s,[(.186,.13,1.637),(.155,.175,1.563),(.017,.201,1.459)]),.038,'ribbon',B,.51)
            path('CollarStripe'+t,side0(s,[(.189,.144,1.647),(.161,.193,1.56),(.023,.224,1.457)]),.006,'Ivory',B)
        spindle('Yoke',[(1.536,.222,.154),(1.605,.308,.191),(1.659,.319,.186),
                 (1.699,.238,.158),(1.708,.103,.104)],'ribbon')
        for s,t in SIDES:
            path('Lapel'+t,side0(s,[(.236,-.11,1.644),(.14,-.184,1.596),
                 (.063,-.202,1.53),(.006,-.209,1.497,.71)]),.047,'ribbon',B,.46)
            path('Trim'+t,side0(s,[(.235,-.137,1.638),(.142,-.207,1.601),
                 (.055,-.229,1.53)]),.006,'Ivory',B)
            for z in (1.264,1.339,1.414):
                oval('Toggle'+t,(s*.088,-.187,z),(.019,.012,.019),'gold',B)
            path('Tie'+t,side0(s,[(.009,-.23,1.538,.53),(.041,-.218,1.452,1),
                (.057,-.217,1.373,.73),(.029,-.215,1.414,.01)]),.03,'accent',B,.26)
        bow('Neckerchief',(0,-.23,1.544),.132,'accent')
        oval('KnotGem',(0,-.265,1.545),(.023,.014,.023),'gold',B)
