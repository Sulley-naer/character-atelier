"""Stage evidence and human review for local character projects. No Blender needed."""
import argparse
import hashlib
import json
import os
import re
import unicodedata
import intent
import art_direction
import threeview
import screencheck
from datetime import datetime, timezone
from pathlib import Path

STAGES = {
    'form': ('基础白模', dict(silhouette='正侧背、身高、头身、站姿和辨识度',
                        portrait='正脸、斜侧和侧脸，发际线、五官和气质',
                        movement='高风险动作、活动余量和遮挡，静态项目写明范围')),
    'sculpt': ('形体精修', dict(anatomy='头颈、肩肘、骨盆、膝踝和皮肤曲面过渡',
                           layers='发束层次、服装受力、厚薄及角色专属部件')),
    'topology': ('拓扑与分件', dict(pieces='分件、衣下范围、可编辑性和回退母版',
                             flow='关节布线、接缝、法线、极限姿势和穿插')),
    'surface': ('UV 与材质', dict(uv='展开、拉伸、接缝和烘焙，纯色项目注明免测项',
                           light='中性灯与目标灯下的分色、反射和材质层次')),
    'rig': ('骨骼与物理', dict(binding='层级、权重、关节、眼睑闭合、回位和往返',
                         dynamics='头发、服装及附件动态，未做物理要注明范围')),
    'final': ('最终呈现', dict(match='同机位与目标对照，远近景和转面复核',
                         reopen='重开最终文件，列出已测、未测、限制和回退位置')),
}
ORDER = list(STAGES)
REQUIRED = {'front','quarter','side','back','face','cheek','profile'}
DECISIONS = ('confirmed','delegated','checked','assessed','rejected')
SCHEMA = 'atelier-review-1'


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1048576),b''):
            h.update(block)
    return h.hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text('utf-8-sig'))


def write(path, data):
    with path.open('x',encoding='utf8') as f:
        json.dump(data,f,ensure_ascii=False,indent=2)


def label(path, folder):
    try:
        return Path(os.path.relpath(path, folder)).as_posix()
    except ValueError:  # Windows volumes
        return path.as_posix()


def fingerprint(folder, files):
    result = {}
    for path in files:
        p = path.resolve(strict=True)
        require(p.is_file() and p.stat().st_size > 0,'Empty evidence: '+str(p))
        result[label(p,folder)] = digest(p)
    return result


def verify(folder, evidence):
    require(evidence,'Missing evidence')
    for name, expected in evidence.items():
        p = folder/name
        require(p.is_file() and digest(p)==expected, 'Evidence changed or missing: '+name)


def start(folder, source, report, prior=None):
    """Freeze the reviewed blend and evidence, never infer approval from a render."""
    files = [source, folder/'report.json']
    if not prior and report.get('rig')=='pass':
        files.extend([folder/'rig-report.json',folder/'character.glb'])
        if (folder/'surfaces.json').exists():
            files.append(folder/'surfaces.json')
    if prior is None:
        files.append(folder/'clay.json')
        if (folder/'sculta-fit.json').is_file():
            from sculta_adapter import FIT_FILES
            files.extend(folder/n for n in FIT_FILES)
        if (folder/'three-view.json').is_file():
            files.extend(folder/n for n in threeview.paths(read(folder/'three-view.json')))
        if 'relief' in report and (folder/'sculpt.glb').exists():
            files.append(folder/'sculpt.glb')
        if (folder/'proportions.json').exists():
            files.append(folder/'proportions.json')
        if (folder/'design.json').exists():
            files.extend([folder/'design.json',folder/'rebuild.json'])
    else:
        files.extend([folder/'rig-report.json', folder/'character.glb', folder/'palette.json'])
        if (folder/'design.json').is_file():
            files.append(folder/'design.json')
        for name in ['proportions.json','surfaces.json']:
            if (folder/name).exists():
                files.append(folder/name)
    if prior and report.get('surface','palette')!='palette':
        from surface_review import validate
        files.extend(validate(folder,read(folder/'paint.json'),report))
    files.extend(folder/(view+'.png') for view in report['views'])
    snap = dict(schema=SCHEMA, review_protocol=2, source=label(source,folder), prior=prior,
                evidence=fingerprint(folder,files), stages={
                    k:dict(title=title, checks=checks) for k,(title,checks) in STAGES.items()
                })
    write(folder/'quality.json',snap)


# Catch explicit non-results in both legacy and current records. Content still needs
# human review. A local reference cannot independently authenticate the speaker.
UNRESOLVED = re.compile(
    r'未(?:获(?:得)?|收到|经|有|做|能|完成|进行|实际|通过)?(?:任何|明确|用户|用户的)?'
    r'(?:审核|审阅|复核|检查|检验|验证|测|通过|确认|授权|同意|批准|评估|看过)'
    r'|没(?:有)?(?:收到|得到|获得|做|实际)?(?:用户)?(?:授权|确认|测|检查|同意|看|验收)'
    r'|无授权|未经允许|拒绝授权|尚无授权|未获准|不合格|未执行|未做测试|未核实|未核对'
    r'|待(?:测|确认|验证|检查|审|授权|定)|不通过|失败|需返修|未完成|未通过'
    r'|\b(?:untested|unchecked|unverified|unconfirmed|unauthori[sz]ed|pending|fail(?:ed)?|failure|rejected|todo|tbd|unknown)\b'
    r'|\b(?:no|not)\s+(?:yet\s+)?(?:authori[sz]\w*|approved|tested|checked|verified|confirmed|reviewed|consent)\b',
    re.I)


