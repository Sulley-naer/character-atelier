"""Opt-in facial volumes in head units. Positive displacement is towards the camera."""
from math import exp,sqrt,cos,sin,pi


def g(t):
    return exp(-t*t)


def mouth_line(card,u):
    f=card['sculpt']
    part=card['face_form']['lip_arch']
    middle=.16+f['lip_height']
    corner=(.023 if card['expression']=='smile' else .003)*u*u+f['smirk']*u
    return middle+corner+part*(.0031*g((abs(u)-.32)/.25)-.00074*g(u/.18))


def volumes(card,x,z,tip,bridge,orbit,cheekbone):
    """Sculpt the face itself so the profile also works without the line meshes."""
    v=card['face_form']
    f=card['sculpt']
    detail=card['portrait']
    a=card['identity']
    eye=.438+f['eye_level']
    t=abs(x)
    b=(t-.152*a['eye_gap'])/.12
    shelf=v['brow_ridge']*g(b)*(.011*g((z-eye-.098)/.051)-.004*g((z-eye-.056)/.041))
    pad=.006*g((t-.164)/.118)*g((z-eye+.1)/.048)
    wing=v['nose_wing']
    # Paired alar bulges with an undercut at the base. The bridge and
    # columella stay continuous across the centre of the mesh.
    nose=tip+bridge+.006*g(x/.071)*g((z-.302)/.085)
    nose+=.007*wing*g((t-.042*wing)/.027)*g((z-.278)/.023)
    nose-=.0062*wing*g((t-.029*wing)/.015)*g((z-.269)/.0085)
    nose-=.004*g((t-.061*wing)/.011)*g((z-.279)/.019)
    nose+=.0035*g(x/.012)*g((z-.267)/.016)
    # A continuous muzzle under two unequal lip volumes. The mouth line
    # follows the crease, including the original smile and asymmetry.
    u=x/(.078*a['mouth_width'])
    y=z-mouth_line(card,max(-1.1,min(1.1,u)))
    envelope=g((abs(u)/.91)**2)
    upper=.0103*(.84+.36*g((abs(u)-.32)/.30))*g((y-.009)/.0128)
    lower=.0142*g((y+.0125)/.0137)*g(u/1.04)
    split=.0083*g(y/.0059)
    corners=.0048*g((abs(u)-.97)/.146)*g(y/.013)
    lips=detail['lip_volume']*envelope*(v['upper_lip']*upper+v['lower_lip']*lower-split)
    lips+=.009*g(u/1.33)*g(y/.051)-corners
    lips-=.005*g(u/.73)*g((y+.039)/.016)
    philtrum=(.0022*g((t-.017)/.012)-.0018*g(t/.013))*g((y-.047)/.028)
    chin=v['chin_pad']*.018*g(x/.111)*g((z-.060)/.055)
    return nose+orbit+shelf+pad+cheekbone*detail['cheek_plane']+chin+lips+philtrum


def fit_brow(obj,front,chin):
    """Keep interpolated sections from crossing a pronounced brow ridge."""
    points=obj.data.vertices
    for i in range(0,len(points),8):
        ring=points[i:i+8]
        x,y,z=(sum(p.co[k] for p in ring)/len(ring) for k in range(3))
        gap=front(x,z-chin)-y
        if gap<.00145 or gap>.006:
            for p in ring:
                p.co.y+=gap-.0036
    obj.data.update()


def lid_rows(side,upper,card,lid,front,close,extra=0.):
    """Paired open and closed points. The outer rim runs back into the skin."""
    a=card['identity']
    width=.111*card['eye_scale']
    gap=.152*a['eye_gap']
    h=card['face_form']['lid_rim']
    depth=.48*card['portrait']['eye_depth']
    rows=[]
    for k in range(9):
        t=k/8
        row=[]
        for i in range(49):
            bound=.9998 if card.get('blink_mode')=='occlusion' else .9985
            u=-bound+2*bound*i/48
            x=side*(gap+width*u)
            end=.106+.894*sqrt(1-u*u)
            z=lid(u,upper)
            shut,_=close(x,front(x,z),z,False)
            length=(.042 if upper else -.035)*h*end
            # Lead with the rolled margin, then match the tangent of the cheek.
            # A return tucked gently into the skin avoids a visible second edge.
            roll=(.0058 if upper else .0046)*depth
            fullness=(.0036 if upper else .0026)*h
            support=(roll*(1+2*t)+fullness*6*t)*(1-t)**2*(.53+.47*end)-.00028*t**3
            z0=z+t*length
            z1=shut+t*length*(1.26 if upper else .88)
            if card.get('blink_mode')=='occlusion':
                from eyelid import cover
                z0,z1,support=cover(t,length,z,shut,depth,end,extra)
            row.append(((x,front(x,z0)-support,z0),(x,front(x,z1)-support,z1)))
        rows.append(row if (side>0)==upper else row[::-1])
    return rows


