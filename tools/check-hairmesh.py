"""Run with system Python and BLENDER_EXE. Requires the local HairMesh 1.2.0 extension."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from hair_adapter import ADDON, digest, read


def change(folder):
    import bpy
    from bl_ext.user_default.hairmesh.blender import session, live
    from bl_ext.user_default.hairmesh.core import scene, hairmesh_io
    ctx = bpy.context
    bpy.ops.wm.open_mainfile(filepath=str(folder/'a/guides.blend'), load_ui=False, use_scripts=False)
    root = session.find_root(ctx)
    p = session.get_project(root)
    assert root and not p.conv
    c = p.curves()[0]
    c.anchors[2].pos.x += .008
    c.dirty = True
    p.rev += 1
    scene.settle(p)
    session.save_project(root, p)
    live.update(ctx, root)
    hairmesh_io.write_project(str(folder/'adjusted.hairmesh'), p)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.object.armature_add(location=(.2,0,0))
    ctx.object.name = 'Rig'
    bpy.ops.mesh.primitive_cube_add(size=.14, location=(.09,-.09,1.4))
    ctx.object.name = 'Sleeve'
    ctx.object.keyframe_insert('location', frame=1)
    ctx.object.location.x = .8
    ctx.object.keyframe_insert('location', frame=2)
    ctx.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'target.blend'))


def verify(folder):
    import copy
    exe = os.environ['BLENDER_EXE']
    card = read(ROOT/'references/hairmesh-wave.json')
    second = copy.deepcopy(card['locks'][0])
    second['name'] = 'Second'
    for edge in ('left','right'):
        for pt in second[edge]:
            pt[0] -= .23
    card['locks'].append(second)
    src = folder/'sample.json'
    src.write_text(json.dumps(card), 'utf8')
    binding = folder/'bind.json'
    binding.write_text(json.dumps(dict(rig='Rig',chains={g['name']:[[0,'Bone']] for g in card['locks']})), 'utf8')

    def run(name, source, *extra, cmd='hairmesh', fail=False):
        dest = folder/name
        result = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(ROOT/'scripts/atelier.py'),
                                 cmd, str(source), '--out', str(dest), *map(str, extra)],
                                capture_output=True, text=True, encoding='utf8')
        assert (result.returncode != 0) == fail, (result.stdout[-320:],result.stderr[-1200:])
        return dest

    a = run('a',src)
    baseline = {p:digest(p) for p in a.iterdir()}
    subprocess.run([exe, '-b', '--factory-startup', '--disable-autoexec', '--addons', ADDON,
                    '--python-exit-code','1','-P',str(Path(__file__).resolve()),'--',str(folder)],check=True)
    b = run('b', a/'guides.hairmesh')
    c = run('c', folder/'adjusted.hairmesh')
    x,y,z = [read(d/'reopened.json')['meshes'] for d in [a,b,c]]
    assert x == y and x['Second'] == z['Second'] and x['Side wave'] != z['Side wave']
    scale = run('scaled', a/'guides.hairmesh', '--scale', .5)
    assert read(scale/'hair-report.json')['scale'] == .5
    scaled = read(scale/'reopened.json')['meshes']
    assert all(scaled[k]['sha256'] != v['sha256'] and scaled[k]['faces'] == v['faces'] for k,v in x.items())
    assert baseline == {p:digest(p) for p in a.iterdir()}
    assert read(c/'hair-report.json')['visual'] == 'pending'
    d = run('d', src,'--target',folder/'target.blend','--bind',binding)
    assert read(d/'hair-report.json')['bound']
    result = run('test', d/'baked.blend','--against','Sleeve','--frames',1,2,cmd='haircheck',fail=True)
    sample = read(result/'hair-check.json')['samples']
    assert sample['1'][0]['lock'] == 'Side wave' and not sample['2']
    run('pass', d/'baked.blend','--against','Sleeve','--frames',2,cmd='haircheck')
    run('again', src,'--target',d/'baked.blend','--bind',binding,fail=True)
    print('PASS: reopened guides, rebake, unit scale, one-lock edit, binding, collision, clearance and duplicate guard')


if __name__ == '__main__':
    if '--' in sys.argv:
        change(Path(sys.argv[-1]))
    else:
        with tempfile.TemporaryDirectory() as folder:
            verify(Path(folder))
