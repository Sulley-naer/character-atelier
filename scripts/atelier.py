"""Project-local character tools. Python 3.10+, Blender 5.3.1. No extra packages."""
import argparse, json, os, sys, subprocess, shutil, hashlib, math
from pathlib import Path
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
    cmd=[exe,'--background','--factory-startup','--disable-autoexec','-t','8','--python-exit-code','1','-P',str(HERE/'worker.py'),'--',str(path)]
    with (root/'workers.log').open('ab') as log:
        try:subprocess.run(cmd,check=True,stdout=log,stderr=subprocess.STDOUT,timeout=1200)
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
            'rollback':'V1 inventory restored','rendered':not args.no_render,'target_software':'untested','user_approval':'pending'}
    write(root/'report.json',result)
    print(json.dumps(result,indent=2))
def rig_check(src,glb):
    from rig_audit import compare
    before=[sha(p) for p in (src,glb)]
    launch('rig-source',src)
    launch('rig-import',glb)
    need(before==[sha(p) for p in (src,glb)],'Input changed during check')
    report=compare(read(root/'rig-source.json'),read(root/'rig-import.json'))
    report.update(blend_sha256=before[0],glb_sha256=before[1])
    write(root/'rig-report.json',report)
    print(json.dumps(report,indent=2))
    need(report['status']=='pass','Review rig-report.json')

def create(design):
    from design import rebuild_card
    for ref in design['references'].values():
        ref['sha256']=sha(Path(ref['file']))
    launch('create',design=design)
    for ref in design['references'].values():
        need(ref['sha256']==sha(Path(ref['file'])),'Reference changed')
    write(root/'rebuild.json',rebuild_card(read(root/'design.json')))
    src=root/'character.blend'
    views=[] if args.no_render else ['hero','front','side','back','wave','blink']
    launch('portraits',src,views=views,size=args.size,samples=args.samples,export=True)
    for view in views:
        need((root/(view+'.png')).stat().st_size>3000,'Incomplete view '+view)
    rig_check(src,root/'character.glb')
    frames=read(root/'rig-source.json')['frames']
    need(frames['1']==frames['49'],'Rest pose not restored')
    need(frames['1']['pose']['hand.R']!=frames['23']['pose']['hand.R'],'Wave missing')
    for side in ['L','R']:
        k='SM_Eye.'+side+'/Blink'
        need([frames[str(f)]['morph'][k] for f in [1,19,49]]==[0,1,0],'Blink missing')
    write(root/'report.json',dict(views=views,rig='pass',wave='pass',blink='pass',
          restored='pass',art_review='pending',target_engine='untested'))

def main():
    global exe,args,root
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--blender',default=os.getenv('BLENDER_EXE') or shutil.which('blender'))
    sub=ap.add_subparsers(dest='cmd',required=True)
    for cmd in ['demo','inspect','finish','create','rig-check']:
        p=sub.add_parser(cmd);p.add_argument('--out',required=True,type=Path)
        if cmd!='demo':p.add_argument('source',type=Path)
        if cmd=='rig-check':p.add_argument('glb',type=Path)
        if cmd=='finish':
            p.add_argument('--target',required=True);p.add_argument('--slot',type=int,default=0);p.add_argument('--roughness',required=True,type=float)
        if cmd in ('demo','create'):
            p.add_argument('--size',type=int,default=512);p.add_argument('--samples',type=int,default=8);p.add_argument('--no-render',action='store_true')
    args=ap.parse_args()
    if not args.blender:ap.error('Provide --blender, set BLENDER_EXE or add Blender to PATH')
    exe=str(Path(args.blender).expanduser().resolve())
    need(Path(exe).is_file(),'Set --blender to a Blender executable')
    root=args.out.resolve()
    need(not root.is_relative_to(HERE.parent),'Use a new directory outside the skill')
    if args.cmd not in ('demo','create'):
        src=args.source.resolve()
        need(src.is_file() and src.suffix.lower()=='.blend','Expected an existing .blend')
        if args.cmd=='rig-check':
            glb=args.glb.resolve()
            need(glb.is_file() and glb.suffix.lower()=='.glb','Expected a local .glb')
    else:
        need(256<=args.size<=2048 and 1<=args.samples<=128,'Invalid render settings')
        if args.cmd=='create':
            from design import validate
            card=validate(read(args.source),args.source.resolve().parent)
    root.mkdir(parents=True,exist_ok=False)
    if args.cmd=='rig-check':rig_check(src,glb);return
    if args.cmd=='create':create(card);return
    if args.cmd=='demo':demo();return
    original=sha(src)
    launch('check',src,file='inventory.json')
    before=read(root/'inventory.json')
    if args.cmd=='finish':
        obj=before['objects'].get(args.target)
        need(obj and obj['type']=='MESH' and 0<=args.slot<len(obj['slots']),'Target or material slot not found')
        need(not before['libraries'] and not any(not v['packed'] for v in before['images'].values()),'External resources require a verified packed local copy first')
        launch('finish',src,target=args.target,slot=args.slot,roughness=args.roughness,dst='candidate.blend')
        launch('check',root/'candidate.blend',file='reopened.json')
        after=read(root/'reopened.json')
        verdict=diff(before,after,args.target,args.slot,args.roughness)
        write(root/'review.json',{'source_hash':original,'candidate_hash':sha(root/'candidate.blend'),'field_check':verdict,'visual':'pending','target_application':'untested'})
        need(verdict=='pass',verdict)
    need(original==sha(src),'Original file changed during job')
    print('Recorded',root)
if __name__=='__main__':main()
