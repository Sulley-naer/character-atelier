"""Regression checks for opt-in guides, measurements, and review gates."""
import copy
import json
import unittest
from pathlib import Path

import bob
import bob_review as audit
import design
import quality


class BobTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(__file__).resolve().parents[1]/'references'
        self.card=json.loads((self.root/'kohaku-130.json').read_text('utf8'))
        self.rows={name:dict(role=role,rings=rings,section=section,editable=True,bound=True,
                            root=-.04,crossings=25,span=1.2,width=.08,min_step=.008,
                            turn_cos=.97,tip_ratio=.025,last_quarter=.61,
                            tip_z=.09 if name.endswith('.002') else -.03)
                   for name,(role,rings,section) in audit.LOCKS.items()}
        self.result=dict(schema=audit.SCHEMA,status='pass',blockers=[],locks=self.rows)

    def test_explicit_opt_in(self):
        for name in ('akane','kohaku'):
            card=json.loads((self.root/(name+'-130.json')).read_text('utf8'))
            self.assertEqual(card,design.validate(card))
            self.assertEqual(card,design.rebuild_card(card))
        for k in ['kohaku-120','akane-09','claude']:
            card=json.loads((self.root/(k+'.json')).read_text('utf8'))
            self.assertNotIn('bob_layers',design.validate(card))
        minimal=dict(style='anime',name='Bob',request='Bob',inferred='Test',hair='bob',bob_layers={})
        c=design.validate(minimal)
        for k in ('portrait','relief','sculpt','construction'):
            self.assertIn(k,c)
        self.assertNotIn('face_form',c)
        self.assertEqual(0,c['bob_layers']['sweep'])
        for hair in ('long','swept','pony','chignon'):
            with self.assertRaises(ValueError):
                design.validate(dict(minimal,hair=hair))
        with self.assertRaises(ValueError):
            design.validate(dict(minimal,style='chibi'))

    def test_control_ranges(self):
        for k,(a,b) in design.BOB_LAYERS.items():
            for v in [a,b]:
                self.assertEqual(v,design.validate(dict(self.card,bob_layers={k:v}))['bob_layers'][k])
            for v in [a-.001,b+.001,True,'0',float('nan')]:
                with self.assertRaises(ValueError):
                    design.validate(dict(self.card,bob_layers={k:v}))
        for bad in [None,[],dict(grade=.5)]:
            with self.assertRaises(ValueError):
                design.validate(dict(self.card,bob_layers=bad))

    def test_real_geometry_changes(self):
        before=copy.deepcopy(self.card)
        guides=list(bob.guides(self.card))
        self.assertEqual(34,len(guides))
        self.assertEqual(guides,list(bob.guides(self.card)))
        self.assertEqual(before,self.card)
        for k,(a,b) in design.BOB_LAYERS.items():
            for v in (a,b):
                c=copy.deepcopy(self.card)
                c['bob_layers'][k]=v
                after=list(bob.guides(c))
                self.assertEqual([g[0] for g in guides],[g[0] for g in after])
                self.assertNotEqual([g[1] for g in guides],[g[1] for g in after])
        self.assertTrue(all(len(pts)>=7 and w>0 and d>0 and material=='hair'
                            for name,pts,w,d,twist,material,role in guides))

    def test_missing_or_extra_locks(self):
        self.assertTrue(audit.valid(self.result))
        for name in audit.LOCKS:
            row=self.rows.pop(name)
            self.assertFalse(audit.valid(self.result))
            self.rows[name]=row
        self.assertFalse(audit.valid(dict(self.result,locks=dict(self.rows,extra={}))))
        for bad in [None,{},dict(self.result,status='fail'),dict(self.result,blockers=['unbound']),
                    dict(self.result,schema='another'),dict(self.result,locks=1)]:
            self.assertFalse(audit.valid(bad))

    def test_measurements_are_checked(self):
        for prefix in audit.PARTS:
            name='SM_'+prefix+'.R'
            for k,v in [('role','other'),('rings',0),('section',-1),('bound',1),
                        ('editable',False),('root',.015),('crossings',0),('crossings',True),
                        ('tip_ratio',.41),('span',None),('last_quarter',.08),
                        ('width',float('inf')),('min_step',0),('turn_cos',-.33),('tip_z',float('nan'))]:
                bad=dict(self.rows)
                bad[name]=dict(bad[name],**{k:v})
                self.assertFalse(audit.valid(dict(self.result,locks=bad)),(name,k))

    def test_graduation_both_sides(self):
        for side in 'LR':
            bad={k:dict(v,tip_z=.04) if k.startswith('SM_BackLock.'+side) else v
                 for k,v in self.rows.items()}
            self.assertFalse(audit.valid(dict(self.result,locks=bad)))

    def test_motion_in_head_space(self):
        data={str(i):{n:[0.,0. if i!=21 or n.startswith(('SM_Temple.','SM_TempleBase.')) else 1.5]
                      for n in audit.LOCKS} for i in range(1,50)}
        self.assertTrue(audit.drift_ok(data))
        for frame,row in [('3',[.1,.2]),('49',[0.,.06]),('21',[0.,0.]),('12',None),
                          ('22',[float('nan'),.1]),('9',[0.,120.])]:
            bad=copy.deepcopy(data)
            bad[frame]['SM_Feather.R']=row
            self.assertFalse(audit.drift_ok(bad))
        del data['38']
        self.assertFalse(audit.drift_ok(data))

    def test_paired_motion(self):
        curves={}
        for key in audit.LOCKS:
            if key.startswith(('SM_Temple.','SM_TempleBase.')):
                continue
            group='Wisp' if key.startswith(('SM_SideWisp.','SM_TempleFlare.')) else 'Lock'
            for i,side in enumerate(('Left','Right')):
                v=[0.]*49
                v[12+12*i]=.4
                curves[key+'/'+group+side]=v
        self.assertEqual(60,len(curves))
        self.assertTrue(audit.motion_ok(curves,True))
        self.assertFalse(audit.motion_ok(curves,False))
        self.assertTrue(audit.motion_ok({'SM_Pupil.L/Blink':[]},False))
        removed=dict(curves)
        del removed['SM_BackLock.L/LockRight']
        self.assertFalse(audit.motion_ok(removed,True))
        for value in [None,[0.]*49,[0.]*48,[.2]*49]:
            self.assertFalse(audit.motion_ok(dict(curves,**{'SM_Feather.L/LockLeft':value}),True))
        for key,row in curves.items():
            if key.endswith('Right'):
                row[12]=.02
        self.assertFalse(audit.motion_ok(curves,True))

    def test_view_angles_and_isolation(self):
        views={name:dict(angle=angle,ortho_scale=.34,frame=1) for name,angle in audit.VIEWS.items()}
        views['bob_core']['excluded_meshes']=205
        self.assertEqual([],audit.view_issues(views,220))
        self.assertTrue(audit.view_issues(views,221))
        for name in audit.VIEWS:
            for key,v in [('angle',0),('ortho_scale',2),('frame',5)]:
                copyviews=copy.deepcopy(views)
                copyviews[name][key]=v
                self.assertTrue(audit.view_issues(copyviews,220))
            self.assertTrue(audit.view_issues({k:v for k,v in views.items() if k!=name},220))

    def test_quality_requires_evidence(self):
        clay=dict(views=dict.fromkeys(quality.REQUIRED,{}),geometry={'status':'pass'},
                  atelier=False,bob_required=True,bob_layers=self.result,meshes=220)
        self.assertTrue(any('bob_left' in s for s in quality.clay_blockers(clay)))
        del clay['bob_layers']
        self.assertTrue(any('分层短发' in s for s in quality.clay_blockers(clay)))


if __name__=='__main__':
    unittest.main()
