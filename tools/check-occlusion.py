"""Exercise real head shapes at quarter frames in a clean Blender process."""
from pathlib import Path
import sys,json,runpy
import bpy

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import design,face_review,blink_review,uvmap

fixtures=runpy.run_path(str(root/'tools/check-face-form.py'))


def cases():
    for i,card in fixtures['candidates']():
        c=design.validate(dict(card,blink_mode='occlusion'))
        if i<2:
            raw=(root/'references'/('itsuki-120.json' if i else 'kohaku-120.json')).read_text('utf8')
            assert c==design.validate(json.loads(raw))
        yield i,c


def smile_depth(scene,card):
    """Test the peak cheek motion outside the 16–22 blink interval."""
    from mathutils.bvhtree import BVHTree
    scene.frame_set(24)
    graph=bpy.context.evaluated_depsgraph_get()
    skin=scene.objects['SM_Face'].evaluated_get(graph)
    head=skin.find_armature()
    local=head.data.bones['head'].matrix_local @ (head.matrix_world @ head.pose.bones['head'].matrix).inverted()
    def pts(ob):
        mat=local @ ob.matrix_world
        return [mat @ v.co for v in ob.data.vertices]
    tree=BVHTree.FromPolygons(pts(skin),[p.vertices[:] for p in skin.data.polygons])
    row={}
    for side in 'LR':
        ob=scene.objects['SM_White.'+side].evaluated_get(graph)
        depths=[]
        for x,y,z in pts(ob):
            hit=tree.ray_cast((x,-2,z),(0.,1.,0.),4.)[0]
            assert hit is not None
            depths.append(hit.y-y)
        row[side]=min(depths)*card['heads']/(.01*card['height_cm'])
    return row


def check(target,slot,count,animated=0):
    failed=[]
    with target.open('x',encoding='utf8') as log:
        for i,c in cases():
            if i%count!=slot:
                continue
            s=fixtures['head'](c)
            strokes={}
            smile={}
            if animated:
                import performance,envelopes
                control=envelopes.envelopes(49,[0]*49,[0]*49,24)
                targets={}
                performance.expressions(s,c,control,.01*c['height_cm']/c['heads'],targets)
                assert all(face_review.STROKES.keys()<=set(names) for names in targets.values())
                strokes=face_review.strokes(s,c)
                smile=smile_depth(s,c)
            s.frame_set(12,subframe=.25)
            face=face_review.measure(s,c)
            eyes=blink_review.measure(s)
            assert s.frame_current==12 and s.frame_subframe==.25
            charts={n:uvmap.build(s.objects[n],fit_face=True)
                    for n in sorted(face_review.LAYERS)}
            errors=face['blockers']+eyes['blockers']
            if animated:
                errors+=face_review.stroke_issues(strokes)
                if min(smile.values())<.00005:
                    errors.append('Eye intersection at peak smile')
            if errors:
                failed.append(i)
            log.write(json.dumps(dict(index=i,card=c,face=face,eye=eyes,uv=charts,strokes=strokes,
                                      smile=smile,errors=errors),ensure_ascii=False)+'\n')
            log.flush()
            print(i,errors[:5] or 'ok',flush=True)
    if failed:
        raise ValueError('Lid failures '+str(failed))


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    check(Path(args[0]),*([int(k) for k in args[1:]] or [0,1]))
