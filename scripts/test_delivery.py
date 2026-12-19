"""Checks of the portable package contract without Blender or large test assets."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import delivery
import handoff
import quality
import selection


def digest(n):
    return f'{n:064x}'


def receipt():
    def verdict(name):
        return dict(decision='delegated' if name in ('form','final','edit') else 'checked',
                    basis='observed',utc='2026-12-19T00:00:00+00:00',
                    checks={k:'observed' for k in (selection.CHECKS if name=='edit' else quality.STAGES[name][1])})
    history=[
        selection.entry('clay',digest(1),'delegated',digest(2)),
        selection.entry('develop',digest(3),'delegated',digest(4),digest(5),surface='satin'),
        selection.entry('perform',digest(6),'delegated',digest(7),digest(8),jacket='on',visible=50,morphs=65),
        selection.entry('jacket',digest(9),'delegated',digest(10),digest(11),jacket='off',visible=40,morphs=65),
        selection.entry('finish',digest(12),'delegated',digest(13),digest(14),jacket='off',visible=40,
                        morphs=65,target='SM_Face',slot=0,roughness=.51),
        selection.entry('undo-finish',digest(15),'delegated',digest(16),digest(17),jacket='off',visible=40,
                        morphs=65,target='SM_Face',slot=0,roughness=.5,change_head=digest(12))]
    return dict(history=history,stages={k:verdict(k) for k in quality.ORDER},
                variations=[verdict('edit') for _ in history[2:]])


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.data=receipt()

    def test_complete(self):
        self.assertEqual(delivery.validate_reviews(self.data)[-1]['operation'],'undo-finish')

    def test_without_variants(self):
        self.data.update(history=self.data['history'][:2],variations=[])
        self.assertEqual(len(delivery.validate_reviews(self.data)),2)

    def test_technical_pass_not_consent(self):
        for phase in ('form','final'):
            row=receipt()
            row['stages'][phase]['decision']='checked'
            with self.assertRaises(ValueError):
                delivery.validate_reviews(row)

    def test_missing_stage(self):
        for phase in quality.ORDER:
            row=receipt()
            row['stages'].pop(phase)
            with self.assertRaises(ValueError):
                delivery.validate_reviews(row)

    def test_selection_needs_authority_and_observations(self):
        row=dict(schema=selection.SCHEMA,**self.data['variations'][0])
        selection.decision(row)
        for bad in (dict(decision='checked'),dict(decision='pending'),dict(basis='  '),
                    dict(checks={'match':'ok'}),dict(checks={'match':' ','protected':'ok'})):
            with self.assertRaises(ValueError):
                selection.decision({**row,**bad})

    def test_rejection_does_not_ship(self):
        self.data['variations'][-1]['decision']='rejected'
        self.data['history'][-1]['decision']='rejected'
        with self.assertRaises(ValueError):
            delivery.validate_reviews(self.data)

    def test_incomplete_review_chain(self):
        self.data['variations'].pop()
        with self.assertRaises(ValueError):
            delivery.validate_reviews(self.data)

    def test_unapproved_deltas(self):
        for i,key,value in [(3,'head',digest(6)),(2,'jacket','off'),(3,'jacket','on'),
                            (3,'morphs',12),(4,'visible',38),(4,'roughness',float('nan')),
                            (5,'slot',-1),(5,'change_head',digest(15)),(5,'operation','perform'),
                            (4,'decision','confirmed'),(3,'glb_sha256','x'),(1,'surface','other')]:
            row=copy.deepcopy(self.data)
            row['history'][i][key]=value
            with self.subTest(i=i,key=key),self.assertRaises(ValueError):
                delivery.validate_reviews(row)

    def test_page_uses_text_content_and_safe_json(self):
        attack='</script><script>1</script>'
        self.data['stages']['form']['basis']=attack
        meta=dict(name=attack,version='1.0.0',measurements=None,views={'white':['front'],'colour':['hero']})
        rig=dict(blender='5.3.1',fps=24,bones=52,frames=49,morph_channels=65,skinned_meshes=50)
        page=handoff.render(meta,self.data,rig,dict(packed=0))
        self.assertNotIn(attack,page)
        table=json.loads(page.split('id="catalog">',1)[1].split('</script>',1)[0])
        self.assertEqual(table['name'],attack)
        self.assertEqual(table['rows'][0][1]['basis'],attack)
        self.assertEqual(len(table['rows']),10)


class DirectoryTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name).resolve()
        self.folder=self.root/'交付 1'
        self.folder.mkdir()
        for name in delivery.REQUIRED:
            f=self.folder/name
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(name.encode())
        self.meta={'files':quality.fingerprint(self.folder,[self.folder/k for k in delivery.REQUIRED])}

    def audit(self):
        delivery.audit_files(self.folder,self.meta)

    def test_collection_rejects_duplicates(self):
        import collection
        with self.assertRaisesRegex(ValueError,'distinct'):
            collection.build([self.folder,self.folder],self.root/'index.html')

    def test_collection_never_changes_package(self):
        import collection
        quality.write(self.folder/'manifest.json',self.meta)
        with self.assertRaisesRegex(ValueError,'outside'):
            collection.build([self.folder],self.folder/'another.html')
        self.assertFalse((self.folder/'another.html').exists())

    def test_collection_stays_portable(self):
        import collection
        nested=self.root/'subdir'
        nested.mkdir()
        with self.assertRaisesRegex(ValueError,'above'):
            collection.build([self.folder],nested/'index.html')

    def test_collection_fails_closed(self):
        import collection
        out=self.root/'index.html'
        with self.assertRaisesRegex(ValueError,'Missing manifest'):
            collection.build([self.folder],out)
        self.assertFalse(out.exists())

    def test_collection_shared_views(self):
        import collection
        second=self.root/'other'
        second.mkdir()
        a=dict(name='甲',views={'white':['front','face'],'colour':['hero','front']},final='colour')
        b=dict(name='乙',views={'white':['front'],'colour':['hero'],'final':['hero','calm']},final='final')
        out=self.root/'index.html'
        with patch.object(collection,'item',side_effect=[a,b]):
            self.assertEqual(collection.build([self.folder,second],out),2)
        data=json.loads(out.read_text('utf8').split('id="collection">',1)[1].split('</script>')[0])
        self.assertEqual(list(data['sections']['white']['views']),['front'])
        self.assertEqual(list(data['sections']['final']['views']),['hero'])

    def test_closed_set(self):
        self.audit()
        (self.folder/'junk.txt').write_bytes(b'x')
        with self.assertRaises(ValueError):
            self.audit()

    def test_external_path_is_rejected_before_read(self):
        self.meta['files']['../other']=digest(16)
        with patch.object(quality,'verify',side_effect=AssertionError('outside read')),self.assertRaises(ValueError):
            self.audit()

    def test_missing_recovery(self):
        (self.folder/'recovery/clay.blend').unlink()
        with self.assertRaises(ValueError):
            self.audit()

    def test_changed_preview(self):
        (self.folder/'viewer.html').write_bytes(b'old')
        with self.assertRaises(ValueError):
            self.audit()

    def test_pinned_manifest(self):
        (self.folder/'manifest.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'fingerprint'):
            delivery.verify(self.folder,expected=digest(0))

    def test_existing_output(self):
        with self.assertRaises(ValueError):
            delivery.deliver(self.root,self.folder,None)

    def test_existing_selection(self):
        (self.folder/'selection.json').write_bytes(b'old choice')
        with self.assertRaises(ValueError):
            selection.select(self.folder,'rejected','test',{})
        self.assertEqual((self.folder/'selection.json').read_bytes(),b'old choice')

    def test_unreviewed_variant(self):
        (self.folder/'variant.json').write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError,'Review this variant'):
            selection.trace(self.folder)

    def test_circular_parent(self):
        with self.assertRaisesRegex(ValueError,'Circular'):
            selection.trace(self.folder,{self.folder})

    def test_interrupted_assembly_leaves_no_delivery(self):
        out=self.root/'new'
        h=SimpleNamespace(clay=self.folder,paint=self.folder,folder=self.folder)
        def fail(src,stage,callback):
            (stage/'partial').write_bytes(b'partial')
            raise ValueError('simulated failure')
        with patch.object(selection,'trace',return_value=h),patch.object(delivery,'assemble',side_effect=fail):
            with self.assertRaisesRegex(ValueError,'simulated'):
                delivery.deliver(self.folder,out,None)
        self.assertEqual(list(self.root.iterdir()),[self.folder])

    def test_edit_branch_not_an_output_root(self):
        paint=self.root/'paint'
        branch=self.root/'branch'
        branch.mkdir()
        quality.write(self.folder/'selection.json',{'parent':'../paint','change':'../branch'})
        h=SimpleNamespace(clay=self.root/'clay',paint=paint,folder=self.folder)
        self.assertIn(branch,selection.directories(h))
        with patch.object(selection,'trace',return_value=h),self.assertRaisesRegex(ValueError,'outside'):
            delivery.deliver(self.folder,branch/'release',None)


if __name__=='__main__':
    unittest.main()