def resolved(text):
    if not isinstance(text,str):
        return False
    text=unicodedata.normalize('NFKC',text).strip()
    return (any(c.isalnum() for c in text) and
            text.casefold().strip('.。!！') not in {'na','n/a','none','null','skip','skipped',
                'placeholder','pass','ok','无','不适用','略','跳过','占位','通过','同上','未看'} and
            not UNRESOLVED.search(text) and not UNRESOLVED.search(re.sub(r'\s+', '', text)))


def observations(basis, checks, expected, *, strict):
    require(resolved(basis),'Give a concrete review basis. Unresolved decisions must stay pending.')
    require(isinstance(checks,dict) and checks.keys()==expected.keys(),
            'Record each check: '+', '.join(expected))
    for key, value in checks.items():
        require(isinstance(value,str),'Expected an observation for '+key)
        prefix, sep, notes = value.partition(':')
        explicit = sep and prefix.strip().lower()=='pass'
        require((not strict or explicit) and resolved(notes if explicit else value),
                'Expected '+key+'=pass:<actual observation>. Failed or untested checks block approval.')


def validate_decision(stage, decision, basis, checks, *, strict=False, assessment=None, art=None, views=(), tri=None):
    require(isinstance(basis,str) and basis.strip(),'Give the reason or authorization')
    require(decision in DECISIONS,'Unknown decision')
    if decision == 'rejected':
        return
    expected=STAGES[stage][1]
    if tri is not None:
        expected={**expected,**threeview.checks(tri,stage)}
        require(isinstance(checks,dict),'Missing three-view checks')
        threeview.validate(tri,stage,checks,views)
    if assessment is not None:
        require(stage=='form' and decision=='assessed','白模由制作者逐项验收，不能用用户满意、确认或代选替代。')
        goal=assessment['goal']
        if 'three_view' in goal:
            require(tri is not None and tri['originals']==goal['three_view'],'缺少原始三视图记录')
        require(intent.valid_goal(goal),
                'Incomplete modelling criteria')
        extra=intent.checks(goal)
        expected={**expected,**extra}
        observations(basis,checks,expected,strict=True)
        intent.validate_matches(goal,checks,assessment['views'],resolved,expected)
        art_direction.validate(goal.get('art'),stage,checks,assessment['views'],resolved)
        return
    require(decision!='assessed','Assessment requires a new-character goal')
    if stage in ('form','final'):
        require(decision in ('confirmed','delegated'),'Requires user selection or explicit delegation')
    if art is not None:
        if stage!='final':
            require(decision=='checked','中间阶段由制作者按画风实测，不能用用户确认代替。')
        expected={**expected,**art_direction.checks(art,stage)}
        art_direction.validate(art,stage,checks,views,resolved)
        if stage=='rig' and art['route']=='cel' and tri and tri.get('screen'):
            moving={'wave','blink','halfblink','motion','bend'} & set(views)
            require(checks['art_cel'][5:].partition('|')[0] in moving,
                    '三渲二绑定复核需引用本版实际动作或眨眼视图，不能仅看静置图')
    observations(basis,checks,expected,strict=strict or art is not None)


def validate_physical_evidence(folder,row,source_hash):
    if row.get('decision')!='assessed' or row['assessment']['goal']['profile'] not in ('game','motion'):
        return
    reports=[name for name in row.get('attachments',{}) if Path(name).name=='layers.json']
    peak=(row.get('three_view') or {}).get('screen',{}).get('peak')
    evidence=[read(folder/name) for name in reports]
    require(evidence and all(intent.motion_proof(r,source_hash) for r in evidence),
            '请用 --evidence 附本版白模的 layers.json，检查实际风险部件，含第 1、49 帧和中间子帧，命中须返修。')
    if peak is not None:
        require(all(peak in r['plan']['frames'] for r in evidence),
                '穿插检查需覆盖本版透视动作帧 '+str(peak))


def bind_authority(folder, row, authority):
    if row['decision'] in ('confirmed','delegated'):
        require(authority is not None,'Supply --authority with a scoped user decision')
        path=Path(authority).resolve(strict=True)
        require(path.suffix.lower()=='.json','Expected a local JSON authority record')
        row['authority']=label(path,folder)
        row['attachments'].update(fingerprint(folder,[path]))
    else:
        require(authority is None,'Only confirmed or delegated decisions take --authority')


def verify_authority(folder, row, stage, blend):
    if row['decision'] not in ('confirmed','delegated'):
        return
    name=row.get('authority')
    require(isinstance(name,str) and name in row.get('attachments',{}),'Missing authority evidence')
    auth=read(folder/name)
    require(isinstance(auth,dict) and auth.get('stage')==stage
            and auth.get('decision')==row['decision'] and auth.get('blend_sha256')==blend
            and resolved(auth.get('reference')) and resolved(auth.get('scope')),
            'User decision must identify this stage, file, source reference and authorized scope')


def filename(stage):
    return f'{ORDER.index(stage)+1:02d}-{stage}.json'


