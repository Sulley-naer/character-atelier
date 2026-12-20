"""Fast tests for design parsing and round-trip regressions. No Blender required."""
import copy
import json
import unittest
import tempfile
from pathlib import Path
from design import validate, rebuild_card
from rig_audit import compare
from atelier import compare_base, grouped_reference, protected_delta, replay_value


class MotionLayerTests(unittest.TestCase):
    def setUp(self):
        import math
        import stage_checks
        from envelopes import envelopes
        self.check=stage_checks
        samples=[.01*math.sin(math.pi*i/24) for i in range(49)]
        self.curves=envelopes(49,samples,samples,24)
        core=['SM_Mouth','SM_Lip','SM_Face','SM_Brow.L','SM_Brow.R']
        self.plan=dict(curves=self.curves,targets=dict(Smile=core,Curious=core,Focus=core,
                        WispLeft=['Strand'],WispRight=['Strand']))
        self.original={str(i+1):dict(pose={'head':[i]},morph={'eye/Blink':int(i==18)}) for i in range(49)}
        self.copy=copy.deepcopy(self.original)
        for channel,items in self.plan['targets'].items():
            values=self.check.weights(self.curves,channel)
            for obj in items:
                for f,v in enumerate(values,1):
                    self.copy[str(f)]['morph'][obj+'/'+channel]=round(v,6)

    def test_response_settles_and_limits(self):
        for key,values in self.curves.items():
            self.assertEqual(values[0],0.)
            self.assertEqual(values[-1],0.)
            self.assertLessEqual(max(map(abs,values)),1.)
        for k,f in [('Smile',24),('Curious',8),('Focus',40)]:
            self.assertEqual(self.curves[k][f-1],1.)
        for k in ('Lock','Wisp','Hem'):
            self.assertLess(min(self.curves[k]),0)
            self.assertGreater(max(self.curves[k]),0)
            left,right=(self.check.weights(self.curves,k+side) for side in ('Left','Right'))
            self.assertEqual([x-y for x,y in zip(left,right)],self.curves[k])
            self.assertTrue(all(not x*y for x,y in zip(left,right)))

    def test_stationary_support(self):
        from envelopes import envelopes
        values=envelopes(49,[1.]*49,[0.]*49,24)
        for k in ('Lock','Wisp','Hem'):
            self.assertEqual(values[k],[0.]*49)

    def test_invalid_inputs(self):
        from envelopes import envelopes,pulse,follow
        with self.assertRaises(ValueError):pulse(1,2,2,1)
        for n,rate in [(49,0),(48,24),(49,float('nan')),(49,4)]:
            with self.assertRaises(ValueError):envelopes(n,[0.]*n,[0.]*n,rate)
        for limit in (0,-1,float('inf')):
            with self.assertRaises(ValueError):follow([1]*49,24,2,.5,limit,1)
        with self.assertRaises(ValueError):follow([1]*48+[float('nan')],24,2,.5,1,1)

    def test_preservation(self):
        self.assertEqual(self.check.verify_tracks(self.plan,self.copy,self.original),17)
        for group,k in [('pose','head'),('morph','eye/Blink'),('morph','SM_Face/Smile'),
                        ('morph','Strand/WispRight')]:
            altered=copy.deepcopy(self.copy)
            altered['19'][group][k]=.313
            with self.assertRaises(ValueError):self.check.verify_tracks(self.plan,altered,self.original)

    def test_unpaired_or_unlisted_key(self):
        for key in ('WispRight','Curious'):
            plan=copy.deepcopy(self.plan)
            del plan['targets'][key]
            with self.assertRaises(ValueError):self.check.verify_tracks(plan,self.copy,self.original)
        self.copy['1']['morph']['Unknown']=1
        with self.assertRaises(ValueError):self.check.verify_tracks(self.plan,self.copy,self.original)

    def test_protected_inventory(self):
        old=dict(armatures={},materials={},images={'A':'sha'},libraries=[],blender='5.3',
                 objects={'face':dict(keys=[],shape=None,geometry='XYZ',uv_digest='uv')},actions={'blink':1})
        new=copy.deepcopy(old)
        new['objects']['face'].update(keys=['Basis','Smile'],shape='sha')
        new['actions']['smile']=2
        plan=dict(targets=dict(Smile=['face']))
        self.assertEqual(self.check.protect(old,new,plan),1)
        for k in ('geometry','uv_digest','keys'):
            change=copy.deepcopy(new)
            change['objects']['face'][k]='changed'
            with self.assertRaises(ValueError):self.check.protect(old,change,plan)
        for k in ('images','actions'):
            with self.assertRaises(ValueError):self.check.protect(old,dict(new,**{k:{}}),plan)

    def test_jacket_membership(self):
        import layers
        complete=layers.KEEP|layers.CORE|{'SM_Skirt','Bow'}
        coat=layers.CORE|{'Bow'}
        for off in (False,True):
            seen=complete-coat if off else complete
            self.assertEqual(layers.validate(complete,coat,seen,off),sorted(seen))
            for broken in (coat-{'SM_Back'},coat|{'SM_Skirt'},coat|{'SM_Face'}):
                with self.assertRaises(ValueError):layers.validate(complete,broken,seen,off)
            with self.assertRaises(ValueError):layers.validate(complete,coat,seen-{'SM_Body'},off)
            with self.assertRaises(ValueError):layers.validate(complete,coat,seen,not off)


