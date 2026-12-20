"""A single clothed-figure foundation, connected from the neck to fingertips and ankles."""
from math import cos,sin,pi
from weave import Net,ease,bump,blend,spine,sleeve_bind,arm_point,mix,TAU

# Horizontal stations in head units. The front of the figure is -Y.
TRUNK=[
    (3.64,.591,.312,.019),(3.77,.577,.325,.011),(3.91,.553,.311,.005),
    (4.05,.502,.291,.003),(4.20,.453,.269,.005),(4.32,.406,.246,.010),
    (4.47,.382,.237,.019),(4.60,.381,.234,.022),(4.72,.399,.243,.022),
    (4.86,.429,.261,.020),(5.00,.462,.286,.010),(5.14,.489,.305,-.002),
    (5.25,.507,.321,-.010),(5.34,.518,.328,-.013),(5.43,.522,.325,-.015),
    (5.515,.527,.318,-.014),(5.60,.529,.302,-.009),(5.677,.532,.285,.003),
    (5.75,.538,.265,.012),(5.815,.548,.239,.018),(5.87,.552,.214,.024),
    (5.918,.532,.194,.024),(5.963,.415,.174,.028),(6.01,.278,.157,.032),
    (6.06,.194,.148,.032),(6.13,.151,.140,.029),(6.22,.138,.136,.023),
    (6.31,.148,.147,.021),(6.405,.168,.162,.019),(6.48,.164,.151,.016)]
LOWER=[
    (.24,.092,.105,.014),(.38,.099,.119,.013),(.46,.099,.114,.015),
    (.55,.089,.109,.018),(.73,.095,.116,.026),(.94,.111,.139,.040),
    (1.13,.137,.164,.044),(1.32,.153,.177,.031),(1.47,.157,.179,.012),
    (1.60,.151,.164,-.008),(1.74,.132,.146,-.029),(1.844,.124,.142,-.041),
    (1.92,.127,.144,-.051),(1.985,.132,.155,-.054),(2.055,.140,.155,-.045),
    (2.14,.145,.151,-.036),(2.26,.159,.172,-.018),(2.45,.179,.200,.003),
    (2.66,.204,.222,.009),(2.88,.230,.249,.017),(3.08,.251,.269,.020),
    (3.235,.265,.276,.022)]
ARM=[
    (.265,.159,.164),(.390,.157,.156),(.54,.139,.143),(.68,.130,.139),
    (.80,.125,.136),(.96,.110,.117),(1.068,.106,.107),(1.14,.109,.108),
    (1.205,.107,.112),(1.276,.111,.110),(1.395,.121,.121),(1.51,.124,.12),
    (1.65,.118,.111),(1.82,.103,.098),(1.953,.091,.087),(2.107,.078,.070),
    (2.212,.074,.061),(2.292,.077,.062),(2.356,.076,.057)]


def trunk_point(z,w,d,cy,a,k):
    s,f=sin(a),cos(a)
    x=w*s
    ax=abs(x)
    # Landmarks affect the broad volume first. Secondary relief stays soft.
    hollow=bump((ax-.11)/.095)*bump((z-5.83)/.075)
    clavicle=bump((z-5.78-.215*ax)/.033)*bump((ax-.238)/.206)
    sternum=bump(x/.058)*bump((z-5.50)/.255)
    ribs=bump((ax-.237)/.19)*bump((z-5.358+.16*ax)/.211)
    abdomen=bump(x/.235)*bump((z-4.26)/.267)
    hip=bump((ax-.373)/.112)*bump((z-4.115+.29*ax)/.159)
    neck=bump((ax-.067-.168*(z-6.04))/.034)*bump((z-6.106)/.21)
    front=.010*clavicle-.010*hollow-.008*sternum+.029*ribs+.017*abdomen+.018*hip+.006*neck
    blade=bump((ax-.315)/.134)*bump((z-5.512)/.231)
    groove=bump(x/.058)*bump((z-5.09)/.831)
    back=.018*blade-.015*groove+.016*bump((ax-.268)/.24)*bump((z-3.70)/.238)
    return (x,cy-d*f-k*f*(front if f>=0 else back),z)


