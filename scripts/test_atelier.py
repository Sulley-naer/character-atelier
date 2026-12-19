"""Fast tests for design parsing and round-trip regressions. No Blender required."""
import copy
import json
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
        for name in ('claude','sora','ren','mizuki','akane','kaito','nagi','kaito-07','nagi-07','akane-07'):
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


class RefinedTest(unittest.TestCase):
    base = dict(name='Fixture',request='造型测试',inferred='参数卡',style='anime')

    def test_new_limits_and_rebuild(self):
        from design import SCULPT, PHYSIQUE
        self.assertEqual((len(SCULPT),len(PHYSIQUE)),(10,11))
        for group,fields in [('sculpt',SCULPT),('physique',PHYSIQUE)]:
            for field,(lo,hi) in fields.items():
                for x in (lo,hi):
                    card=validate({**self.base,group:{field:x}})
                    self.assertEqual(card[group][field],x)
                    self.assertEqual(card,rebuild_card(card))
                for x in [lo-.001,hi+.001,True,None,'1',float('nan'),float('inf')]:
                    with self.subTest(field=field,x=x),self.assertRaises(ValueError):
                        validate({**self.base,group:{field:x}})
            for value in (False,[],None,{'typo':1}):
                with self.assertRaises(ValueError):
                    validate({**self.base,group:value})
            with self.assertRaises(ValueError):
                validate({**self.base,'style':'chibi',group:{}})

    def test_opt_in(self):
        original=validate(self.base)
        self.assertTrue({'physique','sculpt','mark'}.isdisjoint(original))
        for mark in ['freckles','left','right','none']:
            card=validate(dict(self.base,sculpt={},mark=mark))
            self.assertEqual(card['mark'],mark)
            self.assertNotIn('physique',card)
        for extra in [dict(mark='none'),dict(sculpt={},mark='both')]:
            with self.assertRaises(ValueError):
                validate({**self.base,**extra})
        self.assertNotIn('sculpt',validate(dict(self.base,physique={})))

    def test_proportion_mapping(self):
        from anatomy import form
        import math
        card=validate(dict(self.base,physique=dict(reach=1.06,stance=1.25,shoulder_drop=.09),
                           identity={'shoulders':1.15}))
        a=(.702,.005,5.847)
        for region,p in [('arm',a),('leg',(.343,.015,.341)),('torso',(.33,-.3,4.51))]:
            x,y,z=form(p,card,region)
            self.assertEqual(form((-p[0],*p[1:]),card,region),(-x,y,z))
        self.assertAlmostEqual(form(a,card,'arm')[0],.702*1.15)
        self.assertAlmostEqual(form(a,card,'arm')[2],5.847-.09)
        self.assertAlmostEqual(form((.343,.015,.341),card,'leg')[0],.343*1.25)
        wrist=[p+q*2.31/math.sqrt(.276**2+.065**2+.959**2) for p,q in zip(a,(.276,-.065,-.959))]
        self.assertAlmostEqual(math.dist(form(a,card,'arm'),form(wrist,card,'arm')),2.31*1.06)
        second=copy.deepcopy(card)
        second['physique']['inseam']=1.07
        self.assertEqual(form(wrist,card,'arm'),form(wrist,second,'arm'))

    def test_preserve_reviewed_measurements(self):
        from atelier import reviewed_size
        original=dict(style='anime',heads=7.7)
        edited=dict(heads=7.5104,traits=dict(jaw_cm=14.886))
        self.assertEqual(reviewed_size(original,edited,copy.deepcopy(edited)),edited)
        self.assertIsNone(reviewed_size(dict(style='chibi'),None,None))
        for stale in (None,dict(edited,heads=7.7),dict(edited,traits=dict(jaw_cm=15.507))):
            with self.assertRaises(RuntimeError):
                reviewed_size(original,edited,stale)

    def test_section_after_hand_edit(self):
        from anatomy import section_width
        pts=[(-1,0,0),(1,0,0),(-3,0,1),(3,0,1)]
        edges=[(0,1),(1,3),(3,2),(2,0)]
        self.assertAlmostEqual(section_width(pts,edges,.25),3)
        self.assertAlmostEqual(section_width(pts,edges,0),2)
        self.assertAlmostEqual(section_width(pts,edges,1),6)
        with self.assertRaises(ValueError):
            section_width(pts,edges,2)

    def test_sewn_pants(self):
        from tailor import trousers,bind
        from collections import Counter
        for cut in (False,True):
            points,faces=trousers(cut)
            self.assertEqual(len(points),len(set(points)))
            edges=Counter((a,b) for face in faces for a,b in zip(face,face[1:]+face[:1]))
            self.assertEqual(len(points)-len(edges)//2+len(faces),2)
            self.assertTrue(all(n==1 and edges[b,a]==1 for (a,b),n in edges.items()))
            for p in points:
                weights=bind(p)
                self.assertAlmostEqual(sum(weights.values()),1)
                self.assertTrue(0<=min(weights.values())<=max(weights.values())<=1)
                if p[0]==0:
                    self.assertAlmostEqual(weights['thigh.L'],weights['thigh.R'])


class ReviewTest(unittest.TestCase):
    def setUp(self):
        import quality as q
        self.q=q
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.folder=self.root/'白模'
        self.views=sorted(q.REQUIRED|{'motion','blink','halfblink','bend'})
        self.make(self.folder)

    def make(self,d,views=None,geometry='pass',deferred=True,prior=None):
        d.mkdir()
        views=self.views if views is None else views
        src=d/'character.blend'
        src.write_bytes(b'fixture')
        report=dict(views=views,rig='untested',blend_sha256=self.q.digest(src))
        for view in views:
            (d/(view+'.png')).write_bytes(view.encode())
        if prior:
            report.update(rig='pass',source_sha256=self.q.digest(self.folder/'character.blend'))
            (d/'character.glb').write_bytes(b'glb')
            self.q.write(d/'rig-report.json',dict(status='pass',blend_sha256=self.q.digest(src),
                                                  glb_sha256=self.q.digest(d/'character.glb')))
            self.q.write(d/'palette.json',{})
        else:
            samples={v:{} for v in views}
            for v,frame,target in [('halfblink',17.5,.5),('blink',19,1.)]:
                if v in samples:
                    samples[v]=dict(frame=frame,blink_values=dict.fromkeys(self.q.CORE_BLINK,target))
            self.q.write(d/'clay.json',dict(views=samples,atelier=True,deferred=deferred,
                                            stress_pose=True,geometry=dict(status=geometry)))
        self.q.write(d/'report.json',report)
        self.q.start(d,src,report,prior)

    def decide(self,stage,decision='checked',folder=None):
        return self.q.record(folder or self.folder,stage,decision,'test fixture only',
                             {k:'synthetic observation' for k in self.q.STAGES[stage][1]})

    def shape(self):
        self.decide('form','delegated')
        self.decide('sculpt')
        self.decide('topology')

    def test_no_approval_or_skipping(self):
        for op in [lambda:self.q.approved(self.folder),lambda:self.decide('form'),
                   lambda:self.decide('topology'),lambda:self.q.record(self.folder,'form','confirmed','',{}),
                   lambda:self.q.record(self.folder,'form','confirmed','fixture',{})]:
            with self.assertRaises(ValueError):
                op()
        self.decide('form','confirmed')
        with self.assertRaises(ValueError):
            self.q.approved(self.folder)
        with self.assertRaises(ValueError):
            self.decide('form','confirmed')

    def test_failure_and_no_render(self):
        for d,opts in [('no-render',dict(views=[])),('bad-weights',dict(geometry='fail')),
                       ('missing-bend',dict(views=sorted(set(self.views)-{'bend'})))]:
            folder=self.root/d
            self.make(folder,**opts)
            with self.assertRaises(ValueError):
                self.decide('form','confirmed',folder)
        self.decide('form','rejected')
        self.assertEqual(self.q.state(self.folder)['rejected'],'form')
        with self.assertRaises(ValueError):
            self.decide('sculpt')
        with self.assertRaises(ValueError):
            self.q.approved(self.folder)

    def test_stale_input_or_evidence(self):
        self.shape()
        self.assertEqual(self.q.approved(self.folder)[0],self.folder.resolve()/'character.blend')
        for n in ['character.blend','front.png','clay.json','01-form.json','02-sculpt.json','quality.json']:
            p=self.folder/n
            before=p.read_bytes()
            p.write_bytes(before+b' ')
            with self.assertRaises(ValueError):
                self.q.approved(self.folder)
            p.write_bytes(before)
        (self.folder/'face.png').unlink()
        with self.assertRaises(ValueError):
            self.q.approved(self.folder)

    def test_extra_evidence_and_existing_source(self):
        f=self.root/'measurement.csv'
        f.write_bytes(b'1')
        self.q.record(self.folder,'form','confirmed','fixture',{k:'test' for k in self.q.STAGES['form'][1]},[f])
        f.write_bytes(b'2')
        with self.assertRaises(ValueError):
            self.q.state(self.folder)
        ext=self.root/'existing'
        self.make(ext,deferred=False)
        for s in self.q.ORDER[:3]:
            self.decide(s,'confirmed',ext)
        with self.assertRaises(ValueError):
            self.q.approved(ext)

    def test_bad_or_missing_blink_layer(self):
        info=self.q.read(self.folder/'clay.json')
        self.assertEqual(self.q.clay_blockers(info),[])
        for bad in (None,0.,float('nan'),False,.26):
            sample=copy.deepcopy(info)
            sample['views']['halfblink']['blink_values']['SM_Eye.R']=bad
            self.assertIn('SM_Eye.R',self.q.clay_blockers(sample)[0])
        del info['views']['blink']['blink_values']['SM_Lash.L']
        self.assertIn('SM_Lash.L',self.q.clay_blockers(info)[0])
        info['views']['halfblink']['frame']=17
        self.assertIn('17.5',self.q.clay_blockers(info)[0])

    def test_static_and_missing_evidence(self):
        info=self.q.read(self.folder/'clay.json')
        info['views']={v:{} for v in self.q.REQUIRED}
        info['atelier']=False
        self.assertEqual(self.q.clay_blockers(info),[])
        info['atelier']=True
        self.assertIn('bend',self.q.clay_blockers(info)[0])
        info['views']=self.views
        self.assertIn('双眼',self.q.clay_blockers(info)[0])

    def test_partial_review_does_not_unlock_color(self):
        path=self.folder/'clay.json'
        data=self.q.read(path)
        data['collection']='Only a sleeve'
        path.write_text(json.dumps(data),'utf8')
        manifest=self.folder/'quality.json'
        d=self.q.read(manifest)
        d['evidence']['clay.json']=self.q.digest(path)
        manifest.write_text(json.dumps(d),'utf8')
        self.shape()
        self.assertFalse(self.q.state(self.folder)['ready_to_develop'])

    def test_orthographic_target_depth(self):
        from gallery import framing
        f=dict(angle=0,frame=1,ortho_scale=2.,target=[0,-.4,1])
        g=dict(f,target=[0,.8,1])
        self.assertEqual(framing(f),framing(g))
        self.assertNotEqual(framing(dict(f,angle=90)),framing(dict(g,angle=90)))
        self.assertIsNone(framing({}))

    def test_review_sheet(self):
        import gallery
        out=self.root/'index.html'
        gallery.build([self.folder],out,['</script>'])
        s=out.read_text('utf8')
        self.assertIn('face.png',s)
        self.assertNotIn('"name": "</script>',s)
        with self.assertRaises(FileExistsError):
            gallery.build([self.folder],out)
        with self.assertRaises(ValueError):
            gallery.build([self.folder],self.root/'other.html',['a','b'])
        d=self.root/'empty'
        self.make(d,[])
        with self.assertRaises(ValueError):
            gallery.build([d],self.root/'empty.html')

    def test_changing_decision_or_replacing_report(self):
        self.shape()
        d=self.root/'new'
        self.make(d,['front','side','back','hero','blink','wave'],prior=dict(
            folder='../白模',head=self.q.approved(self.folder)[1]))
        src=d/'rig-report.json'
        before=src.read_bytes()
        src.write_bytes(b'{}')
        with self.assertRaises(ValueError):
            self.q.state(d)
        src.write_bytes(before)
        stage=self.folder/'03-topology.json'
        stage.write_bytes(stage.read_bytes()+b' ')
        with self.assertRaises(ValueError):
            self.q.state(d)

    def test_rejected_topology(self):
        self.decide('form','confirmed')
        self.decide('sculpt')
        self.decide('topology','rejected')
        self.assertEqual(self.q.state(self.folder)['rejected'],'topology')
        with self.assertRaises(ValueError):
            self.q.approved(self.folder)

    def test_chained_candidate(self):
        self.shape()
        d=self.root/'candidate'
        prior=dict(folder='../白模',head=self.q.approved(self.folder)[1])
        self.make(d,['front','side','back','hero','blink','wave'],prior=prior)
        self.assertEqual(self.q.state(d)['pending'],'surface')
        self.decide('surface','checked',d)
        self.decide('rig','checked',d)
        self.assertEqual(self.q.state(d)['delivery'],'pending')
        with self.assertRaises(ValueError):
            self.decide('final','checked',d)
        self.assertEqual(self.decide('final','confirmed',d)['delivery'],'review_complete')
        (self.folder/'face.png').write_bytes(b'new')
        with self.assertRaises(ValueError):
            self.q.state(d)


if __name__=='__main__':
    unittest.main()
