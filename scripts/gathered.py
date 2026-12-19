"""Cut and gathered styles on the atelier base. All lengths here use one head as the unit."""
from math import pi,sin,cos
from couture import oval,path,collection,TAU,B,H,SIDES
from figure import CHIN
from weave import shell,ease,spine


def tie(card,lock):
    """Gather guide strands at the comb. Hand the tails to the swept-section builder."""
    opts=card['silhouette']
    height=.78+opts['tie_height']*.113
    bias=opts['swing']
    puff=opts['fan']
    knot=card['hair']=='chignon'
    length=opts['tail_length']*2.57
    collection('03   HAIR  |  Bound locks')
    def jewel(name,p,d,mat,angle=0):
        return oval(name,(*p[:2],CHIN+p[2]),d,mat,H,angle,24)
    for s,t in SIDES:
        for i in range(5):
            f=i/4
            z=.215+.525*f
            lock('Gather'+t,[(s*.285,-.081,z+.062,.23),(s*.359,.164,z,.85),
                 (s*(.263+.056*f),.329,.27+.51*f,.95),
                 (s*.167,.433,.43+.33*f,.87),
                 (s*.032,.478,height+.045*(f-.5),.12)],.085+.017*sin(f*pi),.34,.42*s,'hair')
    jewel('KnotBand',(0,.447,height),(.169,.137,.145),'accent')
    jewel('KnotRim',(0,.497,height+.034),(.175,.098,.146),'gold')
    if knot:
        jewel('CoilCore',(0,.525,height+.028),(.246,.222,.218),'shadow')
        for i in range(7):
            a=i*TAU/7
            pts=[]
            for j in range(8):
                t=j/7
                b=a+1.61*t
                r=(.083+.175*sin(pi*t)**.8)*puff
                pts.append((r*sin(b),.416+.335*t,height+.034+r*cos(b),.22+.84*sin(pi*t)**.44))
            lock('Coil',pts,.098,.64,.52,'shadow' if i==3 else 'hair',res=4)
        path('Needle',[(-.397,.573,CHIN+height-.128),(.29,.573,CHIN+height+.125),
                       (.408,.573,CHIN+height+.164)],.017,'gold',H)
        for k in range(3):
            jewel('CombSeed',(.33+.053*k,.57,height+.142+.016*k),(.041,.048,.046),
                  'gold' if k==1 else 'accent')
        return
    # Lateral sections in two layers. Follow the skull at the comb and settle
    # behind the shoulder blades. Each tip has its own tangent and release.
    for i in range(13):
        a=i*2.39996
        u=sin(a)*(.43+.57*i/12)
        v=cos(a)
        phase=sin(a+.43)
        span=length*(1+.098*phase-.107*abs(u)+.087*cos(i*4.25))
        pts=[(.035*u,.397,height,.18),(.078*u,.502,height+.106+.074*v,.68),
            (.154*u,.677+.033*v,height+.198+.117*v,1),
            (.286*u+.082*bias,.859+.077*v,height+.018+.11*v,1.05)]
        for f,r in ((.19,1.),(.37,.98),(.55,.91),(.73,.78),(.886,.53),(1,.02)):
            x=puff*u*(.274+.129*f)+bias*(.11+.57*ease(f))+.127*sin(5.68*f+.94*u-.42)
            x+=.171*sin(5.91*f+1.29*u+.96*phase)*f+.149*f*f*u
            y=1.01+(.146+.062*f)*v-.131*sin(4.9*f)+.038*phase+.118*sin(f*6.42+u)*f
            pts.append((x,y,height-span*f+.09*v*(1-f),r))
        obj=lock('Pony',pts,.086+.026*(1+phase),.64,.63*u,'shadow' if i in (2,5,10) else 'hair',res=4)
        obj['atelier_flow']='tail'
        if i in (1,4,6,8,9,11):
            pts=[(x+(.087*u+.141*sin(5.7*j/9)*phase)*ease((j-1)/4),
                  y+.145*v*ease((j-1)/4),z+.025*j*ease((j-1)/4),r) for j,(x,y,z,r) in enumerate(pts)]
            accent=lock('PonyEnd',pts,.032,.47,-.58*u,'hair',res=4,n=10)
            accent['atelier_flow']='tail'
    # Side comb in front of the gathered locks. Offset the flowers so they
    # read separately in the front and three-quarter portraits.
    s=1 if bias<0 else -1
    for x,y,h,r in [(.323,-.344,.733,.096),(.395,-.295,.612,.062)]:
        for i in range(5):
            a=i*TAU/5+.14
            jewel('Plum',(s*x+r*.56*cos(a),y,h+r*.56*sin(a)),(.57*r,.37*r,.41*r),'accent',-a)
        jewel('PlumHeart',(s*x,y-.031,h),(.31*r,.31*r,.31*r),'gold')
    path('CombBar',[(s*.304,-.14,CHIN+.761),(s*.327,-.321,CHIN+.733),
          (s*.396,-.287,CHIN+.614)],.016,'gold',H)
    for j in range(2):
        x=s*(.437+.042*j)
        z=.43-.104*j
        path('HairCord',[(s*.405,-.295,CHIN+.614),(x,-.281,CHIN+z+.094),
                (x+s*.011,-.278,CHIN+z)],.005,'gold',H)
        jewel('HairBell',(x+s*.011,-.278,z),(.027,.028,.041),'gold' if j else 'accent')
        jewel('BellTip',(x+s*.011,-.278,z-.041),(.012,.013,.012),'gold')


