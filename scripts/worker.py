"""Single-job Blender worker. Blender --background --offline-mode --factory-startup --disable-autoexec only."""
from pathlib import Path
import hashlib, json, math, os, sys
import bpy as b
from mathutils import Vector
if not b.app.background or not {'--offline-mode','--factory-startup','--disable-autoexec'} <= set(sys.argv):
    raise RuntimeError('Use atelier.py in an offline background worker')
sys.path.insert(0,str(Path(__file__).resolve().parent))
cfg=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text('utf8'))
root=Path(cfg['folder'])
src=cfg.get('src')
op=cfg['op']
D=b.data
if src and op not in ('reimport','rig-import'):
    b.ops.wm.open_mainfile(filepath=src,load_ui=op in ('coat','wardrobe','compact','finish','perform','jacket','undo-finish') or cfg.get('demo_file',False),use_scripts=False)
else:
    b.ops.wm.read_factory_settings(use_empty=True)
S=b.context.scene
if S.get('atelier_clay') and op in ('wardrobe','compact','finish','undo-finish','coat','perform','jacket','stage-preview','reopen-stage'):
    raise ValueError('Clay review pending. Use develop after the three shape reviews.')
b.context.preferences.filepaths.save_version=0
def write(name,obj):
    with (root/name).open('x',encoding='utf8') as f:
        json.dump(obj,f,ensure_ascii=False,indent=None if name.startswith('rig-') else 2)
def save(name):
    if op in ('base','coat','create') or cfg.get('demo_file'):
        b.ops.object.select_all(action='DESELECT')
        b.context.view_layer.objects.active=next(o for o in S.objects if o.type=='ARMATURE')
        for area in b.context.screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active
                sp.overlay.show_overlays=False
                sp.shading.color_type='MATERIAL'
                sp.shading.show_object_outline=False
                sp.region_3d.view_perspective='CAMERA'
                sp.region_3d.view_camera_zoom=9
    path=root/name
    if path.exists():raise FileExistsError(str(path))
    if b.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=True)!= {'FINISHED'}:
        raise RuntimeError('Save failed')
def digest(v):
    return hashlib.sha256(repr(v).encode('utf8')).hexdigest()
def vec(v):return tuple(round(i,6) for i in v)
def surface(m):
    if not m or not m.node_tree:return None
    outputs=[n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output]
    if len(outputs)!=1:return None
    ls=outputs[0].inputs['Surface'].links
    if len(ls)!=1:return None
    final=ls[0].from_node
    if final.type=='BSDF_PRINCIPLED':return final
    if (not m.get('atelier_painted') or final.type!='MIX_SHADER' or final.name!='Atelier finish'
            or final.inputs[0].is_linked or not 0<final.inputs[0].default_value<1
            or any(len(s.links)!=1 for s in (final.inputs[1],final.inputs[2]))):
        return None
    paint=final.inputs[1].links[0].from_node
    bs=final.inputs[2].links[0].from_node
    if (bs.type!='BSDF_PRINCIPLED' or bs.name!='Principled BSDF'
            or paint.type!='EMISSION' or paint.name!='Paint' or bs.mute or final.mute):
        return None
    return bs
