"""Dense anime portrait. Lids, ink, irises and beauty marks follow one surface."""
from math import sin,cos,sqrt,exp,pi
from bisect import bisect_right
from couture import grid,oval,path,collection,SIDES,H,TAU
from figure import CHIN as C
from portrait import PROFILE


def bell(t):
    return exp(-t*t)


def sections(shape, detail, refined=False):
    # Cubic interpolation through measured levels keeps the jaw and cheek
    # continuous. Keep the original levels for comparing cross sections.
    anchors=[]
    for z,r,y,d in PROFILE:
        jaw=bell((z-.116)/.118)
        chin=bell(z/.085)
        width=1+(shape['jaw']-1)*jaw*.72+(shape['chin']-1)*chin*.79
        width+=(detail['cheeks']-1)*bell((z-.314)/.126)
        width+=.029*detail['jaw_angle']*bell((z-.114)/.09)
        # Bring the lip plane forward smoothly, with a small break under
        # the lower lip. A receding chin must still support the mouth.
        chin_y = .024*chin*detail['chin_depth']
        anchors.append((z,r*width,y-chin_y,d+.017*bell((z-.155)/.097)))
    result=[]
    for i,(a,b) in enumerate(zip(anchors,anchors[1:])):
        p,q=anchors[max(0,i-1)],anchors[min(i+2,len(anchors)-1)]
        h=b[0]-a[0]
        density=340 if refined and a[0]<.39 else 148 if refined and a[0]<.6 else 88
        count=max(3,round(h*density))
        for k in range(count):
            t=k/count
            values=[]
            for j in (1,2,3):
                u=h*(b[j]-p[j])/(b[0]-p[0])
                v=h*(q[j]-a[j])/(q[0]-a[0])
                values.append(a[j]+t*(u+t*(3*(b[j]-a[j])-2*u-v+t*(2*(a[j]-b[j])+u+v))))
            result.append((a[0]+t*h,*values))
    return result+[anchors[-1]]


def animate(o, close, visible=False):
    o.shape_key_add(name='Basis')
    key=o.shape_key_add(name='Blink')
    for v in key.data:
        x,y,z=v.co
        h,depth=close(x,y,z-C,visible)
        v.co.z=C+h
        v.co.y=depth
    for frame,value in [(1,0),(16,0),(19,1),(22,0),(49,0)]:
        key.value=value
        key.keyframe_insert('value',frame=frame)
    return o


