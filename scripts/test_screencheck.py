"""Fixed camera and action-review contracts, using only temporary fixtures."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

import intent
import quality as q
import refinement
import screencheck as sc
import test_intent
import test_threeview as fixture
import threeview as tv


class ScreenTests(unittest.TestCase):
    def test_agent_prepares_motion_without_asking_user_again(self):
        args=['--mode','new','--request','制作一个领航员','--purpose','游戏跟拍角色','--standard','动作时头发不遮住双眼',
              '--art','cel','--look','发束间保留明暗分区','--basis','离线回归样例',
              '--criterion','双髻轮廓分明','--criterion','袖口避开下巴']
        missing=json.loads(test_intent.cli('brief.py',*args).stdout)['intake']
        self.assertEqual((missing['next_action'],missing['questions']),('prepare_checks',[]))
        self.assertIn('--action-test',str(missing['blockers']))
        with tempfile.TemporaryDirectory() as tmp:
            task=Path(tmp)/'goal.json'
            run=test_intent.cli('brief.py',*args,'--action-test','抬臂后仍能辨认耳朵','--vfov','48','--new',task)
            self.assertEqual(run.returncode,0,run.stderr)
            goal=intent.load_task(task)
            self.assertEqual(goal['screen'],dict(framing='full',angle=150,vfov=48,action='抬臂后仍能辨认耳朵'))
            self.assertEqual(tv.identity(goal)['screen'],goal['screen'])

    def test_opting_in_and_legacy_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            task=Path(tmp)/'goal.json'
            g=test_intent.goal()
            self.assertEqual(intent.task_goal({'model_goal':g},task)['screen']['framing'],'portrait')
            static=dict(g,purpose='静态手办展示')
            self.assertNotIn('screen',intent.task_goal({'model_goal':static},task))
            q.write(tv.ledger(task),{'old':True})
            self.assertEqual(intent.task_goal({'model_goal':g},task),g)
        for change in [dict(vfov=0),dict(vfov=float('nan')),dict(angle=-181),dict(action='随便')]:
            with self.assertRaises(ValueError):
                sc.validate(dict(sc.for_goal(g,'portrait'),**change))

    def test_cel_must_share_the_moving_camera_and_pose(self):
        spec=dict(framing='full',angle=25,vfov=37,action='挥手时手指不盖住眼睛')
        screen=dict(spec=spec,target=[0,0,1],distance=4,cel=True,first=1,peak=23)
        views=dict(front=dict(frame=1))
        for name in sc.prompts(screen):
            views[name]=dict(projection='PERSP',angle=25,vfov=37,target=[0,0,1],distance=4,
                             frame=1 if name=='screen_rest' else 23,contrast=.5)
        views['toon_screen']['preview']='cel-v1'
        info=dict(views=views,screen=screen,model_goal=dict(screen=spec,art=dict(route='cel')),motion_frame=23)
        sc.verify(info,screen)
        for change in [dict(angle=45),dict(vfov=60),dict(frame=1),dict(distance=5),dict(contrast=0),
                       dict(target=[1,1,1]),dict(projection='ORTHO'),dict(preview=None)]:
            bad=deepcopy(info)
            bad['views']['toon_screen'].update(change)
            with self.assertRaises(ValueError):
                sc.verify(bad,screen)
        with self.assertRaises(ValueError):
            sc.verify(dict(info,motion_frame=22),screen)
        with self.assertRaises(ValueError):
            sc.verify(info,None)

    def test_cel_rig_uses_moving_view_in_new_reviews(self):
        tri=dict(originals={'front':'a'*64},first=dict.fromkeys(tv.VIEWS,'b'*64),screen={'cel':True})
        views=['wave',*tv.VIEWS]
        art=dict(route='cel',target='眼睛周围的线条清晰连贯')
        checks=dict(fixture.CHECKS,tri_side='pass:side|缺图推断，侧面袖口没有遮脸',
                    tri_back='pass:back|缺图推断，后侧衣领位置稳定',
                    binding='pass:手臂弯曲后回到原来的位置',dynamics='pass:短发不穿入领口',
                    art_cel='pass:front|抬手后发尾线条仍与衣袖分开')
        with self.assertRaisesRegex(ValueError,'动作或眨眼'):
            q.validate_decision('rig','checked','fixture',checks,art=art,views=views,tri=tri)
        checks['art_cel']=checks['art_cel'].replace('front','wave')
        q.validate_decision('rig','checked','fixture',checks,art=art,views=views,tri=tri)

    def prepare(self):
        t=fixture.ThreeViewTests()
        t.setUp()
        self.addCleanup(t.doCleanups)
        t.d=t.root/'lens'
        t.f.views.append('screen_rest')
        t.f.make(t.d)
        for name in t.info['original_files'].values():
            (t.d/name).write_bytes((t.f.folder/name).read_bytes())
        spec=sc.for_goal(t.goal,'portrait')
        t.goal['screen']=spec
        t.info['screen']=dict(spec=spec,target=[0,0,1],distance=4,cel=False,first=1,peak=None)
        t.info['views']['screen_rest']=dict(projection='PERSP',target=[0,0,1],distance=4,angle=30,
                                             vfov=30,frame=1,contrast=.5)
        t.freeze(t.d,t.info,t.args)
        return t

    def test_screen_is_required_and_rest_does_not_substitute_for_it(self):
        t=self.prepare()
        self.assertIn('screen_rest',q.state(t.d)['next_checks'])
        with self.assertRaises(ValueError):
            t.form(t.d)
        with self.assertRaises(ValueError):
            t.form(t.d,screen_rest='pass:front|额角和远侧发束均有留白')
        self.assertEqual(t.form(t.d,screen_rest='pass:screen_rest|额角和远侧发束均有留白')['pending'],'sculpt')

    def test_revision_keeps_camera_and_previous_image(self):
        t=self.prepare()
        notes=fixture.sample_notes(t.d,fixture.NOTES)
        self.assertEqual(notes['screen_notes'],{'screen_rest':''})
        with self.assertRaisesRegex(ValueError,'透视'):
            refinement.validate(t.d,tv.source(t.d),notes)
        notes['screen_notes']['screen_rest']='斜前方鼻尖没有盖过远侧眼睑'
        notes['items'][0]['view']='screen_rest'
        q.write(t.root/'notes.json',notes)
        review=t.root/'review'
        refinement.submit(t.d,t.root/'notes.json',review)
        self.assertIn('screen_rest.png',(review/'issues.html').read_text(encoding='utf8'))
        plan=tv.make_plan(t.d,t.plan,review/'issues.json',1)
        revision=t.root/'next'
        t.f.make(revision)
        (revision/'character.blend').write_bytes(b'revised')
        (revision/'front.png').write_bytes(b'new front')
        opts=SimpleNamespace(cmd='clay',plan=t.plan,tri_plan=plan,ref=[])
        t.freeze(revision,dict(t.info,original_files={}),opts)
        tri=q.state(revision)['three_view']
        self.assertEqual(tri['screen'],plan['camera']['screen'])
        check=dict(fixture.CHECKS,screen_rest='pass:screen_rest|斜面鬓发遮住耳廓上方',
                   correction='pass:front|指尖与领口之间可见分离')
        with self.assertRaisesRegex(ValueError,'correction'):
            tv.validate(tri,'form',check,[*tv.VIEWS,'screen_rest'])
        check['correction']=check['correction'].replace('front','screen_rest')
        tv.validate(tri,'form',check,[*tv.VIEWS,'screen_rest'])
        shot=revision/'before-screen_rest.png'
        self.assertIn(shot.name,(revision/'three-view.html').read_text(encoding='utf8'))
        shot.write_bytes(b'changed')
        with self.assertRaises(ValueError):
            q.state(revision)
