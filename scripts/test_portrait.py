"""Portrait detail is opt-in. A clean summary must be backed by actual samples."""
import copy
import json
from pathlib import Path
import unittest

import design
import portrait_review
import quality


class PortraitTests(unittest.TestCase):
    def setUp(self):
        self.card=json.loads((Path(__file__).resolve().parents[1]/'references/kohaku-13.json').read_text('utf8'))
        self.data=dict(side='left',status='pass',blockers=[],
                       eyes={'SM_'+k+'.'+s:dict(samples=451,over_skin=451,obscured=0,
                                                min_depth=.0005,max_depth=.009)
                             for s in 'LR' for k in portrait_review.EYES},
                       pin=dict(samples=1022,obscured=2,side_ok=True,anchor_faces=25,
                                rim_faces=20,nearest=.001,median=.016))

    def test_card_is_reproducible(self):
        self.assertEqual(self.card,design.validate(self.card))
        self.assertEqual(self.card,design.rebuild_card(self.card))
        self.assertEqual(self.card['mark'],'freckles')
        self.assertEqual(len(portrait_review.VIEWS),2)

    def test_card_does_not_change_old_designs(self):
        old=dict(style='anime',name='Akane',request='Short hair',inferred='Copper bob',hair='bob')
        self.assertNotIn('portrait',design.validate(old))
        self.assertNotIn('relief',design.validate(old))
        for key in ('silhouette','relief','construction','sculpt','physique','identity'):
            self.assertIn(key,design.validate(dict(old,portrait={})))
        with self.assertRaises(ValueError):
            design.validate(dict(old,style='chibi',portrait={}))

    def test_bounds(self):
        for name,(lo,hi) in design.PORTRAIT.items():
            for v in (lo,hi):
                self.assertEqual(v,design.validate(dict(self.card,portrait={name:v}))['portrait'][name])
            for v in (lo-.001,hi+.001,float('nan'),False,'1.0'):
                with self.assertRaises(ValueError):
                    design.validate(dict(self.card,portrait={name:v}))
        with self.assertRaises(ValueError):
            design.validate(dict(self.card,portrait={'eye_deep':.7}))

    def test_pin_sides(self):
        for side in ('left','right'):
            self.assertEqual([],portrait_review.issues(dict(self.data,side=side),side))
        self.assertEqual([],portrait_review.issues(dict(self.data,side='none',pin=None),'none'))
        self.assertTrue(portrait_review.issues(dict(self.data,side='none'),'none'))
        self.assertTrue(portrait_review.issues(self.data,'right'))

    def test_pin_attachment_and_occlusion(self):
        for key,v in [('samples',0),('side_ok',False),('obscured',-1),('obscured',65),('rim_faces',0),
                      ('anchor_faces',0),('nearest',.04),('median',float('nan')),('median',.051)]:
            broken=copy.deepcopy(self.data)
            broken['pin'][key]=v
            self.assertTrue(portrait_review.issues(broken,'left'),key)

    def test_eyes_on_both_sides(self):
        for part in self.data['eyes']:
            for key,v in [('samples',0),('over_skin',450),('obscured',60),('max_depth',.021),
                          ('min_depth',-.03),('max_depth',float('inf'))]:
                broken=copy.deepcopy(self.data)
                broken['eyes'][part][key]=v
                self.assertTrue(portrait_review.issues(broken,'left'),part+' '+key)
            broken=copy.deepcopy(self.data)
            del broken['eyes'][part]
            self.assertTrue(portrait_review.issues(broken,'left'))

    def test_face_review_rejects_distortion(self):
        from unittest.mock import patch
        import surface_review
        report=dict(surface='satin',views=list(surface_review.EXTRA_VIEWS))
        record=dict(profile='satin',charts={'SM_Face':{'layout':'portrait','stretch_p95':3.2}})
        with patch.object(surface_review,'image_files',return_value=[]):
            with self.assertRaisesRegex(ValueError,'distortion'):
                surface_review.validate(Path('.'),record,report)

    def test_missing_views_and_evidence(self):
        sample=dict(views=dict.fromkeys(quality.REQUIRED,{}),geometry={'status':'pass'},
                    atelier=False,portrait_required='left',portrait=self.data)
        errors=quality.clay_blockers(sample)
        self.assertTrue(any('temple' in k and 'features' in k for k in errors))
        sample['views'].update(dict.fromkeys(portrait_review.VIEWS,{}))
        self.assertEqual([],quality.clay_blockers(sample))
        del sample['portrait']
        self.assertTrue(quality.clay_blockers(sample))


if __name__=='__main__':
    unittest.main()
