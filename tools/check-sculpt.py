"""Check a 0.9 white model and inject faults in memory. Run with Blender -b -P ... -- REVIEW."""
import json
from pathlib import Path
import struct
import sys
import tempfile

import bpy
import numpy as np

SCRIPTS=Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(SCRIPTS))
import construction_review
import highform
import quality
import sculpt_review


def check(value,message):
    if not value:
        raise ValueError(message)


def buffers(path):
    """Read just the packed scalar/vec3 accessors emitted by export_pair."""
    with path.open('rb') as stream:
        magic,ver,length,size,kind=struct.unpack('<4sIII4s',stream.read(20))
        check(magic==b'glTF' and ver==2 and kind==b'JSON' and path.stat().st_size==length,'GLB header')
        doc=json.loads(stream.read(size))
        byte_count,kind=struct.unpack('<I4s',stream.read(8))
        check(kind==b'BIN\0' and byte_count+size+28==length,'GLB length')
        data=stream.read()
    check(doc['buffers']==[{'byteLength':len(data)}],'Expected one internal buffer')
    check('skins' not in doc and 'animations' not in doc,'Expected a static foundation')
    mesh=doc['meshes'][0]
    check(mesh['weights']==[0.] and mesh['extras']['targetNames']==['Smooth'],'Missing reference')
    check(mesh['primitives']==[dict(indices=0,attributes=dict(POSITION=1,NORMAL=2),
                                   targets=[dict(POSITION=3,NORMAL=4)])],'Unexpected layout')
    arrays=[]
    for i,desc in enumerate(doc['accessors']):
        view=doc['bufferViews'][desc['bufferView']]
        dtype,width=('<f4',3) if i else ('<u4',1)
        check(desc['componentType']==(5126 if i else 5125) and desc['type']==('VEC3' if i else 'SCALAR'),
              'Incorrect accessor type')
        check(view['buffer']==0 and view['byteLength']==4*width*desc['count'],'Incorrect view length')
        array=np.frombuffer(data,dtype,count=desc['count']*width,offset=view['byteOffset'])
        check(np.isfinite(array).all(),'Invalid geometry')
        arrays.append(array.reshape(-1,width))
    check(len(arrays)==5,'Missing accessor')
    return arrays


def run(folder):
    state=quality.state(folder)
    check(state['evidence_ready'] and state['technical']=='pass','Use a rendered --diagnostics folder')
    master=Path(state['source'])
    info=quality.read(folder/'clay.json')
    stats=info['relief']
    expected=folder/'sculpt.glb'
    check(stats['status']=='pass' and expected.is_file(),'Missing sculpture')

    def load():
        bpy.ops.wm.open_mainfile(filepath=str(master),load_ui=False,use_scripts=False)
        scene=bpy.context.scene
        check(scene.get('atelier_clay')==1,'Use a white model')
        scene.frame_set(1)
        return scene.objects['SM_Body'],[o for o in scene.objects if o.get('atelier_role')]

    body,parts=load()
    check(sculpt_review.valid_stack(body),'Invalid sculpt stack')
    with tempfile.TemporaryDirectory() as folder_name:
        fresh=Path(folder_name)/'sculpt.glb'
        measured=sculpt_review.measure(body,fresh)
        for key in ('cage','low','high','levels','face_sets','topology_match','moved','preview'):
            check(stats[key]==measured[key],'Different reopened data '+key)
        for name,row in stats['regions'].items():
            check(row['samples']==measured['regions'][name]['samples'] and
                  abs(row['rms_mm']-measured['regions'][name]['rms_mm'])<.00001,'Different region '+name)
        old=buffers(expected)
        new=buffers(fresh)
        check(np.array_equal(old[0],new[0]),'Triangle order changed')
        # Stored Multires and the temporary, freshly subdivided reference
        # have different repeatability. Test positions in metres and normals
        # separately. A float32 ulp at this scale is about 0.00012 mm.
        for i,eps in enumerate((1e-7,1e-4,1e-6,.002),1):
            delta=float(np.max(np.linalg.norm(old[i]-new[i],axis=1)))
            check(delta<=eps,f'Surface field {i} deviated by {delta:g}')
            print('Maximum vector difference',i,delta,flush=True)
        moved=np.linalg.norm(old[3],axis=1)*1000
        check(len(moved)==stats['high'] and np.count_nonzero(moved>.03)==stats['moved'],
              'Static preview does not reproduce the displacements')
        check(abs(float(np.max(moved))-stats['peak_mm'])<1e-5,'Different peak')
        del old,new
    record=body['atelier_sculpt_record']
    body.modifiers.remove(body.modifiers[0])
    highform.add_levels(body).levels=1
    check(body['atelier_sculpt_record']==record and sculpt_review.valid_stack(body),'Invalid empty fixture')
    empty=sculpt_review.Review(parts,None).data
    check('missing_displacements' in empty['blockers'] and empty['moved']==0,'Accepted empty grids')
    body.modifiers[0].render_levels=2
    check('unexpected_multires_stack' in sculpt_review.Review(parts,None).data['blockers'],
          'Accepted a different render level')
    body,parts=load()
    scene=bpy.context.scene
    scene.objects['SM_Sleeve.L'].location.x+=.004
    scene.objects['SM_Front.R'].location.y+=.029
    bpy.context.view_layer.update()
    damaged=construction_review.Inspection(list(scene.objects),json.loads(scene['design']))
    damaged.check('rest')
    pose=damaged.data['poses']['rest']
    check(pose['armholes']['L']['max_mm']>3.95 and pose['hits'] and
          ['rest','check_armhole_gaps'] in damaged.data['blockers'],'Damaged seam missed')
    check(sculpt_review.contacts(body,[o for o in parts if o!=body])['hits'],'High intersections missed')
    check(quality.state(folder)==state,'Input changed')
    print('Atelier sculpture verified',folder.name,stats['high'],stats['moved'],
          'Faults detected: empty grids, wrong level, sleeve gap and intersections',flush=True)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    check(args,'Provide at least one reviewed folder')
    for path in args:
        run(Path(path).resolve())
