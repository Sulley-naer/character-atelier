"""Offline contract tests. No Blender, Sculta or network access required."""
import argparse
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import sculta_adapter as s


def tetrahedron():
    # Repeated vertex at a normal seam. Blender dimensions are X=1, Y=2, Z=3 mm.
    points=[(0,0,0),(.001,0,0),(0,0,-.002),(0,.003,0),(0,0,0)]
    data=b''.join(struct.pack('<fff',*p) for p in points)
    indices=struct.pack('<12H',4,2,1,0,1,3,0,3,2,1,2,3)
    meta=dict(sculta_version=s.VERSION,sculta_unit='mm',sculta_yup=True,boolean_approximate=False)
    doc=dict(asset=dict(version='2.0',extras=meta),nodes=[dict(mesh=0)],scenes=[dict(nodes=[0])],
             meshes=[dict(primitives=[dict(attributes=dict(POSITION=0),indices=1)])],
             buffers=[dict(byteLength=len(data)+len(indices))],
             bufferViews=[dict(buffer=0,byteLength=len(data)),
                          dict(buffer=0,byteLength=len(indices),byteOffset=len(data))],
             accessors=[dict(bufferView=0,componentType=5126,type='VEC3',count=5),
                        dict(bufferView=1,componentType=5123,type='SCALAR',count=12)])
    return doc,data+indices


def glb(doc,data):
    raw=json.dumps(doc).encode()
    raw+=b' '*(-len(raw)%4)
    return (struct.pack('<4sIII4s',b'glTF',2,28+len(raw)+len(data),len(raw),b'JSON')+
            raw+struct.pack('<I4s',len(data),b'BIN\0')+data)


class ScultaTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.path=self.root/'part.glb'
        self.doc,self.data=tetrahedron()
        self.recipe=dict(object='Clasp',size_mm=[1,2,3],pipe='box(1,2,3)')

    def test_sample_recipe(self):
        recipe=s.q.read(Path(__file__).resolve().parents[1]/'references/sculta-clasp.json')
        self.assertTrue(s.parse_recipe(recipe).startswith('piece = box('))

    def test_no_scene_files_macros_or_invalid_dimensions(self):
        for change in (dict(pipe='load("scene.glb")'),dict(pipe='box(1,2,3)\nbox(1,1,1)'),
                       dict(pipe='box(1,2,3) | save(abc)'),dict(pipe='box(1,2,3); exit'),
                       dict(object='../clasp'),dict(size_mm=[0,2,3]),dict(size_mm=[True,2,3]),
                       dict(size_mm=[1,float('nan'),3]),dict(extra=123)):
            with self.subTest(change=change),self.assertRaises(ValueError):
                s.parse_recipe({**self.recipe,**change})

    def test_axes_welding_and_units(self):
        self.path.write_bytes(glb(self.doc,self.data))
        verts,faces=s.mesh(self.path,[1,2,3])
        self.assertEqual((len(verts),len(faces)),(4,4))
        self.assertAlmostEqual(verts[2][1],.002)
        self.assertAlmostEqual(verts[3][2],.003)
        with self.assertRaises(ValueError):
            s.mesh(self.path,[1,3,2])

    def test_reject_complex_or_external_glb(self):
        for change in (dict(skins=[]),dict(animations=[]),dict(nodes=[dict(mesh=0,scale=[1]*3)]),
                       dict(buffers=[dict(uri='a.bin')]),dict(images=[]),dict(nodes=[{},{}])):
            self.path.write_bytes(glb({**self.doc,**change},self.data))
            with self.subTest(change=change),self.assertRaises(ValueError):
                s.mesh(self.path,[1,2,3])

    def test_invalid_geometry(self):
        for data in (self.data[:-4],self.data[:-2]+b'\0\0',self.data[:-2]+b'\xff\xff'):
            self.path.write_bytes(glb(self.doc,data))
            with self.assertRaises((ValueError,IndexError)):
                s.mesh(self.path,[1,2,3])

    def test_reject_approximation_or_warning(self):
        part=dict(watertight=True,consistent_winding=True,components=1,tris=4,signed_volume=1,
                  non_manifold_edges=0,non_manifold_verts=0,boundary_edges=0,degenerate_faces=0,
                  nan_verts=0,size=[1,2,3])
        obs=dict(ok=True,boolean_approximate=False,warnings=[],parts=dict(piece=part))
        self.assertEqual(part,s.validate_observation(obs,[1,2,3]))
        for change in (dict(boolean_approximate=True),dict(warnings=['warning']),
                       dict(parts=dict(piece={**part,'components':2}))):
            with self.assertRaises(ValueError):
                s.validate_observation({**obs,**change},[1,2,3])

    def test_missing_engine_and_wrong_version(self):
        args=argparse.Namespace(engine=self.root/'absent',node=None)
        with self.assertRaises(ValueError):
            s.command(args)
        with patch.object(s,'execute',return_value='0.4.0'),self.assertRaises(ValueError):
            s.doctor(['sculta'])

    def test_bad_source_zip_and_no_overwrite(self):
        archive=self.root/'bad.zip'
        with zipfile.ZipFile(archive,'w') as z:
            for name in s.PACKAGE:
                z.writestr('sculta-0.5.0/'+name,b'invalid')
        dest=self.root/'runtime'
        with self.assertRaises(ValueError):
            s.setup(archive,dest)
        self.assertFalse(dest.exists())
        with self.assertRaises(FileExistsError):
            s.new_folder(self.root)

    def test_single_plan_scope(self):
        s.q.write(self.root/'clay.json',dict(objects=['Existing']))
        plan=dict(kind='restore',camera=dict(collection=None),part='Clasp',allow_objects=['Clasp'])
        with patch.object(s.tv,'load_plan',return_value=(self.root,plan)):
            self.assertEqual(s.plan_for(self.path,'Clasp'),(self.root,plan))
            for change in (dict(kind='technical'),dict(allow_objects=['Extra','Clasp']),
                           dict(fields=['head']),dict(remove_objects=['Existing']),
                           dict(camera=dict(collection='Hair')),dict(allow_objects=['Existing'])):
                bad={**plan,**change}
                with patch.object(s.tv,'load_plan',return_value=(self.root,bad)),self.assertRaises(ValueError):
                    s.plan_for(self.path,'Clasp')
            plan.update(kind='correct',part='Existing',allow_objects=[])
            self.assertEqual(s.plan_for(self.path,'Existing'),(self.root,plan))
            with self.assertRaises(ValueError):
                s.plan_for(self.path,'Clasp')

    def test_plan_and_artifact_integrity(self):
        s.q.write(self.root/'recipe.json',self.recipe)
        (self.root/'part.sculta').write_text(s.parse_recipe(self.recipe),encoding='utf8')
        self.path.write_bytes(glb(self.doc,self.data))
        for v in s.VIEWS:
            (self.root/(v+'.png')).write_bytes(b'fixture')
        manifest=dict(schema=s.SCHEMA,version=s.VERSION,object='Clasp',size_mm=[1,2,3],
                      plan_sha256='a'*64,vertices=4,triangles=4,
                      evidence={k:s.q.digest(self.root/k) for k in s.ARTIFACTS})
        s.q.write(self.root/'part.json',manifest)
        self.assertEqual(s.verify_part(self.root,'a'*64),manifest)
        with self.assertRaises(ValueError):
            s.verify_part(self.root,'b'*64)
        (self.root/'front.png').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            s.verify_part(self.root,'a'*64)

    def test_fit_freezes_evidence_and_restarts_review(self):
        import test_threeview
        fixture=test_threeview.ThreeViewTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        notes=dict(test_threeview.NOTES,part='Clasp',kind='restore',allow_objects=['Clasp'],fields=[],
                   visible='腰带正中可见方形金属扣',issue='正面腰带中间缺少扣件',action='补回腰带正面原有方扣')
        plan=test_threeview.reviewed_plan(fixture.d,fixture.plan,**notes)
        stamp=s.q.digest(fixture.plan)
        out=self.root/'output'
        s.q.write(self.root/'recipe.json',self.recipe)
        (self.root/'part.sculta').write_text(s.parse_recipe(self.recipe),encoding='utf8')
        self.path.write_bytes(glb(self.doc,self.data))
        for v in s.VIEWS:
            (self.root/(v+'.png')).write_bytes(v.encode())
        manifest=dict(schema=s.SCHEMA,version=s.VERSION,object='Clasp',size_mm=[1,2,3],
                      plan_sha256=stamp,vertices=4,triangles=4,
                      evidence={k:s.q.digest(self.root/k) for k in s.ARTIFACTS})
        s.q.write(self.root/'part.json',manifest)
        args=argparse.Namespace(part=self.root,plan=fixture.plan,position=[0,0,1],rotation=None,
                                rig=None,bone=None,out=out,diagnostics=False)
        calls=[]
        def launch(op,src,**kw):
            calls.append(op)
            target=out/'character.blend'
            if op=='sculta-fit':
                self.assertEqual(s.q.digest(src),plan['source_sha256'])
                target.write_bytes(b'candidate')
            else:
                self.assertEqual(src,target)
            record=dict(object='Clasp',kind='restore',plan_sha256=stamp,part_sha256=s.q.digest(self.path),
                        source_sha256=plan['source_sha256'],candidate_sha256=s.q.digest(target))
            s.q.write(out/(op+'.json'),record)
        def render(src):
            info=dict(fixture.info,original_files={},objects=[*fixture.info['objects'],'Clasp'])
            for view in info['views']:
                (out/(view+'.png')).write_bytes(('new-'+view).encode())
            s.q.write(out/'clay.json',info)
            report=dict(views=list(info['views']),rig='untested',blend_sha256=s.q.digest(src))
            s.q.write(out/'report.json',report)
            s.tv.freeze(out,args,info,s.q.digest(src))
            s.q.start(out,src,report)
        result=s.fit(args,launch,render)
        self.assertEqual(calls,['sculta-fit','sculta-reopen'])
        self.assertEqual(result['review'],'form')
        self.assertFalse(result['ready_to_develop'])
        self.assertEqual(s.q.read(out/'three-view.json')['added'],['Clasp'])
        self.assertIn('correction',s.q.state(out)['next_checks'])
        (out/'sculta'/'side.png').write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError,'Evidence changed'):
            s.q.state(out)

    def test_unplanned_or_unplaced_never_launches(self):
        plan_path=self.root/'plan.json'
        s.q.write(plan_path,dict())
        args=argparse.Namespace(part=self.root,plan=plan_path,position=None,rotation=None,
                                rig=None,bone=None,out=self.root/'candidate')
        def fail(*args,**kwargs):
            self.fail('Unexpected Blender call')
        s.q.write(self.root/'part.json',dict(schema=s.SCHEMA,version=s.VERSION,plan_sha256=None))
        with self.assertRaises(ValueError):
            s.fit(args,fail,fail)
        src=self.root/'source.blend'
        src.write_bytes(b'test')
        s.q.write(self.root/'quality.json',dict(source=src.name))
        s.q.write(self.root/'clay.json',{})
        plan=dict(source_sha256=s.q.digest(src),kind='restore')
        with patch.object(s,'verify_part',return_value=dict(object='Clasp')), \
             patch.object(s,'plan_for',return_value=(self.root,plan)):
            with self.assertRaises(ValueError):
                s.fit(args,fail,fail)
            args.position=[0,0,1]
            args.rig='Rig'
            with self.assertRaises(ValueError):
                s.fit(args,fail,fail)
            plan['kind']='correct'
            with self.assertRaises(ValueError):
                s.fit(args,fail,fail)
        self.assertFalse(args.out.exists())


if __name__=='__main__':
    unittest.main()
