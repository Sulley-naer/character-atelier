"""Reimport the neutral GLB and exercise even targets not used by the greeting.

Usage in an isolated Blender worker: -- OUT.json CLAY_FOLDER [CLAY_FOLDER ...]
"""
from pathlib import Path
import sys
import bpy
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import gaze,gaze_review
from quality import digest,require,write
from surfaces import meshes,sample,distance,POSITION_EPS


def exercise(imported):
    scene=bpy.context.scene
    objects=meshes()
    eye={k:objects[k] for k in sorted(gaze.LAYERS)}
    rig=objects['SM_Face'].find_armature()
    first=round(bpy.data.actions[0].frame_range[0]) if imported else 1
    scene.frame_set(first)
    if imported:
        for obj in eye.values():
            obj.data.shape_keys.animation_data_clear()
    def pose(left,right):
        for side,(x,z) in zip('LR',(left,right)):
            if imported:
                weights=gaze.weights(x,z)
                for name,obj in eye.items():
                    if name.endswith(side):
                        for key,value in weights.items():
                            obj.data.shape_keys.key_blocks[key].value=value
            else:
                rig['GazeX.'+side]=float(x)
                rig['GazeZ.'+side]=float(z)
        rig.update_tag()
        bpy.context.view_layer.update()
        return sample(eye,first)
    center=(0.,0.)
    rows={'rest':pose(center,center)}
    for k,(side,x,z) in gaze_review.TRIMS.items():
        rows[k]=pose((x,z),center) if side=='L' else pose(center,(x,z))
    for name,xy in [('high',(.79,.65)),('low',(-.56,-.68)),('cross',(.32,-.5))]:
        rows[name]=pose(xy,xy)
    rows['return']=pose(center,center)
    require(max(distance(p,rows['rest'][k]) for k,p in rows['return'].items())<=POSITION_EPS,
            'Gaze did not reset')
    broken=None
    if imported:
        pose((0.,1.),center)
        key=eye['SM_Pupil.L'].data.shape_keys.key_blocks['LookUp']
        key.value=0.
        bpy.context.view_layer.update()
        broken=sample({'SM_Pupil.L':eye['SM_Pupil.L']},first)['SM_Pupil.L']
    return rows,broken


def check(folder):
    src,glb=folder/'character.blend',folder/'character.glb'
    before=digest(src),digest(glb)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    native,_=exercise(False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    require(bpy.ops.import_scene.gltf(filepath=str(glb))=={'FINISHED'},'Cannot load GLB')
    exchange,broken=exercise(True)
    error={f:max(distance(v,exchange[f][name]) for name,v in row.items()) for f,row in native.items()}
    control=distance(native['L/LookUp']['SM_Pupil.L'],broken)
    print(folder.name,len(error),'poses',max(error.values()),'missing target',control,flush=True)
    require(max(error.values())<=POSITION_EPS and control>.001,'Manual sight line mismatch or ineffective control')
    require(before==(digest(src),digest(glb)),'Source changed')
    return dict(blend_sha256=before[0],glb_sha256=before[1],error_m=error,
                threshold_m=POSITION_EPS,muted_error_m=control,explicit_glb_weights=True)


if __name__=='__main__':
    require(bpy.app.background and {'--factory-startup','--disable-autoexec'}<=set(sys.argv),
            'Use a factory-startup worker')
    out,*folders=[Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:]]
    require(folders and len(set(p.name for p in folders))==len(folders)
            and not out.exists() and not out.is_relative_to(root),'Provide a new external output and distinct folders')
    write(out,{p.name:check(p) for p in folders})
