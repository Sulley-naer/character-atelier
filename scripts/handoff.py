"""Generate the local delivery page from the final manifest and structured review notes."""
import json
from pathlib import Path

import gallery
import quality

TEMPLATE=Path(__file__).resolve().parents[1]/'assets'/'handoff.html'
ACTIONS={'perform':'表情与跟随','jacket':'切换外套','finish':'局部反射',
         'replay':'复用调整','undo-finish':'撤回调整'}
DECISIONS={'confirmed':'本人确认','delegated':'授权代选','checked':'制作复核','assessed':'白模按用途复核'}


def payload(meta,evidence,rig,summary):
    history=evidence['history']
    names=set(k for group in meta['views'].values() for k in group)
    labels={k:v for k,v in gallery.LABELS.items() if k in names}
    # Verification regenerates the original book byte for byte.
    if meta['version'] in ('1.0.0','1.1.0') and 'halfblink' in labels:
        labels['halfblink']=('半闭眼','检查虹膜、睫毛与眼白是否同时收拢。')
    rows=[]
    for key in quality.ORDER:
        record=evidence['stages'][key]
        rows.append([quality.STAGES[key][0],record])
    for step,record in zip(history[2:],evidence['variations']):
        name=ACTIONS[step['operation']]
        if step['operation']=='jacket':
            name+=' · '+('穿上' if step['jacket']=='on' else '脱下')
        if 'target' in step:
            name+=' · '+step['target']
        rows.append([name,record])
    stats=[]
    art=evidence['stages']['form'].get('art')
    if art:
        from art_direction import NAMES
        stats.append(['目标画风',NAMES[art['route']]+' · '+art['target']])
    if meta['measurements']:
        m=meta['measurements']
        stats.extend([['身高',f"{m['height_cm']:g} cm"],['头身比',f"{m['heads']:.2f}"]])
    stats.extend([['骨骼',rig['bones']],['动作帧',rig['frames']],['形态通道',rig['morph_channels']],
                  ['蒙皮网格',rig['skinned_meshes']]])
    if summary['packed']:
        stats.append(['内嵌图像',summary['packed']])
    if 'boot_form' in summary:
        poses=summary['boot_form']['poses']
        errors=rig['surfaces']['boots']['pose_error_m']
        tips=[poses[key][s]['toe_mm'] for key,s in zip(('left','right'),'LR')]
        stats.append(['双靴独立分件',poses['rest']['parts']])
        stats.append(['鞋底接缝配对',str(poses['rest']['welt_probes'])+' 对顶点'])
        gap=max(rig['surfaces']['boots']['seam_error_m'].values())
        stats.append(['回读后最大接缝偏差',f'{gap*1000:.5f} mm'])
        stats.append(['左右鞋尖抬升',f'{tips[0]:.1f} / {tips[1]:.1f} mm'])
        stats.append(['踮脚时右跟离地',f"{poses['rise']['R']['heel_mm']:.1f} mm"])
        stats.append(['靴子七姿势最大往返偏差',f'{max(errors.values())*1000:.4f} mm'])
    if 'lower_form' in summary:
        poses=summary['lower_form']['poses']
        if 'shapes' in summary['lower_form']:
            area=min(poses['bend'][s]['min_area'] for s in 'LR')
            stats.append(['屈膝 78° 最小截面积',f'{100*area:.1f}% 静止值'])
            stats.append(['左右膝补形','母版随骨骼变化 · GLB 保留形态'])
        else:
            gap=min(v['trim_min_mm'] for v in poses.values())
            stats.append(['六姿势裙边最小间距',f'{gap:.2f} mm'])
            if 'lower_motion' in summary:
                stats.append(['摆动检查','49 帧 · 里层与滚边'])
    if 'sleeve_form' in summary:
        frames=summary['sleeve_form']['frames']
        area=min(row['R']['min_area'] for row in frames.values())
        seam=max(row[side]['seam_mm'] for side in 'LR' for row in frames.values())
        if history[-1].get('jacket')=='off':
            stats.append(['外套','母版已隐藏 · GLB 已移除'])
        stats.append(['弯肘最小截面积',f'{100*area:.1f}% 静止值'])
        stats.append(['袖箍最大错位',f'{seam:.3f} mm'])
    if 'hand_form' in summary:
        sides=summary['hand_form']['sides']
        nails=[r['nail_mm'] for palm in sides.values() for r in palm['digits'].values()]
        stats.append(['双手检查','十指 · 三种握姿'])
        stats.append(['甲床起伏',f'{min(nails):.2f}–{max(nails):.2f} mm'])
    if 'bob_layers' in summary:
        stats.append(['分层短发',str(len(summary['bob_layers']['locks']))+' 束'])
        if 'bob_mm' in summary:
            peak=max(row[1] for parts in summary['bob_mm'].values() for row in parts.values())
            stats.append(['发梢最大位移',f'{peak:.2f} mm'])
    if 'eyelids' in rig.get('surfaces',{}):
        timings=rig['surfaces']['eyelids']['frame_error_m']
        stats.append(['眼部帧间对照',str(len(timings))+' 次'])
        stats.append(['眼部最大帧间偏差',f'{max(timings.values())*1000:.4f} mm'])
    if 'high' in summary:
        stats.append(['三级人体顶点',format(summary['high']['vertices'],',')])
    return dict(name=meta['name'],version=meta['version'],blender=rig['blender'],views=meta['views'],
                labels=labels,stats=stats,rows=rows,decisions=DECISIONS,mode=history[-1]['operation'],
                painted='paint' in summary,eyes='eyes' in summary,high='high' in summary,
                surfaces=bool(rig.get('surfaces')),fps=rig['fps'])


def render(meta,evidence,rig,summary):
    data=json.dumps(payload(meta,evidence,rig,summary),ensure_ascii=False,allow_nan=False,
                    separators=(',',':')).replace('<',r'\u003c')
    from delivery import LEGACY_PAGES, PRE_ROOM
    page=TEMPLATE.read_text('utf8')
    if meta['version'] not in LEGACY_PAGES:
        css=(TEMPLATE.parent/'pearl.css').read_text('utf8')
        board=(TEMPLATE.parent/'pearl.js').read_text('utf8')
        page=page.replace('</style>',css+'</style>').replace('</script></body>',board+'</script></body>')
    page=page.replace('__CATALOG__',data)
    if meta['version'] not in PRE_ROOM:
        import review_room
        page=review_room.handoff(page,meta,gallery.LABELS)
    return page


def build(folder,meta,evidence,rig,summary):
    with (folder/'index.html').open('x',encoding='utf8',newline='\n') as out:
        out.write(render(meta,evidence,rig,summary))
