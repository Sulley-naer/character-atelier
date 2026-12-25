"""Exercise the installed Sculta CLI and real Blender on an isolated rigged fixture.

Run with ordinary Python, BLENDER_EXE and the same Sculta configuration as atelier.py.
No user input, downloads, persistent fixture files or artist approvals.
"""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]


def require(ok,message):
    if not ok:
        raise RuntimeError(message)


def fixture():
    import bpy
    require(bpy.app.background and {'--factory-startup','--disable-autoexec'}<=set(sys.argv),
            'Expected an isolated Blender worker')
    dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    require(not dest.exists() and not dest.is_relative_to(ROOT),'Expected a fresh fixture directory')
    dest.mkdir()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.object.armature_add()
    rig=bpy.context.object
    rig.name='Rig'
    rig.data.bones[0].name='Waist'
    for name,pos,scale in [('Body',(0,0,.47),(.27,.16,.45)),('Head',(0,0,1.08),(.23,.21,.22)),
                           ('Nose',(0,-.20,1.06),(.045,.05,.04))]:
        bpy.ops.mesh.primitive_uv_sphere_add(location=pos)
        bpy.context.object.name=name
        bpy.context.object.scale=scale
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/'missing.blend'))
    for x,z,w,h in [(0,.028,.128,.016),(0,-.028,.128,.016),(-.054,0,.02,.04),(.054,0,.02,.04)]:
        bpy.ops.mesh.primitive_cube_add(size=1,location=(x,-.165,.47+z))
        bpy.context.object.dimensions=(w,.018,h)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/'reference.blend'))


def run(d):
    exe=os.environ.get('BLENDER_EXE') or shutil.which('blender')
    require(exe,'Set BLENDER_EXE')
    scripts=ROOT/'scripts'
    sys.path.insert(0,str(scripts))
    from blender_slot import run_blender
    import quality as q

    def call(*args,script='atelier.py',reject=None):
        result=subprocess.run([sys.executable,'-B','-X','utf8',scripts/script,*args],cwd=d,
                              capture_output=True,encoding='utf8',errors='replace',timeout=600)
        output=result.stdout+result.stderr
        if reject:
            require(result.returncode!=0 and reject in output,output[-2500:] or 'Expected rejection')
        else:
            require(result.returncode==0,output[-2500:])
            if args[0]=='sculta':
                return json.loads(result.stdout)

    call('sculta','doctor')
    run_blender(exe,['-t','2','-P',Path(__file__).resolve(),'--',d/'fixture'],
                cwd=d,check=True,timeout=120)
    source=d/'fixture/missing.blend'
    original=q.digest(source)
    render=['--size','256','--samples','2','--face-object','Head']
    call('clay','fixture/reference.blend',*render,'--out','reference')
    call('clay',source,*render,'--ref','front=reference/front.png','--ref','side=reference/side.png',
         '--ref','back=reference/back.png','--out','base')
    sample=ROOT/'references/sculta-clasp.json'
    recipe=q.read(sample)
    name=recipe['object']
    recipe['pipe']='box(128,18,72) | cut(box(88,32,40))'
    q.write(d/'square.json',recipe)
    from test_threeview import sample_notes
    def fixture_plan(folder,kind,before,issue,action,protect,visible=None):
        notes=sample_notes(d/folder,dict(part=name,basis='front',kind=kind,before=before,
                                         issue=issue,action=action,protect=protect,visible=visible))
        q.write(d/(kind+'-notes.json'),notes)
        call('review',folder,'--notes',kind+'-notes.json','--out',kind,script='threeview.py')
        allowed=['--allow-object',name] if visible else []
        call('plan',folder,'--review',kind+'/issues.json','--pick','1',*allowed,
             '--out',kind+'.json',script='threeview.py')
    fixture_plan('base','restore',dict(front='参考腰扣有开孔，正面白模缺少腰扣',
                 side='侧面躯干弧度需保持不变',back='背后只有躯干不含扣件'),
                 '前腰缺少矩形开孔扣件','只补回前腰一件扣件','保留原有身体头部和骨架','参考图前腰正中带孔矩形边框')
    call('sculta','build',sample,'--plan','restore.json','--out','bevel')
    restore=['sculta','fit','bevel','--plan','restore.json','--position','0','-.165','.47','--rig','Rig']
    call(*restore,'--bone','Missing','--out','bad',reject='--bone')
    require(not (d/'bad/character.blend').exists(),'Invalid target produced a candidate')
    result=call(*restore,'--bone','Waist','--out','first')
    require(result['review']=='form' and not result['ready_to_develop'],'Unexpected approval')
    fixture_plan('first','correct',dict(front='腰扣外角比参考件圆润',side='侧面腰扣突出厚度符合原图',
                 back='后背躯干的轮廓没有凸出'),'四个外角与直角参考件有偏差',
                 '去掉外框的三毫米倒角','保持绑定位置与开孔尺寸')
    call('sculta','build','square.json','--plan','correct.json','--out','square')
    call('sculta','fit','square','--plan','correct.json','--out','second')
    reports=[]
    for folder,added in [('first',[name]),('second',[])]:
        root=d/folder
        report=q.read(root/'sculta-fit.json')
        reports.append(report)
        board=q.read(root/'three-view.json')
        state=q.state(root)
        require(report==q.read(root/'sculta-reopen.json') and report['bone']=='Waist' and report['rig']=='Rig',
                'Rigid binding changed on reopen')
        require(board['added']==added and not board['removed'] and not state['blockers']
                and state['pending']=='form' and not state['ready_to_develop'],'Incorrect review state')
    a,b=reports
    require(q.digest(source)==original==a['source_sha256'] and a['candidate_sha256']==b['source_sha256']
            and a['protected_sha256']==b['protected_sha256'] and a['origin_m']==b['origin_m']
            and a['target_sha256']!=b['target_sha256'],'Incorrect geometry or protected scope')
    print('PASS: rigged restore, invalid bone refusal, same-name correction, reopen and pending review')


if __name__=='__main__':
    if '--' in sys.argv:
        fixture()
    else:
        parent=Path(tempfile.gettempdir()).resolve()
        # Blender expands braces in render paths, including Windows sandbox IDs.
        if os.name=='nt' and '{' in str(parent):
            clean=Path.home()/'AppData'/'Local'/'Temp'
            if clean.is_dir() and os.access(clean,os.W_OK):
                parent=clean.resolve()
        require('{' not in str(parent) and not parent.is_relative_to(ROOT),
                'Set TMP to a writable folder outside the skill without template braces')
        with tempfile.TemporaryDirectory(prefix='atelier-sculta-',dir=parent) as tmp:
            os.environ['BLENDER_USER_RESOURCES']=str(Path(tmp)/'blender-user')
            run(Path(tmp).resolve())
