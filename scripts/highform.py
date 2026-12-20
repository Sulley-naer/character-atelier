"""Build real, editable multires displacements on one continuous skinned mesh."""
import json
import bpy
import numpy as np
from relief import BRUSHES, ease

HIGH=3
EXCHANGE=1
NAMES=tuple(BRUSHES)


def evaluated(obj):
    bpy.context.view_layer.update()
    return obj.evaluated_get(bpy.context.evaluated_depsgraph_get())


def coords(mesh,attr='co'):
    values=np.empty(3*len(mesh.vertices),dtype='f')
    mesh.vertices.foreach_get(attr,values)
    return values.reshape(-1,3)


def add_levels(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    mod=obj.modifiers.new('Atelier | Sculpt','MULTIRES')
    obj.modifiers.move(len(obj.modifiers)-1,0)
    for _ in range(HIGH):
        if bpy.ops.object.multires_subdivide(modifier=mod.name,mode='CATMULL_CLARK')!={'FINISHED'}:
            raise RuntimeError('Cannot build subdivision grids')
    mod.levels=mod.sculpt_levels=mod.render_levels=HIGH
    return mod


def mark_regions(mesh,landmarks):
    """Bilinearly interpolated charts plus a validity weight along each border."""
    charts=np.zeros((len(mesh.vertices),3),dtype='f')
    labels=np.zeros(len(mesh.vertices),dtype=np.int32)
    for i,(region,u,v,z) in landmarks.items():
        charts[i]=(u,v,z)
        labels[i]=1+NAMES.index(region)
    # Separate face sets let the artist mask each side or hide both hands.
    part=mesh.attributes.new('.sculpt_face_set','INT','FACE')
    face_ids=[]
    for face in mesh.polygons:
        group=max(labels[i] for i in face.vertices)
        face_ids.append(1 if group<=1 else 2*(group-1)+int(face.center.x<0))
    part.data.foreach_set('value',np.array(face_ids,dtype=np.int32))
    set_count=len(set(face_ids))
    for i,name in enumerate(NAMES,1):
        region=labels==i
        for key,dtype,field,values in [
            ('map','FLOAT_VECTOR','vector',charts*region[:,None]),
            ('weight','FLOAT','value',region.astype('f'))]:
            attr=mesh.attributes.new('ca_'+key+'_'+name,dtype,'POINT')
            attr.data.foreach_set(field,values.ravel())
    mesh.update()
    return set_count


def brush_map(mesh,settings):
    result=np.zeros(len(mesh.vertices),dtype='f')
    count={}
    for name,brush in BRUSHES.items():
        w=np.empty(len(mesh.vertices),dtype='f')
        p=np.empty(3*len(w),dtype='f')
        mesh.attributes['ca_weight_'+name].data.foreach_get('value',w)
        mesh.attributes['ca_map_'+name].data.foreach_get('vector',p)
        pick=w>.01
        u,v,z=(p.reshape(-1,3)[pick]/w[pick,None]).T
        stroke=brush(u,v,z,settings)*ease(w[pick])
        result[pick]+=stroke
        count[name]=int(np.count_nonzero(np.abs(stroke)>.0005))
    # Relax the brush height, never the anatomical silhouette or nail topology.
    edges=np.empty(2*len(mesh.edges),dtype=np.int32)
    mesh.edges.foreach_get('vertices',edges)
    a,b=edges.reshape(-1,2).T
    sums=np.bincount(a,result[b],len(result))+np.bincount(b,result[a],len(result))
    result=.61*result+.39*sums/np.maximum(np.bincount(edges,minlength=len(result)),1)
    if not np.isfinite(result).all() or not all(count.values()):
        raise RuntimeError('Sculpt did not reach every chart')
    return result.astype('f'),count


def remove_charts(mesh):
    for name in NAMES:
        for key in ('map','weight'):
            mesh.attributes.remove(mesh.attributes['ca_'+key+'_'+name])
    mesh.update()


def build(obj,landmarks,card):
    rig=obj.find_armature()
    pose=rig.data.pose_position
    rig.data.pose_position='REST'
    obj.modifiers.remove(obj.modifiers['Contour'])
    sets=mark_regions(obj.data,landmarks)
    mod=add_levels(obj)
    high=evaluated(obj)
    mesh=high.data
    plain=coords(mesh)
    settings=card['relief']
    if 'hand_form' in card:
        settings=dict(settings,hand_form=card['hand_form'])
    if 'palm_form' in card:
        settings=dict(settings,palm_form=card['palm_form'])
    shift,regions=brush_map(mesh,settings)
    unit=card['height_cm']*.01/card['heads']
    target=plain+coords(mesh,'normal')*(unit*shift[:,None])
    # Multires reshape stores tangent-space grids on the original low cage.
    # A disposable evaluated copy guarantees identical subdivision ordering.
    guide=bpy.data.meshes.new_from_object(high)
    other=bpy.data.objects.new('Atelier sculpt transfer',guide)
    bpy.context.scene.collection.objects.link(other)
    try:
        guide.vertices.foreach_set('co',target.ravel())
        guide.update()
        other.select_set(True)
        bpy.context.view_layer.update()
        if bpy.ops.object.multires_reshape(modifier=mod.name)!={'FINISHED'}:
            raise RuntimeError('Sculpt transfer failed')
    finally:
        bpy.data.objects.remove(other,do_unlink=True)
        bpy.data.meshes.remove(guide)
    remove_charts(obj.data)
    sculpted=coords(evaluated(obj).data)
    residual=float(np.max(np.linalg.norm(sculpted-target,axis=1)))*1000
    if residual>.01:
        raise RuntimeError(f'Reshape deviated by {residual:.5f} mm')
    mod.levels=EXCHANGE
    low=len(evaluated(obj).data.vertices)
    obj['atelier_sculpt_record']=json.dumps(dict(
        level=HIGH,exchange=EXCHANGE,cage=len(obj.data.vertices),sculpted=len(plain),low=low,
        face_sets=sets,brush_samples=regions,transfer_error_mm=round(residual,7)))
    rig.data.pose_position=pose
    obj.select_set(False)
    bpy.context.view_layer.update()


def apply_exchange(obj,mod):
    """Only call in a disposable export process. Keep the stored master intact."""
    from sculpt_review import valid_stack
    if not valid_stack(obj) or not obj.get('atelier_sculpt_record'):
        raise ValueError('Unexpected sculpt stack. Review the active level before export.')
    bpy.context.view_layer.objects.active=obj
    mod.render_levels=EXCHANGE
    if bpy.ops.object.modifier_apply(modifier=mod.name)!={'FINISHED'}:
        raise RuntimeError('Cannot apply exchange surface')
    if len(obj.data.vertices)!=json.loads(obj['atelier_sculpt_record'])['low']:
        raise ValueError('Exchange resolution changed')
