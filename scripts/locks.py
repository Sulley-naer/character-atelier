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
    relief=card.get('relief')
    layers=relief['layering'] if relief else 1.
    bound=card['hair'] in ('pony','chignon')
    short=card['hair']=='swept' or bound
    long=card['hair']=='long'
    volume,flow,part=c['volume'],c['flow'],c['part']
    direction=-1 if part<0 else 1
    part=abs(part)
    size=1+.52*(volume-1)
    # Keep the supporting shell above the scalp while the loose locks vary.
    cap_size=max(.994,min(1.021,size))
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
            x=.392*sin(a)*sin(h)*cap_size*r
            y=.034-(.451 if cf<0 else .430)*cf*sin(h)*cap_size*r
            z=.515+.536*cos(h)*cap_size
            side=max(0.,min(1.,(y+.28)/.36))
            up=max(0.,min(1.,(z-.42)/.3))
            expand=.06*(.26+.74*side)*up
            row.append((x*(1+expand),.034+(y-.034)*(1+expand),
                        C+.515+(z-.515)*(1+.68*expand)))
        rows.append(row[::-1])
    if relief:
        # Carry the hairline up inside the scalp. Capping the non-planar
        # perimeter directly puts a diagonal across the neck on wide builds.
        rim=rows[-1]
        for scale,z_scale in ((.81,.46),(.34,0.)):
            rows.append([(scale*x,.034+scale*(y-.034),C+.515+z_scale*(z-C-.515))
                         for x,y,z in rim])
    crown=grid('Crown',rows,'hair',H,caps=True)
    crown['atelier_role']='hair'
    crown['atelier_lock']='cap'

    def lock(name,pts,w,d=.48,roll=.2,mat='hair',guide=None,res=5,n=14):
        # Use a transported frame and gently steer the ridge away from the skull.
        secondary=name.startswith(('Feather','Veil','FringeTip','CrownLayer','TempleFlare','Tendril'))
        if relief:
            # Sink the origin, let the crown roll into the light gradually.
            # Work from the guide itself so that rebuilding never changes a lock.
            phase=10*pts[1][0]+6*pts[-1][1]+4*pts[-1][2]
            sign=1 if pts[1][0]>=0 else -1
            res+=int(w>=.045)
            n+=4 if w>=.045 else 2
            if secondary:
                w*=.87+.19*(layers-1)
            pts=list(pts)
            x,y,z,r=pts[0]
            pts[0]=(x*.95,.03+(y-.03)*.95,z-.014*max(0,z-.3),r*.39)
            if secondary and z>.72:
                x,y,z,r=pts[1]
                pts[1]=(x*.975,.03+(y-.03)*.973,z-.01,r*.78)
        path=spline([V(p) for p in pts],res)
        if relief:
            # Keep some width on the last bend, then roll it into the tip.
            # Use arc length so a short last segment never becomes a thin wire.
            arc=[0.]
            for a,b in zip(path,path[1:]):
                arc.append(arc[-1]+(b.xyz-a.xyz).length)
            for j,p in enumerate(path):
                f=arc[j]/arc[-1]
                run=(arc[-1]-arc[j])/max(.001,w*volume)
                k=ease((f-.51)/.44)
                length=2.23*relief['taper']*(.89+.14*cos(phase))
                rolloff=min(1.,run/length)**.78
                profile=(.69+.09*sin(phase))*rolloff
                p.w=max(.024,min(1.22,p.w*(1-.62*k)+.62*k*profile))
                if j==len(path)-1:
                    p.w=.024
                if secondary:
                    p.w*=.78+.22*ease(f/.32)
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
            twist=roll*(f-.38)
            if relief:
                twist+=sign*layers*(.14*sin(4.27*f+phase)+.22*ease((f-.64)/.36))
            normal=Quaternion(tangent,twist) @ axis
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
                if relief:
                    # Broad side, narrow side and a shallow channel that
                    # disappears before the free edge. Keep the bottom rounded.
                    k=sign*(.18+.16*sin(4*f+phase))
                    ridge=bump((u-k)/.41)
                    split=bump((u-k+.40*sign)/.159)
                    h=v*(.774+.31*ridge-.138*layers*split if v>0 else .596)
                    h-=.173*u*u+.091*sign*u
                    u+=.081*sign*v*v
                    taper=1-(.18+.32*(relief['taper']-.78))*ease((f-.63)/.35)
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
        if relief:
            ob['atelier_tier']='accent' if secondary else 'primary'
        return ob

    # The occipital mass is divided into unequal sections. Alternating heights
    # and tangent directions break the comb-like silhouette at the nape.
    collection('03   HAIR  |  Occipital')
    edges=[-.16,.034,.238,.462,.644,.859,1.057,1.25,1.465,1.66]
    if bound:
        from gathered import tie
        tie(card,lock)
    if 'bob_layers' in card:
        from bob import build
        build(card,lock)
    for s,t in (() if 'bob_layers' in card else SIDES):
        for i in range(0 if bound else 9):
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
            width=.104+.016*cos(i*1.98)
            if relief:
                # Stagger the break between the deep mass and its outer locks.
                sweep=flow*(.048*sin(1.27*i+.3*s)+.027*wave)
                width*=1+.117*sin(i*2.65+.5*s)
                if short:
                    tip=max(.042,min(.36,.072+.152*sin(a)**2+.052*wave+.021*(i%2)))
                    r=.995+.049*wave
                    main[3:]=[(s*(x+.021*wave),y+.015*wave,.536+.044*wave,.94),
                        (s*(x+.025*wave),y-.021,.421+.17*tip,.79),
                        (s*(x*r+.038*wave),y-.052,tip+.097,.54),
                        (s*(x*r+.029*wave+.036+.55*sweep),max(.111,y-.094+.016*wave),tip,.02)]
                elif long:
                    # The lower guides follow the same falling arc in families.
                    # Leave a continuous fan instead of isolated zigzags.
                    peak=.157*cos(1.64*i+.27*s)+.085*wave
                    tip=-2.28+peak+.311*sin(a)**2
                    fan=x*(1.77+.138*sin(a))+.088*sweep
                    # Alternate restrained tips, drifting outer tufts and a
                    # small number of turned ends. Carry the bend through
                    # several guides so broad locks do not all hook inwards.
                    curl=.5+.5*sin(2.63*i+.59*s)
                    turn=(.019-.116*curl)*flow
                    drift=.04*wave+.057*sin(.87*i+.31*s)
                    main[5:]=[(s*(x*1.21+.035*wave),yy-.068,-.425,1.09),
                        (s*(x*1.44-.031*wave),yy+.067*wave,-.998+.053*wave,1.08),
                        (s*(fan+.063*wave),yy+.096*cos(i+s)+.026,tip+.606,.85),
                        (s*(fan+.081*wave+.83*sweep+.11*turn),yy+.092*wave+.043,tip+.324,.64),
                        (s*(fan+.077*wave+1.23*sweep+.43*turn),yy+.078*wave+.072+.41*drift,tip+.149,.35),
                        (s*(fan+.059*wave+1.48*sweep+turn),yy+.073*wave+.096+drift,tip,.022)]
                else:
                    px,py,pz,r=main[-1]
                    main[-2]=(s*(x*1.065+.023*wave+.36*fan),y-.006,turn,.69)
                    main[-1]=(px-.021*s,py-.012,pz+.019*(1+wave),.02)
                    # A continuous arc from parietal bone to jaw. The old
                    # penultimate guide sometimes rose above the preceding
                    # one, creating a fold and an inward-pointing kink.
                    if 'portrait' in card:
                        turn=card['portrait']['bob_turn']
                        curl=.5+.5*sin(2.19*i-.6*s)
                        tip=-.108+.058*sin(a)**2+.05*wave+.023*s
                        if card['outfit']=='courier':
                            tip+=.097
                        lean=(.032+.041*curl)*turn*flow
                        drift=.025*sin(i*1.33-.3*s)*flow
                        def around(scale,shift,offset,z,weight):
                            radius=x*scale+shift*sin(a)
                            return (s*(radius+offset*cos(a)),y+shift*cos(a)-offset*sin(a),z,weight)
                        main[3:]=[around(1.016,.018+.012*wave,-.022,.537+.03*wave,1.02),
                            around(1.038,.043+.014*wave,drift*.18,.363+.033*wave,.986),
                            around(1.045,.05+.015*wave-.17*lean,.58*drift,.204+tip*.25,.86),
                            around(1.032,.036+.017*wave-.53*lean,drift,.092+tip*.63,.60),
                            around(.994,.024+.021*wave-lean,1.39*drift+.029*turn,tip,.018)]
            lock('BackLock'+t,main,width,.57,.31*wave,'shadow' if i%3==0 else 'hair')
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
                if relief:
                    # Start inside the primary lock, break the silhouette only
                    # after the turn. Give each parting its own release height.
                    if short:
                        pts=pts[:-1]
                        x0,y0,z0,_=pts[-1]
                        pts[-1]=(x0+.021*s,y0+.032,z0+.003,.02)
                    else:
                        for j,(x0,y0,z0,r) in enumerate(pts):
                            f=j/(len(pts)-1)
                            lift=(.021*sin(3.14159*f)-.048*(1-f)**3)*layers
                            pts[j]=(x0+s*lift*sin(a),y0+lift*cos(a),z0+.037*f*f,r)
                lock('Feather'+t,pts,.029 if short else .036,.46,.46*s,'hair',res=4,n=10)
        if relief:
            # Fill the temple under the side part, curving behind the ear.
            lock('TempleBase'+t,[(s*.134,-.058,1.019,.24),
                (s*.303,-.105,.916,.76),(s*.393,-.115,.776,.98),
                (s*.413,-.042,.594,1),(s*.392,.067,.48,.88),
                (s*.398,.148,.352,.58),(s*.374,.201,.234,.019)],
                .119,.51,s*.32,mat='shadow')
        if bound:
            side=card['silhouette']['fringe']
            length=.03+.088*(s*side)
            if card['outfit']=='courier':
                length=max(.04,length)
            lock('SideSweep'+t,[(s*.124,-.078,1.014,.27),(s*.293,-.17,.856,.75),
                (s*.376,-.165,.636,1),(s*.369,-.211,.421,.94),
                (s*.364,-.235,.252,.75),(s*.329,-.25,.149+.55*length,.42),
                (s*(.355+.025*s),-.272,length,.02)],.073,.61,s*.54)
            lock('SideWisp'+t,[(s*.315,-.177,.621,.34),(s*.385,-.221,.441,.94),
                (s*.392,-.231,.286,.84),(s*.381,-.27,.206+.24*length,.62),
                (s*.408,-.283,.127+.41*length,.02)],.029,.51,s*.56)
            lock('Nape'+t,[(s*.165,.23,.584,.48),(s*.244,.315,.344,1),
                (s*.216,.29,.223,.76),(s*.245,.265,.079,.02)],.066,.57,s*.24)
        elif short:
            if relief:
                for i in range(2):
                    h=.789-.129*i
                    lock('TempleFlare'+t,[(s*.212,-.147,h+.171,.19),
                        (s*.342,-.16,h+.123,.81),(s*(.434-.019*i),-.105,h-.016,1),
                        (s*(.458-.023*i),.019,h-.16+.021*s,.78),
                        (s*(.474-.009*i),.16-.014*i,h-.201+.04*s,.52),
                        (s*(.461+.008*s),.256+.031*i,h-.232+.022*s,.02)],
                        (.098,.081)[i],.54,s*.43)
            for i in range(0 if relief else 3):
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
                if relief:
                    v=.51+.075*wave+.036*s
                    lock('CrownLayer'+t,[(s*.141*sin(a),.137*cos(a),1.021,.19),
                        (s*.29*sin(a+.18),.053+.337*cos(a+.18),.949,.84),
                        (s*.42*sin(a+.15),.043+.479*cos(a+.15),.74+.059*wave,1),
                        (s*.457*sin(a+.019),.048+.503*cos(a+.019),v+.024,.83),
                        (s*.451*sin(a-.067),.054+.511*cos(a-.067),v-.097,.56),
                        (s*.446*sin(a-.175),.062+.538*cos(a-.175),v-.194+.019*wave,.02)],
                        .098+.013*wave,.43,s*.47)
                    continue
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
                if relief and long:
                    # Carry a few secondary locks clear of the long curtain.
                    # Vary their release along the shoulder blade.
                    u=.214*s+.04*j
                    lock('Veil'+t,[(s*.102,.123,1.022,.16),
                        (s*.301*sin(a+.251),.045+.344*cos(a+.251),.941,.79),
                        (s*.447*size*sin(a+.18),.044+.514*size*cos(a+.18),.744+tilt,1.),
                        (s*.491*size*sin(a+.054),.068+.569*size*cos(a+.054),.423,.94),
                        (s*.507*size*sin(a-.04),.302+.437*cos(a-.04),.037+tilt,.89),
                        (s*.552*size*sin(a-.145),.706+.213*cos(a),-.341+tilt,.81),
                        (s*.627*size*sin(a-.21),.774+.167*cos(a),-.752+u,.55),
                        (s*.582*size*sin(a-.337),.813+.162*cos(a),-1.002+u,.018)],
                        .075+.009*j,.45,-.74*s)
                    continue
                if 'portrait' in card:
                    # Overlapping sections continue down the same radius.
                    # Keep the wisps close to the main bob in the lower third.
                    a+=.034*s+.047*sin(2*j)
                    def tuft(radius,angle,z,r):
                        return (s*radius*size*sin(angle),.058+1.12*radius*size*cos(angle),z,r)
                    lock('Veil'+t,[(s*.11,.104,1.01,.2),tuft(.296,a+.25,.941,.87),
                        tuft(.444,a+.174,.74+tilt*.63,.99),tuft(.481,a+.102,.546+tilt*.51,.94),
                        tuft(.485,a+.034,.377+tilt,.8),tuft(.468,a-.051,.208+tilt,.58),
                        tuft(.437,a-.113,.065+tilt,.02)],.069+.004*j,.46,-.55*s)
                    continue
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
                scarf=.063 if relief and card['outfit']=='courier' else 0.
                lock('FrontTress'+t,[(s*.234,-.085,.984,.19),(s*.372,-.126,.705,.92),
                    (s*.419,-.119,.347,1),(s*.426,-.215,.029,.96),(s*.425,-.498-(.074 if card['outfit']=='courier' else 0)-.48*scarf,-.38,.94),
                    (s*.438,-.558-scarf,-.731,.68),(s*.402,-.596-.46*scarf,-1.018,.41),
                    (s*(.411+.069*flow),-.563-.23*scarf,-1.164+.084*s,.012)],.079,.56,.8*s)
                lock('Tendril'+t,[(s*.361,-.175,.671,.16),(s*.451,-.16,.35,.91),
                    (s*.472,-.268,.036,1.),(s*.439,-.437,-.32,.72),
                    (s*.508,-.507,-.691,.03)],.027,.48,s*.57)

    # Asymmetric bangs emerge from a genuine part, roll across the forehead
    # and break into narrower secondary tips above the animated eyes.
    collection('03   HAIR  |  Fringe')
    h=card['sculpt']['eye_level']
    def front(x,z):
        return .024-.444*sqrt(max(.105,1-(x/.445)**2-((z-.529)/.602)**2))
    if bound:
        bangs=[(-.302,-.382,.347,.09),(-.251,-.344,.475,.085),(-.161,-.298,.582,.101),
               (-.047,-.217,.574,.086),(.017,-.126,.602,.062),(.107,.198,.599,.088),
               (.194,.287,.533,.088),(.27,.362,.372,.08)]
    elif short:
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
        if 'silhouette' in card:
            bias=card['silhouette']['fringe']
            z+=bias*.067*cos(i*.88)
            end+=.027*bias*direction*sin(i*.53)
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
        if relief:
            lead=.021*sin(1.74*i+.33)*layers
            pts[1]=(a,-.234+.32*abs(a),1.024-.356*abs(a),.65)
            pts[2]=p(b,.864-.20*abs(b),-.006+lead,1.04*m)
            pts[3]=p(x,max(z+.14,.736+.016*sin(i)),-.037+lead,.86*m)
            pts[4]=p(.77*end+.23*mid,z+.073,-.047+.46*lead,.53)
            pts[5]=p(end+direction*.01*sin(i*3),z-.019*flow,-.054-.025*flow*sin(i*.94)**2,.02)
        lock('Sweep' if short else 'Fringe',pts,w,.58,-.38*direction+.195*cos(i),res=6,n=16)
        if i in (1,3,4,6):
            x2=end+direction*(.054 if i%2==0 else -.035)
            lock('FringeTip',[(*pts[2][:3],.18),p(x+.022,.737,-.047,1),
                p(.65*end+.35*x+.029,z+.077,-.069,.68),p(x2,z-.021,-.064,.012)],
                .023,.39,.42,res=5,n=10)
    if short and not bound:
        for s,t in SIDES:
            lock('Sideburn'+t,[(s*.316,-.112,.818,.34),(s*.357,-.185,.623,.96),
                 (s*.348,-.186,.466,.7),(s*.332,-.176,.291+.035*s,.012)],.064,.59,.19)
    p=part*direction
    for i in range(0 if bound else (2 if short else 1)):
        lock('Whorl',[(p,-.023,1.012,.16),(p-.111*direction,-.043,1.105-.017*i,.91),
            (p-(.238+i*.067)*direction,-.065,1.119-.04*i,.59),
            (p-(.446+i*.055)*direction,-.084,1.079-.056*i,.008)],
            .022 if short else .013,.49,.31,guide=(0,-1,0))
