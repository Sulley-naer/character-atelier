"""Footwear design, grounding, diagnostic and release contract tests."""
import math
from copy import deepcopy
from pathlib import Path
from itertools import product
import unittest
import boot_review as boots
import design
import footwear
import quality


def record():
    result=dict(schema=boots.SCHEMA,status='pass',blockers=[],poses={},outfit='orbit',
                controls=dict.fromkeys(design.BOOT_FORM,1.))
    for label,(knee,ankle,*toe) in boots.ANGLES.items():
        row=result['poses'][label]=dict(parts=24,self_hits=0,skin_hits=0,crossings=0,cloth_hits=0,
            lining_mm=2.1,welt_mm=0,welt_probes=328,min_gap_mm=.18,max_gap_mm=1.5,probes=7742,
            joins={k+'.'+s:30 for k in boots.JOINS for s in 'LR'})
        for s,t in zip('LR',toe):
            row[s]=dict(heel_mm=45 if ankle else 0,ball_mm=0,low_mm=0,heel_rows=0 if ankle else 18,
                        toe_mm=4.5 if ankle else 45 if t else 0,peak_mm=60 if t or knee else 0,
                        ball_rows=1 if t else 8)
    return result


class BootTests(unittest.TestCase):
    def setUp(self):
        self.card=dict(name='Test',request='Check',inferred='Fixture',style='anime')
        self.spec=dict.fromkeys(design.BOOT_FORM,1.)

    def test_no_migration(self):
        refs=Path(__file__).resolve().parents[1]/'references'
        for name in ('itsuki','kohaku'):
            old=design.validate(quality.read(refs/(name+'-160.json')))
            new=design.validate(quality.read(refs/(name+'-170.json')))
            self.assertNotIn('boot_form',old)
            self.assertEqual(new.pop('boot_form').keys(),design.BOOT_FORM.keys())
            self.assertEqual(old,new)

    def test_boot_requires_structure(self):
        for outfit in ('gi','haori','orbit','trousers','courier'):
            c=design.validate(dict(self.card,outfit=outfit,boot_form={}))
            self.assertEqual(c['boot_form'],self.spec)
            self.assertTrue({'physique','relief','lower_form','construction'}<=c.keys())
            self.assertEqual(design.rebuild_card(c),c)

    def test_bad_fields(self):
        for spec in [None,[],dict(size=1),dict(toe=False),dict(welt=float('inf'))]:
            with self.assertRaises(ValueError):
                design.validate(dict(self.card,boot_form=spec))
        with self.assertRaises(ValueError):
            design.validate(dict(self.card,boot_form={},style='chibi'))
        for k,(a,b) in design.BOOT_FORM.items():
            for v in (a-.0001,b+.0001,float('nan'),'1',True,None):
                with self.assertRaises(ValueError):
                    design.validate(dict(self.card,boot_form={k:v}))

    def test_two_flat_patches(self):
        for w in design.BOOT_FORM['welt']:
            spec=dict(self.spec,welt=w)
            for y in (-.53,-.46,-.40,.04,.1,.14):
                self.assertEqual(footwear.profile(y,spec)[0],0.)
            for y in (-.75,-.19):
                self.assertGreater(footwear.profile(y,spec)[0],.032)

    def test_soles_and_shaft_are_independent(self):
        for values in product(*design.BOOT_FORM.values()):
            spec=dict(zip(design.BOOT_FORM,values))
            for step in range(1,80):
                for x,y,z in footwear.sole_ring(step/80,spec):
                    weights=footwear.shoe_weight((x,y,z),'.R')
                    self.assertTrue(weights.keys()<={'toe.R','foot.R'})
                    self.assertAlmostEqual(sum(weights.values()),1.)
            for pants in (True,False):
                for k in (1.5,1.9,2.):
                    for j in range(24):
                        p=footwear.upper(j*math.tau/24,k,pants,spec,.024)
                        self.assertEqual(footwear.shoe_weight(p,'.L'),{'shin.L':1.})

    def test_vamp_rises_at_both_limits(self):
        for values in product(*design.BOOT_FORM.values()):
            spec=dict(zip(design.BOOT_FORM,values))
            for j in range(32):
                for lining in (0,-.012):
                    z=[footwear.upper(j*math.tau/32,k/28,False,spec,lining)[2] for k in range(29)]
                    self.assertTrue(all(a<b for a,b in zip(z,z[1:])))

    def test_matching_perimeter(self):
        n=footwear.SECTION
        for side in 'LR':
            ids=list(boots.seam(side).values())
            self.assertEqual(len(set(ids)),164)
            for a,b in zip(ids,ids[1:]+ids[:1]):
                self.assertIn(abs(a-b),(1,n))
        for values in product(*design.BOOT_FORM.values()):
            spec=dict(zip(design.BOOT_FORM,values))
            sole=[p for j in range(footwear.SOLE_STEPS+1)
                  for p in footwear.sole_ring(footwear.station(j),spec)]
            for i in range(footwear.RIM):
                outer,inner=footwear.seated(i,0,False,spec,sole)
                self.assertEqual(outer,sole[footwear.seat_index(i)])
                self.assertGreater(inner[2],outer[2])
                self.assertGreater(footwear.seated(i,1/28,False,spec,sole)[0][2],outer[2])

    def test_final_shape_fields_and_return(self):
        r=record()
        self.assertTrue(boots.valid(r))
        card=design.validate(dict(self.card,boot_form={}))
        self.assertTrue(boots.valid(r,card))
        self.assertFalse(boots.valid(r,dict(card,outfit='gi')))
        self.assertFalse(boots.valid(r,dict(card,boot_form=dict(self.spec,shaft=.92))))
        for key,value in [('parts',23),('skin_hits',1),('cloth_hits',True),('self_hits',9),
                          ('crossings',1),('joins',{}),('lining_mm',0),('min_gap_mm',-.4),
                          ('probes',None),('welt_mm',.000001),('welt_probes',327),('max_gap_mm',float('nan'))]:
            bad=deepcopy(r)
            bad['poses']['bend'][key]=value
            self.assertFalse(boots.valid(bad),key)
        for label,s,key,value in [('left','R','peak_mm',.1),('right','R','toe_mm',0),
                ('rest','L','low_mm',-.2),('rest','L','ball_rows',3),('return','R','peak_mm',1),
                ('rise','L','ball_mm',1),('rise','R','heel_rows',1),('rise','R','heel_mm',0),
                ('bend','L','heel_mm',.1),('half','R','peak_mm',0)]:
            bad=deepcopy(r)
            bad['poses'][label][s][key]=value
            self.assertFalse(boots.valid(bad),label)
        for k in boots.ANGLES:
            bad=deepcopy(r)
            del bad['poses'][k]
            self.assertFalse(boots.valid(bad))

    def test_exchange_requires_real_response(self):
        r=dict(meshes=24,pose_error_m=dict.fromkeys(boots.ANGLES,.00000001),
               toe_travel_m={'R':.045,'L':.045},seam_error_m=dict.fromkeys(boots.ANGLES,0.))
        def valid(result):
            return boots.exchange_ok(dict(surfaces=dict(boots=result)))
        self.assertTrue(valid(r))
        self.assertFalse(valid(dict(r,meshes=23)))
        for v in (False,float('nan'),0,.02):
            self.assertFalse(valid(dict(r,toe_travel_m=dict(L=v,R=.045))))
        self.assertFalse(valid(dict(r,pose_error_m=dict(r['pose_error_m'],bend=.001))))
        self.assertFalse(valid(dict(r,pose_error_m={})))
        self.assertFalse(valid(dict(r,seam_error_m={})))
        self.assertFalse(valid(dict(r,seam_error_m=dict(r['seam_error_m'],rise=.00000011))))

    def test_uv_copies_must_stay_together(self):
        paired=[(('shoe',0),('sole',0)),(('shoe',1),('sole',0))]
        sample={'shoe':[(.1,0,0),(.1,0,0)],'sole':[(.1,0,0)]}
        self.assertEqual(boots.seam_drift(sample,paired),0.)
        sample['shoe'][1]=(.1,0,.000001)
        self.assertAlmostEqual(boots.seam_drift(sample,paired),.000001,places=10)

    def test_isolation_required(self):
        views={k:dict(pose=p,frame=1,angle=a,ortho_scale=.42,
                      excluded_meshes=300-(24 if k in ('boot_pair','boot_rear') else 12))
               for k,(p,a) in boots.VIEWS.items()}
        self.assertFalse(boots.view_issues(views,300))
        for key in boots.VIEWS:
            self.assertTrue(boots.view_issues(dict(views,**{key:None}),300))
            for field in ('angle','pose','frame','ortho_scale','excluded_meshes'):
                bad=deepcopy(views)
                bad[key][field]=0
                self.assertTrue(boots.view_issues(bad,300))
