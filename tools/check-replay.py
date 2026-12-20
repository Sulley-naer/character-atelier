"""Run a disposable Blender integration test for localized roughness edits and replay."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BLENDER = os.getenv('BLENDER_EXE') or shutil.which('blender')
FIXTURE = """
import bpy as b
from pathlib import Path
b.ops.wm.read_factory_settings(use_empty=True)
m=b.data.materials.new('Trim')
m.use_nodes=True
socket=m.node_tree.nodes['Principled BSDF'].inputs['Roughness']
socket.default_value=.12
for name,x in [('Cuff.L',1),('Cuff.R',-1),('Belt',0)]:
    b.ops.mesh.primitive_cube_add(size=.4,location=(x,0,0))
    o=b.context.object
    o.name=name
    o.data.materials.append(m)
def save(name):
    b.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/(name+'.blend')))
save('base')
a=b.context.scene.objects
for o in a:
    o.location.x+=7
save('translated')
a['Cuff.L'].location.x,a['Cuff.R'].location.x=6,8
save('swapped')
a['Cuff.L'].location.x,a['Cuff.R'].location.x=8,6
socket.default_value=.42
save('conflict')
"""


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(folder, out, *args, blocked=False):
    cmd=[sys.executable,'-B','-X','utf8',str(ROOT/'scripts'/'atelier.py'),*args,'--out',out]
    result=subprocess.run(cmd,cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    check((result.returncode!=0)==blocked,result.stdout.decode('utf8','replace')[-1500:])
    check((folder/out/'candidate.blend').exists()!=blocked, 'Unexpected candidate in '+out)


def main():
    check(BLENDER,'Set BLENDER_EXE or put Blender on PATH')
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        subprocess.run([BLENDER,'-b','--factory-startup','--disable-autoexec','--python-exit-code','1',
                        '--python-expr',FIXTURE],cwd=folder,check=True)
        def read(name):
            return json.loads((folder/name).read_text('utf8'))
        def hashes():
            return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.glob('*.blend')}
        before=hashes()
        scope=dict(operation='finish',source_sha256=before['base.blend'],target='Cuff.L',slot=0,roughness=.72)
        (folder/'task.json').write_text(json.dumps(dict(request_id='fixture',selected_rules=['F08'],
                                                        edit_scope=scope)),encoding='utf8')
        for side in ('R','L'):
            run(folder,'edit'+side,'finish','base.blend','--task','task.json','--roughness','.72',
                '--target','Cuff.'+side,blocked=side=='R')
        candidate='editL/candidate.blend'
        run(folder,'undo','undo-finish',candidate,'--change','editL')
        check(read('undo/reopened.json')==read('editL/inventory.json'),'Undo changed inventory')
        for name in ('translated','swapped','conflict'):
            run(folder,name,'replay',name+'.blend','--target','Cuff.L','--base','base.blend',
                '--edit',candidate,blocked=name!='translated')
            review=read(name+'/review.json')
            if name=='translated':
                check(review['field_check']==review['placement_check']=='pass','Rigid translation rejected')
                data=read(name+'/reopened.json')
                values=[data['materials'][data['objects'][n]['slots'][0]]['roughness']
                        for n in ('Cuff.L','Cuff.R','Belt')]
                check(values==[.72,.12,.12],'Unexpected edit scope')
            else:
                expected='Target moved' if name=='swapped' else 'material changed'
                check(review['field_check']=='blocked' and expected in review['reason'],review)
        check(before==hashes(),'An input was changed')
        print('PASS: scope, shared slot, undo, translation, side swap, conflicting material, unchanged inputs')


if __name__=='__main__':
    main()
