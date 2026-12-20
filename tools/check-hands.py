"""Check the full hand parameter cube on real skinned and sculpted bodies."""
import sys
from itertools import product
from pathlib import Path
import bpy

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import clay
import design
import figure
import formwork
import hand_review
import quality
import sample
import sculpt_review


def cases():
    for name in ('kohaku','itsuki'):
        yield name,design.validate(quality.read(root/'references'/(name+'-140.json')))
    for i,combo in enumerate(product((0,1),repeat=len(design.HAND_FORM))):
        a,b,c,d,e=combo
        detail={k:design.HAND_FORM[k][j] for k,j in zip(design.HAND_FORM,combo)}
        yield f'case-{i:02}',design.validate(dict(
            name='Hand',style='anime',request='Check',inferred='Limits',hand_form=detail,
            heads=(6.8,8.)[b^c],height_cm=(150,195)[d^e],width_scale=(.93,1.10)[a^d],
            physique={'hands':(.90,1.15)[c^e],'reach':(.93,1.08)[a^b]},
            relief={'hands':(.68,1.22)[b^d],'nails':(.65,1.18)[a^e]}))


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
        for block in (bpy.data.collections,bpy.data.meshes,bpy.data.armatures,
                      bpy.data.materials,bpy.data.actions):
            for item in list(block):
                if not item.users or block==bpy.data.collections:
                    block.remove(item)
        for key in ('Stocking','skin'):
            sample.material(key,'777777')
        figure.rig(card)
        body=formwork.body(card)
        scene.frame_set(1)
        result=results[name]=dict(card=card)
        result['review']=hand_review.check(scene,card)
        result['open']=sculpt_review.contacts(body,[])['hits']
        scene.frame_set(23)
        result['wave']=sculpt_review.contacts(body,[])['hits']
        scene.frame_set(1)
        clay.curl(body.find_armature(),True)
        result['grip']=sculpt_review.contacts(body,[])['hits']
        print(name,result['review']['blockers'],{k:v for k,v in result.items()
              if k not in ('card','review') and v},flush=True)
    quality.write(dest,results)
    quality.require(len(results)==34 and all(hand_review.valid(r['review']) and not r[k]
                                             for r in results.values()
                                             for k in ('open','wave','grip')),
                    'One or more hand checks failed')


if __name__=='__main__':
    run()
