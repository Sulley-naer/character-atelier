"""Backlight both heel seats in the source and freshly reimported GLB."""
from math import cos,sin,radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import boot_review as br
import surfaces
from quality import digest,read,require,write

ANGLES=(-115,-92,-27,12,47,90,133,177)
# Include the exact support plane. Sample every half micron near that
# plane and more coarsely across the surrounding half millimetre.
LEVELS=sorted({i*.0000005 for i in range(-5,14)}|{i*.00001 for i in range(-40,51)})


def scan(sole,upper,centre,a):
    t=radians(a)
    along=Vector((sin(t),-cos(t),0))
    side=Vector((cos(t),sin(t),0))
    ray=-along
    columns=holes=gaps=control=0
    for j in range(-80,81):
        pt=centre+side*(j*.00038)+along*.7
        def hit(z,offset=0.):
            src=pt+Vector((0,0,z))
            return (sole.ray_cast(src,ray,1.4)[0] is not None or
                    upper.ray_cast(src-Vector((0,0,offset)),ray,1.4)[0] is not None)
        # Ignore silhouette edges which have no heel above or below.
        if not (hit(-.002) and hit(.002)):
            continue
        columns+=1
        missing=sum(not hit(z) for z in LEVELS)
        gaps+=int(bool(missing))
        holes+=missing
        # A virtual separation of 0.35 mm must admit light in this same
        # setup. No scene vertices or transforms are changed.
        control+=int(not hit(.00015,.00035))
    return dict(columns=columns,rays=columns*len(LEVELS),open_columns=gaps,
                leaks=holes,control=control)


def check(folder):
    src=folder/'character.blend'
    glb=src.with_suffix('.glb')
    before=[digest(src),digest(glb)]
    card=read(folder/'design.json')
    unit=card['height_cm']*.01/card['heads']
    seats={}
    result={}
    for mode in ('blend','glb'):
        if mode=='blend':
            bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
            scene=bpy.context.scene
            scene.frame_set(scene.frame_start)
        else:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            require(bpy.ops.import_scene.gltf(filepath=str(glb))=={'FINISHED'},'GLB import failed')
            bpy.context.scene.frame_set(round(bpy.data.actions[0].frame_range[0]))
        objs=surfaces.meshes()
        deps=bpy.context.evaluated_depsgraph_get()
        result[mode]={}
        for side in 'LR':
            sole,upper=[objs['SM_'+name+'.'+side] for name in ('Sole','Shoe')]
            xyz=br.grid(sole,deps,(-1,))
            if mode=='blend':
                section=xyz.reshape(br.SOLE_STEPS+1,br.SECTION,3)
                seats[side]=Vector((section[60,:,0].mean(),.106*unit,section[-1,:,2].max()))
            a=br.tree(sole,deps,xyz)[0]
            b=br.tree(upper,deps,br.grid(upper,deps,(-1,)))[0]
            views=result[mode][side]={str(k):scan(a,b,seats[side],k) for k in ANGLES}
            print(folder.name,mode,side,'rays',sum(v['rays'] for v in views.values()),
                  'leaks',sum(v['leaks'] for v in views.values()),
                  'control',sum(v['control'] for v in views.values()),flush=True)
    require(before==[digest(src),digest(glb)],'Source changed')
    return dict(blend_sha256=before[0],glb_sha256=before[1],views=result)


def valid(rec):
    for group in rec['views'].values():
        for views in group.values():
            if (any(v['columns']<60 or v['leaks'] for v in views.values())
                    or views['-92']['control']<20):
                return False
    return True


if __name__=='__main__':
    require(bpy.app.background and {'--factory-startup','--disable-autoexec'}<=set(sys.argv),
            'Run in factory background mode')
    out,*folders=[Path(x).resolve() for x in sys.argv[sys.argv.index('--')+1:]]
    require(folders and len({p.name for p in folders})==len(folders) and not out.exists()
            and not out.is_relative_to(root) and not any(out.is_relative_to(p) for p in folders),
            'Use distinct source folders and a new external output')
    results={d.name:check(d) for d in folders}
    write(out,results)
    require(all(valid(rec) for rec in results.values()),'Open heel seam or insensitive control')
