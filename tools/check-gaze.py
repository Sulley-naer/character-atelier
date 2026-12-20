"""Exercise valid and intentionally damaged eye rigs, with no user preferences."""
import sys, json, runpy
from pathlib import Path
import bpy
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import design, gaze, gaze_review, occlusion_review
fixture=runpy.run_path(str(root/'tools/check-face-form.py'))


def extremes(s):
    """Override the clip in this throwaway head only, after the real pass."""
    rig=s.objects['SM_Iris.L'].parent
    poses=[(0,0),*gaze.DIRECTIONS.values(),(.78,.56),(-.6,-.7),(.5,-.5),(-.5,.5)]
    for i,(x,z) in enumerate(poses,1):
        for k,value in [('GazeX',x),('GazeZ',z)]:
            rig[k]=float(value)
            rig.keyframe_insert(data_path='["'+k+'"]',frame=i,group='Gaze')
    rig.update_tag()
    rows=occlusion_review.measure(s,json.loads(s['design']),sight=[str(i) for i in range(1,len(poses)+1)])
    errors=[]
    for when,meshes in rows.items():
        for name in sorted(gaze.LAYERS):
            r=meshes[name]
            if (r['clear']!=451 or r['min_depth']<.00005 or r['layer_gap']<.000015
                or r['blocked']>.00045 or r['leak']>.00045 or r['overlap']<65
                or (name.startswith(('SM_Pupil.','SM_Iris.','SM_Eye.')) and r['visible']<190)):
                errors.append('Direction '+when+' '+name)
    return errors


def cases():
    for j,base in fixture['candidates']():
        raw=design.rebuild_card(base)
        raw['gaze_form']={k:bounds[j%2] for k,bounds in design.GAZE_FORM.items()}
        yield design.validate(raw)
    for tag in ('kohaku','itsuki'):
        yield design.validate(json.loads((root/'references'/(tag+'-180.json')).read_text('utf8')))


def main(path):
    if not bpy.app.background or not all(x in sys.argv for x in ('--factory-startup','--disable-autoexec')):
        raise ValueError('Use an isolated factory-startup worker')
    failures=[]
    with path.open('x',encoding='utf8') as fp:
        for j,card in enumerate(cases()):
            s=fixture['head'](card)
            data=gaze_review.measure(s,card)
            blink=occlusion_review.measure(s,card)
            bad=data['blockers']+blink['blockers']
            if j==0:
                obj=s.objects['SM_Iris.R']
                obj.data.shape_keys.key_blocks['LookRU'].mute=True
                try:
                    gaze_review.measure(s,card)
                except ValueError:
                    pass
                else:
                    raise AssertionError('Muted corrective accepted')
                obj.data.shape_keys.key_blocks['LookRU'].mute=False
                obj=s.objects['SM_Pupil.L']
                # The greeting never uses a straight-up look. The trim
                # inspection must still catch a missing directional target.
                target=obj.data.shape_keys.key_blocks['LookUp']
                original=[v.co.copy() for v in target.data]
                for p,v in zip(target.data,obj.data.vertices):
                    p.co=v.co
                obj.data.update()
                assert gaze_review.measure(s,card)['blockers'],'Inactive control accepted'
                for p,v in zip(target.data,original):
                    p.co=v
                obj.data.update()
                # Keep driver values intact but freeze a single pupil in place.
                obj=s.objects['SM_Pupil.L']
                for k in gaze.KEYS:
                    for p,v in zip(obj.data.shape_keys.key_blocks[k].data,obj.data.vertices):
                        p.co=v.co
                obj.data.update()
                assert gaze_review.measure(s,card)['blockers'],'Frozen pupil accepted'
                s=fixture['head'](card)
            bad.extend(extremes(s))
            if bad:
                failures.append(j)
            print(j,len(bad),bad[:3],flush=True)
            fp.write(json.dumps(dict(index=j,card=card,gaze=data,blink=blink['status'],
                                     errors=bad),ensure_ascii=False)+'\n')
            fp.flush()
    if failures:raise ValueError('Review gaze cases '+str(failures))


if __name__=='__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]))
