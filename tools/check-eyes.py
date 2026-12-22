"""Generate four extreme proportions and check the actual Q eyelid meshes in Blender."""
from itertools import product
from pathlib import Path
import subprocess
import sys

scripts=Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(scripts))
import quality
import blink_review


def main(folder):
    folder=folder.resolve()
    if folder.is_relative_to(scripts.parent):
        raise ValueError('Use a new directory outside the skill')
    folder.mkdir(parents=True,exist_ok=False)
    cases={}
    for (head,eye),hair in zip(product([.76,1.06],[.88,1.10]),['bob','crop','buns','cascade']):
        template={'crop':'ren','buns':'sora'}.get(hair,'claude')
        card=quality.read(scripts.parent/'references'/(template+'.json'))
        card.update(head_scale=head,eye_scale=eye,hair=hair)
        design=folder/(hair+'.json')
        quality.write(design,card)
        out=folder/hair
        subprocess.run([sys.executable,'-B','-X','utf8',str(scripts/'atelier.py'),'create','--example',str(design),
                        '--out',str(out),'--no-render'],check=True)
        evidence=quality.read(out/'clay.json')
        if (evidence['geometry']['status']!='pass' or evidence['blink_geometry']['status']!='pass'
                or blink_review.issues(evidence['blink_geometry']) or quality.state(out)['evidence_ready']):
            raise ValueError('Bad geometry, eye samples or review state '+hair)
        cases[hair]=dict(head=head,eye=eye,frames=len(evidence['blink_geometry']['frames']))
    quality.write(folder/'checks.json',cases)
    print('Passed',len(cases),'extreme chibi builds')


if __name__=='__main__':
    main(Path(sys.argv[1]))
