"""Blender-independent regressions for the aperture and motion evidence."""
import copy
import math
import struct
import unittest

import blink_review as blink
import chibi_eyes as eyes
import construction_review as sewing
import motion_review as motion
import quality


class ApertureTest(unittest.TestCase):
    def setUp(self):
        self.sample = dict(frames={
            k: {name:dict(area=.01*(1-v),count=451,clear=451,max_gap=.012,weight=v)
                for name in blink.PARTS} for k,v in blink.FRAMES.items()})

    def test_order_at_both_size_limits(self):
        for size in (.88,1.,1.1):
            for i in range(101):
                upper,lower,closed=eyes.aperture(i*.02-1,size)
                self.assertTrue(lower < closed < upper)

    def test_half_blink_visible_in_both_directions(self):
        self.assertFalse(blink.issues(self.sample))
        del self.sample['frames']['20.5']['SM_White.L']
        self.assertTrue(blink.issues(self.sample))

    def test_half_weight_does_not_prove_visibility(self):
        for field,value in [('clear',0),('max_gap',.05),('area',0),('area',math.nan),
                            ('weight',.12),('clear',-1),('count',True)]:
            c=copy.deepcopy(self.sample)
            c['frames']['17.5']['SM_Eye.R'][field]=value
            self.assertTrue(blink.issues(c),field)

    def test_closed_and_reopened(self):
        for f,v in [('19',.004),('49',.005)]:
            c=copy.deepcopy(self.sample)
            c['frames'][f]['SM_Iris.L']['area']=v
            self.assertTrue(blink.issues(c))

    def test_shifted_flat_pupil(self):
        self.sample['schema']='atelier-aperture-2'
        for r in self.sample['frames']['19'].values():
            r['crease_error']=.00003
        self.assertFalse(blink.issues(self.sample))
        self.sample['frames']['19']['SM_Pupil.L']['crease_error']=.023
        self.assertTrue(blink.issues(self.sample))

    def test_missing_eye_record_blocks_review(self):
        for record in (None, {}, {'frames':[]}, {'frames':{'1':{}}}):
            self.assertTrue(blink.issues(record))
        info={'views':{},'atelier':True,'geometry':{'status':'pass'},'blink_geometry':None}
        self.assertIn('眨眼几何检查未通过',quality.clay_blockers(info))


class ContactTest(unittest.TestCase):
    def setUp(self):
        seam=dict(samples=sewing.ARMHOLE_SEGMENTS+2,max_mm=0.)
        self.high=dict(vertices=5000,max_mm=.001,tolerance_mm=.005)
        self.data=dict(status='pass',errors=[],frames={
            str(i):dict(meshes=20,pairs=12,hits=[],armholes={'L':seam,'R':seam},high=dict(
                vertices=5000,pairs=19,hits=[],self_checked=True,motion_mm=5. if i==23 else 0.))
            for i in range(1,50)})

    def test_all_frames(self):
        motion.contacts(self.data,self.high)

    def test_wrong_identity_with_right_count(self):
        frames=self.data['frames']
        frames['50']=frames.pop('2')
        self.assertRaises(ValueError,motion.contacts,self.data,self.high)

    def test_missing_and_wide_seams(self):
        for v in (None,{},dict(L={'samples':38,'max_mm':1.},R={'samples':38,'max_mm':1.})):
            self.data['frames']['41']['armholes']=v
            self.assertRaises(ValueError,motion.contacts,self.data,self.high)

    def test_faults_below_summary(self):
        for field,value in [('self_checked',False),('pairs',17),('vertices',4999),('hits',['body']),
                            ('motion_mm',math.inf),('motion_mm',-.2)]:
            c=copy.deepcopy(self.data)
            c['frames']['35']['high'][field]=value
            self.assertRaises(ValueError,motion.contacts,c,self.high)

    def test_nonmoving_and_nonreturning(self):
        for frame,v in [('1',.001),('23',0.),('49',.011)]:
            c=copy.deepcopy(self.data)
            c['frames'][frame]['high']['motion_mm']=v
            self.assertRaises(ValueError,motion.contacts,c,self.high)

    def test_evidence_high_limits(self):
        motion.high_check(self.high)
        for field,value in [('vertices',True),('max_mm',math.nan),('tolerance_mm',.01),('vertices',0)]:
            self.assertRaises(ValueError,motion.high_check,dict(self.high,**{field:value}))

    def test_binary_animation_samples(self):
        doc={'accessors':[dict(componentType=5126,type='SCALAR',count=2,bufferView=0,byteOffset=4)],
             'bufferViews':[dict(buffer=0,byteLength=12,byteOffset=4)]}
        data=struct.pack('<4f',0.,0.,.5,1.)
        self.assertEqual(motion.floats(doc,data,0,2),(.5,1.))
        self.assertRaises(ValueError,motion.floats,doc,data[:-1],0,2)
        self.assertRaises(ValueError,motion.floats,doc,data,0,1)
        self.assertRaises(ValueError,motion.floats,doc,data[:12]+struct.pack('<f',math.nan),0,2)


if __name__ == '__main__':
    unittest.main()
