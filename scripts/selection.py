"""Bind a variation's visual decision to an intact, reviewed local model history."""
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import motion_review
import quality as q
import art_direction
import stage_checks
from quality import digest, read, require

SCHEMA = 'atelier-selection-1'
ACCEPTED = ('confirmed', 'delegated')
CHECKS = {'match':'检查变化部位和同机位全身画面', 'protected':'核对保留项、动作、撤回与限制'}
EDIT = {'finish','replay','undo-finish'}


@dataclass(frozen=True)
class History:
    clay: Path
    paint: Path
    folder: Path
    model: Path
    card: dict
    head: str
    entries: list
    tracks: dict

    @property
    def latest(self):
        return self.entries[-1]


def parent_art(history):
    # Only inherit direction from the already verified source, never from a new prompt.
    return (read(history.clay/'clay.json').get('model_goal') or {}).get('art')


def decision(row):
    require(row['schema']==SCHEMA and row['decision'] in (*ACCEPTED,'rejected')
            and isinstance(row['basis'],str) and row['basis'].strip(), 'Missing selection basis or decision')
    if row['decision']!='rejected':
        art=row.get('art')
        expected={**CHECKS,**art_direction.checks(art,'final')}
        q.observations(row['basis'],row['checks'],expected,strict=art is not None or row.get('review_protocol')==2)
        if art is not None:
            require(isinstance(row.get('art_views'),list) and row['art_views'],'Missing variation art views')
            art_direction.validate(art,'final',row['checks'],row['art_views'],q.resolved)


def entry(operation,head,verdict,blend,glb=None,**extra):
    return dict(operation=operation,head=head,decision=verdict,blend_sha256=blend,glb_sha256=glb,**extra)


def base(folder):
    current=q.state(folder)
    require(current['delivery']=='review_complete' and current['technical']=='pass',
            'Use a completed six-stage colour review')
    manifest=read(folder/'quality.json')
    prior=manifest['prior']
    clay=(folder/prior['folder']).resolve()
    original=read(clay/'quality.json')
    card=read(folder/'design.json')
    require('design.json' in manifest['evidence'] and manifest['source']=='character.blend'
            and ('design.json' not in original['evidence'] or card==read(clay/'design.json')),
            'Colour design does not match the white master')
    rig=read(folder/'rig-report.json')
    motion_review.audit_rig(rig,card['style']=='anime')
    tracks=motion_review.clip(folder/'character.glb',rig)
    if 'face_form' in card:
        import face_review
        face_review.correctives(tracks,required=True)
    report=read(folder/'report.json')
    require(all(report.get(k)=='pass' for k in ('wave','blink','restored')), 'Missing movement tests')
    require(current['reviews'].keys()==q.STAGES.keys(), 'Incomplete stage decisions')
    if 'relief' in card and report.get('surface') in ('plum','satin'):
        high=read(folder/'surface-audit.json')['reopened']['high']
        motion_review.high_check(high)
        require(high['vertices']==read(clay/'clay.json')['relief']['high'], 'Wrong painted sculpt')
    chain=[entry('clay',prior['head'],current['reviews']['form'],report['source_sha256']),
           entry('develop',current['head'],current['reviews']['final'],current['source_sha256'],
                 rig['glb_sha256'],surface=report.get('surface','palette'))]
    return History(clay,folder,folder,Path(current['source']),card,current['head'],chain,tracks)


def proof_names(op):
    if op=='perform':
        return ['before.json','after.json','before-action.json','rig-source.json']
    if op=='jacket':
        return ['before.json','after.json']
    return ['inventory.json','reopened.json','difference.json']+(
        ['base.json','edit.json'] if op=='replay' else [])


def snapshots(folder,op):
    return tuple(read(folder/name) for name in proof_names(op)[:2])