def portrait_mesh(c):
    collection('02   FACE  |  Sculpt')
    a,f=c['identity'],c['sculpt']
    detail=c.get('portrait')
    formed='face_form' in c
    covers=c.get('blink_mode')=='occlusion'
    if formed:
        import face_form
    ring=sections(a,f,formed)
    levels=[p[0] for p in ring]
    eye_z=.438+f['eye_level']
    lip_z=.160+f['lip_height']
    gap=.152*a['eye_gap']
    size=c['eye_scale']
    def relief(x,z):
        cheek=bell((abs(x)-.185)/.103)
        eye=bell((abs(x)-gap)/.11)
        tip=.043*a['nose']*bell(x/.045)*bell((z-.299)/.04)
        bridge=.021*f['bridge']*bell(x/.039)*bell((z-.366)/.099)
        orbit=eye*(.006*bell((z-eye_z-.092)/.049)-.007*bell((z-eye_z)/.069))
        mouth=bell(x/.093)*(.008*bell((z-lip_z)/.054)
            +.005*bell((z-lip_z-.012)/.016)+.006*bell((z-lip_z+.014)/.016)
            -.004*bell((z-lip_z+.047)/.024))
        if detail:
            # Round the nasal tip into the bridge and model the alae and
            # the shallow space below the septum in the same editable skin.
            t=detail['nose_tip']
            tip=.038*a['nose']*bell(x/(.05*t))*bell((z-.299)/(.049*t))
            tip+=.009*t*bell((abs(x)-.039)/.023)*bell((z-.281)/.021)
            tip-=.005*bell(x/.054)*bell((z-.248)/.022)
            plane=detail['cheek_plane']
            cheekbone=.011*cheek*bell((z-.324)/.074)-.004*bell((abs(x)-.229)/.063)*bell((z-.242)/.058)
            orbit+=eye*.006*bell((z-eye_z)/.046)-.003*eye*bell((z-eye_z+.055)/.021)
            if formed:
                return face_form.volumes(c,x,z,tip,bridge,orbit,cheekbone)
            mouth+=.004*bell(x/.069)*bell((z-lip_z+.017)/.015)
            mouth-=.002*bell(x/.017)*bell((z-lip_z-.042)/.033)
            return tip+bridge+orbit+mouth*detail['lip_volume']+cheekbone*plane
        return tip+bridge+orbit+mouth+.007*cheek*bell((z-.326)/.085)
    def front(x,z):
        i=max(0,min(len(ring)-2,bisect_right(levels,z)-1))
        lo,hi=ring[i:i+2]
        t=(z-lo[0])/(hi[0]-lo[0])
        r,y,d=[u+(v-u)*t for u,v in zip(lo[1:],hi[1:])]
        return y-(d+relief(x,z))*sqrt(max(0,1-(x/r)**2))
    rows=[]
    for z,r,y,d in ring:
        row=[]
        columns=288 if formed else 144
        for j in range(columns):
            theta=TAU*j/columns
            x=r*sin(theta)
            row.append((x,y-d*cos(theta)-max(0,cos(theta))*relief(x,z),C+z))
        rows.append(row)
    grid('Face',rows,'skin',H)
    def line(name,points,r,mat,depth=.004):
        return path(name,[(x,front(x,z)-depth,C+z,k) for x,z,k in points],
                    r,mat,H,.55,N=8,steps=3)
    def mark(n,x,z,r,m):
        if formed:
            o=oval(n,(x,0,C+z),(r,r*.095,r*.90),m,N=12)
            for p in o.data.vertices:
                p.co.y+=front(p.co.x,p.co.z-C)-.00029
            o.data.update()
            return
        oval(n,(x,front(x,z)-(.0007 if detail else .002),C+z),
             (r,r*(.26 if detail else .64),r*.90),m,N=12)
    # Keep the ink close to the cheek. A shallow common lens gives the
    # stacked, independently editable eye patches less side-view parallax.
    separation=.48*detail['eye_depth'] if detail else 1.
    white_pad=ink_pad=lid_pad=0.
    for s,suffix in SIDES:
        oval('Ear'+suffix,(s*.348,.017,C+.375),(.057,.051,.092),'skin',angle=-s*.16)
        oval('InnerEar'+suffix,(s*.367,-.015,C+.37),(.032,.022,.061),'rose')
        path('Helix'+suffix,[(s*x,y,C+z,k) for x,y,z,k in [
            (.338,-.041,.407,.04),(.36,-.047,.435,.94),(.385,-.037,.414,1),
            (.382,-.038,.368,.78),(.361,-.041,.345,.01)]],.009,'skin')
        width=.111*size
        opening=.064*a['eye_open']*size
        slope=a['eye_tilt']+.005
        curve=f['lid_curve']
        def lid(u,upper):
            cap=max(.0001,1-u*u)**(.75-.19*curve)
            mid=eye_z+slope*u
            if upper:
                return mid+opening*cap*(1.045+.10*u+.13*curve)
            return mid-opening*cap*(.87-.095*u-.045*curve)
        def close(x,y,z,visible):
            u=(abs(x)-gap)/width
            h=eye_z+slope*u-.46*opening*(1-u*u)
            if visible:
                h+=.58*(z-lid(u,True))
                return h,front(x,h)-.021*separation
            if formed:
                # A common closed seam removes tiny glints even in side views.
                if covers:
                    return h,front(x,h)-.0031*separation-white_pad
                return h,front(x,h)-.0075*separation
            # Keep the layers in depth order until they meet the lash.
            depth=max(.002*separation,min(.019*separation,front(x,z)-y))
            return h,front(x,h)-depth
        if covers and s==SIDES[0][0]:
            import eyelid
            white_pad,ink_pad=eyelid.spacing(front,lid,close,gap,width,separation)
            # The rolled rim already bridges the front of the socket. Limit
            # its additional lift to keep the lash close to prominent brows.
            lid_pad=min(.00265,ink_pad)
        def lens(n,centre,rx,rz,d,m,white=False):
            # Each column is clipped against both lids. The iris keeps its
            # own aspect ratio even with narrow, tilted eyelids.
            cx,cz=centre
            rows=[]
            for j in range(11):
                row=[]
                for i in range(41):
                    u=-.9998+i*1.9996/40
                    x=cx+rx*u
                    v=(x-gap)/width
                    low,high=lid(v,False),lid(v,True)
                    if not white:
                        dy=rz*sqrt(1-u*u)
                        low,high=max(low,cz-dy),min(high,cz+dy)
                    if high<=low:
                        low=high-.00001
                    z=low+(high-low)*j/10
                    depth=(d+.005*(1-v*v))*separation*(.60 if covers else 1.)
                    if covers:
                        depth+=white_pad if white else ink_pad
                    row.append((s*x,front(x,z)-depth,C+z))
                rows.append(row if s>0 else row[::-1])
            # Open rectangular patch facing the camera (-Y), no wrapped seam.
            from sample import mesh
            verts=[p for row in rows for p in row]
            targets=None
            if 'gaze_form' in c and not white:
                import gaze
                verts,targets=gaze.project(c,s,n,centre,rx,rz,d,front,C,lid,ink_pad)
                verts=verts.tolist()
            faces=[(p,p+1,p+42,p+41) for j in range(10) for p in range(j*41,j*41+40)]
            obj=animate(mesh(n+suffix,verts,faces,m,H),close)
            if formed:
                face_form.slide(obj,front,C)
                if covers:
                    import eyelid
                    if not white:
                        eyelid.seat(obj,separation)
                    eyelid.sync(obj)
                    if targets:
                        gaze.add(obj,suffix,targets)
        if formed:
            face_form.rims(c,s,suffix,lid,front,close,C,H,lid_pad)
        cx=gap-.006*size
        rz=.065*f['iris']*size
        rx=.053*f['iris']*size
        centre=(cx,eye_z+.005)
        lens('White',(gap,eye_z),width,opening,.003,'Ivory',True)
        lens('Eye',centre,rx,rz,.006,'Ink')
        lens('Iris',centre,rx*.89,rz*.91,.008,'eyes')
        lens('Halo',(cx,eye_z-.28*opening),rx*.78,min(rz*.51,opening*.5),.010,'iris_light')
        lens('Pupil',(cx,eye_z+.08*opening),rx*.43,rz*.64,.012,'Ink')
        # Light comes from the same camera-side direction in both eyes.
        lens('Star',(cx-s*rx*.38,eye_z+.41*opening),rx*.238,opening*.216,.014,'Ivory')
        lens('Glint',(cx+s*rx*.49,eye_z-.34*opening),rx*.13,opening*.115,.015,'Ivory')
        for j in range(3):
            u=(j-1)*.22
            lens('Fleck'+str(j),(cx+rx*u,eye_z-opening*(.61-.08*abs(j-1))),
                 rx*.057,opening*.056,.016,'Ivory')
        def arc(n,u0,u1,upper,r,material,offset=0,visible=False):
            pts=[]
            for i in range(19):
                t=i/18
                u=u0+(u1-u0)*t
                k=.045+sin(pi*t)**.7*(.65+.65*t)
                pts.append((s*(gap+width*u),lid(u,upper)+offset,k))
            o=line(n+suffix,pts,r,material,.022*separation if not offset else .004)
            if not offset:
                animate(o,close,visible)
            else:
                def crease(x,y,z,_):
                    u=(abs(x)-gap)/width
                    h=z-.74*(lid(u,True)-eye_z-slope*u+.46*opening*(1-u*u))
                    return h,front(x,h)-.004
                animate(o,crease)
        if formed:
            face_form.lashes(c,s,suffix,lid,front,close,C,H,lid_pad)
        else:
            arc('Lash',-.999,1,True,.009*size,'Ink',visible=True)
            arc('Waterline',-.84,.99,False,.0033,'Ink')
            arc('Lid',-.68,.77,True,.0025,'Lip',.018)
            wing=[(s*(gap+width*u),lid(u,True)+dz,k) for u,dz,k in
                  [(.70,0,.43),(.91,.003,1), (1.12,.021,.035)]]
            animate(line('Wing'+suffix,wing,.008,'Ink',.021*separation),close,True)
        brow=[]
        for u,delta,k in [(-.85,-.009,.3),(-.54,.004,.93),(.15,.017,1),
                           (.57,.014,.66),(.95,-.003,.03)]:
            z=eye_z+opening+.047+delta+a['brow_angle']*u+f['brow_lift']*s
            brow.append((s*(gap+u*.096),z,k))
        stroke=line('Brow'+suffix,brow,.0085*a['brow_weight'],'shadow')
        if formed:
            face_form.fit_brow(stroke,front,C)
        if c['blush']=='lines':
            for i in range(3):
                x=.191+i*.017
                line('Blush',[(s*x,.307,.02),(s*(x+.008),.32,1),(s*(x+.015),.331,.01)],.003,'rose')
        if c['mark']=='freckles':
            for i,(x,z,r) in enumerate([(.098,.324,.004),(.14,.316,.005),(.174,.338,.005),
                    (.199,.299,.004),(.220,.32,.006),(.243,.339,.0035),(.163,.286,.003)]):
                mark('Freckle',s*(x+s*.006*sin(i)),z+.011*sin(i+s),r,'Lip')
        if c['mark']==('left' if s>0 else 'right'):
            mark('BeautySpot',s*.211,eye_z-.097,.007,'Ink')
    mouth=[]
    for i in range(19):
        u=(i-9)/9
        z=lip_z+(.023 if c['expression']=='smile' else .003)*u*u+f['smirk']*u
        z+=.003*bell((abs(u)-.31)/.23)
        if formed:
            z=face_form.mouth_line(c,u)
        mouth.append((u*.078*a['mouth_width'],z,.045+(1-abs(u)**2)**.72))
    if formed:
        # Reproject the linework after interpolation to keep the ink close
        # even where the lip shape turns sharply.
        def accent(name,pts,r,material,gap):
            obj=line(name,pts,r,material,gap)
            for v in obj.data.vertices:
                v.co.y=front(v.co.x,v.co.z-C)-gap+(v.co.y-front(v.co.x,v.co.z-C)+gap)*.18
            obj.data.update()
        accent('Mouth',mouth,.0035,'Lip',.00134)
        accent('Lip',[(x,face_form.mouth_line(c,x/(.078*a['mouth_width']))-.018,k)
                      for x,k in [(-.033,.02),(-.017,.74),(.003,1),(.021,.71),(.031,.02)]],
               .0023,'rose',.00079)
        accent('Nose',[(.013,.274,.04),(.025,.271,.84),(.038,.272,.025)],.0024,'Lip',.00097)
        return
    line('Mouth',mouth,.0049,'Lip')
    line('Lip',[(-.038,lip_z-.018,.02),(-.014,lip_z-.022,1),(.018,lip_z-.021,.65),(.037,lip_z-.018,.01)],.004,'rose')
    line('Nose',[(.004,.293,.02),(.014,.284,.93),(.024,.283,.04)],.003,'Lip',.002)
