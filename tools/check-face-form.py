"""Facial extremes, real mesh checks and expression-free UVs in a clean Blender."""
from pathlib import Path
import sys,json,random
import bpy
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import design,face_review,blink_review,uvmap,sculpt,figure,sample

def candidates():
    rand=random.Random(40519)
    for j in range(26):
        c=design.validate(json.loads((root/'references'/('kohaku-110.json' if j%2==0 else 'itsuki-110.json')).read_text('utf8')))
        if j>=2:
            for key,limits in [('identity',design.IDENTITY),('sculpt',design.SCULPT),
                               ('portrait',design.PORTRAIT),('face_form',design.FACE_FORM)]:
                for name,span in limits.items():
                    if j<4:
                        if key!='face_form':
                            continue
                        val=span[j%2]
                    elif j<6:
                        val=span[j%2]
                    elif j<16:
                        val=rand.choice(span)
                    else:
                        val=rand.uniform(*span)
                    c[key][name]=val
            c['expression']='smile' if j%4 in (1,2) else 'quiet'
            c['eye_scale']=(.9,1.06)[j%2]
            c['height_cm']=(150,195)[j%2]
            c['heads']=(6.8,8.)[j%2]
        yield j,design.validate(c)


def head(c):
    s=bpy.context.scene
    for ob in list(s.objects):
        bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)
    s.frame_set(1)
    s['atelier_clay']=1
    s['design']=json.dumps(c)
    for key,col in dict(c['palette'],Ink='211934',Ivory='FFFEFA',Lip='9A3B46',rose='EE8A88').items():
        sample.material(key,col)
    figure.rig(c)
    sculpt.portrait_mesh(c)
    figure.fit(c)
    s.frame_set(1)
    return s


def main(dest):
    with dest.open('x',encoding='utf8') as log:
        for j,card in candidates():
            s=head(card)
            measure=face_review.measure(s,card)
            blink=blink_review.measure(s)
            uv={name:uvmap.build(s.objects[name],fit_face=True)
                for name in sorted(face_review.PARTS|{'SM_Face','SM_Mouth','SM_Lip','SM_Nose'})}
            errors=measure['blockers']+blink['blockers']
            row=dict(index=j,card=card,sculpt=measure,eye=blink,uv=uv,errors=errors)
            log.write(json.dumps(row,ensure_ascii=False)+'\n')
            log.flush()
            print(j,errors[:4] or 'ok',flush=True)
    failed=[r['index'] for r in map(json.loads,dest.read_text('utf8').splitlines()) if r['errors']]
    if failed:
        raise ValueError('Facial failures '+str(failed))


if __name__=='__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]))