class SurfaceProofTest(unittest.TestCase):
    def setUp(self):
        import surface_review,hashlib,struct
        self.module=surface_review
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        (self.folder/'textures').mkdir()
        png=b'\x89PNG\r\n\x1a\n'+bytes(8)+struct.pack('>II',512,512)
        zones=dict(Portrait='SM_Face',Lock='SM_Pony',Crown='SM_Crown',Iris='SM_Iris.L',
                   Halo='SM_Halo.L',SleeveL='SM_Sleeve.L',SleeveR='SM_Sleeve.R')
        textures={}
        for zone,name in zones.items():
            target='textures/AT_'+zone+'.png'
            (self.folder/target).write_bytes(png)
            textures[zone]=dict(objects=[name],sha256=hashlib.sha256(png).hexdigest(),
                                size=[512,512],file=target)
        names=set(zones.values())|surface_review.ESSENTIAL
        charts={k:dict(collapsed=0,overlap_pairs=0,charts=1,triangles=4,coverage=.36,
                       stretch_median=1.15,stretch_p95=1.91) for k in names}
        self.record=dict(schema='atelier-surface-1',status='pass',profile='satin',
                         charts=charts,textures=textures,objects=len(charts),textured=len(textures))

    def test_auto_surface_keeps_old_cards(self):
        select=self.module.profile
        self.assertEqual(select('auto',{}),'palette')
        self.assertEqual(select('auto',{'construction':{}}),'palette')
        self.assertEqual(select('auto',dict(silhouette={},outfit='haori')),'plum')
        self.assertEqual(select('auto',dict(silhouette={},outfit='gi')),'satin')
        self.assertEqual(select('satin',dict(style='anime',construction={})),'satin')
        for name in ('plum','broken','satin'):
            with self.assertRaises(ValueError):select(name,{'style':'chibi'})

    def test_modified_texture(self):
        files=self.module.image_files(self.folder,self.record)
        self.assertEqual(len(files),7)
        files[0].write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'Texture changed'):
            self.module.image_files(self.folder,self.record)

    def test_reject_degenerate_uv_or_missing_target(self):
        for settings in [dict(collapsed=1),dict(overlap_pairs=7),dict(triangles=0),dict(coverage=0),
                         dict(stretch_p95=float('nan')),dict(stretch_median=.82)]:
            row=copy.deepcopy(self.record)
            row['charts']['SM_Face'].update(settings)
            with self.assertRaisesRegex(ValueError,'UV check'):
                self.module.image_files(self.folder,row)
        self.record['textures']['Lock']['objects']=['SM_Face']
        with self.assertRaisesRegex(ValueError,'texture targets'):
            self.module.image_files(self.folder,self.record)

    def test_block_unknown_relative_path(self):
        self.record['textures']['Crown']['file']='../changed.png'
        with self.assertRaisesRegex(ValueError,'texture name'):
            self.module.image_files(self.folder,self.record)

    def test_reject_malformed_glb_buffer(self):
        import struct
        p=self.folder/'asset.glb'
        head=b'{"buffers":[{"byteLength":3,"uri":"file.png"}]}'
        p.write_bytes(struct.pack('<4sIII4s',b'glTF',2,31+len(head),len(head),b'JSON')+head+
                      struct.pack('<I4s',3,b'BIN\0')+b'123')
        with self.assertRaisesRegex(ValueError,'External buffer'):
            self.module.read_glb(p)
        p.write_bytes(p.read_bytes()[:-1])
        with self.assertRaisesRegex(ValueError,'Bad GLB'):
            self.module.read_glb(p)


class ShapeAndFitTest(unittest.TestCase):
    def setUp(self):
        import calibrate
        self.m=calibrate
        self.ref=Path(__file__).resolve().parents[1]/'references'
        self.c=validate(dict(style='anime',name='Fit',request='study',inferred='test',relief={},
                      heads=7.68,width_scale=1.035,physique=dict(inseam=1.018,pelvis=1.042,
                      stance=1.159,shoulder_drop=.067,reach=1.016),identity=dict(shoulders=1.187)))
        self.target=dict(schema='atelier-front-1',width=900,height=1400,
                         points=self.m.project(self.c,450,1350,1300))

    def test_both_designs_round_trip(self):
        for name in ('ruri','itsuki'):
            data=json.loads((self.ref/(name+'-10.json')).read_text('utf8'))
            card=validate(data)
            self.assertEqual(validate(card),card)
            self.assertIn('silhouette',card)
            self.assertIn('relief',card)

    def test_compatibility(self):
        c=dict(style='anime',name='Old',request='study',inferred='test',relief={})
        self.assertNotIn('silhouette',validate(c))
        for k,v in [('hair','pony'),('hair','chignon'),('outfit','haori'),('outfit','gi')]:
            d=validate(dict(c,**{k:v}))
            self.assertEqual(d['silhouette']['swing'],0)
            self.assertIn('construction',d)
            self.assertIn('physique',d)
        with self.assertRaises(ValueError):
            validate(dict(c,style='chibi',silhouette={}))

    def test_silhouette_controls_are_bounded(self):
        import design
        for k,(lo,hi) in design.SILHOUETTE.items():
            for value in (lo-.0001,hi+.0001,False,float('nan')):
                with self.assertRaisesRegex(ValueError,k):
                    validate(dict(self.c,silhouette={k:value}))

    def test_fit_and_reproject(self):
        base=validate(dict(self.c,heads=7.25,identity={},physique={}))
        before=copy.deepcopy(base)
        result,info=self.m.solve(base,self.target)
        self.assertEqual(base,before)
        self.assertEqual(result,self.c)
        self.assertFalse(info['check_pose'])
        self.assertEqual(info['worst_px'],0)
        self.assertEqual(result['height_cm'],base['height_cm'])

    def test_block_incomplete_asymmetric_or_bad_labels(self):
        for key,p in [('crown',[0,350]),('shoulderL',[300,150]),('kneeL',[450,1300]),
                      ('hipL',[5000,540]),('ankleR',[False,1000]),('wristR',[110,float('nan')]),
                      ('ankleR',[float('inf'),100])]:
            t=copy.deepcopy(self.target)
            t['points'][key]=p
            with self.assertRaises(ValueError):
                self.m.solve(self.c,t)
        del self.target['points']['wristR']
        with self.assertRaisesRegex(ValueError,'wristR'):
            self.m.solve(self.c,self.target)

    def test_no_unreported_clipping(self):
        self.target['points']['chin'][1]-=18
        with self.assertRaisesRegex(ValueError,'Outside'):
            self.m.solve(self.c,self.target)
        result,info=self.m.solve(self.c,self.target,True)
        self.assertEqual(result['heads'],8)
        self.assertIn('heads',info['clamped'])
        self.assertTrue(info['check_pose'])

    def test_residual_without_free_knee(self):
        for side in 'LR':
            self.target['points']['knee'+side][1]+=25
        result,info=self.m.solve(self.c,self.target)
        self.assertEqual(info['worst_px'],25)
        self.assertTrue(info['check_pose'])

    def test_image_binding_and_preserve_palette_samples(self):
        import contextlib,hashlib,io
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            root=Path(tmp)
            image=root/'示例.png'
            image.write_bytes(b'\x89PNG\r\n\x1a\n'+bytes(8)+(900).to_bytes(4,'big')+(1400).to_bytes(4,'big'))
            card=root/'c.json'
            card.write_text(json.dumps(dict(self.c,palette={'eyes':'395F6A'},references={
                'front':dict(file=image.name,observed='Blue',samples={'hair':[.1,.4]})})),'utf8')
            marks=root/'m.json'
            marks.write_text(json.dumps(self.target),'utf8')
            output=root/'out'
            args=[str(p) for p in (card,image,marks,'--out',output)]
            with self.assertRaisesRegex(ValueError,'mismatch'):
                self.m.main(args)
            self.assertFalse(output.exists())
            self.target['sha256']=hashlib.sha256(image.read_bytes()).hexdigest()
            marks.write_text(json.dumps(self.target),'utf8')
            self.m.main(args)
            selected=validate(json.loads((output/'fitted.json').read_text('utf8')),output)
            self.assertEqual(selected['palette']['eyes'],'395F6A')
            self.assertEqual(selected['references']['front']['samples'],{'hair':[.1,.4]})
            with self.assertRaises(FileExistsError):
                self.m.main(args)


