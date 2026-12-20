"""Exercise actual exported files in disposable directories, without modifying a source or package."""
import argparse
import json
import shutil
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import delivery
import quality
import selection


@contextmanager
def replace(path,content):
    old=path.read_bytes() if path.exists() else None
    try:
        if content is None:
            path.unlink()
        else:
            path.write_bytes(content)
        yield
    finally:
        if old is not None:
            path.write_bytes(old)
        elif path.exists():
            path.unlink()


def changed(path,keys,value):
    data=quality.read(path)
    row=data
    for k in keys[:-1]:
        row=row[k]
    row[keys[-1]]=value
    return json.dumps(data,ensure_ascii=False,indent=2).encode('utf8')


def reject(cases,name,action,match=None):
    try:
        action()
    except (OSError,ValueError,KeyError,RuntimeError) as exc:
        if match and match not in str(exc):
            raise AssertionError(f'{name} failed for the wrong reason: {exc}') from exc
        cases[name]=str(exc)[:150]
    else:
        raise AssertionError('Undetected change: '+name)


def portable(folder,other):
    cases={}
    original=folder/'manifest.json'
    expected=quality.digest(original)
    with tempfile.TemporaryDirectory(prefix='atelier-copy-') as tmp:
        clone=Path(tmp)/'移交 01'
        shutil.copytree(folder,clone)
        receipt=clone/'manifest.json'
        meta=quality.read(receipt)
        def verify():
            delivery.verify(clone)
        result=delivery.verify(clone,expected=expected)
        if result['linked_source'] or result['reopened_now'] or not result['expected_checked']:
            raise AssertionError('Wrong level of verification')
        reject(cases,'wrong fingerprint',lambda:delivery.verify(clone,expected='e'*64),'fingerprint')
        reject(cases,'output occupied',lambda:delivery.deliver(folder,clone,None),'new delivery')
        with replace(clone/'extra.glb',b'old'):
            reject(cases,'unlisted file',verify,'file set')
        with replace(clone/'views/white/face.png',None):
            reject(cases,'missing face',verify,'file set')
        for key,field,value in [('head',['head'],'e'*64),('name',['name'],'mismatch'),
                               ('path',['files','../external.txt'],'e'*64),('measurements',['measurements'],{}),
                               ('version',['version'],'other')]:
            with replace(receipt,changed(receipt,field,value)):
                reject(cases,key,verify)
        def stale(name,filename,content):
            with replace(clone/filename,content):
                with replace(receipt,changed(receipt,['files',filename],quality.digest(clone/filename))):
                    reject(cases,name,verify)
        stale('truncated GLB','character.glb',b'glTF')
        stale('swapped GLB','character.glb',(other/'character.glb').read_bytes())
        stale('different master','character.blend',(other/'character.blend').read_bytes())
        stale('white recovery','recovery/clay.blend',(clone/'character.blend').read_bytes())
        if 'recovery/paint.blend' in meta['files']:
            stale('paint recovery','recovery/paint.blend',(clone/'recovery/clay.blend').read_bytes())
        stale('stale viewer','viewer.html',(other/'viewer.html').read_bytes())
        stale('stale index','index.html',(other/'index.html').read_bytes())
        stale('stale view','views/white/face.png',(clone/'views/white/side.png').read_bytes())
        for case,file,keys,new in [
            ('changed card','design.json',['request'],'Changed requirement'),
            ('bad skeleton','records/rig-report.json',['bones'],42),
            ('flag only','records/rig-report.json',['max_abs_delta','pose','error'],.02),
            ('unreviewed','records/reviews.json',['stages','form','decision'],'pending'),
            ('rewritten decision','records/reviews.json',['stages','final','basis'],'Unrelated approval'),
            ('broken evidence','records/reviews.json',['stages','rig','checks'],{}),
            ('wrong provenance','records/reviews.json',['history',0,'blend_sha256'],'f'*64),
            ('missing actions','records/reopened.json',['actions'],0)]:
            stale(case,file,changed(clone/file,keys,new))
        reopened=quality.read(clone/'records/reopened.json')
        if reopened.get('eyes',{}).get('schema')=='atelier-occlusion-1':
            for case,keys,new in [
                ('stale eye protocol',['schema'],'atelier-aperture-2'),
                ('missing eye subframe',['frames','16.75'],{}),
                ('slipped pupil',['frames','17.5','SM_Pupil.L','drift'],.004),
                ('exposed glint',['frames','19','SM_Glint.R','visible'],1),
                ('uncovered iris',['frames','19','SM_Iris.L','sealed'],3701),
                ('distorted halo',['frames','18','SM_Halo.R','area'],0),
                ('white seam',['frames','19','SM_White.L','seam'],.002),
                ('fleck order',['frames','17.25','SM_Fleck2.L','layer_gap'],-.002)]:
                file='records/reopened.json'
                stale(case,file,changed(clone/file,['eyes']+keys,new))
            if 'whites' in reopened:
                file='records/reopened.json'
                stale('smile eye collision',file,changed(clone/file,
                      ['whites','24','SM_White.R'],[451,-.002,.001]))
                stale('missing focus eye',file,changed(clone/file,['whites','40'],{}))
            file='records/rig-report.json'
            stale('different subframes',file,changed(clone/file,
                  ['surfaces','eyelids','frame_error_m','20.5'],.00006))
        if 'boot_form' in reopened:
            file='records/reopened.json'
            for case,keys,new in [
                ('toe coupled',['left','R','toe_mm'],26),
                ('toe inactive',['right','R','toe_mm'],0),
                ('sole floats',['rest','L','heel_mm'],1),
                ('lost heel lift',['rise','R','heel_mm'],.1),
                ('boot seam',['half','welt_mm'],5),
                ('boot inside leg',['bend','skin_hits'],1),
                ('boot detached',['rest','joins','clasp.R'],0),
                ('boot cuff gap',['rest','max_gap_mm'],4),
                ('boot return drift',['return','L','peak_mm'],1)]:
                stale(case,file,changed(clone/file,['boot_form','poses']+keys,new))
            file='records/rig-report.json'
            for case,keys,new in [
                ('missing boot pose',['pose_error_m','left'],None),
                ('changed lifted boot',['pose_error_m','rise'],.0002),
                ('split imported welt',['seam_error_m','left'],.000001),
                ('frozen imported toe',['toe_travel_m','R'],0)]:
                stale(case,file,changed(clone/file,['surfaces','boots']+keys,new))
        if 'lower_form' in reopened:
            file='records/reopened.json'
            cases_lower=[
                ('unlined lower garment',['poses','bend','lining_mm'],0),
                ('missing left bend',['poses','left'],{}),
                ('lower self-intersection',['poses','half','self_hits'],3),
                ('garment against body',['poses','right','skin_hits'],1),
                ('lower drift',['poses','return','return_mm'],5)]
            if 'shapes' in reopened['lower_form']:
                cases_lower.extend([
                    ('changed knee geometry',['shapes','R','sha256'],'d'*64),
                    ('flattened knee',['poses','bend','L','min_area'],.7),
                    ('cross-linked knees',['poses','right','L','flex'],.3),
                    ('backwards trouser lining',['poses','half','R','signed_mm'],-1)])
            else:
                cases_lower.extend([
                    ('buried binding',['poses','rest','trim_min_mm'],-.02),
                    ('floating braid',['poses','left','trim_max_mm'],6.),
                    ('missing trim samples',['poses','right','probes'],10),
                    ('rigid skirt',['poses','bend','hem_mm'],0)])
            for case,keys,new in cases_lower:
                stale(case,file,changed(clone/file,['lower_form']+keys,new))
            if 'lower_motion' in reopened:
                for case,keys,new in [
                    ('missing hem frame',['14'],{}),
                    ('moving hem collision',['19','crossings'],2),
                    ('hem did not return',['49','peak_mm'],.2)]:
                    stale(case,file,changed(clone/file,['lower_motion']+keys,new))
        if 'sleeve_form' in reopened:
            file='records/reopened.json'
            for case,keys,new in [
                ('cuff gap',['23','R','seam_mm'],.65),
                ('detached shoulder',['11','L','cap_mm'],.38),
                ('flat elbow',['23','R','min_area'],.58),
                ('inverted lining',['9','R','signed_mm'],-1.0),
                ('wrong sleeve reset',['49','R','return_mm'],.5),
                ('cuff overlap',['17','L','crossings'],1),
                ('sleeve and arm',['29','R','skin_hits'],2),
                ('wrong flex curve',['17','flex'],.01),
                ('missing sleeve frame',['30'],{})]:
                stale(case,file,changed(clone/file,['sleeve_form','frames']+keys,new))
        if 'hand_form' in reopened:
            file='records/reopened.json'
            for case,keys,new in [
                ('missing palm',['sides','R'],{}),
                ('no thenar',['sides','L','radial'],0),
                ('backwards thumb',['sides','R','opposition'],-.02),
                ('detached digit',['sides','L','digits','index','bound'],False),
                ('missing nail',['sides','R','digits','thumb','nail_mm'],0),
                ('stuck tip',['sides','R','digits','little','poses','grip','travel'],0),
                ('bad half grip',['contacts','half','high'],[24])]:
                stale(case,file,changed(clone/file,['hand_form']+keys,new))
        if 'bob_layers' in reopened:
            file='records/reopened.json'
            for case,keys,new in [
                ('lost locks',['locks'],{}),
                ('floating side',['locks','SM_SideWisp.L','root'],.09),
                ('missing rear anchor',['locks','SM_BackLock.R','crossings'],0),
                ('blunt panel',['locks','SM_Veil.L','tip_ratio'],.9),
                ('detached temple',['locks','SM_Temple.R','bound'],False),
                ('folded accent',['locks','SM_Feather.L','turn_cos'],-.98)]:
                stale(case,file,changed(clone/file,['bob_layers']+keys,new))
        if 'bob_mm' in reopened:
            for case,frame,name,value in [('moving root','17','SM_BackLock.R',[.03,1.43]),
                                          ('wrong tip reset','49','SM_Veil.L',[0,.15]),
                                          ('lost motion sample','08','SM_Feather.L',None)]:
                stale(case,'records/reopened.json',changed(clone/'records/reopened.json',
                      ['bob_mm',str(int(frame)),name],value))
        if 'face_form' in reopened:
            file='records/reopened.json'
            for case,keys,new in [
                ('missing lid frames',['face_form','frames'],{}),
                ('floating lash',['face_form','frames','17.5','SM_Lash.R','lift'],.06),
                ('slipped eyelid',['face_form','slides','18','SM_UpperRim.L/SlideLate'],0),
                ('flat upper lip',['face_form','features','upper_lip'],0)]:
                stale(case,file,changed(clone/file,keys,new))
        if 'strokes' in reopened:
            file='records/reopened.json'
            for case,keys,new in [
                ('buried brow',['strokes','4','SM_Brow.L'],[-.003,.001]),
                ('lifted nose',['strokes','8','SM_Nose'],[.004,.01]),
                ('absent contact row',['strokes','7'],{}),
                ('missing attachment',['strokes'],None)]:
                stale(case,file,changed(clone/file,keys,new))
        if 'final' in meta['views']:
            for case,file,keys,new in [
                ('rejected','records/reviews.json',['variations',-1,'decision'],'rejected'),
                ('visibility','records/reviews.json',['history',-1,'visible'],1),
                ('failed recovery','records/reopened.json',['recovery','high','max_mm'],90),
                ('omitted image','records/reopened.json',['recovery','images'],[]),
                ('wrong mapping','records/painted.json',['expected','SM_Face'],[])]:
                stale(case,file,changed(clone/file,keys,new))
        delivery.verify(clone,expected=expected)
    if quality.digest(original)!=expected:
        raise AssertionError('Original manifest changed')
    return cases