def leg_point(z,w,d,cy,theta,k):
    co,si=cos(theta),sin(theta)
    calf=bump((z-1.426+.105*co)/.246)
    shin=bump((z-1.34)/.475)*bump((co+.12)/.24)
    knee=bump((z-1.984)/.109)*bump(co/.53)
    quad=bump((z-2.62-.31*co)/.43)
    inner=bump((z-2.225+.14*co)/.18)
    x=.343+w*co+k*(.014*calf*co+.012*quad*max(0,co)-.013*inner*max(0,-co))
    y=cy+d*si+k*((.012*shin+.009*quad+.012*knee)*min(si,0)+.013*calf*max(si,0))
    return x,y,z


def hand(net,rim,s,t,c):
    """Continue the 32-edge wrist into a single palm and five jointed digits."""
    from math import atan2
    from figure import palm,digits,mapped,arm
    from mathutils import Vector
    import hand_form
    spec=c.get('hand_form')
    axis=arm(s)[1]
    group='hand'+t
    refined='relief' in c
    def add(p,w,mark):
        return net.add(mapped(p,c,region='arm'),w,mark if refined else None)
    # 12 cells across the knuckles, 4 across the thickness. Opposite edges
    # of each finger web are shared. Keep a side opening for the thumb.
    border=([(0,2),(0,3)]+[(i,4) for i in range(12)]+[(12,j) for j in range(4,0,-1)]
            +[(i,0) for i in range(12,0,-1)]+[(0,0),(0,1)])
    levels=[(.061,.083,.058),(.084,.098,.061),(.119,.113,.063),
            (.162,.127,.062),(.207,.135,.056),(.247,.142,.048),(.291,.143,.039)]
    rows=[]
    old=rim
    for r,(d,w,h) in enumerate(levels):
        row={}
        for i,j in border:
            if i==0 and 0<j<4 and 1<r<4:
                continue
            u,v=i/6-1,j/2-1
            # Fade the rounded wrist into the broad knuckle plane. Thumb
            # pad and little finger pad are of different weights and heights.
            roll=ease((d-.058)/.225)
            x=u*w*(1-(.165-.11*roll)*v*v)
            x+=.019*max(-u,0)**4*bump((d-.187)/.083)
            y=v*h*(1-(.355-.19*roll)*u*u)
            y-=.013*bump((u+.59)/.34)*bump((d-.145)/.084)
            y-=.008*bump((u-.62)/.38)*bump((d-.17)/.091)
            # Raise the metacarpals under the back of the hand. Narrower
            # hollows between them continue into the web of each finger.
            knuckle=cos(pi*(i-1.5)/1.5)
            if refined:
                knuckle*=.63
            y-=.0062*knuckle*bump((d-.261)/.056)*max(0,-v)
            y-=.0036*knuckle*bump((d-.191)/.056)*max(0,-v)
            y+=.010*u*u*roll
            dz=-(.022*abs(u+.21)+.009*u*u)*roll
            if spec:
                x,y,dz=hand_form.metacarpus(u,v,d,w,h,spec)
                if 'palm_form' in c:
                    y+=hand_form.palm_depth(u,v,d,c['palm_form'])
            row[i,j]=add(palm(s,x,y,d+dz),group,('palm',u,v,d))
        rows.append(row)
        ids=[row.get(k) for k in border]
        for i in range(32):
            face=(old[i-1],old[i],ids[i],ids[i-1])
            if None not in face:
                net.faces.append(face)
        old=ids
    end=rows[-1]
    for i in (3,6,9):
        for j in range(1,4):
            a,b=end[i,0],end[i,4]
            pos=list(mix(net.points[a],net.points[b],j/4))
            pos[2]-=.008*c['height_cm']*.01/c['heads']*sin(j*pi/4)
            end[i,j]=net.add(pos,group)
    # Draw successive sections around each phalanx. A flattened cover,
    # narrow creases and fuller distal pads keep the fingertips rounded.
    for digit,(name,points) in enumerate(digits(s,True,spec)):
        thumb=name=='thumb'
        if thumb:
            coords=([(j,1) for j in range(4)]+[(4,r) for r in range(1,4)]
                    +[(j,4) for j in range(4,0,-1)]+[(0,r) for r in range(4,1,-1)])
            last=[rows[r][0,j] for j,r in coords]
            angles=[atan2((r-2.5)/1.5,(j-2)/2) for j,r in coords]
        else:
            coords=([(i,0) for i in range(3)]+[(3,j) for j in range(4)]
                    +[(i,4) for i in range(3,0,-1)]+[(0,j) for j in range(4,0,-1)])
            last=[end[3*digit+i,j] for i,j in coords]
            angles=[atan2((j-2)/2,(i-1.5)/1.5) for i,j in coords]
        bones=[group]+[f'{name}_{i:02}'+t for i in (1,2,3)]
        width=(.033,.034,.0315,.028,.039)[digit]
        knots=(0,.48,.77,1) if not thumb else (0,.41,.75,1)
        def centre(q):
            j=0 if q<knots[1] else 1 if q<knots[2] else 2
            return points[j].lerp(points[j+1],(q-knots[j])/(knots[j+1]-knots[j]))
        sections=[(.19,1.01,.66),(.303,.98,1),(.393,.934,1),(.475,1,.48),
                  (.546,.945,0),(.638,.866,0),(.751,.91,-.47),(.826,.844,-1),
                  (.918,.84,-1),(.986,.743,-1),(1.036,.476,-1),(1.053,.217,-1)]
        if refined:
            # Close support loops across the nail bed, the pad and each joint.
            # Thumb sections are already in thumb coordinates.
            sections=[(.19,1.01,.66),(.29,.978,1),(.375,.927,.958),
                      (.444,.977,.713),(.481,1.006,.488),(.523,.977,.223),
                      (.599,.899,.024),(.679,.876,-.081),(.734,.913,-.303),
                      (.77,.924,-.516),(.807,.88,-.769),(.842,.856,-.94),
                      (.881,.843,-1),(.926,.828,-1),(.968,.790,-1),
                      (1,.722,-1),(1.023,.604,-1),(1.044,.421,-1),(1.056,.203,-1)]
            if thumb:
                sections=[(.426,1.034,.67),(.49,1,.53),(.557,.98,.217),
                          (.628,.915,0),(.698,.901,-.18),(.735,.934,-.39),
                          (.767,.939,-.57),(.818,.90,-.85),(.856,.888,-1),
                          (.886,.884,-1),(.928,.861,-1),(.968,.827,-1),(.998,.746,-1),
                          (1.025,.614,-1),(1.046,.419,-1),(1.059,.191,-1)]
        if spec:
            width=hand_form.WIDTH[digit]
            if thumb:
                sections=[(.419,1.103,0),(.505,1.035,0),(.578,.996,0),(.658,.947,0),
                          (.714,.941,0),(.756,.948,0),(.801,.934,0),(.849,.921,0),
                          (.894,.909,0),(.94,.887,0),(.977,.834,0),(1.006,.708,0),
                          (1.031,.553,0),(1.05,.333,0),(1.06,.161,0)]
            else:
                sections=[(.173,1.025,0),(.27,.977,0),(.36,.932,0),(.425,.945,0),
                          (.475,.97,0),(.525,.948,0),(.593,.897,0),(.667,.861,0),
                          (.728,.859,0),(.77,.866,0),(.82,.835,0),(.869,.816,0),
                          (.915,.801,0),(.961,.76,0),(.996,.694,0),(1.021,.561,0),
                          (1.04,.38,0),(1.051,.185,0)]
        for k,(f,r,wt) in enumerate(sections):
            if thumb and not refined:
                f=.295+.705*f if f<1 else f
                wt=(.69,.52,.18,0,-.13,-.44,-.86,-1,-1,-1,-1,-1)[k]
            if k==0:
                weights=blend(bones[0],bones[1],wt)
            elif wt>0:
                weights=blend(bones[2],bones[1],wt)
            else:
                weights=blend(bones[2],bones[3],-wt)
            radius=.078 if refined else .054
            tangent=(centre(f+radius)-centre(f-radius)).normalized()
            guide=Vector((0,1,0)) if thumb else Vector((s*.959,0,.276))
            ex=(guide-tangent*guide.dot(tangent)).normalized()
            ey=tangent.cross(ex).normalized()
            # The opposing tip can cross the wrist axis. Follow the same
            # handed frame through that point to avoid a half-turn in one ring.
            if thumb and spec:
                ey*=s
            elif ey.dot(axis if thumb else Vector((0,1,0)))<0:
                ey.negate()
            seq=[]
            for a in angles:
                u,v=cos(a),sin(a)
                depth=v*(1.03 if v<0 else .897+.104*u*u)
                # A flatter dorsal tip, small rounded knuckles and a fuller
                # soft pad. Preserve the continuous skin over the last joint.
                cover=bump((f-.944)/.116)
                joint=bump((f-knots[1])/.052)+.61*bump((f-knots[2])/.048)
                if refined:
                    joint*=.66
                side=u*(1+.046*joint-.091*cover)
                depth+=.105*joint*v-.122*cover*min(v,0)**3+.089*cover*max(v,0)
                shaft=centre(f)
                if refined:
                    # Round a hard change of direction without shifting the
                    # skeleton or flattening the pad at the final joint.
                    shaft=shaft*.56+.22*(centre(f+.074)+centre(f-.074))
                    depth+=.042*max(0,v)*bump((f-.655)/.144)
                p=shaft+(ex*side+ey*depth)*(width*r)
                # Map the thumb nail onto its rotated dorsal surface.
                across,dorsal=(.94*v-.341*u,-.94*u-.341*v) if thumb else (u,-v)
                # Preserve the shorter nail bed and narrower free edge on
                # the little finger. Offsets die out before the last joint.
                phase=ease((f-.799)/.065) if refined and not thumb else 0.
                local=f+phase*(.002,-.002,0,.004,0)[digit]
                across*=1+phase*(.022,-.03,.014,.091,0)[digit]
                if spec:
                    sx,sy,across,dorsal,local=hand_form.section(f,u,v,digit,spec)
                    p=shaft+(ex*sx+ey*sy)*(width*r)
                    weights=hand_form.weights(bones,thumb,f,dorsal)
                seq.append(add(p,weights,('thumb' if thumb else 'finger',across,dorsal,local)))
            net.bridge(last,seq)
            last=seq
        net.faces.append(tuple(last))


