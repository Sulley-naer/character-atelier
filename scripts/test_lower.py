"""Lower-body garment, independent knee and glTF contract tests."""
from copy import deepcopy
from math import sin,radians,pi
from pathlib import Path
import struct
import unittest
import design
import knee_exchange
import lower_form
import lower_review as lower
import motion_review
import quality


def record(kind):
    poses={}
    result=dict(schema=lower.SCHEMA,status='pass',blockers=[],poses=poses,outfit=kind)
    pants=kind not in ('haori','orbit')
    if pants:
        result['shapes']={s:dict(count=3072,sha256=c*64) for s,c in zip('LR','ab')}
    for label,angles in lower.ANGLES.items():
        row=poses[label]=dict(parts={'orbit':17,'haori':6}.get(kind,1),lining_mm=1.6,
                              self_hits=0,crossings=0,skin_hits=0)
        if pants:
            for side,angle in zip('LR',angles):
                row[side]=dict(count=21,min_area=.971 if angle else 1.,max_area=1.,
                               flex=(sin(radians(angle/2))/sin(radians(39)))**2,
                               signed_mm=1.9,moved_mm=109 if angle else 0.)
        else:
            row.update(hem_mm=190 if any(angles) else 0.,drop_mm=100.,probes=2600,
                       trim_min_mm=.35,trim_max_mm=2.2)
        if label=='return':
            row['return_mm']=0.
    return result


class LowerTests(unittest.TestCase):
    def setUp(self):
        self.card=dict(name='Check',request='Check',inferred='Test',style='anime')

    def test_legacy_identity(self):
        root=Path(__file__).resolve().parents[1]/'references'
        for name,controls in [('kohaku',design.SKIRT_FORM),('itsuki',design.TROUSER_FORM)]:
            old=design.validate(quality.read(root/(name+'-150.json')))
            new=design.validate(quality.read(root/(name+'-160.json')))
            self.assertNotIn('lower_form',old)
            self.assertEqual(set(new.pop('lower_form')),set(controls))
            self.assertEqual(old,new)

    def test_defaults_and_card_dependencies(self):
        for outfit in ('orbit','haori','trousers','gi','courier'):
            card=design.validate(dict(self.card,outfit=outfit,lower_form={}))
            self.assertTrue({'construction','relief','physique','sculpt'}<=card.keys())
            if outfit in ('orbit','haori'):
                self.assertEqual(card['lower_form'],dict(release=1,bias=0,swell=1,drop=1))
            else:
                self.assertEqual(card['lower_form'],dict.fromkeys(design.TROUSER_FORM,1))
        self.assertEqual(design.validate(dict(self.card,lower_form={}))['outfit'],'orbit')

    def test_reject_wrong_controls(self):
        for outfit,spec in [('haori',dict(knee=1)),('gi',dict(bias=0)),('orbit',[]),('gi',None)]:
            with self.assertRaises(ValueError):
                design.validate(dict(self.card,outfit=outfit,lower_form=spec))
        with self.assertRaises(ValueError):
            design.validate(dict(self.card,style='chibi',lower_form={}))
        for outfit,limits in [('haori',design.SKIRT_FORM),('gi',design.TROUSER_FORM)]:
            for key,(low,high) in limits.items():
                for v in (low-.0001,high+.0001,None,'1',True,float('nan')):
                    with self.subTest(key=key,v=v),self.assertRaises(ValueError):
                        design.validate(dict(self.card,outfit=outfit,lower_form={key:v}))

    def test_continuous_seam_and_nonuniform_folds(self):
        spec=dict(release=1.1,swell=1.14,drop=1.2,bias=-.7)
        for t in (0,.125,.46,.75,.95,1.045):
            a,b=[lower_form.drape(x,t,spec,1.15) for x in (0,2*pi)]
            for x,y in zip(a,b):
                self.assertAlmostEqual(x,y,places=10)
        drops=[lower_form.drape(i*2*pi/13,1.,spec,1.)[1] for i in range(13)]
        self.assertGreater(max(drops)-min(drops),.08)
        self.assertEqual(len({round(x,4) for x in drops}),13)

    def test_parameter_effects(self):
        for fields,fn in [(design.SKIRT_FORM,lambda c:[lower_form.drape(i*.213,.544,c,1.) for i in range(29)]),
                           (design.TROUSER_FORM,lambda c:[lower_form.press(z,.94,-.36,1,c)
                                                          for z in (.98,1.175,1.349,1.908,2.113)])]:
            for k,(lo,hi) in fields.items():
                options=design.detail('test',{},fields)
                self.assertNotEqual(fn(dict(options,**{k:lo})),fn(dict(options,**{k:hi})),k)

    def test_fork_and_band_coordinates(self):
        self.assertEqual(lower_form.NEXT_LEG,4215)
        self.assertEqual(lower_form.INSIDE,8399)
        self.assertEqual(len(lower_form.SKIRT_ROWS),52)
        self.assertLessEqual({round(t+v,4) for t in lower_form.BANDS for v,_ in lower_form.BINDINGS},
                             set(lower_form.SKIRT_ROWS))

    def test_all_poses(self):
        for kind in ('orbit','haori','gi','trousers','courier'):
            base=record(kind)
            self.assertTrue(lower.valid(base,dict(outfit=kind)))
            self.assertFalse(lower.valid(base,dict(outfit='none')))
            for name in lower.ANGLES:
                data=deepcopy(base)
                del data['poses'][name]
                self.assertFalse(lower.valid(data))
            for k in ('self_hits','crossings','skin_hits','parts','lining_mm'):
                for v in (None,False,9,float('nan')):
                    data=deepcopy(base)
                    data['poses']['half'][k]=v
                    self.assertFalse(lower.valid(data),k)

    def test_faulty_knee(self):
        for side in 'LR':
            for k,value in [('flex',0.),('min_area',.7776),('max_area',1.32),('count',20),
                            ('signed_mm',-.01),('moved_mm',0.),('flex',float('nan'))]:
                data=record('gi')
                data['poses']['bend'][side][k]=value
                self.assertFalse(lower.valid(data),k)
            data=record('gi')
            data['poses']['right' if side=='L' else 'left'][side]['moved_mm']=.4
            self.assertFalse(lower.valid(data))
        data=record('gi')
        data['shapes']['L']=data['shapes']['R']
        self.assertFalse(lower.valid(data))
        data=record('gi')
        data['poses']['return']['return_mm']=.2
        self.assertFalse(lower.valid(data))

    def test_faulty_hem(self):
        for k,x in [('trim_min_mm',-.002),('trim_max_mm',6),('probes',2500),
                    ('hem_mm',0.),('drop_mm',0),('trim_max_mm',.2)]:
            data=record('orbit')
            data['poses']['left'][k]=x
            self.assertFalse(lower.valid(data),k)

    def test_motion_return_and_intersections(self):
        sample=record('orbit')['poses']['rest']
        frames={str(i):dict(sample,peak_mm=8 if i not in (1,49) else 0.) for i in range(1,50)}
        self.assertTrue(lower.motion_ok(frames,'orbit'))
        for f,k,x in [('49','peak_mm',1.),('1','peak_mm',1.),('22','crossings',1),
                      ('35','trim_min_mm',-.3),('19','self_hits',2)]:
            test=deepcopy(frames)
            test[f][k]=x
            self.assertFalse(lower.motion_ok(test,'orbit'))
        del frames['33']
        self.assertFalse(lower.motion_ok(frames,'orbit'))

    def test_wrong_views(self):
        views={k:dict(pose=p,angle=a,ortho_scale=.47,excluded_meshes=17) for k,(p,a) in lower.VIEWS.items()}
        self.assertFalse(lower.view_issues(views,25))
        for k in views:
            corrupt=deepcopy(views)
            corrupt[k]['pose']='wrong'
            self.assertTrue(lower.view_issues(corrupt,25))
        self.assertTrue(lower.view_issues({},25))

    def test_stale_verdict_or_damaged_data(self):
        for x in [None,{},dict(poses=[]),dict(record('orbit'),status='fail'),
                  dict(record('orbit'),blockers=['error']),dict(record('gi'),shapes={})]:
            self.assertFalse(lower.valid(x))
        self.assertFalse(lower.exchange_ok(None,{},record('gi')))
        self.assertFalse(lower.exchange_ok(None,{key:[] for key in lower.KNEES},record('orbit')))


