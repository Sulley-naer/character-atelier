"""Corrupt the in-memory copy only. A failing baseline is not a successful test."""
import json,sys
from pathlib import Path

import bpy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import blink_review,quality


def exercise(source,out):
    initial=quality.digest(source)
    results={}
    changes=[
        ('clean','','',0.,0),
        ('horizontal','Pupil.L','SlideEarly',.006,0),
        ('vertical','Pupil.R','SlideLate',.002,2),
        ('squash','Iris.R','SlideEarly',0.,2),
        ('glint','Glint.L','Blink',-.012,1),
        ('fleck','Fleck1.R','Blink',-.011,1),
        ('order','Pupil.L','SlideEarly',.002,1),
        ('freeze','Star.L','SlideLate',0.,1),
        ('lid_gap','UpperRim.R','Blink',.004,2),
        ('lid_depth','LowerRim.L','Blink',.006,1),
        ('white_open','White.L','Blink',-.003,2),
        ('iris_muted','Iris.L','Blink',0.,1),
        ('corner','LowerRim.L','Blink',.004,0)]
    for fault,part,kind,delta,axis in changes:
        bpy.ops.wm.open_mainfile(filepath=str(source),use_scripts=False,load_ui=False)
        scene=bpy.context.scene
        c=json.loads(scene['design'])
        unit=.01*c['height_cm']/c['heads']
        if part:
            obj=scene.objects['SM_'+part]
            key=obj.data.shape_keys.key_blocks[kind]
            if fault in ('freeze','iris_muted'):
                key.mute=True
            elif fault=='squash':
                mid=sum(p.co.z for p in key.data)/len(key.data)
                for p in key.data:
                    p.co.z=mid+.45*(p.co.z-mid)
            else:
                for i,p in enumerate(key.data):
                    if fault!='corner' or i==0:
                        p.co[axis]+=delta*unit
        scene.frame_set(12,subframe=.75)
        try:
            errors=blink_review.measure(scene)['blockers']
        except ValueError as e:
            if fault!='iris_muted' or 'Missing eye grid or Blink key SM_Iris.L' not in str(e):
                raise
            errors=[str(e)]
        assert scene.frame_current==12 and scene.frame_subframe==.75
        assert (fault=='clean')==(not errors),(fault,errors[:3])
        results[fault]=errors[:3]
        print(fault,'ok',flush=True)
    assert quality.digest(source)==initial
    quality.write(out,dict(source=initial,results=results))


if __name__=='__main__':
    exercise(*map(Path,sys.argv[sys.argv.index('--')+1:]))
