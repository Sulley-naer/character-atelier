"""Package reviewed local characters, preserving portable files and a verifiable source history."""
import stat
import re
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import blink_review
import design
import gallery
import layers
import motion_review
import quality as q
import selection
import viewer
from quality import digest, read, require, write

SCHEMA='atelier-delivery-1'
VERSION='1.13.0'
LEGACY_PAGES=('1.0.0','1.1.0','1.2.0','1.3.0','1.4.0','1.5.0','1.6.0','1.7.0','1.7.1','1.8.0','1.8.1')
PRE_STUDIO=LEGACY_PAGES+('1.8.2',)
PRE_ROOM=PRE_STUDIO+('1.8.3','1.8.4','1.9.0','1.10.0','1.11.0','1.11.1')
SUPPORTED=PRE_ROOM+('1.12.0','1.12.1',VERSION)
REQUIRED={'index.html','viewer.html','character.blend','character.glb','recovery/clay.blend',
          'records/reviews.json','records/rig-report.json','records/reopened.json','design.json'}


def signature(row):
    result={k:row[k] for k in ('decision','basis','checks','utc')}
    if 'assessment' in row:
        result['assessment']=row['assessment']
    if 'art' in row:
        result['art']=row['art']
    if 'three_view' in row:
        result['three_view']=row['three_view']
    if 'art_views' in row:
        result['art_views']=row['art_views']
    return result


def reviews(src):
    decisions={}
    for stage in q.ORDER:
        folder=src.clay if stage in q.ORDER[:3] else src.paint
        decisions[stage]=signature(read(folder/q.filename(stage)))
    edits=[]
    current=src.folder
    while current!=src.paint:
        record=read(current/'selection.json')
        edits.append(signature(record))
        current=(current/record['parent']).resolve()
    return dict(history=src.entries,stages=decisions,variations=edits[::-1],product=binding(src))


def view_sets(src):
    groups={'white':src.clay,'colour':src.paint}
    if src.folder!=src.paint:
        groups['final']=src.folder
    return groups


def binding(src):
    """Keep only local product data, including checksums of the selected images."""
    clay=read(src.clay/'clay.json')
    views={}
    for key,d in view_sets(src).items():
        info=read(d/('variant.json' if key=='final' else 'quality.json'))
        views[key]={v:info['evidence'][v+'.png'] for v in read(d/'report.json')['views']}
    face=clay['views']['face']
    framing=dict(span=clay['span'],views=dict(face={k:face[k] for k in ('target','ortho_scale')}))
    return dict(design=design.rebuild_card(src.card),framing=framing,
                measurements=read(src.paint/'report.json').get('measurements'),views=views,
                eyes='blink_geometry' in clay,sculpt=clay.get('relief',{}).get('high'))


