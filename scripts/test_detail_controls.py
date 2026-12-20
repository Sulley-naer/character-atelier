"""Optional v1.8 forms and the boundary conditions of their surfaces."""
import math
import unittest

import design,hand_form,lower_form

BASE=dict(style='anime',name='K',request='Review',inferred='Test')
FORMS={'palm_form':design.PALM_FORM,'drape_form':design.DRAPE_FORM,'gaze_form':design.GAZE_FORM}


class Controls(unittest.TestCase):
    def test_standalone(self):
        for field,dependency in [('palm_form','hand_form'),('drape_form','lower_form'),('gaze_form','face_form')]:
            c=design.validate(dict(BASE,**{field:{}}))
            self.assertEqual(c.keys()&FORMS.keys(),{field})
            self.assertIn(dependency,c)
            self.assertIn('relief',c)
            self.assertEqual(c,design.rebuild_card(c))
            self.assertNotIn(dependency,BASE)

    def test_optional_ranges(self):
        for group,limits in FORMS.items():
            for key,(lo,hi) in limits.items():
                def spec(v):
                    return dict(BASE,**{group:{key:v}})
                for v in (lo,hi):
                    self.assertEqual(design.validate(spec(v))[group][key],v)
                for v in (lo-.01,hi+.01,True,False,None,'0.85',math.nan,math.inf):
                    with self.subTest(group=group,key=key,v=v),self.assertRaises(ValueError):
                        design.validate(spec(v))
            for bad in (False,None,1,[],{'wrong':1}):
                with self.assertRaises(ValueError):design.validate(dict(BASE,**{group:bad}))
            with self.assertRaises(ValueError):
                design.validate(dict(BASE,style='chibi',**{group:{}}))

    def test_only_skirts_have_drape(self):
        for kind in ('trousers','gi','courier'):
            with self.assertRaises(ValueError):design.validate(dict(BASE,outfit=kind,drape_form={}))
        for kind in ('haori','orbit'):
            self.assertEqual(design.validate(dict(BASE,outfit=kind,drape_form={}))['drape_form']['pull'],0)

    def test_no_implicit_override(self):
        data=dict(BASE,palm_form={},hand_form={'cup':1.03},drape_form={},lower_form={'bias':.56})
        c=design.validate(data)
        self.assertEqual(c['lower_form']['bias'],.56)
        self.assertEqual(c['hand_form']['cup'],1.03)
        self.assertEqual(data['palm_form'],{})
        with self.assertRaises(ValueError):
            design.validate(dict(BASE,gaze_form={},blink_mode='fixed'))

    def test_vault_and_soft_tissue(self):
        settings=design.validate(dict(BASE,palm_form={}))['palm_form']
        def pad(u,d,v=1):
            return hand_form.palm_depth(u,v,d,settings)
        for i in range(-10,11):
            self.assertEqual(pad(i/10,.1,-.6),0)
            self.assertEqual(pad(i/10,.063),0)
            self.assertEqual(pad(i/10,.291),0)
        self.assertLess(pad(.07,.158),0)
        self.assertGreater(pad(-.55,.14),.002)
        self.assertGreater(pad(.62,.164),.002)
        for x in (-.75,-.25,.25,.75):
            d=.244-.016*x
            self.assertGreater(pad(x,d),pad(x-.2,d))
            self.assertGreater(pad(x,d),pad(x+.2,d))

    def test_lift_and_continuous_seam(self):
        c=design.validate(dict(BASE,drape_form={}))
        def point(a,t,pull=None):
            gather=None if pull is None else dict(c['drape_form'],pull=pull)
            return lower_form.drape(a,t,c['lower_form'],1,gather)
        for pull in (-1,0,1):
            for t in (0,.2,.5,.77,1.05):
                for one,two in zip(point(0,t,pull),point(math.tau,t,pull)):
                    self.assertAlmostEqual(one,two)
            for a in (0,.9,1.51,2.79):
                self.assertEqual(point(a,.15,pull),point(a,.15))
        for side in (-1,1):
            self.assertGreater(point(1.14*side,1,side)[1]-point(1.14*side,1,-side)[1],.05)


if __name__=='__main__':unittest.main()