def material_record(m):
    if m is None:return None
    bs=surface(m)
    rec={'name':m.name,'display':vec(m.diffuse_color)}
    if bs:
        rec.update(base=vec(bs.inputs['Base Color'].default_value),
                   roughness=round(bs.inputs['Roughness'].default_value,6),
                   metal=round(bs.inputs['Metallic'].default_value,6),
                   driven=bs.inputs['Roughness'].is_linked)
    if m.node_tree:
        nodes=m.node_tree.nodes
        rec['graph']=digest(sorted([(x.name,x.type,[(i.name,repr(i.default_value) if isinstance(i.default_value,(float,int,str,bool)) else str(tuple(i.default_value)) if hasattr(i.default_value,'__iter__') else str(getattr(i.default_value,'name',None))) for i in x.inputs if hasattr(i,'default_value') and not (x==bs and i.name=='Roughness')],getattr(getattr(x,'image',None),'name',None)) for x in nodes])+sorted([(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in m.node_tree.links]))
    return rec
def uv_digest(mesh):
    import numpy as np
    hashed=hashlib.sha256()
    for layer in mesh.uv_layers:
        co=np.empty(2*len(layer.uv),dtype='f')
        layer.uv.foreach_get('vector',co)
        hashed.update(co.tobytes())
        hashed.update(bytes([layer.active_render,layer.active]))
    seams=np.empty(len(mesh.edges),dtype=bool)
    mesh.edges.foreach_get('use_seam',seams)
    hashed.update(seams.tobytes())
    return hashed.hexdigest()


def replay_placement(name):
    """Sample one reproducible pose, separately from legacy inventory files."""
    target = S.objects.get(name)
    if not target or target.type != 'MESH':
        return {}
    S.frame_set(S.frame_start)
    b.context.view_layer.update()
    rig = target.find_armature()
    matrix = target.matrix_world.copy()
    peers = {}
    if rig:
        try:
            matrix = rig.matrix_world.inverted() @ matrix
        except ValueError:
            return {}
    else:
        # Keep independent origins so moving the entire unrigged asset is possible.
        peers = {o.name: list(o.matrix_world.translation) for o in S.objects
                 if o.type == 'MESH' and o != target}
    return dict(frame=S.frame_start, rig=rig.name if rig else None,
                axes=[v for row in matrix.to_3x3() for v in row],
                origin=list(matrix.translation), peers=peers)


def snapshot():
    rec={'blender':b.app.version_string,'objects':{},'armatures':{},'materials':{},'images':{},'actions':{},'libraries':[]}
    for o in S.objects:
        x={'type':o.type,'parent':o.parent.name if o.parent else None,'collections':sorted(c.name for c in o.users_collection)}
        rec['objects'][o.name]=x
        if o.type=='ARMATURE':
            rec['armatures'][o.name]={p.name:[p.parent.name if p.parent else None,[vec(r) for r in p.matrix_local]] for p in o.data.bones}
        if o.type!='MESH':continue
        d=o.data
        x.update(vertices=len(d.vertices),faces=len(d.polygons),slots=[s.material.name if s.material else None for s in o.material_slots],
                 armature=getattr(o.find_armature(),'name',None),uv=[v.name for v in d.uv_layers],uv_digest=uv_digest(d),
                 keys=[t.name for t in d.shape_keys.key_blocks] if d.shape_keys else [],
                 geometry=digest(([vec(v.co) for v in d.vertices],[(tuple(p.vertices),p.material_index) for p in d.polygons])),
                 weights=digest(([g.name for g in o.vertex_groups],[[ (w.group,round(w.weight,6)) for w in v.groups] for v in d.vertices])),
                 shape=digest([[vec(p.co) for p in k.data] for k in d.shape_keys.key_blocks]) if d.shape_keys else None)
        for slot in o.material_slots:
            if slot.material:rec['materials'][slot.material.name]=material_record(slot.material)
    for img in D.images:
        if img.source not in ('FILE','TILED','SEQUENCE','MOVIE'):continue
        path=Path(b.path.abspath(img.filepath,library=img.library))
        packed=bool(img.packed_file)
        rec['images'][img.name]={'packed':packed,'external_file_found':path.is_file() if not packed else None,'source':img.source,
                                'sha256':hashlib.sha256(img.packed_file.data).hexdigest() if packed else None}
    rec['libraries']=[x.name for x in D.libraries]
    from blender_compat import action_curves
    for a in D.actions:
        curves=[(cu.data_path,cu.array_index,[(vec(k.co),k.interpolation,vec(k.handle_left),vec(k.handle_right)) for k in cu.keyframe_points]) for cu in action_curves(a)]
        rec['actions'][a.name]=[len(curves),digest(curves)]
    return rec
def finish():
    o=S.objects.get(cfg['target'])
    if not o or o.type!='MESH' or o.library or o.data.library or o.override_library:
        raise ValueError('Expected an exact local editable mesh object')
    idx=cfg['slot']
    if idx<0 or idx>=len(o.material_slots):raise ValueError('Missing slot')
    if not any(p.material_index==idx for p in o.data.polygons):raise ValueError('Slot not in use')
    slot=o.material_slots[idx];m=slot.material;bs=surface(m)
    if not bs or m.library or m.animation_data or m.node_tree.animation_data or bs.inputs['Roughness'].is_linked:
        raise ValueError('Requires a local Principled or Atelier paint surface with constant, unanimated roughness')
    if not math.isfinite(cfg['roughness']) or not 0<=cfg['roughness']<=1:raise ValueError('Invalid roughness')
    if abs(cfg['roughness']-bs.inputs['Roughness'].default_value)<.00001:raise ValueError('No change requested')
    if any(mod.type in ('MIRROR','ARRAY','NODES') and mod.show_render for mod in o.modifiers):
        raise ValueError('Generated copies need a separate scope review')
    if any(c.instance_collection and o.name in c.instance_collection.all_objects for c in S.objects):
        raise ValueError('Collection instance needs a separate scope review')
    if len(o.users_scene)>1:raise ValueError('Object used by more than one scene')
    if cfg.get('proof'):
        import layers
        info=layers.inventory(S)
        if o.name not in info['visible']:raise ValueError('Target is hidden')
        write('design.json',json.loads(S['design']))
        master_state(capture=True)
    private=m.copy();private.name=m.name+'__Local'
    slot.link='OBJECT';slot.material=private
    surface(private).inputs['Roughness'].default_value=cfg['roughness']
    save(cfg['dst'])
def probe():
    rig=next(x for x in S.objects if x.type=='ARMATURE')
    def actual(n):
        o=S.objects.get(n)
        if o and o.type=='MESH':return o
        return next(x for x in S.objects if x.type=='MESH' and x.data.name=='Geo_'+n)
    eye=actual('SM_Eye.L')
    report={}
    for f in [1,13,19,25,37,49]:
        S.frame_set(f)
        g=b.context.evaluated_depsgraph_get()
        loc={}
        for n in ('SM_Cuff.L','SM_Cuff.R','SM_Belt','SM_Hand.L','SM_Face','SM_Eye.L','SM_Sweater','SM_ShirtSleeve.L','SM_RainSleeve.L'):
            if n not in S.objects and 'Geo_'+n not in D.meshes:continue
            ev=actual(n).evaluated_get(g)
            vs=[ev.matrix_world@v.co for v in ev.data.vertices]
            loc[n]={'center':vec(sum(vs,V0())/len(vs)),'mesh':digest([vec(v) for v in vs])}
        loc['blink']=round(eye.data.shape_keys.key_blocks['Blink'].value,5)
        loc['pose']=digest({p.name:[vec(r) for r in p.matrix] for p in rig.pose.bones})
        report[str(f)]=loc
    S.frame_set(1)
    return report
def V0():return Vector((0,0,0))
def master_state(capture=False):
    """The surface pass may change materials, UVs and seams only."""
    import numpy as np
    result=snapshot()
    result.pop('materials')
    result.pop('images')
    for obj in result['objects'].values():
        obj.pop('slots',None)
        obj.pop('uv',None)
        obj.pop('uv_digest',None)
    body=S.objects.get('SM_Body')
    if body and body.modifiers[0].type=='MULTIRES':
        from sculpt_review import valid_stack
        if not valid_stack(body):raise ValueError('Changed sculpt stack')
        import highform
        first=S.frame_current
        S.frame_set(1)
        mod=body.modifiers[0]
        level=mod.levels
        try:
            mod.levels=3
            p=highform.coords(highform.evaluated(body).data)
            if not np.isfinite(p).all():raise ValueError('Invalid high surface')
            # Re-evaluating subdivision after adding UVs changes float rounding.
            # Compare every point against the original, not a quantized sample.
            ref=root/'high-reference.npy'
            if capture:
                with ref.open('xb') as temp:np.save(temp,p,allow_pickle=False)
            else:
                with ref.open('rb') as temp:before=np.load(temp,allow_pickle=False)
                if before.shape!=p.shape:raise ValueError('High surface length changed')
                error=float(np.max(np.linalg.norm(p-before,axis=1)))*1000
                if not math.isfinite(error) or error>.005:raise ValueError('High surface moved '+str(error))
                write('high-error.json',dict(vertices=len(p),max_mm=error,tolerance_mm=.005))
                ref.unlink()
            result['high']=dict(vertices=len(p))
        finally:
            mod.levels=level
            S.frame_set(first)
    return hashlib.sha256(json.dumps(result,sort_keys=True).encode('utf8')).hexdigest()


def paint_reopen():
    import uvmap
    info=json.loads((root/'paint.json').read_text('utf8'))
    parts={o.name:o for o in S.objects if o.type=='MESH' and o.find_armature()}
    if master_state()!=info['master']:
        raise ValueError('Shape, skeleton or original action changed while painting')
    if parts.keys()!=info['charts'].keys():raise ValueError('Surface pieces changed')
    for name,o in parts.items():
        actual=uvmap.inspect(o)
        if actual['sha256']!=info['charts'][name]['sha256']:
            raise ValueError('UV changed '+name)
    textured=0
    for entry in info['textures'].values():
        m=D.materials[entry['material']]
        node=m.node_tree.nodes['Base colour']
        bs=m.node_tree.nodes['Principled BSDF']
        image=node.image
        if (not image or not image.packed_file or hashlib.sha256(image.packed_file.data).hexdigest()!=entry['sha256']
            or not bs.inputs['Base Color'].is_linked or bs.inputs['Base Color'].links[0].from_node!=node
            or node.inputs[0].links[0].from_node.uv_map!=uvmap.LAYER):
            raise ValueError('Texture changed '+entry['material'])
        for name in entry['objects']:
            if parts[name].material_slots[0].material!=m:raise ValueError('Texture target changed '+name)
            textured+=1
    high=root/'high-error.json'
    return dict(status='pass',preserved=True,objects=len(parts),textured=textured,
                high=json.loads(high.read_text('utf8')) if high.is_file() else None)


def render(shots):
    import sample
    for n,view,f in shots:
        S.frame_set(f);sample.view(view)
        S.render.resolution_x=cfg['size']
        S.render.resolution_y=cfg['size'] if view=='cuff' else int(cfg['size']*1.125)
        S.cycles.samples=cfg.get('samples',8)
        S.render.filepath=str(root/(n+'.png'))
        b.ops.render.render(write_still=True)
    S.frame_set(1)
def export(filename='Mio.glb'):
    from layers import excluded
    skip=excluded(S)
    if S.get('atelier_anime'):
        import anime
        anime.exchange_materials()
    if not hasattr(b.ops.export_scene,'gltf'):raise RuntimeError('glTF exporter unavailable')
    for o in list(S.objects):
        if o.type!='MESH':continue
        for mod in ([] if o.data.shape_keys else list(o.modifiers)):
            if mod.type=='MULTIRES':
                from highform import apply_exchange
                apply_exchange(o,mod)
            elif mod.type=='SUBSURF':
                b.context.view_layer.objects.active=o
                b.ops.object.modifier_move_to_index(modifier=mod.name,index=0)
                b.ops.object.modifier_apply(modifier=mod.name)
        if o.find_armature():
            for v in o.data.vertices:
                weights=list(v.groups)
                total=sum(g.weight for g in weights)
                if abs(total-1)>1e-4 or not 1<=len(weights)<=4:raise ValueError('Invalid weights '+o.name)
                if total!=1:
                    for g in weights:g.weight=min(1,max(0,g.weight/total))
        if o.data.validate():raise ValueError('Invalid export geometry '+o.name)
    b.ops.object.select_all(action='DESELECT')
    for x in S.objects:
        if x.name not in skip and x.type in ('MESH','ARMATURE') and not any(c.name.startswith('90 ') for c in x.users_collection):x.select_set(True)
    b.context.view_layer.objects.active=next(o for o in S.objects if o.type=='ARMATURE')
    res=b.ops.export_scene.gltf(filepath=str(root/filename),export_format='GLB',use_selection=True,
                                export_animations=True,export_anim_scene_split_object=False,export_animation_mode='SCENE',export_frame_range=True,
                                export_force_sampling=True,export_skins=True,export_morph=True,export_morph_animation=True)
    if res!={'FINISHED'}:raise RuntimeError('No glTF')
def wardrobe_review():
    import wardrobe as w
    import couture
    groups=cfg['groups']
    for key,expected in groups.items():
        if sorted(o.name for o in D.collections[key].objects)!=expected:
            raise ValueError('Outfit collection mismatch: '+key)
    write('after.json',snapshot())
    clothes,details=D.collections[w.NAME],D.collections[w.DETAILS]
    def state(a,d):
        for col,on in [(clothes,a),(details,d)]:
            col.hide_render=col.hide_viewport=not on
        b.context.view_layer.update()
        visible=sorted(o.name for o in S.objects if o.type=='MESH' and o.visible_get() and not o.hide_render)
        expected=set(cfg['visible'])
        if a:expected.update(groups[w.NAME])
        if d:expected.update(groups[w.DETAILS])
        if set(visible)!=expected:
            raise ValueError('Unexpected visible mesh change')
        return dict(visible=len(visible),digest=digest(visible))
    states=dict(on=state(True,True),base=state(False,False),detail=state(False,True),
                overdress=state(True,False),restored=state(True,True))
    write('states.json',states)
    S.render.use_persistent_data=True
    for n in cfg['views']:
        state(n not in ('base','detail'),n!='base')
        couture.view('hero' if n in ('base','detail','restored') else n)
        S.frame_set({'wave':23,'blink':19}.get(n,1))
        S.render.resolution_x=cfg['size']
        S.render.resolution_y=int(cfg['size']*1.2)
        S.cycles.samples=cfg['samples']
        S.render.filepath=str(root/(n+'.png'))
        b.ops.render.render(write_still=True)
    S.frame_set(1)
    state(True,True)
    export('character.glb')

if op in ('sculta-fit','sculta-reopen'):
    import sculta_blender
    write(op+'.json',sculta_blender.run(cfg,root,Path(src),snapshot,save))
elif op in ('delivery-clay','delivery-paint','delivery-final'):
    import reopen
    write(op+'.json',reopen.inspect(S,op=='delivery-clay',snapshot,master_state))
elif op=='layercheck':
    import layercheck
    write('layers.json',layercheck.measure(S,cfg))
elif op=='clay':
    import clay
    if S.get('atelier_anime') and 'SM_Face' in S.objects and 'SM_Sole.L' in S.objects and not cfg.get('diagnostics'):
        import figure
        write('proportions.json',figure.measurements())
    goal=json.loads(S['atelier_review_goal']) if S.get('atelier_review_goal') else None
    locked=(cfg.get('locked_camera') or {}).get('screen')
    saved=(goal or {}).get('screen')
    if saved and cfg.get('screen') and saved!=cfg['screen']:
        raise ValueError('请沿用原任务中的透视参数')
    if cfg.get('cel_probe') and goal and goal.get('art',{}).get('route')!='cel':
        raise ValueError('不能用试渲覆盖原任务画风')
    cfg['screen']=saved or (locked and locked['spec']) or cfg.get('screen')
    cfg['cel_preview']=bool((goal or {}).get('art',{}).get('route')=='cel' or cfg.get('cel_probe') or
                            (locked and locked['cel']))
    review=clay.review(cfg,root)
    if goal and (goal.get('three_view') or goal.get('reference_views')) and review['views']:
        import threeview
        review['original_files']=threeview.packed(S,D.images,root)
    if goal:
        review['model_goal']=goal
    if review.get('atelier'):
        review['model_style']=json.loads(S['design']).get('style','chibi')
    write('clay.json',review)
elif op=='develop':
    import clay
    write('design.json',json.loads(S['design']))
    profile=cfg.get('surface','palette')
    if profile!='palette':
        original=master_state(capture=True)
    write('palette.json',dict(slots=clay.restore_palette()))
    if profile!='palette':
        import pigment
        write('paint.json',dict(pigment.assign(root,profile),master=original))
    save('character.blend')
elif op in ('perform','jacket'):
    import layers
    S.frame_set(1)
    write('before.json',snapshot())
    write('design.json',json.loads(S['design']))
    master_state(capture=True)
    if op=='perform':
        import performance
        layers.inventory(S)
        write('performance.json',performance.build(S,cfg['gain']))
    else:
        write('switch.json',layers.toggle(S,cfg['state']))
    save('character.blend')
elif op=='reopen-stage':
    import layers
    S.frame_set(1)
    write('after.json',snapshot())
    master_state()
    write('painted.json',layers.painted(S))
    if cfg.get('contacts'):
        from stage_checks import contacts
        plan=json.loads((root/'performance.json').read_text('utf8'))
        write('contacts.json',contacts(S,plan))
elif op=='stage-preview':
    import shots,layers
    S.frame_set(1)
    if cfg.get('surface'):
        master_state()
        write('painted.json',layers.painted(S))
    shots.render(S,root,cfg['views'],cfg['size'],cfg['samples'],cfg.get('prefix',''),cfg.get('target'))
    if cfg.get('surface'):
        write('difference.json',shots.compare_pixels(root,cfg['views']))
    if cfg.get('export'):
        export('character.glb')
elif op=='paint-check':
    write('reopened-surface.json',paint_reopen())
elif op=='compact':
    import compact
    write('pieces.json',compact.merge())
    save('character.blend')
elif op=='wardrobe':
    import wardrobe
    S.frame_set(1)
    b.context.view_layer.update()
    write('before.json',snapshot())
    visible=sorted(o.name for o in S.objects if o.type=='MESH' and o.visible_get() and not o.hide_render)
    groups=wardrobe.dress(cfg['palette'])
    write('outfit.json',dict(groups=groups,visible=visible))
    save('character.blend')
elif op=='wardrobe-review':
    wardrobe_review()
elif op=='source-action':
    from rig_audit import collect
    write('before-action.json',collect()['frames'])
elif op=='surfaces':
    import surfaces
    write('surfaces.json',surfaces.check(cfg['glb'],root))
elif op in ('rig-source','rig-import'):
    from rig_audit import collect
    if op=='rig-import' and b.ops.import_scene.gltf(filepath=src)!={'FINISHED'}:
        raise RuntimeError('GLB import failed')
    write(op+'.json',collect(op=='rig-import',glb=Path(src) if op=='rig-import' else None))
elif op=='create':
    import couture
    design=cfg['design']
    sheet=None
    for view,ref in design['references'].items():
        path=Path(ref['file'])
        image=D.images.load(str(path))
        image.name='Reference.'+view
        image.pack()
        image.use_fake_user=True
        if view=='sheet':sheet=image
        image.filepath='//'+path.name
        w,h=image.size
        if not w or not h:raise ValueError('Invalid reference image')
        for role,(x,y) in ref['samples'].items():
            i=(round(x*(w-1))+(h-1-round(y*(h-1)))*w)*4
            rgba=image.pixels[i:i+4]
            if rgba[3]<.99:raise ValueError('Sample a solid color away from the edge')
            def srgb(v):
                s=12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055
                return max(0,min(255,round(255*s)))
            design['palette'][role]=''.join('%02X'%srgb(v) for v in rgba[:3])
        ref['file']=path.name
    write('design.json',design)
    S['design']=json.dumps(design,ensure_ascii=False)
    S['atelier_clay']=1
    if cfg.get('model_goal'):
        S['atelier_review_goal']=json.dumps(cfg['model_goal'],ensure_ascii=False)
    couture.create(design)
    if sheet:couture.align_sheet(sheet)
    save('character.blend')
elif op=='portraits':
    if S.get('atelier_clay') and (not cfg.get('diagnostics') or cfg.get('views')):
        raise ValueError('Pending white model is only available for neutral diagnostics')
    import couture
    if S.get('atelier_anime') and 'SM_Face' in S.objects and 'SM_Sole.L' in S.objects and not cfg.get('diagnostics') and not cfg.get('comparison'):
        import figure
        write('proportions.json',figure.measurements())
    import occlusion_review
    import sleeve_review
    import gaze_review
    for n in cfg['views']:
        if n in ('neutral','checker'):
            import pigment
            if n=='neutral':pigment.neutral()
            else:pigment.checker()
            couture.view('front')
        elif n in occlusion_review.COLOUR or n in gaze_review.VIEWS:
            import anime
            anime.eye_view(n)
        else:
            couture.view(n)
        if n not in occlusion_review.COLOUR and n not in sleeve_review.COLOUR and n not in gaze_review.VIEWS:
            S.frame_set({'wave':23,'blink':19,'halfblink':17}.get(n,1),subframe=.5 if n=='halfblink' else 0)
        S.render.resolution_x=cfg['size']
        S.render.resolution_y=int(cfg['size']*1.2)
        S.cycles.samples=cfg['samples']
        S.render.filepath=str(root/(n+'.png'))
        S.render.use_stamp_filename=False
        if b.ops.render.render(write_still=True)!={'FINISHED'}:
            raise RuntimeError('Render failed '+n)
        from mesh_review import pixels
        pixels(S.render.filepath)
    S.frame_set(1)
    if cfg.get('export'):
        if 'checker' in cfg['views'] or 'neutral' in cfg['views']:
            raise ValueError('Use a clean scene for export')
        export('character.glb')
elif op=='base':
    import sample
    sample.base()
    save('V0.blend')
elif op=='coat':
    import sample
    sample.coat()
    save('V1.blend')
elif op=='undo-finish':
    obj=S.objects.get(cfg['target'])
    idx=cfg['slot']
    if not obj or obj.library or obj.data.library or obj.override_library or len(obj.users_scene)!=1:
        raise ValueError('Use a local, single-scene mesh')
    slot=obj.material_slots[idx]
    base=obj.data.materials[idx]
    if not base or base.name!=cfg['material'] or slot.link!='OBJECT' or not slot.material:
        raise ValueError('The original data-linked material is no longer available')
    if not surface(base) or base.animation_data or base.node_tree.animation_data:
        raise ValueError('Underlying shader changed')
    if cfg.get('proof'):
        import layers
        if obj.name not in layers.inventory(S)['visible']:raise ValueError('Target is hidden')
        write('design.json',json.loads(S['design']))
        master_state(capture=True)
    slot.link='DATA'
    save('candidate.blend')
elif op=='finish':finish()
elif op=='check':
    write(cfg['file'],snapshot())
    if cfg.get('locate'):
        write('placement-'+cfg['file'],replay_placement(cfg['locate']))
elif op=='demo-check':
    write(cfg['ver']+'.json',dict(asset=snapshot(),motion=probe()))

    if cfg.get('shots'):render(cfg['shots'])
    if cfg['ver']=='V2':
        c=next(c for c in S.collection.children if c.name.startswith('06 '))
        c.hide_viewport=c.hide_render=True
        b.context.view_layer.update()
        if cfg.get('shots'):render([('off','hero',1)])
        c.hide_viewport=c.hide_render=False
        b.context.view_layer.update()
        if cfg.get('shots'):render([('restored','hero',1)])
        write('toggle.json',probe())
        export()
elif op=='reimport':
    if b.ops.import_scene.gltf(filepath=src)!={'FINISHED'}:raise RuntimeError('GLB import failed')
    write('GLB.json',dict(asset=snapshot(),motion=probe()))
elif op=='undo-test':
    o=S.objects['SM_Cuff.L']
    if o.material_slots[0].link!='OBJECT' or o.data.materials[0].name!='SharedTrim':
        raise ValueError('Unexpected base material')
    o.material_slots[0].link='DATA'
    save('undo.blend')
elif op=='wrong':
    surface(D.materials['SharedTrim']).inputs['Roughness'].default_value=.72
    save('wrong.blend')
else:raise ValueError(op)
