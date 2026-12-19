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
    for s,t in SIDES:
        p=(s*.21,.447,height+.04)
        for i in range(4):
            angle=i*1.64+.39
            jewel('Plum'+t,(p[0]+.068*cos(angle),.427,p[2]+.068*sin(angle)),(.065,.054,.042),'accent',-angle)
        jewel('PlumHeart'+t,(s*.22,.396,height+.04),(.038,.061,.038),'gold')
        for j in range(2):
            x=s*(.248+.043*j)
            z=height-.223-.138*j
            path('HairCord'+t,[(s*.22,.429,CHIN+height),(x,.462,CHIN+z+.076),
                    (x+s*.023,.48,CHIN+z)],.007,'gold',H)
            jewel('HairBell'+t,(x+s*.023,.48,z),(.034,.04,.051),'gold' if j else 'accent')


def wrap(coat):
    """Twin overlapping lapels, a shaped obi and a tied, gold-corded rosette."""
    opts=coat.card['silhouette']
    coat.collar()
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
            up=.048 if s==1 else .026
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
