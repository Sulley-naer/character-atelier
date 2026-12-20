"""Exercise palm and drape limits on the existing garment stress fixtures."""
from pathlib import Path
import sys,runpy
import bpy
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import design,quality,hand_review,lower_review
fixture=runpy.run_path(str(root/'tools/check-lower.py'))


def cases():
    for i,(name,base) in enumerate((k,v) for k,v in fixture['cases']() if k.startswith('skirt-')):
        a,b,c,d=[i>>j&1 for j in range(4)]
        def extreme(limits,indices):
            return {key:limits[key][j] for key,j in zip(limits,indices)}
        yield name,design.validate(dict(base,
            palm_form=extreme(design.PALM_FORM,(a^b,b^c,d)),
            hand_form=extreme(design.HAND_FORM,(a,b,c,d,a^d)),
            drape_form=extreme(design.DRAPE_FORM,(b,c,d))))


def run():
    if not bpy.app.background or not {'--factory-startup','--disable-autoexec'}<=set(sys.argv):
        raise ValueError('Use a factory-startup worker')
    dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    if dest.exists() or dest.is_relative_to(root):
        raise ValueError('Use a new external file')
    results={}
    failures=[]
    scene=bpy.context.scene
    for name,card in cases():
        fixture['build'](card)
        scene.frame_set(1)
        hand=hand_review.check(scene,card)
        scene.frame_set(17,subframe=.25)
        skirt=lower_review.check(scene,card)
        quality.require(scene.frame_current==17 and scene.frame_subframe==.25,'Changed pose')
        results[name]=dict(card=card,hand=hand,skirt=skirt)
        if not hand_review.valid(hand) or not lower_review.valid(skirt,card):
            failures.append(name)
        print(name,hand['blockers'][:4],skirt['blockers'][:4],flush=True)
    quality.write(dest,results)
    quality.require(len(results)==16 and not failures,'Review cases '+str(failures))


if __name__=='__main__':
    run()