def rims(card,side,suffix,lid,front,close,chin,bone,extra=0.):
    from sample import mesh
    for upper,label in ((True,'UpperRim'),(False,'LowerRim')):
        rows=lid_rows(side,upper,card,lid,front,close,extra)
        n=len(rows[0])
        open_points=[(x,y,chin+z) for row in rows for (x,y,z),_ in row]
        closed=[(x,y,chin+z) for row in rows for _,(x,y,z) in row]
        faces=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(len(rows)-1) for i in range(n-1)]
        o=mesh(label+suffix,open_points,faces,'skin',bone)
        animated_mesh(o,closed,front,chin,card)


def slide(obj,front,chin):
    """Follow the socket in depth between the two ends of a blink.

    The existing Blink key still controls all projected heights. Two additive
    y-only corrections match the curved skin at the two exported in-betweens.
    No drivers are required in either the editable asset or the exchange file.
    """
    blocks=obj.data.shape_keys.key_blocks
    starts=[tuple(pt.co) for pt in blocks['Basis'].data]
    ends=[tuple(pt.co) for pt in blocks['Blink'].data]
    rays=[]
    for (x,_,z),(_,_,v) in zip(starts,ends):
        z-=chin
        v-=chin
        rays.append((x,z,v,front(x,z),front(x,v)))
    for name,t,peaks in (('SlideEarly',7/27,(17,21)),('SlideLate',20/27,(18,20))):
        key=obj.shape_key_add(name=name,from_mix=False)
        for pt,(x,z,v,a,b) in zip(key.data,rays):
            pt.co.y+=front(x,z+(v-z)*t)-(a+(b-a)*t)
        for f in (1,16,17,18,19,20,21,22,49):
            key.value=float(f in peaks)
            key.keyframe_insert('value',frame=f)


def animated_mesh(o,closed,front,chin,card):
    o.shape_key_add(name='Basis')
    key=o.shape_key_add(name='Blink')
    for point,p in zip(key.data,closed):
        point.co=p
    for frame,value in [(1,0),(16,0),(19,1),(22,0),(49,0)]:
        key.value=value
        key.keyframe_insert('value',frame=frame)
    slide(o,front,chin)
    if card.get("blink_mode")=="occlusion":
        import eyelid
        eyelid.sync(o)


def lashes(card,side,suffix,lid,front,close,chin,bone,extra=0.):
    """Sweep both poses by the same parameter, retaining a real cross section."""
    from couture import grid
    a=card['identity']
    size=card['eye_scale']
    width=.111*size
    gap=.152*a['eye_gap']
    depth=.48*card['portrait']['eye_depth']
    paths=(('Lash',-.9995,.9995,72,'Ink'),('Wing',.694,1.133,24,'Ink'),
           ('Waterline',-.92,.994,56,'Ink'),('Lid',-.69,.80,40,'Lip'))
    for name,start,end,count,mat in paths:
        rows=[]
        closed=[]
        for k in range(count+1):
            t=k/count
            u=start+(end-start)*t
            x=side*(gap+width*u)
            z=lid(u,name!='Waterline')
            shut,_=close(x,front(x,z),z,False)
            taper=.022+.978*sin(pi*t)**.7
            if name=='Lash':
                r=.0092*size*taper*(.60+.71*t)
                y=.020*depth
                y1=.017*depth
                r1=.75*r
            elif name=='Wing':
                # The outer corner follows the eyelid and narrows into the flick.
                r=.0076*size*taper*(1.17-.60*t)
                z=lid(start,True)+(lid(.96,True)+.017-lid(start,True))*t-.008*sin(pi*t)
                shut+=.013*t*t
                y=.019*depth
                y1=.016*depth
                r1=.64*r
            elif name=='Waterline':
                r=.0032*size*taper*(.73+.37*t)
                y=.012*depth
                y1=.008*depth
                r1=.19*r
            else:
                r=.0023*size*taper
                shut+=.021+.24*(z-shut)
                z+=.019
                y=.0057
                y1=.0056
                r1=.72*r
            if card.get('blink_mode')=='occlusion':
                # Keep the lash, waterline and crease in front of the new skin.
                reserve=min(1.,max(0.,(extra-.00165)/.00052))
                y=y1=.0142*depth+extra+reserve*(.0014*depth+.0004)+{'Lash':.0042,'Wing':.0039,
                                        'Waterline':.00265,'Lid':.0031}[name]
                if name in ('Lash','Waterline'):
                    corner=min(1.,sqrt(max(0,1-u*u))/.81)
                    y=y1=y*(.14+.86*corner*corner*(3-2*corner))
            row=[]
            for j in range(12):
                theta=j*pi/6
                # Cross sections have non-zero depth at full closure so the
                # front and back of a stroke never collapse onto each other.
                dz=-side*sin(theta)
                dy=-.29*cos(theta)
                h=z+r*dz
                h1=shut+r1*dz
                row.append((x,front(x,h)-y+r*dy,chin+h))
                closed.append((x,front(x,h1)-y1+r1*dy,chin+h1))
            rows.append(row)
        animated_mesh(grid(name+suffix,rows,mat,bone),closed,front,chin,card)