def check_delta(folder,parent,report,look,change):
    from atelier import diff,restored_inventory,replay_value
    op=report['operation']
    before,after=snapshots(folder,op)
    if parent.folder!=parent.paint:
        _,previous=snapshots(parent.folder,parent.latest['operation'])
        require(before==previous,'Inventory differs from the selected parent')
    tracks=motion_review.clip(folder/'character.glb',read(folder/'rig-report.json'),look['visible'])
    if 'boot_form' in parent.card:
        import boot_review
        require(boot_review.exchange_ok(read(folder/'rig-report.json')),
                'Edited variant lost the approved boot motion')
    if 'lower_form' in parent.card:
        import lower_review
        lower=read(parent.clay/'clay.json')['lower_form']
        require(lower_review.exchange_ok(folder/'character.glb',tracks,lower),
                'Edited variant lost the approved knee shapes')
    if op=='perform':
        require(parent.folder==parent.paint and report['review_head']==parent.head,
                'Expression source is not the reviewed colour master')
        plan=read(folder/'performance.json')
        require(stage_checks.protect(before,after,plan)==report['modified_meshes'],
                'Untracked expression changes')
        source=read(folder/'before-action.json')
        current=read(folder/'rig-source.json')['frames']
        require(stage_checks.verify_tracks(plan,current,source)==report['new_channels']
                and len(tracks)==len(parent.tracks)+report['new_channels']
                and all(tracks.get(k)==v for k,v in parent.tracks.items()),'Lost original motion')
        return tracks
    if op=='jacket' and 'sleeve_form' in parent.card:
        import sleeve_review
        evidence=read(parent.clay/'clay.json')['sleeve_form']
        require(sleeve_review.toggle_ok(parent.tracks,tracks,evidence,look['state']),
                'Jacket switch changed protected motion or the sleeve corrective')
    else:
        require(tracks==parent.tracks,'Motion changed during jacket or material edit')
    if op=='jacket':
        require(before==after,'Jacket changed protected data')
        if parent.folder!=parent.paint:
            require(read(folder/'switch.json')['before']==read(parent.folder/'painted.json')['outfit'],
                    'Wrong initial jacket set')
        return tracks
    edit=read(folder/'review.json')
    name,idx,value=edit['target'],edit['slot'],edit['roughness']
    delta=read(folder/'difference.json')
    for view in ('hero','local','turn'):
        d=delta[view]
        require(0<=d['above_002']<=d['changed']<=d['pixels'] and d['pixels']>0
                and motion_review.number(d['max_linear']) and d['max_linear']>=0,
                'Invalid image comparison for '+view)
    require(delta['local']['above_002']>0 and delta['local']['max_linear']>.002,
            'No measured detail change')
    require(name in before['objects'] and type(idx) is int and 0<=idx<len(before['objects'][name]['slots']),
            'Invalid target material slot')
    if op in ('finish','replay'):
        require(edit['inputs_sha256']['source']==parent.latest['blend_sha256']
                and diff(before,after,name,idx,value)=='pass','Delta is not isolated')
    if op in ('replay','undo-finish'):
        require(change and change.latest['operation'] in ('finish','replay') and change.card==parent.card,
                'Use the selected edit for this character')
        original=read(change.folder/'review.json')
        require((name,idx)==(original['target'],original['slot']), 'Different local edit')
        a,b=snapshots(change.folder,change.latest['operation'])
        if op=='replay':
            require(edit['inputs_sha256']['base']==original['source_hash']
                    and edit['inputs_sha256']['edit']==change.latest['blend_sha256']
                    and read(folder/'base.json')==a and read(folder/'edit.json')==b
                    and replay_value(a,before,b,name,idx)==value, 'Replayed change does not match')
        else:
            require(edit['previous_candidate_sha256']==change.latest['blend_sha256']
                    and restored_inventory(a,b,before,name,idx,original['roughness'])==after,
                    'Rollback does not restore protected fields')
    return tracks


def validate_row(folder,row,report,look,seen):
    decision(row)
    require(row['manifest']==digest(folder/'variant.json') and report['views'],
            'Selection needs unchanged evidence and rendered views')
    manifest=read(folder/'variant.json')
    if manifest.get('review_protocol')==2:
        require(row.get('review_protocol')==2,'Missing review protocol')
    if row.get('review_protocol')==2:
        q.verify_authority(folder,row,'selection',report['blend_sha256'])
    if row['attachments']:
        q.verify(folder,row['attachments'])
    if row['decision']=='rejected':
        return None
    op=report['operation']
    if op=='replay' and manifest.get('review_protocol')==2:
        from atelier import check_placement
        filenames=['placement-'+name+'.json' for name in ('base','edit','inventory')]
        require(set(filenames)<=manifest['evidence'].keys(),'Missing placement proof')
        base,edit,current=(read(folder/name) for name in filenames)
        check_placement(base,edit)
        check_placement(base,current)
    names=proof_names(op)
    require(set(row['proof'])==set(names),'Missing proof files')
    q.verify(folder,row['proof'])
    parent_path=(folder/row['parent']).resolve()
    if report.get('source_folder'):
        require((folder/report['source_folder']).resolve()==parent_path, 'Unexpected source directory')
    parent=trace(parent_path,seen)
    require(row.get('art')==parent_art(parent) and (not row.get('art') or row['art_views']==report['views']),
            'Variation no longer matches the original art direction or images')
    require(parent.head==row['previous'] and parent.latest['blend_sha256']==report['source_sha256']
            and parent.card==read(folder/'design.json'), 'Stale parent or mixed character')
    sculpt=read(parent.clay/'clay.json')['relief']
    high=read(folder/'high-error.json')
    require(high['vertices']==sculpt['high'], 'Wrong reference sculpt size')
    if op=='perform':
        contacts=read(folder/'contacts.json')['frames']
        construction=read(parent.clay/'clay.json')['construction']
        require(contacts['1']['meshes']==sum(construction['parts'].values())
                and contacts['1']['pairs']==construction['poses']['rest']['pairs'],
                'Contacts do not cover the approved parts')
    change=None
    if op in ('replay','undo-finish'):
        path=(folder/row['change']).resolve()
        if report.get('change_folder'):
            require((folder/report['change_folder']).resolve()==path,'Wrong edit source folder')
        change=parent if path==parent_path else trace(path,seen)
        require(change.head==row['change_head'],'Previous finish selection changed')
    tracks=check_delta(folder,parent,report,look,change)
    return parent,tracks


