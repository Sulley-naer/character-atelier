"""Plain-Python contract for external .blend layer checks."""
import argparse
import unittest
import layercheck


def sample(*flags):
    parser=argparse.ArgumentParser()
    layercheck.add_parser(parser.add_subparsers())
    args=parser.parse_args(['layercheck','some file.blend','--out','fresh','--mesh','Skirt',*flags])
    return layercheck.plan(args)


class Plan(unittest.TestCase):
    def test_self(self):
        plan=sample('--frames','2','1.5','3.25')
        self.assertEqual(plan['frames'],[1.5,2.,3.25])
        self.assertEqual(plan['own'],['Skirt'])
        self.assertFalse(plan['pairs'])

    def test_multiple(self):
        plan=sample('--mesh','Train','--mesh','Ribbon','--range','8','10')
        self.assertEqual(plan['frames'],[8,9,10])
        self.assertEqual(plan['own'],['Skirt','Train','Ribbon'])
        self.assertEqual(plan['pairs'],[('Skirt','Train'),('Skirt','Ribbon'),('Train','Ribbon')])

    def test_disjoint_against(self):
        plan=sample('--mesh','边饰','--against','带子','--against','Cup','--pairs-only','--range','2','2')
        self.assertEqual(plan['own'],[])
        self.assertEqual(plan['frames'],[2])
        self.assertEqual(plan['pairs'],[('Skirt','带子'),('Skirt','Cup'),('边饰','带子'),('边饰','Cup')])
        self.assertEqual(sample('--against','Ribbon','--frames','1')['own'],['Skirt'])

    def test_invalid(self):
        for flags in (('--frames','1','1.0'),('--frames','nan'),('--frames','inf'),('--frames','1048575'),
                      ('--range','2','1'),('--range','1','100001'),('--pairs-only','--frames','1'),
                      ('--mesh','Skirt','--frames','1'),('--against','Skirt','--frames','1'),
                      ('--mesh','   ','--frames','1'),('--against','x','--against','x','--range','1','2')):
            with self.subTest(flags=flags),self.assertRaises(ValueError):
                sample(*flags)

    def test_readable_html(self):
        name='<b>外衬 & 袖口</b>'
        plan=sample('--mesh',name,'--frames','1','5.25')
        data=dict(plan=plan,blender='5.3',scale_mm_per_unit=10,samples=[dict(frame=f,hits=[]) for f in plan['frames']])
        html=layercheck.summary(data)
        self.assertNotIn(name,html)
        self.assertIn('未发现相交',html)
        self.assertIn('5.25',html)
        data['samples'][1]['hits'].append(dict(objects=['Skirt',name],triangle_pairs=9,
                                                approximate_center_mm=[1.,11.,3.5]))
        html=layercheck.summary(data)
        self.assertIn('其中 1 个检测到相交',html)
        self.assertIn('1.0, 11.0, 3.5',html)
        self.assertNotIn(name,html)
        self.assertIn('&amp;',html)
        self.assertIn('layers.json',html)


if __name__=='__main__':unittest.main()
