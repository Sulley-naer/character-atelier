"""Sleeve inspection and jacket visibility contracts, without Blender."""
from copy import deepcopy
from pathlib import Path
import unittest

import delivery
import design
import quality
import sleeve_review as sleeves
from test_delivery import receipt


def evidence():
    side=dict(cuff_points=36,cap_points=38,cap_mm=.0002,seam_mm=0.,
              min_area=1.,max_area=1.,width=1.,lining_mm=1.3,cuff_mm=2.,
              signed_mm=1.2,self_hits=0,crossings=0,skin_mm=4.,skin_hits=0,return_mm=0.)
    return dict(schema=sleeves.SCHEMA,status='pass',blockers=[],
                frames={str(i):dict(flex=1. if i==23 else 0.,key_error=0.,
                                    L=side.copy(),R=side.copy()) for i in range(1,50)})


class SleeveTests(unittest.TestCase):
    def setUp(self):
        self.data=evidence()
        self.curve=tuple(v['flex'] for v in self.data['frames'].values())
        self.card=dict(name='Test',style='anime',request='Sleeve',inferred='Test')

    def test_legacy_and_reference_cards(self):
        self.assertNotIn('sleeve_form',design.validate(self.card))
        for tag in ('kohaku','itsuki'):
            root=Path(__file__).resolve().parents[1]/'references'
            legacy=design.validate(quality.read(root/(tag+'-140.json')))
            card=design.validate(quality.read(root/(tag+'-150.json')))
            self.assertNotIn('sleeve_form',legacy)
            self.assertEqual(set(card.pop('sleeve_form')),set(design.SLEEVE_FORM))
            self.assertEqual(card,legacy)

    def test_defaults(self):
        card=design.validate(dict(self.card,sleeve_form={}))
        self.assertTrue({'construction','relief','physique'}<=card.keys())
        self.assertEqual(card['sleeve_form'],dict.fromkeys(design.SLEEVE_FORM,1))

    def test_bad_controls(self):
        for key,(lo,hi) in design.SLEEVE_FORM.items():
            for x in [lo-.001,hi+.001,True,None,'1',float('inf'),float('nan')]:
                with self.subTest(key=key,x=x),self.assertRaises(ValueError):
                    design.validate(dict(self.card,sleeve_form={key:x}))
        for obj in (None,[],{'unexpected':0}):
            with self.assertRaises(ValueError):
                design.validate(dict(self.card,sleeve_form=obj))
        with self.assertRaises(ValueError):
            design.validate(dict(self.card,style='chibi',sleeve_form={}))

    def test_required_frames(self):
        self.assertTrue(sleeves.valid(self.data))
        for frame in ('1','12','23','33','49'):
            bad=deepcopy(self.data)
            del bad['frames'][frame]
            self.assertFalse(sleeves.valid(bad))
        for bad in (None,[],{},dict(self.data,status='fail'),dict(self.data,blockers=['error'])):
            self.assertFalse(sleeves.valid(bad))

    def test_per_side_faults(self):
        for side in 'LR':
            for key,value in [('cuff_points',35),('cap_points',37),('cap_mm',.2),('seam_mm',.2),
                        ('min_area',.58),('max_area',1.8),('width',.4),('lining_mm',0),
                        ('cuff_mm',0),('signed_mm',-1.),('crossings',1),('self_hits',1),
                        ('skin_mm',.01),('skin_hits',1),('self_hits',False),('seam_mm',float('nan'))]:
                bad=deepcopy(self.data)
                bad['frames']['23'][side][key]=value
                with self.subTest(key=key,side=side):
                    self.assertFalse(sleeves.valid(bad))
            bad=deepcopy(self.data)
            bad['frames']['49'][side]['return_mm']=1.
            self.assertFalse(sleeves.valid(bad))

    def test_motion_and_visibility(self):
        on={sleeves.CHANNEL:self.curve,'SM_Eye.R/Blink':self.curve}
        off={'SM_Eye.R/Blink':self.curve}
        self.assertTrue(sleeves.motion_ok(on,self.data))
        self.assertTrue(sleeves.toggle_ok(on,off,self.data,'off'))
        self.assertTrue(sleeves.toggle_ok(off,on,self.data,'on'))
        for bad in ({},on,{'wrong':self.curve},{'SM_Eye.R/Blink':self.curve[::-1]}):
            self.assertFalse(sleeves.toggle_ok(on,bad,self.data,'off'))
        for bad in ([],[0.]*49,self.curve[:48],self.curve[::-1],[1.]*49):
            self.assertFalse(sleeves.motion_ok({sleeves.CHANNEL:bad},self.data))

    def test_review_chain_counts(self):
        data=receipt()
        with self.assertRaises(ValueError):
            delivery.validate_reviews(data,sleeves=True)
        for step in data['history'][3:]:
            step['morphs']-=1
        delivery.validate_reviews(data,sleeves=True)
        with self.assertRaises(ValueError):
            delivery.validate_reviews(data)
        data['history'][4]['morphs']+=1
        with self.assertRaises(ValueError):
            delivery.validate_reviews(data,sleeves=True)

    def test_camera_checks(self):
        views={k:dict(frame=f,angle=a,ortho_scale=.36,excluded_meshes=100)
               for k,(f,a) in sleeves.VIEWS.items()}
        self.assertFalse(sleeves.view_issues(views,200))
        for k in views:
            for key,value in [('angle',0),('frame',12),('ortho_scale',2),('excluded_meshes',0)]:
                bad=deepcopy(views)
                bad[k][key]=value
                self.assertTrue(sleeves.view_issues(bad,200))
