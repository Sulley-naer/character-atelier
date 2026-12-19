"""Independent evidence, legacy cards and the opt-in eye geometry."""
from copy import deepcopy
from pathlib import Path
import json
import unittest
import math

import blink_review
import design
import eyelid
import gallery
import occlusion_review as audit
import quality


def card(name):
    return json.loads((Path(__file__).resolve().parents[1]/'references'/(name+'.json')).read_text('utf8'))


class EyeMode(unittest.TestCase):
    def test_unchanged_cards(self):
        for name in ('itsuki','kohaku'):
            old=design.validate(card(name+'-110'))
            new=design.validate(card(name+'-120'))
            self.assertEqual(design.rebuild_card(new),new)
            self.assertEqual(new,dict(old,blink_mode='occlusion'))
            self.assertEqual(blink_review.protocol(old),'atelier-aperture-2')
            self.assertEqual(blink_review.protocol(new),audit.SCHEMA)

    def test_inherit_shapes(self):
        short=dict(style='anime',name='K',request='A',inferred='B',blink_mode='occlusion')
        self.assertTrue({'face_form','portrait','construction','relief','sculpt'}<=design.validate(short).keys())
        with self.assertRaises(ValueError):
            design.validate(dict(short,style='chibi'))

    def test_no_implicit_mode(self):
        for v in ('',None,[],True,0,'switch','Occlusion'):
            with self.assertRaises(ValueError):
                design.validate(dict(card('itsuki-110'),blink_mode=v))

    def test_weight_curve(self):
        self.assertEqual(len(audit.FRAMES),27)
        for k,w in blink_review.FRAMES.items():
            self.assertAlmostEqual(w,audit.FRAMES[k],6)
        for f in range(16,22):
            for j in (1,2,3):
                time=f+j/4
                a,b=audit.weight(f),audit.weight(f+1)
                self.assertAlmostEqual(a+(b-a)*j/4,audit.weight(time))
                self.assertAlmostEqual(audit.weight(time),audit.weight(38-time))

    def test_lids_unroll_with_fixed_root(self):
        for sign in (-1,1):
            for rim in (.72,1.,1.26):
                for delta in (.008,.075,.147):
                    values=[eyelid.cover(i/8,sign*.04*rim,sign*delta,0,.48,1.,.00165) for i in range(9)]
                    self.assertAlmostEqual(values[0][1],0.)
                    self.assertAlmostEqual(values[-1][0],values[-1][1])
                    self.assertLess(values[-1][2],0)
                    for t in audit.FRAMES.values():
                        z=[sign*(a+(b-a)*t) for a,b,_ in values]
                        self.assertTrue(all(p<q for p,q in zip(z,z[1:])))
                    self.assertGreater(min(v[2] for v in values[:4]),.008)

    def test_spacing_accounts_for_socket_curvature(self):
        def lid(x,upper):
            return .09 if upper else -.05
        def close(*_):
            return -.03,0.
        rest=eyelid.spacing(lambda x,z:0.,lid,close,.15,.11,.48)
        self.assertEqual(rest[1],.00165)
        dip=eyelid.spacing(lambda x,z:-7*z*z,lid,close,.15,.11,.48)
        self.assertGreater(dip[1],rest[1])
        bulge=eyelid.spacing(lambda x,z:7*z*z,lid,close,.15,.11,.48)
        self.assertGreater(bulge[0],rest[0])

    def test_all_views(self):
        self.assertTrue(audit.COLOUR.keys()<=gallery.LABELS.keys())
        views={k:dict(frame=f,angle=a) for k,(f,a) in audit.VIEWS.items()}
        self.assertFalse(audit.view_issues(views))
        for name in views:
            for k in ('angle','frame'):
                test=deepcopy(views)
                test[name][k]=0
                self.assertTrue(audit.view_issues(test))
        self.assertEqual(len(audit.view_issues({})),len(audit.VIEWS))

    def test_peak_smile_and_all_other_frames(self):
        frames={str(i):{'SM_White.'+side:[451,.001,.004] for side in 'LR'} for i in range(1,50)}
        self.assertTrue(audit.whites_ok(frames))
        for bad in (None,{},451,[],[451,.002,.001],[451,.000049,.003],[451,True,.005],
                    [451.,.001,.002],[450,.001,.002],[451,.001,math.nan],[451,.001,.06]):
            test=deepcopy(frames)
            test['24']['SM_White.R']=bad
            self.assertFalse(audit.whites_ok(test))
        del frames['40']['SM_White.L']
        self.assertFalse(audit.whites_ok(frames))
        del frames['40']
        self.assertFalse(audit.whites_ok(frames))
        self.assertFalse(audit.whites_ok(None))

    def test_exchange_subframes(self):
        values={k:1e-8 for k in audit.FRAMES if not float(k).is_integer()}
        self.assertEqual(len(values),18)
        record=dict(space='first-pose head',meshes=32,frame_error_m=values)
        for bad in (None,{},dict(meshes=32),dict(record,meshes=31),dict(record,space='world')):
            self.assertFalse(audit.exchange_ok(dict(surfaces=dict(eyelids=bad))))
        rig=dict(surfaces=dict(eyelids=record))
        self.assertTrue(audit.exchange_ok(rig))
        for item in (1e-4,True,math.inf,-1,math.nan,None):
            values['17.5']=item
            self.assertFalse(audit.exchange_ok(rig))
        del values['17.5']
        self.assertFalse(audit.exchange_ok(rig))


