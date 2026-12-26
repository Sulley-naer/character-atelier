"""Project-local character tools. Python 3.10+, Blender 5.3.1. No extra packages."""
import argparse, json, os, sys, subprocess, shutil, hashlib, math
from pathlib import Path
from blender_slot import run_blender
HERE=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,d):
    with p.open('x',encoding='utf8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def sha(path):
    with path.open('rb') as f:
        h=hashlib.sha256()
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
        return h.hexdigest()
def need(condition,why):
    if not condition:raise RuntimeError(why)
def launch(op,src=None,**kwargs):
    cfg={'op':op,'folder':str(root),'src':str(src) if src else None,**kwargs}
    path=root/('job-'+op+'.json')
    path.write_text(json.dumps(cfg,ensure_ascii=False),encoding='utf8')
    print('Blender',op,kwargs.get('ver',kwargs.get('file','')),flush=True)
    cmd=['-t','8','-P',str(HERE/'worker.py'),'--',str(path)]
    with (root/'workers.log').open('ab') as log:
        try:run_blender(exe,cmd,check=True,stdout=log,stderr=subprocess.STDOUT,timeout=1200)
        except subprocess.CalledProcessError:
            print((root/'workers.log').read_text('utf8',errors='replace')[-1800:],file=sys.stderr)
            raise
    path.unlink()
def diff(before,after,name,idx,value):
    obj=before['objects'][name]
    key=obj['slots'][idx]
    if name not in after['objects']:return 'target_missing'
    modified=after['objects'][name]
    if idx>=len(modified['slots']):return 'slot_missing'
    key2=modified['slots'][idx]
    if key2==key and before==after:return 'no_change'
    for region in ('armatures','actions','libraries','images'):
        if before[region]!=after[region]:return region+'_changed'
    if before['objects'].keys()!=after['objects'].keys():return 'objects_changed'
    for other,b0 in before['objects'].items():
        b1=after['objects'][other]
        if other==name:
            slots=list(b0['slots']);slots[idx]=key2
            if dict(b0,slots=slots)!=b1:return 'target_geometry_or_other_slots_changed'
            continue
        if b0!=b1:return 'protected_object_changed'
    if key2 in before['materials']:return 'shared_or_reused_material'
    for k,v in before['materials'].items():
        if k in after['materials'] and v!=after['materials'][k]:return 'protected_material_changed'
    expected=dict(before['materials'][key],name=key2,roughness=round(value,6))
    if after['materials'].get(key2)!=expected:return 'wrong_material_delta'
    return 'pass'
def motion_ok(p):
    rest=p['1'];wave=p['25']
    pos=lambda rec,k:rec[k]['center']
    arm=math.dist(pos(rest,'SM_Cuff.L'),pos(wave,'SM_Cuff.L'))
    need(arm>.45,'Arm did not move')
    gap=[math.dist(pos(x,'SM_Cuff.L'),pos(x,'SM_Hand.L')) for x in p.values()]
    need(max(gap)-min(gap)<.003,'Cuff drift')
    need(p['19']['blink']>.98 and rest['blink']<.02 and p['49']['blink']<.02,'Missing blink')
    need(rest['SM_Eye.L']['mesh']!=p['19']['SM_Eye.L']['mesh'],'Eye not deformed')
    for k in ['SM_Hand.L','SM_Cuff.L','SM_Face','SM_Eye.L']:
        need(math.dist(pos(rest,k),pos(p['49'],k))<.0005,'Pose not restored '+k)
    return {'left_cuff_displacement':round(arm,5),'hand_cuff_distance_variation':round(max(gap)-min(gap),6),'blink_1_19_49':[p[f]['blink'] for f in ['1','19','49']]}
def demo():
    for op,src in [('base',None),('coat',root/'V0.blend')]:
        launch(op,src)
        if op=='base':original=sha(root/'V0.blend')
    v1=root/'V1.blend'
    v1hash=sha(v1)
    launch('finish',v1,target='SM_Cuff.L',slot=0,roughness=.72,dst='V2.blend',demo_file=True)
    launch('wrong',v1)
    shots={'V0':[('base','hero',1)],'V1':[('before','hero',1),('detail_before','cuff',1)],
           'V2':[('after','hero',1),('detail_after','cuff',1),('wave','hero',25),('blink','hero',19),('rear','back',1),('profile','side',1)]}
    for ver in ['V0','V1','V2']:
        launch('demo-check',root/(ver+'.blend'),ver=ver,shots=shots[ver] if not args.no_render else [],size=args.size,samples=args.samples)
    launch('check',root/'wrong.blend',file='wrong.json')
    launch('undo-test',root/'V2.blend')
    launch('check',root/'undo.blend',file='undo.json')
    launch('reimport',root/'Mio.glb')
    verify_demo(original,v1hash)
def verify_demo(original,v1hash):
    v0,v1,v2,glb=[read(root/(k+'.json')) for k in ['V0','V1','V2','GLB']]
    a,b,c,g=[t['asset'] for t in [v0,v1,v2,glb]]
    need(original==sha(root/'V0.blend') and v1hash==sha(root/'V1.blend'),'Input modified')
    need(all(b['objects'][k]==v for k,v in a['objects'].items()),'Base mesh changed')
    need(a['actions']==b['actions'] and a['armatures']==b['armatures'],'Rig changed')
    need(all(v1['motion'][f][k]==v for f,frame in v0['motion'].items() for k,v in frame.items()),'Base motion changed')
    need(v1['motion']==v2['motion']==read(root/'toggle.json'),'Movement changed after finish or toggling')
    need(read(root/'undo.json')==b,'Local material rollback failed')
    need(' | WARNING: Mesh ' not in (root/'workers.log').read_text('utf8',errors='replace'),'GLB mesh warning')
    test=lambda x:diff(b,x,'SM_Cuff.L',0,.72)
    controls=[test(b),test(read(root/'wrong.json')),test(c)]
    need(controls==['no_change','shared_or_reused_material','pass'],str(controls))
    names=['SM_Cuff.L','SM_Cuff.R','SM_Belt','SM_Waist']
    def roughness(rec):return [rec['materials'][rec['objects'][k]['slots'][0]]['roughness'] for k in names]
    need(roughness(b)==[.12]*4 and roughness(c)==[.72,.12,.12,.12],'Material scope failed')
    need(roughness(g)==roughness(c),'GLB finish lost')
    bones=lambda rec:next(iter(rec['armatures'].values()))
    need({k:v[0] for k,v in bones(g).items()}=={k:v[0] for k,v in bones(c).items()},'Bone hierarchy lost')
    m=motion_ok(v2['motion']);r=motion_ok(glb['motion'])
    errors=[math.dist(v['center'],glb['motion'][f][k]['center']) for f,frame in v2['motion'].items() for k,v in frame.items() if isinstance(v,dict)]
    need(max(errors)<.035,'GLB center displacement '+str(max(errors)))
    if not args.no_render:
        for n in ['base','off','restored','before','after','wave','blink','rear','profile','detail_before','detail_after']:
            need((root/(n+'.png')).stat().st_size>3000,n)
        need(sha(root/'detail_before.png')!=sha(root/'detail_after.png'),'No render change')
    result={'scope':'Blender-only sample, not a game certification','blender':a['blender'],'frames':[1,13,19,25,37,49],
            'baseline_sha256':{'V0':original,'V1':v1hash},'V2_sha256':sha(root/'V2.blend'),'GLB_sha256':sha(root/'Mio.glb'),
            'bones':len(bones(g)),'unchanged_baseline_objects':len(a['objects']),'material_order':names,
            'roughness':{'V1':roughness(b),'V2':roughness(c),'GLB':roughness(g)},'motion':m,'reimport_motion':r,
            'reimport_max_sample_center_difference':max(errors),'negative_and_positive_controls':controls,
            'rollback':'V1 inventory restored','rendered':not args.no_render,'delivery_scope':'local model generation','user_approval':'pending'}
    write(root/'report.json',result)
    print(json.dumps(result,indent=2))
def rig_check(src,glb):
    from rig_audit import compare
    before=[sha(p) for p in (src,glb)]
    launch('rig-source',src)
    launch('rig-import',glb)
    need(before==[sha(p) for p in (src,glb)],'Input changed during check')
    source=read(root/'rig-source.json')
    report=compare(source,read(root/'rig-import.json'))
    if source.get('anime') and report['status']=='pass':
        launch('surfaces',src,glb=str(glb))
        need(before==[sha(p) for p in (src,glb)],'Input changed during surface check')
        report['surfaces']=read(root/'surfaces.json')
        if report['surfaces']['status']!='pass':
            report['errors'].append('Deformation or finger weights changed. Review surfaces.json')
            report['status']='fail'
    report.update(blend_sha256=before[0],glb_sha256=before[1])
    write(root/'rig-report.json',report)
    print(json.dumps(report,indent=2))
    need(report['status']=='pass','Review rig-report.json')

def check_greeting(frames):
    need(set(frames)=={str(f) for f in range(1,50)},'Expected an intact 49-frame greeting')
    need(frames['1']==frames['49'],'Rest pose not restored')
    need(frames['1']['pose']['hand.R']!=frames['23']['pose']['hand.R'],'Wave missing')
    for side in ['L','R']:
        k='SM_Eye.'+side+'/Blink'
        need([frames[str(f)]['morph'][k] for f in [1,19,49]]==[0,1,0],'Blink missing')


def validate_export(src,design):
    rig_check(src,root/'character.glb')
    frames=read(root/'rig-source.json')['frames']
    check_greeting(frames)
    if design['style']=='anime':
        audit=read(root/'rig-report.json')
        need(audit['bones']==52 and audit['surfaces']['status']=='pass','Anime surface check incomplete')


def reviewed_size(design, approved, measured):
    """The sculpted master is authoritative after review, including edited proportions."""
    if design['style']=='anime':
        need(approved and measured==approved,'Proportions changed from reviewed clay')
        return measured
    need(approved is None and measured is None,'Unexpected measurements')


def check_size(design):
    if design and design['style']=='anime':
        measurement=read(root/'proportions.json')
        need(abs(measurement['heads']-design['heads'])<=.003 and
             abs(measurement['height_cm']-design['height_cm'])<.05,'Size mismatch')
        return measurement


def clay_job(src, design=None):
    import quality
    import threeview
    before=sha(src)
    locked=args.tri_plan['camera'] if args.tri_plan else None
    launch('clay',src,locked_camera=locked,screen=getattr(args,'screen',None),cel_probe=getattr(args,'cel_probe',False),
           size=args.size,samples=args.samples,no_render=args.no_render,
           check_motion=getattr(args,'diagnostics',False),
           rest_frame=getattr(args,'rest_frame',None),motion_frame=getattr(args,'motion_frame',None),
           collection=getattr(args,'collection',None),face_object=getattr(args,'face_object',None))
    info=read(root/'clay.json')
    views=list(info['views'])
    for view in views:
        need((root/(view+'.png')).stat().st_size>3000,'Incomplete view '+view)
    measure=check_size(design) if design else (read(root/'proportions.json') if (root/'proportions.json').exists() else None)
    report=dict(views=views,measurements=measure,blend_sha256=before,
                scope='clay review only',art_review='pending',rig='untested',delivery='pending',
                geometry=info['geometry']['status'])
    if 'face_form' in info:
        report['face_form']=info['face_form']['status']
    if 'gaze_form' in info:
        report['gaze_form']=info['gaze_form']['status']
    if 'boot_form' in info:
        report['boot_form']=info['boot_form']['status']
    if 'lower_form' in info:
        report['lower_form']=info['lower_form']['status']
    if 'sleeve_form' in info:
        report['sleeve_form']=info['sleeve_form']['status']
    if 'hand_form' in info:
        report['hand_form']=info['hand_form']['status']
    if 'bob_layers' in info:
        report['bob_layers']=info['bob_layers']['status']
    if 'blink_geometry' in info:
        report['blink_geometry']=info['blink_geometry']['status']
        report['blink_protocol']=info['blink_geometry']['schema']
    if 'construction' in info:
        report['construction']=info['construction']['status']
    if 'relief' in info:
        report['relief']=info['relief']['status']
    if getattr(args,'diagnostics',False):
        if design is None:
            need(info.get('atelier') and info.get('model_style') in ('anime','chibi'),'Expected an Atelier master')
            design={'style':info['model_style']}
        launch('portraits',src,views=[],export=True,diagnostics=True)
        validate_export(src,design)
        report.update(rig='pass',wave='pass',blink='pass',restored='pass',
                      exchange=('Level 1 animated GLB. Level 3 static foundation with smooth reference.'
                                if 'relief' in info and 'preview' in info['relief']
                                else 'neutral GLB for technical tests only'))
    need(sha(src)==before,'Source changed while reviewing')
    board=threeview.freeze(root,args,info,before)
    write(root/'report.json',report)
    quality.start(root,src,report)
    if views:
        if report.get('rig')=='pass' and 'construction' in report:
            import viewer
            viewer.build(root)
        import gallery
        gallery.build([root],root/'review.html',links=[(root/'three-view.html','原图与正侧背复核')] if board else [])
    if board:
        if args.cmd=='create' and not args.plan:
            write(threeview.ledger(args.task),dict(first=board['first'],project=threeview.identity(info['model_goal'])))
        print('Compare with original:',root/'three-view.html')
    print('Clay only. Review pending:',root/'quality.json')


def create(design, goal):
    from design import rebuild_card
    for ref in design['references'].values():
        ref['sha256']=sha(Path(ref['file']))
    if not goal.get('example'):
        need({k:v['sha256'] for k,v in design['references'].items()}==goal['three_view'],'Reference changed')
    launch('create',design=design,model_goal=goal)
    for ref in design['references'].values():
        need(ref['sha256']==sha(Path(ref['file'])),'Reference changed')
    write(root/'rebuild.json',rebuild_card(read(root/'design.json')))
    clay_job(root/'character.blend',design)


def develop(folder, approved_src, head):
    import quality
    from surface_review import profile,inspect_glb
    original=sha(approved_src)
    card=read(folder/'design.json') if (folder/'design.json').exists() else {}
    if not card and (folder/'clay.json').exists():
        card=read(folder/'clay.json').get('card',{})
    finish=profile(args.surface,card)
    launch('develop',approved_src,surface=finish)
    src=root/'character.blend'
    design=read(root/'design.json')
    views=['hero','front','side','back','wave','blink']
    if design['style']=='anime':
        views+=['face','profile','bust']
        if 'sculpt' in design:
            views.append('halfblink')
        if design.get('blink_mode')=='occlusion':
            import occlusion_review
            views.extend(occlusion_review.COLOUR)
        if 'gaze_form' in design:
            import gaze_review
            views.extend(gaze_review.VIEWS)
        if 'boot_form' in design:
            import boot_review
            views.extend(boot_review.COLOUR)
        if 'lower_form' in design:
            import lower_review
            views.extend(lower_review.COLOUR)
        if 'sleeve_form' in design:
            import sleeve_review
            views.extend(sleeve_review.COLOUR)
        if 'hand_form' in design:
            import hand_review
            views.extend(hand_review.COLOUR)
        if 'bob_layers' in design:
            import bob_review
            views.extend(bob_review.COLOUR)
    elif 'blink_geometry' in read(folder/'clay.json'):
        views+=['face','halfblink','profile']
    if finish!='palette':
        launch('paint-check',src)
        views+=['cloth','fringe']
    launch('portraits',src,views=views,size=args.size,samples=args.samples,export=True)
    if finish!='palette':
        comparisons=['neutral','checker']
        launch('portraits',src,views=comparisons,size=args.size,samples=args.samples,comparison=True)
        views+=comparisons
        glb=root/'character.glb'
        write(root/'surface-audit.json',dict(status='pass',blend_sha256=sha(src),glb_sha256=sha(glb),
            reopened=read(root/'reopened-surface.json'),glb=inspect_glb(glb,read(root/'paint.json'))))
    for view in views:
        need((root/(view+'.png')).stat().st_size>3000,'Incomplete view '+view)
    validate_export(src,design)
    need(sha(approved_src)==original and quality.approved(folder)==(approved_src,head),
         'Approval changed during build')
    approved=read(folder/'report.json').get('measurements')
    measured=read(root/'proportions.json') if (root/'proportions.json').exists() else None
    report=dict(views=views,measurements=reviewed_size(design,approved,measured),source_sha256=original,
                rig='pass',wave='pass',blink='pass',restored='pass',art_review='pending',
                delivery='pending',scope='material and exchange candidates',surface=finish)
    write(root/'report.json',report)
    quality.start(root,src,report,dict(folder=quality.label(folder,root),head=head))
    if 'boot_form' in design or 'gaze_form' in design:
        import viewer
        viewer.developed(root)
    import gallery
    comparison=folder/'three-view.html'
    gallery.build([root],root/'review.html',links=[(comparison,'原图与白模三视图')] if comparison.is_file() else [])
    print('Candidate only. Surface, rig and final review pending:',root/'quality.json')


def protected_delta(before,after,groups):
    for region in ('actions','armatures','images','libraries'):
        need(before[region]==after[region],region+' changed')
    names=[name for group in groups.values() for name in group]
    extra=set(names)
    need(extra and all(groups.values()) and len(names)==len(extra),'Empty or duplicated outfit pieces')
    need(set(after['objects'])-set(before['objects'])==extra,'Unexpected new objects')
    for region in ('objects','materials'):
        for name,record in before[region].items():
            need(after[region].get(name)==record,'Protected '+region+' changed: '+name)
    for col,names in groups.items():
        for name in names:
            obj=after['objects'][name]
            need(obj['armature'] in before['armatures'] and obj['collections']==[col],'Wrong binding or group: '+name)
            need(len(obj['slots'])==1 and obj['slots'][0] in after['materials'],'Missing material: '+name)
    return len(before['objects'])


def compare_base(old, new, groups):
    from rig_audit import compare
    added={name for group in groups.values() for name in group}
    for k in ('meshes','skin'):
        need(set(new[k])==set(old[k])|added and not added.intersection(old[k]),'Unexpected skinned pieces')
    prior=dict(new)
    for k in ('meshes','skin'):
        prior[k]={name:new[k][name] for name in old[k]}
    result=compare(old, prior)
    result['scope']='Original character before and after wardrobe'
    require_same_counts(result)
    return result


def require_same_counts(result):
    skin=result['skin']
    if skin['source_vertices']!=skin['imported_vertices']:
        result['errors'].append('Vertex count changed')
        result['status']='fail'


def wardrobe(src):
    original=sha(src)
    launch('rig-source',src)
    (root/'rig-source.json').rename(root/'before-outfit.json')
    launch('wardrobe',src,palette=args.palette)
    dst=root/'character.blend'
    meta=read(root/'outfit.json')
    views=[] if args.no_render else ['hero','front','side','back','wave','blink','base','detail','restored']
    launch('wardrobe-review',dst,**meta,views=views,size=args.size,samples=args.samples)
    before,after=[read(root/f) for f in ('before.json','after.json')]
    protected=protected_delta(before,after,meta['groups'])
    states=read(root/'states.json')
    need(states['on']==states['restored'],'Visible set not restored')
    for view in views:
        need((root/(view+'.png')).stat().st_size>3000,'Missing view '+view)
    need(sha(src)==original,'Source changed during build')
    rig_check(dst,root/'character.glb')
    baseline=compare_base(read(root/'before-outfit.json'),read(root/'rig-source.json'),meta['groups'])
    baseline.update(source_sha256=original,blend_sha256=sha(dst))
    write(root/'base-report.json',baseline)
    need(baseline['status']=='pass','Review base-report.json')
    need(sha(src)==original,'Source changed during audit')
    result=dict(scope='local model generation',source_sha256=original,blend_sha256=sha(dst),
                glb_sha256=sha(root/'character.glb'),palette=args.palette,protected_objects=protected,
                collections=meta['groups'],states=states,rig='pass',base_rig='pass',views=views,art_review='pending')
    write(root/'report.json',result)


def grouped_reference(a, pieces):
    names=[n for group in pieces.values() for n in group]
    need(len(set(names))==len(names) and set(names)==set(a['meshes']), 'Missing or duplicated pieces')
    groups={}
    skin={}
    for key,old in pieces.items():
        need(old,'Empty group')
        groups[key]=sorted({g for k in old for g in a['meshes'][k]})
        skin[key]=[row for k in old for row in a['skin'][k]]
    return dict(a,meshes=groups,skin=skin)


def compact(src):
    from rig_audit import compare
    original=sha(src)
    launch('rig-source',src)
    (root/'rig-source.json').rename(root/'before-merge.json')
    launch('compact',src)
    dst=root/'character.blend'
    launch('portraits',dst,views=[],export=True)
    rig_check(dst,root/'character.glb')
    mapping=read(root/'pieces.json')
    a=read(root/'before-merge.json')
    b=read(root/'rig-source.json')
    result=compare(grouped_reference(a,mapping),b)
    result['scope']='Blender before and after grouping'
    result.update(source_sha256=original,blend_sha256=sha(dst),glb_sha256=sha(root/'character.glb'),
                  before_meshes=len(a['meshes']),after_meshes=len(b['meshes']))
    require_same_counts(result)
    if sha(src)!=original:
        result['errors'].append('Source changed during grouping')
        result['status']='fail'
    write(root/'merge-report.json',result)
    need(result['status']=='pass','Review merge-report.json')
    print('Meshes',len(a['meshes']),'->',len(b['meshes']))


def check_placement(base, other):
    """Block ambiguous replay before making a candidate, even when names still match."""
    reason = 'Target moved or changed orientation. Confirm the highlighted side and start a new finish.'
    fields = {'frame','rig','axes','origin','peers'}
    need(fields <= base.keys() and fields <= other.keys(), 'Missing placement evidence')
    need(base['frame']==other['frame'] and base['rig']==other['rig'], reason)
    need(math.dist(base['axes'],other['axes']) <= 1e-5, reason)
    shift = [x-y for x,y in zip(other['origin'],base['origin'])]
    if math.hypot(*shift) <= 1e-5:
        return
    peers = base['peers']
    need(not base['rig'] and peers and peers.keys()==other['peers'].keys(), reason)
    for name, origin in peers.items():
        delta = [x-y for x,y in zip(other['peers'][name],origin)]
        need(math.dist(shift,delta) <= 1e-5, reason)


def check_edit_scope(task, command, source_hash, name, slot, value):
    """A recorded request only permits one object, one material slot and one value."""
    import brief
    rules = task.get('selected_rules')
    need(task.get('request_id') and isinstance(rules,list) and rules
         and all(isinstance(k,str) and k in brief.RULE for k in rules), 'Select applicable task rules')
    scope = task.get('edit_scope')
    need(isinstance(scope,dict) and type(scope.get('slot')) is int
         and type(scope.get('roughness')) in (int,float)
         and scope==dict(operation=command,source_sha256=source_hash,target=name,
                         slot=slot,roughness=value), 'Edit outside the recorded task scope')


def replay_value(base, current, edit, name, idx):
    # Copy just the approved constant, never an object or graph from a stale file.
    materials=[]
    for record in (base,current,edit):
        obj=record['objects'].get(name)
        need(obj and obj['type']=='MESH' and 0<=idx<len(obj['slots']),'Target or slot missing')
        mat=record['materials'].get(obj['slots'][idx])
        need(mat and 'roughness' in mat and not mat['driven'],'Expected a fixed roughness')
        materials.append(mat)
    original,latest,selected=materials
    value=selected['roughness']
    need(math.isfinite(value) and 0<=value<=1 and abs(original['roughness']-value)>=.00001,
         'Missing or invalid roughness change')
    verdict=diff(base,edit,name,idx,value)
    need(verdict=='pass','Edit must be an isolated finish result: '+verdict)
    need(current['objects'][name]==base['objects'][name] and original==latest,
         'Target object or material changed in current project')
    need(current['armatures']==base['armatures'],'Rig changed in current project')
    return value


def finish_job(src, before, original):
    obj=before['objects'].get(args.target)
    need(obj and obj['type']=='MESH' and 0<=args.slot<len(obj['slots']),'Target or material slot not found')
    need(not before['libraries'] and not any(not v['packed'] for v in before['images'].values()),
         'External resources require a verified packed local copy first')
    inputs={'source':src}
    hashes={'source':original}
    evidence={}
    if args.cmd=='replay':
        for key in ('base','edit'):
            path=getattr(args,key).resolve()
            need(path.is_file() and path.suffix.lower()=='.blend','Expected .blend for '+key)
            inputs[key]=path
            hashes[key]=sha(path)
            launch('check',path,file=key+'.json',locate=args.target)
        try:
            value=replay_value(read(root/'base.json'),before,read(root/'edit.json'),args.target,args.slot)
            base=read(root/'placement-base.json')
            for key in ('edit','inventory'):
                check_placement(base,read(root/('placement-'+key+'.json')))
            evidence['placement_check']='pass'
        except RuntimeError as e:
            write(root/'review.json',dict(field_check='blocked',reason=str(e),inputs_sha256=hashes,
                                          target=args.target,slot=args.slot))
            raise
    else:
        value=args.roughness
    if args.task:
        inputs['task']=args.task.resolve(strict=True)
        hashes['task']=sha(inputs['task'])
        task=read(inputs['task'])
        check_edit_scope(task,args.cmd,original,args.target,args.slot,value)
        evidence['request_id']=task['request_id']
    def stable():
        need(all(sha(path)==hashes[key] for key,path in inputs.items()),'Input changed during edit')
    stable()
    launch('finish',src,target=args.target,slot=args.slot,roughness=value,dst='candidate.blend',proof=args.proof)
    launch('check',root/'candidate.blend',file='reopened.json')
    after=read(root/'reopened.json')
    verdict=diff(before,after,args.target,args.slot,value)
    stable()
    write(root/'review.json',dict(source_hash=original,candidate_hash=sha(root/'candidate.blend'),
          inputs_sha256=hashes,target=args.target,slot=args.slot,roughness=value,field_check=verdict,
          visual='pending',scope='local model generation',**evidence))
    need(verdict=='pass',verdict)
    if args.proof:
        finish_proof(src,root/'candidate.blend',args.target,args.slot)
        stable()


def restored_inventory(base,edited,current,name,idx,value):
    """Reject conflicts and compute the expected inventory after dropping one override."""
    import copy
    verdict=diff(base,edited,name,idx,value)
    need(verdict=='pass','Invalid finish record: '+verdict)
    old=base['objects'][name]['slots'][idx]
    override=edited['objects'][name]['slots'][idx]
    need(current['objects'].get(name)==edited['objects'][name]
         and current['materials'].get(override)==edited['materials'][override]
         and current['armatures']==edited['armatures'],'Current target, material or armature changed')
    need(not current['libraries'] and all(v['packed'] for v in current['images'].values()),
         'Pack resources locally first')
    need(old not in current['materials'] or current['materials'][old]==base['materials'][old],
         'Underlying material has changed')
    uses=sum(o.get('slots',[]).count(override) for o in current['objects'].values())
    need(uses==1,'Local override has been reused')
    expected=copy.deepcopy(current)
    expected['objects'][name]['slots'][idx]=old
    del expected['materials'][override]
    expected['materials'][old]=base['materials'][old]
    return expected


def undo_finish(src,current,original):
    folder=args.change.resolve()
    files=[folder/s for s in ('review.json','inventory.json','reopened.json','candidate.blend')]
    hashes=[sha(p) for p in files]
    review,base,edit=[read(p) for p in files[:3]]
    need(review['field_check']=='pass' and hashes[3]==review['candidate_hash']
         and review.get('operation')!='undo-finish','Use an intact finish or replay folder')
    name=review['target']
    idx=review['slot']
    need(type(idx) is int and 0<=idx<len(base['objects'][name]['slots']),'Invalid slot')
    expected=restored_inventory(base,edit,current,name,idx,review['roughness'])
    key=expected['objects'][name]['slots'][idx]
    value=expected['materials'][key]['roughness']
    launch('undo-finish',src,target=name,slot=idx,material=key,proof=args.proof)
    dst=root/'candidate.blend'
    launch('check',dst,file='reopened.json')
    need(expected==read(root/'reopened.json'),'Rollback changed protected fields')
    need(sha(src)==original and hashes==[sha(p) for p in files],'Input changed while restoring')
    write(root/'review.json',dict(operation='undo-finish',source_hash=original,candidate_hash=sha(dst),
          target=name,slot=idx,roughness=value,field_check='pass',visual='pending',
          previous_candidate_sha256=hashes[3],scope='restore one data-linked material'))
    if args.proof:
        finish_proof(src,dst,name,idx)
        need(hashes==[sha(p) for p in files],'Change record changed while rendering')


def reviewed_paint(folder):
    import quality
    need((folder/'quality.json').is_file(),'Pass the original reviewed paint folder, not a derived copy')
    state=quality.state(folder)
    need(state['delivery']=='review_complete' and state['technical']=='pass'
         and read(folder/'report.json').get('surface') in ('satin','plum'),
         'Use a completed painted review folder')
    need('relief' in read(folder/'design.json'),'Expected a high-sculpt character')
    return Path(state['source']),state['head']


def stage_export(dst,views,*,target=None):
    import layers
    launch('stage-preview',dst,views=views,size=args.size,samples=args.samples,
           target=target,export=True,surface=bool(target))
    for view in views:
        need((root/(view+'.png')).stat().st_size>3000,'Incomplete view '+view)
    painted=read(root/'painted.json')
    glb=root/'character.glb'
    paint_check=layers.exchange(glb,painted)
    validate_export(dst,{'style':'anime'})
    audit=read(root/'rig-report.json')
    need(audit['skinned_meshes']==len(painted['outfit']['visible']),'Unexpected visible skin set')
    return dict(blend_sha256=sha(dst),glb_sha256=sha(glb),views=views,
                rig='pass',paint=paint_check,visible=audit['skinned_meshes'],
                morph_channels=audit['morph_channels'],art_review='pending')


def stage(src,folder=None,head=None):
    import stage_checks
    import quality
    performing=args.cmd=='perform'
    original=sha(src)
    if performing:
        launch('perform',src,gain=args.gain)
        views=['hero','calm','curious','blink','smile','focus','return','wave','flow']
    else:
        launch('jacket',src,state=args.state)
        views=['hero','front','back','wave','bust']
    dst=root/'character.blend'
    launch('reopen-stage',dst,contacts=performing)
    before,after=[read(root/(name+'.json')) for name in ('before','after')]
    painted=read(root/'painted.json')
    if performing:
        plan=read(root/'performance.json')
        contacts=read(root/'contacts.json')
        need(contacts['status']=='pass' and len(contacts['frames'])==49,
             'Review contacts.json and reduce --gain or repair the master')
        count=stage_checks.protect(before,after,plan)
        if 'HemLeft' in plan['targets']:
            views+=['flutter']
        details=dict(modified_meshes=count,contacts='pass',review_head=head,
                     source_folder=quality.label(folder,root))
    else:
        switch=read(root/'switch.json')
        need(before==after and switch['after']==painted['outfit'],'Jacket changed protected data')
        details=dict(state=args.state,jacket=len(switch['after']['jacket']),
                     source_folder=quality.label(src.parent,root))
    result=stage_export(dst,[] if args.no_render else views)
    if performing:
        launch('source-action',src)
        details['new_channels']=stage_checks.verify_tracks(plan,read(root/'rig-source.json')['frames'],
                                                            read(root/'before-action.json'))
        need(reviewed_paint(folder)==(src,head),'Parent review changed')
    need(sha(src)==original,'Source changed during check')
    result.update(details,source_sha256=original,operation=args.cmd,scope='Local Blender copy and visible GLB',
                  high=read(root/'high-error.json'),schema='atelier-variant-1')
    write(root/'report.json',result)
    variant_pages(root,result)


def variant_pages(folder,result):
    import quality
    import gallery
    import viewer
    files=[folder/p for p in ('report.json','design.json','painted.json','rig-report.json','surfaces.json',
                               'character.glb','high-error.json','character.blend','candidate.blend',
                               'performance.json','contacts.json','switch.json','review.json','difference.json') if (folder/p).is_file()]
    if result['operation']=='replay':
        files.extend(folder/('placement-'+name+'.json') for name in ('inventory','base','edit'))
    files+=[folder/(v+'.png') for v in result['views']]
    write(folder/'variant.json',dict(schema='atelier-variant-1',review_protocol=2,evidence=quality.fingerprint(folder,files)))
    if result['views']:
        viewer.variant(folder)
        gallery.build([folder],folder/'review.html')
    print('Local variant. Review pending:',folder/'report.json')


def finish_proof(src,dst,target,slot):
    import quality
    views=['hero','local','turn']
    opts=dict(views=views,target=target,size=args.size,samples=args.samples)
    launch('stage-preview',src,prefix='before-',**opts)
    result=stage_export(dst,views,target=target)
    for view in views:
        need((root/('before-'+view+'.png')).stat().st_size>3000,'Missing source image '+view)
    delta=read(root/'difference.json')
    need(delta['local']['above_002']>0,'No visible pixel change in the detail')
    result['source_folder']=quality.label(src.parent,root)
    if args.cmd in ('undo-finish','replay'):
        change=args.change if args.cmd=='undo-finish' else args.edit.parent
        result['change_folder']=quality.label(change.resolve(),root)
    result.update(schema='atelier-variant-1',views=['before-hero','hero','before-local','local','before-turn','turn'],
                  source_sha256=sha(src),operation=args.cmd,target=target,slot=slot,
                  scope='Local Blender copy and visible GLB')
    write(root/'report.json',result)
    variant_pages(root,result)


def package_check(folder):
    """Reopen the actual copied files. Intermediate audit data stays in a fresh temporary folder."""
    import tempfile
    import motion_review
    global root
    src=folder/'character.blend'
    clay=folder/'recovery'/'clay.blend'
    glb=folder/'character.glb'
    paint=folder/'recovery'/'paint.blend'
    previous=root
    try:
        with tempfile.TemporaryDirectory(prefix='atelier-verify-',dir=folder.parent) as tmp:
            root=Path(tmp)
            launch('delivery-clay',clay)
            initial=read(root/'delivery-clay.json')
            recovery=None
            if paint.exists():
                need('relief' in initial['card'],'Unexpected painted backup for this card')
                reference=root/'high-reference.npy'
                shutil.copyfile(reference,root/'white.npy')
                launch('delivery-paint',paint)
                check=read(root/'delivery-paint.json')
                need(check['card']==initial['card'] and check['master']==initial['master']
                     and check.get('painted') and check['actions']>0,'Paint recovery differs from the approved clay')
                recovery=dict(packed=check['packed'],actions=check['actions'],meshes=check['meshes'],
                              master=check['master'],high=read(root/'high-error.json'),
                              images=sorted(check['images'].values()),blend_sha256=sha(paint))
                motion_review.high_check(recovery['high'])
                (root/'high-error.json').rename(root/'paint-error.json')
                (root/'white.npy').rename(reference)
            launch('delivery-final',src)
            final=read(root/'delivery-final.json')
            need(initial['card']==final['card'],'Different character design after reopening')
            rig_check(src,glb)
            frames=read(root/'rig-source.json')['frames']
            check_greeting(frames)
            rig=read(root/'rig-report.json')
            motion_review.audit_rig(rig,final['card']['style']=='anime')
            tracks=motion_review.clip(glb,rig)
            need(all(set(row['morph'])==tracks.keys() and all(abs(row['morph'][key]-curve[int(f)-1])<=.000002
                     for key,curve in tracks.items()) for f,row in frames.items()),
                 'Reopened action differs from GLB')
            summary=dict(blender=final['blender'],packed=final['packed'],actions=final['actions'],
                         meshes=final['meshes'],source_packed=initial['packed'])
            if recovery:
                need(recovery['images']==sorted(final['images'].values()),'Packed recovery images changed')
                summary['recovery']=recovery
            if 'gaze_form' in final['card']:
                import gaze_review
                gaze=final.get('gaze_form')
                need(gaze_review.exchange_ok(rig) and gaze and not gaze_review.issues(gaze,final['card']),
                     'Missing gaze evidence')
                for stage in (initial,check) if recovery else (initial,):
                    baseline=stage.get('gaze_form')
                    need(baseline and not gaze_review.issues(baseline,final['card'])
                         and baseline['settings']==gaze['settings'],'Different gaze controls')
                summary['gaze_form']=gaze
            if 'boot_form' in final:
                import boot_review
                boots=final['boot_form']
                need(boots==initial.get('boot_form') and (not recovery or check.get('boot_form')==boots),
                     'Footwear response changed since white review')
                need(boot_review.exchange_ok(rig),'Footwear or toe movement changed in GLB')
                summary['boot_form']=boots
            if 'lower_form' in final:
                import lower_review
                lower=final['lower_form']
                need(lower==initial.get('lower_form') and (not recovery or check.get('lower_form')==lower),
                     'Lower garment or knee response changed since white review')
                need(lower_review.exchange_ok(glb,tracks,lower),'Missing or altered knee shapes')
                summary['lower_form']=lower
                if 'lower_motion' in final:
                    summary['lower_motion']=final['lower_motion']
            if 'sleeve_form' in final:
                import sleeve_review
                need(final['sleeve_form']==initial.get('sleeve_form')
                     and (not recovery or check.get('sleeve_form')==final['sleeve_form']),
                     'Sleeve geometry or response changed between source and delivery')
                need(sleeve_review.motion_ok(tracks,final['sleeve_form'],
                                             final.get('painted',{}).get('outfit',{}).get('state')!='off'),
                     'Missing or altered sleeve corrective')
                summary['sleeve_form']=final['sleeve_form']
            if 'hand_form' in final:
                need(final['hand_form']==initial.get('hand_form')
                     and (not recovery or check.get('hand_form')==final['hand_form']),
                     'Hand geometry or response changed between source and delivery')
                summary['hand_form']=final['hand_form']
            if 'bob_layers' in final:
                need(final['bob_layers']==initial.get('bob_layers')
                     and (not recovery or check.get('bob_layers')==final['bob_layers']),
                     'The neutral bob changed between source and delivery')
                summary['bob_layers']=final['bob_layers']
                if 'bob_mm' in final:
                    summary['bob_mm']=final['bob_mm']
            if 'face_form' in final:
                summary['face_form']=final['face_form']
            if 'strokes' in final:
                summary['strokes']=final['strokes']
            if 'whites' in final:
                summary['whites']=final['whites']
            if 'eyes' in final:
                summary['eyes']=final['eyes']
            if 'relief' in final['card']:
                summary['high']=read(root/'high-error.json')
                motion_review.high_check(summary['high'])
            if 'painted' in final:
                import layers
                summary['paint']=layers.exchange(glb,final['painted'])
            return dict(summary=summary,rig=rig,card=final['card'],
                        painted=final.get('painted'),images=final['images'])
    finally:
        root=previous


def main():
    global exe,args,root
    from delivery import VERSION
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--version',action='version',version='Character Atelier '+VERSION)
    ap.add_argument('--blender',default=os.getenv('BLENDER_EXE') or shutil.which('blender'))
    sub=ap.add_subparsers(dest='cmd',required=True)
    for cmd in ['demo','inspect','finish','create','rig-check','wardrobe','compact','replay','clay','develop','perform','jacket','undo-finish']:
        p=sub.add_parser(cmd);p.add_argument('--out',required=True,type=Path)
        if cmd!='demo':p.add_argument('source',type=Path)
        if cmd=='rig-check':p.add_argument('glb',type=Path)
        if cmd in ('finish','replay'):
            p.add_argument('--task',type=Path,help='Enforce a completed brief edit_scope')
            p.add_argument('--target',required=True)
            p.add_argument('--slot',type=int,default=0)
        if cmd=='finish':
            p.add_argument('--roughness',required=True,type=float)
        if cmd=='replay':
            p.add_argument('--base',required=True,type=Path)
            p.add_argument('--edit',required=True,type=Path)
        if cmd=='perform':p.add_argument('--gain',type=float,default=1.)
        if cmd=='jacket':p.add_argument('--state',choices=['off','on'],required=True)
        if cmd=='undo-finish':p.add_argument('--change',type=Path,required=True)
        if cmd in ('finish','replay','undo-finish'):
            p.add_argument('--proof',action='store_true',help='Verify a painted high-sculpt variation, renders and GLB')
        if cmd=='develop':p.add_argument('--surface',choices=['auto','palette','satin','plum'],default='auto')
        if cmd=='wardrobe':p.add_argument('--palette',choices=['midnight','apricot'],default='midnight')
        if cmd=='create':
            route=p.add_mutually_exclusive_group()
            route.add_argument('--task',type=Path,help='Purpose, art direction and quality criteria for a new character')
            route.add_argument('--example',action='store_true',help='Bundled preview or unrendered regression only')
        if cmd in ('create','clay'):
            p.add_argument('--plan',type=Path,help='Prior threeview.py plan for one refinement')
            p.add_argument('--diagnostics',action='store_true',help='Also run a neutral GLB rig check')
        if cmd=='clay':
            import screencheck
            screencheck.arguments(p)
            p.add_argument('--perspective',choices=['full','portrait'],help='Add a fixed perspective review to an existing model')
            p.add_argument('--cel-probe',action='store_true',help='Include temporary cel previews on an external model')
            p.add_argument('--ref',action='append',default=[],help='Original front=path / side=path / back=path / sheet=path for an existing model')
            p.add_argument('--collection')
            p.add_argument('--face-object')
            p.add_argument('--rest-frame',type=int)
            p.add_argument('--motion-frame',type=int)
        if cmd in ('demo','create','wardrobe','clay','develop','perform','jacket','finish','replay','undo-finish'):
            p.add_argument('--size',type=int,default=512);p.add_argument('--samples',type=int,default=8)
            if cmd not in ('develop','finish','replay','undo-finish'):p.add_argument('--no-render',action='store_true')
    import sculta_adapter
    sculta_adapter.add_parser(sub)
    import hair_adapter
    hair_adapter.add_parser(sub)
    import layercheck
    layercheck.add_parser(sub)
    p=sub.add_parser('deliver',help='Build and reopen a portable reviewed model in a new directory')
    p.add_argument('source',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p=sub.add_parser('verify',help='Check a delivery offline, optionally against its source or Blender')
    p.add_argument('folder',type=Path)
    p.add_argument('--source',type=Path)
    p.add_argument('--expected',help='Original manifest SHA-256')
    p.add_argument('--reopen',action='store_true')
    args=ap.parse_args()
    if args.cmd=='sculta':
        try:
            if args.operation=='doctor':
                result=sculta_adapter.doctor(sculta_adapter.command(args))
            elif args.operation=='setup':
                result=sculta_adapter.setup(args.source,args.out)
            elif args.operation=='build':
                result=sculta_adapter.build(args)
            else:
                need(args.blender and Path(args.blender).is_file(),'请用 --blender 指定 Blender')
                exe=str(Path(args.blender).resolve())
                root=args.out.resolve()
                import contextlib
                with contextlib.redirect_stdout(sys.stderr):
                    result=sculta_adapter.fit(args,launch,clay_job)
        except (OSError,ValueError,RuntimeError,TypeError,IndexError,KeyError,subprocess.SubprocessError,
                sculta_adapter.zipfile.BadZipFile,sculta_adapter.struct.error) as exc:
            ap.error(str(exc))
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return
    if args.cmd=='create':
        import intent
        from design import validate
        if not args.task and not args.example:
            ap.error('新建角色请先用 brief.py --mode new 记录用途和质量标准、画风，再传 --task。'+intent.PURPOSE+intent.STANDARD+intent.art.QUESTION)
        try:
            if args.example:
                if args.source.resolve().parent!=(HERE.parent/'references').resolve() and not args.no_render:
                    ap.error('示例仅限内置设计卡或不渲染的开发自测。用户角色请使用 --task。')
                goal={'example':True}
            else:
                goal=intent.load_task(args.task)
            card=validate(read(args.source),args.source.resolve().parent)
            if not args.example:
                if goal['from_image'] and not card['references']:
                    ap.error('按图新建需要实际原图，请先在设计卡 references 填入文件和观察结果。')
                goal['from_image']=bool(card['references'])
                goal['reference_views']=list(card['references'])
                if goal['profile'] in ('game','motion'):
                    args.diagnostics=True
        except (OSError,ValueError,TypeError,KeyError) as exc:
            ap.error(str(exc))
    if args.cmd in ('create','clay'):
        import threeview
        try:
            if args.cmd=='clay':
                if args.plan and (args.perspective or args.cel_probe or screencheck.requested(args)):
                    ap.error('迭代自动沿用基准的镜头和画风，不能另设')
                if not args.perspective and (screencheck.requested(args) or args.cel_probe):
                    ap.error('外部工程的镜头参数需搭配 --perspective full 或 portrait')
                if args.perspective:
                    args.screen=screencheck.spec(args,args.perspective)
                    screencheck.validate(args.screen,args.motion_frame is not None)
                    if args.action_test and args.motion_frame is None:
                        ap.error('请用 --motion-frame 指明实际动作帧')
            args.tri_plan=threeview.preflight(args,goal,card) if args.cmd=='create' else threeview.preflight(args)
            if args.cmd=='clay' and args.ref:
                threeview.local_refs(args.ref)
        except (OSError,ValueError,TypeError,KeyError) as exc:
            ap.error(str(exc))
    if args.cmd in ('deliver','verify'):
        import contextlib
        import delivery
        import struct
        root=None
        try:
            if args.cmd=='deliver' or args.reopen:
                need(args.blender,'Set BLENDER_EXE or provide --blender to reopen the package')
                exe=str(Path(args.blender).expanduser().resolve())
                need(Path(exe).is_file(),'Invalid Blender executable')
            with contextlib.redirect_stdout(sys.stderr):
                if args.cmd=='deliver':
                    result=delivery.deliver(args.source,args.out,package_check)
                else:
                    result=delivery.verify(args.folder,source=args.source,expected=args.expected,
                                           reopen=package_check if args.reopen else None)
        except (OSError,TypeError,KeyError,IndexError,RuntimeError,ValueError,AttributeError,
                OverflowError,struct.error,subprocess.SubprocessError) as exc:
            ap.error(str(exc))
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return
    if not args.blender:ap.error('Provide --blender, set BLENDER_EXE or add Blender to PATH')
    exe=str(Path(args.blender).expanduser().resolve())
    need(Path(exe).is_file(),'Set --blender to a Blender executable')
    root=args.out.resolve()
    if args.cmd in ('hairmesh','haircheck'):
        try:hair_adapter.run(args,exe)
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError) as exc:ap.error(str(exc))
        return
    need(not root.is_relative_to(HERE.parent),'Use a new directory outside the skill')
    if args.cmd in ('demo','create','wardrobe','clay','develop','perform','jacket','finish','replay','undo-finish'):
        need(256<=args.size<=2048 and 1<=args.samples<=128,'Invalid render settings')
    if args.cmd=='perform':
        folder=args.source.resolve()
        src,head=reviewed_paint(folder)
        need(.1<=args.gain<=1,'Use a gain from 0.1 to 1')
    elif args.cmd=='develop':
        import quality
        folder=args.source.resolve()
        try:src,head=quality.approved(folder)
        except (ValueError,OSError,KeyError,TypeError) as exc:ap.error(str(exc))
    elif args.cmd not in ('demo','create'):
        src=args.source.resolve()
        need(src.is_file() and src.suffix.lower()=='.blend','Expected an existing .blend')
        if args.cmd=='rig-check':
            glb=args.glb.resolve()
            need(glb.is_file() and glb.suffix.lower()=='.glb','Expected a local .glb')
    if args.cmd=='layercheck':
        try:plan=layercheck.plan(args)
        except ValueError as exc:ap.error(str(exc))
        digest=sha(src)
        root.mkdir(parents=True,exist_ok=False)
        launch('layercheck',src,plan=plan,digest=digest)
        data=read(root/'layers.json')
        need(sha(src)==digest==data['source_sha256'],'Source changed during inspection')
        (root/'index.html').write_text(layercheck.summary(data),encoding='utf8')
        print(data['status'],root/'index.html')
        if data['status']!='clear':raise SystemExit(2)
        return
    root.mkdir(parents=True,exist_ok=False)
    if args.cmd=='rig-check':rig_check(src,glb);return
    if args.cmd=='create':create(card,goal);return
    if args.cmd=='clay':clay_job(src);return
    if args.cmd=='develop':develop(folder,src,head);return
    if args.cmd=='perform':stage(src,folder,head);return
    if args.cmd=='jacket':stage(src);return
    if args.cmd=='wardrobe':wardrobe(src);return
    if args.cmd=='compact':compact(src);return
    if args.cmd=='demo':demo();return
    original=sha(src)
    launch('check',src,file='inventory.json',locate=args.target if args.cmd=='replay' else None)
    before=read(root/'inventory.json')
    if args.cmd in ('finish','replay'):
        finish_job(src,before,original)
    elif args.cmd=='undo-finish':
        undo_finish(src,before,original)
    need(original==sha(src),'Original file changed during job')
    print('Recorded',root)
if __name__=='__main__':main()
