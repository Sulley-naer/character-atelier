"""Small synthetic review fixtures. No running Blender session or real project required."""
import json
import tempfile
import refinement
from pathlib import Path
from types import SimpleNamespace
import unittest

import delivery
import intent
import quality as q
import test_atelier
import test_delivery
import test_intent
import threeview as tv


BEFORE=dict(front='正面双手外缘间距大于正面原图',side='侧面袖口与裙摆之间间距稳定',
            back='背面双臂张开幅度比原图大')
NOTES=dict(before=BEFORE,part='身宽',basis='front',kind='correct',issue='手掌间距与下摆宽度均偏大',
           action='减小身体横向宽度比例',protect='保护发髻与衣领的轮廓',allow_objects=[],
           fields=['width_scale'],remove_objects=[])
CHECKS=dict(tri_front='pass:front|袖口间距与正面原画一致',
            tri_side='pass:side|从侧面观察耳后发束仍高于领口',
            tri_back='pass:back|背面双发髻中间的弧线保持清楚')


def sample_notes(folder,notes):
    """Synthetic CLI fixture only. Extra rows exercise the deferred-work path."""
    data=refinement.draft(folder,tv.source(folder))
    data['purpose']=data['purpose'] or '仅用于本地流程冒烟测试'
    for g in data['goals'].values():
        g.update(target=g['target'] or '同机位复现指定参考图',result='gap',evidence=notes['issue'])
    item=dict(view='front',goal='standard',guide='anime',stage='form',scope='now',
              check='原机位复核前后外轮廓与保护范围',
              **{k:notes.get(k) for k in (*refinement.FIELDS,'visible')})
    delta=('本版复测上轮修改后仍见偏差，' if data['last'] else '首版对照目标，')+notes['issue']
    data.update(before=notes['before'],delta=delta,items=[item])
    for view,part,issue,action in [
            ('side','下颌','下颌曲线转折位置偏高','沿侧面轮廓下移转折点'),
            ('back','发束','后侧发束外缘超出背宽','缩小后脑两边发束间距'),
            ('front','双髻','发髻间距窄于脸颊宽度','沿横向分开左右发髻'),
            ('side','领口','领口外沿遮住下巴尖端','压低领口前缘的高度')]:
        data['items'].append(dict(item,view=view,part=part,issue=issue,action=action,visible=None,
                                  kind='correct',scope='later',basis=view))
    return data


def reviewed_plan(folder,out,**notes):
    work=Path(tempfile.mkdtemp(dir=out.parent))
    q.write(work/'notes.json',sample_notes(folder,notes))
    refinement.submit(folder,work/'notes.json',work/'review')
    return tv.make_plan(folder,out,review=work/'review/issues.json',pick=1,
                        **{k:notes.get(k,[]) for k in ('fields','allow_objects','remove_objects')})