def check_binding(meta,data,summary,card):
    record=data['product']
    require(record['design']==card and record['measurements']==meta['measurements']
            and (not record['eyes'] or 'eyes' in summary)
            and record['sculpt']==summary.get('high',{}).get('vertices'),'Different reviewed product')
    groups=meta['views']
    if 'boot_form' in card:
        import boot_review
        require(meta['version'] not in ('1.0.0','1.1.0','1.2.0','1.3.0','1.4.0','1.5.0','1.6.0')
                and boot_review.VIEWS.keys()<=set(groups['white'])
                and boot_review.COLOUR.keys()<=set(groups['colour']),'Missing footwear views')
    if 'lower_form' in card:
        import lower_review
        require(meta['version'] not in ('1.0.0','1.1.0','1.2.0','1.3.0','1.4.0','1.5.0')
                and lower_review.VIEWS.keys()<=set(groups['white'])
                and lower_review.COLOUR.keys()<=set(groups['colour']),'Missing lower garment views')
    if 'sleeve_form' in card:
        import sleeve_review
        require(meta['version'] not in ('1.0.0','1.1.0','1.2.0','1.3.0','1.4.0')
                and sleeve_review.VIEWS.keys()<=set(groups['white'])
                and sleeve_review.COLOUR.keys()<=set(groups['colour']),'Missing sleeve views')
    if 'hand_form' in card:
        import hand_review
        require(meta['version'] not in ('1.0.0','1.1.0','1.2.0','1.3.0')
                and hand_review.VIEWS.keys()<=set(groups['white'])
                and hand_review.COLOUR.keys()<=set(groups['colour']),'Missing hand views')
    if 'bob_layers' in card:
        import bob_review
        require(meta['version'] not in ('1.0.0','1.1.0','1.2.0')
                and bob_review.VIEWS.keys()<=set(groups['white'])
                and bob_review.COLOUR.keys()<=set(groups['colour']),'Missing layered bob views')
    if any(k in card for k in ('gaze_form','palm_form','drape_form')):
        require(meta['version'] in ('1.8.0','1.8.1','1.8.2','1.8.3','1.8.4','1.9.0','1.10.0','1.11.0','1.11.1','1.12.0','1.12.1',VERSION),'Unexpected pre-1.8 design')
    if 'gaze_form' in card:
        import gaze_review
        require(all(gaze_review.VIEWS.keys()<=set(groups[k]) for k in ('white','colour')),
                'Missing gaze views')
    if card.get('blink_mode')=='occlusion':
        import occlusion_review
        require(meta['version'] not in ('1.0.0','1.1.0') and occlusion_review.VIEWS.keys()<=set(groups['white'])
                and occlusion_review.COLOUR.keys()<=set(groups['colour']),
                'Missing eye occlusion views')
    if 'face_form' in card:
        import face_review
        require(meta['version']!='1.0.0' and face_review.VIEWS<=set(groups['white'])
                and record['eyes'] is True and 'eyes' in summary,'Missing facial sculpt views')
    require({key:list(rows) for key,rows in record['views'].items()}==groups,
            'Views or order differ from reviewed product')
    for key,rows in record['views'].items():
        for view,expected in rows.items():
            require(meta['files']['views/'+key+'/'+view+'.png']==expected,'Wrong reviewed image')
    require(('recovery' in summary)==('final' in groups),'Wrong recovery inventory')
    if 'recovery' in summary:
        backup=summary['recovery']
        motion_review.high_check(backup['high'])
        require(backup['blend_sha256']==meta['files']['recovery/paint.blend']
                and backup['high']['vertices']==record['sculpt'] and backup['actions']>0
                and backup['meshes']==summary['meshes']
                and len(backup['images'])==backup['packed']==summary['packed']>0
                and re.fullmatch('[0-9a-f]{64}',backup['master']),'Missing paint recovery evidence')
    if 'final' in groups:
        last=data['history'][-1]
        views=motion_review.VIEWS.get(last['operation'],motion_review.VIEWS['edit'])
        extra=['flutter'] if last['operation']=='perform' else []
        require(groups['final'] in (views,views+extra),'Wrong final view set')
    allowed=REQUIRED|{'views/'+g+'/'+k+'.png' for g,views in groups.items() for k in views}
    if 'final' in groups:
        allowed.add('recovery/paint.blend')
    if 'paint' in summary:
        allowed.add('records/painted.json')
    require(meta['files'].keys()==allowed,'Wrong set of delivered files')


def check_preview(folder,meta,data,rig,summary,painted):
    import handoff
    expected=viewer.delivery_config(folder,data['product']['design'],data['product']['framing'],rig,painted)
    page=viewer.render(folder,folder/'viewer.html',(),expected,'',home='index.html',
                       legacy=meta['version'] in LEGACY_PAGES,studio=meta['version'] not in PRE_STUDIO,
                       room=meta['version'] not in PRE_ROOM)
    require((folder/'viewer.html').read_text('utf8')==page,'Viewer differs from delivered model or runtime')
    require((folder/'index.html').read_text('utf8')==handoff.render(meta,data,rig,summary),
            'Book differs from reviewed evidence')


