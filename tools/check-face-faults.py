"""Faults apply only to the worker's in-memory copy of a saved Atelier master."""
import sys,json
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import quality,face_review


def exercise(path,out):
    before=quality.digest(path)
    results={}
    for fault in ('clean','hide_lower','mute_upper','slide_mute','slide_warp','lash_flat','lash_lift',
                  'slide_late','move_corner','mouth_ink','lip_flat','nose_flat','chin_flat','blink_frozen'):
        bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False,load_ui=False)
        scene=bpy.context.scene
        card=json.loads(scene['design'])
        head=.01*card['height_cm']/card['heads']
        origin=card['heads']-1
        face=scene.objects['SM_Face']
        lower=scene.objects['SM_LowerRim.L']
        upper=scene.objects['SM_UpperRim.R']
        lash=scene.objects['SM_Lash.R']
        def key(o,name='Blink'):
            return o.data.shape_keys.key_blocks[name]
        if fault=='hide_lower':
            lower.hide_render=True
        if fault=='mute_upper':
            key(upper).mute=True
        if fault=='slide_mute':
            key(upper,'SlideEarly').mute=True
        if fault=='slide_warp':
            for p in key(upper,'SlideEarly').data:
                p.co.y+=.018*head
        if fault=='slide_late':
            k=key(lash,'SlideLate')
            k.value=.85
            k.keyframe_insert('value',frame=16)
            k.value=.35
            k.keyframe_insert('value',frame=18)
        if fault=='lash_flat':
            for i,p in enumerate(key(lash).data):
                if i%12==6:
                    p.co.y=key(lash).data[i-6].co.y
        if fault=='lash_lift':
            lash.location.y-=.03*head
        if fault=='move_corner':
            key(lower).data[0].co.x+=.035*head
        if fault=='mouth_ink':
            scene.objects['SM_Mouth'].location.y-=.017*head
        if fault in ('lip_flat','chin_flat','nose_flat'):
            low,high={'lip_flat':(.118,.207),'chin_flat':(.011,.106),'nose_flat':(.242,.315)}[fault]
            for p in face.data.vertices:
                x,y,z=p.co/head
                if y<-.22 and abs(x)<.077 and low<z-origin<high:
                    p.co.y=-.35*head
            face.data.update()
        if fault=='blink_frozen':
            k=key(lower)
            base=lower.data.shape_keys.key_blocks['Basis']
            for i,p in enumerate(k.data):
                p.co=base.data[i].co
        scene.frame_set(23,subframe=.25)
        report=face_review.measure(scene,card)
        assert scene.frame_current==23 and scene.frame_subframe==.25
        assert bool(report['blockers'])==(fault!='clean'),(fault,report['blockers'][:4])
        results[fault]=report['blockers'][:3]
        print(fault,'ok',flush=True)
    assert quality.digest(path)==before
    quality.write(out,results)


if __name__=='__main__':
    p,r=sys.argv[sys.argv.index('--')+1:]
    exercise(Path(p),Path(r))
