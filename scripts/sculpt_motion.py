"""Optional Blender check of the stored level-three body on the entire greeting.

Run in a disposable Blender process with -P scripts/sculpt_motion.py --
REVIEW_FOLDER [REVIEW_FOLDER ...] --out NEW_JSON. The masters stay read-only.
"""
import argparse
import json
from pathlib import Path
import sys


def require(condition,message):
    if not condition:
        raise ValueError(message)


def check(folder):
    import bpy
    import numpy as np
    import quality
    import highform
    import sculpt_review

    state=quality.state(folder)
    require(state['technical'] in ('untested','pass') and state['evidence_ready']
            and not state['blockers'] and (folder/'clay.json').is_file(),
            'Expected a complete rendered white model')
    info=quality.read(folder/'clay.json')
    require(info.get('relief',{}).get('status')=='pass' and info.get('atelier')
            and not info.get('collection') and info.get('deferred'),
            'Use a full 0.9 white model with the original greeting')
    source=Path(state['source'])
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    body=scene.objects.get('SM_Body')
    require(scene.get('atelier_clay') and sculpt_review.valid_stack(body),'Unexpected sculpt stack')
    rig=body.find_armature()
    require(rig.data.pose_position=='POSE' and rig.animation_data and rig.animation_data.action,
            'Missing pose animation')
    others=[o for o in scene.objects if o.get('atelier_role') and o!=body]
    parts=sum(info['construction']['parts'].values())-1
    require(parts==len(others) and parts>0,'Tagged part count changed')
    high=info['relief']['high']
    rows={}
    errors=[]
    mod=body.modifiers[0]
    level=mod.levels
    first=scene.frame_current
    try:
        mod.levels=3
        for frame in range(1,50):
            scene.frame_set(frame)
            result=sculpt_review.contacts(body,others)
            require(result['vertices']==high and result['pairs']==parts and result['self_checked'],
                    f'Incomplete tests on frame {frame}')
            surface=highform.evaluated(body)
            xyz=highform.coords(surface.data)
            world=np.array(surface.matrix_world)
            xyz=xyz@world[:3,:3].T+world[:3,3]
            require(np.isfinite(xyz).all() and len(xyz)==high,'Invalid high surface')
            if frame==1:
                rest=xyz.copy()
            delta=np.linalg.norm(xyz-rest,axis=1)
            distance=float(np.max(delta))*1000
            if result['hits']:
                errors.append([frame,'intersections',result['hits']])
            if frame==23 and distance<=1.0:
                errors.append([frame,'missing_body_movement'])
            if frame==49 and distance>.01:
                errors.append([frame,'return_to_rest_failed'])
            rows[str(frame)]=dict(max_motion_mm=round(distance,7),hits=result['hits'])
            if frame in (1,19,23,49) or frame%10==0 or result['hits']:
                print(folder.name,'frame',frame,'peak motion',round(distance,5),'mm',
                      'hits',result['hits'],flush=True)
    finally:
        mod.levels=level
        scene.frame_set(first)
    require(quality.state(folder)==state,'Reviewed files changed')
    return dict(status='fail' if errors else 'pass',errors=errors,blend_sha256=state['source_sha256'],
                vertices=high,level=3,tagged_parts_per_frame=parts,self_checked=True,
                frames=rows,return_tolerance_mm=.01)


def main(argv):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders',nargs='+',type=Path)
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args(argv)
    target=args.out.resolve()
    sources=[p.resolve() for p in args.folders]
    if not target.parent.is_dir() or target.suffix.lower()!='.json' or target.exists():
        parser.error('Use a new .json file with an existing parent directory')
    if any(target.is_relative_to(p) for p in sources):
        parser.error('Keep the report outside the reviewed folders')
    if len({p.name for p in sources})!=len(sources):
        parser.error('Use distinct review folder names')
    result={p.name:check(p) for p in sources}
    with target.open('x',encoding='utf8',newline='\n') as f:
        json.dump(result,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')
    require(all(v['status']=='pass' for v in result.values()),'Review failed. See '+str(target))
    print('Checked 49 level-three frames per character',len(result),flush=True)


if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    main(sys.argv[sys.argv.index('--')+1:])
