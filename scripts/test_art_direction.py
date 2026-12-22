"""Offline regression tests for appearance choices, paired renders and review history."""
import json
import unittest

import art_direction as art
import delivery
import intent
import quality as q
import selection
import test_atelier
import test_delivery
import test_intent


CEL=dict(route='cel',target='面部两档明暗分明，刘海外缘有细线')
LOOKS=dict(art_cel='pass:toon_profile|发梢外缘与下巴之间留有间隔',
           toon_shadow='pass:toon_cheek|鼻尖暗面边界止于嘴角外侧')


class DirectionTests(unittest.TestCase):
    def test_only_missing_art_requires_input(self):
        goal=test_intent.goal()
        del goal['art']
        self.assertEqual(intent.inspect(goal)['questions'],[art.QUESTION])
        for target in ('',None,'好看','随意发挥就可以','三渲二的明暗和细线'):
            goal['art']=dict(route='soft',target=target)
            self.assertEqual(intent.inspect(goal)['next_action'],'prepare_checks')
        for route in art.NAMES:
            goal['art']=dict(route=route,target='发髻边缘和眉尾清晰可辨')
            self.assertEqual(intent.inspect(goal)['next_action'],'make_clay')
            for stage in q.ORDER:
                self.assertIn('art_'+route,art.checks(goal['art'],stage))
        self.assertFalse(intent.valid_goal(None))
        self.assertTrue(intent.valid_goal(test_intent.assessment()))

    def test_routes(self):
        for prompt in ('三渲二人物模型','从零做三渲二角色，衣服不要穿模','帮我做个赛璐璐角色'):
            self.assertEqual(intent.route(prompt),'new')
        for prompt in ('只改三渲二模型的眼影','保留原脸，修改旧模型','这个模型转成三渲二','重做 old.blend'):
            self.assertEqual(intent.route(prompt),'existing')

    def test_incomplete_direction_stops_before_blender(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'old-task.json'
            goal=test_intent.goal()
            del goal['art']
            q.write(path,dict(mode='new',user_words='做角色',request_id='T1',model_goal=goal))
            result=test_intent.cli('atelier.py','--blender',str(path.parent/'missing'),'create',
                                   'references/sora.json','--task',path,'--out',path.parent/'result')
            self.assertNotEqual(result.returncode,0)
            self.assertIn(art.QUESTION,result.stderr)
            self.assertFalse((path.parent/'result').exists())

    def test_cel_view_pairs(self):
        for key in ('frame','angle','target','ortho_scale','preview','contrast'):
            info={'views':{}}
            for name,base in art.PREVIEWS.items():
                info['views'][base]=dict(frame=1,angle=0,target=[0,0,1],ortho_scale=2)
                info['views'][name]=dict(info['views'][base],preview='cel-v1',contrast=.4)
            self.assertFalse(art.preview_issues(info))
            del info['views']['toon_face'][key]
            self.assertTrue(art.preview_issues(info),key)

    def test_non_cel_does_not_require_probes(self):
        for route in ['soft','figure','custom']:
            direction=dict(route=route,target='下颌转折柔和，鬓角分组清楚')
            self.assertEqual(set(art.checks(direction,'form')),{'art_'+route})
            art.validate(direction,'form',{'art_'+route:'pass:cheek|颊面转入下颌形成连续弧线'},['cheek'],q.resolved)


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.f=test_atelier.ReviewTest()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.d=d=self.f.folder
        clay=q.read(d/'clay.json')
        clay['model_goal']=dict(test_intent.assessment(),art=CEL.copy())
        report=q.read(d/'report.json')
        for name,base in art.PREVIEWS.items():
            clay['views'][base].update(frame=1,angle=0,target=[0,0,1],ortho_scale=2)
            clay['views'][name]=dict(clay['views'][base],preview='cel-v1',contrast=.5)
            report['views'].append(name)
            (d/(name+'.png')).write_bytes(name.encode())
        self.freeze(clay,report)

    def freeze(self,clay,report):
        d=self.d
        for name,value in [('clay',clay),('report',report)]:
            (d/(name+'.json')).write_text(json.dumps(value),encoding='utf8')
        snap=q.read(d/'quality.json')
        for name in ['report.json','clay.json']+[v+'.png' for v in art.PREVIEWS]:
            snap['evidence'][name]=q.digest(d/name)
        (d/'quality.json').write_text(json.dumps(snap),encoding='utf8')

    def form(self,**overrides):
        return q.record(self.d,'form','assessed','fixture',dict(test_intent.checks(),**{**LOOKS,**overrides}))

    def test_cannot_copy_a_white_image(self):
        (self.d/'toon_face.png').write_bytes((self.d/'face.png').read_bytes())
        self.freeze(q.read(self.d/'clay.json'),q.read(self.d/'report.json'))
        self.assertTrue(q.state(self.d)['blockers'])
        with self.assertRaises(ValueError):
            self.form()

    def test_need_relevant_previews(self):
        for values in [dict(art_cel='pass:front|轮廓在发尾处清楚分离'),
                       dict(toon_shadow='pass:toon_front|明暗分区在嘴角分离'),
                       dict(toon_shadow='pass:toon_face|'+CEL['target']),
                       dict(toon_shadow='pass:toon_face|用户觉得很满意')]:
            with self.assertRaises(ValueError):
                self.form(**values)
        with self.assertRaises(ValueError):
            q.record(self.d,'form','assessed','fixture',test_intent.checks())
        self.assertEqual(self.form()['pending'],'sculpt')

    def test_sculpt_cannot_skip_checks_or_use_taste(self):
        self.form()
        with self.assertRaises(ValueError):
            self.f.decide('sculpt')
        base={k:'pass:test '+k for k in q.STAGES['sculpt'][1]}
        for answer in ['pass:front|用户觉得很满意','pass:made_up|发梢与脸部轮廓分离','pass:front|'+CEL['target']]:
            with self.assertRaises(ValueError):
                q.record(self.d,'sculpt','checked','fixture',dict(base,art_cel=answer))
        with self.assertRaises(ValueError):
            q.record(self.d,'sculpt','confirmed','fixture',dict(base,art_cel=LOOKS['art_cel']))
        self.assertEqual(q.state(self.d)['pending'],'sculpt')

    def test_cannot_paste_prior_art_note_with_a_different_view(self):
        self.form()
        base={k:'pass:fixture '+k for k in q.STAGES['sculpt'][1]}
        with self.assertRaisesRegex(ValueError,'单独复核'):
            q.record(self.d,'sculpt','checked','fixture',
                     dict(base,art_cel=LOOKS['art_cel'].replace('toon_profile','front')+'。'))
        self.assertFalse((self.d/q.filename('sculpt')).exists())
        self.assertEqual(q.state(self.d)['pending'],'sculpt')

    def test_variation_requires_the_reviewed_image(self):
        checks={k:'pass:fixture '+k for k in selection.CHECKS}
        row=dict(schema=selection.SCHEMA,decision='confirmed',basis='fixture',checks=checks,art=CEL.copy(),art_views=['front'])
        with self.assertRaises(ValueError):
            selection.decision(row)
        checks.update(art_cel='pass:side|刘海外缘描线粗细保持一致')
        with self.assertRaises(ValueError):
            selection.decision(row)
        checks.update(art_cel='pass:front|刘海外缘描线粗细保持一致')
        selection.decision(row)

    def test_delivery_replays_all_six_reviews(self):
        d=self.d
        self.form()
        def check(folder,stage,note,view='front'):
            self.assertEqual(q.state(folder)['art'],CEL)
            self.assertIn('art_cel',q.state(folder)['next_checks'])
            checks={k:'pass:test '+k for k in q.STAGES[stage][1]}
            checks['art_cel']='pass:'+view+'|'+note
            auth=self.f.authority(folder,'final','confirmed') if stage=='final' else None
            q.record(folder,stage,'confirmed' if auth else 'checked','fixture',checks,authority=auth)
        check(d,'sculpt','鼻唇转折处的暗面清晰连续','toon_cheek')
        check(d,'topology','下颌和鬓角之间没有多余接缝')
        paint=self.f.root/'candidate'
        self.f.make(paint,['front','side','back','hero','blink','wave'],
                    prior=dict(folder='../白模',head=q.approved(d)[1]))
        check(paint,'surface','额头与眼睑色阶彼此分离')
        check(paint,'rig','抬手时袖口外缘没有遮住眼睛','wave')
        check(paint,'final','背面发髻外轮廓与肩部清楚分开','back')
        data=test_delivery.receipt()
        data['history']=data['history'][:2]
        data['history'][0]['decision']='assessed'
        data['history'][1]['decision']='confirmed'
        data['variations']=[]
        data['product']=dict(views=dict(white=dict.fromkeys(q.state(d)['review_views']),
                                        colour=dict.fromkeys(q.state(paint)['review_views'])))
        data['stages']={k:delivery.signature(q.read((d if k in q.ORDER[:3] else paint)/q.filename(k))) for k in q.ORDER}
        delivery.validate_reviews(data)
        data['stages']['rig']['art']=dict(CEL,route='figure')
        with self.assertRaises(ValueError):
            delivery.validate_reviews(data)
        data['stages']['rig']['art']=CEL.copy()
        del data['product']['views']['white']['toon_face']
        with self.assertRaises(ValueError):
            delivery.validate_reviews(data)


if __name__=='__main__':
    unittest.main()