def trace(folder,seen=frozenset()):
    folder=folder.resolve()
    require(folder not in seen,'Circular selection history')
    if not (folder/'variant.json').is_file():
        return base(folder)
    path=folder/'selection.json'
    require(path.is_file(),'Review this variant first with quality.py select')
    row=read(path)
    report,look=q.verified_variant(folder)
    checked=validate_row(folder,row,report,look,seen|{folder})
    require(checked is not None,'This variation was rejected')
    parent,tracks=checked
    op=report['operation']
    model='candidate.blend' if op in EDIT else 'character.blend'
    head=digest(path)
    meta={'jacket':look['state'],'visible':report['visible'],'morphs':report['morph_channels']}
    if op in EDIT:
        edit=read(folder/'review.json')
        meta.update(target=edit['target'],slot=edit['slot'],roughness=edit['roughness'])
    if op in ('replay','undo-finish'):
        meta['change_head']=row['change_head']
    step=entry(op,head,row['decision'],report['blend_sha256'],report['glb_sha256'],**meta)
    return History(parent.clay,parent.paint,folder,folder/model,parent.card,head,parent.entries+[step],tracks)


def directories(history):
    """All reviewed ancestors and edit branches, so a handoff never lands in one of them."""
    result={history.paint,history.clay}
    pending=[history.folder]
    while pending:
        current=pending.pop()
        if current in result:
            continue
        result.add(current)
        if (current/'selection.json').is_file():
            rec=read(current/'selection.json')
            pending.extend((current/rec[k]).resolve() for k in ('parent','change') if k in rec)
        elif (current/'quality.json').is_file():
            prior=read(current/'quality.json')['prior']
            if prior:
                result.add((current/prior['folder']).resolve())
    return result


def select(folder,verdict,basis,checks,*,parent=None,change=None,attachments=(),authority=None):
    folder=folder.resolve()
    path=folder/'selection.json'
    require(not path.exists(),'A selection already exists. Keep it and build a new variation.')
    report,look=q.verified_variant(folder)
    row=dict(schema=SCHEMA,review_protocol=2,manifest=digest(folder/'variant.json'),decision=verdict,basis=basis,checks=checks,
             attachments=q.fingerprint(folder,attachments),utc=datetime.now(timezone.utc).isoformat())
    q.bind_authority(folder,row,authority)
    q.verify_authority(folder,row,'selection',report['blend_sha256'])
    if verdict!='rejected':
        if parent is None:
            require(report.get('source_folder'),'Give --parent for an older variation')
            parent=folder/report['source_folder']
        parent=parent.resolve()
        history=trace(parent)
        art=parent_art(history)
        if art:
            row.update(art=art,art_views=report['views'])
        row.update(parent=q.label(parent,folder),previous=history.head,
                   proof=q.fingerprint(folder,[folder/k for k in proof_names(report['operation'])]))
        if report['operation'] in ('replay','undo-finish'):
            if change is None:
                change=folder/report['change_folder'] if report.get('change_folder') else parent
            change=change.resolve()
            row.update(change=q.label(change,folder),change_head=trace(change).head)
    validate_row(folder,row,report,look,{folder})
    q.write(path,row)
    return status(folder)


def status(folder):
    folder=folder.resolve()
    report,look=q.verified_variant(folder)
    path=folder/'selection.json'
    verdict,head='pending',None
    if path.is_file():
        row=read(path)
        verdict=row['decision']
        if verdict=='rejected':
            validate_row(folder,row,report,look,{folder})
            head=digest(path)
        else:
            head=trace(folder).head
    art=None
    if path.is_file():
        art=row.get('art')
    elif report.get('source_folder'):
        source=(folder/report['source_folder']).resolve()
        if (source/'quality.json').exists() or (source/'selection.json').exists():
            art=parent_art(trace(source))
    return dict(technical='pass',operation=report['operation'],art_review=verdict,head=head,art=art,
                delivery='review_complete' if verdict in ACCEPTED else 'pending',
                next_checks={**CHECKS,**art_direction.checks(art,'final')} if verdict=='pending' else {},rig=report['rig'],
                morph_channels=report['morph_channels'],jacket=look['state'],visible=report['visible'],
                views=report['views'],review_views=report['views'],source_sha256=report['source_sha256'],
                blend_sha256=report['blend_sha256'],glb_sha256=report['glb_sha256'])