def validate_reviews(data,*,sleeves=False):
    chain,stages,changes=data['history'],data['stages'],data['variations']
    require(stages.keys()==q.STAGES.keys() and len(chain)==len(changes)+2,'Incomplete history')
    assessment=stages['form'].get('assessment')
    art=assessment['goal'].get('art') if assessment else None
    views=data.get('product',{}).get('views',{})
    if art is not None:
        require(set(assessment['views'])==set(views.get('white',{})),'Wrong art review images')
        if art.get('route')=='cel':
            require(q.art_direction.PREVIEWS.keys()<=set(assessment['views']),'Missing cel previews')
    notes=[]
    tri=stages['form'].get('three_view')
    if assessment and assessment['goal'].get('screen'):
        require(tri and tri.get('screen',{}).get('spec')==assessment['goal']['screen'],
                'Delivery perspective does not match the original brief')
    side_notes=[]
    for key in q.ORDER:
        row=stages[key]
        require(row.get('art')==art,'Inconsistent art direction')
        require(row.get('three_view')==tri,'Inconsistent references or revision plan')
        group='white' if key in q.ORDER[:3] else 'colour'
        q.validate_decision(key,row['decision'],row['basis'],row['checks'],assessment=row.get('assessment'),
                            art=art,views=views.get(group,{}),tri=tri)
        require(row['decision']!='rejected','Rejected stage '+key)
        notes=q.art_direction.review_notes(notes,art,row['checks'])
        side_notes=q.threeview.validate(tri,key,row['checks'],views.get(group,{}),side_notes)
    require([r['operation'] for r in chain[:2]]==['clay','develop']
            and stages['form']['decision']==chain[0]['decision']
            and stages['final']['decision']==chain[1]['decision'],'Wrong source decisions')
    for row,change in zip(chain[2:],changes):
        require(change.get('art')==art,'Wrong variation art direction')
        selection.decision(dict(change,schema=selection.SCHEMA))
        require(row['operation'] in selection.EDIT|{'perform','jacket'} and
                change['decision']==row['decision'],'Inconsistent variant decision')
    if changes and art:
        require(set(changes[-1]['art_views'])==set(views.get('final',{})),'Wrong last variation art images')
    for i,record in enumerate(chain):
        allowed=(*selection.ACCEPTED,'assessed') if i==0 else selection.ACCEPTED
        require(record['decision'] in allowed and all(
            re.fullmatch('[0-9a-f]{64}',record[k] or '') for k in
            (('head','blend_sha256','glb_sha256') if i else ('head','blend_sha256'))),
            'Unselected model or missing fingerprint')
    require(len({s['head'] for s in chain})==len(chain),'Circular review history')
    require(chain[1]['surface'] in ('plum','satin','palette'),'Unexpected surface version')
    previous='on'
    for i,step in enumerate(chain[2:],2):
        op=step['operation']
        require(motion_review.positive(step['visible']) and motion_review.positive(step['morphs'])
                and step['jacket'] in ('on','off') and (step['jacket']!=previous)==(op=='jacket')
                and (op!='perform' or i==2),'Wrong operation sequence')
        if i>2:
            delta=(1 if step['jacket']=='on' else -1) if sleeves and op=='jacket' else 0
            require(step['morphs']==chain[i-1]['morphs']+delta and
                    (op=='jacket' or step['visible']==chain[i-1]['visible']),'Unexpected motion or visibility')
        if op in selection.EDIT:
            require(isinstance(step['target'],str) and step['target'] and type(step['slot']) is int
                    and step['slot']>=0 and motion_review.number(step['roughness'])
                    and 0<=step['roughness']<=1,'Bad material change')
        if op in ('replay','undo-finish'):
            require(re.fullmatch('[0-9a-f]{64}',step['change_head'])
                    and step['change_head'] not in {x['head'] for x in chain[i:]},'Bad change reference')
        previous=step['jacket']
    return chain