class SculptMotionTest(unittest.TestCase):
    def test_output_is_separate_and_never_overwritten(self):
        import contextlib,io,sculpt_motion
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp,patch.object(sculpt_motion,'check') as check:
            root=Path(tmp)
            source=root/'review'
            source.mkdir()
            old=root/'used.json'
            old.write_bytes(b'preserve')
            cases=[(source/'result.json',[source]),(old,[source]),(root/'x.txt',[source]),
                   (root/'missing'/'x.json',[source]),(root/'x.json',[source,source])]
            with contextlib.redirect_stderr(io.StringIO()):
                for output,folders in cases:
                    with self.subTest(output=output),self.assertRaises(SystemExit):
                        sculpt_motion.main([*(str(p) for p in folders),'--out',str(output)])
            check.assert_not_called()
            self.assertEqual(old.read_bytes(),b'preserve')
            self.assertFalse(list(source.iterdir()))

    def test_multiple_masters_and_failed_evidence(self):
        import contextlib,io,sculpt_motion
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp,patch.object(sculpt_motion,'check') as run:
            root=Path(tmp)
            dirs=[root/name for name in ('Kaito','弥月')]
            for folder in dirs:
                folder.mkdir()
            args=[*(str(p) for p in dirs),'--out']
            ok=dict(status='pass',errors=[])
            fail=dict(status='fail',errors=[[31,'intersections']])
            run.side_effect=[ok,ok,ok,fail]
            report=root/'通过.json'
            with contextlib.redirect_stdout(io.StringIO()):
                sculpt_motion.main([*args,str(report)])
            self.assertEqual(json.loads(report.read_text('utf8')),{'Kaito':ok,'弥月':ok})
            report=root/'失败.json'
            with self.assertRaisesRegex(ValueError,'Review failed'):
                sculpt_motion.main([*args,str(report)])
            self.assertEqual(json.loads(report.read_text('utf8')),{'Kaito':ok,'弥月':fail})
            self.assertEqual(run.call_count,4)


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

    def test_undo_after_unrelated_edits(self):
        from atelier import restored_inventory
        edit=copy.deepcopy(self.after)
        edit['objects']['cuff']['slots']=['local']
        edit['materials']['local']=dict(name='local',roughness=.78,driven=False)
        current=copy.deepcopy(edit)
        current['objects']['hair']['geometry']='new curls'
        current['actions']['blink']='new timing'
        expected=copy.deepcopy(self.after)
        expected['objects']['hair']['geometry']='new curls'
        expected['actions']['blink']='new timing'
        restored=restored_inventory(self.after,edit,current,'cuff',0,.78)
        self.assertEqual(expected,restored)
        self.assertEqual(current['objects']['cuff']['slots'],['local'])
        for change in (lambda d:d['objects']['hair'].update(slots=['local']),
                       lambda d:d['objects']['cuff'].update(geometry='new cut'),
                       lambda d:d['materials']['local'].update(roughness=.11),
                       lambda d:d['materials']['silk'].update(driven=True),
                       lambda d:d['armatures'].clear()):
            bad=copy.deepcopy(current)
            change(bad)
            with self.assertRaises(RuntimeError):
                restored_inventory(self.after,edit,bad,'cuff',0,.78)

    def test_replay_protects_mapped_source(self):
        from atelier import diff
        base=copy.deepcopy(self.after)
        base['objects']['cuff']['uv_digest']='UV map and seams'
        base['images']['sleeve']=dict(sha256='packed A',packed=True)
        edit=copy.deepcopy(base)
        edit['objects']['cuff']['slots']=['local']
        edit['materials']['local']=dict(name='local',roughness=.78,driven=False)
        self.assertEqual(diff(base,edit,'cuff',0,.78),'pass')
        for change in (lambda d:d['objects']['cuff'].update(uv_digest='bad'),
                       lambda d:d['images']['sleeve'].update(sha256='packed B')):
            bad=copy.deepcopy(edit)
            change(bad)
            self.assertNotEqual(diff(base,bad,'cuff',0,.78),'pass')
            with self.assertRaises(RuntimeError):
                replay_value(base,base,bad,'cuff',0)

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


