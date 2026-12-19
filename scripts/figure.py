"""Adult anime figure rig. Rest-space unit is chin-to-crown length, Z up."""
from math import radians
import bpy as b
from mathutils import Matrix, Vector as V, Quaternion as Q
import sample as core
from couture import X,Y,Z,H,B,S,D,SIDES,collection

CHIN=6.25
HIP=3.74
WRIST=2.31
ELBOW=1.20
PALM=.345
FINGERS=('index','middle','ring','little','thumb')


def dimensions(c):
    # Chest and leg lengths change independently of the head.
    total=c['heads']
    leg=(HIP+(total-7.25)*.60)/HIP
    if 'physique' in c:
        leg*=c['physique']['inseam']
    top=(total-1-HIP*leg)/(CHIN-HIP)
    return leg,top,c['height_cm']*.01/total


def mapped(p,c,head=False,region="torso"):
    x,y,z=p
    leg,top,unit=dimensions(c)
    if head:
        return V((x,y,z+c['heads']-7.25))*unit
    if 'physique' in c:
        from anatomy import form
        x,y,z=form(p,c,region)
        # Lengthen the legs below the pelvis, never deform the boot sole.
        if region=='arm':
            shoulder_z=5.847-c['physique']['shoulder_drop']
            z=HIP*leg+(shoulder_z-HIP)*top+(z-shoulder_z)*c['heads']/7.25
        elif z<HIP:
            z+=max(0,z-.38)*HIP*(leg-1)/(HIP-.38)
        else:
            z=HIP*leg+(z-HIP)*top
        return V((x*c['width_scale'],y,z))*unit
    # Use one continuous map for skin, clothes and joint centres. Keep the
    # hanging arms displaced with their shoulders, without widening fingers.
    shape=c['identity']
    def ramp(t):
        t=max(0,min(1,t))
        return t*t*(3-2*t)
    outer=ramp((abs(x)-.62)/.37)*ramp((z-2.73)/.36)
    neck=ramp((z-5.89)/.16)*(1-outer)
    shoulder=ramp((z-4.59)/1.07)
    waist=ramp((z-3.58)/.66)*(1-shoulder)
    k=shoulder*(shape['shoulders']-1)+waist*(shape['waist']-1)
    mid=k*(1-neck)+(shape['neck']-1)*neck
    x=x*(1+mid*(1-outer))+(.77 if x>0 else -.77)*outer*(shape['shoulders']-1)
    y*=1+.42*mid*(1-outer)
    z=z*leg if z<HIP else HIP*leg+(z-HIP)*top
    return V((x*c['width_scale'],y,z))*unit


def fit(c):
    unit=dimensions(c)[2]
    tr=Matrix.Diagonal((unit,unit,unit,1.))
    tr.translation.z=(c['heads']-7.25)*unit
    for obj in list(S.objects):
        if obj.type!='MESH' or not obj.find_armature():
            continue
        # glTF bakes subdivision in rest space, then applies skin weights.
        # Match that order in the editable rig, especially at bent elbows.
        if [m.type for m in obj.modifiers]==['ARMATURE','SUBSURF']:
            obj.modifiers.move(1,0)
        if obj.get('atelier_fitted'):
            continue
        if H in obj.vertex_groups:
            obj.data.transform(tr,shape_keys=True)
        else:
            groups=[g.name.split('.')[0] for g in obj.vertex_groups]
            region='torso'
            if any(g in ('thigh','shin','foot','toe') for g in groups):
                region='leg'
            elif obj.users_collection[0].name.startswith('07 '):
                region='arm'
            for v in obj.data.vertices:
                v.co=mapped(v.co,c,region=region)
        obj.data.update()


def arm(s):
    return V((s*.702,.005,5.847)), V((s*.276,-.065,-.959)).normalized()


def palm(s,u,v,d):
    a,axis=arm(s)
    side=V((s*.959,0,.276)).normalized()
    # Fingers curl toward the palm. Thumb faces the body in the resting pose.
    return a+axis*(WRIST+d)+side*u+Y*v


def digits(s,constructed=False):
    for i,n in enumerate(FINGERS):
        if i==4 and constructed:
            yield n,[palm(s,u,v,d) for u,v,d in [(-.082,-.005,.119),(-.188,-.031,.184),
                    (-.226,-.077,.273),(-.233,-.096,.344)]]
        elif i==4:
            yield n,[palm(s,u,v,d) for u,v,d in [(-.089,-.004,.118),(-.165,-.035,.204),
                                                 (-.197,-.083,.276),(-.203,-.103,.329)]]
        else:
            u=(i-1.52)*.069
            start=.298-.018*abs(i-1)
            length=(.288,.318,.303,.235)[i]
            yield n,[palm(s,u*(1+f*.5),.06*f*f-.009,start+f*length) for f in (0,.48,.77,1)]


