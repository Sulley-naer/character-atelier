"""Original stylised rain courier, generated as real meshes. Runs in a fresh Blender worker."""
import bpy as b, math
from math import pi,sin,cos,radians
from mathutils import Vector as V, Quaternion
D=b.data
S=b.context.scene
H='head'
B='spine_03'
def collection(name):
    global col
    col=D.collections.new(name)
    S.collection.children.link(col)
    return col

def rgb(h):
    return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)

def material(n,h,r=.58,m=0):
    x=D.materials.new(n)
    x.use_nodes=True
    x.diffuse_color=rgb(h)
    bs=x.node_tree.nodes.get('Principled BSDF')
    if S.get('atelier_clay'):
        from clay import GREY
        x['atelier_swatch'],x['atelier_roughness'],x['atelier_metallic']=rgb(h),r,m
        x.diffuse_color=GREY
        r,m=.78,0
    for k,v in [('Base Color',tuple(x.diffuse_color)),('Roughness',r),('Metallic',m)]:
        bs.inputs[k].default_value=v
    return x

def mount(o,n,mat,bone):
    o.name='SM_'+n
    o.data.name='Geo_'+o.name
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
    if mat:o.data.materials.append(D.materials[mat])
    for p in o.data.polygons:p.use_smooth=True
    if bone:
        o.parent=next(obj for obj in S.objects if obj.type=='ARMATURE')
        o.modifiers.new('Skin','ARMATURE').object=o.parent
        if isinstance(bone,str):
            o.vertex_groups.new(name=bone).add(list(range(len(o.data.vertices))),1,'REPLACE')
        else:
            groups={}
            for v in o.data.vertices:
                for k,w in bone(v.co).items():
                    if w<=1e-6:continue
                    if k not in groups:groups[k]=o.vertex_groups.new(name=k)
                    groups[k].add([v.index],w,'REPLACE')
    return o

def ball(n,p,scale,mat,bone=H,rot=(0,0,0),seg=28):
    b.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,location=(0,0,0))
    o=b.context.object
    from mathutils import Euler
    R=Euler(rot).to_matrix()
    for v in o.data.vertices:v.co=V(p)+R@V([a*c for a,c in zip(v.co,scale)])
    return mount(o,n,mat,bone)

def mesh(n,verts,faces,mat,bone=H,sub=0):
    m=D.meshes.new(n)
    m.from_pydata(verts,[],faces)
    m.update()
    o=b.data.objects.new(n,m)
    mount(o,n,mat,bone)
    if sub:
        x=o.modifiers.new('Smooth','SUBSURF')
        x.levels=x.render_levels=sub
    return o

def loft(n,rows,mat,bone=H,sub=1,N=36,orient=None):
    verts=[]
    for x,y,z,a,c in rows:
        for j in range(N):
            q=2*pi*j/N
            v=V((a*cos(q),c*sin(q),0))
            verts.append(V((x,y,z))+(orient@v if orient else v))
    faces=[(i*N+j,i*N+(j+1)%N,(i+1)*N+(j+1)%N,(i+1)*N+j) for i in range(len(rows)-1) for j in range(N)]
    faces.extend([tuple(reversed(range(N))),tuple(range(len(verts)-N,len(verts)))])
    return mesh(n,verts,faces,mat,bone,sub)

def tube(n,pts,r,mat,bone=H):
    cu=D.curves.new(n,'CURVE')
    cu.dimensions='3D'
    cu.bevel_depth=r
    cu.bevel_resolution=3
    cu.resolution_u=8
    cu.use_fill_caps=True
    sp=cu.splines.new('BEZIER')
    sp.bezier_points.add(len(pts)-1)
    for v,p in zip(sp.bezier_points,pts):
        v.co=p[:3]
        v.handle_left_type=v.handle_right_type='AUTO'
        if len(p)>3:v.radius=p[3]
    o=D.objects.new(n,cu)
    col.objects.link(o)
    ev=o.evaluated_get(b.context.evaluated_depsgraph_get())
    m=D.meshes.new_from_object(ev)
    D.objects.remove(o,do_unlink=True)
    return mount(D.objects.new(n,m),n,mat,bone)

def band(n,z,a,c,h,mat,bone=B,x=0,y=0):
    return loft(n,[(x,y,z+h*t,a*k,c*k) for t,k in [(-.5,.94),(-.49,1),(-.36,1.01),(.36,1.01),(.49,1),(.5,.94)]],mat,bone)