class ConstructionTest(unittest.TestCase):
    card = dict(name='Fixture',request='白模',inferred='按卡片生成',style='anime')

    def test_upgrade_is_opt_in(self):
        old=validate(self.card)
        self.assertTrue({'construction','sculpt','physique'}.isdisjoint(old))
        parsed=validate(dict(self.card,construction={}))
        self.assertEqual(parsed['construction'],dict(definition=1,ease=1,folds=1,volume=1,flow=1,part=0,flare=1))
        self.assertEqual(len(parsed['sculpt']),10)
        self.assertEqual(len(parsed['physique']),11)
        self.assertEqual(parsed,rebuild_card(parsed))
        for k in old:
            self.assertEqual(parsed[k],old[k])
        with self.assertRaises(ValueError):
            validate(dict(self.card,style='chibi',construction={}))

    def test_high_surface_requires_explicit_anime_card(self):
        from design import RELIEF
        fresh=validate(dict(self.card,relief={}))
        self.assertEqual(fresh['relief'],dict.fromkeys(RELIEF,1))
        self.assertEqual(fresh,rebuild_card(fresh))
        self.assertTrue({'sculpt','physique','construction'}<=set(fresh))
        self.assertNotIn('relief',validate(dict(self.card,construction={})))
        with self.assertRaises(ValueError):
            validate(dict(self.card,style='chibi',relief={}))

    def test_high_surface_ranges(self):
        from design import RELIEF
        for key,(lo,hi) in RELIEF.items():
            for v in (lo,hi):
                actual=validate(dict(self.card,relief={key:v}))
                self.assertEqual(actual['relief'][key],v)
                self.assertEqual(actual,rebuild_card(actual))
            for bad in (None,True,False,lo-.001,hi+.001,'1',float('nan'),float('inf')):
                with self.subTest(key=key,bad=bad),self.assertRaises(ValueError):
                    validate(dict(self.card,relief={key:bad}))
        for bad in ([],None,{'typo':1},False):
            with self.assertRaises(ValueError):
                validate(dict(self.card,relief=bad))

    def test_high_surface_keeps_existing_identity(self):
        folder=Path(__file__).resolve().parent.parent/'references'
        profiles=[]
        for name in ('kaito','nagi','akane','mizuki'):
            def example(version):
                return validate(json.loads((folder/(name+'-'+version+'.json')).read_text('utf8')))
            latest=example('09')
            self.assertEqual(rebuild_card(latest),latest)
            profiles.append(latest.pop('relief'))
            self.assertEqual(latest,example('08'))
        self.assertEqual(len({tuple(x.values()) for x in profiles}),4)

    def test_scalp_coverage(self):
        from construction_review import coverage_ok,COVERAGE
        intact=dict(samples=4883,uncovered=0,minimum_heads=.011,required_heads=COVERAGE)
        self.assertTrue(coverage_ok(intact))
        for issue in (dict(samples=0),dict(samples=True),dict(minimum_heads=float('nan')),
                      dict(minimum_heads=.00399),dict(minimum_heads=1),dict(uncovered=17),
                      dict(uncovered=False),dict(required_heads=.001)):
            self.assertFalse(coverage_ok(dict(intact,**issue)))
        self.assertFalse(coverage_ok(None))

    def test_construction_limits(self):
        from design import CONSTRUCTION
        for k,(lo,hi) in CONSTRUCTION.items():
            for v in (lo,hi):
                c=validate(dict(self.card,construction={k:v}))
                self.assertEqual(c['construction'][k],v)
                self.assertEqual(c,rebuild_card(c))
            for v in (lo-.0001,hi+.0001,None,True,'1',float('inf'),float('nan')):
                with self.subTest(key=k,value=v),self.assertRaises(ValueError):
                    validate(dict(self.card,construction={k:v}))
        for bad in ([],{'typo':1},None,1,False):
            with self.assertRaises(ValueError):
                validate(dict(self.card,construction=bad))

    def test_constructed_examples_preserve_identities(self):
        folder=Path(__file__).resolve().parent.parent/'references'
        def card(n):
            return validate(json.loads((folder/(n+'.json')).read_text('utf8')))
        new=[]
        for name in ('kaito','nagi','akane','mizuki'):
            c=card(name+'-08')
            new.append(c)
            self.assertEqual(c,rebuild_card(c))
            self.assertIn('construction',c)
            if name!='mizuki':
                old=card(name+'-07')
                self.assertNotIn('construction',old)
                for key in ('identity','sculpt','physique','height_cm','heads','mark','outfit','hair'):
                    self.assertEqual(old[key],c[key])
        self.assertEqual({c['hair'] for c in new},{'swept','bob','long'})
        self.assertEqual({c['outfit'] for c in new},{'courier','trousers','orbit'})
        self.assertNotEqual(new[0]['construction'],new[1]['construction'])

    def test_influences(self):
        from weave import influences
        self.assertEqual(influences({'arm':.9999,'hand':.0001}),{'arm':1})
        a=influences({'a':.51,'b':.48994,'c':.00006})
        self.assertEqual(set(a),{'a','b'})
        self.assertAlmostEqual(sum(a.values()),1)
        self.assertAlmostEqual(a['a']/a['b'],.51/.48994)
        self.assertIn('c',influences({'a':.9998,'c':.0002}))
        for bad in [{},{'a':1.1,'b':-.1},{'a':.8},{'a':float('nan')},dict.fromkeys('abcde',.2)]:
            with self.assertRaises(ValueError):
                influences(bad)

    def test_topology_components_and_shell(self):
        from construction_review import components
        from weave import Net,shell
        from unittest.mock import patch
        from collections import Counter
        self.assertEqual(components(0,[]),0)
        self.assertEqual(components(5,[(3,1),(1,0),(4,2)]),2)
        self.assertEqual(components(3,[(0,1),(1,2)]),1)
        with self.assertRaises(ValueError):
            Net().bridge([0,1],[2])
        for loop in (False,True):
            class Grid(dict):
                pass
            def finish(mesh,*args):
                g=Grid()
                g.surface=mesh
                return g
            with patch.object(Net,'finish',finish):
                row=[((j,0,0),(j,1,0),'arm') for j in range(6)]
                grid=shell('fixture',[row]*4,'dress','sleeve',loop)
                net=grid.surface
                edges=Counter(tuple(sorted((a,b))) for face in net.faces
                              for a,b in zip(face,face[1:]+face[:1]))
                self.assertEqual(set(edges.values()),{2})
                self.assertEqual(components(len(net.points),edges),1)
                self.assertEqual(len(net.points)-len(edges)+len(net.faces),0 if loop else 2)
                self.assertEqual(grid,dict(atelier_rows=4,atelier_cols=6,atelier_layers=2))

    def test_intersection_scope(self):
        from construction_review import check_pair
        for a,b in [('body','front'),('hair','body'),('hair','sleeve'),('trousers','back'),
                    ('skirt','front'),('hair','collar')]:
            self.assertTrue(check_pair(a,b) and check_pair(b,a))
        for a,b in [('hair','hair'),('back','front'),('sleeve','front'),('cuff','sleeve')]:
            self.assertFalse(check_pair(a,b) or check_pair(b,a))

    def test_sleeve_flex_at_elbow(self):
        from weave import sleeve_bind
        for suffix in ('.L','.R'):
            for radial in (-1.,0.,1.):
                curve=[sleeve_bind(i*.01,suffix,radial) for i in range(40,201)]
                self.assertTrue(all(abs(sum(r.values())-1)<1e-7 for r in curve))
                amounts=[r.get('forearm'+suffix,0.) for r in curve]
                self.assertEqual(amounts,sorted(amounts))
                self.assertAlmostEqual(amounts[80],.5)
                self.assertEqual((amounts[0],amounts[-1]),(0.,1.))
                for a,b in zip(amounts,reversed(amounts)):
                    self.assertAlmostEqual(a+b,1.,places=5)
            self.assertGreater(sleeve_bind(.8,suffix,1)['forearm'+suffix],
                               sleeve_bind(.8,suffix,-1)['forearm'+suffix])
            for d in (.2,2.27):
                self.assertEqual(sleeve_bind(d,suffix),sleeve_bind(d,suffix,1))

    def test_seam_indexing_and_limits(self):
        from construction_review import seams_ok,armhole_indices,SEAM_LIMIT_MM
        for side in 'LR':
            indices=list(armhole_indices(19,41,25,36,side))
            self.assertEqual(len(indices),38)
            self.assertEqual({k for _,_,k in indices},set(range(0,72,2)))
            self.assertTrue(all(i%2==0 and j%2==0 for tag,i,j in indices))
            self.assertEqual(indices[0],('front',2*(25*19+18),0))
            self.assertEqual(indices[1],('back',2*(25*41+(40 if side=='R' else 0)),0))
        for args in [(0,2,1,6,'L'),(2,2,1,5,'L'),(2,2,-1,8,'R')]:
            with self.assertRaises(ValueError):
                list(armhole_indices(*args))
        a=dict(samples=38,max_mm=SEAM_LIMIT_MM)
        self.assertTrue(seams_ok(dict(L=a,R=a)))
        self.assertFalse(seams_ok(dict(L=a)))
        for count in [6,37,39,38.,True]:
            self.assertFalse(seams_ok(dict(L=a,R=dict(a,samples=count))))
        for v in [None,'0',False,-.01,float('nan'),SEAM_LIMIT_MM+.001]:
            self.assertFalse(seams_ok(dict(L=a,R=dict(a,max_mm=v))))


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

    def authority(self,folder,stage,decision):
        path=folder/('fixture-'+stage+'-'+decision+'.json')
        if not path.exists():
            self.q.write(path,dict(stage=stage,decision=decision,reference='fixture message 01',
                                   scope='synthetic test only',blend_sha256=self.q.digest(folder/'character.blend')))
        return path

    def decide(self,stage,decision='checked',folder=None):
        folder=folder or self.folder
        auth=self.authority(folder,stage,decision) if decision in ('delegated','confirmed') else None
        return self.q.record(folder,stage,decision,'test fixture only',
                             {k:'pass:synthetic '+k for k in self.q.STAGES[stage][1]},authority=auth)

    def shape(self):
        self.decide('form','delegated')
        self.decide('sculpt')
        self.decide('topology')

    def test_authority_bound_to_current_file_and_stage(self):
        path=self.authority(self.folder,'form','delegated')
        original=self.q.read(path)
        observations={key:'pass:synthetic '+key for key in self.q.STAGES['form'][1]}
        def submit(auth=path, basis='fixture only', checks=observations):
            return self.q.record(self.folder,'form','delegated',basis,checks,authority=auth)
        for override in [dict(stage='final'),dict(decision='confirmed'),dict(blend_sha256='0'*64),
                         dict(scope='未授权'),dict(reference='')]:
            with self.subTest(change=override),self.assertRaises(ValueError):
                path.write_text(json.dumps({**original,**override}),encoding='utf8')
                submit()
        path.write_text(json.dumps(original),encoding='utf8')
        for bad in [dict(auth=None),dict(basis='未收到确认，也未获授权'),
                    dict(checks=dict(observations,portrait='pass:未测'))]:
            with self.assertRaises(ValueError):
                submit(**bad)
        self.assertEqual(self.q.state(self.folder)['pending'],'form')
        self.assertEqual(submit()['pending'],'sculpt')
        path.write_bytes(path.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'Evidence changed'):
            self.q.state(self.folder)

    def test_reread_does_not_accept_unchecked_observations(self):
        self.decide('form','confirmed')
        self.decide('sculpt')
        path=self.folder/'02-sculpt.json'
        row=self.q.read(path)
        row['checks']['layers']='未测'
        path.write_text(json.dumps(row),encoding='utf8')
        with self.assertRaises(ValueError):
            self.q.state(self.folder)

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
        self.q.record(self.folder,'form','confirmed','fixture',{k:'pass:test '+k for k in self.q.STAGES['form'][1]},[f],
                      authority=self.authority(self.folder,'form','confirmed'))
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

    def construction_sample(self):
        from construction_review import VIEWS,CORE,SEAM_LIMIT_MM
        info=self.q.read(self.folder/'clay.json')
        info['views'].update({k:{} for k in VIEWS})
        parts=dict(CORE,skirt=1,lapel=2)
        pose=dict(hits=[],meshes=sum(parts.values()),pairs=25,
                  armholes={side:dict(samples=38,max_mm=.0002) for side in 'LR'})
        spans={str(i):[1.,2.] for i in range(sum(parts.values())-parts['body']-parts['hair'])}
        info['construction']=dict(parts=parts,paired_span_mm=spans,status='pass',
            blockers=[],seam_limit_mm=SEAM_LIMIT_MM,
            poses={k:copy.deepcopy(pose) for k in ('rest','motion','bend')})
        return info

    def test_no_legacy_fallback_for_new_design(self):
        self.assertEqual(len(self.views),11)
        self.assertTrue(self.q.state(self.folder)['evidence_ready'])
        folder=self.folder
        self.q.write(folder/'design.json',dict(construction={}))
        path=folder/'quality.json'
        manifest=self.q.read(path)
        manifest['evidence']['design.json']=self.q.digest(folder/'design.json')
        path.write_text(json.dumps(manifest),'utf8')
        problems=self.q.state(folder)['blockers']
        self.assertTrue(any('结构检查记录' in s for s in problems))
        with self.assertRaises(ValueError):
            self.decide('form','confirmed')

    def relief_sample(self):
        from sculpt_review import POSES,PARTS,VIEWS
        info=self.construction_sample()
        info['views'].update({k:{} for k in VIEWS})
        info['views']['grip']['pose']='grip'
        record=info['construction']
        record['poses']['grip']=copy.deepcopy(record['poses']['rest'])
        pairs=sum(record['parts'].values())-1
        regions={part:dict(samples=40,moved=12,rms_mm=.27,peak_mm=.65) for part in PARTS}
        regions['trunk']['samples']=82
        info['relief']=dict(status='pass',blockers=[],cage=10,low=32,high=482,
            levels=[1,3,3],face_sets=11,topology_match=True,regions=regions,samples=482,
            peak_mm=.65,rms_mm=.27,moved=132,
            poses={pose:dict(pairs=pairs,vertices=482,hits=[],self_checked=True) for pose in POSES},
            preview=dict(vertices=482,triangles=960,file='sculpt.glb',reference='Smooth',pose='REST'))
        return info

    def test_sculpt_views_and_grip(self):
        from sculpt_review import VIEWS
        info=self.relief_sample()
        self.assertEqual(len(info['views']),29)
        self.assertFalse(self.q.clay_blockers(info))
        for name in VIEWS:
            with self.subTest(name=name):
                bad=copy.deepcopy(info)
                bad['views'].pop(name)
                self.assertTrue(self.q.clay_blockers(bad))
        info['views']['grip'].clear()
        self.assertTrue(self.q.clay_blockers(info))
        info=self.relief_sample()
        info['construction']['poses'].pop('grip')
        self.assertTrue(self.q.clay_blockers(info))

    def test_sculpt_cannot_fall_back_to_construction(self):
        info=self.construction_sample()
        self.assertFalse(self.q.clay_blockers(info))
        self.assertTrue(self.q.clay_blockers(info,relief=True))
        info['relief_required']=True
        self.assertTrue(self.q.clay_blockers(info))

    def test_sculpt_cannot_be_approved_by_subdivision_count(self):
        for edit in (
            lambda r:r.update(moved=0),
            lambda r:r.update(rms_mm=.42),
            lambda r:r['regions']['digits.R'].update(rms_mm=.18),
            lambda r:r.update(high=2),
            lambda r:r.update(levels=[1,1,1]),
            lambda r:r.update(topology_match=False),
            lambda r:r.update(face_sets=10),
            lambda r:r.update(cage=True),
            lambda r:r['regions'].pop('digits.R'),
            lambda r:r['regions']['thumb.L'].update(rms_mm=0,moved=0),
            lambda r:r['regions']['palm.R'].update(peak_mm=float('nan')),
            lambda r:r['regions']['arm.L'].update(samples=0),
            lambda r:r['poses']['motion'].update(hits=[['body','sleeve',1]]),
            lambda r:r['poses']['grip'].update(self_checked=False),
            lambda r:r['poses']['rest'].update(pairs=0),
            lambda r:r['poses']['motion'].update(vertices=32),
            lambda r:r['poses'].pop('bend')):
            bad=self.relief_sample()
            edit(bad['relief'])
            self.assertTrue(self.q.clay_blockers(bad))

    def test_sculpt_motion_requires_rest_reference(self):
        info=self.relief_sample()
        poses=info['construction']['poses']
        poses.update({str(i):poses['rest'] for i in range(1,50)})
        self.assertFalse(self.q.clay_blockers(info,diagnostics=True))
        for bad in ({'reference':'unrelated'},{'pose':'POSE'},{'vertices':32},{'triangles':2},{'file':'wrong'}):
            sample=copy.deepcopy(info)
            sample['relief']['preview'].update(bad)
            self.assertTrue(self.q.clay_blockers(sample,diagnostics=True))
        del info['relief']['preview']
        self.assertTrue(self.q.clay_blockers(info,diagnostics=True))
        self.assertFalse(self.q.clay_blockers(info))

    def test_structural_evidence(self):
        from construction_review import VIEWS
        info=self.construction_sample()
        self.assertEqual(len(info['views']),19)
        self.assertFalse(self.q.clay_blockers(info))
        for view in VIEWS:
            bad=copy.deepcopy(info)
            del bad['views'][view]
            self.assertIn(view,self.q.clay_blockers(bad)[0])
        for mutate in (lambda r:r.update(status='fail'),lambda r:r.update(blockers=['fail']),
                       lambda r:r['poses'].pop('motion'),lambda r:r['parts'].pop('hair'),
                       lambda r:r['parts'].update(body=2),lambda r:r.update(poses=None),
                       lambda r:r['paired_span_mm'].pop('0'),
                       lambda r:r['paired_span_mm'].update({'0':[0,1]}),
                       lambda r:r['paired_span_mm'].update({'0':[.5,float('inf')]}),
                       lambda r:r['poses']['bend'].update(hits=[['coat','body',8]]),
                       lambda r:r['poses']['motion'].update(pairs=0),
                       lambda r:r['poses']['rest'].update(meshes=1),
                       lambda r:r['poses']['motion']['armholes']['R'].update(max_mm=.11),
                       lambda r:r['poses']['rest'].pop('armholes')):
            bad=copy.deepcopy(info)
            mutate(bad['construction'])
            self.assertTrue(self.q.clay_blockers(bad))
        del info['construction']
        self.assertTrue(self.q.clay_blockers(info,constructed=True))

    def test_motion_evidence(self):
        info=self.construction_sample()
        check=lambda:self.q.clay_blockers(info,diagnostics=True)
        self.assertIn('49',check()[0])
        poses=info['construction']['poses']
        poses.update({str(i):copy.deepcopy(poses['rest']) for i in range(1,50)})
        self.assertEqual(check(),[])
        poses['33']['hits'].append(['hair','collar',1])
        self.assertIn('穿插',check()[0])
        del poses['33']
        self.assertIn('49',check()[0])

    def make_viewer_fixture(self,render=True,rig='pass',constructed=True):
        folder=self.root/'带 空格的工程'
        folder.mkdir()
        info=self.construction_sample()
        if constructed:
            poses=info['construction']['poses']
            poses.update({str(i):poses['rest'] for i in range(1,50)})
        else:
            del info['construction']
        if not render:
            info['views']={}
        model=folder/'character.blend'
        model.write_bytes(b'master')
        measurements=dict(height_cm=178,heads=7.5)
        report=dict(views=list(info['views']),rig=rig,blend_sha256=self.q.digest(model),
                    measurements=measurements)
        card=dict(name='测试</script>__MODEL__',outfit='orbit',hair='long')
        if constructed:
            report['construction']='pass'
            card['construction']={}
        for name in report['views']:
            (folder/(name+'.png')).write_bytes(name.encode())
        if rig=='pass':
            glb=folder/'character.glb'
            glb.write_bytes(b'glTF\0\1\2')
            self.q.write(folder/'rig-report.json',dict(status='pass',blend_sha256=self.q.digest(model),
                                                        glb_sha256=self.q.digest(glb)))
        for name,content in [('design',card),('rebuild',card),('proportions',measurements),
                             ('report',report),('clay',info)]:
            self.q.write(folder/(name+'.json'),content)
        self.q.start(folder,model,report)
        return folder

    def diagnostic_fixture(self):
        folder=self.make_viewer_fixture()
        info=self.relief_sample()
        poses=info['construction']['poses']
        poses.update({str(i):poses['rest'] for i in range(1,50)})
        for view in info['views']:
            (folder/(view+'.png')).write_bytes(view.encode())
        report=self.q.read(folder/'report.json')
        report.update(views=list(info['views']),relief='pass')
        report['measurements']['traits']={'knee_height_cm':45}
        rig=self.q.read(folder/'rig-report.json')
        surface=dict(status='pass',frames=49,weighted_finger_bones=30)
        rig.update(bones=52,frames=49,surfaces=surface)
        (folder/'sculpt.glb').write_bytes(b'static reference data')
        for name,item in [('report',report),('clay',info),('rig-report',rig),
                          ('proportions',report['measurements']),('surfaces',surface)]:
            (folder/(name+'.json')).write_text(json.dumps(item),'utf8')
        (folder/'quality.json').unlink()
        self.q.start(folder,folder/'character.blend',report)
        self.assertTrue(self.q.state(folder)['evidence_ready'])
        return folder

    def test_diagnostic_preview_is_bound_to_review(self):
        import viewer,zlib,base64,re
        folder=self.diagnostic_fixture()
        viewer.build(folder)
        html=(folder/'viewer.html').read_text('utf8')
        blob=re.search(r'id="sculpt">(.*?)</script>',html).group(1)
        self.assertEqual(zlib.decompress(base64.b64decode(blob)),b'static reference data')
        config=json.loads(re.search(r'id="config">(.*?)</script>',html).group(1))
        self.assertEqual(config['sculpt'],dict(vertices=482,low=32,moved=132,knee=.45))
        (folder/'sculpt.glb').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'Evidence changed'):
            self.q.state(folder)
        with self.assertRaises(ValueError):
            self.decide('form','confirmed',folder)
        self.assertFalse((folder/'01-form.json').exists())

    def test_missing_preview_cannot_be_omitted_from_manifest(self):
        folder=self.diagnostic_fixture()
        manifest=folder/'quality.json'
        data=self.q.read(manifest)
        del data['evidence']['sculpt.glb']
        (folder/'sculpt.glb').unlink()
        manifest.write_text(json.dumps(data),'utf8')
        self.assertFalse(self.q.state(folder)['evidence_ready'])
        with self.assertRaises(ValueError):
            self.decide('form','confirmed',folder)
        self.assertFalse((folder/'01-form.json').exists())

    def test_pass_label_without_motion_evidence(self):
        folder=self.diagnostic_fixture()
        manifest=folder/'quality.json'
        data=self.q.read(manifest)
        original=self.q.read(folder/'rig-report.json')
        for field,value in [('frames',48),('bones',51),('weighted_finger_bones',29),('surface_frames',48)]:
            with self.subTest(field=field):
                rig=copy.deepcopy(original)
                if field=='weighted_finger_bones':
                    rig['surfaces'][field]=value
                elif field=='surface_frames':
                    rig['surfaces']['frames']=value
                else:
                    rig[field]=value
                for name,item in [('rig-report.json',rig),('surfaces.json',rig['surfaces'])]:
                    (folder/name).write_text(json.dumps(item),'utf8')
                    data['evidence'][name]=self.q.digest(folder/name)
                manifest.write_text(json.dumps(data),'utf8')
                self.assertFalse(self.q.state(folder)['evidence_ready'])
                with self.assertRaises(ValueError):
                    self.decide('form','confirmed',folder)

    def test_viewer_and_sheet_links(self):
        import viewer,gallery,re,base64
        from urllib.parse import unquote
        folder=self.make_viewer_fixture()
        home=self.root/'多人 #1.html'
        viewer.build(folder,links=[(home,'<总览>')])
        html=(folder/'viewer.html').read_text('utf8')
        self.assertIn('&lt;总览&gt;',html)
        self.assertIn('../多人 #1.html',unquote(html))
        self.assertNotIn('测试</script>',html)
        config=json.loads(re.search(r'id="config">(.*?)</script>',html).group(1))
        self.assertEqual(config['name'],'测试</script>__MODEL__')
        self.assertTrue(config['verified'])
        self.assertEqual(config['frame_count'],49)
        self.assertIn('Three.js r180',html)
        payload=re.search(r'id="asset">(.*?)</script>',html).group(1)
        self.assertEqual(base64.b64decode(payload,validate=True),(folder/'character.glb').read_bytes())
        gallery.build([folder],home,links=[(folder/'review.html','<切换>')])
        sheet=unquote(home.read_text('utf8'))
        self.assertIn('带 空格的工程/viewer.html',sheet)
        self.assertIn('带 空格的工程/review.html',sheet)
        self.assertNotIn('<切换>',sheet)
        self.assertFalse(self.q.state(folder)['ready_to_develop'])
        with self.assertRaises(FileExistsError):
            viewer.build(folder)
        self.assertEqual((folder/'viewer.html').read_text('utf8'),html)

    def test_viewer_requires_rendered_construction(self):
        import viewer
        for kwargs in (dict(render=False),dict(constructed=False),dict(rig='untested')):
            with self.subTest(**kwargs),tempfile.TemporaryDirectory() as tmp:
                self.root=Path(tmp)
                folder=self.make_viewer_fixture(**kwargs)
                with self.assertRaisesRegex(ValueError,'diagnostics'):
                    viewer.build(folder)
                self.assertFalse((folder/'viewer.html').exists())

    def test_viewer_blocks_changed_glb(self):
        import viewer
        folder=self.make_viewer_fixture()
        (folder/'character.glb').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'Evidence changed'):
            viewer.build(folder)
        self.assertFalse((folder/'viewer.html').exists())

    def test_colour_preview_needs_its_own_evidence(self):
        import viewer
        with self.assertRaisesRegex(ValueError,'developed'):
            viewer.developed(self.make_viewer_fixture())

    def test_colour_preview_uses_the_reviewed_model_without_selecting_it(self):
        import base64,re,struct,viewer
        q=self.q
        parent=self.folder
        clay=q.read(parent/'clay.json')
        clay['views']['face'].update(ortho_scale=.3,target=[0,0,1.45])
        (parent/'clay.json').write_text(json.dumps(clay),'utf8')
        (parent/'quality.json').unlink()
        q.start(parent,parent/'character.blend',q.read(parent/'report.json'))
        self.shape()
        prior=dict(folder='../白模',head=q.state(parent)['head'])
        d=self.root/'上色样例'
        d.mkdir()
        src=d/'character.blend'
        src.write_bytes(b'painted fixture')
        glb=d/'character.glb'
        doc=json.dumps(dict(buffers=[dict(byteLength=4)],meshes=[{}],
                            nodes=[dict(name='Geo_SM_Face',mesh=0)])).encode()
        doc+=b' '*(-len(doc)%4)
        glb.write_bytes(struct.pack('<4sIII4s',b'glTF',2,len(doc)+32,len(doc),b'JSON')+
                        doc+struct.pack('<I4sI',4,b'BIN\0',0))
        q.write(d/'rig-report.json',dict(status='pass',blend_sha256=q.digest(src),frames=49,
                                         glb_sha256=q.digest(glb),fps=24))
        q.write(d/'design.json',dict(style='anime',name='Test',heads=7,height_cm=166,
                                     hair='long',outfit='orbit',construction={}))
        q.write(d/'palette.json',{})
        report=dict(views=['front','side','back','hero','blink','wave'],rig='pass',
                    source_sha256=q.digest(parent/'character.blend'))
        for name in report['views']:
            (d/(name+'.png')).write_bytes(name.encode())
        q.write(d/'report.json',report)
        q.start(d,src,report,prior)
        viewer.developed(d)
        page=(d/'viewer.html').read_text('utf8')
        meta=json.loads(re.search(r'id="config">(.*?)</script>',page).group(1))
        self.assertEqual(meta['expected'],['SM_Face'])
        self.assertTrue(meta['painted'])
        self.assertEqual(meta['coat'],[])
        self.assertFalse(meta['expressions'])
        self.assertEqual(q.state(d)['pending'],'surface')
        payload=re.search(r'id="asset">(.*?)</script>',page).group(1)
        self.assertEqual(base64.b64decode(payload,validate=True),glb.read_bytes())
        with self.assertRaises(FileExistsError):
            viewer.developed(d)
        glb.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'Evidence changed'):
            viewer.developed(d,d/'invalid.html')
        self.assertFalse((d/'invalid.html').exists())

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
