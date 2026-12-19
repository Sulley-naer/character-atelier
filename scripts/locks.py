"""Sculpted locks with a swept, ridged section and a shaped root, body and tip."""
from math import sin,cos,sqrt
from mathutils import Vector as V,Quaternion
from couture import collection,grid,SIDES,H,TAU
from figure import CHIN as C
from weave import ease,bump,blend,influences


def spline(anchors,res):
    c=[anchors[0],*anchors,anchors[-1]]
    path=[]
    for i in range(len(anchors)-1):
        a,p,q,b=c[i:i+4]
        for k in range(res):
            t=k/res
            path.append(p+.5*t*((q-a)+t*((2*a-5*p+4*q-b)+t*(3*(p-q)+b-a))))
    return path+[anchors[-1]]


def hair(card):
    c=card['construction']
    short=card['hair']=='swept'
    long=card['hair']=='long'
    volume,flow,part=c['volume'],c['flow'],c['part']
    direction=-1 if part<0 else 1
    part=abs(part)
    size=1+.52*(volume-1)
    # Undercut shell. A swept hairline stays clear of the brow and ears.
    collection('03   HAIR  |  Crown')
    rows=[]
    for j in range(19):
        row=[]
        t=j/18
        for i in range(96):
            a=TAU*i/96
            cf=cos(a)
            end=1.27+.465*sin(a)**2+1.16*max(0,-cf)-.055*sin(3*a+.3)
            h=.009+(end-.009)*t
            r=1+.014*sin(12*a+.6*h)*sin(h)
            x=.392*sin(a)*sin(h)*size*r
            y=.034-(.451 if cf<0 else .430)*cf*sin(h)*size*r
            row.append((x,y,C+.515+.536*cos(h)*size))
        rows.append(row[::-1])
    crown=grid('Crown',rows,'hair',H,caps=True)
    crown['atelier_role']='hair'
    crown['atelier_lock']='cap'

    def lock(name,pts,w,d=.48,roll=.2,mat='hair',guide=None,res=5,n=14):
        # Use a transported frame and gently steer the ridge away from the skull.
        path=spline([V(p) for p in pts],res)
        # A guide may have a tight bend where a temple lock turns towards
        # the cheek. Fair the centreline before calculating any sections.
        for _ in range(3):
            path=[path[0]]+[a*.22+b*.56+d*.22 for a,b,d in zip(path,path[1:],path[2:])]+[path[-1]]
        rings=[]
        axis=None
        segments=[(q.xyz-p.xyz).normalized() for p,q in zip(path,path[1:])]
        tangents=[segments[0]]+[(a+b).normalized() for a,b in zip(segments,segments[1:])]+[segments[-1]]
        # Blend the available width over adjacent sections. A localized bend
        # should taper its neighbours smoothly, never pinch a single ring.
        widths=[max(.0006,p.w*w*volume) for p in path]
        axes=[]
        for i,p in enumerate(path):
            f=i/(len(path)-1)
            tangent=tangents[i]
            outward=V(guide) if guide else V((p.x,p.y-.025,max(0,p.z-.60)*.8))
            outward-=tangent*outward.dot(tangent)
            if outward.length<.00001:
                outward=tangent.orthogonal()
            outward.normalize()
            if axis is not None:
                axis=tangents[i-1].rotation_difference(tangent) @ axis
                if axis.dot(outward)<0:outward.negate()
                axis=axis.lerp(outward,.19).normalized()
            else:
                axis=outward
            normal=Quaternion(tangent,roll*(f-.38)) @ axis
            lateral=normal.cross(tangent).normalized()
            width=max(.0007,p.w*w*volume)
            # Prevent the inside edge turning back at the tip of a tight curl.
            if 0<i<len(path)-1:
                tangent_change=tangents[i+1]-tangents[i-1]
                curvature=max(abs(tangent_change.dot(lateral)),abs(tangent_change.dot(normal))*d)
                width=min(width,.74*(path[i+1].xyz-path[i-1].xyz).length/max(.0001,curvature))
                for j,axis_dir in ((i-1,segments[i-1]),(i+1,segments[i])):
                    radius=(axis_dir.dot(lateral)**2+(axis_dir.dot(normal)*d*1.18)**2)**.5
                    width=min(width,.457*(path[i].xyz-path[j].xyz).length/max(.0001,radius))
            axes.append((normal,lateral))
            widths[i]=width
        for order in (range(1,len(path)),range(len(path)-2,-1,-1)):
            for i in order:
                j=i-order.step
                span=(path[i].xyz-path[j].xyz).length
                widths[i]=min(widths[i],widths[j]+.77*span)
        limits=widths[:]
        for _ in range(4):
            widths=[widths[0]]+[min(limits[i],.27*widths[i-1]+.46*widths[i]+.27*widths[i+1])
                                for i in range(1,len(path)-1)]+[widths[-1]]
        for i,p in enumerate(path):
            f=i/(len(path)-1)
            normal,lateral=axes[i]
            width=widths[i]
            taper=1-.15*ease((f-.63)/.36)
            row=[]
            for j in range(n):
                a=TAU*j/n
                u,v=cos(a),sin(a)
                # Rounded underface, convex ridge off centre, thin feathered edge.
                ridge=bump((u-.19+.13*f)/.33)
                h=v*(.73+.42*ridge if v>0 else .64)-.19*u*u
                pos=p.xyz+lateral*(width*u)+normal*(width*d*h*taper)
                row.append((pos.x,pos.y,pos.z+C))
            rings.append(row)
        def follow(v):
            k=ease((C+.196-v.z)/.638)
            return influences(blend(H,'spine_03',k))
        ob=grid(name,rings,mat,follow if long and pts[-1][2]<-.43 else H)
        ob['atelier_role']='hair'
        ob['atelier_lock']=name.split('.')[0]
        ob['guide_points']=len(pts)
        ob['atelier_section']=n
        return ob

    # The occipital mass is divided into unequal sections. Alternating heights
    # and tangent directions break the comb-like silhouette at the nape.
    collection('03   HAIR  |  Occipital')
    edges=[-.16,.034,.238,.462,.644,.859,1.057,1.25,1.465,1.66]
    for s,t in SIDES:
        for i in range(9):
            a=(edges[i]+edges[i+1])*.5+.043+.028*sin(4*i+s)
            if short and i==8:continue
            if i==0:a=.079+.014*s
            x=sin(a)*.397*size
            y=cos(a)*.455*size+.046
            wave=sin(2.17*i+1.12*s)
            swing=flow*(.044+.054*wave)
            ang=a+.21*flow+.046*wave
            main=[(.35*part*direction+s*x*.17,.082+(y-.16)*.21,1.020+.018*wave,.28),
                  (s*.295*sin(ang)+.039*direction,.062+.337*cos(ang),.911+.025*wave,.83),
                  (s*.399*size*sin(a+.088)+.024*direction,.046+.466*size*cos(a+.088),.68+.04*wave,1.05),
                  (s*(x*.991+.018*wave),y,.437+.065*wave,.92)]
            if short:
                z=min(.317,.041+.221*sin(a)**2+.078*wave+.078*(i%2))
                yend=max(.027,y-.15+.048*wave)
                main[3]=(s*(x+.029*wave),y+.028*wave,.49+.059*wave,.86)
                main+=[(s*(x*.97+.057*wave),y-.029,.341+z*.32,.59),
                       (s*(x*.93+.062*wave),yend+.061,z+.086,.32),
                       (s*(x*.87+swing+.043),yend,z,.013)]
            elif long:
                z=-2.18+.363*sin(2.28*i+s)+.21*sin(a)**2
                yy=.61+.166*cos(a)
                main+=[(s*(x*1.12+.045*wave),y+.217,.037,1.09),
                       (s*(x*1.29+.087*wave),yy-.08,-.425,.96),
                       (s*(x*1.58-.052*wave),yy+.044*wave,-1.061,.97),
                       (s*(x*1.92+.048*wave),yy+.116*cos(i+s),z+.438,.75),
                       (s*(x*2.11+swing),yy+.193*wave,z+.186,.42),
                       (s*(x*1.93+.07+.152*wave),yy+.162*wave+.09,z,.012)]
            else:
                z=-.052-.081*cos(a)+.074*wave+.013*s
                z=max(z,-.101+.043*sin(a)**2) if i>2 else max(z,-.177)
                shoulder=.167+.025*wave
                turn=z+.14
                if card['outfit']=='courier':
                    # Raise the whole taper above the scarf. Raising only
                    # the last two sections folds the guides beside the ears.
                    z+=.086
                    shoulder=max(shoulder+.063,z+.194)
                    turn=z+.49*(shoulder-z)
                # Turn the cut inwards in uneven groups, with the outside
                # edges ending in a flick along the skull's tangent.
                fan=flow*(.032*wave+.029*cos(1.41*i+.7*s))
                main+=[(s*(x*1.085+.019*wave),y+.026,shoulder,.89),
                       (s*(x*1.039+.026*wave+.27*fan),y-.005,turn,.55),
                       (s*(x*.91+.022*wave+fan*cos(a)),y-.059-fan*sin(a),z,.012)]
            lock('BackLock'+t,main,.104+.016*cos(i*1.98),.57,.31*wave,'shadow' if i%3==0 else 'hair')
            if i in ((1,4,6) if short else (1,3,5,7)):
                if short:
                    pts=[(x0+s*.014,y0+.029,z0+.012,r) for x0,y0,z0,r in main[1:]]
                    xx,yy,zz,_=pts[-1]
                    pts[-1]=(xx+s*(.036*wave+.026),yy+.048,zz-.035*flow,.02)
                else:
                    # Carry the secondary lock over the visible surface, then
                    # peel sideways before the parent tip instead of doubling it.
                    pts=[]
                    for j,(px,py,pz,width) in enumerate(main[1:]):
                        f=j/(len(main)-2)
                        shift=(.038+.032*wave)*sin(3.43*f-.82)+.035*f
                        lift=.056*width+.021*sin(2.61*f)
                        pts.append((px+s*(lift*sin(a)-shift*cos(a)),
                                    py+lift*cos(a)+shift*sin(a),
                                    pz+.010+(.044+.025*wave)*f**3,width))
                lock('Feather'+t,pts,.029 if short else .036,.46,.46*s,'hair',res=4,n=10)
        if short:
            for i in range(3):
                h=.767-.097*i
                lock('TempleFlare'+t,[(s*.24,-.174,h+.179,.24),
                    (s*.353,-.168,h+.096,.79),(s*.419,-.111,h-.012,1),
                    (s*(.455-.015*i),.012,h-.09,.64),
                    (s*(.488+.016*cos(i*2)),.178+.014*i,h-.107-.055*sin(i+s),.014)],
                    (.092,.083,.069)[i],.52,s*.56)
            for i in range(5):
                a=.28+i*.252
                wave=sin(1.59*i+.8*s)
                v=.525+.098*wave+.034*s
                lock('CrownLayer'+t,[(s*.128*sin(a),.168*cos(a),1.016,.18),
                    (s*.272*sin(a+.18),.064+.343*cos(a+.18),.928,.83),
                    (s*.42*sin(a+.13),.041+.483*cos(a+.13),.707+.074*wave,1),
                    (s*.448*sin(a),.048+.502*cos(a),v,.74),
                    (s*.461*sin(a-.20),.048+.528*cos(a-.20),v-.177+.036*wave,.012)],
                    .082+.015*wave,.42,s*.38)
        else:
            # Separate transition locks cross the broad cap, then turn in
            # towards the ear. Stagger their release on opposite sides.
            for j in range(3):
                a=.58+.365*j
                tilt=.07*sin(2.63*j+.6*s)
                lock('Veil'+t,[(s*.116,.134,1.027,.22),
                    (s*.30*sin(a+.23),.056+.324*cos(a+.23),.925,.93),
                    (s*.456*size*sin(a+.16),.042+.53*size*cos(a+.16),.672+tilt,1),
                    (s*.491*size*sin(a),.067+.53*size*cos(a),.426+.59*tilt,.82),
                    (s*.498*size*sin(a-.103),.085+.543*size*cos(a-.103)+(.038 if long else 0),.209+tilt,.45),
                    (s*.485*size*sin(a-.228),.086+.539*size*cos(a-.228)+(.126 if long else 0),.091+tilt,.012)],
                    .065+.007*j,.42,-.63*s,'hair')
            end=-.112 if not long else -.145
            if card['outfit']=='courier':
                end=-.052
            lock('Temple'+t,[(s*.207,-.167,.958,.35),(s*.343,-.189,.765,1),
                (s*.377,-.188,.492,.93),(s*.368,-.226,.227,.78),
                (s*(.345+.018*s),-.283,.036,.51),(s*(.302+.031*s),-.283,end+.033*s,.014)],
                .068,.55,-s*.64)
            if long:
                lock('FrontTress'+t,[(s*.234,-.085,.984,.19),(s*.372,-.126,.705,.92),
                    (s*.419,-.119,.347,1),(s*.426,-.215,.029,.96),(s*.425,-.498-(.074 if card['outfit']=='courier' else 0),-.38,.94),
                    (s*.438,-.558,-.731,.68),(s*.402,-.596,-1.018,.41),
                    (s*(.411+.069*flow),-.563,-1.164+.084*s,.012)],.079,.56,.8*s)
                lock('Tendril'+t,[(s*.361,-.175,.671,.16),(s*.451,-.16,.35,.91),
                    (s*.472,-.268,.036,1.),(s*.439,-.437,-.32,.72),
                    (s*.508,-.507,-.691,.03)],.027,.48,s*.57)

    # Asymmetric bangs emerge from a genuine part, roll across the forehead
    # and break into narrower secondary tips above the animated eyes.
    collection('03   HAIR  |  Fringe')
    h=card['sculpt']['eye_level']
    def front(x,z):
        return .024-.444*sqrt(max(.105,1-(x/.445)**2-((z-.529)/.602)**2))
    if short:
        bangs=[(-.329,-.392,.405,.079),(-.264,-.353,.522,.094),(-.162,-.296,.539,.106),
               (-.057,-.237,.56,.085),(.064,-.089,.530,.063),(.211,.332,.55,.088),
               (.306,.376,.387,.074)]
    else:
        bangs=[(-.356,-.378,.34,.072),(-.268,-.323,.469,.096),(-.199,-.227,.578,.079),
               (-.093,-.156,.58,.087),(.012,-.074,.489,.079),(.132,.092,.544,.074),
               (.228,.278,.566,.085),(.322,.366,.38,.088)]
    for i,(mid,end,z,w) in enumerate(bangs):
        mid*=direction
        end*=direction
        shift=(part-.115)*direction
        root=mid*.44+part*direction*.56
        z+=h+.022*sin(i*3.51+.6)
        if abs(end)<.30 and abs(end)>.08:
            z=max(z,.541+h)
        def p(x,y,d,r):
            return (x,front(x,y)+d,y,r)
        a=.22*mid+.78*root
        b=mid+.24*shift*ease((.37-abs(mid))/.16)
        x=mid*.58+end*.42
        if abs(mid)>.345:
            b=mid*.933
        m=1+.04*sin(i*2.51)
        pts=[(root,-.06,1.018-.14*abs(root),.21),
             (a,-.235+.339*abs(a),1.015-.334*abs(a),.78),
             p(b,.869-.20*abs(b),.009,1.08*m),
             p(x,max(z+.124,.722+.017*sin(i)),-.022,.83*m),
             p(.78*end+.22*mid,z+.063,-.033,.38),
             p(end,z,-.035-.03*flow*sin(i*.94)**2,.014)]
        lock('Sweep' if short else 'Fringe',pts,w,.58,-.38*direction+.195*cos(i),res=6,n=16)
        if i in (1,3,4,6):
            x2=end+direction*(.054 if i%2==0 else -.035)
            lock('FringeTip',[(*pts[2][:3],.18),p(x+.022,.737,-.047,1),
                p(.65*end+.35*x+.029,z+.077,-.069,.68),p(x2,z-.021,-.064,.012)],
                .023,.39,.42,res=5,n=10)
    if short:
        for s,t in SIDES:
            lock('Sideburn'+t,[(s*.316,-.112,.818,.34),(s*.357,-.185,.623,.96),
                 (s*.348,-.186,.466,.7),(s*.332,-.176,.291+.035*s,.012)],.064,.59,.19)
    p=part*direction
    for i in range(2 if short else 1):
        lock('Whorl',[(p,-.023,1.012,.16),(p-.111*direction,-.043,1.105-.017*i,.91),
            (p-(.238+i*.067)*direction,-.065,1.119-.04*i,.59),
            (p-(.446+i*.055)*direction,-.084,1.079-.056*i,.008)],
            .022 if short else .013,.49,.31,guide=(0,-1,0))
