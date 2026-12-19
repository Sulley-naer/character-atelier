"""An editor-only jacket switch for the constructed wardrobe."""
import hashlib
import json

from quality import require

JACKET='06   JACKET  |  Cut and sewn'
KEY='atelier_jacket_hidden'
CORE={'SM_Front.L','SM_Front.R','SM_Back','SM_Underlap','SM_Sleeve.L','SM_Sleeve.R',
      'SM_Cuff.L','SM_Cuff.R','SM_StandCollar'}
KEEP={'SM_Body','SM_Face','SM_Sole.L','SM_Sole.R','SM_Crown'}


def validate(complete,pieces,seen,off):
    require(CORE<=pieces and pieces<complete and pieces.isdisjoint(KEEP)
            and KEEP<=complete and len(complete&{'SM_Trousers','SM_Skirt'})==1
            and not pieces&{'SM_Trousers','SM_Skirt'},'Unexpected jacket or foundation')
    require(seen==(complete-pieces if off else complete),'Unexpected visible meshes')
    return sorted(seen)


def inventory(scene):
    import bpy
    import sculpt_review
    group=scene.collection.children.get(JACKET)
    body=scene.objects.get('SM_Body')
    require(scene.get('atelier_surface') and not scene.get('atelier_clay')
            and scene.get('atelier_construction') and group and not group.children
            and body and sculpt_review.valid_stack(body),'Use a painted, unmerged high-sculpt character')
    rig=body.find_armature()
    require(rig and len(rig.data.bones)==52 and rig.visible_get(),'Expected a visible 52-bone rig')
    require(body.material_slots[0].material.name=='Stocking'
            and len([p for p in body.data.polygons if not p.material_index])>len(body.data.polygons)//3,
            'Missing fitted foundation')
    require(all(o.type=='MESH' and len(o.users_collection)==1 and o.find_armature()==rig
                and not o.hide_render and not o.hide_viewport and not o.hide_get()
                for o in group.objects),'Expected an independent jacket collection')
    parts={o.name for o in group.objects}
    require(all(any(c.name==JACKET for c in o.users_collection) for o in scene.objects
                if o.get('atelier_role') and o.get('atelier_role') not in ('hair','body','trousers','skirt')),
            'Detached garment panel')
    off=bool(scene.get(KEY))
    require(group.hide_render==group.hide_viewport==off,'Jacket visibility mismatch')
    if off:
        require(json.loads(scene[KEY])==sorted(parts),'Hidden jacket membership changed')
    bpy.context.view_layer.update()
    complete={o.name for o in scene.objects if o.type=='MESH' and o.find_armature()==rig}
    seen={name for name in complete if scene.objects[name].visible_get() and not scene.objects[name].hide_render}
    return dict(jacket=sorted(parts),complete=sorted(complete),visible=validate(complete,parts,seen,off),
                state='off' if off else 'on')


def excluded(scene):
    if not scene.get(KEY):
        return set()
    return set(inventory(scene)['jacket'])


def toggle(scene,state):
    before=inventory(scene)
    require(state in ('on','off') and state!=before['state'],'Choose a different jacket state')
    if state=='off':
        scene[KEY]=json.dumps(before['jacket'])
    else:
        del scene[KEY]
    group=scene.collection.children[JACKET]
    group.hide_render=group.hide_viewport=(state=='off')
    after=inventory(scene)
    require(before['complete']==after['complete'] and before['jacket']==after['jacket']
            and state==after['state'],'Unexpected outfit delta')
    return dict(before=before,after=after)


def painted(scene):
    """Read actual face assignments and embedded maps, including object-linked edits."""
    info=inventory(scene)
    charts={}
    images={}
    expected={}
    for key in info['visible']:
        obj=scene.objects[key]
        require(obj.data.uv_layers.active and obj.data.uv_layers.active.active_render,'Missing UV '+key)
        charts[key]=True
        assignments=[]
        for idx in sorted({p.material_index for p in obj.data.polygons}):
            mat=obj.material_slots[idx].material
            require(mat and mat.get('atelier_painted'),'Expected painted surface '+key)
            bs=mat.node_tree.nodes['Principled BSDF']
            r=bs.inputs['Roughness']
            require(not r.is_linked,'Expected constant roughness '+key)
            assignments.append([mat.name,round(r.default_value,6)])
            if not mat.get('atelier_map'):
                continue
            node=mat.node_tree.nodes['Base colour']
            image=node.image
            require(image and image.name==mat['atelier_map'] and image.packed_file
                    and bs.inputs['Base Color'].is_linked
                    and bs.inputs['Base Color'].links[0].from_node==node
                    and node.inputs[0].links[0].from_node.uv_map==obj.data.uv_layers.active.name,
                    'Disconnected or missing map '+key)
            record=images.setdefault(mat.name,dict(material=mat.name,objects=[],
                        sha256=hashlib.sha256(image.packed_file.data).hexdigest()))
            record['objects'].append(key)
        expected[key]=assignments
    require(images and 'SM_Face' in charts,'Missing paint')
    return dict(charts=charts,textures=images,expected=expected,outfit=info)


def exchange(path,record):
    from surface_review import inspect_glb,read_glb
    result=inspect_glb(path,record)
    doc,_=read_glb(path)
    names={}
    for node in doc['nodes']:
        if 'mesh' not in node:
            continue
        key=node['name'].removeprefix('Geo_') if node['name'].startswith('Geo_SM_') else node['name']
        actual=[]
        for part in doc['meshes'][node['mesh']]['primitives']:
            mat=doc['materials'][part['material']]
            actual.append([mat['name'],round(mat['pbrMetallicRoughness'].get('roughnessFactor',1.),6)])
        require(sorted(actual)==sorted(record['expected'][key]),'GLB material or roughness changed '+key)
        names[key]=actual
    require(names.keys()==record['expected'].keys(),'Missing surface assignments')
    return dict(result,roughness_verified=len(names),status='pass')
