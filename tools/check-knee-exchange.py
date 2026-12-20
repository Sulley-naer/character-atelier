"""Read-only FK sweep on a Blender master and its imported GLB.
The exchange side receives explicit morph weights. It has no live drivers.
"""
import sys
from pathlib import Path
from math import radians,sin
import bpy

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from lower_review import bend,grid
from surfaces import meshes,distance,POSITION_EPS
from quality import digest,require,write


def sample(imported):
    scene=bpy.context.scene
    objects=meshes()
    obj=objects['SM_Trousers']
    rig=obj.find_armature()
    keys=obj.data.shape_keys
    require(len(rig.data.bones)==52 and set(keys.key_blocks.keys()[1:])=={'KneeFlex.L','KneeFlex.R'},
            'Missing armature or knee shapes')
    start=round(bpy.data.actions[0].frame_range[0]) if imported else 1
    scene.frame_set(start)
    if imported:
        keys.animation_data_clear()
    rows={}
    control=None
    for l,r in [(0,0),(13,0),(0,26),(39,39),(52,65),(78,78),(78,0),(0,78),(0,0)]:
        bend(rig,l,r)
        for side,angle in zip('LR',(l,r)):
            key=keys.key_blocks['KneeFlex.'+side]
            expected=(sin(radians(angle*.5))/sin(radians(39)))**2
            if imported:
                key.value=expected
            else:
                require(abs(key.value-expected)<1.e-5,'Driver mismatch')
        bpy.context.view_layer.update()
        xyz=grid(obj,bpy.context.evaluated_depsgraph_get(),(-1,))
        label=f'{l}-{r}'
        if label in rows:
            require(distance(xyz,rows[label])<=POSITION_EPS,'Knees failed to reset')
            label='reset'
        rows[label]=xyz
        if imported and l==r==78:
            for side in 'LR':
                keys.key_blocks['KneeFlex.'+side].value=0.
            bpy.context.view_layer.update()
            control=grid(obj,bpy.context.evaluated_depsgraph_get(),(-1,))
    return rows,control


def check(folder):
    src=folder/'character.blend'
    glb=folder/'character.glb'
    before=[digest(f) for f in [src,glb]]
    bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False,load_ui=False)
    original,_=sample(False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    require(bpy.ops.import_scene.gltf(filepath=str(glb))=={'FINISHED'},'Could not import GLB')
    imported,control=sample(True)
    deltas={k:distance(v,imported[k]) for k,v in original.items()}
    missing=distance(original['78-78'],control)
    print(folder.name,deltas,missing,flush=True)
    require(max(deltas.values())<=POSITION_EPS and missing>.001,'Bent trousers differ or control failed')
    require(before==[digest(f) for f in [src,glb]],'Source files changed')
    return dict(blend_sha256=before[0],glb_sha256=before[1],error_m=deltas,
                threshold_m=POSITION_EPS,muted_error_m=missing,explicit_glb_weights=True)


if __name__=='__main__':
    require(bpy.app.background and {'--factory-startup','--disable-autoexec'}<=set(sys.argv),
            'Use an isolated worker')
    output,*folders=[Path(v).resolve() for v in sys.argv[sys.argv.index('--')+1:]]
    require(folders and len({f.name for f in folders})==len(folders) and not output.exists()
            and not output.is_relative_to(root),'Use distinct inputs and a new external record')
    write(output,{f.name:check(f) for f in folders})