def replace(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8')


class ThreeViewTests(unittest.TestCase):
    def setUp(self):
        self.f=test_atelier.ReviewTest()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.d=d=self.f.folder
        self.root=d.parent
        self.plan=self.root/'plan.json'
        info=q.read(d/'clay.json')
        info.update(render_size=256,objects=['face','hair','body'],original_files={})
        for v,(_,angle) in tv.VIEWS.items():
            info['views'][v].update(frame=1,angle=angle,target=[0.,0.,1.],ortho_scale=2.)
            name='original-'+v+'.png'
            (d/name).write_bytes(('original-'+v).encode())
            info['original_files'][v]=name
        self.card=dict(references={v:dict(file=str(d/name),samples={}) for v,name in info['original_files'].items()},
                       width_scale=1.1,hair='buns')
        goal=dict(test_intent.assessment(*tv.VIEWS),art=test_intent.goal()['art'],three_view=tv.anchor(self.card['references']))
        info['model_goal']=goal
        self.info=info
        self.goal=goal
        self.args=SimpleNamespace(cmd='create',example=False,task=self.root/'task.json',out=d,
                                  size=256,plan=None,no_render=False,tri_fields=tv.card_fields(self.card))
        self.board=self.freeze(d,info,self.args)
        q.write(tv.ledger(self.args.task),dict(project=tv.identity(goal),first=self.board['first']))

    def freeze(self,d,info,args):
        replace(d/'clay.json',info)
        report=q.read(d/'report.json')
        report['blend_sha256']=q.digest(d/'character.blend')
        replace(d/'report.json',report)
        board=tv.freeze(d,args,info,report['blend_sha256'])
        snap=q.read(d/'quality.json')
        snap['evidence'].update(q.fingerprint(d,[d/n for n in [*tv.paths(board),*snap['evidence']]]))
        replace(d/'quality.json',snap)
        return board

    def revise(self,objects=None,unchanged=False,**options):
        p=reviewed_plan(self.d,self.plan,**dict(NOTES,**options))
        args=SimpleNamespace(cmd='clay',plan=self.plan,tri_plan=p,ref=[],size=256)
        d=self.root/'next'
        self.f.make(d)
        (d/'character.blend').write_bytes(b'revision')
        if not unchanged:
            (d/'front.png').write_bytes(b'changed front')
        info=dict(self.info,original_files={},objects=objects or self.info['objects'])
        self.freeze(d,info,args)
        return d

    def test_review_count_original_targets_and_evidence(self):
        spec=tv.source(self.d)
        def fresh():
            return sample_notes(self.d,NOTES)
        def check(data):
            return refinement.validate(self.d,spec,data)
        data=fresh()
        for suffix in '甲乙丙丁戊':
            data['items'].append(dict(data['items'][0],issue='左侧轮廓偏宽'+suffix,action='收窄轮廓边缘'+suffix))
        self.assertEqual(len(check(data)['items']),10)
        data['items'].append(data['items'][0])
        with self.assertRaisesRegex(ValueError,'5～10'):
            check(data)
        for change in [
                lambda d:d['items'].pop(),
                lambda d:d['goals'].pop('standard'),
                lambda d:d['goals']['standard'].update(target='换成其他质量标准'),
                lambda d:d['goals']['standard'].update(result='unknown'),
                lambda d:d['items'][0].update(issue=d['items'][1]['issue']+' 2'),
                lambda d:d['items'][0].update(guide='nonexistent'),
                lambda d:d['items'][0].update(stage='rig'),
                lambda d:d['items'][0].update(check='待确认'),
                lambda d:d.update(delta='')]:
            data=fresh()
            change(data)
            with self.assertRaises(ValueError):
                check(data)

    def test_import_keeps_initial_goals_and_last_check(self):
        info=dict(self.info)
        del info['model_goal']
        replace(self.d/'clay.json',info)
        snap=q.read(self.d/'quality.json')
        snap['evidence']['clay.json']=q.digest(self.d/'clay.json')
        replace(self.d/'quality.json',snap)
        self.info=info
        before=sample_notes(self.d,NOTES)
        d=self.revise()
        spec=tv.source(d)
        after=refinement.draft(d,spec)
        self.assertEqual(after['purpose'],before['purpose'])
        self.assertEqual(after['goals']['standard']['target'],before['goals']['standard']['target'])
        self.assertEqual(after['last']['check'],before['items'][0]['check'])
        changed=sample_notes(d,NOTES)
        with self.assertRaisesRegex(ValueError,'照抄'):
            refinement.validate(d,spec,dict(changed,delta=before['delta']+'。'))
        changed['purpose']='修改旧项目的用途'
        with self.assertRaisesRegex(ValueError,'用途'):
            refinement.validate(d,spec,changed)

    def test_review_required_deferred_changed_or_stale(self):
        with self.assertRaisesRegex(ValueError,'review'):
            tv.make_plan(self.d,self.plan,**NOTES)
        d=self.revise()
        review=self.plan.parent/q.read(self.plan)['review_file']
        self.assertIn('agent-items',review.with_suffix('.html').read_text(encoding='utf8'))
        with self.assertRaisesRegex(ValueError,'后续'):
            tv.make_plan(self.d,self.root/'later.json',review,2)
        with self.assertRaisesRegex(ValueError,'版本'):
            tv.make_plan(d,self.root/'stale.json',review,1)
        data=q.read(review)
        data['items'][0]['action']='只调整右侧下摆宽度'
        replace(review,data)
        with self.assertRaisesRegex(ValueError,'不一致'):
            tv.load_plan(self.plan)

    def form(self,d,**overrides):
        checks=dict(test_intent.checks(),art_soft='pass:cheek|颧骨到下巴的柔和过渡连续可见',**CHECKS)
        checks.update(overrides)
        return q.record(d,'form','assessed','fixture',checks)

    def test_plan_is_required_for_second_create_and_bound_to_goal(self):
        with self.assertRaisesRegex(ValueError,'--plan'):
            tv.preflight(self.args,self.goal,self.card)
        reviewed_plan(self.d,self.plan,**NOTES)
        self.args.plan=self.plan
        revised=dict(self.card,width_scale=1.0)
        self.assertEqual(tv.preflight(self.args,self.goal,revised)['part'],'身宽')
        for card in [self.card,dict(revised,hair='bob')]:
            with self.assertRaises(ValueError):
                tv.preflight(self.args,self.goal,card)
        with self.assertRaises(ValueError):
            tv.preflight(self.args,dict(self.goal,request_id='another'),revised)
        self.args.size=512
        with self.assertRaises(ValueError):
            tv.preflight(self.args,self.goal,revised)

    def test_duplicate_sources_and_missing_angles(self):
        self.assertFalse(tv.valid_refs({'front':'a'*64,'back':'a'*64}))
        partial=dict(self.board,originals={'front':'a'*64})
        with self.assertRaisesRegex(ValueError,'推断'):
            tv.validate(partial,'form',CHECKS,list(tv.VIEWS))
        inferred=dict(CHECKS,tri_side='pass:side|缺图推断，侧面刘海未碰到鼻尖',
                      tri_back='pass:back|背面无原图，领口和原母版相符')
        self.assertEqual(len(tv.validate(partial,'form',inferred,list(tv.VIEWS))),3)
        with self.assertRaises(ValueError):
            tv.validate_plan(dict(partial,**NOTES))
        self.assertTrue(tv.valid_refs({'sheet':'a'*64}))

    def test_wrong_or_repeated_views_and_stage_copy(self):
        for changes in [dict(tri_side=CHECKS['tri_front']),dict(tri_front=CHECKS['tri_front'].replace('front','quarter')),
                        dict(tri_back='pass:back|背面发束轮廓比原画退步'),
                        dict(tri_back='pass:back|袖口间距与正面原画一致')]:
            with self.assertRaises(ValueError):
                self.form(self.d,**changes)
        self.assertEqual(self.form(self.d)['pending'],'sculpt')
        with self.assertRaises(ValueError):
            self.f.decide('sculpt')
        notes={k:'pass:fixture '+k for k in q.STAGES['sculpt'][1]}
        notes.update(CHECKS,art_soft='pass:front|鼻梁边缘柔光范围与前额连续')
        with self.assertRaises(ValueError):
            q.record(self.d,'sculpt','checked','fixture',notes)
        self.assertFalse((self.d/q.filename('sculpt')).exists())

    def test_must_explain_each_angle_and_preservation(self):
        for changes in [dict(before={'front':BEFORE['front']}),dict(before=dict.fromkeys(tv.VIEWS,'三面轮廓对照正常')),
                        dict(issue='没有偏差但是想更精细'),dict(action='顺便添加两个发饰好看'),dict(protect='随便'),
                        dict(allow_objects=['pin']),dict(basis='sheet'),dict(kind='restore'),
                        dict(kind='technical',basis='front'),dict(fields=['*'])]:
            with self.assertRaises(ValueError):
                reviewed_plan(self.d,self.plan,**dict(NOTES,**changes))
        self.assertFalse(self.plan.exists())

    def test_old_plan_cannot_use_replaced_evidence(self):
        reviewed_plan(self.d,self.plan,**NOTES)
        (self.d/'original-back.png').write_bytes(b'replaced')
        with self.assertRaises(ValueError):
            tv.load_plan(self.plan)
        with self.assertRaises(ValueError):
            q.state(self.d)

    def test_reusing_render_or_extra_parts_blocks_acceptance(self):
        d=self.revise(objects=['face','body','extra'])
        s=q.state(d)
        self.assertFalse(s['evidence_ready'])
        self.assertTrue(any('计划外' in x for x in s['blockers']))
        self.assertTrue(any('移除' in x for x in s['blockers']))
        with self.assertRaises(ValueError):
            reviewed_plan(d,self.root/'more.json',**NOTES)
        self.assertEqual(q.record(d,'form','rejected','撤回计划外装饰',{})['rejected'],'form')

    def test_same_views_cannot_claim_visual_improvement(self):
        d=self.revise(unchanged=True)
        self.assertTrue(any('三张图' in x for x in q.state(d)['blockers']))

    def test_technical_fix_can_leave_silhouette_unchanged(self):
        d=self.revise(unchanged=True,kind='technical',basis='technical',issue='肩部边线在抬臂时发生折叠',
                      action='修正肩部环线与蒙皮权重')
        self.assertTrue(q.state(d)['evidence_ready'])

    def test_restoration_needs_original_and_named_object(self):
        d=self.revise(objects=self.info['objects']+['pin'],kind='restore',visible='原画左侧发髻底部有一颗星',
                      allow_objects=['pin'],action='补上左侧发髻的星形发饰')
        self.assertTrue(q.state(d)['evidence_ready'])

    def test_original_and_previous_are_separate(self):
        d=self.revise()
        for prefix in ('original-','first-','before-',''):
            for v in tv.VIEWS:
                self.assertIn(prefix+v+'.png',q.read(d/'quality.json')['evidence'])
        self.assertIn('correction',q.state(d)['next_checks'])
        with self.assertRaises(ValueError):
            self.form(d)
        with self.assertRaises(ValueError):
            self.form(d,correction='pass:front|'+BEFORE['front'])
        self.assertEqual(self.form(d,correction='pass:front|手距已向原图收拢且衣领没有变动')['pending'],'sculpt')
        p=reviewed_plan(d,self.root/'more.json',**NOTES)
        self.assertEqual(self.board['first'],p['first'])
        self.assertNotEqual(p['first'],p['images'])
        (d/'before-back.png').write_bytes(b'wrong')
        with self.assertRaises(ValueError):
            q.state(d)

    def test_sheet_requires_attribution_and_no_invented_side(self):
        tri=dict(originals={'sheet':'d'*64},first=self.board['first'])
        with self.assertRaises(ValueError):
            tv.validate(tri,'form',CHECKS,list(tv.VIEWS))
        observations=dict(tri_front='pass:front|合图可见刘海止于眉上',
                          tri_side='pass:side|推断侧面鬓角下沿与嘴角平齐',
                          tri_back='pass:back|合图可见后脑发束之间留有间隙')
        tv.validate(tri,'form',observations,list(tv.VIEWS))

    def test_status_of_repeat_task_requests_three_views(self):
        task=self.args.task
        q.write(task,dict(request_id='fixture-1',mode='new',user_words='制作一个角色',model_goal=test_intent.goal()))
        result=test_intent.cli('brief.py','--status',task)
        self.assertEqual(json.loads(result.stdout)['next_action'],'review_three_views')
        result=test_intent.cli('brief.py','--request','继续优化，给模型提精度')
        data=json.loads(result.stdout)
        self.assertEqual(data['mode'],'existing')
        self.assertIn('threeview.py plan',data['refinement_rule'])
        self.assertIn('threeview.py review',data['refinement_rule'])
        self.assertIn('5～10',q.state(self.d)['refinement_rule'])

    def test_camera_must_match(self):
        for k,v in [('angle',-90),('frame',2),('ortho_scale',42),('target',[0,4,1])]:
            view=self.info['views']['side']
            old=view[k]
            view[k]=v
            with self.assertRaises(ValueError):
                tv.camera(self.info)
            view[k]=old

    def test_six_stages_replay_and_reject_corrupt_delivery(self):
        self.form(self.d)
        def check(folder,stage,notes):
            s=q.state(folder)
            self.assertIn('tri_front',s['next_checks'])
            observations={k:'pass:fixture '+k for k in q.STAGES[stage][1]}
            for v,note in zip(tv.VIEWS,notes):
                observations['tri_'+v]='pass:'+v+'|'+note
            observations['art_soft']='pass:front|柔光样片的脸颊过渡连续 '+stage
            auth=self.f.authority(folder,'final','confirmed') if stage=='final' else None
            q.record(folder,stage,'confirmed' if auth else 'checked','fixture',observations,authority=auth)
        check(self.d,'sculpt',['眉弓轮廓对齐眉尾','唇珠与鼻尖轮廓分开','后脑发束没有交叉'])
        check(self.d,'topology',['脸部网格边缘过渡完整','侧脸布线贴合颧骨','后颈发际线接缝连续'])
        paint=self.root/'paint'
        self.f.make(paint,['front','side','back','hero','blink','wave'],
                    prior=dict(folder='../白模',head=q.approved(self.d)[1]))
        check(paint,'surface',['额头明暗区域连续','侧发色带未偏离原图','后背衣领亮度一致'])
        check(paint,'rig',['肩袖回位不挡住脸','耳下发束位于衣领外','后领与头发间隙稳定'])
        check(paint,'final',['前发刘海轮廓对齐','鼻尖至下唇弧度符合参考','背部双髻和原图高度一致'])
        data=test_delivery.receipt()
        data['history']=data['history'][:2]
        data['history'][0]['decision']='assessed'
        data['history'][1]['decision']='confirmed'
        data['variations']=[]
        data['product']=dict(views=dict(white=dict.fromkeys(q.state(self.d)['review_views']),
                                        colour=dict.fromkeys(q.state(paint)['review_views'])))
        data['stages']={k:delivery.signature(q.read((self.d if k in q.ORDER[:3] else paint)/q.filename(k))) for k in q.ORDER}
        delivery.validate_reviews(data)
        del data['stages']['rig']['checks']['tri_back']
        with self.assertRaises(ValueError):
            delivery.validate_reviews(data)

    def test_reopen_uses_integer_frame(self):
        self.info['views']['front']['frame']=1.0
        replace(self.d/'clay.json',self.info)
        s=q.read(self.d/'quality.json')
        s['evidence']['clay.json']=q.digest(self.d/'clay.json')
        replace(self.d/'quality.json',s)
        reviewed_plan(self.d,self.plan,**dict(NOTES,fields=[]))
        a=SimpleNamespace(cmd='clay',plan=self.plan,no_render=False,size=256,ref=[])
        tv.preflight(a)
        self.assertIs(type(a.rest_frame),int)

    def test_metadata_alone_is_not_a_visual_change(self):
        def chunk(k,b):
            return len(b).to_bytes(4,'big')+k+b+bytes(4)
        keys=[]
        for n in (1,2):
            path=self.root/str(n)
            path.write_bytes(bytes.fromhex('89504e470d0a1a0a')+chunk(b'tEXt',str(n).encode())+chunk(b'IDAT',b'pixels'))
            keys.append(tv.render_key(path))
        self.assertEqual(*keys)

    def test_delivery_cannot_drop_reference_checks(self):
        self.form(self.d)
        data=test_delivery.receipt()
        data['stages']['form']=delivery.signature(q.read(self.d/q.filename('form')))
        data['history'][0]['decision']='assessed'
        data['product']=dict(views=dict(white=dict.fromkeys(q.state(self.d)['review_views'])))
        with self.assertRaisesRegex(ValueError,'Inconsistent'):
            delivery.validate_reviews(data)

    def test_legacy_master_and_read_only_reopen(self):
        self.assertTrue(intent.valid_goal(test_intent.assessment('front')))
        reopened=self.root/'reopen'
        self.f.make(reopened)
        args=SimpleNamespace(cmd='clay',plan=None,ref=[])
        for n in self.info['original_files'].values():
            (reopened/n).write_bytes((self.d/n).read_bytes())
        self.freeze(reopened,self.info,args)
        self.assertFalse(q.state(reopened)['evidence_ready'])
        with self.assertRaises(ValueError):
            reviewed_plan(reopened,self.plan,**NOTES)


if __name__=='__main__':
    unittest.main()