def arm_points(s):
    a=V((s*.295,0,1.623))
    v=V((s*.61,-.125,-.783)).normalized()
    return a,v

def make_rig():
    collection('01   RIG   |   Mio')
    ar=D.armatures.new('Courier.FK')
    rig=D.objects.new('ARM_Mio',ar); col.objects.link(rig)
    b.context.view_layer.objects.active=rig
    rig.select_set(True)
    b.ops.object.mode_set(mode='EDIT')
    def bone(n,a,c,parent=None):
        x=ar.edit_bones.new(n)
        x.head=a;x.tail=c
        if parent:x.parent=ar.edit_bones[parent]
    bone('root',(0,0,0),(0,0,.95))
    bone('spine_01',(0,0,.95),(0,0,1.21),'root')
    bone('spine_02',(0,0,1.21),(0,0,1.44),'spine_01')
    bone(B,(0,0,1.44),(0,0,1.68),'spine_02')
    bone('neck',(0,0,1.68),(0,0,1.86),B)
    bone(H,(0,0,1.86),(0,0,2.61),'neck')
    for s,t in ((1,'.L'),(-1,'.R')):
        a,v=arm_points(s)
        bone('clavicle'+t,(0,0,1.62),a,B)
        bone('upper_arm'+t,a,a+v*.33,'clavicle'+t)
        bone('forearm'+t,a+v*.33,a+v*.643,'upper_arm'+t)
        bone('hand'+t,a+v*.643,a+v*.82,'forearm'+t)
        x=s*.166
        bone('thigh'+t,(x,0,1.06),(x,-.03,.63),'root')
        bone('shin'+t,(x,-.03,.63),(x,0,.215),'thigh'+t)
        bone('foot'+t,(x,0,.215),(x,-.15,.10),'shin'+t)
        bone('toe'+t,(x,-.15,.10),(x,-.25,.10),'foot'+t)
    b.ops.object.mode_set(mode='OBJECT')
    ar.display_type='STICK'
    S.frame_start=1;S.frame_end=49;S.render.fps=24
    for f,amount in [(1,0),(13,.48),(25,1),(37,.48),(49,0)]:
        for n,axis,ang in [('upper_arm.L',(0,1,0),-41),('forearm.L',(0,1,0),-45),('forearm.R',(1,0,0),-8),(H,(0,0,1),9)]:
            p=rig.pose.bones[n];m=p.bone.matrix_local.to_quaternion()
            p.rotation_quaternion=m.inverted()@Quaternion(axis,radians(ang*amount))@m
            p.keyframe_insert('rotation_quaternion',frame=f)
    rig.animation_data.action.name='Mio_Wave'
    for f,n in [(1,'Rest'),(13,'Lift'),(25,'Wave'),(37,'Lower'),(49,'Restored')]:
        S.timeline_markers.new(n,frame=f)
    S.frame_set(1)
    rig.select_set(False)

def blink(obj):
    obj.shape_key_add(name='Basis')
    k=obj.shape_key_add(name='Blink')
    for p in k.data:
        original=p.co.z
        p.co.z=2.242+(original-2.242)*.05
        if obj.name.startswith('SM_Lash'):
            p.co.y-=.015
            p.co.z=2.241+2.9*(abs(p.co.x)-.24)**2+.60*(original-2.38)
        else: p.co.y+=.095
    for f,x in [(1,0),(16,0),(19,1),(22,0),(49,0)]:
        k.value=x;k.keyframe_insert('value',frame=f)

