"""In Blender background, inject errors in memory and discard them on reopening."""
from pathlib import Path
import sys
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from quality import digest, require
import blink_review


def probe(src):
    original=digest(src)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    initial=scene.frame_current,scene.frame_subframe
    baseline=blink_review.measure(scene)
    require(baseline['status']=='pass','Bad unmodified sample')
    for target,axis,shift in [('SM_Eye.L',1,.25),('SM_Iris.R',1,-.24),
                              ('SM_White.R',2,.04),('SM_Pupil.L',2,.025)]:
        obj=scene.objects[target]
        key=obj.data.shape_keys.key_blocks['Blink']
        prior=[p.co.copy() for p in key.data]
        try:
            centre=sum(x.x for x in prior)/len(prior)
            for p in key.data:
                if axis==1 or p.co.x>centre:
                    p.co[axis]+=shift
            obj.data.update()
            result=blink_review.measure(scene)
            require(result['status']=='fail' and any(target in s for s in result['blockers']),
                    'Corrupt eye accepted '+target)
            print('Blocked',src.parent.name,target,flush=True)
        finally:
            for p,pos in zip(key.data,prior):
                p.co=pos
            obj.data.update()
    require((scene.frame_current,scene.frame_subframe)==initial,'The inspection moved the animation')
    require(blink_review.measure(scene)==baseline and digest(src)==original,'Failed to restore test data')


if __name__=='__main__':
    require(bpy.app.background and '--disable-autoexec' in sys.argv and '--factory-startup' in sys.argv,
            'Use an isolated Blender worker')
    for arg in sys.argv[sys.argv.index('--')+1:]:
        probe(Path(arg).resolve())
