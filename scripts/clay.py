"""Neutral orthographic and fixed perspective review renders in a disposable Blender worker."""
import math
import bpy
from mathutils import Vector, Quaternion

V = Vector
S = bpy.context.scene
D = bpy.data
GREY = (.54, .54, .54, 1.0)


def restore_palette():
    """Apply the deferred swatches to this exact edited master, never rebuild it."""
    if S.get('atelier_clay') != 1 or not S.get('design'):
        raise ValueError('Expected an editable Atelier clay master')
    import anime
    changed = []
    for mat in D.materials:
        if 'atelier_swatch' not in mat:
            continue
        rgb = tuple(mat['atelier_swatch'])
        bs = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        for field, value in [('Base Color', rgb), ('Roughness', mat['atelier_roughness']),
                             ('Metallic', mat['atelier_metallic'])]:
            socket = bs.inputs[field]
            expected = {'Base Color': GREY, 'Roughness': .78, 'Metallic': 0.}[field]
            current = tuple(socket.default_value) if field == 'Base Color' else socket.default_value
            delta = math.dist(current, expected) if field == 'Base Color' else abs(current-expected)
            if socket.is_linked or delta > 1e-5:
                raise ValueError('Manual material change, preserve it: '+mat.name)
            socket.default_value = value
        mat.diffuse_color = rgb
        if S.get('atelier_anime') and mat.name not in ('Ground', 'Porcelain'):
            anime.cel(mat)
        changed.append(mat.name)
        for key in ('atelier_swatch', 'atelier_roughness', 'atelier_metallic'):
            del mat[key]
    if not changed:
        raise ValueError('No deferred material slots')
    del S['atelier_clay']
    return sorted(changed)


def bounds(objects):
    deps = bpy.context.evaluated_depsgraph_get()
    points = []
    for obj in objects:
        ev = obj.evaluated_get(deps)
        points.extend(ev.matrix_world @ V(pt) for pt in ev.bound_box)
    lo = V(tuple(min(p[i] for p in points) for i in range(3)))
    hi = V(tuple(max(p[i] for p in points) for i in range(3)))
    if not all(math.isfinite(v) for v in (*lo, *hi)) or hi.z-lo.z <= 1e-6:
        raise ValueError('Cannot frame the character')
    return (lo+hi)*.5, hi-lo