def validate_reopen(summary,rig,card):
    motion_review.audit_rig(rig,card['style']=='anime')
    require(summary['blender']==rig['blender'] and summary['actions']>0
            and summary['meshes']>=rig['skinned_meshes'], 'Missing actual Blender inspection')
    if 'gaze_form' in card or 'gaze_form' in summary or 'gaze' in rig.get('surfaces',{}):
        import gaze_review
        require('gaze_form' in card,'Unexpected gaze data')
        data=summary.get('gaze_form')
        require(gaze_review.exchange_ok(rig) and not gaze_review.issues(data,card)
                and data.get('status')=='pass' and data.get('blockers')==[],'Failed gaze verification')
    if card.get('blink_mode')=='occlusion':
        import occlusion_review
        require(occlusion_review.exchange_ok(rig),'Missing eye subframe comparison')
        if 'strokes' in summary or 'whites' in summary:
            require(occlusion_review.whites_ok(summary.get('whites')),
                    'Missing or failed eye clearance during expression')
    if 'eyes' in summary or 'sculpt' in card:
        eyes=summary['eyes']
        require(eyes['schema']==blink_review.protocol(card) and eyes['status']=='pass'
                and not eyes['blockers'] and not blink_review.issues(eyes),'Eye closure failed on reopen')
    if 'boot_form' in card or 'boot_form' in summary or 'boots' in rig.get('surfaces',{}):
        import boot_review
        require('boot_form' in card and boot_review.valid(summary.get('boot_form'),card)
                and boot_review.exchange_ok(rig),'Boot or toe check failed on reopen')
    if 'lower_form' in card or 'lower_form' in summary or 'lower_motion' in summary:
        import lower_review
        require('lower_form' in card and lower_review.valid(summary.get('lower_form'),card),
                'Lower garment or knee check failed on reopen')
        if 'lower_motion' in summary:
            require(lower_review.motion_ok(summary['lower_motion'],card['outfit']),
                    'Lower garment motion failed on reopen')
    if 'sleeve_form' in card or 'sleeve_form' in summary:
        import sleeve_review
        require('sleeve_form' in card and sleeve_review.valid(summary.get('sleeve_form')),
                'Sleeve geometry or seam failed on reopen')
    if 'hand_form' in card or 'hand_form' in summary:
        import hand_review
        require('hand_form' in card and hand_review.valid(summary.get('hand_form')),
                'Hand geometry or grip failed on reopen')
    if 'bob_layers' in card or 'bob_layers' in summary:
        import bob_review
        require('bob_layers' in card and bob_review.valid(summary.get('bob_layers')),
                'Layered bob failed on reopen')
    if 'face_form' in card or 'face_form' in summary:
        import face_review
        data=summary.get('face_form')
        require('face_form' in card and not face_review.issues(data)
                and data.get('status')=='pass' and data.get('blockers')==[],
                'Facial sculpt checks failed on reopen')
    if 'strokes' in summary:
        import face_review
        require('face_form' in card and not face_review.stroke_issues(summary['strokes']),
                'Invalid facial stroke attachment on reopen')
    if 'relief' in card:
        motion_review.high_check(summary['high'])