CORE_BLINK = {'SM_'+part+'.'+side for side in ('L','R')
              for part in ('White','Eye','Iris','Pupil','Lash','Wing')}


def construction_blockers(record, diagnostics=False, crown=False):
    """Validate the samples independently of the worker's summary verdict."""
    from math import isfinite
    from construction_review import CORE,LOWER,SEAM_LIMIT_MM,seams_ok,coverage_ok
    if not isinstance(record,dict):
        return ['缺少白模结构检查记录']
    issues=[]
    if record.get('status')!='pass' or record.get('blockers')!=[]:
        issues.append('结构检查失败，请检查 clay.json 中的 construction.blockers 和各姿势的 hits')
    if (crown or 'coverage' in record) and not coverage_ok(record.get('coverage')):
        issues.append('头顶或后脑发壳覆盖不足，检查发量和发际线')
    parts=record.get('parts')
    spans=record.get('paired_span_mm')
    def span_ok(span):
        return (isinstance(span,list) and len(span)==2
                and all(type(x) in (int,float) and isfinite(x) for x in span)
                and 0<span[0]<=span[1])
    if (not isinstance(parts,dict) or not all(type(n) is int and n>0 for n in parts.values())
            or parts.get('body')!=1 or len(LOWER & parts.keys())!=1
            or any(parts.get(k,0)<n for k,n in CORE.items())):
        issues.append('缺少连续基础层、发束或服装分件')
        parts={}
    if (not isinstance(spans,dict) or not spans
            or len(spans)!=sum(n for k,n in parts.items() if k not in ('body','hair'))
            or not all(map(span_ok,spans.values()))):
        issues.append('缺少有效的双层衣片间距记录')
    poses=record.get('poses')
    if not isinstance(poses,dict):
        poses={}
    if not {'rest','motion','bend'}<=poses.keys() or any(
            not isinstance(row,dict) or row.get('hits')!=[]
            or type(row.get('pairs')) is not int or row['pairs']<=0
            or row.get('meshes')!=sum(parts.values()) for row in poses.values()):
        issues.append('缺少结构检查姿势或存在穿插')
    if record.get('seam_limit_mm')!=SEAM_LIMIT_MM or any(
            not isinstance(row,dict) or not seams_ok(row.get('armholes')) for row in poses.values()):
        issues.append('缺少左右袖窿记录或外侧接缝超出容差')
    if diagnostics and not set(map(str,range(1,50)))<=poses.keys():
        issues.append('缺少 49 帧的服装和发束结构检查')
    return issues


