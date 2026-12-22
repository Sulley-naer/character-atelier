"""Temporary neutral two-tone shader and Freestyle lines in the disposable clay worker."""
from contextlib import contextmanager


@contextmanager
def diagnostic(scene):
    import bpy
    from mathutils import Vector
    layer=bpy.context.view_layer
    if not bpy.app.build_options.freestyle:
        raise RuntimeError('本机 Blender 未启用 Freestyle，无法生成三渲二描边检查图')
    settings=layer.freestyle_settings
    render=scene.render
    mat=bpy.data.materials.new('Atelier temporary cel test')
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    nodes.clear()
    link=mat.node_tree.links.new
    geometry=nodes.new('ShaderNodeNewGeometry')
    direction=nodes.new('ShaderNodeVectorMath')
    direction.operation='DOT_PRODUCT'
    direction.inputs[1].default_value=Vector((-.7,-.80,.62)).normalized()
    link(geometry.outputs['Normal'],direction.inputs[0])
    step=nodes.new('ShaderNodeMath')
    step.operation='GREATER_THAN'
    step.inputs[1].default_value=.28
    link(direction.outputs['Value'],step.inputs[0])
    shades=nodes.new('ShaderNodeMixRGB')
    shades.inputs[1].default_value=(.25,.26,.34,1.)
    shades.inputs[2].default_value=(.84,.81,.77,1.)
    link(step.outputs[0],shades.inputs[0])
    ink=nodes.new('ShaderNodeEmission')
    link(shades.outputs[0],ink.inputs['Color'])
    link(ink.outputs[0],nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    previous=[(layer,'material_override',mat),(render,'use_freestyle',True),
              (layer,'use_freestyle',True),(settings,'mode','EDITOR'),
              (render,'line_thickness',max(.8,render.resolution_x/490)),
              (scene.cycles,'use_denoising',False),
              (scene.cycles,'samples',max(16,scene.cycles.samples))]
    old=[(obj,key,getattr(obj,key)) for obj,key,_ in previous]
    enabled=[(item,item.show_render) for item in settings.linesets]
    lines=None
    try:
        for obj,key,value in previous:
            setattr(obj,key,value)
        for item,_ in enabled:
            item.show_render=False
        lines=settings.linesets.new('Atelier diagnostic ink')
        lines.select_silhouette=True
        lines.select_border=True
        lines.select_crease=False
        lines.select_external_contour=True
        lines.linestyle.thickness=1.55
        lines.linestyle.color=(.025,.022,.045)
        yield
    finally:
        if lines:
            settings.linesets.remove(lines)
        for item,value in enabled:
            item.show_render=value
        for obj,key,value in reversed(old):
            setattr(obj,key,value)
