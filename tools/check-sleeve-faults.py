"""Exercise sleeve faults in disposable Blender memory, preserving the input files."""
from pathlib import Path
import sys
import bpy

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import quality
import sleeve_review


def verify(folder):
    path=folder/'character.blend'
    digest=quality.digest(path)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    baseline=quality.read(folder/'clay.json')['sleeve_form']
    scene.frame_set(17,subframe=.25)
    def sample():
        bpy.context.view_layer.update()
        record=sleeve_review.check(scene)
        quality.require(scene.frame_current==17 and scene.frame_subframe==.25,'Changed pose')
        return record
    quality.require(sample()==baseline and sleeve_review.valid(baseline),'Bad input or drift')
    faults={}
    def expect(name,reason):
        record=sample()
        quality.require(not sleeve_review.valid(record) and
                        any(reason in v for v in record['blockers']),'Undetected '+name)
        faults[name]=record['blockers'][:4]
        print(folder.name,name,record['blockers'][:1],flush=True)
    key=scene.objects['SM_Sleeve.R'].data.shape_keys.key_blocks['SleeveFlex']
    try:
        key.mute=True
        expect('muted','补形')
    finally:
        key.mute=False
    def disturb(name,label,index,src,delta,reason):
        mesh=scene.objects['SM_'+label].data
        vertex=mesh.vertices[index]
        original=vertex.co.copy()
        try:
            if src is not None:
                vertex.co=mesh.vertices[src].co.copy()
            vertex.co.x+=delta
            mesh.update()
            expect(name,reason)
        finally:
            vertex.co=original
            mesh.update()
    disturb('detached_cuff','Cuff.R',1,None,.006,'开缝')
    disturb('open_cap','Sleeve.L',16,None,.003,'开缝')
    disturb('flat_cuff','Cuff.L',361,360,0,'厚度')
    disturb('flat_lining','Sleeve.L',37*72+9,37*72+8,0,'内衬')
    disturb('folded_cloth','Sleeve.L',42*72+16,49*72+20,.001,'穿插')
    quality.require(sample()==baseline and quality.digest(path)==digest,'Input changed')
    return dict(source=digest,faults=faults)


if __name__=='__main__':
    if not bpy.app.background or not {'--factory-startup','--disable-autoexec'}<=set(sys.argv):
        raise RuntimeError('Use a disposable worker')
    output,*folders=[Path(v).resolve() for v in sys.argv[sys.argv.index('--')+1:]]
    quality.require(folders and not output.exists() and not output.is_relative_to(root),
                    'Use a new output file outside the repository')
    quality.write(output,{folder.name:verify(folder) for folder in folders})