def clay_blockers(info, *, constructed=False, diagnostics=False, relief=False):
    issues = []
    views = info['views']
    required = REQUIRED | ({'motion','blink','halfblink','bend'} if info['atelier'] else set())
    if 'blink_geometry' in info:
        import blink_review
        eyes=info['blink_geometry']
        issues.extend(blink_review.issues(eyes))
        import occlusion_review
        if isinstance(eyes,dict) and eyes.get('schema')==occlusion_review.SCHEMA:
            required |= occlusion_review.VIEWS.keys()
            issues.extend(occlusion_review.view_issues(views))
            if info.get('face_form_required') is not True:
                issues.append('眼睑遮挡需要完整头脸曲面')
        if not isinstance(eyes,dict) or eyes.get('status')!='pass' or eyes.get('blockers')!=[]:
            issues.append('眨眼几何检查未通过')
    if 'gaze_form' in info or 'gaze_required' in info:
        import gaze_review
        data=info.get('gaze_form')
        required |= gaze_review.VIEWS.keys()
        issues.extend(gaze_review.issues(data))
        issues.extend(gaze_review.view_issues(views))
        if (not isinstance(data,dict) or info.get('gaze_required') is not True
                or data.get('status')!='pass' or data.get('blockers')!=[] or 'blink_geometry' not in info):
            issues.append('视线联动检查失败')
    formed='face_form' in info or 'face_form_required' in info
    if formed:
        import face_review
        required |= face_review.VIEWS
        data=info.get('face_form')
        issues.extend(face_review.issues(data))
        issues.extend(face_review.view_issues(views,info.get('meshes')))
        if (info.get('face_form_required') is not True or not isinstance(data,dict)
                or data.get('status')!='pass' or data.get('blockers')!=[]
                or 'portrait' not in info or 'blink_geometry' not in info):
            issues.append('头脸曲面、眼睑和睫毛检查未通过')
    if 'boot_form' in info or 'boot_required' in info:
        import boot_review
        required |= boot_review.VIEWS.keys()
        data=info.get('boot_form')
        issues.extend(boot_review.issues(data))
        issues.extend(boot_review.view_issues(views,info.get('meshes')))
        if (info.get('boot_required') is not True or 'lower_form' not in info or not boot_review.valid(data)):
            issues.append('靴子造型、屈膝或足趾检查失败')
    if 'lower_form' in info or 'lower_required' in info:
        import lower_review
        required |= lower_review.VIEWS.keys()
        data=info.get('lower_form')
        issues.extend(lower_review.issues(data))
        issues.extend(lower_review.view_issues(views,info.get('meshes')))
        if (info.get('lower_required') is not True or 'relief' not in info
                or not lower_review.valid(data)):
            issues.append('裙边或屈膝动作检查失败')
    if 'sleeve_form' in info or 'sleeve_required' in info:
        import sleeve_review
        required |= sleeve_review.VIEWS.keys()
        data=info.get('sleeve_form')
        issues.extend(sleeve_review.issues(data))
        issues.extend(sleeve_review.view_issues(views,info.get('meshes')))
        if (info.get('sleeve_required') is not True or 'relief' not in info
                or not sleeve_review.valid(data)):
            issues.append('双袖接缝或弯肘动作检查失败')
    if 'hand_form' in info or 'hand_required' in info:
        import hand_review
        required |= hand_review.VIEWS.keys()
        data=info.get('hand_form')
        issues.extend(hand_review.issues(data))
        issues.extend(hand_review.view_issues(views,info.get('meshes')))
        if (info.get('hand_required') is not True or 'relief' not in info
                or not hand_review.valid(data)):
            issues.append('双手形体或半握动作检查失败')
    if 'bob_layers' in info or 'bob_required' in info:
        import bob_review
        required |= bob_review.VIEWS.keys()
        data=info.get('bob_layers')
        issues.extend(bob_review.issues(data))
        issues.extend(bob_review.view_issues(views,info.get('meshes')))
        if (info.get('bob_required') is not True or 'portrait' not in info
                or not bob_review.valid(data)):
            issues.append('分层短发检查未通过')
    if 'portrait' in info or 'portrait_required' in info:
        import portrait_review
        required |= portrait_review.VIEWS
        data=info.get('portrait')
        issues.extend(portrait_review.issues(data,info.get('portrait_required')))
        if not isinstance(data,dict) or data.get('status')!='pass' or data.get('blockers')!=[]:
            issues.append('眉眼和发饰复查未通过')
    if relief or 'relief' in info or info.get('relief_required'):
        from sculpt_review import VIEWS, issues as sculpt_issues
        required |= VIEWS
        constructed=True
        record=info.get('construction')
        parts=record.get('parts') if isinstance(record,dict) else None
        count=(sum(parts.values()) if isinstance(parts,dict)
               and all(type(i) is int and i>0 for i in parts.values()) else 0)
        issues.extend(sculpt_issues(info.get('relief'),count,diagnostics))
        poses=record.get('poses') if isinstance(record,dict) else None
        if not isinstance(poses,dict) or 'grip' not in poses:
            issues.append('一级动作层缺少半握手检查')
        if 'grip' in views and (not isinstance(views['grip'],dict) or views['grip'].get('pose')!='grip'):
            issues.append('手指特写缺少半握姿势')
    if constructed or 'construction' in info:
        from construction_review import VIEWS
        required |= VIEWS
        issues.extend(construction_blockers(info.get('construction'), diagnostics, info.get('crown_required')))
    missing = required - set(views)
    if missing:
        issues.append('缺少检查视图 ' + ', '.join(sorted(missing)))
    if info['geometry']['status'] != 'pass':
        issues.append('网格检查失败，请查看 clay.json 中的 geometry.blockers')
    if not info['atelier'] or missing:
        return issues
    if not info.get('stress_pose'):
        issues.append('未记录屈膝转头测试')
    if not isinstance(views, dict):
        return issues + ['缺少双眼眨眼数据，请重新运行 clay']
    for name, frame, target in [('halfblink',17.5,.5), ('blink',19,1.)]:
        sample = views[name]
        values = sample.get('blink_values', {})
        if sample.get('frame') != frame:
            issues.append(f'{name} 取帧有误，应为 {frame:g}')
        failed = CORE_BLINK - set(values)
        if formed:
            failed |= face_review.PARTS - set(values)
        for part, value in values.items():
            if type(value) not in (float,int) or not abs(value-target) <= .001:
                failed.add(part)
        if failed:
            issues.append(f'{name} 眨眼缺失或不同步 ' + ', '.join(sorted(failed)))
    return issues


