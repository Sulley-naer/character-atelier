"""Measure the two example designs and all 32 garment control corners."""
import sys
from pathlib import Path
from itertools import product
import bpy

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import lower_review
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
    for key in ('Stocking','skin','dress','ribbon','gold','accent'):
        sample.material(key,'777777')
    figure.rig(card)
    body=formwork.body(card)
    garments.collection('08   LOWER  |  Clothing')
    if card['outfit'] in ('orbit','haori'):
        garments.skirt(card)
    else:
        garments.trousers(card)
    if 'boot_form' in card:
        import footwear
        for mat in ('Ink','boots'):
            sample.material(mat,'777777')
        garments.collection('08   LOWER  |  Boots')
        for sign,side in ((1,'.L'),(-1,'.R')):
            footwear.build(card,sign,side,card['outfit'] not in ('orbit','haori'))
    figure.fit(card)
    scene.frame_set(1)
    return body

def cases():
    for name in ('kohaku','itsuki'):
        yield name,design.validate(quality.read(root/'references'/(name+'-160.json')))
    for kind,limits,outfits in [('skirt',design.SKIRT_FORM,['orbit','haori']),
                               ('pants',design.TROUSER_FORM,['trousers','gi','courier'])]:
        for i,combo in enumerate(product((0,1),repeat=4)):
            a,b,c,d=combo
            options={key:limits[key][j] for key,j in zip(limits,combo)}
            yield f'{kind}-{i:02}',design.validate(dict(
                name='Lower',style='anime',request='Check lower body',inferred='Limits',
                lower_form=options,heads=(6.8,8.)[b^c],height_cm=(150,195)[a^d],
                width_scale=(.93,1.10)[a^b],outfit=outfits[i%len(outfits)],
                physique={'inseam':(.94,1.06)[a^d],'pelvis':(.96,1.11)[a^c],
                          'thigh':(.94,1.14)[b^d],'calf':(.90,1.16)[a^b^c],
                          'stance':(.96,1.21)[b^c^d]},
                construction={'ease':(.90,1.21)[c^a^d],'folds':(.67,1.28)[a^b^c],
                              'flare':(.95,1.17)[a^c^d]},
                silhouette={'train':(.78,1.19)[a^b^c^d]}))


if __name__=='__main__':
    if not bpy.app.background or not {'--factory-startup','--disable-autoexec'}<=set(sys.argv):
        raise RuntimeError('Use an isolated worker')
    dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    if dest.exists() or dest.is_relative_to(root):
        raise ValueError('Use a fresh external output file')
    results={}
    for label,card in cases():
        build(card)
        scene.frame_set(17,subframe=.25)
        info=lower_review.check(scene,card)
        quality.require(scene.frame_current==17 and scene.frame_subframe==.25,'Changed pose')
        results[label]=dict(card=card,review=info)
        print(label,info['status'],info['blockers'][:6],flush=True)
    quality.write(dest,results)
    quality.require(len(results)==34 and all(lower_review.valid(r['review'],r['card'])
                    for r in results.values()),'One or more lower garment checks failed')