class KneeExchangeTests(unittest.TestCase):
    def test_gltf_compressed_and_full_linear_tracks(self):
        keys=['KneeFlex.L','KneeFlex.R']
        for n in [2,49]:
            doc={'accessors':[dict(componentType=5126,type='SCALAR',bufferView=0,count=n),
                              dict(componentType=5126,type='SCALAR',bufferView=1,count=n*2)],
                 'bufferViews':[dict(buffer=0,byteLength=4*n),dict(buffer=0,byteOffset=4*n,byteLength=8*n)]}
            samples=([i/24 for i in (1,49)] if n==2 else [i/24 for i in range(1,50)])+[0.]*(n*2)
            def check(values,mode='LINEAR'):
                blob=struct.pack('<'+str(3*n)+'f',*values)
                return motion_review.knee_tracks(doc,blob,dict(input=0,output=1,interpolation=mode),keys,24)
            self.assertEqual(check(samples),{k:[0.]*49 for k in lower.KNEES})
            self.assertRaises(ValueError,check,samples,'CUBICSPLINE')
            for index in (0,n-1,n,n+1,-1):
                broken=samples.copy()
                broken[index]+=.02
                self.assertRaises(ValueError,check,broken)

    def test_sparse_and_interleaved_deltas(self):
        doc={'accessors':[dict(componentType=5126,type='VEC3',bufferView=0,count=3,sparse=dict(
             count=2,indices=dict(bufferView=1,componentType=5123),values=dict(bufferView=2)))],
             'bufferViews':[dict(buffer=0,byteLength=48,byteStride=16),
                            dict(buffer=0,byteOffset=48,byteLength=4),
                            dict(buffer=0,byteOffset=52,byteLength=24)]}
        def sample(a,b,cut=0):
            blob=struct.pack('<12f2H6f',*range(12),a,b,*range(12,18))
            return knee_exchange.vectors(doc,blob[:len(blob)-cut],0)
        expected=[(12.,13.,14.),(4.,5.,6.),(15.,16.,17.)]
        self.assertEqual(sample(0,2),expected)
        self.assertRaises(ValueError,sample,0,2,1)
        self.assertRaises(ValueError,sample,1,1)
        self.assertRaises(ValueError,sample,1,3)
        del doc['accessors'][0]['bufferView']
        self.assertEqual(sample(0,2)[1],(0.,0.,0.))

    def test_uv_seams_and_changed_deltas(self):
        a=((1.,2.,3.),(0.,.01,0.))
        b=((3.,2.,1.),(.01,0.,0.))
        self.assertEqual(knee_exchange.fingerprint([a,b]),knee_exchange.fingerprint([b,a,a]))
        self.assertNotEqual(knee_exchange.fingerprint([a]),knee_exchange.fingerprint([b]))
        self.assertRaises(ValueError,knee_exchange.fingerprint,[(a[0],(.001,float('nan'),0.))])


if __name__=='__main__':
    unittest.main()