def state(folder, *, parent=False):
    folder = folder.resolve()
    manifest = folder/'quality.json'
    snap = read(manifest)
    require(snap.get('schema')==SCHEMA,'Unexpected review format')
    verify(folder,snap['evidence'])
    source = folder/snap['source']
    require(snap['source'] in snap['evidence'] and source.suffix.lower()=='.blend','Missing reviewed source')
    report = read(folder/'report.json')
    issues = []
    assessment=None
    tri=None
    board=None
    example=False
    # All features in this snapshot must refer to the same exchange clip.
    curves=None
    def tracks():
        nonlocal curves
        if curves is None:
            from motion_review import clip
            curves=clip(folder/'character.glb',rig)
        return curves
    prior = snap['prior']
    require(not (parent and prior),'Cannot chain two presentation folders')
    for n in ['report.json',*[v+'.png' for v in report['views']]]:
        require(n in snap['evidence'],'Review file missing: '+n)
    if report.get('measurements') is not None:
        require('proportions.json' in snap['evidence']
                and read(folder/'proportions.json')==report['measurements'],'Mismatched proportions')
    if report.get('rig')=='pass':
        require(all(k in snap['evidence'] for k in ('rig-report.json','character.glb')),'Missing rig evidence')
        rig=read(folder/'rig-report.json')
        require(rig['status']=='pass' and rig['blend_sha256']==snap['evidence'][snap['source']]
                and rig['glb_sha256']==snap['evidence']['character.glb'],'Mismatched rig audit')
        if 'surfaces' in rig:
            require('surfaces.json' in snap['evidence'] and rig['surfaces'].get('status')=='pass'
                    and read(folder/'surfaces.json')==rig['surfaces'],'Missing or failed surface audit')
        if 'design.json' in snap['evidence'] and 'gaze_form' in read(folder/'design.json'):
            import gaze_review
            require(gaze_review.exchange_ok(rig),'Missing gaze subframe comparison')
            tracks()
            if prior:
                require(gaze_review.VIEWS.keys()<=set(report['views']),'Missing painted gaze views')
        if 'design.json' in snap['evidence'] and read(folder/'design.json').get('blink_mode')=='occlusion':
            import occlusion_review
            require(occlusion_review.exchange_ok(rig),'Missing eye subframe comparison')
            if prior:
                require(occlusion_review.COLOUR.keys()<=set(report['views']),'Missing painted eye views')
    if prior:
        p = state(folder/prior['folder'],parent=True)
        require(p['head']==prior['head'] and p['ready_to_develop'],'Stale shape review')
        require(report['source_sha256']==p['source_sha256'],'Wrong approved master')
        require(report.get('measurements')==read(folder/prior['folder']/'report.json').get('measurements'),
                'Proportions differ from approved master')
        require('palette.json' in snap['evidence'] and report.get('rig')=='pass','Missing technical evidence')
        require({'front','side','back','hero','blink','wave'} <= set(report['views']),'Incomplete color views')
        original=read(folder/prior['folder']/'clay.json')
        if 'gaze_form' in original:
            require('design.json' in snap['evidence'] and 'gaze_form' in read(folder/'design.json'),
                    'Missing painted gaze controls')
            import gaze_review
            require(not gaze_review.issues(original['gaze_form'],read(folder/'design.json')),
                    'Gaze settings differ from the white model')
        if 'boot_form' in original:
            import boot_review
            require('design.json' in snap['evidence'] and boot_review.valid(original['boot_form'],
                    read(folder/'design.json')) and boot_review.COLOUR.keys()<=set(report['views'])
                    and boot_review.exchange_ok(rig),'Missing boot views or changed toe response')
        if 'lower_form' in original:
            import lower_review
            require('design.json' in snap['evidence'] and 'lower_form' in read(folder/'design.json')
                    and lower_review.COLOUR.keys()<=set(report['views']),'Missing painted garment views')
            glb=folder/'character.glb'
            require(lower_review.exchange_ok(glb,tracks(),original['lower_form']),
                    'Painted knee shapes differ from the white model')
        if 'sleeve_form' in original:
            import sleeve_review
            require('design.json' in snap['evidence'] and 'sleeve_form' in read(folder/'design.json')
                    and sleeve_review.COLOUR.keys()<=set(report['views']),'Missing painted sleeve views')
            require(sleeve_review.motion_ok(tracks(),
                                            original['sleeve_form']),'Painted sleeve differs from white motion')
        if 'hand_form' in original:
            import hand_review
            require('design.json' in snap['evidence'] and 'hand_form' in read(folder/'design.json')
                    and hand_review.COLOUR.keys()<=set(report['views']),'Missing painted hands')
        if 'bob_layers' in original:
            import bob_review
            require('design.json' in snap['evidence'] and 'bob_layers' in read(folder/'design.json')
                    and bob_review.COLOUR.keys()<=set(report['views']),'Missing painted bob views')
        if ('blink_geometry' in original
                and 'design.json' in snap['evidence'] and read(folder/'design.json').get('style')=='chibi'):
            require({'face','profile','halfblink'} <= set(report['views']), 'Incomplete chibi eye views')
        if report.get('surface','palette')!='palette':
            from surface_review import validate
            for path in validate(folder,read(folder/'paint.json'),report):
                require(label(path,folder) in snap['evidence'],'Untracked texture or audit')
        reviews = p['reviews'].copy()
        stages = ORDER[3:]
        ready = True
        can_develop = False
    else:
        require('clay.json' in snap['evidence'],'Missing clay report')
        info = read(folder/'clay.json')
        require(set(info['views'])==set(report['views']),'Wrong clay views')
        require(report.get('blend_sha256')==snap['evidence'][snap['source']],'Wrong clay master')
        design=read(folder/'design.json') if 'design.json' in snap['evidence'] else {}
        constructed=('construction' in report or 'construction' in info
                     or 'construction' in design or info.get('construction_required',False))
        relief=('relief' in report or 'relief' in info or 'relief' in design
                or info.get('relief_required',False))
        issues = clay_blockers(info,constructed=constructed,diagnostics=report.get('rig')=='pass',relief=relief)
        if 'blink_protocol' in report or 'blink_mode' in design:
            import blink_review
            require(report.get('blink_protocol')==(info.get('blink_geometry') or {}).get('schema')
                    ==blink_review.protocol(design),
                    'Missing closed-eye alignment audit')
        if 'blink_geometry' in report or 'blink_geometry' in info:
            require(report.get('blink_geometry') and isinstance(info.get('blink_geometry'),dict)
                    and report['blink_geometry']==info['blink_geometry'].get('status'),'Missing eye aperture evidence')
        if 'gaze_form' in design or 'gaze_form' in report or 'gaze_form' in info:
            import gaze_review
            data=info.get('gaze_form')
            require(info.get('gaze_required') is True and isinstance(data,dict)
                    and report.get('gaze_form')==data.get('status'),'Missing gaze evidence')
            if design:
                require('gaze_form' in design,'Unexpected gaze evidence')
                issues.extend(gaze_review.issues(data,design))
        if 'face_form' in design or 'face_form' in report or 'face_form' in info:
            require(info.get('face_form_required') is True and report.get('face_form')
                    and isinstance(info.get('face_form'),dict)
                    and report['face_form']==info['face_form'].get('status'),'Missing facial volume evidence')
        if 'boot_form' in design or 'boot_form' in report or 'boot_form' in info:
            import boot_review
            require(info.get('boot_required') is True and report.get('boot_form')
                    and isinstance(info.get('boot_form'),dict)
                    and report['boot_form']==info['boot_form'].get('status'),'Missing boot evidence')
            if design and not boot_review.valid(info['boot_form'],design):
                issues.append('靴子设计或姿势复核不符')
            if report.get('rig')=='pass' and not boot_review.exchange_ok(rig):
                issues.append('白模 GLB 足趾或脚踝对照失败')
        if 'lower_form' in design or 'lower_form' in report or 'lower_form' in info:
            import lower_review
            require(info.get('lower_required') is True and report.get('lower_form')
                    and isinstance(info.get('lower_form'),dict)
                    and report['lower_form']==info['lower_form'].get('status'),'Missing lower garment evidence')
            if design and ('lower_form' not in design or design.get('outfit')!=info['lower_form'].get('outfit')):
                issues.append('设计卡与下装不符')
            if report.get('rig')=='pass':
                glb=folder/'character.glb'
                if not lower_review.exchange_ok(glb,tracks(),info['lower_form']):
                    issues.append('白模 GLB 裤腿补形或下装证据异常')
        if 'sleeve_form' in design or 'sleeve_form' in report or 'sleeve_form' in info:
            require(info.get('sleeve_required') is True and report.get('sleeve_form')
                    and isinstance(info.get('sleeve_form'),dict)
                    and report['sleeve_form']==info['sleeve_form'].get('status'),'Missing sleeve evidence')
            if report.get('rig')=='pass':
                import sleeve_review
                if not sleeve_review.motion_ok(tracks(),info['sleeve_form']):
                    issues.append('白模 GLB 未保留右袖弯肘补形')
        if 'hand_form' in design or 'hand_form' in report or 'hand_form' in info:
            require(info.get('hand_required') is True and report.get('hand_form')
                    and isinstance(info.get('hand_form'),dict)
                    and report['hand_form']==info['hand_form'].get('status'),'Missing hand evidence')
        if 'bob_layers' in design or 'bob_layers' in report or 'bob_layers' in info:
            require(info.get('bob_required') is True and report.get('bob_layers')
                    and isinstance(info.get('bob_layers'),dict)
                    and report['bob_layers']==info['bob_layers'].get('status'),'Missing layered bob evidence')
        if 'portrait' in design and info.get('portrait_required')!=design['pin']:
            issues.append('正面眼部与发饰检查缺失或左右不符')
        if relief and isinstance(info.get('relief'),dict):
            require(report.get('relief')==info['relief'].get('status'),'Mismatched sculpt review')
            if report.get('rig')=='pass' and 'sculpt.glb' not in snap['evidence']:
                issues.append('缺少三级雕刻参照文件')
            if report.get('rig')=='pass' and (rig.get('frames')!=49 or rig.get('bones')!=52
                    or rig.get('surfaces',{}).get('frames')!=49
                    or rig.get('surfaces',{}).get('weighted_finger_bones')!=30):
                issues.append('高雕角色缺少一级动作层的 52 骨、49 帧往返或 30 根指骨权重检查')
        if constructed and isinstance(info.get('construction'),dict):
            require(report.get('construction')==info['construction'].get('status'),
                    'Mismatched construction review')
        goal=info.get('model_goal')
        if goal is not None:
            require(isinstance(goal,dict),'Invalid model goal')
            example=goal.get('example') is True
            if not example:
                require(intent.valid_goal(goal),
                        'Incomplete modelling criteria')
                assessment=dict(goal=goal,views=report['views'])
                if goal.get('art',{}).get('route')=='cel':
                    issues.extend(art_direction.preview_issues(info))
                    probes=[snap['evidence'].get(k+'.png') for k in art_direction.PREVIEWS]
                    neutral={snap['evidence'].get(k+'.png') for k in art_direction.PREVIEWS.values()}
                    if len(set(probes))!=len(probes) or set(probes)&neutral:
                        issues.append('三渲二检查图缺失或与白模、其他角度重复')
                if goal['profile'] in ('game','motion'):
                    if (report.get('rig')!='pass' or rig.get('frames')!=49 or
                            any(report.get(k)!='pass' for k in ('wave','blink','restored'))):
                        issues.append('动作目标要求白模 GLB 往返、挥手、眨眼及回位。请以 --diagnostics 复测。')
                if goal['profile']=='portrait' and not {'face','cheek','profile'}<=set(report['views']):
                    issues.append('近景目标需正脸、斜侧与侧脸特写。')
        if 'sculta-fit.json' in snap['evidence'] or (folder/'sculta-fit.json').exists():
            from sculta_adapter import validate_fit
            require('three-view.json' in snap['evidence'],'配件缺少三视图复核记录')
            validate_fit(folder,snap,read(folder/'three-view.json'))
        if 'three-view.json' in snap['evidence']:
            board=read(folder/'three-view.json')
            require(board['schema']==threeview.VERSION and set(threeview.paths(board))<=snap['evidence'].keys(),
                    'Incomplete original references or comparison evidence')
            require({v:snap['evidence'][n] for v,n in board['files'].items()}==board['originals'],
                    'Original reference hash mismatch')
            screencheck.verify(info,board.get('screen'))
            if 'screen' in board and 'plan' in board:
                require(all(snap['evidence']['before-'+k+'.png']==board['plan']['screen_images'][k]
                            for k in screencheck.prompts(board['screen'])),'Wrong previous perspective evidence')
            if 'plan' in board or 'screen' in board or (goal and 'three_view' in goal):
                tri=threeview.policy(board)
                threeview.checks(tri,'form')
                actual=threeview.camera(info)
                if goal and 'three_view' in goal:
                    require(goal['three_view']==tri['originals'],'Review reference changed')
                if 'plan' in board:
                    plan=board['plan']
                    require(plan['camera']==actual and plan['project']==threeview.identity(goal),'Review plan mismatch')
                    require(all(snap['evidence'][f'before-{v}.png']==plan['images'][v] and
                                snap['evidence'][f'first-{v}.png']==tri['first'][v] for v in threeview.VIEWS),
                            'Wrong previous or first three-view evidence')
                else:
                    require(all(snap['evidence'][v+'.png']==tri['first'][v] for v in threeview.VIEWS),
                            'First three-view evidence changed')
                issues.extend(board['blockers'])
                if board.get('inspection_only'):
                    issues.append('只读复查不能替代优化验收。原版用原目录，返修请从原目录制定 --plan')
        elif 'screen' in info or (goal and ('three_view' in goal or 'screen' in goal)):
            issues.append('缺少三视图基准，需渲染正侧背')
        ready = not issues
        can_develop = not example and info['deferred'] and info['atelier'] and not info.get('collection')
        reviews = {}
        stages = ORDER[:3]
    if prior:
        assessment=p.get('assessment')
        tri=p.get('three_view')
    art=assessment['goal'].get('art') if assessment else None
    notes=p['art_notes'] if prior else []
    side_notes=p['view_notes'] if prior else []
    head = digest(manifest)
    rejected, pending = None, None
    for stage in stages:
        path = folder/filename(stage)
        if not path.exists():
            if not pending and not rejected:
                pending = stage
            continue
        require(not pending and not rejected,'Out-of-order stage decision')
        row = read(path)
        require(row['stage']==stage and row['previous']==head,'Stale decision: '+stage)
        strict=snap.get('review_protocol')==2 or row.get('review_protocol')==2
        expected_assessment=assessment if stage=='form' else None
        require(row.get('assessment')==expected_assessment,'Criteria or review views changed')
        require(not example or row['decision']=='rejected','示例预览不可作为用户白模放行。')
        require(row.get('three_view')==tri,'本阶段与原三视图或优化任务不一致')
        require(row.get('art')==art,'本阶段记录与白模确定的画风不同')
        validate_decision(stage,row['decision'],row['basis'],row['checks'],strict=strict,assessment=expected_assessment,
                          art=art,views=report['views'],tri=tri)
        if strict:
            verify_authority(folder,row,stage,snap['evidence'][snap['source']])
        if row.get('attachments'):
            verify(folder,row['attachments'])
        validate_physical_evidence(folder,row,snap['evidence'][snap['source']])
        if row['decision']=='rejected':
            rejected = stage
        else:
            require(ready,'Missing review renders or failed geometry audit')
            notes=art_direction.review_notes(notes,art,row['checks'])
            side_notes=threeview.validate(tri,stage,row['checks'],report['views'],side_notes)
        reviews[stage] = row['decision']
        head = digest(path)
    valid = not pending and not rejected and ready
    next_checks=STAGES[pending][1].copy() if pending else {}
    if pending=='form' and assessment:
        next_checks.update(intent.checks(assessment['goal']))
    elif pending and art:
        next_checks.update(art_direction.checks(art,pending))
    if pending and tri:
        next_checks.update(threeview.checks(tri,pending))
    return dict(three_view=tri,view_notes=side_notes,
                refinement_rule=threeview.REFINEMENT if board else None,
                comparison='three-view.html' if board else None,art=art,art_notes=notes,review_views=report['views'],source=str(source.resolve()),source_sha256=snap['evidence'][snap['source']],head=head,
                reviews=reviews,rejected=rejected,pending=pending,evidence_ready=ready,blockers=issues,
                next_checks={} if example else next_checks,assessment=assessment,example_only=example,
                required_decision='assessed' if assessment and pending=='form' else None,
                needs_layers=bool(assessment and pending=='form' and assessment['goal']['profile'] in ('game','motion')),
                geometry=info['geometry']['status'] if not prior else p['geometry'],
                ready_to_develop=bool(valid and can_develop),technical=report.get('rig','untested'),
                art_review=reviews.get('form','pending'),
                delivery='review_complete' if prior and valid else 'pending')


