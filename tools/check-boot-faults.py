"""Break intentionally selected footwear features in disposable workers."""
import sys
from pathlib import Path
import bpy

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import quality
import boot_review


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
        result=boot_review.check(scene,card)
        quality.require(snapshot()==saved,'Changed rig during review')
        return result
    baseline=quality.read(folder/'clay.json')['boot_form']
    quality.require(sample()==baseline and boot_review.valid(baseline,card),'Invalid input review')
    faults={}
    def expect(name,reason):
        info=sample()
        quality.require(not boot_review.valid(info) and any(reason in b for b in info['blockers']),
                        'Undetected '+name+str(info.get('blockers')))
        faults[name]=info['blockers'][:5]
        print(folder.name,name,info['blockers'][:2],flush=True)
    upper=scene.objects['SM_Shoe.L']
    sole=scene.objects['SM_Sole.R']
    try:
        upper['atelier_layers']=1
        expect('unlined','双层')
    finally:
        upper['atelier_layers']=2
    try:
        upper.hide_render=True
        expect('hidden','不可见')
    finally:
        upper.hide_render=False
    # A single wrong cap slot broke the band in the first colour proof.
    for slot,label in ((-3,'toe_cap'),(-1,'heel_cap')):
        pristine=sole.data
        damaged=pristine.copy()
        try:
            sole.data=damaged
            cap=damaged.polygons[len(damaged.polygons)+slot]
            quality.require(cap.material_index==1,'No end cap on source')
            cap.material_index=0
            damaged.update()
            expect(label,'沿条断开')
        finally:
            sole.data=pristine
            bpy.data.meshes.remove(damaged)
        quality.require(boot_review.welt_ok(sole.data),'Unrestored cap')
    bone=sole.vertex_groups['toe.R']
    try:
        bone.name='wrong.R'
        expect('wrong_bone','足趾权重')
    finally:
        bone.name='toe.R'
    def move(name,obj,axis,dx,reason):
        from mathutils import Matrix,Vector
        offset=Vector((0.,0.,0.))
        offset[axis]=dx
        old=obj.data
        tmp=old.copy()
        try:
            obj.data=tmp
            tmp.transform(Matrix.Translation(offset))
            tmp.update()
            expect(name,reason)
        finally:
            obj.data=old
            bpy.data.meshes.remove(tmp)
    # Translate both perimeters to retain their local matched vertices.
    # A sunk sole still fails world-space support and a rigid sideways
    # shift brings the upper into the shin.
    def shift_pair(name,side,axis,dx,reason):
        from mathutils import Matrix,Vector
        offset=Vector((0.,0.,0.))
        offset[axis]=dx
        saved={}
        try:
            for obj in (scene.objects['SM_Sole.'+side],scene.objects['SM_Shoe.'+side]):
                saved[obj]=obj.data
                obj.data=obj.data.copy()
                obj.data.transform(Matrix.Translation(offset))
                obj.data.update()
            expect(name,reason)
        finally:
            for obj,data in saved.items():
                temp=obj.data
                obj.data=data
                bpy.data.meshes.remove(temp)
    shift_pair('sunk','R',2,-.001,'支撑')
    shift_pair('skin','L',0,-.022,'穿插')
    move('unseated',sole,2,-.000002,'接缝')
    original=upper.data
    tmp=original.copy()
    try:
        upper.data=tmp
        tmp.vertices[122].co.z+=.0000005
        tmp.update()
        expect('pin_hole','接缝')
        tmp.vertices[122].co=original.vertices[122].co
        # Fold only the inside return below the shared seam. The paired
        # boundary itself is still perfect in this case.
        tmp.vertices[123].co.z-=.002
        tmp.update()
        expect('sunk_return','穿插')
    finally:
        upper.data=original
        bpy.data.meshes.remove(tmp)
    move('stud',scene.objects['SM_BootStud.R'],0,-.02,'铆钉')
    move('detached',scene.objects['SM_QuarterLine.L'],0,.008,'贴边')
    original=upper.data
    tmp=original.copy()
    try:
        upper.data=tmp
        tmp.vertices[1].co=tmp.vertices[0].co
        tmp.update()
        expect('zero_lining','靴内衬')
    finally:
        upper.data=original
        bpy.data.meshes.remove(tmp)
    # Keep both vertex groups but suppress the toe response at every station.
    original=sole.data
    tmp=original.copy()
    try:
        sole.data=tmp
        indexes=list(range(len(tmp.vertices)))
        sole.vertex_groups['toe.R'].add(indexes,.0002,'REPLACE')
        sole.vertex_groups['foot.R'].add(indexes,.9998,'REPLACE')
        expect('stuck','接缝')
        # Force both sides of the interface to agree and check that the
        # toe travel check independently detects a frozen forefoot.
        shoe=scene.objects['SM_Shoe.R']
        prev=shoe.data
        try:
            shoe.data=prev.copy()
            ring=list(boot_review.seam('R'))
            shoe.vertex_groups['toe.R'].add(ring,.0002,'REPLACE')
            shoe.vertex_groups['foot.R'].add(ring,.9998,'REPLACE')
            expect('both_stuck','鞋尖')
        finally:
            damaged=shoe.data
            shoe.data=prev
            bpy.data.meshes.remove(damaged)
    finally:
        sole.data=original
        bpy.data.meshes.remove(tmp)
    end=sample()
    if end!=baseline:
        for label,row in baseline['poses'].items():
            actual=end.get('poses',{}).get(label,{})
            print(label,{k:(v,actual.get(k)) for k,v in row.items() if actual.get(k)!=v},flush=True)
    quality.require(end==baseline and before==quality.digest(path),'Unrestored inputs')
    # Exercise a UV / material split on the actual imported mesh. The
    # second copy is seated at rest but moves by 1 micron on the toe lift.
    import surfaces
    import numpy as np
    glb=path.with_suffix('.glb')
    cache=quality.digest(glb)
    source=boot_review.samples(scene,surfaces.meshes(),scene.frame_start)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    quality.require(bpy.ops.import_scene.gltf(filepath=str(glb))=={'FINISHED'},'Import failed')
    first=round(bpy.data.actions[0].frame_range[0])
    other=boot_review.samples(bpy.context.scene,surfaces.meshes(),first)
    ok=boot_review.compare(source,other,surfaces.distance)
    quality.require(boot_review.exchange_ok({'surfaces':{'boots':ok}}),'Original seam did not pass')
    key='SM_Sole.L'
    spot=boot_review.seam('L')[2]
    idx=np.argmin(np.linalg.norm(other['rest'][key]-source['rest'][key][spot],axis=1))
    for label,points in other.items():
        twin=points[key][idx].copy()
        if label=='left':
            twin[2]+=.000001
        points[key]=np.vstack([points[key],twin])
    changed=boot_review.compare(source,other,surfaces.distance)
    gaps=changed['seam_error_m']
    quality.require(not boot_review.exchange_ok({'surfaces':{'boots':changed}})
                    and .0000009<gaps['left']<.0000011 and sum(x>1e-7 for x in gaps.values())==1,
                    'Missed drift in a split UV copy')
    quality.require(quality.digest(path)==before and quality.digest(glb)==cache,'Inputs changed')
    faults['split_uv']=['Only the split copy moved at left toe lift',gaps['left']]
    return dict(source=before,glb=cache,faults=faults)


if __name__=='__main__':
    if not bpy.app.background or not {'--factory-startup','--disable-autoexec'}<=set(sys.argv):
        raise RuntimeError('Use an isolated worker')
    output,*folders=[Path(v).resolve() for v in sys.argv[sys.argv.index('--')+1:]]
    quality.require(folders and not output.exists() and not output.is_relative_to(root),
                    'Use a new output file outside the repository')
    quality.write(output,{f.name:verify(f) for f in folders})
