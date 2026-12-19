"""Group compatible rigid and weighted pieces in an isolated copy, leaving morphs separate."""
from collections import defaultdict
import bpy as b
from mathutils import Matrix


def merge():
    scene=b.context.scene
    scene.frame_set(1)
    rigs=[o for o in scene.objects if o.type=='ARMATURE']
    if len(rigs)!=1 or not scene.get('design'):
        raise ValueError('Use a single Atelier character')
    rig=rigs[0]
    if b.data.libraries or any(i.source in {'FILE','TILED','MOVIE','SEQUENCE'} and not i.packed_file for i in b.data.images):
        raise ValueError('Use a packed local copy')
    groups=defaultdict(list)
    separate={}
    b.ops.object.select_all(action='DESELECT')
    for obj in list(scene.objects):
        if obj.type!='MESH' or any(c.name.startswith('90 ') for c in obj.users_collection):
            continue
        base_suit=(obj.get('atelier_role')=='body' and obj.name=='SM_Body'
                   and len(obj.material_slots)==2 and all(slot.material for slot in obj.material_slots))
        from sculpt_review import valid_stack
        sculpt=bool(base_suit and valid_stack(obj))
        if (obj.find_armature()!=rig or not obj.visible_get() or obj.hide_render or
            len(obj.users_collection)!=1 or (len(obj.material_slots)!=1 and not base_suit) or obj.matrix_world!=Matrix.Identity(4)
            or obj.animation_data or obj.constraints or obj.data.users!=1 or obj.parent!=rig
            or (not sculpt and [m.type for m in obj.modifiers] not in
                (['ARMATURE'],['ARMATURE','SUBSURF'],['SUBSURF','ARMATURE']))):
            raise ValueError('Unsupported piece or hidden collection: '+obj.name)
        if obj.name.startswith('SM_Packed_'):
            raise ValueError('Already compacted')
        skin=next(m for m in obj.modifiers if m.type=='ARMATURE')
        if (skin.object!=rig or not skin.use_vertex_groups or skin.vertex_group or skin.use_deform_preserve_volume
            or skin.use_bone_envelopes or not skin.show_viewport or not skin.show_render):
            raise ValueError('Unsupported armature settings: '+obj.name)
        if sculpt:
            separate[obj.name]=[obj.name]
            continue
        if len(obj.modifiers)>1:
            mod=next(m for m in obj.modifiers if m.type=='SUBSURF')
            if (not mod.show_viewport or not mod.show_render or mod.levels!=mod.render_levels
                or mod.subdivision_type!='CATMULL_CLARK' or obj.data.shape_keys):
                raise ValueError('Unsupported subdivision settings: '+obj.name)
            b.context.view_layer.objects.active=obj
            if ((obj.modifiers[0]!=mod and b.ops.object.modifier_move_to_index(modifier=mod.name,index=0)!={'FINISHED'})
                or b.ops.object.modifier_apply(modifier=mod.name)!={'FINISHED'}):
                raise ValueError('Unable to apply subdivision: '+obj.name)
        mat=obj.material_slots[0].material
        if not mat:
            raise ValueError('Missing material')
        if obj.data.shape_keys or base_suit:
            separate[obj.name]=[obj.name]
            continue
        # Resolve material overrides on the disposable copy.
        obj.material_slots[0].link='DATA'
        obj.data.materials[0]=mat
        groups[(obj.users_collection[0].name,mat.name)].append(obj)
    for i,((col,mat),objects) in enumerate(sorted(groups.items())):
        names=sorted(o.name for o in objects)
        active=objects[0]
        if len(objects)>1:
            b.ops.object.select_all(action='DESELECT')
            for obj in objects:
                obj.select_set(True)
            b.context.view_layer.objects.active=active
            if b.ops.object.join()!={'FINISHED'}:
                raise ValueError('Unable to group '+mat)
            active.name=f'SM_Packed_{i:03d}_{col[:2]}_{mat}'
            active.data.name='Geo_'+active.name
        if len(active.material_slots)!=1 or active.material_slots[0].material.name!=mat:
            raise ValueError('Material changed')
        separate[active.name]=names
    b.ops.object.select_all(action='DESELECT')
    b.context.view_layer.objects.active=rig
    return separate