def record(folder,stage,decision,basis,checks,attachments=(),*,authority=None):
    current = state(folder)
    require(stage in STAGES and stage==current['pending'],'Stage blocked, already decided or out of order')
    require(not current['example_only'] or decision=='rejected','示例预览不可作为用户白模放行。')
    assessment=current['assessment'] if stage=='form' else None
    validate_decision(stage,decision,basis,checks,strict=True,assessment=assessment,
                      art=current["art"],views=current["review_views"],tri=current["three_view"])
    if decision!='rejected':
        art_direction.review_notes(current['art_notes'],current['art'],checks)
        threeview.validate(current['three_view'],stage,checks,current['review_views'],current['view_notes'])
    require(current['evidence_ready'] or decision=='rejected', ' / '.join(current['blockers']))
    row = dict(stage=stage,review_protocol=2,previous=current['head'],decision=decision,basis=basis,checks=checks,
               attachments=fingerprint(folder,attachments),utc=datetime.now(timezone.utc).isoformat())
    if assessment is not None:
        row['assessment']=assessment
    if current['art']:
        row['art']=current['art']
    if current['three_view']:
        row['three_view']=current['three_view']
    validate_physical_evidence(folder,row,current['source_sha256'])
    bind_authority(folder,row,authority)
    verify_authority(folder,row,stage,current['source_sha256'])
    write(folder/filename(stage),row)
    return state(folder)


