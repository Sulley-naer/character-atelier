"""Normal-proportion anime pipeline and three-band Blender preview."""
import bpy as b
from math import radians,sin,cos
from couture import V,S,D,collection
import sample as core
import portrait,uniform,figure


def cel(mat):
    tree=mat.node_tree
    bs=tree.nodes.get('Principled BSDF')
    bs.location=(-70,-440)
    mat['atelier_cel']=True
    rgb=tuple(bs.inputs['Base Color'].default_value[:3])
    def node(name,x,y):
        n=tree.nodes.new('ShaderNode'+name)
        n.location=(x,y)
        return n
    geometry=node('NewGeometry',-970,250)
    dot=node('VectorMath',-740,250)
    dot.operation='DOT_PRODUCT'
    dot.inputs[1].default_value=(-.426,-.663,.614)
    tree.links.new(geometry.outputs['Normal'],dot.inputs[0])
    steps=node('ValToRGB',-510,250)
    steps.color_ramp.interpolation='CONSTANT'
    tree.links.new(dot.outputs['Value'],steps.inputs[0])
    skin=mat.name=='skin'
    refined=skin and S.get('atelier_sculpt')
    dark=(.90,.71,.74) if skin else (.60,.62,.77)
    stops=steps.color_ramp.elements
    stops[0].color=(*(a*f for a,f in zip(rgb,dark)),1.)
    stops[1].position=.51 if refined else .65
    stops[1].color=(*(a*1.08 for a in rgb),1.)
    stops.new(.015 if refined else (.07 if skin else .18)).color=(*(a*.94 for a in rgb),1.)
    facing=node('LayerWeight',-735,-135)
    border=node('ValToRGB',-514,-125)
    border.color_ramp.elements[0].position=.77
    border.color_ramp.elements[1].position=.87
    tree.links.new(facing.outputs['Facing'],border.inputs[0])
    mix=node('MixRGB',-166,152)
    mix.inputs[2].default_value=(*(v*.46 for v in rgb),1.)
    tree.links.new(border.outputs['Color'],mix.inputs[0])
    tree.links.new(steps.outputs['Color'],mix.inputs[1])
    emit=node('Emission',63,113)
    tree.links.new(mix.outputs[0],emit.inputs[0])
    out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL')
    out.location=(331,92)
    tree.links.new(emit.outputs[0],out.inputs[0])


def exchange_materials():
    # Only in the disposable export process. Keep portable PBR colors on the GLB.
    for m in D.materials:
        if m.get('atelier_cel'):
            n=m.node_tree
            bs=n.nodes.get('Principled BSDF')
            out=next(x for x in n.nodes if x.type=='OUTPUT_MATERIAL')
            n.links.new(bs.outputs[0],out.inputs[0])


def eye_view(key):
    """Use the head's real transform, preserving frame and angle across close-ups."""
    import json
    from occlusion_review import COLOUR
    import gaze_review
    paired=key in gaze_review.VIEWS
    f,angle=(gaze_review.VIEWS if paired else COLOUR)[key]
    S.frame_set(int(f),subframe=f-int(f))
    arm=S.objects['SM_Face'].find_armature()
    mat=arm.matrix_world @ arm.pose.bones['head'].matrix @ arm.data.bones['head'].matrix_local.inverted()
    card=json.loads(S['design'])
    unit=S['height_m']/S['head_count']
    eye=V((-.152*card['identity']['eye_gap'],-.318,card['heads']-.562+card['sculpt']['eye_level']))
    if paired:eye.x=0.
    ctr=mat @ (eye*unit)
    cam=S.camera
    cam.data.type='ORTHO'
    cam.data.ortho_scale=unit*(.72 if paired else .49)
    cam.location=ctr+7*V((sin(radians(angle)),-cos(radians(angle)),0.))
    cam.rotation_euler=(ctr-cam.location).to_track_quat('-Z','Y').to_euler()


