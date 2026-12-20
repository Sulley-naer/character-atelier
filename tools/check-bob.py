"""Regress independent root attachment and section flow on fresh bob meshes in Blender."""
import json
import sys
from itertools import product
from pathlib import Path
import bpy

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import bob_review
import design
import figure
import locks
import quality
import sample


def cases():
    for k in ('kohaku','akane'):
        card=quality.read(root/'references'/(k+'-130.json'))
        yield k,design.validate(card)
    for i,(side,cut,loose,body,coil) in enumerate(product((0,1),repeat=5)):
        v=lambda name,key,x:name[key][x]
        card=dict(style='anime',name='Bob',request='Test',inferred='Parameter limits',
                  hair='bob',outfit=['gi','orbit','trousers','courier','haori'][i%5],
                  bob_layers={key:v(design.BOB_LAYERS,key,x) for key,x in
                              [('sweep',side),('graduation',cut),('separation',loose),('temple',body)]},
                  portrait={'bob_turn':v(design.PORTRAIT,'bob_turn',coil)},
                  relief={'layering':v(design.RELIEF,'layering',cut),'taper':v(design.RELIEF,'taper',coil)},
                  construction={'part':v(design.CONSTRUCTION,'part',loose),
                                'flow':v(design.CONSTRUCTION,'flow',coil),
                                'volume':v(design.CONSTRUCTION,'volume',body)})
        yield f'case-{i:02}',design.validate(card)


def run():
    if not bpy.app.background or not {'--factory-startup','--disable-autoexec'}<=set(sys.argv):
        raise RuntimeError('Use an isolated worker')
    dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    if dest.exists() or dest.is_relative_to(root):
        raise ValueError('Use a fresh external output file')
    scene=bpy.context.scene
    results={}
    for name,card in cases():
        for ob in list(scene.objects):
            bpy.data.objects.remove(ob,do_unlink=True)
        for block in [bpy.data.meshes,bpy.data.armatures,bpy.data.collections,bpy.data.materials]:
            for item in list(block):
                if not item.users or block==bpy.data.collections:
                    block.remove(item)
        for key in ('hair','shadow'):
            sample.material(key,'777777')
        figure.rig(card)
        locks.hair(card)
        figure.fit(card)
        bpy.context.view_layer.update()
        result=bob_review.check(scene.objects,card)
        results[name]=dict(card=card,report=result)
        print(name,result['status'],result['blockers'][:3],flush=True)
    quality.write(dest,results)
    quality.require(len(results)==34 and all(bob_review.valid(r['report']) for r in results.values()),
                    'One or more layer checks failed')


if __name__=='__main__':
    run()
