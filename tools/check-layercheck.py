"""Make a tiny private fixture and exercise the public CLI, including bad input.

Run with ordinary Python and BLENDER_EXE. No external model is needed.
"""
from pathlib import Path
import sys,os,subprocess,tempfile,json,hashlib,shutil

root=Path(__file__).resolve().parents[1]


def fixture():
    import bpy
    if not bpy.app.background or not {'--factory-startup','--disable-autoexec'}<=set(sys.argv):
        raise ValueError('Run outside the Blender GUI')
    dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    if dest.exists() or dest.is_relative_to(root):
        raise ValueError('Use a fresh external fixture')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.unit_settings.system='METRIC'
    s.unit_settings.scale_length=.01
    s.frame_start,s.frame_end=1,3
    s.frame_set(3)

    def obj(name,verts):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(verts,[],[(i,i+1,i+2) for i in range(0,len(verts),3)])
        mesh.update()
        ob=bpy.data.objects.new(name,mesh)
        s.collection.objects.link(ob)
        ob.location.x=3
        return ob

    flat=[(-.45,-.45,0),(.45,-.45,0),(0,.45,0)]
    upright=[(0,-.2,-.4),(0,-.2,.4),(0,.2,.1)]
    obj('固定',flat)
    obj('自交',flat+upright)
    obj('隐藏',flat).hide_render=True
    obj('退化',[(0,0,0),(1,0,0),(2,0,0)])
    ob=obj('摆动',[(x-1,y,z) for x,y,z in upright])
    ob.shape_key_add(name='Basis')
    key=ob.shape_key_add(name='slide')
    for v in key.data:
        v.co.x+=2
    for i,value in ((1,0.),(2,1.),(3,1.)):
        key.value=value
        key.keyframe_insert('value',frame=i)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)


def run():
    exe=os.environ.get('BLENDER_EXE') or shutil.which('blender')
    if not exe:
        raise RuntimeError('Set BLENDER_EXE first')
    with tempfile.TemporaryDirectory(prefix='atelier-layer-') as temp:
        wd=Path(temp)
        src=wd/'移动裁片.blend'
        subprocess.run([exe,'-b','--factory-startup','--disable-autoexec','-t','2','--python-exit-code','1',
                        '-P',str(Path(__file__).resolve()),'--',str(src)],check=True,timeout=90)
        sha=lambda:hashlib.sha256(src.read_bytes()).hexdigest()
        digest=sha()

        def launch(tag,*flags,refuse=False):
            dest=wd/tag
            args=[sys.executable,'-X','utf8','-B',str(root/'scripts/atelier.py'),'layercheck',str(src),
                  '--out',str(dest),*flags]
            res=subprocess.run(args,capture_output=True,timeout=120)
            assert sha()==digest and not (wd/'移动裁片.blend1').exists()
            if refuse:
                assert res.returncode and not (dest/'layers.json').exists(),tag
                print(tag,'refused')
                return
            if not (dest/'index.html').is_file():
                raise RuntimeError(res.stderr.decode('utf8','replace')[-1400:])
            d=json.loads((dest/'layers.json').read_text('utf8'))
            assert d['source_sha256']==digest and abs(d['scale_mm_per_unit']-10)<1e-5
            assert res.returncode==(0 if d['status']=='clear' else 2)
            print(tag,d['status'])
            return d['samples']

        flags=['--mesh','固定','--against','摆动','--pairs-only']
        assert all(not row['hits'] for row in launch('整帧',*flags,'--range','1','3'))
        rows=launch('子帧',*flags,'--frames','2','1','1.5')
        assert [r['frame'] for r in rows if r['hits']]==[1.5]
        hit=rows[1]['hits'][0]
        assert hit['objects']==['固定','摆动'] and hit['triangle_pairs']==1
        assert abs(hit['approximate_center_mm'][0]-30)<.001
        hit=launch('自身','--mesh','自交','--frames','1')[0]['hits']
        assert len(hit)==1 and hit[0]['objects']==['自交','自交']
        for name in ('隐藏','退化','缺失'):
            launch(name,'--mesh',name,'--frames','1',refuse=True)
        launch('越界','--mesh','固定','--frames','3.5',refuse=True)


if __name__=='__main__':
    if '--factory-startup' in sys.argv:
        fixture()
    else:
        run()
