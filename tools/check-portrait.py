"""Reopen an Atelier portrait and detect displaced geometry in memory only."""
from pathlib import Path
import json
import sys
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import portrait_review
import quality


def examine(folder):
    src=folder/'character.blend'
    before=quality.digest(src)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    card=json.loads(scene['design'])
    quality.require('portrait' in card and card['pin']!='none','Use a portrait with the crescent')
    def run(**updates):
        return portrait_review.check(scene.objects,dict(card,**updates))
    test=run()
    quality.require(test['status']=='pass','Unmodified model failed '+str(test))
    if (folder/'clay.json').is_file():
        quality.require(test==quality.read(folder/'clay.json')['portrait'],'Different neutral measurement')
    quality.require(run(pin='right' if card['pin']=='left' else 'left')['status']=='fail','Missed side')
    for name,shift in [('SM_PinPost',-.05),('SM_Crescent',.041),('SM_Iris.L',.01),('SM_Pupil.R',-.009)]:
        part=scene.objects[name]
        loc=part.location.copy()
        try:
            part.location.y+=shift
            bpy.context.view_layer.update()
            changed=run()
            quality.require(changed['status']=='fail','Missed misaligned '+name)
        finally:
            part.location=loc
            bpy.context.view_layer.update()
    quality.require(run()==test and before==quality.digest(src),'Source or measurement changed')
    print(folder.name,'passed, detected 5 portrait faults',flush=True)


if __name__=='__main__':
    if not bpy.app.background or not {'--factory-startup','--disable-autoexec'}<=set(sys.argv):
        raise RuntimeError('Use isolated Blender')
    for folder in sys.argv[sys.argv.index('--')+1:]:
        examine(Path(folder).resolve())
