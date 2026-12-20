"""Test all footwear limits on short and tall uppers and inspect both example designs."""
from itertools import product
from pathlib import Path
import runpy
import sys

import bpy
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import boot_review,design,quality
lower=runpy.run_path(str(root/'tools/check-lower.py'))


def cases():
    for name in ('kohaku','itsuki'):
        yield name,design.validate(quality.read(root/'references'/(name+'-170.json')))
    for i,(k,c) in enumerate(list(lower['cases']())[2:]):
        corner=list(product((0,1),repeat=4))[i%16]
        c['boot_form']={key:values[n] for (key,values),n in zip(design.BOOT_FORM.items(),corner)}
        yield k,c


def run(dest):
    results={}
    scene=bpy.context.scene
    for label,card in cases():
        lower['build'](card)
        scene.frame_set(17,subframe=.25)
        rig=scene.objects['SM_Body'].find_armature()
        bones=[b for b in rig.pose.bones]
        before=[p.matrix_basis.copy() for p in bones]
        data=boot_review.check(scene,card)
        quality.require(scene.frame_current==17 and scene.frame_subframe==.25
                        and all(p.matrix_basis==m for p,m in zip(bones,before)),
                        'Boot evaluation changed a bone or the frame')
        results[label]=dict(card=card,review=data)
        print(label,data['status'],data['blockers'][:4],flush=True)
    quality.write(dest,results)
    quality.require(len(results)==34 and all(boot_review.valid(row['review'],row['card'])
                    for row in results.values()),'Boot evaluation failed')


if __name__=='__main__':
    quality.require(bpy.app.background and {'--factory-startup','--disable-autoexec'}<=set(sys.argv),
                    'Use a factory worker')
    dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    quality.require(not dest.exists() and not dest.is_relative_to(root),'Use a new external file')
    run(dest)