def approved(folder):
    current = state(folder)
    require(current['ready_to_develop'],'Review required: '+str(current['rejected'] or
            ' / '.join(current['blockers']) or current['pending'] or 'ineligible source'))
    return Path(current['source']),current['head']


def verified_variant(folder):
    import layers
    snap=read(folder/'variant.json')
    require(snap['schema']=='atelier-variant-1','Unexpected variant format')
    evidence=snap['evidence']
    require(all((folder/k).resolve().is_relative_to(folder.resolve()) for k in evidence),
            'Variant evidence must be local')
    verify(folder,evidence)
    report=read(folder/'report.json')
    op=report['operation']
    require(op in ('perform','jacket','finish','replay','undo-finish'),'Unexpected variation')
    source='candidate.blend' if op in ('finish','replay','undo-finish') else 'character.blend'
    extra={'perform':{'performance.json','contacts.json'},'jacket':{'switch.json'}}.get(op,{'review.json'})
    require({'report.json','design.json','painted.json','rig-report.json','surfaces.json','high-error.json',
             source,'character.glb',*(v+'.png' for v in report['views'])}|extra<=evidence.keys(),
            'Missing variant evidence')
    rig=read(folder/'rig-report.json')
    require(report['schema']==snap['schema'] and report['blend_sha256']==rig['blend_sha256']==evidence[source]
            and report['glb_sha256']==rig['glb_sha256']==evidence['character.glb']
            and rig['status']==rig['surfaces']['status']==report['rig']=='pass'
            and rig['surfaces']==read(folder/'surfaces.json') and rig['frames']==rig['surfaces']['frames']==49
            and rig['bones']==52 and rig['surfaces']['weighted_finger_bones']==30
            and rig['skinned_meshes']==report['visible'],'Mismatched variant audit')
    painted=read(folder/'painted.json')
    look=painted['outfit']
    require(report['paint']==layers.exchange(folder/'character.glb',painted)
            and len(look['visible'])==report['visible'],'Mismatched materials or visibility')
    import motion_review
    motion_review.variant(folder,report,painted,rig,evidence)
    return report,look


