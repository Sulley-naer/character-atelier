"""Fast tests for design parsing and round-trip regressions. No Blender required."""
import copy
import unittest
import tempfile
from pathlib import Path
from design import validate, rebuild_card
from rig_audit import compare
from atelier import compare_base, grouped_reference, protected_delta, replay_value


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

    def test_cuts(self):
        for style in ('gown','sailor','pilot'):
            for hair in ('crop','bob','cascade','buns'):
                data=validate(dict(self.card,outfit=style,hair=hair,head_scale=.85,
                                   leg_scale=1.25,width_scale=1.04,pin='goggles'))
                self.assertEqual(data,rebuild_card(data))
                self.assertEqual(data['back'],'bow' if style=='gown' else 'plain')
        self.assertEqual(validate(self.card)['outfit'],'gown')

    def test_shape_bounds(self):
        for k,v in [('width_scale',True),('head_scale',.75),('leg_scale',1.6),
                    ('leg_scale',float('nan')),('head_scale','1'),('outfit','invalid')]:
            with self.subTest(k=k,v=v),self.assertRaises(ValueError):
                validate({**self.card,k:v})
        with self.assertRaises(ValueError):
            validate(dict(self.card,outfit='pilot',back='bow'))

    def test_examples(self):
        folder=Path(__file__).resolve().parent.parent/'references'
        import json
        for name in ('claude','sora','ren','mizuki','akane','kaito','nagi'):
            card=validate(json.loads((folder/(name+'.json')).read_text('utf8')))
            self.assertEqual(card,rebuild_card(card))

    def test_anime(self):
        self.assertEqual(validate(self.card)['style'],'chibi')
        for cut in ('long','bob'):
            for outfit in ('orbit','trousers'):
                for heads in (6.8,7.25,8):
                    card=validate(dict(self.card,style='anime',hair=cut,outfit=outfit,heads=heads))
                    self.assertEqual(rebuild_card(card),card)
                    self.assertNotIn('head_scale',card)
                    self.assertEqual(card['height_cm'],168)

    def test_identity_bounds(self):
        from design import IDENTITY
        anime=dict(self.card,style='anime')
        for key,(lo,hi) in IDENTITY.items():
            for x in (lo,hi):
                parsed=validate(dict(anime,identity={key:x}))
                self.assertEqual(parsed['identity'][key],x)
                self.assertEqual(rebuild_card(parsed),parsed)
            for x in (lo-.001,hi+.001,True,None,float('nan'),'1.0'):
                with self.subTest(key=key,x=x),self.assertRaises(ValueError):
                    validate(dict(anime,identity={key:x}))

    def test_identity_defaults(self):
        anime=dict(self.card,style='anime')
        base=validate(anime)
        self.assertEqual(base['earrings'],'drop')
        self.assertEqual(base['blush'],'lines')
        self.assertEqual(len(base['identity']),12)
        for key,value in base['identity'].items():
            self.assertEqual(value,0 if key in ('brow_angle','eye_tilt') else 1)
        for extra in ({'identity':[]},{'identity':{'typo':1}},{'earrings':'gold'},{'blush':'red'}):
            with self.assertRaises(ValueError):
                validate({**anime,**extra})
        with self.assertRaises(ValueError):
            validate(dict(self.card,identity={}))

    def test_matched_pair(self):
        import json
        folder=Path(__file__).resolve().parent.parent/'references'
        a,b=[validate(json.loads((folder/(n+'.json')).read_text('utf8'))) for n in ('kaito','nagi')]
        for key in ('request','name','inferred'):
            a.pop(key)
            b.pop(key)
        self.assertNotEqual(a.pop('identity'),b.pop('identity'))
        self.assertEqual(a,b)

    def test_courier_mix(self):
        for hair in ('swept','bob','long'):
            for outfit in ('orbit','trousers','courier'):
                for earrings in ('none','stud','drop'):
                    c=validate(dict(self.card,style='anime',hair=hair,outfit=outfit,earrings=earrings))
                    self.assertEqual(c,rebuild_card(c))

    def test_anime_invalid(self):
        for k,v in [('heads',6.7),('heads',8.1),('heads',True),('height_cm',200),
                    ('height_cm',float('nan')),('leg_scale',1),('head_scale',1),
                    ('outfit','gown'),('pin','goggles'),('hair','buns'),('width_scale',1.2)]:
            with self.subTest(k=k,v=v),self.assertRaises(ValueError):
                validate({**self.card,'style':'anime',k:v})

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


    def test_baseline(self):
        self.dst['meshes']['dress']=['neck']
        self.dst['skin']['dress']=[[1,2,3,{'neck':1}]]
        def check():
            return compare_base(self.src,self.dst,{'layer':['dress']})['status']
        self.assertEqual(check(),'pass')
        self.dst['skin']['hair']*=2
        self.assertEqual(check(),'fail')
        self.dst['skin']['hair'].pop()
        self.dst['frames']['18']['pose']['head'][0]=.1
        self.assertEqual(check(),'fail')
        with self.assertRaises(RuntimeError):
            compare_base(self.src,self.dst,{'layer':['hair','dress']})

    def test_join_map(self):
        self.src['meshes']['pin']=['head']
        self.src['skin']['pin']=[[0,0,2,{'head':1}]]
        result=grouped_reference(self.src,{'merged':['hair','pin']})
        self.assertEqual(result['meshes'],{'merged':['head','neck']})
        self.assertEqual(len(result['skin']['merged']),2)
        for bad in [{'a':['hair']},{'a':['hair','pin'],'b':['hair']},
                    {'a':['pin','hair'],'b':[]},{'a':['hair','bad']}]:
            with self.subTest(bad=bad), self.assertRaises(RuntimeError):
                grouped_reference(self.src,bad)


