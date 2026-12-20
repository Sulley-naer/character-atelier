"""Check optional joint and palm controls, evidence integrity and review coverage."""
import copy
import json
import unittest
from math import dist
from pathlib import Path

import design
import hand_form as form
import hand_review as audit
import quality


class HandTests(unittest.TestCase):
    def setUp(self):
        self.ref=Path(__file__).resolve().parents[1]/'references'
        self.card=json.loads((self.ref/'kohaku-140.json').read_text('utf8'))
        self.spec=design.detail('hand_form',{},design.HAND_FORM)
        sides={}
        for side in 'LR':
            palm=sides[side]=dict(radial=.033,ulnar=.026,opposition=.11,digits={})
            for name,length in zip(audit.NAMES,(.32,.35,.33,.27,.31)):
                poses={key:dict(pulp=.06,cap=.015,travel=d)
                       for key,d in zip(audit.POSES,(0,.14,.26))}
                palm['digits'][name]=dict(bound=True,loops=15 if name=='thumb' else 18,
                    length=length,tip_ratio=.16,joint_error=.003,min_turn=.93,nail_mm=.26,poses=poses)
        self.result=dict(schema=audit.SCHEMA,status='pass',blockers=[],sides=sides,
                         contacts={k:dict(low=[],high=[]) for k in audit.POSES})
        self.views={k:dict(angle=a,frame=1,ortho_scale=.18,excluded_meshes=174,
                           pose='grip' if k.startswith('grip') else 'rest')
                    for k,a in audit.VIEWS.items()}

    def test_cards(self):
        for k in ('kohaku-140','itsuki-140'):
            src=json.loads((self.ref/(k+'.json')).read_text('utf8'))
            self.assertEqual(src,design.rebuild_card(src))
        for k in ('kohaku-130','itsuki-120','claude','mizuki-09'):
            src=json.loads((self.ref/(k+'.json')).read_text('utf8'))
            self.assertNotIn('hand_form',design.validate(src))

    def test_minimum_card(self):
        minimal=dict(style='anime',name='Test',request='Test',inferred='Study',hand_form={})
        card=design.validate(minimal)
        self.assertEqual(self.spec,card['hand_form'])
        self.assertTrue({'physique','sculpt','construction','relief'}<=card.keys())
        self.assertNotIn('bob_layers',card)
        self.assertNotIn('face_form',card)
        with self.assertRaises(ValueError):
            design.validate(dict(minimal,style='chibi'))

    def test_limits(self):
        for k,(lo,hi) in design.HAND_FORM.items():
            for v in (lo,hi):
                self.assertEqual(v,design.validate(dict(self.card,hand_form={k:v}))['hand_form'][k])
            for v in (lo-.001,hi+.001,'0',False,float('nan'),float('inf')):
                with self.assertRaises(ValueError):
                    design.validate(dict(self.card,hand_form={k:v}))
        for v in (None,[],dict(depth=1)):
            with self.assertRaises(ValueError):
                design.validate(dict(self.card,hand_form=v))

    def test_lengths_and_splay(self):
        for length in design.HAND_FORM['length']:
            for fan in design.HAND_FORM['fan']:
                points=[form.anchors(i,dict(self.spec,length=length,fan=fan)) for i in range(4)]
                a,b,c,d=[sum(map(dist,row,row[1:])) for row in points]
                self.assertTrue(d<a<c<b)
                for left,right in zip(points,points[1:]):
                    self.assertGreater(dist(left[-1],right[-1]),dist(left[0],right[0]))

    def test_independent_controls(self):
        def sample(spec):
            return [form.anchors(i,spec) for i in range(5)]+[
                form.metacarpus(.5,1,.167,.13,.06,spec),
                form.section(.91,.5,-.866,2,spec)]
        ref=sample(self.spec)
        for k,(lo,hi) in design.HAND_FORM.items():
            low,high=[sample(dict(self.spec,**{k:value})) for value in (lo,hi)]
            self.assertNotEqual(low,high)
            self.assertNotEqual(ref,low)
            if k=='opposition':
                self.assertEqual(low[:4],high[:4])
                self.assertGreater(high[4][-1][1],low[4][-1][1])
            if k=='nail_bed':
                self.assertEqual(low[:-1],high[:-1])
                self.assertEqual(low[-1][:4],high[-1][:4])

    def test_weight_support(self):
        for thumb in (True,False):
            for i in range(42 if thumb else 17,107):
                for dorsal in (-1,-.5,0,.5,1):
                    weights=form.weights(['hand','a','b','c'],thumb,i*.01,dorsal)
                    self.assertTrue(1<=len(weights)<=2)
                    self.assertAlmostEqual(sum(weights.values()),1.)
                    self.assertGreater(min(weights.values()),0)
                    if i>=94:
                        self.assertGreater(weights['c'],.9999)
                    if i>=95:
                        self.assertEqual({'c':1},weights)

    def test_partial_and_malformed_records(self):
        self.assertTrue(audit.valid(self.result))
        for obj in (None,{},[],False,dict(self.result,sides={}),dict(self.result,contacts=[]),
                    dict(self.result,status='fail'),dict(self.result,blockers=['bad'])):
            self.assertFalse(audit.valid(obj))
        for side in 'LR':
            for key,bad in [('opposition',-.1),('ulnar',0.),('radial',True),('digits',{})]:
                row=copy.deepcopy(self.result)
                row['sides'][side][key]=bad
                self.assertFalse(audit.valid(row))

    def test_digit_evidence(self):
        for digit in audit.NAMES:
            for key,bad in [('bound',1),('loops',12),('joint_error',.015),('length',0.),
                            ('tip_ratio',1),('min_turn',-.95),('nail_mm',0),('poses',{})]:
                row=copy.deepcopy(self.result)
                row['sides']['R']['digits'][digit][key]=bad
                self.assertFalse(audit.valid(row))
        for digit,bad in [('ring',.401),('middle',.31),('little',.32),('index',.38)]:
            row=copy.deepcopy(self.result)
            row['sides']['L']['digits'][digit]['length']=bad
            self.assertFalse(audit.valid(row))

    def test_pose_evidence(self):
        for pose in audit.POSES:
            for prop,bad in [('pulp',.01),('cap',-.03),('travel',.51)]:
                row=copy.deepcopy(self.result)
                row['sides']['L']['digits']['thumb']['poses'][pose][prop]=bad
                self.assertFalse(audit.valid(row))
            for key in ('low','high'):
                row=copy.deepcopy(self.result)
                row['contacts'][pose][key]=[1]
                self.assertFalse(audit.valid(row))

    def test_view_evidence(self):
        self.assertFalse(audit.view_issues(self.views,175))
        for key in audit.VIEWS:
            for prop,bad in [('excluded_meshes',None),('pose','unknown'),('frame',15),
                             ('angle',1.),('ortho_scale',1.5)]:
                views=copy.deepcopy(self.views)
                views[key][prop]=bad
                self.assertTrue(audit.view_issues(views,175))
        self.assertTrue(audit.view_issues({},175))

    def test_gate(self):
        info=dict(atelier=False,views={},hand_required=True,meshes=175,hand_form=self.result,
                  geometry=dict(status='pass'))
        self.assertTrue(quality.clay_blockers(info))
        del info['hand_form']
        self.assertIn('缺少左右手部检查',quality.clay_blockers(info))