def cli():
    ap=argparse.ArgumentParser(description=__doc__)
    commands=ap.add_subparsers(dest='op',required=True)
    for name in ('status','record','select'):
        p=commands.add_parser(name)
        p.add_argument('folder',type=Path)
        if name=='select':
            p.add_argument('--parent',type=Path,help='Reviewed parent folder (needed for older edits)')
            p.add_argument('--change',type=Path,help='Selected edit for replay or rollback')
        if name=='record':
            p.add_argument('stage',choices=ORDER)
        if name!='status':
            choices=DECISIONS if name=='record' else ('confirmed','delegated','rejected')
            p.add_argument('--decision',choices=choices,required=True)
            p.add_argument('--basis',required=True)
            p.add_argument('--check',action='append',default=[],metavar='KEY=pass:OBSERVATION')
            p.add_argument('--authority',type=Path,help='Local scoped user decision JSON')
            p.add_argument('--evidence',action='append',default=[],type=Path)
    args=ap.parse_args()
    try:
        if args.op=='status':
            if (args.folder/'variant.json').is_file():
                import selection
                result=selection.status(args.folder)
            else:
                result=state(args.folder)
        else:
            checks={}
            for item in args.check:
                k,sep,v=item.partition('=')
                require(sep and k not in checks,'Expected a unique key=observation')
                checks[k]=v
            if args.op=='select':
                import selection
                result=selection.select(args.folder,args.decision,args.basis,checks,
                                        parent=args.parent,change=args.change,attachments=args.evidence,authority=args.authority)
            else:
                result=record(args.folder,args.stage,args.decision,args.basis,checks,args.evidence,authority=args.authority)
    except (OSError,TypeError,KeyError,ValueError,IndexError,RuntimeError) as exc:
        ap.error(str(exc))
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    cli()