def studio(height, center, size, samples):
    # Discard the original lamps, world and effects in memory only.
    for obj in S.objects:
        if obj.type == 'LIGHT':
            obj.hide_render = True
    S.render.engine = 'CYCLES'
    S.render.use_compositing = False
    S.render.use_sequencer = False
    S.render.use_border = S.render.use_stamp = S.render.use_freestyle = False
    S.render.use_stamp_filename = False
    S.render.film_transparent = False
    S.render.use_motion_blur = False
    S.render.resolution_percentage = 100
    S.render.resolution_x, S.render.resolution_y = size, round(size*1.2)
    S.render.pixel_aspect_x = S.render.pixel_aspect_y = 1.
    S.render.image_settings.file_format = 'PNG'
    S.render.image_settings.color_mode = 'RGB'
    S.render.image_settings.color_depth = '8'
    S.cycles.device = 'CPU'
    S.cycles.samples = samples
    S.cycles.max_bounces = 2
    S.render.use_persistent_data = True
    from blender_compat import cpu_denoising
    S.cycles.use_denoising = cpu_denoising()
    S.cycles.use_adaptive_sampling = False
    S.cycles.seed = 85
    S.view_settings.view_transform = 'AgX'
    S.view_settings.look = 'AgX - Medium High Contrast'
    S.view_settings.exposure = 0
    S.view_settings.gamma = 1
    S.view_settings.use_curve_mapping = False
    S.world = D.worlds.new('Clay Studio')
    S.world.use_nodes = True
    bg = next(n for n in S.world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (.32, .35, .40, 1)
    bg.inputs[1].default_value = .29
    mat = D.materials.new('Neutral plaster')
    mat.use_nodes = True
    bs = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value = GREY
    bs.inputs['Roughness'].default_value = .78
    for layer in S.view_layers:
        layer.use = layer == bpy.context.view_layer
        layer.material_override = mat
    lamps = []
    for pos, power, radius in [((-1.22,-1.18,1.3), 85, .81),
                               ((1.1,-1.07,.35), 19, 1.25),
                               ((.46,.92,.86), 74, .70)]:
        light = D.lights.new('Softbox', 'AREA')
        light.energy, light.size = power*height**2, radius*height
        obj = D.objects.new('Softbox', light)
        S.collection.objects.link(obj)
        lamps.append((obj, V(pos)*height))
    cam = D.objects.new('Clay review', D.cameras.new('Orthographic'))
    S.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    cam.data.clip_start, cam.data.clip_end = height*.001, height*30
    def frame(target, angle, scale, relief=False):
        S.camera = cam
        cam.data.ortho_scale = scale
        a = math.radians(angle)
        q = Quaternion((0,0,1),a)
        cam.location = target+q @ V((0,-6*height,0))
        cam.rotation_euler = (target-cam.location).to_track_quat('-Z','Y').to_euler()
        for i,(obj, offset) in enumerate(lamps):
            # Side light on new close-ups makes shallow changes easier to
            # inspect. Keep all older comparison views in the original rig.
            if relief:
                offset=V(((-1.43,-.69,1.07),(.94,-1.41,.24),(.62,.92,.72))[i])*height
            obj.location = center + q @ offset
            obj.rotation_euler = (center-obj.location).to_track_quat('-Z','Y').to_euler()
    return frame


def bend(rig):
    # Disposable FK stress pose, independent of the saved greeting clip.
    rig.animation_data_clear()
    for p in rig.pose.bones:
        p.location = (0,0,0)
        p.scale = (1,1,1)
        p.rotation_mode = 'QUATERNION'
        p.rotation_quaternion = Quaternion()
    def turn(name, axis, degrees):
        p = rig.pose.bones[name]
        base = p.bone.matrix_local.to_quaternion()
        p.rotation_quaternion = base.inverted() @ Quaternion(axis,math.radians(degrees)) @ base
    x, z = (1,0,0), (0,0,1)
    turn('spine_01', x, 13)
    turn('head', z, 32)
    for side in ('.L','.R'):
        turn('thigh'+side, x, -43)
        turn('shin'+side, x, 78)
        turn('foot'+side, x, -35)
        turn('upper_arm'+side, x, -42)
        turn('forearm'+side, x, -31)
    bpy.context.view_layer.update()


def curl(rig,formed=False,factor=1.):
    """A relaxed grip with staggered fingers, evaluated only in the review copy."""
    rig.animation_data_clear()
    for p in rig.pose.bones:
        p.location=(0,0,0)
        p.scale=(1,1,1)
        p.rotation_mode='QUATERNION'
        p.rotation_quaternion=Quaternion()
    for suffix,side in (('.L',1),('.R',-1)):
        for index,name in enumerate(('index','middle','ring','little','thumb')):
            angles=((21,39,20),(24,45,24),(29,47,25),(35,51,27),(28,21,17))[index]
            if formed:
                from hand_form import grip_angles,grip_axis
                angles=grip_angles(index)
            for j,angle in enumerate(angles,1):
                p=rig.pose.bones[f'{name}_{j:02}'+suffix]
                basis=p.bone.matrix_local.to_quaternion()
                axis=V((.959,0,side*.276)) if name!='thumb' else V((.9,.11*side,-.76*side) if j==1 else (.74,-.37*side,-.4*side))
                if formed:
                    axis=V(grip_axis(index,j,side))
                p.rotation_quaternion=basis.inverted()@Quaternion(axis,math.radians(angle*factor))@basis
    bpy.context.view_layer.update()


def review(cfg, folder):
    atelier = bool(S.get('design') and S.get('portrait_scale') and 'SM_Face' in S.objects)
    first = cfg.get('rest_frame')
    if first is None:
        first = 1 if atelier else S.frame_start
    motion = cfg.get('motion_frame')
    if motion is None and atelier:
        motion = 23
    for f in (first, motion):
        if f is not None and not S.frame_start <= f <= S.frame_end:
            raise ValueError('Frame outside scene range')
    S.frame_set(first)
    selected = None
    if cfg.get('collection'):
        selected = {o.name for o in D.collections[cfg['collection']].all_objects}
    objs = []
    for o in S.objects:
        if o.type not in ('MESH','CURVE','SURFACE','FONT','META','CURVES','VOLUME'):
            continue
        if ((selected is not None and o.name not in selected) or
                (atelier and any(c.name.startswith(('90 ', '91 ')) for c in o.users_collection))):
            o.hide_render = True
        if not o.hide_render and o.visible_get() and o.type in ('MESH','CURVE','SURFACE'):
            objs.append(o)
    if not objs:
        raise ValueError('No visible geometry')
    center, span = bounds(objs)
    height = span.z
    face = cfg.get('face_object') or ('SM_Face' if atelier else None)
    if face:
        if S.objects.get(face) not in objs:
            raise ValueError('Face mesh missing or hidden')
        fc, fs = bounds([S.objects[face]])
        face_scale = max(fs.z*1.75, max(fs.x,fs.y)*1.65)
        fc.z -= .04*fs.z
    else:
        fc = center+V((0,0,.365*height))
        face_scale = .36*height
    def full_scale(s):
        return max(height*1.10, s.z*1.10, 1.30*math.hypot(s.x,s.y))
    scale = full_scale(span)
    mesh = [o for o in objs if o.type == 'MESH']
    locked=cfg.get('locked_camera')
    if locked:
        target=V(locked['target'])
        scale=locked['ortho_scale']
        aspect=cfg['size']/round(cfg['size']*1.2)
        if any(abs(center[i]-target[i])+span[i]*.5>scale*.5*(1 if i==2 else aspect) for i in range(3)):
            raise ValueError('模型超出原三视图画框，请检查比例或位移')
        center=target
    report = dict(blender=bpy.app.version_string, atelier=atelier,
                  objects=sorted(o.name for o in objs),render_size=cfg['size'],render_samples=cfg['samples'],
                  deferred=bool(S.get('atelier_clay')), face_object=face, first=first,
                  collection=cfg.get('collection'),
                  meshes=len(mesh), vertices=sum(len(o.data.vertices) for o in mesh),
                  faces=sum(len(o.data.polygons) for o in mesh),
                  with_uv=sum(bool(o.data.uv_layers) for o in mesh),
                  span=list(span), views={}, motion_frame=motion, stress_pose=False,
                  notes=['Render review only. No automatic collision or likeness verdict.'])
    from mesh_review import audit, pixels
    report['geometry']=audit(mesh,atelier)
    inspection=sculpt=None
    if atelier and selected is None:
        import json
        card=json.loads(S['design'])
        if S.get('atelier_eyes') or 'sculpt' in card:
            import blink_review
            report['blink_geometry']=blink_review.measure(S)
        if 'face_form' in card:
            import face_review
            report['face_form_required']=True
            report['face_form']=face_review.measure(S,card)
        if 'gaze_form' in card:
            import gaze_review
            report['gaze_required']=True
            report['gaze_form']=gaze_review.measure(S,card)
    if atelier and selected is None and (S.get('atelier_construction') or 'construction' in card):
        from construction_review import Inspection
        report['construction_required']=True
        report['crown_required']=True
        if 'portrait' in card:
            import portrait_review
            report['portrait_required']=card['pin']
            report['portrait']=portrait_review.check(mesh,card)
        if 'bob_layers' in card:
            import bob_review
            report['bob_required']=True
            report['bob_layers']=bob_review.check(mesh,card)
        if 'boot_form' in card:
            import boot_review
            report['boot_required']=True
            report['boot_form']=boot_review.check(S,card)
        if 'lower_form' in card:
            import lower_review
            report['lower_required']=True
            report['lower_form']=lower_review.check(S,card)
        if 'sleeve_form' in card:
            import sleeve_review
            report['sleeve_required']=True
            report['sleeve_form']=sleeve_review.check(S)
        if 'hand_form' in card:
            import hand_review
            report['hand_required']=True
            report['hand_form']=hand_review.check(S,card)
        inspection=Inspection(mesh,card)
        report['construction']=inspection.data
        if 'relief' in card or S.get('atelier_construction') in ('0.9','0.10'):
            from sculpt_review import Review
            report['relief_required']=True
            sculpt=Review(inspection.objects,folder/'sculpt.glb' if cfg.get('check_motion') else None)
            report['relief']=sculpt.data
            sculpt.check('rest')
        inspection.check('rest')
        if cfg.get('check_motion'):
            # Test the saved 49-frame greeting separately from the temporary bend.
            for f in range(1,50):
                S.frame_set(f)
                if f!=first:
                    inspection.check(str(f))
                else:
                    inspection.data['poses'][str(f)]=inspection.data['poses']['rest']
            S.frame_set(first)
        report['notes']=['See construction for evaluated intersections and exclusions. '
                         'Human approval of form and movement is still required.']
    if selected is not None:
        report['notes'].append('Partial selection. Review the whole asset before developing it.')
    if not face:
        report['notes'].append('Face crop estimated. Check framing or specify --face-object.')
    if motion is None:
        report['notes'].append('No motion sample specified.')
    if cfg.get('no_render'):
        if inspection:
            if motion is not None:
                S.frame_set(motion)
                inspection.check('motion')
                if sculpt:
                    sculpt.check('motion')
                S.frame_set(first)
            rig=S.objects['SM_Face'].find_armature()
            if rig:
                bend(rig)
                inspection.check('bend')
                if sculpt:
                    sculpt.check('bend')
                report['stress_pose']=True
                if sculpt:
                    curl(rig,'hand_form' in card)
                    inspection.check('grip')
                    sculpt.check('grip')
        report['notes'].append('No visual evidence. Approval disabled.')
        return report
    frame = studio(height, center, cfg['size'], cfg['samples'])
    if not S.cycles.use_denoising:
        report['notes'].append('OpenImageDenoise unavailable. Inspect noise before approving.')
    def shot(name, target, angle, framing):
        from sculpt_review import VIEWS as DETAILS
        from face_review import VIEWS as FACE_VIEWS
        from occlusion_review import VIEWS as LID_VIEWS
        from gaze_review import VIEWS as GAZE_VIEWS
        from hand_review import VIEWS as HAND_VIEWS
        from sleeve_review import VIEWS as SLEEVE_VIEWS
        from boot_review import VIEWS as BOOT_VIEWS
        from lower_review import VIEWS as LOWER_VIEWS
        frame(target,angle,framing,name in DETAILS or name in FACE_VIEWS or name in LID_VIEWS or name in GAZE_VIEWS
              or name in HAND_VIEWS or name in SLEEVE_VIEWS or name in LOWER_VIEWS or name in BOOT_VIEWS)
        S.render.filepath = str(folder/(name+'.png'))
        if bpy.ops.render.render(write_still=True) != {'FINISHED'}:
            raise RuntimeError('Render failed '+name)
        report['views'][name] = dict(angle=angle, frame=S.frame_current+S.frame_subframe,
                                     contrast=pixels(S.render.filepath),
                                     ortho_scale=round(framing,6), target=list(target))
    for name, angle in [('front',0),('quarter',45),('side',90),('back',180)]:
        shot(name,center,angle,scale)
    for name, angle in [('face',0),('cheek',45),('profile',90)]:
        shot(name,fc,angle,face_scale)
    if cfg.get('cel_preview'):
        from toon_preview import diagnostic
        from art_direction import PREVIEWS
        with diagnostic(S):
            for name,base in PREVIEWS.items():
                original=report['views'][base]
                shot(name,center if base=='front' else fc,original['angle'],scale if base=='front' else face_scale)
                report['views'][name]['preview']='cel-v1'
        report['notes'].append('Temporary two-tone and silhouette diagnostic only. No game shader or colour approval.')
    if cfg.get('screen'):
        import screencheck
        screencheck.render(S,folder,report,cfg['screen'],(locked or {}).get('screen'),
                           frame,center,scale,fc,face_scale,cfg.get('cel_preview',False))
    if inspection:
        unit=fs.z
        top=fc.z+.54*unit
        if 'portrait' in card:
            sign=-1 if card['pin']=='right' else 1
            shot('temple',fc+V((sign*.21,-.14,.077))*unit,sign*48,unit*1.15)
            shot('features',fc+V((0,-.29,-.114))*unit,-sign*19,unit*.92)
        bust=V((0,0,top-2.22*unit))
        lower=V((0,0,top*.314))
        # Use the same framing for dressed and foundation silhouettes. All
        # masks live in this disposable process, never in the saved master.
        def isolated(name,include,target,angle,framing):
            hidden=[]
            try:
                for o in objs:
                    if not include(o):
                        o.hide_render=True
                        hidden.append(o)
                shot(name,target,angle,framing)
                report['views'][name]['excluded_meshes']=len(hidden)
            finally:
                for o in hidden:
                    o.hide_render=False
        if 'face_form' in card:
            # Keep the same matched camera for the entire close-up. Follow
            # head motion in Blender, without writing to the master file.
            rig=S.objects['SM_Face'].find_armature()
            def head_world():
                return rig.matrix_world @ rig.pose.bones['head'].matrix
            S.frame_set(1)
            initial=head_world().inverted()
            focus=initial @ (fc+V((-.152,-.318,card['sculpt']['eye_level']-.025))*unit)
            for name,angle,scale_f,offset in (
                    ('skin_profile',90,.64,(0,-.256,-.215)),
                    ('skin_lips',32,.59,(0,-.31,-.223)),
                    ('skin_form',-26,1.16,(0,-.132,.005))):
                isolated(name,lambda o:o.name=='SM_Face',fc+V(offset)*unit,angle,unit*scale_f)
                report['views'][name]['isolated']='SM_Face'
            for name,f in face_review.DETAILS.items():
                S.frame_set(int(f),subframe=f-int(f))
                shot(name,head_world() @ focus,-24,unit*.49)
            if card.get('blink_mode')=='occlusion':
                import occlusion_review
                for name,(f,angle) in occlusion_review.VIEWS.items():
                    S.frame_set(int(f),subframe=f-int(f))
                    shot(name,head_world() @ focus,angle,unit*.49)
            if 'gaze_form' in card:
                import gaze_review
                centre=initial @ (fc+V((0,-.318,card['sculpt']['eye_level']-.025))*unit)
                for name,(f,angle) in gaze_review.VIEWS.items():
                    S.frame_set(f)
                    shot(name,head_world() @ centre,angle,unit*.72)
            S.frame_set(first)
        if 'bob_layers' in card:
            for key,angle in bob_review.VIEWS.items():
                target=fc+V((0,.15 if key=='bob_core' else .024,-.047))*unit
                if key=='bob_core':
                    isolated(key,lambda o:o.name=='SM_Crown' or o.get('atelier_bob')=='core',
                             target,angle,unit*1.57)
                else:
                    shot(key,target,angle,unit*1.58)
        def foundation(o):
            return (o.get('atelier_role')=='body' or o.get('atelier_boot')
                    or o.name.startswith(('SM_Digit_','SM_Palm','SM_Sole','SM_Shoe','SM_Heel'))
                    or any(c.name.startswith(('02 ','03 ','04 ')) for c in o.users_collection))
        isolated('foundation',foundation,center,0,scale)
        isolated('shoulders',lambda o:o.get('atelier_role')=='body',bust,146,unit*3.55)
        isolated('panel',lambda o:o.get('atelier_role') in ('front','back','insert','sleeve','cuff'),
                 bust,-28,max(unit*3.66,span.x*1.22))
        shot('jacket',bust,22,unit*3.62)
        shot('drape',lower,29,top*.65)
        if 'lower_form' in card:
            def garment_detail(pose):
                def included(o):
                    return o.get('atelier_role') in ('skirt','trousers') or o.name.startswith('SM_Orbit')
                for key,(when,_) in lower_review.VIEWS.items():
                    if pose==when:
                        isolated(key,included,*lower_review.camera(S,key))
                        report['views'][key]['pose']=pose
            garment_detail('rest')
        if 'boot_form' in card:
            with boot_review.turns(S,boot_review.parts(S)) as apply_pose:
                for key,(pose,_) in boot_review.VIEWS.items():
                    apply_pose(pose)
                    pair=key in ('boot_pair','boot_rear')
                    def include_boot(o):
                        return o.get('atelier_boot') and (pair or o.name.endswith('.R'))
                    isolated(key,include_boot,*boot_review.camera(S,key))
                    report['views'][key]['pose']=pose
        shot('nape',fc,144,face_scale*1.16)
        rig=S.objects['SM_Face'].find_armature()
        if rig and 'hand.R' in rig.pose.bones:
            hand=rig.matrix_world@rig.pose.bones['hand.R'].tail
            shot('hand',hand,12,unit*1.27)
            if sculpt:
                def joint(name):
                    return rig.matrix_world@rig.pose.bones[name+'.R'].head
                def covered(o):
                    return o.name=='SM_Body'
                neck=joint('upper_arm').z
                knee=joint('shin').z
                isolated('clavicle',covered,V((0,0,neck-.548*unit)),19,unit*3.61)
                isolated('knees',covered,V((0,0,knee+.105*unit)),24,unit*2.57)
                isolated('calves',covered,V((0,0,knee-.488*unit)),157,unit*2.48)
                palm_scale=unit*card['physique']['hands']
                isolated('palm',covered,hand,162,palm_scale*.98)
                tip=rig.matrix_world@rig.pose.bones['middle_03.R'].tail
                isolated('nails',covered,hand.lerp(tip,.49),10,palm_scale*.68)
                if 'hand_form' in card:
                    def hand_detail(key,centre,crop,pose='rest'):
                        isolated(key,covered,centre,hand_review.VIEWS[key],palm_scale*crop)
                        report['views'][key]['pose']=pose
                    hand_detail('thenar',joint('thumb_02').lerp(joint('middle_01'),.45),.65)
                    hand_detail('knuckles',hand,.97)
                    hand_detail('left_palm',rig.matrix_world@rig.pose.bones['hand.L'].tail,.98)
                isolated('cuff',lambda o:covered(o) or o.get('atelier_role') in ('sleeve','cuff')
                         or o.name.startswith('SM_Stud'),joint('hand').lerp(joint('forearm'),.22),-24,unit*1.345)
                if 'sleeve_form' in card:
                    def garment(o):
                        return (o.get('atelier_role') in ('sleeve','front','back','insert','cuff')
                                or o.name.startswith('SM_Stud'))
                    def sleeve_shot(key,point,scale):
                        isolated(key,garment,point,sleeve_review.VIEWS[key][1],unit*scale)
                    shoulder=joint('upper_arm').lerp(joint('forearm'),.19)
                    sleeve_shot('cap_front',shoulder,1.53)
                    sleeve_shot('cap_back',shoulder,1.53)
                    sleeve_shot('gather',joint('hand').lerp(joint('forearm'),.35),1.15)
                    S.frame_set(23)
                    try:
                        pivot=joint('forearm')
                        mid=pivot.lerp(joint('hand').lerp(joint('upper_arm'),.5),.28)
                        sleeve_shot('compression',mid,1.54)
                        sleeve_shot('extension',mid,1.54)
                    finally:
                        S.frame_set(first)
                long=card['hair'] in ('long','pony')
                target=V((0,(.72 if long else .235)*unit,
                          top-(2.65 if long else .59 if card['hair']=='swept' else .69)*unit))
                if card['hair']=='pony':
                    target.z=top-unit*(.06+2.39*card['silhouette']['tail_length'])
                    target.x=unit*.57*card['silhouette']['swing']
                    target.y=unit
                if card['hair']=='chignon':
                    target.z=top-.385*unit
                isolated('tips',lambda o:o.get('atelier_role')=='hair',target,166,
                         unit*(2.85 if long else 1.61))
    if atelier:
        # Record the actual shape keys of every visible blinking layer.
        # A missing, muted or frozen right eye must not pass on the left eye's value.
        def blink_layers():
            layers = {}
            for ob in mesh:
                keys = ob.data.shape_keys
                key = keys.key_blocks.get('Blink') if keys else None
                if key:
                    layers[ob.name] = None if key.mute else round(key.value,6)
            return layers
        for name, f in [('halfblink',17),('blink',19)]:
            S.frame_set(f, subframe=.5 if name=='halfblink' else 0)
            shot(name,fc,0,face_scale)
            values = blink_layers()
            report['views'][name]['blink_values'] = values
            report['views'][name]['blink_value'] = values.get('SM_Eye.L')
    if motion is not None:
        S.frame_set(motion)
        mc, ms = bounds(objs)
        shot('motion',mc,-15,max(scale,full_scale(ms)))
        if inspection:
            inspection.check('motion')
            if sculpt:
                sculpt.check('motion')
                elbow=joint('forearm')
                # Fit the moving hand and shoulder together, including the
                # longest finger and spread thumb on broad and tall designs.
                pivots=[joint('upper_arm'),elbow,joint('hand')]
                pivots.extend(rig.matrix_world@rig.pose.bones[n+'_03.R'].tail
                              for n in ('thumb','index','middle','ring','little'))
                lateral=Quaternion((0,0,1),math.radians(-8))@V((1,0,0))
                xs=[p.dot(lateral) for p in pivots]+[0.]
                zs=[p.z for p in pivots]
                origin=lateral*((min(xs)+max(xs))*.5)
                origin.z=.5*(min(zs)+max(zs))-.079*unit
                span_x=(max(xs)-min(xs)+.40*unit)*S.render.resolution_y/S.render.resolution_x
                isolated('reach',covered,origin,-8,max(span_x,max(zs)-min(zs)+.79*unit))
                isolated('elbow',lambda o:covered(o) or o.get('atelier_role') in (
                    'sleeve','front','back','insert','cuff') or o.name.startswith('SM_Stud'),
                    elbow.lerp(joint('upper_arm'),.25),-19,unit*2.31)
            sleeves=[o for o in mesh if o.get('atelier_role') in ('sleeve','front','cuff')]
            if sleeves:
                sc,ss=bounds(sleeves)
                shot('sleeves',sc,-18,max(ss.z*1.13,1.36*math.hypot(ss.x,ss.y)))
    if atelier:
        S.frame_set(first)
        rig = S.objects['SM_Face'].find_armature()
        if rig and all(k in rig.pose.bones for k in ('thigh.L','shin.L','head','forearm.R')):
            bend(rig)
            if inspection:
                inspection.check('bend')
                if sculpt:
                    sculpt.check('bend')
            mc, ms = bounds(objs)
            shot('bend',mc,62,max(scale,full_scale(ms)))
            if inspection and 'lower_form' in card:
                garment_detail('bend')
            report['stress_pose'] = True
            if sculpt:
                curl(rig,'hand_form' in card)
                inspection.check('grip')
                sculpt.check('grip')
                grip=rig.matrix_world@rig.pose.bones['hand.R'].tail
                isolated('grip',covered,grip+V((0,0,.033*unit)),136,palm_scale*.827)
                report['views']['grip']['pose']='grip'
                if 'hand_form' in card:
                    hand_detail('grip_side',grip,.845,'grip')
                    hand_detail('grip_left',rig.matrix_world@rig.pose.bones['hand.L'].tail,.89,'grip')
    return report