def source_cases(source):
    cases={}
    history=selection.trace(source)
    if history.folder==history.paint:
        return cases
    receipt=source/'selection.json'
    original=quality.digest(receipt)
    with tempfile.TemporaryDirectory(dir=source.parent,prefix='atelier-variant-') as tmp:
        clone=Path(tmp)
        names=set(quality.read(source/'variant.json')['evidence'])|set(quality.read(receipt)['proof'])
        for filename in sorted(names|{'selection.json','variant.json'}):
            if not (source/filename).resolve().is_relative_to(source):
                raise AssertionError('Local evidence expected')
            shutil.copyfile(source/filename,clone/filename)
        choice=clone/'selection.json'
        def trace():
            return selection.trace(clone)
        if trace().head!=history.head:
            raise AssertionError('Copy changed')
        with replace(choice,None):
            reject(cases,'pending',trace,'Review this variant')
        for field,value in [('decision','rejected'),('basis',''),('previous','f'*64),
                            ('manifest','f'*64),('parent','.'),('proof',{}),('checks',{})]:
            with replace(choice,changed(choice,[field],value)):
                reject(cases,field,trace)
        with replace(clone/'design.json',changed(clone/'design.json',['name'],'different')):
            reject(cases,'mixed character',trace,'Evidence changed')
        p=clone/next(iter(quality.read(choice)['proof']))
        with replace(p,b'{}'):
            reject(cases,'altered proof',trace,'Evidence changed')
        if 'change' in quality.read(choice):
            for k,v in [('change','.'),('change_head','e'*64)]:
                with replace(choice,changed(choice,[k],v)):
                    reject(cases,k,trace)
        if trace().head!=history.head:
            raise AssertionError('Transient edits persisted')
    if quality.digest(receipt)!=original:
        raise AssertionError('Original selection changed')
    return cases


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    ap.add_argument('other',type=Path)
    ap.add_argument('--source',type=Path)
    args=ap.parse_args()
    result={'portable':portable(args.folder.resolve(),args.other.resolve())}
    if args.source:
        result['source']=source_cases(args.source.resolve())
    print(json.dumps(result,ensure_ascii=False,indent=2))
