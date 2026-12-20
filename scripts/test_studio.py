"""Offline preview layout selection must preserve earlier deposited pages."""
import tempfile
import unittest
from pathlib import Path

import viewer


class StudioTests(unittest.TestCase):
    def test_preview_generations(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            (folder / 'character.glb').write_bytes(b'preview fixture')
            def page(**options):
                return viewer.render(folder, folder / 'viewer.html', (), {}, '',
                                     home='index.html', **options)
            current = page()
            self.assertIn('id="modes"', current)
            self.assertIn('href="index.html"', current)
            self.assertNotIn('overview-studio.html', current)
            previous = page(studio=False)
            self.assertNotIn('id="modes"', previous)
            self.assertIn('#board', previous)
            self.assertNotIn('#board', page(legacy=True))