def audit_files(folder,manifest):
    files=manifest['files']
    require(REQUIRED<=files.keys(),'Incomplete portable files')
    found=set()
    pending=[folder]
    while pending:
        for p in pending.pop().iterdir():
            redirected=getattr(p.lstat(),'st_file_attributes',0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            require(not redirected and not p.is_symlink() and p.resolve().is_relative_to(folder),
                    'Unexpected redirected item')
            if p.is_dir():
                pending.append(p)
            elif p!=folder/'manifest.json':
                require(p.is_file() and p.stat().st_size>0,'Wrong file type or empty delivery file')
                found.add(p.relative_to(folder).as_posix())
    require(found==files.keys(),'Delivery file set changed: '+', '.join(sorted(found^files.keys())[:5]))
    q.verify(folder,files)


def verify(folder,*,source=None,reopen=None,expected=None):
    """Portable checks never follow a path from a receipt back into another project."""
    folder=folder.resolve(strict=True)
    receipt=folder/'manifest.json'
    require(receipt.is_file() and not receipt.is_symlink(),'Missing manifest')
    manifest_hash=digest(receipt)
    if expected is not None:
        require(expected.lower()==manifest_hash,'Wrong manifest fingerprint')
    meta=read(receipt)
    require(meta['schema']==SCHEMA and meta['version'] in SUPPORTED,'Unexpected delivery format or version')
    audit_files(folder,meta)
    files=meta['files']
    data=read(folder/'records/reviews.json')
    card=read(folder/'design.json')
    chain=validate_reviews(data,sleeves='sleeve_form' in card)
    last=chain[-1]
    rig=read(folder/'records/rig-report.json')
    summary=read(folder/'records/reopened.json')
    require(design.rebuild_card(card)==card and card['name']==meta['name']
            and chain[0]['blend_sha256']==files['recovery/clay.blend']
            and last['head']==meta['head'] and last['blend_sha256']==rig['blend_sha256']==files['character.blend']
            and last['glb_sha256']==rig['glb_sha256']==files['character.glb'],'Model or provenance changed')
    if len(chain)>2:
        require(files['recovery/paint.blend']==chain[1]['blend_sha256'],'Wrong painted recovery point')
    groups=meta['views']
    require(set(groups)==({'white','colour','final'} if len(chain)>2 else {'white','colour'})
            and q.REQUIRED <= set(groups['white'])
            and {'hero','front','side','back','wave','blink'} <= set(groups['colour']),
            'Incomplete visual evidence')
    for key,views in groups.items():
        require(views and len(views)==len(set(views)) and all(
            k in gallery.LABELS and 'views/'+key+'/'+k+'.png' in files for k in views),
            'Missing or invalid view in '+key)
    check_binding(meta,data,summary,card)
    validate_reopen(summary,rig,card)
    if len(chain)>2:
        require(last['visible']==rig['skinned_meshes'] and last['morphs']==rig['morph_channels'],
                'Final movement or visible meshes changed')
    tracks=motion_review.clip(folder/'character.glb',rig)
    if 'lower_form' in card:
        import lower_review
        require(lower_review.exchange_ok(folder/'character.glb',tracks,summary['lower_form']),
                'Missing or damaged knee geometry or unexpected activation')
        flutter=card['outfit'] in ('orbit','haori') and any(r['operation']=='perform' for r in chain)
        require(('lower_motion' in summary)==flutter,'Missing or unexpected hem movement')
        if flutter:
            require(all('SM_'+key+'/Hem'+side in tracks for side in ('Left','Right')
                        for key in ('Skirt','Underhem','HemBinding0','HemBinding1')),
                    'Incomplete hem motion')
    if 'sleeve_form' in card:
        import sleeve_review
        require(sleeve_review.motion_ok(tracks,summary['sleeve_form'],last.get('jacket')!='off'),
                'Missing or unexpected sleeve flex animation')
    if 'bob_layers' in card:
        import bob_review
        animated=any(step['operation']=='perform' for step in chain)
        require(bob_review.motion_ok(tracks,animated) and ('bob_mm' in summary)==animated
                and (not animated or bob_review.drift_ok(summary['bob_mm'])),
                'Incomplete or contradictory bob movement')
    else:
        require('bob_mm' not in summary,'Unexpected bob movement')
    if 'face_form' in card:
        import face_review
        face_review.correctives(tracks,required=True)
        if any(step['operation']=='perform' for step in chain):
            require(not face_review.stroke_issues(summary.get('strokes')) and
                    all(name+'/'+kind in tracks for name in face_review.STROKES
                        for kind in ('Smile','Curious','Focus')),'Missing facial stroke motion or contact')
    painted=None
    if 'paint' in summary or chain[1].get('surface') in ('satin','plum') and 'relief' in card:
        painted=read(folder/'records/painted.json')
        motion_review.outfit(painted['outfit'])
        require(layers.exchange(folder/'character.glb',painted)==summary['paint']
                and painted['outfit']['state']==last.get('jacket','on'),'Wrong visible materials')
    check_preview(folder,meta,data,rig,summary,painted)
    if source is not None:
        history=selection.trace(source)
        require(reviews(history)==data and design.rebuild_card(history.card)==card
                and history.tracks==tracks, 'Source history no longer matches this delivery')
        for key,p in view_sets(history).items():
            require(read(p/'report.json')['views']==groups[key] and all(
                digest(p/(k+'.png'))==files['views/'+key+'/'+k+'.png'] for k in groups[key]),
                'Changed source views')
    if reopen is not None:
        fresh=reopen(folder)
        validate_reopen(fresh['summary'],fresh['rig'],card)
        require(design.rebuild_card(fresh['card'])==card and all(fresh['rig'][k]==rig[k] for k in
                ('blend_sha256','glb_sha256','bones','frames','fps','skinned_meshes','morph_channels'))
                and fresh['summary'].get('paint')==summary.get('paint') and fresh['painted']==painted
                and fresh['summary'].get('recovery')==summary.get('recovery')
                and fresh['summary'].get('boot_form')==summary.get('boot_form')
                and fresh['summary'].get('lower_form')==summary.get('lower_form')
                and fresh['summary'].get('lower_motion')==summary.get('lower_motion')
                and fresh['summary'].get('sleeve_form')==summary.get('sleeve_form')
                and fresh['summary'].get('hand_form')==summary.get('hand_form')
                and fresh['summary'].get('bob_layers')==summary.get('bob_layers')
                and fresh['summary'].get('bob_mm')==summary.get('bob_mm')
                and ('strokes' in fresh['summary'])==('strokes' in summary)
                and all(fresh['summary'][k]==summary[k] for k in ('meshes','packed','source_packed','actions'))
                and ('eyes' in fresh['summary'])==('eyes' in summary),'Reopened files differ from receipt')
        audit_files(folder,meta)
    require(digest(receipt)==manifest_hash,'Manifest changed during verification')
    return dict(status='pass',name=meta['name'],folder=str(folder),files=len(files),
                decision=last['decision'],operation=last['operation'],blender=rig['blender'],
                bones=rig['bones'],frames=rig['frames'],morph_channels=len(tracks),
                linked_source=source is not None,reopened_now=reopen is not None,
                manifest_sha256=manifest_hash,expected_checked=expected is not None)


def copy_model(origin,folder,target,expected):
    dest=folder/target
    require(not dest.exists(),'Existing delivery file')
    dest.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(origin,dest)
    require(digest(dest)==expected,'File changed while copying '+target)


def assemble(src,folder,reopen):
    import handoff
    chain=src.entries
    copy_model(src.model,folder,'character.blend',chain[-1]['blend_sha256'])
    copy_model(src.folder/'character.glb',folder,'character.glb',chain[-1]['glb_sha256'])
    copy_model(Path(q.state(src.clay)['source']),folder,'recovery/clay.blend',chain[0]['blend_sha256'])
    if len(chain)>2:
        copy_model(src.paint/'character.blend',folder,'recovery/paint.blend',chain[1]['blend_sha256'])
    (folder/'records').mkdir()
    write(folder/'design.json',design.rebuild_card(src.card))
    evidence=reviews(src)
    validate_reviews(evidence,sleeves='sleeve_form' in src.card)
    write(folder/'records/reviews.json',evidence)
    views={}
    for key,p in view_sets(src).items():
        views[key]=read(p/'report.json')['views']
        review=read(p/('variant.json' if key=='final' else 'quality.json'))
        for view in views[key]:
            require(view in gallery.LABELS,'Unknown camera '+view)
            name=view+'.png'
            copy_model(p/name,folder,'views/'+key+'/'+name,review['evidence'][name])
    fresh=reopen(folder)
    summary,rig=fresh['summary'],fresh['rig']
    validate_reopen(summary,rig,src.card)
    require(src.card==fresh['card'],'Design card differs from reopened master')
    if chain[1]['surface'] in ('plum','satin'):
        reference=read(src.paint/'paint.json')
        require({v['sha256'] for v in reference['textures'].values()}<=set(fresh['images'].values()),
                'Lost embedded paint images')
    if fresh['painted']:
        if len(chain)>2:
            require(read(src.folder/'painted.json')==fresh['painted'],'Changed material or jacket inventory')
        write(folder/'records/painted.json',fresh['painted'])
    write(folder/'records/rig-report.json',rig)
    write(folder/'records/reopened.json',summary)
    clay=read(src.clay/'clay.json')
    viewer.delivery(folder,src.card,clay,rig,fresh['painted'])
    meta=dict(schema=SCHEMA,version=VERSION,name=src.card['name'],head=src.head,views=views,
              measurements=read(src.paint/'report.json').get('measurements'),
              utc=datetime.now(timezone.utc).isoformat())
    handoff.build(folder,meta,evidence,rig,summary)
    meta['files']=q.fingerprint(folder,sorted(p for p in folder.rglob('*') if p.is_file()))
    write(folder/'manifest.json',meta)
    return verify(folder,source=src.folder)


def deliver(source,out,reopen):
    source=source.resolve(strict=True)
    out=out.resolve()
    require(not out.exists() and not out.is_relative_to(Path(__file__).resolve().parents[1]),
            'Use a new delivery directory outside the skill')
    src=selection.trace(source)
    require(not any(out.is_relative_to(p) for p in selection.directories(src)),
            'Keep the package outside the reviewed source folders')
    out.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='.atelier-build-') as tmp:
        folder=Path(tmp)/'package'
        folder.mkdir()
        result=assemble(src,folder,reopen)
        require(not out.exists(),'Output path has been taken')
        folder.rename(out)
    return dict(result,folder=str(out),index=str(out/'index.html'),reopened_now=True)