class OcclusionEvidence(unittest.TestCase):
    def setUp(self):
        self.frames={}
        for when,w in audit.FRAMES.items():
            row=self.frames[when]={}
            for name in audit.LAYERS:
                white=name.startswith('SM_White.')
                item=row[name]=dict(count=451,clear=451,area=.01*((1-w) if white else 1),weight=w,
                                    min_depth=.002,max_depth=.004,drift=.000001,depth_error=0.)
                if white:
                    item.update(seam=.000002,edge=.00001)
                else:
                    item.update(visible=round((1-w)*451),overlap=390,layer_gap=.0004,
                                blocked=.00002,leak=0, sealed=3753 if w==1 else None)
        self.data=dict(schema=audit.SCHEMA,status='pass',blockers=[],frames=self.frames)

    def test_protocol(self):
        self.assertFalse(blink_review.issues(self.data))
        self.assertTrue(blink_review.issues(dict(self.data,schema='atelier-aperture-2')))
        self.assertTrue(audit.issues({}))

    def test_missing_eye_layer(self):
        for layer in sorted(audit.LAYERS):
            old=self.frames['20.75'].pop(layer)
            self.assertTrue(blink_review.issues(self.data))
            self.frames['20.75'][layer]=old
        self.frames.pop('16.25')
        self.assertTrue(blink_review.issues(self.data))

    def test_unknown_part(self):
        self.frames['17']['SM_Iris.C']={}
        self.assertTrue(audit.issues(self.data))

    def test_white_is_only_compressed_layer(self):
        row=self.frames['17.5']
        for name in row:
            a=row[name]['area']
            row[name]['area']=.01 if name.startswith('SM_White.') else .005
            self.assertTrue(blink_review.issues(self.data),name)
            row[name]['area']=a

    def test_gaps_and_drift(self):
        r=self.frames['17.75']['SM_Pupil.R']
        for key,bad in [('count',True),('clear',450),('min_depth',0.),('max_depth',.001),
                        ('layer_gap',-.0001),('layer_gap',0.),('leak',.001),('blocked',.002),
                        ('overlap',None),('depth_error',.0007),('drift',.0003),('weight',.5),
                        ('area',float('nan')),('visible',True),('visible',451)]:
            old=r[key]
            r[key]=bad
            self.assertTrue(audit.issues(self.data),key)
            r[key]=old

    def test_closed_oblique_rays(self):
        r=self.frames['19']['SM_Glint.R']
        for key,value in (('visible',1),('sealed',3752),('sealed',None)):
            old=r[key]
            r[key]=value
            self.assertTrue(audit.issues(self.data))
            r[key]=old
        self.frames['19']['SM_White.R']['seam']=.001
        self.assertTrue(audit.issues(self.data))

    def test_layer_reopens(self):
        self.frames['49']['SM_Fleck1.L']['visible']=312
        self.assertTrue(audit.issues(self.data))

    def test_block_overestimated_highlight(self):
        self.frames['1']['SM_Star.R']['visible']=0
        self.assertTrue(audit.issues(self.data))

    def test_missing_review(self):
        info=dict(views={},atelier=True,geometry=dict(status='pass'),blink_geometry=self.data)
        errors=quality.clay_blockers(info)
        self.assertTrue(any('lid_seal' in e for e in errors))
        self.assertTrue(any('头脸曲面' in e for e in errors))


if __name__=='__main__':
    unittest.main()