class WardrobeTest(unittest.TestCase):
    def setUp(self):
        self.before=dict(armatures={'rig':{}},actions={'wave':'clip'},images={},libraries=[],
                         objects={'face':{'geometry':'sculpt'},'hair':{'geometry':'curl'}},
                         materials={'skin':{'base':'warm'}})
        self.groups={'dress':['cuff']}
        self.after=copy.deepcopy(self.before)
        self.after['objects']['cuff']=dict(type='MESH',armature='rig',collections=['dress'],slots=['silk'])
        self.after['materials']['silk']=dict(name='silk',roughness=.54,driven=False)

    def test_protected_delta(self):
        self.assertEqual(protected_delta(self.before,self.after,self.groups),2)
        for change in [lambda d:d['objects']['face'].update(geometry='other'),
                       lambda d:d['objects'].pop('hair'),
                       lambda d:d['materials']['skin'].update(base='cold'),
                       lambda d:d['actions'].clear(),
                       lambda d:d['objects']['cuff'].update(armature='other'),
                       lambda d:d['objects']['cuff'].update(collections=['hair']),
                       lambda d:d['objects']['cuff'].update(slots=['missing'])]:
            bad=copy.deepcopy(self.after)
            change(bad)
            with self.assertRaises(RuntimeError):
                protected_delta(self.before,bad,self.groups)
        with self.assertRaises(RuntimeError):
            protected_delta(self.before,self.after,{'dress':['cuff','cuff']})

    def test_replay(self):
        current=copy.deepcopy(self.after)
        current['objects']['hair']['geometry']='hand adjusted'
        edit=copy.deepcopy(self.after)
        edit['objects']['cuff']['slots']=['local']
        edit['materials']['local']=dict(name='local',roughness=.78,driven=False)
        self.assertEqual(replay_value(self.after,current,edit,'cuff',0),.78)
        for change in [lambda d:d['objects']['cuff'].update(geometry='new'),
                       lambda d:d['materials']['silk'].update(roughness=.2),
                       lambda d:d['objects'].pop('cuff'),
                       lambda d:d['armatures'].clear()]:
            bad=copy.deepcopy(current)
            change(bad)
            with self.assertRaises(RuntimeError):
                replay_value(self.after,bad,edit,'cuff',0)
        edit['objects']['face']['geometry']='stale'
        with self.assertRaises(RuntimeError):
            replay_value(self.after,current,edit,'cuff',0)


if __name__=='__main__':
    unittest.main()
