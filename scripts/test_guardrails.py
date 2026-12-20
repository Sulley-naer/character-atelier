"""Regression cases for local editing, review evidence and request routing."""
import json
from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import atelier
from blender_compat import action_curves, cpu_denoising
import brief
import quality as q
import rig_audit
import selection


class IntakeTests(unittest.TestCase):
    def test_rephrased_requests(self):
        for words, keys in [
            ('换了动捕后走路像在溜冰', {'G10','F18'}),
            ('电脑断电了，还能找回进度吗', {'L04','H07'}),
            ('木扣太软，固定一下，不要拉扯系带', {'D11','E15','G04'}),
            ('发给乙方前把能给的挑出来', {'I05','L06'}),
            ('灯一转就晃眼，原来的刺绣不能动', {'K04','E18','K05'}),
            ('这个模型进实机能操作了么', {'I08','M06'}),
            ('刚才那版帮我存一下', {'L01','H05'}),
            ('另存一份换共享贴图', {'L02','K05'}),
            ('两套都没看上，脸别动', {'H02','H11'}),
            ('追加后视角的原画', {'J03','C14'}),
        ]:
            with self.subTest(words=words):
                self.assertTrue(keys<=set(brief.suggest(words)[:12]))

    def test_fees_and_physical_fasteners(self):
        for text in ('木扣别弯','金扣子换铜色','把袖扣改成银的'):
            self.assertNotIn('A10',brief.suggest(text))
        for text in ('会扣积分吗','别再扣款','已经扣过一次费','改好衣服袖子木扣镜像保存以后别再上传'):
            self.assertIn('A10',brief.suggest(text)[:12])

    def test_unknown_request_does_not_start_a_character(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'draft.json'
            args=[sys.executable,'-B','-X','utf8',brief.__file__,'--request','嗯嗯嗯','--new',str(path)]
            data=json.loads(subprocess.check_output(args))
            draft=q.read(path)
            self.assertEqual(data['rules'],[])
            self.assertEqual(draft['open_questions'],[data['clarification']])
            self.assertIsNone(draft['edit_scope'])
            self.assertEqual(draft['selected_rules'],[])

    def test_rule_ids_and_case_coverage(self):
        for _,ids in brief.FOCUS+brief.SIGNALS:
            self.assertTrue(set(ids.split())<=brief.RULE.keys())
        for case in brief.CASE.values():
            with self.subTest(case=case['case_id']):
                self.assertTrue(set(brief.suggest(case['prompt'])[:12]).intersection(case['check']))


class GuardTests(unittest.TestCase):
    def test_recorded_scope(self):
        scope=dict(operation='finish',source_sha256='a'*64,target='Left',slot=0,roughness=.42)
        task=dict(request_id='fixture',selected_rules=['F06'],edit_scope=scope)
        args=('finish','a'*64,'Left',0,.42)
        atelier.check_edit_scope(task,*args)
        for key,value in zip(scope,('replay','b'*64,'Right',True,.41)):
            with self.subTest(field=key),self.assertRaises(RuntimeError):
                atelier.check_edit_scope(dict(task,edit_scope={**scope,key:value}),*args)
        for bad in (dict(edit_scope=None),dict(selected_rules=[]),dict(selected_rules=['X999'])):
            with self.assertRaises(RuntimeError):
                atelier.check_edit_scope({**task,**bad},*args)

    def test_rig_relative_placement(self):
        base=dict(frame=1,rig='Armature',axes=[1,0,0,0,1,0,0,0,1],origin=[1,1,1],peers={})
        atelier.check_placement(base,dict(base))
        for change in (dict(frame=2),dict(rig=None),dict(origin=[-1,1,1]),dict(axes=[-1]+base['axes'][1:])):
            with self.assertRaises(RuntimeError):
                atelier.check_placement(base,{**base,**change})

    def test_untested_and_legacy(self):
        for text in ('未测','没测过','未核实','未 授 权','待审','检查失败','未收到确认，也未获授权',
                     'NOT TESTED','untested','pending','fail','NO AUTHORIZATION','N/A','...'):
            with self.subTest(text=text),self.assertRaises(ValueError):
                q.validate_decision('sculpt','checked','fixture',dict(anatomy='front view',layers=text))
            with self.subTest(text=text),self.assertRaises(ValueError):
                q.validate_decision('sculpt','checked','fixture',
                                    dict(anatomy='pass:front view',layers='pass:'+text),strict=True)
        legacy=dict(anatomy='front view',layers='hair ends clear of collar')
        q.validate_decision('sculpt','checked','fixture',legacy)
        with self.assertRaises(ValueError):
            q.validate_decision('sculpt','checked','fixture',legacy,strict=True)
        q.validate_decision('form','rejected','五官未通过复核',{})

    def test_selection_needs_observations(self):
        row=dict(schema=selection.SCHEMA,decision='delegated',basis='fixture',review_protocol=2,
                 checks=dict(match='pass:高光收窄',protected='pass:右袖未变'))
        selection.decision(row)
        for bad in ('pass:未测','failed:右袖变色','unchecked','pending:还没看'):
            with self.assertRaises(ValueError):
                selection.decision(dict(row,checks=dict(row['checks'],protected=bad)))


class CompatibilityTests(unittest.TestCase):
    def test_legacy_and_layered_actions(self):
        legacy=SimpleNamespace(fcurves=[1,2])
        layered=SimpleNamespace(layers=[SimpleNamespace(strips=[SimpleNamespace(
            channelbags=[legacy,SimpleNamespace(fcurves=[3])])])])
        self.assertEqual(list(action_curves(legacy)),[1,2])
        self.assertEqual(list(action_curves(layered)),[1,2,3])

    def test_oidn_probe(self):
        for module, expected in [(SimpleNamespace(with_openimagedenoise=False),False),
                                 (SimpleNamespace(with_openimagedenoise=True),True),
                                 (SimpleNamespace(),True)]:
            with patch.dict('sys.modules',{'_cycles':module}):
                self.assertIs(cpu_denoising(),expected)

    def test_legacy_split_only_for_single_glb_clip(self):
        action=SimpleNamespace(frame_range=(1.,49.))
        extra=SimpleNamespace(frame_range=(2.,35.))
        clip={'channels':[{}]}
        for count in (0,1,2):
            with patch('surface_review.read_glb',return_value=(dict(animations=[clip]*count),b'')):
                if count==1:
                    self.assertEqual(rig_audit.imported_range([action,extra],None),(1,49))
                    for bad in ([],[action,SimpleNamespace(layers=[])],[SimpleNamespace(frame_range=(1.5,49.))]):
                        with self.assertRaises(ValueError):
                            rig_audit.imported_range(bad,None)
                else:
                    with self.assertRaises(ValueError):
                        rig_audit.imported_range([action],None)


if __name__=='__main__':
    unittest.main()