def neckline(coat):
    """Fitted shoulder facing, tapering to a rolled, uninterrupted standing collar."""
    rows=[]
    levels=[(5.982,.022),(6.001,.025),(6.018,.028),(6.036,.029),
            (6.049,.028),(6.061,.027),(6.078,.026),(6.095,.025)]
    for z,a in levels:
        row=[]
        for j in range(80):
            angle=TAU*j/80
            lift=.068*sin(angle)**2*ease((6.095-z)/.113)
            row.append(coat.layer(angle,z+lift,a,.012))
        rows.append(row)
    for z,w,d in [(6.132,.248,.224),(6.158,.227,.215),(6.175,.219,.210)]:
        row=[]
        for j in range(80):
            a=TAU*j/80
            def p(q):
                return ((w+q)*sin(a),.026-(d+q)*cos(a),z-.006*max(0,cos(a))**2)
            row.append((p(0),p(-.012),B))
        rows.append(row)
    shell('StandCollar',rows,'ribbon','collar')
    for j,material,r in [(0,'gold',.008),(10,'accent',.009)]:
        path('NeckPiping',[p[0] for p in rows[j]+[rows[j][0]]],r,material,B,N=8,steps=1)
    # A two-part fastening sits on the neckline, in front of the trim.
    _,y,z=coat.point(0,6.019,.066)
    oval('NeckClasp',(0,y,z),(.057,.022,.064),'gold',B,N=24)
    oval('ClaspStone',(0,y-.018,z),(.041,.017,.049),'accent',B,N=20)


