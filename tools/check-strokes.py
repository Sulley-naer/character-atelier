"""Exercise expression strokes on isolated heads, preserving the supplied masters."""
from pathlib import Path
import json
import runpy
import sys

base=Path(__file__).resolve().parent
suite=runpy.run_path(str(base/'check-face-form.py'))
import face_review
import performance
import envelopes


def run(dest):
    problems=[]
    control=envelopes.envelopes(49,[0]*49,[0]*49,24)
    with dest.open('x',encoding='utf8') as out:
        for index,card in suite['candidates']():
            scene=suite['head'](card)
            targets={}
            unit=.01*card['height_cm']/card['heads']
            try:
                performance.expressions(scene,card,control,unit,targets)
                assert all(face_review.STROKES.keys()<=set(ns) for ns in targets.values())
                scene.frame_set(4,subframe=.25)
                rows=face_review.strokes(scene,card)
                assert scene.frame_current==4 and scene.frame_subframe==.25
                errors=face_review.stroke_issues(rows)
            except ValueError as err:
                rows={}
                errors=[str(err)]
            if errors:
                problems.append(index)
            print(index,errors[:4] or 'ok',flush=True)
            out.write(json.dumps(dict(index=index,strokes=rows,errors=errors),ensure_ascii=False)+'\n')
            out.flush()
    if problems:
        raise ValueError('Expression faults '+str(problems))


if __name__=='__main__':
    run(Path(sys.argv[sys.argv.index('--')+1]))