def view(key):
    h=S['height_m']
    head=h/S['head_count']
    from bob_review import COLOUR
    from hand_review import COLOUR as HANDS
    from sleeve_review import COLOUR as SLEEVES
    import lower_review,boot_review
    if key in lower_review.COLOUR or key in boot_review.COLOUR:
        review=boot_review if key in boot_review.COLOUR else lower_review
        S.frame_set(review.COLOUR[key][0])
        ctr,angle,scale=review.camera(S,key)
        cam=S.camera
        cam.data.type='ORTHO'
        cam.data.ortho_scale=scale
        cam.location=ctr+7*V((sin(radians(angle)),-cos(radians(angle)),0))
        cam.rotation_euler=(ctr-cam.location).to_track_quat('-Z','Y').to_euler()
        return
    if key in SLEEVES:
        frame,angle=SLEEVES[key]
        S.frame_set(frame)
        arm=S.objects['SM_Body'].find_armature()
        def joint(bone):
            return arm.matrix_world@arm.pose.bones[bone+'.R'].head
        elbow=joint('forearm')
        if key=='sleeve_fold':
            ctr=elbow.lerp(joint('upper_arm').lerp(joint('hand'),.5),.32)
            size=1.83
        else:
            ctr=joint('hand').lerp(elbow,.34)
            size=1.21
        a=radians(angle)
        cam=S.camera
        cam.data.type='ORTHO'
        cam.data.ortho_scale=head*size
        cam.location=ctr+7*V((sin(a),-cos(a),0))
        cam.rotation_euler=(ctr-cam.location).to_track_quat('-Z','Y').to_euler()
        return
    if key in HANDS:
        import json
        S.frame_set(1)
        arm=S.objects['SM_Body'].find_armature()
        side='R' if key=='hand_back' else 'L'
        ctr=arm.matrix_world@arm.pose.bones['hand.'+side].tail
        a=radians(HANDS[key])
        cam=S.camera
        cam.data.type='ORTHO'
        cam.data.ortho_scale=head*json.loads(S['design'])['physique']['hands']*1.06
        cam.location=ctr+7*V((sin(a),-cos(a),0))
        cam.rotation_euler=(ctr-cam.location).to_track_quat('-Z','Y').to_euler()
        return
    if key in COLOUR:
        a=radians(COLOUR[key])
        ctr=V((0,head*.024,h-head*.54))
        cam=S.camera
        cam.data.type='ORTHO'
        cam.data.ortho_scale=head*1.58
        cam.location=ctr+7*V((sin(a),-cos(a),0))
        cam.rotation_euler=(ctr-cam.location).to_track_quat('-Z','Y').to_euler()
        return
    angle,el,scale={'hero':(15,.041,1.139),'front':(0,0,1.117),'side':(90,0,1.117),
        'back':(180,0,1.117),'cloth':(6,.02,.521),'fringe':(-34,.04,.34),'wave':(-9,.025,1.14),'blink':(0,0,.30),
        'halfblink':(0,0,.30),'face':(11,.015,.32),'profile':(75,.0,.32),'bust':(-12,.047,.542)}[key]
    cam=S.camera
    cam.data.type='ORTHO'
    cam.data.ortho_scale=h*scale
    z=h*.5 if scale>1 else h-head*(1.34 if key=='bust' else .78)
    if key=='cloth':z=h*.523
    if key=='fringe':z=h-.49*head
    ctr=V((0,0,z))
    cam.location=ctr+7*V((sin(radians(angle)),-cos(radians(angle)),el))
    cam.rotation_euler=(ctr-cam.location).to_track_quat('-Z','Y').to_euler()


def create(c):
    S['atelier_anime']=True
    S['height_m']=h=c['height_cm']/100
    S['head_count']=c['heads']
    S['portrait_scale']=h/3.04
    if 'sculpt' in c:
        S['atelier_sculpt']=True
    palette=dict(c['palette'],Ink='211934',Ivory='FFFEFA',Lip='9A3B46',rose='EE8A88',
                 Stocking='464058',Porcelain='F2E3CA',Ground='F8EEDD')
    for name,color in palette.items():
        mat=core.material(name,color,.38 if name=='gold' else .63,.46 if name=='gold' else 0)
        if not S.get('atelier_clay') and name not in ('Ground','Porcelain'):
            cel(mat)
    figure.rig(c)
    if 'sculpt' in c or 'physique' in c:
        S['atelier_refined']=True
    if 'physique' in c:
        S['atelier_physique']=True
    if 'sculpt' in c:
        from sculpt import portrait_mesh
        portrait_mesh(c)
    else:
        portrait.face(c)
    if 'construction' in c:
        import locks,formwork,garments
        S['atelier_construction']='0.10' if 'silhouette' in c else ('0.9' if 'relief' in c else '0.8')
        locks.hair(c)
        portrait.ornaments(c)
        formwork.body(c)
        garments.outfit(c)
    else:
        portrait.hair(c)
        portrait.ornaments(c)
        uniform.outfit(c)
    figure.fit(c)
    collection('90   STUDIO  |  Parchment')
    core.band('Base',-.017,.369,.369,.034,'Porcelain',None)
    core.band('Rim',-.024,.371,.371,.004,'gold',None)
    b.ops.mesh.primitive_plane_add(size=340,location=(0,0,-.036))
    core.mount(b.context.object,'Floor','Ground',None)
    core.studio()
    S.view_settings.view_transform='Standard'
    S.view_settings.look='None'
    S.view_settings.exposure=0
    S.world.node_tree.nodes.get('Background').inputs[0].default_value=(.92,.88,.8,1)
    S.world.node_tree.nodes.get('Background').inputs[1].default_value=.84
    for obj in S.objects:
        if obj.type=='LIGHT':
            obj.data.energy*=.28
    S.render.resolution_x=900
    S.render.resolution_y=1080
    view('hero')
    S.frame_set(1)