def head():
    collection('02   FACE   |   Blink')
    ball('Face',(0,0,2.315),(.646,.548,.595),'Porcelain',seg=64)
    for s,t in ((1,'.L'),(-1,'.R')):
        ball('Ear'+t,(s*.614,0,2.239),(.09,.070,.115),'Porcelain')
        ball('EarRose'+t,(s*.65,-.053,2.24),(.035,.018,.060),'Rose')
        x=s*.225
        for n,y,z,w,d,h,m in [
            ('Eye',-.507,2.277,.083,.034,.121,'Ink'),
            ('Iris',-.534,2.254,.061,.018,.083,'Lagoon'),
            ('Pupil',-.55,2.281,.046,.012,.067,'Ink'),
            ('Catch',-.564,2.319,.021,.008,.024,'Milk'),
            ('Spark',-.551,2.215,.009,.006,.011,'Milk')]:
            blink(ball(n+t,(x+(-.017 if n=='Catch' else .019 if n=='Spark' else 0),y,z),(w,d,h),m,rot=(0,0,s*.31)))
        blink(tube('Lash'+t,[(s*.154,-.536,2.35,.4),(s*.226,-.53,2.39,1),(s*.30,-.482,2.36,1),(s*.342,-.467,2.385,.1)],.017,'Ink'))
        tube('Brow'+t,[(s*.146,-.514,2.46,.25),(s*.219,-.485,2.484),(s*.302,-.431,2.47,.15)],.013,'Walnut')
        ball('Blush'+t,(s*.341,-.443,2.164),(.084,.011,.033),'Rose',rot=(.20,0,s*.49))
        for j in range(3):
            ball('Freckle'+t,(s*(.32+j*.029),-.463+j*.014,2.17+(j%2)*.013),(.008,.009,.008),'Coral',seg=12)
    tube('Smile',[(-.074,-.511,2.117,.3),(0,-.519,2.096),(.074,-.511,2.117,.3)],.011,'Walnut')
    ball('Nose',(0,-.536,2.198),(.022,.018,.016),'Peach')
    collection('03   HAIR   |   Cloud')
    ball('Bob',(0,.158,2.36),(.718,.584,.664),'Frost',seg=56)
    for s,t in ((1,'.L'),(-1,'.R')):
        for j in range(4):
            x=.558+.033*j
            loft('Lock'+t,[(s*a,y+.141*j,z+.027*j,w,d) for a,y,z,w,d in [
             (.465,-.28,1.874,.005,.008),(.568,-.293,1.955,.084,.07),(.633,-.262,2.163,.103,.13),
             (.606,-.253,2.458,.124,.147),(.49,-.195,2.699,.16,.177),(.276,-.16,2.883,.124,.139)]],'Snow' if j<2 else 'Frost',sub=2,N=16)
    for j,(end,top,height,w) in enumerate([(-.545,-.36,2.285,.13),(-.435,-.20,2.426,.16),(-.241,-.08,2.548,.151),(-.098,.22,2.362,.19),(.13,.31,2.515,.122),(.39,.355,2.417,.143),(.53,.455,2.324,.096)]):
        rows=[]
        for f,k in [(0,.018),(.12,.46),(.33,.93),(.61,1),(.87,.90),(1,.4)]:
            x=end+(top-end)*f**1.4
            z=height+(2.938-height)*f
            y= -.565*math.sqrt(max(.11,1-(x/.73)**2-((z-2.33)/.72)**2))-.03-(.054 if j==3 else 0)
            rows.append((x,y,z,w*k,.121*k))
        loft('Fringe',rows,'Snow',sub=2,N=16)
    collection('04   BERET   |   Sunshower')
    ball('Beret',(0.048,.024,2.847),(.762,.663,.336),'Saffron',rot=(0,-.105,0),seg=64)
    band('HatEdge',2.711,.694,.592,.095,'Honey',H)
    ball('Stem',(.129,.03,3.18),(.062,.061,.053),'Honey')
    for x,z,k in [(-.47,2.90,-.66),(-.345,2.958,.71)]:
        ball('LeafPin',(x,-.534,z),(.047,.032,.094),'Pine',rot=(0,k,0))
    ball('Pin',(-.405,-.57,2.855),(.041,.024,.041),'Brass')
    for i in range(3):
        ball('Stitch',(.407+.032*i,-.548+.017*i,2.782+.037*i),(.018,.021,.012),'Milk',seg=16)

