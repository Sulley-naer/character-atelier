"""Inject isolated hand faults into temporary Blender data, leaving the file untouched."""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import hand_review
import quality


def check(folder):
    model=folder/'character.blend'
    before=quality.digest(model)
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    body=scene.objects['SM_Body']
    rig=body.find_armature()
    action=rig.animation_data.action
    card=json.loads(scene['design'])
    def signature():
        return (scene.frame_current,len(scene.objects),len(bpy.data.meshes),len(rig.data.bones),
                tuple(tuple(p.matrix_basis[i][j] for i in range(4) for j in range(4))
                      for p in rig.pose.bones),body.modifiers[0].levels)
    scene.frame_set(1)
    initial=signature()
    def measurement():
        bpy.context.view_layer.update()
        return hand_review.check(scene,card)
    original=measurement()
    quality.require(hand_review.valid(original),str(original.get('blockers')))
    if (folder/'clay.json').exists():
        quality.require(original==quality.read(folder/'clay.json')['hand_form'],'Drift on reopen')
    detected={}
    def fault(key):
        result=measurement()
        quality.require(not hand_review.valid(result) and result['blockers'],'Missed '+key)
        detected[key]=result['blockers']
        print(key,result['blockers'][:2],flush=True)
    bone=rig.data.bones['little_03.R']
    bone.use_deform=False
    fault('disabled')
    bone.use_deform=True
    mod=body.modifiers[0]
    mod.levels=2
    fault('subdivision')
    mod.levels=1
    def change(key,digit,side,edit):
        source=body.data
        temp=source.copy()
        try:
            body.data=temp
            groups={body.vertex_groups[f'{digit}_{i:02}.{side}'].index for i in (1,2,3)}
            ids=[v.index for v in temp.vertices if any(g.group in groups for g in v.groups)]
            edit(ids,temp)
            temp.update()
            fault(key)
        finally:
            body.data=source
            bpy.data.meshes.remove(temp)
    def blunt(ids,mesh):
        centre=sum((mesh.vertices[i].co for i in ids[-14:]),Vector())/14
        for i in ids[-14:]:
            v=mesh.vertices[i]
            v.co=centre+5.*(v.co-centre)
    def off_axis(ids,mesh):
        for i in ids[4*14:5*14]:
            mesh.vertices[i].co.z+=.007
    def reverse(ids,mesh):
        for i,j in zip(ids[-28:-14],ids[-14:]):
            a,b=mesh.vertices[i],mesh.vertices[j]
            a.co,b.co=b.co.copy(),a.co.copy()
    def unbound(ids,mesh):
        body.vertex_groups['middle_03.R'].remove(ids[-3:])
    def stuck(ids,mesh):
        old=body.vertex_groups['index_03.L']
        old.remove(ids)
        body.vertex_groups['index_02.L'].add(ids[-42:],1.,'REPLACE')
    change('unbound','middle','R',unbound)
    change('stuck','index','L',stuck)
    change('blunt','ring','R',blunt)
    change('folded','thumb','L',reverse)
    change('shifted','index','R',off_axis)
    # Rebuild a smooth body with no sculpt so all ten nails disappear.
    from highform import add_levels,coords
    source=body.data
    temp=bpy.data.meshes.new('Hand test without sculpt')
    try:
        temp.from_pydata(coords(source).tolist(),[e.vertices[:] for e in source.edges],
                         [p.vertices[:] for p in source.polygons])
        temp.update()
        group_names=[group.name for group in body.vertex_groups]
        body.data=temp
        for name in group_names:
            body.vertex_groups.new(name=name)
        for v in source.vertices:
            for w in v.groups:
                body.vertex_groups[w.group].add([v.index],w.weight,'REPLACE')
        body.modifiers.remove(mod)
        replacement=add_levels(body)
        replacement.levels=1
        fault('smooth')
        quality.require(sum('甲床' in s for s in detected['smooth'])==10,
                        'Smooth reference must fail all ten nail probes')
    finally:
        body.data=source
        bpy.data.meshes.remove(temp)
    quality.require(rig.animation_data.action==action and signature()==initial
                    and before==quality.digest(model),'Original pose or file changed')
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False,use_scripts=False)
    quality.require(hand_review.check(bpy.context.scene,card)==original,'Non-repeatable hand measurement')
    return dict(source=before,faults=detected)


if __name__=='__main__':
    if not bpy.app.background or not {'--factory-startup','--disable-autoexec'}<=set(sys.argv):
        raise RuntimeError('Use an isolated Blender worker')
    args=[Path(v).resolve() for v in sys.argv[sys.argv.index('--')+1:]]
    dest=args.pop(0)
    quality.require(args and not dest.exists() and not any(dest.is_relative_to(p) for p in args),
                    'Use a fresh external path, then the white model folders')
    quality.write(dest,{p.name:check(p) for p in args})
