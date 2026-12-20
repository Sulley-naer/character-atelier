"""Exercise every sleeve control corner on isolated Blender rigs."""
import sys
from itertools import product
from pathlib import Path
import bpy

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import sleeve_review
import design,quality,sample,figure,formwork,garments
scene=bpy.context.scene
def build(card):
    for ob in list(scene.objects):
        bpy.data.objects.remove(ob,do_unlink=True)
    for block in (bpy.data.collections,bpy.data.meshes,bpy.data.armatures,
                  bpy.data.materials,bpy.data.actions):
        for item in list(block):
            if not item.users or block==bpy.data.collections:
                block.remove(item)
    for key in ('Stocking','skin','dress','ribbon','gold'):
        sample.material(key,'777777')
    figure.rig(card)
    body=formwork.body(card)
    garments.collection('06   JACKET  |  Cut and sewn')
    garments.Jacket(card).panels()
    figure.fit(card)
    scene.frame_set(1)
    return body


def cases():
    for name in ('kohaku','itsuki'):
        yield name,design.validate(quality.read(root/'references'/(name+'-150.json')))
    for i,combo in enumerate(product((0,1),repeat=4)):
        a,b,c,d=combo
        options={key:design.SLEEVE_FORM[key][j] for key,j in zip(design.SLEEVE_FORM,combo)}
        yield f'case-{i:02}',design.validate(dict(
            name='Sleeve',style='anime',request='Check sleeves',inferred='Limits',
            sleeve_form=options,heads=(6.8,8.)[b^c],height_cm=(150,195)[a^d],
            width_scale=(.93,1.1)[a^b],identity={'shoulders':(.97,1.14)[c^d]},
            physique={'forearm':(.90,1.26)[a^c],'upper_arm':(.92,1.19)[b^d],
                      'shoulder_drop':(-.04,.1)[b^c],'reach':(.95,1.06)[a^b^d]},
            construction={'ease':(.94,1.19)[c^a^d],'folds':(.74,1.23)[a^b^c]},
            outfit=('orbit','courier','haori','gi','trousers')[i%5],
            silhouette={'sleeve':(.82,1.23)[a^b^c^d]}))


def run():
    if not bpy.app.background or not {'--factory-startup','--disable-autoexec'}<=set(sys.argv):
        raise RuntimeError('Use an isolated worker')
    dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    if dest.exists() or dest.is_relative_to(root):
        raise ValueError('Use a fresh external output file')
    results={}
    for label,card in cases():
        build(card)
        info=sleeve_review.check(scene)
        results[label]=dict(card=card,review=info)
        print(label,info['status'],info['blockers'][:5],
              min(f['R']['min_area'] for f in info['frames'].values()),flush=True)
    quality.write(dest,results)
    quality.require(len(results)==18 and all(sleeve_review.valid(r['review']) for r in results.values()),
                    'One or more sleeve checks failed')


if __name__=='__main__':
    run()
