"""One static part per isolated Blender worker. Never round-trip a character through Sculta."""
import hashlib
import json
import math

import bpy
import mesh_review
import quality as q
from sculta_adapter import SCHEMA,mesh,need,verify_part


def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,allow_nan=False).encode()).hexdigest()


def inventory(snapshot,name):
    data=snapshot()
    for ob in bpy.context.scene.objects:
        data['objects'][ob.name]['world']=[round(v,6) for row in ob.matrix_world for v in row]
    target=data['objects'].pop(name,None)
    return fingerprint(data),fingerprint(target)


def check_target(obj,signature):
    need(obj and obj.type=='MESH' and not obj.library and not obj.override_library
         and not obj.data.library and obj.data.users==1 and not obj.data.shape_keys
         and not obj.data.uv_layers and not obj.material_slots and not obj.constraints
         and not obj.animation_data and not obj.data.animation_data
         and obj.get('atelier_sculta')==SCHEMA and obj.get('atelier_sculta_signature')==signature,
         '只可替换未再加工、由本流程生成且独占网格的白模配件')
    rig=obj.find_armature()
    bone=obj.get('atelier_sculta_bone','')
    need(obj.parent==rig and len(obj.modifiers)==len(obj.vertex_groups)==int(bool(rig)) and
         (not rig or (obj.modifiers[0].type=='ARMATURE' and obj.modifiers[0].object==rig
                      and obj.vertex_groups[0].name==bone and bone in rig.data.bones
                      and rig.data.bones[bone].use_deform)),'配件绑定已变更')
    audit=mesh_review.audit([obj],bool(rig))
    need(audit['status']=='pass' and not audit['totals']['boundary'],'配件存在开放边、错误权重或网格问题')
    return (rig.name if rig else None),bone


def run(cfg,root,src,snapshot,save):
    scene=bpy.context.scene
    need(abs(scene.unit_settings.scale_length-1)<1e-7,'仅支持 Blender 一单位一米的基准')
    scene.frame_set(cfg['frame'])
    bpy.context.view_layer.update()
    part=root/'sculta'
    record=verify_part(part,cfg['plan_hash'])
    name=record['object']
    obj=scene.objects.get(name)
    before,old=inventory(snapshot,name)
    candidate=root/'character.blend'
    if cfg['op']=='sculta-fit':
        need(q.digest(src)==cfg['source_hash'],'源文件已改变')
        if cfg['kind']=='restore':
            need(name not in bpy.data.objects,'同名物件已存在')
            rig=scene.objects.get(cfg['rig']) if cfg['rig'] else None
            bone=cfg['bone']
            if cfg['rig'] or any(o.type=='ARMATURE' for o in scene.objects):
                need(rig and rig.type=='ARMATURE' and bone in rig.data.bones
                     and rig.data.bones[bone].use_deform,'已有骨架时必须明确 --rig 与真实可变形的 --bone')
        else:
            _,bone=check_target(obj,old)
            need(obj.get('atelier_sculta_part')!=record['evidence']['part.glb'],'纠偏不能复用相同的配件')
        positions,faces=mesh(part/'part.glb',record['size_mm'])
        data=bpy.data.meshes.new(name)
        data.from_pydata(positions,[],faces)
        data.update()
        if cfg['kind']=='restore':
            obj=bpy.data.objects.new(name,data)
            scene.collection.objects.link(obj)
            obj.location=cfg['position']
            obj.rotation_euler=[math.radians(v) for v in cfg['rotation']]
            if rig:
                obj.parent=rig
                obj.matrix_parent_inverse=rig.matrix_world.inverted()
                obj.modifiers.new('Rigid binding','ARMATURE').object=rig
        else:
            obj.data=data
        if bone:
            # Blender stores deform groups on mesh data. Assigning a fresh mesh
            # can drop the old group, even when the armature modifier survives.
            group=obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone)
            group.add(list(range(len(positions))),1.0,'REPLACE')
        obj['atelier_sculta']=SCHEMA
        obj['atelier_sculta_bone']=bone or ''
        obj['atelier_sculta_recipe']=(part/'recipe.json').read_text('utf8')
        obj['atelier_sculta_part']=record['evidence']['part.glb']
        bpy.context.view_layer.update()
        protected,signature=inventory(snapshot,name)
        need(protected==before and obj.name==name,'非目标数据发生变化或配件改名')
        obj['atelier_sculta_signature']=signature
        check_target(obj,signature)
        save('character.blend')
    else:
        protected,signature=before,old
    rig_name,bone_name=check_target(obj,signature)
    need(obj.get('atelier_sculta_part')==record['evidence']['part.glb'] and
         obj.get('atelier_sculta_recipe')==(part/'recipe.json').read_text('utf8'),'配件来源不匹配')
    result=dict(schema=SCHEMA,object=name,kind=cfg['kind'],rig=rig_name,bone=bone_name,
                source_sha256=cfg['source_hash'],candidate_sha256=q.digest(candidate),
                plan_sha256=cfg['plan_hash'],part_sha256=record['evidence']['part.glb'],
                protected_sha256=protected,target_sha256=signature,
                origin_m=[round(x,7) for x in obj.matrix_world.translation])
    if cfg['op']=='sculta-reopen':
        need(result==q.read(root/'sculta-fit.json'),'保存重开后配件、骨架或其他受保护数据已改变')
    return result
