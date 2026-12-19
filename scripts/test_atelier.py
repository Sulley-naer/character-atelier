"""Fast tests for design parsing and round-trip regressions. No Blender required."""
import copy
import unittest
import tempfile
from pathlib import Path
from design import validate, rebuild_card
from rig_audit import compare


class DesignTest(unittest.TestCase):
    card = dict(name='Claude',request='礼裙',inferred='背饰待定')

    def test_minimal(self):
        a = validate(self.card)
        self.assertEqual(a['pin'],'left')
        self.assertEqual(a['hair'],'cascade')

    def test_rebuild(self):
        resolved = validate(self.card)
        resolved['palette']['accent'] = 'AD80C0'
        resolved['references'] = {'sheet':dict(file='missing.png',sha256='abc')}
        frozen = rebuild_card(resolved)
        self.assertEqual(validate(frozen), frozen)
        self.assertEqual(frozen['palette']['accent'], 'AD80C0')
        self.assertEqual(frozen['references'], {})

    def test_invalid(self):
        for field in [dict(pin='both'),dict(eye_scale=True),dict(eye_scale=1.3),
                      dict(palette={'eyes':'blue'}),dict(style='unexpected'),dict(name=' ')]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate({**self.card,**field})

    def test_swatches(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'角色.png'
            p.write_bytes(b'dummy')
            ref=dict(file=p.name,observed='头发',samples=dict(hair=[.3,.4]))
            card=dict(self.card,references=dict(front=ref))
            self.assertEqual(validate(card,p.parent)['references']['front']['file'],str(p.resolve()))
            with self.assertRaises(ValueError):
                validate(dict(card,palette=dict(hair='112233')),p.parent)
            with self.assertRaises(ValueError):
                validate(dict(card,references=dict(front=ref,side=ref)),p.parent)
            ref['samples']['hair'][0]=1.1
            with self.assertRaises(ValueError):
                validate(card,p.parent)


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.src=dict(blender='test',fps=24,invalid={},hierarchy={'head':'neck'},
                      rest={'head':[0,0,1]},meshes={'hair':['head','neck']},
                      skin={'hair':[[0,0,1,{'head':.9,'neck':.1}]]},
                      frames={str(i):dict(pose={'head':[0,i,1]},morph={'blink':i%2}) for i in range(1,50)})
        self.dst=copy.deepcopy(self.src)

    def test_rounding(self):
        self.dst['frames']['17']['pose']['head'][0]=.00001
        self.assertEqual(compare(self.src,self.dst)['status'],'pass')

    def test_split_vertex(self):
        self.dst['skin']['hair'].append([-0.000001,0,1,{'neck':.1,'head':.9}])
        self.assertEqual(compare(self.src,self.dst)['status'],'pass')

    def test_corruption(self):
        for change in (lambda d: d['hierarchy'].update(head='root'),
                       lambda d: d['invalid'].update(hair=1),
                       lambda d: d['meshes'].clear(),
                       lambda d: d['skin']['hair'][0][3].update(head=.1,neck=.9),
                       lambda d: d['skin']['hair'].append([0,0,1,{'head':1}]),
                       lambda d: d['skin']['hair'].clear(),
                       lambda d: d.update(fps=30),
                       lambda d: d['frames'].pop('49'),
                       lambda d: d['frames']['27']['pose'].update(head=[0,27,1.004]),
                       lambda d: d['frames']['19']['morph'].update(blink=0),
                       lambda d: d['rest'].update(head=[1,0,1])):
            d=copy.deepcopy(self.src)
            change(d)
            self.assertEqual(compare(self.src,d)['status'],'fail')


if __name__=='__main__':
    unittest.main()
