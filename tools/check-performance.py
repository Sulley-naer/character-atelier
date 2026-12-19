"""Read-only integration stress test on constructed Atelier white-model folders.

Run with Blender factory startup, auto-execution disabled. No materials, geometry,
animation or review decisions are persisted. Only a new JSON report is written.
"""
import argparse
import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import construction_review as cr
import performance
import quality
import sculpt_review
import stage_checks


def probe(src,gain,full):
    blend=src/'character.blend'
    digest=quality.digest(blend)
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    body=scene.objects['SM_Body']
    card=json.loads(scene['design'])
    quality.require(scene.get('atelier_clay') and sculpt_review.valid_stack(body),'Use a white high sculpt')
    parts=[o for o in scene.objects if o.get('atelier_role')]
    levels=[o for o in parts if o!=body]
    unit=card['height_cm']*.01/card['heads']
    controls=performance.channels(scene,body.find_armature(),unit)
    targets={}
    performance.expressions(scene,card,controls,unit,targets)
    performance.secondary(scene,controls,unit,targets,gain)
    result=stage_checks.displacements(scene,dict(curves=controls,targets=targets))
    frames=list(range(1,50)) if full else sorted({1,8,19,23,24,40,49,*[k['frame'] for k in result.values()]})
    errors=[]
    high=[]
    for frame in frames:
        scene.frame_set(frame)
        row=cr.surface_sample(parts)
        if row['hits'] or not cr.seams_ok(row['armholes']) or not row['pairs']:
            errors.append([frame,1,row])
        if frame in (8,19,23,40):
            hi=sculpt_review.contacts(body,levels)
            high.append(frame)
            if hi['hits'] or not hi['self_checked'] or hi['pairs']!=len(levels):
                errors.append([frame,3,hi])
    quality.require(quality.digest(blend)==digest,'Master changed')
    return dict(status='fail' if errors else 'pass',frames=frames,high=high,errors=errors,
                channels=result,hair=card['hair'],outfit=card['outfit'],sha256=digest)


def main(argv):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folders',type=Path,nargs='+')
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--gain',type=float,default=1.)
    ap.add_argument('--full',action='store_true')
    args=ap.parse_args(argv)
    if not bpy.app.background or '--disable-autoexec' not in sys.argv or '--factory-startup' not in sys.argv:
        ap.error('Isolated Blender worker required')
    if not .1<=args.gain<=1 or args.out.exists() or args.out.suffix.lower()!='.json':
        ap.error('Use a gain in [0.1,1] and an unused JSON file')
    cases={}
    for p in args.folders:
        quality.require(p.name not in cases,'Duplicate folder name')
        try:
            row=probe(p,args.gain,args.full)
        except Exception as error:
            row=dict(status='fail',exception=repr(error))
        cases[p.name]=row
        print(p.name,row['status'],row.get('exception',''),str(row.get('errors',[]))[:240],flush=True)
    quality.write(args.out,dict(cases=cases,gain=args.gain))
    quality.require(all(row['status']=='pass' for row in cases.values()),'Review failed cases')


if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:])
