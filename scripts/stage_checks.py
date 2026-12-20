"""Validate a performance copy. Numerical motion and tagged contacts are separate checks."""
import math
import json

from quality import require


def weights(values, channel):
    if channel in ('Smile','Focus','Curious'):
        return values[channel]
    group=channel.removesuffix('Left').removesuffix('Right')
    sign=1 if channel.endswith('Left') else -1
    require(group in ('Wisp','Lock','Hem') and channel in (group+'Left',group+'Right'),
            'Unexpected performance channel')
    return [max(0.,sign*v) for v in values[group]]


def protect(before,after,plan):
    """Only the listed shape keys and their new actions may appear."""
    for key in ('images','libraries','armatures','materials','blender'):
        require(before[key]==after[key],key+' changed during performance')
    require(before['objects'].keys()==after['objects'].keys(),'Objects changed')
    require(all(after['actions'].get(k)==v for k,v in before['actions'].items()),'Original action changed')
    by_name={}
    for channel,targets in plan['targets'].items():
        require(targets and len(targets)==len(set(targets)),'Empty or duplicated targets')
        for name in targets:
            by_name.setdefault(name,[]).append(channel)
    require(by_name.keys()<=before['objects'].keys(),'Missing performance objects')
    require(len(after['actions'])==len(before['actions'])+len(by_name),'Unexpected new actions')
    for name,obj in before['objects'].items():
        current=after['objects'][name]
        if name in by_name:
            require(not obj['keys'] and current['keys']==['Basis',*by_name[name]] and current['shape'],
                    'Unexpected shapes on '+name)
            current=dict(current,keys=[],shape=None)
        require(obj==current,'Protected mesh changed '+name)
    return len(by_name)


def verify_tracks(plan,frames,original):
    """Compare the exported copy to the full greeting, including all legacy morphs."""
    require(len(frames)==len(original)==49 and frames.keys()==original.keys(),'Frame range changed')
    require(set(plan['curves'])=={'Smile','Curious','Focus','Wisp','Lock','Hem'}
            and {'Smile','Curious','Focus','WispLeft','WispRight'}<=plan['targets'].keys(),
            'Missing performance channels')
    expected={}
    core={'SM_Mouth','SM_Lip','SM_Brow.L','SM_Brow.R','SM_Face'}
    for name,targets in plan['targets'].items():
        if name in ('Smile','Curious','Focus'):
            require(core<=set(targets),'Incomplete expression '+name)
        else:
            group=name.removesuffix('Left').removesuffix('Right')
            require(plan['targets'].get(group+'Left')==plan['targets'].get(group+'Right'),
                    'Unpaired motion '+name)
        values=weights(plan['curves'],name)
        require(len(values)==49 and all(math.isfinite(v) and 0<=v<=1 for v in values)
                and values[0]==values[-1]==0 and max(values)>.001,'Invalid or muted track '+name)
        for obj in targets:
            expected[obj+'/'+name]=values
    for i in range(49):
        row=frames[str(i+1)]
        base=original[str(i+1)]
        require(row['pose']==base['pose'] and base['morph'].keys().isdisjoint(expected),
                'Original action conflict')
        require(row['morph'].keys()==base['morph'].keys()|expected.keys()
                and all(row['morph'][k]==v for k,v in base['morph'].items()),'Original morph changed')
        require(all(abs(row['morph'][k]-v[i])<.000002 for k,v in expected.items()),
                'Unexpected morph value on frame '+str(i+1))
    return len(expected)


def displacements(scene,plan):
    import numpy as np
    from performance import points
    result={}
    for name,targets in plan['targets'].items():
        values=weights(plan['curves'],name)
        peak=0.
        for target in targets:
            obj=scene.objects[target]
            keys=obj.data.shape_keys.key_blocks
            base=points(obj)
            xyz=np.empty(base.size,dtype='f')
            keys[0].data.foreach_get('co',xyz)
            require(np.array_equal(xyz.reshape(-1,3),base),'Basis changed '+target)
            keys[name].data.foreach_get('co',xyz)
            distance=np.linalg.norm(xyz.reshape(-1,3)-base,axis=1)
            require(not keys[name].mute and np.isfinite(distance).all() and np.max(distance)>0,
                    'Missing active deformation on '+target)
            peak=max(peak,float(np.max(distance))*max(values)*1000.)
        require(peak>.001,'Motion has no measurable effect '+name)
        result[name]=dict(peak_mm=round(peak,6),objects=len(targets),frame=values.index(max(values))+1)
    return result


def contacts(scene,plan):
    import construction_review as cr
    import sculpt_review
    import highform
    import numpy as np
    parts=[o for o in scene.objects if o.get('atelier_role')]
    body=scene.objects['SM_Body']
    others=[o for o in parts if o!=body]
    require(sculpt_review.valid_stack(body),'Missing multiresolution body')
    card=json.loads(scene['design'])
    require(not cr.inventory(parts,card)['blockers'],'Invalid garment construction')
    level=body.modifiers[0].levels
    require(level==1,'Expected animation at level 1')
    rows={}
    errors=[]
    stats=displacements(scene,plan)
    try:
        for f in range(1,50):
            scene.frame_set(f)
            sample=cr.surface_sample(parts)
            if (sample['hits'] or not cr.seams_ok(sample['armholes']) or
                    sample['meshes']!=len(parts) or not sample['pairs']):
                errors.append([f,1,sample['hits'],sample['armholes']])
            rows[str(f)]=sample
            if f in (1,24,49) or sample['hits']:
                print('contacts',f,'level 1',sample['hits'],flush=True)
        body.modifiers[0].levels=3
        for f in range(1,50):
            scene.frame_set(f)
            sample=sculpt_review.contacts(body,others)
            xyz=highform.coords(highform.evaluated(body).data)
            if f==1:
                start=xyz.copy()
            require(len(xyz)==len(start)==sample['vertices'] and np.isfinite(xyz).all()
                    and sample['self_checked'] and sample['pairs']==len(others),'Incomplete high surface')
            motion=float(np.max(np.linalg.norm(xyz-start,axis=1)))*1000
            if sample['hits'] or (f==49 and motion>.01) or (f==23 and motion<=1):
                errors.append([f,3,sample['hits'],motion])
            rows[str(f)]['high']=dict(sample,motion_mm=round(motion,6))
            if f in (1,24,49) or f%10==0 or sample['hits']:
                print('contacts',f,'level 3',sample['hits'],flush=True)
    finally:
        body.modifiers[0].levels=level
        scene.frame_set(1)
    extra={}
    if 'lower_form' in card and card['outfit'] in ('orbit','haori'):
        import lower_review
        extra['lower_motion']=lower_review.motion(scene,card)
        if not lower_review.motion_ok(extra['lower_motion'],card['outfit']):
            errors.append('Animated hem or lining collision')
    if 'face_form' in card:
        import face_review
        extra['strokes']=face_review.strokes(scene,card)
        errors.extend(face_review.stroke_issues(extra['strokes']))
    return dict(status='fail' if errors else 'pass',errors=errors,frames=rows,channels=stats,**extra,
        scope='Local basis deltas per channel. Level 1 tagged contacts and sleeve seams, '
              'level 3 body against tagged parts and itself. Excludes boots, trim and lock-to-lock contacts. Facial stroke centres are checked separately on face_form cards.')
