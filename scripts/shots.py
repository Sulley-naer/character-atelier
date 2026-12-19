"""Reproducible cameras for reviewing localized changes in a disposable copy."""
import json
from math import radians,sin,cos

from quality import require


def frame(scene,center,extent,angle=0,tilt=0):
    from mathutils import Vector
    cam=scene.camera
    cam.data.type='ORTHO'
    cam.data.ortho_scale=extent
    center=Vector(center)
    cam.location=center+7*Vector((sin(radians(angle)),-cos(radians(angle)),tilt))
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()


def render(scene,root,views,size,samples,prefix='',target=None):
    import bpy
    import anime
    import numpy as np
    from mesh_review import pixels
    h=scene['height_m']
    u=h/scene['head_count']
    scene.render.resolution_x=size
    scene.render.resolution_y=int(size*1.2)
    scene.render.resolution_percentage=100
    scene.cycles.samples=samples
    scene.render.use_stamp_filename=False
    scene.render.use_persistent_data=True
    for key in views:
        f={'curious':8,'smile':24,'focus':40,'blink':19,'wave':23,'flow':19,'flutter':40,
           'turn':23,'return':49}.get(key,1)
        scene.frame_set(f)
        if key in ('calm','curious','smile','focus','blink','return'):
            frame(scene,(0,-.18*u,h-.554*u),1.56*u,3,.015)
        elif key=='flow':
            card=json.loads(scene['design'])
            long=card['hair'] in ('long','pony')
            frame(scene,(0,.16*u,h-(1.42 if long else .61)*u),(4.42 if long else 1.99)*u,154,.033)
        elif key=='flutter':
            frame(scene,(0,0,h*.389),h*.56,-28,.032)
        elif key in ('local','turn'):
            obj=scene.objects[target].evaluated_get(bpy.context.evaluated_depsgraph_get())
            xyz=np.array([tuple(obj.matrix_world@v.co) for v in obj.data.vertices])
            span=np.ptp(xyz,axis=0)
            center=(np.min(xyz,axis=0)+np.max(xyz,axis=0))*.5
            side=1 if center[0]>0 else -1
            frame(scene,center,max(.04,float(np.linalg.norm(span))*1.29),
                  side*(19 if key=='local' else 54),.06)
        else:
            anime.view(key)
        path=root/(prefix+key+'.png')
        require(not path.exists(),'Output exists '+str(path))
        scene.render.filepath=str(path)
        require(bpy.ops.render.render(write_still=True)=={'FINISHED'},'Render failed '+key)
        pixels(str(path))
    scene.frame_set(1)


def compare_pixels(root,views):
    """Compare decoded RGB data. Ignore metadata, timestamps and compression."""
    import bpy
    import numpy as np
    def sample(path):
        img=bpy.data.images.load(str(path),check_existing=False)
        try:
            data=np.empty(len(img.pixels),dtype='f')
            img.pixels.foreach_get(data)
            return data.reshape(img.size[1],img.size[0],4)[:,:,:3]
        finally:
            bpy.data.images.remove(img)
    result={}
    for key in views:
        a=sample(root/('before-'+key+'.png'))
        b=sample(root/(key+'.png'))
        require(a.shape==b.shape and np.isfinite(a).all() and np.isfinite(b).all(),
                'Unexpected comparison images')
        delta=abs(a-b).max(axis=-1)
        result[key]=dict(pixels=int(delta.size),changed=int((delta>1e-6).sum()),
                         above_002=int((delta>.002).sum()),max_linear=float(delta.max()))
    return result
