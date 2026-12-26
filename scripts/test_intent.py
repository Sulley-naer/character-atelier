"""New-character intake and review. No Blender or external services required."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import art_direction as art
import delivery
import handoff
import intent
import quality as q
import test_atelier
import test_delivery


ROOT=Path(__file__).resolve().parents[1]


def cli(script,*args):
    return subprocess.run([sys.executable,'-B','-X','utf8',ROOT/'scripts'/script,*args],
                          capture_output=True,encoding='utf8',cwd=ROOT)


def goal():
    return dict(art=dict(route='soft',target='柔和的脸颊渐变和发梢轮廓'),purpose='近景肖像展示',standard='侧脸下颌和发髻要像参考图',
                criteria=['双髻高出头顶','下颌转折柔和'],basis='本地假数据记录 1')


def assessment(*refs):
    model=goal()
    del model['basis']
    del model['art']  # Already-built 1.8.4 masters remain reviewable.
    model.update(request_id='fixture-1',profile='portrait',from_image=bool(refs),reference_views=list(refs))
    return model


def checks():
    return dict(silhouette='pass:front|两侧鬓发垂在肩膀上方',
                portrait='pass:cheek|斜侧眉尾和眼角之间有明显间隔',
                movement='pass:motion|抬手时手背停在侧脸之外',
                focus_1='pass:back|两侧发髻均高于中间发顶',
                focus_2='pass:profile|耳垂到下巴的曲线连续平缓')


class IntakeTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)

    def test_routes(self):
        for words in ['用这个工具做模型','帮我做一个模型','按这张图做个人','根据原画建模','做个角色','做个人']:
            self.assertEqual(intent.route(words),'new',words)
        for words in ['旧模型换装','只调整左袖口反光','检查这个模型','修改头发','已有角色穿模','打开 test.blend']:
            self.assertEqual(intent.route(words),'existing',words)
        self.assertEqual(intent.route('帮忙看看'),'unsure')

    def test_only_ask_missing_questions(self):
        self.assertEqual(intent.inspect({})['questions'],[intent.PURPOSE,intent.STANDARD,art.QUESTION])
        self.assertEqual(intent.questions(dict(purpose='游戏主角')),[intent.STANDARD,art.QUESTION])
        self.assertEqual(intent.questions(dict(standard='脸和原画一样')),[intent.PURPOSE,art.QUESTION])
        self.assertFalse(intent.inspect(goal())['questions'])
        for bad in [None,12,{},'待确认','3Ａ','AAA','你看着办','好看就行','高精度','未提供']:
            self.assertFalse(intent.specific(bad),bad)

    def test_agent_work_is_not_a_question(self):
        for partial in [dict(goal(),basis=''),dict(goal(),criteria=[]),
                        dict(goal(),criteria=['肩颈轮廓','肩颈轮廓！']),dict(goal(),criteria=['好看就行','发根清晰'])]:
            status=intent.inspect(partial)
            self.assertEqual(status['next_action'],'prepare_checks')
            self.assertEqual(status['questions'],[])
        self.assertEqual(intent.inspect(goal())['next_action'],'make_clay')

    def test_uses(self):
        for purpose,profile in [('UE5 跟拍','game'),('放到 Unity','game'),('舞蹈动画','motion'),
                                ('近景展示','portrait'),('静态转台','display')]:
            self.assertEqual(intent.profile(dict(purpose=purpose,standard='远看剪影清晰')),profile)
        self.assertEqual(intent.profile(dict(purpose='展示',standard='挥手时不遮眼')),'motion')

    def test_cli_from_blank_conversation(self):
        task=self.root/'new.json'
        initial=cli('brief.py','--request','帮我做个模型','--new',task)
        self.assertEqual(initial.returncode,0,initial.stderr)
        self.assertEqual(json.loads(initial.stdout)['intake']['next_action'],'ask_user')
        before=q.digest(task)
        self.assertEqual(json.loads(cli('brief.py','--status',task).stdout)['questions'],
                         [intent.PURPOSE,intent.STANDARD,art.QUESTION])
        self.assertEqual(q.digest(task),before)
        old=cli('brief.py','--request','只改左袖反光')
        self.assertIsNone(json.loads(old.stdout)['intake'])

    def test_no_create_without_complete_intake(self):
        task=self.root/'task.json'
        missing=self.root/'no-output'
        q.write(task,dict(mode='new',user_words='照图做个人',request_id='T1',model_goal={}))
        def blocked(message,*args):
            result=cli('atelier.py','--blender',self.root/'nonexistent','create',
                       'references/sora.json','--out',missing,*args)
            self.assertNotEqual(result.returncode,0)
            self.assertIn(message,result.stderr)
            self.assertFalse(missing.exists())
        blocked('用途和质量标准')
        blocked('这个角色主要用来做什么','--task',task)
        task=self.root/'complete.json'
        args=['--mode','new','--request','按图做个人','--new',task]
        for key,value in goal().items():
            if key=='art':
                args+=['--art',value['route'],'--look',value['target']]
            elif key=='criteria':
                for item in value:
                    args+=['--criterion',item]
            else:
                args+=['--'+key,value]
        self.assertEqual(cli('brief.py',*args).returncode,0)
        self.assertEqual(json.loads(cli('brief.py','--status',task).stdout)['next_action'],'make_clay')
        self.assertNotIn('basis',intent.load_task(task))
        self.assertNotIn('user_words',intent.load_task(task))
        blocked('实际原图','--task',task)
        blocked('not allowed','--task',task,'--example')

    def test_edit_record_cannot_start_new_character(self):
        task=self.root/'old.json'
        q.write(task,dict(mode='existing',user_words='帮忙修改',request_id='T1',model_goal=goal()))
        with self.assertRaises(ValueError):
            intent.load_task(task)


class AssessmentTests(unittest.TestCase):
    def setUp(self):
        self.fx=test_atelier.ReviewTest()
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.folder=self.fx.folder
        self.set_goal(assessment())

    def set_goal(self,model):
        # Build the fake worker output and freeze its fingerprint for this fixture.
        path=self.folder/'clay.json'
        path.write_text(json.dumps(dict(q.read(path),model_goal=model)),encoding='utf8')
        snap=q.read(self.folder/'quality.json')
        snap['evidence']['clay.json']=q.digest(path)
        (self.folder/'quality.json').write_text(json.dumps(snap),encoding='utf8')

    def submit(self,**overrides):
        return q.record(self.folder,'form','assessed','本地回归测试',dict(checks(),**overrides))

    def test_assessment_does_not_choose_final(self):
        self.assertEqual(q.state(self.folder)['required_decision'],'assessed')
        self.assertEqual(self.submit()['pending'],'sculpt')
        self.assertFalse(q.state(self.folder)['ready_to_develop'])
        self.fx.decide('sculpt')
        self.assertTrue(self.fx.decide('topology')['ready_to_develop'])
        self.assertEqual(q.state(self.folder)['delivery'],'pending')
        with self.assertRaises(ValueError):
            q.validate_decision('final','assessed','agent',checks())

    def test_cannot_approve_by_taste_or_delegation(self):
        for decision in ('confirmed','delegated','checked'):
            with self.assertRaises(ValueError):
                self.fx.decide('form',decision)
        for bad in ['pass:front|挺好的现在就想试一下','pass:front|用户觉得还不错','pass:front|这次的确有进步',
                    'pass:front|双髻高出头顶','pass:front|鬓发宽度仍然未测','pass:made_up|发髻轮廓十分清晰',
                    'pass:正面轮廓一致','pass:front|肩膀和头发仍有穿插',checks()['portrait']]:
            with self.assertRaises(ValueError,msg=bad):
                self.submit(focus_1=bad)
        with self.assertRaises(ValueError):
            self.submit(portrait='pass:back|后脑两侧发髻明显分离')
        self.assertFalse((self.folder/q.filename('form')).exists())

    def test_all_image_views(self):
        self.set_goal(assessment('front','back'))
        self.assertIn('reference_back',q.state(self.folder)['next_checks'])
        first='pass:front|与正面原图相同，鬓发未盖住眼角'
        with self.assertRaises(ValueError):
            self.submit(reference=first)
        with self.assertRaises(ValueError):
            self.submit(reference=first,reference_back='pass:front|原图的后颈轮廓可见')
        self.assertEqual(self.submit(reference=first,reference_back='pass:back|背面发梢位置与原图均在衣领上方')['pending'],'sculpt')

    def test_no_missing_reference_or_downgraded_profile(self):
        for model in [dict(assessment(),from_image=True),dict(assessment(),purpose='动作游戏')]:
            self.set_goal(model)
            with self.assertRaises(ValueError):
                q.state(self.folder)

    def test_example_cannot_advance(self):
        self.set_goal(dict(example=True))
        self.assertTrue(q.state(self.folder)['example_only'])
        with self.assertRaises(ValueError):
            self.fx.decide('form','delegated')
        with self.assertRaises(ValueError):
            self.submit()

    def test_motion_needs_real_diagnostics(self):
        self.set_goal(dict(assessment(),profile='game',purpose='游戏主角'))
        state=q.state(self.folder)
        self.assertTrue(state['needs_layers'])
        self.assertFalse(state['evidence_ready'])
        with self.assertRaises(ValueError):
            self.submit()
        self.assertEqual(q.record(self.folder,'form','rejected','抬袖穿插',{})['rejected'],'form')

    def test_layer_report_binds_samples_and_model(self):
        frames=[1,16.5,23,49]
        plan=dict(names=['Hand','Face'],pairs=[['Hand','Face']],frames=frames)
        good=dict(schema='atelier-layercheck-1',source_sha256='fixture',status='clear',
                  plan=plan,samples=[dict(frame=f,hits=[]) for f in frames])
        self.assertTrue(intent.motion_proof(good,'fixture'))
        for bad in [dict(good,status='intersections'),dict(good,source_sha256='earlier'),
                    dict(good,plan=dict(plan,pairs=[])),dict(good,samples=good['samples'][:-1]),
                    dict(good,samples=[dict(frame=f,hits=['contact']) for f in frames])]:
            self.assertFalse(intent.motion_proof(bad,'fixture'))
        for seq in [[1,23,49],[1,16.5],[16.5,49],[1,2,49,50.5]]:
            bad=dict(good,plan=dict(plan,frames=seq),samples=[dict(frame=f,hits=[]) for f in seq])
            self.assertFalse(intent.motion_proof(bad,'fixture'))
        path=self.folder/'layers.json'
        row=dict(decision='assessed',assessment=dict(goal=dict(profile='game')),attachments={})
        with self.assertRaises(ValueError):
            q.validate_physical_evidence(self.folder,row,'fixture')
        q.write(path,good)
        row['attachments']=q.fingerprint(self.folder,[path])
        q.validate_physical_evidence(self.folder,row,'fixture')
        row['three_view']=dict(screen=dict(peak=23))
        q.validate_physical_evidence(self.folder,row,'fixture')
        row['three_view']['screen']['peak']=22
        with self.assertRaisesRegex(ValueError,'22'):
            q.validate_physical_evidence(self.folder,row,'fixture')
        with self.assertRaises(ValueError):
            q.validate_physical_evidence(self.folder,row,'earlier')

    def test_delivery_keeps_goal_and_rechecks_it(self):
        self.submit()
        row=delivery.signature(q.read(self.folder/q.filename('form')))
        self.assertIn(row['decision'],handoff.DECISIONS)
        data=test_delivery.receipt()
        data['stages']['form']=row
        data['history'][0]['decision']='assessed'
        delivery.validate_reviews(data)
        del row['assessment']
        with self.assertRaises(ValueError):
            delivery.validate_reviews(data)

    def test_old_approval_and_new_approval_are_not_interchangeable(self):
        with self.assertRaises(ValueError):
            q.validate_decision('form','assessed','fixture',checks())
        self.submit()
        path=self.folder/q.filename('form')
        row=q.read(path)
        row['assessment']['goal']['criteria'][0]='换了另一条标准'
        path.write_text(json.dumps(row),encoding='utf8')
        with self.assertRaises(ValueError):
            q.state(self.folder)


if __name__=='__main__':
    unittest.main()
