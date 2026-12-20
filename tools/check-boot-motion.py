"""Inspect the four footwear slider ranges at every reachable degree."""
from pathlib import Path
import sys
import bpy

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from quality import digest,read,require,write
import boot_review as br


def check(folder):
    src=folder/'character.blend'
    before=digest(src)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    card=read(folder/'design.json')
    baseline=read(folder/'clay.json')['boot_form']
    require(br.valid(baseline,card),'Invalid baseline')
    objects=br.parts(scene)
    scene.frame_set(26,subframe=.5)
    arm=objects['SM_Sole.L'].find_armature()
    def capture():
        return (scene.frame_current,scene.frame_subframe,[p.matrix_basis.copy() for p in arm.pose.bones])
    saved=capture()
    result={}
    failures=[]
    def test(key,value):
        if not value:
            failures.append([mode,deg,key])
    def coords():
        deps=bpy.context.evaluated_depsgraph_get()
        return {k:br.grid(o,deps,(-1,)) for k,o in objects.items()}
    with br.turns(scene,objects) as apply:
        apply('rest')
        origin=coords()
        for mode,limit in [('left',27),('right',27),('rise',22),('bend',78)]:
            result[mode]={}
            last=0.
            for deg in range(1,limit+1):
                apply(mode,deg/limit)
                points=coords()
                deps=bpy.context.evaluated_depsgraph_get()
                row=br.assembly(scene,objects,deps,points)
                for side in 'LR':
                    row[side]=br.support(side,points,origin)
                    test('support '+side,abs(row[side]['low_mm'])<.005)
                    if mode!='rise':
                        test('heel '+side,abs(row[side]['heel_mm'])<.005)
                test('contact',not any(row[k] for k in ('self_hits','crossings','skin_hits','cloth_hits')))
                test('joins',all(5<=v<=110 for v in row['joins'].values()))
                test('seams',.015<=row['min_gap_mm']<=row['max_gap_mm']<=2.6 and
                     row['welt_probes']==2*br.RIM and row['welt_mm']==0 and 1.1<=row['lining_mm']<=4.4)
                if mode in ('left','right'):
                    side=mode[0].upper()
                    test('inactive',row['R' if side=='L' else 'L']['peak_mm']<.005)
                    value=row[side]['toe_mm']
                elif mode=='rise':
                    value=min(row[s]['heel_mm'] for s in 'LR')
                else:
                    value=min(row[s]['peak_mm'] for s in 'LR')
                test('response',value>last)
                last=value
                result[mode][str(deg)]=row
            test('endpoint',row==baseline['poses'][mode])
            apply('return')
            at_rest=coords()
            for s in 'LR':
                test('return '+s,br.support(s,at_rest,origin)['peak_mm']<.005)
            print(folder.name,mode,limit,'errors',failures[-5:],flush=True)
    require(saved==capture() and digest(src)==before,'Modified input')
    return dict(source=before,poses=result,errors=failures)


if __name__=='__main__':
    require(bpy.app.background and {'--factory-startup','--disable-autoexec'}<=set(sys.argv),
            'Use an isolated worker')
    out,*folders=[Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:]]
    require(folders and len({p.name for p in folders})==len(folders) and not out.exists()
            and not out.is_relative_to(root) and not any(out.is_relative_to(p) for p in folders),
            'Use distinct review folders and a new external report')
    results={f.name:check(f) for f in folders}
    write(out,results)
    require(all(not row['errors'] for row in results.values()),'Intermediate boot motion failed')