def rig(c):
    collection('01   RIG  |  '+c['name'])
    ar=D.armatures.new('Atelier.Anime.FK')
    obj=D.objects.new('ARM_'+c['name'],ar)
    core.col.objects.link(obj)
    b.context.view_layer.objects.active=obj
    obj.select_set(True)
    b.ops.object.mode_set(mode='EDIT')
    def bone(n,a,end,parent=None):
        x=ar.edit_bones.new(n)
        region='torso'
        if n.endswith(('.L','.R')):
            region='leg' if n.split('.')[0] in ('thigh','shin','foot','toe') else 'arm'
        x.head=mapped(a,c,n==H,'torso' if n.startswith('clavicle') else region)
        x.tail=mapped(end,c,n in (H,'neck'),region)
        if parent:
            x.parent=ar.edit_bones[parent]
    bone('root',(0,0,0),(0,0,HIP))
    bone('spine_01',(0,0,HIP),(0,0,4.47),'root')
    bone('spine_02',(0,0,4.47),(0,0,5.15),'spine_01')
    bone(B,(0,0,5.15),(0,0,5.91),'spine_02')
    bone('neck',(0,0,5.91),(0,0,6.37),B)
    bone(H,(0,0,6.37),(0,.024,7.13),'neck')
    for s,t in SIDES:
        a,v=arm(s)
        bone('clavicle'+t,(0,0,5.807),a,B)
        bone('upper_arm'+t,a,a+v*ELBOW,'clavicle'+t)
        bone('forearm'+t,a+v*ELBOW,a+v*WRIST,'upper_arm'+t)
        bone('hand'+t,a+v*WRIST,palm(s,0,0,PALM),'forearm'+t)
        for name,pts in digits(s,'construction' in c):
            parent='hand'+t
            for i in range(3):
                n=f'{name}_{i+1:02}'+t
                bone(n,pts[i],pts[i+1],parent)
                parent=n
        x=s*.343
        bone('thigh'+t,(x,0,HIP),(x,-.055,1.985),'root')
        bone('shin'+t,(x,-.055,1.985),(x,.015,.341),'thigh'+t)
        bone('foot'+t,(x,.015,.341),(x,-.38,.121),'shin'+t)
        bone('toe'+t,(x,-.38,.121),(x,-.676,.118),'foot'+t)
    b.ops.object.mode_set(mode='OBJECT')
    ar.display_type='STICK'
    S.frame_start,S.frame_end,S.render.fps=1,49,24
    for f,k,w in [(1,0,0),(9,.38,0),(16,.94,-.72),(19,1,-.12),(23,1,1),(29,1,-1),(34,.93,.8),(41,.45,0),(49,0,0)]:
        rotations={'upper_arm.R':Q(X,radians(-27*k))@Q(Y,radians(33*k)),
                   'forearm.R':Q(Y,radians(103*k+6*w)),
                   'hand.R':Q(Y,radians(16*k+12*w)),
                   'forearm.L':Q(X,radians(-8*k)),H:Q(Z,radians(-5*k))@Q(Y,radians(-3.8*k))}
        for i,n in enumerate(FINGERS[:4]):
            rotations[n+'_02.R']=Q(X,radians((1-k)*(6+i*3)))
        for n,q in rotations.items():
            p=obj.pose.bones[n]
            basis=p.bone.matrix_local.to_quaternion()
            p.rotation_quaternion=basis.inverted()@q@basis
            p.keyframe_insert('rotation_quaternion',frame=f)
    obj.animation_data.action.name=c['name']+'_Greeting'
    for f,n in [(1,'Rest'),(19,'Blink'),(23,'Wave'),(49,'Restored')]:
        S.timeline_markers.new(n,frame=f)
    S.frame_set(1)
    obj.select_set(False)


def measurements():
    def extremes(name):
        obj=S.objects[name]
        return [v.co.z for v in obj.data.vertices]
    head=extremes('SM_Face')
    base=min(min(extremes('SM_Sole'+t)) for _,t in SIDES)
    highest=max(v.co.z for o in S.objects if o.type=='MESH' and o.find_armature() for v in o.data.vertices)
    rig=next(o for o in S.objects if o.type=='ARMATURE')
    def span(name,axis):
        coords=[v.co[axis] for v in S.objects['SM_'+name].data.vertices]
        return round(100*(max(coords)-min(coords)),3)
    bones=rig.data.bones
    shoulder=(bones['upper_arm.L'].head_local-bones['upper_arm.R'].head_local).length
    chin=min(head)
    from anatomy import section_width
    mesh=S.objects['SM_Face'].data
    jaw=section_width([v.co for v in mesh.vertices], (e.vertices for e in mesh.edges),
                      chin+.184*(max(head)-chin))
    traits=dict(shoulder_joints_cm=round(100*shoulder,3),jaw_cm=round(100*jaw,3),
                eye_height_cm=span('White.L',2),mouth_width_cm=span('Mouth',0))
    if S.get('atelier_refined'):
        def joint(n):
            return bones[n+'.L'].head_local
        traits.update(hip_height_cm=round(joint('thigh').z*100,3),
                      knee_height_cm=round(joint('shin').z*100,3),
                      ankle_span_cm=round((joint('foot')-bones['foot.R'].head_local).length*100,3),
                      arm_length_cm=round(100*(bones['upper_arm.L'].length+bones['forearm.L'].length),3),
                      palm_length_cm=round(100*bones['hand.L'].length,3))
    return dict(traits=traits,height_cm=round((max(head)-base)*100,3),head_cm=round((max(head)-min(head))*100,3),
                heads=round((max(head)-base)/(max(head)-min(head)),4),
                with_hair_cm=round((highest-base)*100,3),ground_cm=round(base*100,4))