def sleeve(s,t,layer):
    a,v=arm_points(s)
    rot=V((0,0,1)).rotation_difference(-v)
    def weights(p):
        w=max(0,min(1,((p-a).dot(v)-.23)/.2))
        return {'upper_arm'+t:1-w,'forearm'+t:w}
    def piece(n,prof,mat,bind=weights):
        return loft(n+t,[(*(a+v*r),w,w) for r,w in reversed(prof)],mat,bind,2,24,rot)
    if layer:
        piece('RainSleeve',[(-.105,.038),(-.071,.125),(.049,.165),(.24,.157),(.333,.143),(.369,.148),(.49,.15),(.557,.159),(.574,.145)],'Ocean')
        piece('Cuff',[(.54,.147),(.541,.166),(.55,.174),(.663,.174),(.668,.155)],'SharedTrim','forearm'+t)
        for a0 in [.541,.659]:
            b.ops.mesh.primitive_torus_add(major_segments=48,minor_segments=12,major_radius=.168,minor_radius=.010)
            ring=b.context.object
            for p in ring.data.vertices:p.co=a+v*a0+rot@p.co
            mount(ring,'Piping'+t,'Honey','forearm'+t)
    else:
        piece('ShirtSleeve',[(-.07,.037),(-.046,.10),(.04,.122),(.18,.116),(.317,.105),(.42,.114),(.6,.114),(.622,.096)],'Milk')
        piece('Knit',[(.586,.113),(.594,.12),(.666,.105),(.671,.093)],'Apricot','forearm'+t)
        ball('Hand'+t,a+v*.729,(.096,.093,.134),'Porcelain','hand'+t,rot=(0,-s*.66,0))
        ball('Thumb'+t,a+v*.715+V((-s*.071,-.05,0)),(.042,.047,.066),'Porcelain','hand'+t)

def base():
    for n,h,r,m in [('Ink','172438',.31,0),('Walnut','64383a',.6,0),('Peach','f0a07d',.6,0),('Rose','ff9984',.65,0),('Coral','d4674e',.59,0),
    ('Lagoon','219b9e',.3,0),('Porcelain','ffd1ad',.57,0),('Snow','f8f6ed',.46,0),('Frost','ccdce2',.54,0),
    ('Milk','fff3d7',.66,0),('Pine','10494c',.44,0),('Ocean','15787e',.54,0),('Night','1b3650',.64,0),
    ('Saffron','ffb52d',.62,0),('Honey','dd7022',.47,0),('Apricot','f27846',.6,0),('SharedTrim','984529',.12,.29),
    ('Brass','ffc359',.3,.65),('Boot','633b35',.38,0),('Stage','d9e3dc',.87,0),('Plinth','fff3dc',.55,0)]:
        material(n,h,r,m)
    make_rig()
    head()
    collection('05   BASE   |   Knit and boots')
    loft('Sweater',[(0,0,z,x,y) for z,x,y in [(.936,.387,.279),(.975,.393,.285),(1.053,.365,.27),(1.161,.323,.235),(1.36,.294,.217),(1.588,.369,.234),(1.695,.302,.18),(1.732,.128,.123)]],'Milk',B,2)
    band('Waist',1.145,.354,.262,.113,'SharedTrim')
    band('ShirtHem',.972,.395,.292,.063,'Saffron')
    ball('Neck',(0,0,1.743),(.17,.144,.172),'Porcelain','neck')
    band('Scarf',1.719,.338,.281,.15,'Apricot')
    ball('Tie',(-.164,-.224,1.658),(.104,.081,.074),'Apricot',B)
    loft('KnotTail',[(-.252,-.313,1.409,.008,.008),(-.244,-.318,1.454,.073,.025),(-.18,-.343,1.565,.068,.031),(-.164,-.275,1.665,.06,.028)],'Apricot',B)
    for z in [1.493,1.367,1.242]:ball('Button',(0,-.224,z),(.025,.021,.025),'Pine',B)
    for s,t in ((1,'.L'),(-1,'.R')):
        sleeve(s,t,False)
        x=s*.166
        ball('Shorts'+t,(x,0,.933),(.163,.186,.209),'Night','thigh'+t)
        band('ShortHem'+t,.807,.158,.181,.086,'Night','thigh'+t,x)
        loft('Stocking'+t,[(x,0,z,r,r) for z,r in [(.19,.081),(.415,.092),(.62,.119),(.872,.117)]],'Milk',lambda p:{'thigh'+t:max(0,min(1,(p.z-.575)/.11)),'shin'+t:1-max(0,min(1,(p.z-.575)/.11))})
        for z in [.655,.703]:band('Stripe'+t,z,.119,.119,.024,'Ocean','thigh'+t,x)
        loft('Boot'+t,[(x,0,z,r,r) for z,r in [(.08,.146),(.228,.136),(.353,.141),(.431,.158)]],'Saffron','shin'+t)
        band('BootTop'+t,.421,.159,.162,.056,'Honey','shin'+t,x)
        ball('Shoe'+t,(x,-.065,.139),(.154,.245,.123),'Saffron','foot'+t)
        band('Sole'+t,.054,.159,.255,.087,'Boot','foot'+t,x,-.066)
        ball('BootStud'+t,(x+s*.143,-.049,.343),(.022,.026,.026),'Brass','shin'+t)
    collection('90   STUDIO   |   Lights')
    band('Stand',-.054,1.06,1.06,.128,'Plinth',None)
    band('BaseRing',-.106,1.063,1.063,.023,'Pine',None)
    b.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.127))
    mount(b.context.object,'Floor','Stage',None)
    studio()
    S.frame_set(1)

