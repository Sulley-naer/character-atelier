import argparse
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import hair_adapter as hair


class HairTests(unittest.TestCase):
    def setUp(self):
        self.path = hair.HERE.parent/'references/hairmesh-wave.json'
        self.card = hair.read(self.path)
        self.lock = self.card['locks'][0]
        self.chain = [[.1, 'Root'], [.5, 'B'], [.9, 'Tip']]

    def test_sample_card(self):
        self.assertIs(hair.validate(self.card), self.card)

    def test_duplicate_group(self):
        self.card['locks'].append(copy.deepcopy(self.lock))
        self.assertRaises(ValueError, hair.validate, self.card)

    def test_steps(self):
        for n in [0, False, 42, 10**400, float('nan'), float('inf')]:
            self.card['step_mm'] = n
            self.assertRaises(ValueError, hair.validate, self.card)

    def test_collapsed_tip(self):
        self.lock['left'][-1] = self.lock['right'][-1]
        self.assertRaises(ValueError, hair.validate, self.card)

    def test_pair_length(self):
        self.lock['right'].pop()
        self.assertRaises(ValueError, hair.validate, self.card)

    def test_bad_anchor(self):
        self.lock['right'][0][2] = float('nan')
        self.assertRaises(ValueError, hair.validate, self.card)

    def test_flip(self):
        a,b = self.lock['left'], self.lock['right']
        a[2],b[2] = b[2],a[2]
        self.assertRaises(ValueError, hair.validate, self.card)

    def test_chain(self):
        self.assertEqual(hair.weights(self.chain, 0), {'Root':1})
        self.assertEqual(hair.weights(self.chain, .5), {'B':1})
        self.assertEqual(hair.weights(self.chain, 1), {'Tip':1})
        for i in range(101):
            row = hair.weights(self.chain, i/100)
            self.assertAlmostEqual(sum(row.values()), 1)
            self.assertGreater(min(row.values()), 0)
            self.assertLessEqual(len(row), 2)

    def test_bad_chain(self):
        for items in [[], [[0,'A'], [0,'B']], [[1,'A'], [0,'B']], [[.1,'']]]:
            self.assertRaises(ValueError, hair.binding, dict(rig='Head', chains={'a':items}))

    def test_frames(self):
        hair.samples([1,12,24], ['Arm','Collar'])
        for frames,meshes in [([],['a']), ([1,1],['a']), ([1],['']), ([1],['a','a']), ([False],['a'])]:
            self.assertRaises(ValueError, hair.samples, frames, meshes)

    def test_reject_before_startup(self):
        parser = argparse.ArgumentParser()
        hair.add_parser(parser.add_subparsers(dest='cmd'))
        with tempfile.TemporaryDirectory() as tmp, patch.object(hair, 'worker') as launch:
            dest = Path(tmp)/'new'
            for extra in [['--out',tmp], ['--out',str(hair.HERE/'new')], ['--scale','1'],
                          ['--target','old.blend'], ['--head-object','head'], ['--head-min-z','1']]:
                args = parser.parse_args(['hairmesh',str(self.path),'--out',str(dest)] + extra)
                self.assertRaises(ValueError, hair.run, args, 'blender')
            launch.assert_not_called()
            self.assertFalse(dest.exists())