def wrap(coat):
    """Twin overlapping lapels, a shaped obi and a tied, gold-corded rosette."""
    opts=coat.card['silhouette']
    neckline(coat)
    # Crossover inner facing keeps the lower front under the sash closed.
    facing=[]
    for j in range(31):
        z=4.358+1.09*j/30
        edge=.569-.518*ease((z-4.66)/.68)
        facing.append([coat.layer(edge*(k/12-1),z,.006,.008) for k in range(25)])
    shell('Tabard',facing,'dress','insert',False)
    for s,t in SIDES:
        rows=[]
        for i in range(37):
            f=i/36
            z=4.536+1.461*f
            a=s*(.455-.895*ease((z-4.67)/1.25))
            a+=s*.054*(1-f)*sin(5*f)
            up=(.048 if s==1 else .026)+.012*ease((z-5.59)/.24)
            rows.append([coat.layer(a+s*.214*(j/6-.5),z,up+.011*sin(pi*j/6),.014) for j in range(7)])
        shell('Fold'+t,rows,'ribbon','lapel',False)
        for j in (0,6):
            path('CollarBraid'+t,[r[j][0] for r in rows],.0095,'gold',spine_at,N=8,steps=1)
    def band(name,z0,z1,depth,material,fold):
        rows=[]
        for j in range(9):
            f=j/8
            row=[]
            for i in range(96):
                a=TAU*i/96
                z=z0+(z1-z0)*f+.042*sin(a+.53)-.034*cos(a)
                r=depth+fold*sin(11*f+.8*sin(a))*sin(pi*f)
                row.append(coat.layer(a,z,r,.014))
            rows.append(row)
        shell(name,rows,material,'band')
    band('Sash',4.206,4.655,.074,'ribbon',.014)
    for j,z in enumerate((4.226,4.608)):
        band('SashEdge'+str(j),z,z+.024,.082,'gold',0)
    band('ObiCord',4.391,4.453,.105,'accent',.005)
    for s,t in SIDES:
        rows=[]
        for j in range(44):
            a=s*(.021+(pi-.021)*j/43)
            rows.append([coat.layer(a,coat.hem+h,.012,.009) for h in (.012,.026,.064,.079)])
        shell('HaoriEdge'+t,rows,'accent','edging',False)
    x,y,z=coat.point(.126,4.405,.118)
    if coat.card['outfit']=='gi':
        # Straight braided straps, a leaf-shaped clasp and a small hanging knot.
        for s,t in SIDES:
            for j in range(2):
                r=.066+j*.041
                path('SashLoop'+t,[coat.point(.126+s*a,4.411+h*r,.139) for a,h in
                     [(.016,.04),(.137,1),(.294,.70),(.311,.062),(.245,-.61),(.132,-.64),(.012,.04)]],
                     .0095,'gold' if j==0 else 'accent',spine_at,.83,N=8,steps=4)
        oval('LeafClasp',(x,y-.055,z),(.093,.039,.046),'gold',spine_at,.83,24)
        oval('LeafStone',(x,y-.079,z),(.072,.031,.027),'dress',spine_at,.83,20)
        path('SashPendant',[(x,y-.049,z-.03),(x-.033,y-.074,z-.118),
                           (x-.045,y-.08,z-.214)],.011,'accent',spine_at)
        oval('DropStone',(x-.045,y-.083,z-.248),(.034,.025,.051),'gold',spine_at,N=16)
        # Two small crossed ends replace a flared bow for the travelling cut.
        for s,t in SIDES:
            ribbon=[]
            for j in range(14):
                f=j/13
                a=pi+s*(.012+.363*f)
                ribbon.append([coat.layer(a,4.499-.187*f+u*.097,.121+.067*f,.022)
                              for u in (-.96,-.61,.0,.61,.96)])
            shell('TiedEnd'+t,ribbon,'accent','band',False)
        oval('SashKnot',(0,.509,4.46),(.095,.082,.098),'ribbon',spine_at,N=20)
        return
    for i in range(5):
        a=i*TAU/5+.23
        oval('Petal',(x+.083*cos(a),y-.012,z+.083*sin(a)),(.083,.03,.044),'accent',spine_at,-a,20)
    oval('FlowerCentre',(x,y-.047,z),(.059,.03,.059),'gold',spine_at,N=24)
    for s,t in SIDES:
        for i in range(2):
            pts=[]
            for j in range(21):
                a=TAU*j/20
                u=.125+s*(.168+.164*cos(a))
                h=4.433+.067*sin(a)+(.036 if i==0 else -.08)*cos(a)
                pts.append(coat.point(u,h,.137+.023*sin(a)))
            path('Clover'+t,pts,.014,'gold',spine_at,.84,N=8,steps=2)
        # A knot with two fluted folded wings on the back of the sash.
        rows=[]
        for j in range(21):
            f=j/20
            a=pi+s*(.071+f*.917*opts['bow'])
            row=[]
            for k in range(11):
                g=k/10
                h=4.46+.061*f+(.068+.144*f)*(2*g-1)
                r=.122+.22*f-.041*f*f+.054*sin(3*pi*g+.87*f)*(.25+.75*f)
                row.append(coat.layer(a,h,r,.036))
            rows.append(row)
        shell('SashBow'+t,rows,'accent','band',False)
    oval('SashKnot',(0,.502,4.46),(.14,.111,.146),'gold',spine_at,N=24)


def spine_at(v):
    return spine(v.z)
