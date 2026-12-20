"""Break intentionally selected lower garment features in disposable workers."""
import sys
from pathlib import Path
import bpy

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import quality
import lower_review
import knee_exchange


def verify(folder):
    path=folder/'character.blend'
    before=quality.digest(path)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    card=quality.read(folder/'design.json')
    scene.frame_set(17,subframe=.25)
    arm=scene.objects['SM_Body'].find_armature()
    def snapshot():
        return (scene.frame_current,scene.frame_subframe,arm.animation_data.action.name,
                [tuple(p.rotation_quaternion) for p in arm.pose.bones])
    saved=snapshot()
    def sample():
        bpy.context.view_layer.update()
        result=lower_review.check(scene,card)
        quality.require(snapshot()==saved,'Changed rig during review')
        return result
    baseline=quality.read(folder/'clay.json')['lower_form']
    quality.require(sample()==baseline and lower_review.valid(baseline,card),'Invalid input review')
    faults={}
    def expect(name,reason):
        info=sample()
        quality.require(not lower_review.valid(info) and any(reason in b for b in info['blockers']),
                        'Undetected '+name+str(info.get('blockers')))
        faults[name]=info['blockers'][:5]
        print(folder.name,name,info['blockers'][:2],flush=True)
    skirt=scene.objects.get('SM_Skirt')
    lower=skirt or scene.objects['SM_Trousers']
    try:
        lower['atelier_layers']=1
        expect('unlined','内衬')
    finally:
        lower['atelier_layers']=2
    try:
        lower.hide_render=True
        expect('hidden','分件')
    finally:
        lower.hide_render=False
    if skirt:
        band=scene.objects['SM_HemBinding1']
        lining=scene.objects['SM_Underhem']
        def move(name,obj,i,v,reason):
            point=obj.data.vertices[i]
            old=point.co.copy()
            try:
                point.co=v
                obj.data.update()
                expect(name,reason)
            finally:
                point.co=old
                obj.data.update()
        move('collapsed',band,1,band.data.vertices[0].co.copy(),'厚度')
        vertex=band.data.vertices[1].co.copy()
        vertex.y+=.002
        move('buried',band,1,vertex,'裙边')
        vertex.y-=.012
        move('detached',band,1,vertex,'裙边')
        vertex=lining.data.vertices[0].co.copy()
        vertex.y-=.034
        move('overlap',lining,0,vertex,'穿插')
    else:
        keys=lower.data.shape_keys
        for side in 'LR':
            key=keys.key_blocks['KneeFlex.'+side]
            try:
                key.mute=True
                expect('muted-'+side,'补形')
            finally:
                key.mute=False
        driver=keys.animation_data.drivers[0].driver
        old=driver.expression
        try:
            driver.expression='0.0'
            expect('stuck','不同步')
        finally:
            driver.expression=old
        block=keys.key_blocks['KneeFlex.L']
        point=block.data[40*48+4]
        old=point.co.copy()
        try:
            point.co.y-=.00002
            lower.data.update()
            info=sample()
            quality.require(not knee_exchange.matches(folder/'character.glb',info['shapes']),
                            'Undetected edited corrective')
            faults['changed_delta']='Binary mismatch'
            print(folder.name,'changed_delta',flush=True)
        finally:
            point.co=old
            lower.data.update()
    quality.require(sample()==baseline and before==quality.digest(path),'Unrestored inputs')
    return dict(source=before,faults=faults)


if __name__=='__main__':
    if not bpy.app.background or not {'--factory-startup','--disable-autoexec'}<=set(sys.argv):
        raise RuntimeError('Use an isolated worker')
    output,*folders=[Path(v).resolve() for v in sys.argv[sys.argv.index('--')+1:]]
    quality.require(folders and not output.exists() and not output.is_relative_to(root),
                    'Use a new output file outside the repository')
    quality.write(output,{f.name:verify(f) for f in folders})
