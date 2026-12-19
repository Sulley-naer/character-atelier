"""Validate that the attachment check catches actual animated and hidden strokes."""
import sys,json
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import quality,face_review


def test(source,target):
    before=quality.digest(source)
    results={}
    for fault,name,amount in [('control','SM_Lip',0),('nose','SM_Nose',.005),
                              ('brow','SM_Brow.L',-.021),('buried','SM_Mouth',.006),
                              ('missing','SM_Brow.R',None),('lip','SM_Lip',-.007)]:
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
        s=bpy.context.scene
        card=json.loads(s['design'])
        unit=.01*card['height_cm']/card['heads']
        ob=s.objects[name]
        if amount is None:
            ob.hide_render=True
        elif amount:
            # An isolated in-between, with both resting and peak poses intact.
            for f,y in ((3,0.),(4,amount),(5,0.)):
                ob.location.y=unit*y
                ob.keyframe_insert(data_path='location',index=1,frame=f)
        s.frame_set(9,subframe=.5)
        rows=face_review.strokes(s,card)
        messages=face_review.stroke_issues(rows)
        assert s.frame_current==9 and s.frame_subframe==.5
        if amount is None:
            assert len(messages)==49
        elif amount:
            assert len(messages)==1 and messages[0].endswith('4 '+name),messages[:3]
        else:
            assert not messages,messages[:3]
        results[fault]=dict(detected=len(messages),evidence=messages[:1])
        print(fault,len(messages),flush=True)
    assert before==quality.digest(source)
    quality.write(target,results)


if __name__=='__main__':
    source,target=map(Path,sys.argv[sys.argv.index('--')+1:])
    test(source,target)
