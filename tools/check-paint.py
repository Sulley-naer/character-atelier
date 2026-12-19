"""Run with Blender -b -P tools/check-paint.py -- DEVELOPED_FOLDER ..."""
import sys
from pathlib import Path
import json
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import quality
import uvmap
import surface_review


def fails(callback,match):
    try:
        callback()
    except ValueError as error:
        if match not in str(error):raise
        return
    raise ValueError('Missed fault '+match)


def verify(folder):
    state=quality.state(folder)
    record=quality.read(folder/'paint.json')
    quality.require(state['evidence_ready'] and state['technical']=='pass','Use a tested material build')
    bpy.ops.wm.open_mainfile(filepath=str(folder/'character.blend'),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    quality.require(scene['atelier_surface']==record['profile'],'Wrong surface master')
    for name,expected in record['charts'].items():
        obj=scene.objects[name]
        actual=uvmap.inspect(obj)
        quality.require(all(v==expected[k] for k,v in actual.items()),'Chart mismatch '+name)
    obj=scene.objects['SM_Sleeve.L']
    fails(lambda:uvmap.build(obj),'Manual seams')
    mesh=obj.data
    uv=mesh.uv_layers.active.uv
    raw=uvmap.array(uv,'vector',2)
    src=mesh.polygons[0]
    dst=mesh.polygons[len(mesh.polygons)//2]
    try:
        # Copy an entire quad onto another one. They have separate vertices.
        for i,j in zip(dst.loop_indices,src.loop_indices):
            uv[i].vector=raw[j]
        fails(lambda:uvmap.inspect(obj),'Overlapping UV')
        for i in dst.loop_indices:
            uv[i].vector=(.1,.1)
        fails(lambda:uvmap.inspect(obj),'Collapsed UV')
        uv[0].vector=(1.3,.75)
        fails(lambda:uvmap.inspect(obj),'outside 0..1')
    finally:
        uv.foreach_set('vector',raw.ravel())
    srcfile=folder/'character.glb'
    doc,blob=surface_review.read_glb(srcfile)
    from unittest.mock import patch
    def check():
        return surface_review.inspect_glb(srcfile,record)
    with patch.object(surface_review,'read_glb',return_value=(doc,blob)):
        p=doc['meshes'][0]['primitives'][0]
        coord=p['attributes'].pop('TEXCOORD_0')
        fails(check,'GLB UV missing')
        p['attributes']['TEXCOORD_0']=coord
        image=doc['images'][0]
        image['uri']='missing.png'
        fails(check,'Expected embedded PNG')
        del image['uri']
        changed=bytearray(blob)
        changed[doc['bufferViews'][image['bufferView']].get('byteOffset',0)+12]^=15
        with patch.object(surface_review,'read_glb',return_value=(doc,bytes(changed))):
            fails(check,'Embedded PNG differs')
    quality.require(quality.state(folder)==state,'Input changed')
    print(folder.name,len(record['charts']),'charts audited. Detected UV overlap, collapse, bounds, existing UV, '
          'missing GLB coordinates, external and damaged textures.',flush=True)


if __name__=='__main__':
    probes=np.array([[[0.,0.],[1.,0.],[0.,1.]],[[1.,0.],[1.,1.],[0.,1.]],[[.11,.12],[.23,.13],[.15,.24]]])
    quality.require(uvmap.hits(probes)==[[0,2]],'Coplanar overlap / adjacent border failure')
    args=sys.argv[sys.argv.index('--')+1:]
    quality.require(bool(args),'Provide at least one material folder')
    for name in args:verify(Path(name).resolve())
