"""Offline preview layout selection must preserve earlier deposited pages."""
import json
import tempfile
import unittest
from pathlib import Path

import delivery
import quality
import review_room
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
            self.assertIn('id="room"', current)
            self.assertIn('原画对照', current)
            self.assertIn('问题清单', current)
            self.assertNotIn('id="room"', page(room=False))
            self.assertIn('id="modes"', page(room=False))
            self.assertIn('1.11.1', delivery.PRE_ROOM)
            self.assertNotIn(delivery.VERSION, delivery.PRE_ROOM)
            previous = page(studio=False)
            self.assertNotIn('id="modes"', previous)
            self.assertIn('#board', previous)
            self.assertNotIn('#board', page(legacy=True))

    def test_local_art_requires_archived_name_and_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            art = folder/'original-front.png'
            art.write_bytes(b'fixture')
            board = dict(files=dict(front=art.name), originals=dict(front=quality.digest(art)))
            record = folder/'three-view.json'
            record.write_text(json.dumps(board))
            self.assertEqual(review_room.originals(folder, folder), {'front':art.name})
            art.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                review_room.originals(folder, folder)
            board['files']['front'] = '../'+art.name
            record.write_text(json.dumps(board))
            with self.assertRaises(ValueError):
                review_room.originals(folder, folder)

    def test_custom_still_only_advertises_provided_views(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            art = folder/'sheet 1.png'
            art.write_bytes(b'fixture')
            out = folder/'preview.html'
            args = ('</script><b>Name</b>', 'white', ['side='+str(art)], [], out)
            review_room.standalone(*args)
            page = out.read_text(encoding='utf8')
            self.assertNotIn('</script><b>Name', page)
            data = json.loads(page.split('id="review-settings" type="application/json">')[1].split('</script>')[0])
            self.assertEqual(data['groups'], {'white': {'side':'sheet%201.png'}})
            self.assertFalse(data['model'])
            self.assertFalse(data['refs'])
            with self.assertRaises(FileExistsError):
                review_room.standalone(*args)

    def test_handoff_is_deterministic_and_does_not_consult_local_art(self):
        meta = dict(head='b'*64, name='Review', views={'white':['front'],'colour':['hero']})
        labels = dict(front=('正面',''), hero=('斜侧',''))
        def render():
            return review_room.handoff('<html><body><main></main></body></html>', meta, labels)
        page = render()
        self.assertIn('views/colour/hero.png', page)
        self.assertIn('"refs": {}', page)
        self.assertEqual(page, render())
