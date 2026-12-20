"""Verify detection of real geometry faults on private in-memory Blender data."""
from pathlib import Path
import json
import sys
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import bob_review
import quality


def check(folder):
    model=folder/'character.blend'
    before=quality.digest(model)
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    card=json.loads(scene['design'])
    def measurement():
        bpy.context.view_layer.update()
        return bob_review.check(scene.objects,card)
    original=measurement()
    quality.require(bob_review.valid(original),'Expected a complete layered bob')
    if (folder/'clay.json').exists():
        quality.require(original==quality.read(folder/'clay.json')['bob_layers'],'White measurements changed')
    detected={}
    def fault(key):
        result=measurement()
        quality.require(not bob_review.valid(result) and result['blockers'],'Missed '+key)
        detected[key]=result['blockers']
    lock=scene.objects['SM_Feather.L.001']
    pos=lock.location.copy()
    lock.location.z+=.35
    fault('floating')
    lock.location=pos
    lock.hide_render=True
    fault('missing')
    lock.hide_render=False
    other=scene.objects['SM_Temple.R']
    tag=other['atelier_bob']
    other['atelier_bob']='core'
    fault('classification')
    other['atelier_bob']=tag
    group=other.vertex_groups['head']
    group.remove([1])
    fault('unbound')
    group.add([1],1.,'REPLACE')
    target=scene.objects['SM_BackLock.R.005']
    real=target.data
    try:
        target.data=scene.objects['SM_BackLock.R'].data
        fault('shared')
    finally:
        target.data=real
    def transform(ob,start,end,fn,label):
        # Updating a Blender mesh can invalidate previously obtained vertex
        # references. Use a disposable datablock for each fault.
        source=ob.data
        scratch=source.copy()
        try:
            ob.data=scratch
            vertices=list(scratch.vertices)[start:end]
            centre=sum((v.co for v in vertices),Vector())/len(vertices)
            for v in vertices:
                v.co=fn(v.co,centre)
            scratch.update()
            fault(label)
        finally:
            ob.data=source
            bpy.data.meshes.remove(scratch)
        quality.require(measurement()==original,'In-memory state changed after '+label)
    width=target['atelier_section']
    transform(target,-width,None,lambda p,c:c+24*(p-c),'blunt')
    transform(target,width*21,width*22,lambda p,c:p+Vector((0,0,.026)),'reversal')
    transform(target,width*21,width*22,lambda p,c:p+Vector((0,.08,0)),'kink')
    transform(target,0,width,lambda p,c:p+Vector((0,0,.03)),'root')
    restored=measurement()
    quality.require(len(detected)==9 and before==quality.digest(model)
                    and original==restored,'Model or measurement changed')
    print(folder.name,len(detected),'faults detected',flush=True)
    return dict(source=before,faults=detected)


if __name__=='__main__':
    if not bpy.app.background or not {'--factory-startup','--disable-autoexec'}<=set(sys.argv):
        raise RuntimeError('Use an isolated Blender worker')
    args=[Path(v).resolve() for v in sys.argv[sys.argv.index('--')+1:]]
    dest=args.pop(0)
    quality.require(args and not dest.exists() and not any(dest.is_relative_to(p) for p in args),
                    'Provide a fresh external result path, then the white model folders')
    quality.write(dest,{p.name:check(p) for p in args})
