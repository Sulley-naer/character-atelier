"""Final re-open inspection, run only by the isolated Blender worker."""
import json

from quality import require


def inspect(scene, source, snapshot, master_state):
    import bpy
    import blink_review
    import layers

    scene.frame_set(1)
    card=json.loads(scene['design'])
    require(bool(scene.get('atelier_clay'))==source,'Wrong white/colour state')
    inv=snapshot()
    require(not inv['libraries'] and all(v['packed'] for v in inv['images'].values()),
            'External library or unpacked image in handoff')
    require(not bpy.data.movieclips and not bpy.data.cache_files
            and all(s.packed_file for s in bpy.data.sounds)
            and all(f.filepath=='<builtin>' or f.packed_file for f in bpy.data.fonts),
            'External clip, cache, sound or font in handoff')
    result=dict(card=card,blender=inv['blender'],packed=len(inv['images']),
                images={name:item['sha256'] for name,item in inv['images'].items()},
                actions=len(inv['actions']),meshes=sum(ob['type']=='MESH' for ob in inv['objects'].values()))
    if 'relief' in card:
        result['master']=master_state(capture=source)
    if 'gaze_form' in card:
        import gaze_review
        result['gaze_form']=gaze_review.measure(scene,card)
        require(result['gaze_form']['status']=='pass','Gaze or return failed on reopen')
    if 'boot_form' in card:
        import boot_review
        result['boot_form']=boot_review.check(scene,card)
        require(boot_review.valid(result['boot_form'],card),'Invalid boot fit or ground contact on reopen')
    if 'lower_form' in card:
        import lower_review
        result['lower_form']=lower_review.check(scene,card)
        require(lower_review.valid(result['lower_form'],card),'Invalid knees, lining or trim on reopen')
        if scene.get('atelier_performance') and card['outfit'] in ('haori','orbit'):
            result['lower_motion']=lower_review.motion(scene,card)
            require(lower_review.motion_ok(result['lower_motion'],card['outfit']),'Invalid animated hem')
    if 'sleeve_form' in card:
        import sleeve_review
        result['sleeve_form']=sleeve_review.check(scene)
        require(sleeve_review.valid(result['sleeve_form']),'Invalid sleeve seam or elbow on reopen')
    if 'hand_form' in card:
        import hand_review
        result['hand_form']=hand_review.check(scene,card)
        require(hand_review.valid(result['hand_form']),'Invalid hand geometry or grip on reopen')
    if 'bob_layers' in card:
        import bob_review
        result['bob_layers']=bob_review.check(scene.objects,card)
        require(bob_review.valid(result['bob_layers']),'Invalid bob on reopen')
        if scene.get('atelier_performance'):
            result['bob_mm']=bob_review.motion(scene)
            require(bob_review.drift_ok(result['bob_mm']),'Bob drift or missing motion')
    if source:
        return result
    if scene.get('atelier_eyes') or 'sculpt' in card:
        result['eyes']=blink_review.measure(scene)
        require(result['eyes']['status']=='pass','Incomplete eye closure on delivery')
    if 'face_form' in card:
        import face_review
        result['face_form']=face_review.measure(scene,card)
        require(result['face_form']['status']=='pass','Invalid facial relief or lash on delivery')
        if scene.get('atelier_performance'):
            whites={} if card.get('blink_mode')=='occlusion' else None
            result['strokes']=face_review.strokes(scene,card,whites)
            if whites is not None:
                import occlusion_review
                require(occlusion_review.whites_ok(whites),'Eye white intersects the animated face')
                result['whites']=whites
            require(not face_review.stroke_issues(result['strokes']),'Facial accents leave the skin')
    if scene.get('atelier_surface') and 'relief' in card:
        result['painted']=layers.painted(scene)
    return result