def body(c):
    from figure import mapped
    from couture import collection,SIDES
    from tailor import bind
    collection('05   FORM  |  Foundation')
    net=Net()
    k=c['construction']['definition']
    def point(p,region):
        return mapped(p,c,region=region)
    joins={}
    pelvis=[]
    for s,t in SIDES:
        ring=None
        for z,w,d,cy in LOWER:
            row=[]
            for j in range(48):
                theta=pi*((j/32-.5)*1.36 if j<=32 else .68+(j-32)*.04)
                x,y,z0=leg_point(z,w,d,cy,theta,k)
                # Ease the lateral thigh into the greater trochanter. Keep
                # the inner seam and the knee centred on the bound skeleton.
                x-=(.026+.093*(c['physique']['thigh']-c['physique']['pelvis']))*ease((z-2.47)/.76)*max(0,cos(theta))**2
                v=(x*s,y,z0)
                row.append(net.add(point(v,'leg'),bind(v),('leg',cos(theta),sin(theta),z)))
            if ring is None:
                net.faces.append(tuple(row[::-1]))
            else:
                net.bridge(ring,row)
            ring=row
        hip=[]
        for j in range(48):
            if j<=32:
                u=pi*j/32
                a,b,h=.592*sin(u),.020-.286*cos(u),3.523+.043*sin(u)**2
            else:
                u=pi*(j-32)/16
                a,b,h=0,.020+.286*cos(u),3.523-.144*sin(u)
            p=(a*s,b,h)
            v=point(p,'torso')
            if j==0 or j>=32:
                v.x=0
                if j not in joins:
                    joins[j]=net.add(v,bind(p))
                hip.append(joins[j])
            else:
                hip.append(net.add(v,bind(p)))
        transition=[]
        for i,j in zip(ring,hip):
            x,y,z=mix(net.points[i],net.points[j],.53)
            transition.append(net.add((x,y,z),bind((x*4,y*4,3.35))))
        net.bridge(ring,transition)
        net.bridge(transition,hip)
        pelvis.extend(hip[:33] if s==1 else hip[31:0:-1])
    # Each armhole cuts a rectangular patch out of the trunk. Both adjacent
    # surfaces share its perimeter vertices, including the axillary fold.
    low,high=13,21
    width=4
    frame=[pelvis]
    for j,(z,w,d,cy) in enumerate(TRUNK):
        if 'relief' in c and j==len(TRUNK)-1:
            z,w,d=6.455,.148,.141
        row=[]
        for i in range(64):
            side=1 if i<=32 else -1
            u=(i-16 if side==1 else 48-i)
            if low<j<high and abs(u)<width:
                row.append(None)
                continue
            a=TAU*i/64
            v=trunk_point(z,w,d,cy,a,k)
            chart=('trunk',w*sin(a),-cos(a),z)
            if z<4.02:
                wt=bind(v)
            elif z>5.84:
                wt=blend('spine_03','neck',ease((z-5.87)/.39))
            else:
                wt=spine(z)
            if abs(u)<=width and low<=j<=high:
                # Rounded socket: lower endpoint at the axilla and an inclined
                # top edge that continues the sloping shoulder.
                if j==low: a=pi*u/16
                elif j==high:a=pi-pi*u/16
                else:a=(1 if u>0 else -1)*(pi/4+(j-low)*pi/16)
                v=mix(v,(side*(.500-.045*cos(a)),.012+.164*sin(a),5.644-.289*cos(a)),.36)
                wt=blend('spine_03','clavicle'+('.L' if side==1 else '.R'),.16+.61*(1-cos(a))*.5)
            row.append(net.add(point(v,'torso'),wt,chart))
        last=frame[-1]
        for i in range(64):
            j2=(i+1)%64
            if low<j<=high and (12<=i<20 or 44<=i<52):
                continue
            net.faces.append((last[i],last[j2],row[j2],row[i]))
        frame.append(row)
    cap=frame[-1]
    if 'relief' in c:
        # A flat return isolates the high-valence pole inside the head.
        # This avoids a radial ripple across the visible neck contour.
        for r,z in ((.124,6.465),(.065,6.465)):
            inset=[]
            for i in range(64):
                a=TAU*i/64
                v=(r*sin(a),.016-.92*r*cos(a),z)
                inset.append(net.add(point(v,'torso'),'neck',('trunk',v[0],-cos(a),z)))
            net.bridge(cap,inset)
            cap=inset
    net.faces.append(tuple(cap))
    skin_faces=set()
    neck_start=min(frame[24])
    skin_faces.update(i for i,f in enumerate(net.faces) if min(f)>=neck_start)
    for s,t in SIDES:
        def corner(j,u):return frame[1+j][(16 if s==1 else 48)+s*u]
        rim=([corner(low,u) for u in range(4)] +
             [corner(j,4) for j in range(low,high)] +
             [corner(high,u) for u in range(4,-4,-1)] +
             [corner(j,-4) for j in range(high,low,-1)] +
             [corner(low,u) for u in range(-4,0)])
        for index,(distance,rx,ry) in enumerate([(.042,.162,.174),(.132,.166,.177),*ARM]):
            row=[]
            for i in range(32):
                a=TAU*i/32
                u,v=-cos(a),sin(a)
                d=distance
                elbow=bump((d-1.205)/.115)
                extensor=bump((d-1.47)/.19)
                bicep=bump((d-.65)/.271)
                if index<4:
                    d-=u*(.163,.118,.051,.016)[index]
                h=arm_point(s,d,rx*u+.010*k*extensor,
                            v*ry+k*(.018*elbow-.012*bicep+.008*v*extensor))
                co=point(h,'arm')
                if index==0:
                    co=mix(net.points[rim[i]],co,.565)
                weights=sleeve_bind(d,t,u if 'relief' in c else None)
                row.append(net.add(co,weights,('arm',u,v,d)))
            net.bridge(rim,row)
            rim=row
        skin_start=len(net.faces)
        hand(net,rim,s,t,c)
        skin_faces.update(range(skin_start-3*32,len(net.faces)))
    # Relax only the armhole transitions, keeping the neck, joint pivots and
    # silhouette anchors of the ribcage intact.
    neighbours=[set() for p in net.points]
    for face in net.faces:
        for i,j in zip(face,face[1:]+face[:1]):
            neighbours[i].add(j)
            neighbours[j].add(i)
    area={i for row in frame[13:24] for j,i in enumerate(row)
          if i is not None and abs(j%32-16)<=7}
    for _ in range(2):
        area.update(j for i in list(area) for j in neighbours[i])
    for _ in range(5):
        old=net.points[:]
        for i in area:
            adj=neighbours[i]
            mean=[sum(old[j][axis] for j in adj)/len(adj) for axis in range(3)]
            net.points[i]=mix(old[i],mean,.59)
    if 'relief' in c:
        # Diffuse only the arm contribution across the socket. A sudden change
        # from zero to full motion forms a spur on the raised axillary fold.
        patch=area|{i for i,(region,u,v,d) in net.landmarks.items()
                    if region=='arm' and d<.46}
        for suffix,side in (('.L',1),('.R',-1)):
            key='upper_arm'+suffix
            mask={i for i in patch if net.points[i][0]*side>0}
            amount=[w.get(key,0.) for w in net.weights]
            for _ in range(11):
                old=amount[:]
                for i in mask:
                    adj=neighbours[i]
                    amount[i]=.21*old[i]+.79*sum(old[j] for j in adj)/len(adj)
            for i in mask:
                if net.landmarks[i][0]=='trunk':
                    amount[i]*=ease((net.landmarks[i][3]-4.93)/.414)
                # Subdivision halves and quarters border weights. Remove
                # diffusion tails before the glTF cutoff can split the poses.
                if amount[i]<.001:
                    amount[i]=0.
                if amount[i]>.999:
                    amount[i]=1.
                rem={b:v for b,v in net.weights[i].items() if b!=key}
                if not rem:
                    rem={'clavicle'+suffix:1.}
                total=sum(rem.values())
                net.weights[i]={b:v*(1-amount[i])/total for b,v in rem.items()}
                net.weights[i][key]=amount[i]
    obj=net.finish('Body','Stocking','body',sub=1,ready=True)
    import bpy
    obj.data.materials.append(bpy.data.materials['skin'])
    for i in skin_faces:
        obj.data.polygons[i].material_index=1
    if 'relief' in c:
        import highform
        highform.build(obj,net.landmarks,c)
    obj['atelier_limits']='Base suit with integrated hands. Ends inside boot and head pieces.'
    return obj