def coat():
    collection('06   COAT   |   Toggle this collection')
    loft('Raincoat',[(0,0,z,x,y) for z,x,y in [(.847,.410,.301),(.852,.443,.329),(.88,.452,.329),(.97,.435,.326),(1.33,.363,.279),(1.57,.396,.287),(1.662,.344,.234),(1.69,.255,.197)]],'Ocean',B,2)
    ball('Hood',(0,.234,1.50),(.327,.161,.219),'Pine',B)
    tube('HoodTrim',[(-.285,.319,1.548),(0,.398,1.472),(.285,.319,1.548)],.013,'Saffron',B)
    band('HemBorder',.897,.452,.335,.026,'Saffron')
    band('Belt',1.171,.407,.307,.084,'SharedTrim')
    for s,t in [(1,'.L'),(-1,'.R')]:
        sleeve(s,t,True)
        ball('Collar'+t,(s*.133,-.252,1.588),(.153,.041,.085),'Pine',B,(0,-s*.43,0))
        tube('Pocket'+t,[(s*.223,-.285,1.077),(s*.305,-.227,1.012)],.017,'Pine',B)
    tube('StormFlap',[(0,-.333,.906),(0,-.33,1.01),(0,-.307,1.17),(0,-.283,1.38),(0,-.28,1.58)],.012,'Pine',B)
    for z,y in [(1.465,-.285),(1.32,-.292),(1.172,-.313),(1.027,-.335)]:
        ball('BrassButton',(0,y,z),(.037,.023,.037),'Brass',B)
    S.frame_set(1)

def studio():
    S.render.engine='CYCLES'
    from blender_compat import cpu_denoising
    S.cycles.device='CPU'
    S.cycles.samples=8
    S.cycles.use_denoising=cpu_denoising()
    S.cycles.max_bounces=4;S.cycles.seed=39
    S.render.resolution_percentage=100
    S.render.resolution_x=640;S.render.resolution_y=720
    S.render.image_settings.file_format='PNG'
    S.view_settings.view_transform='AgX'
    S.view_settings.look='AgX - Medium High Contrast'
    S.world=D.worlds.new('Morning')
    S.world.use_nodes=True
    S.world.node_tree.nodes.get('Background').inputs[0].default_value=(.72,.82,1,1)
    S.world.node_tree.nodes.get('Background').inputs[1].default_value=.48
    for n,p,w,d,c in [('Window',(-3,-4,6),535,3.5,(1,.88,.74)),('Softbox',(3.5,-2.6,3.5),218,1.45,(.72,.91,1)),('Rim',(1.7,3.3,4.8),605,2.3,(1,.94,.78))]:
        light=D.lights.new(n,'AREA')
        light.energy=w;light.size=d;light.color=c
        o=D.objects.new(n,light);col.objects.link(o);o.location=p
        o.rotation_euler=(V((0,0,1.5))-o.location).to_track_quat('-Z','Y').to_euler()
    cam=D.objects.new('Camera',D.cameras.new('Portrait'));col.objects.link(cam);S.camera=cam
    view('hero')
    for screen in D.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.region_3d.view_perspective='CAMERA'
                space.overlay.show_overlays=False
                space.shading.color_type='MATERIAL'
                space.shading.light='STUDIO'
                for opt in ['show_cavity','show_object_outline']:
                    setattr(space.shading,opt,False)

def view(mode):
    target,angle,scale,el={'hero':((0,0,1.55),15,3.85,.18),'front':((0,0,1.55),0,3.85,.115),'side':((0,0,1.55),75,3.85,.13),'back':((0,0,1.55),165,3.85,.13),'cuff':((.656,-.08,1.134),12,.677,.095)}[mode]
    cam=S.camera;cam.data.type='ORTHO';cam.data.ortho_scale=scale
    cam.location=V(target)+V((sin(radians(angle))*7,-cos(radians(angle))*7,el*7))
    cam.rotation_euler=(V(target)-cam.location).to_track_quat('-Z','Y').to_euler()
