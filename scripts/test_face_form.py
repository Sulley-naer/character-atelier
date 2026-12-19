"""Facial forms are optional. Validate actual measurements, timing and view evidence."""
import json
from pathlib import Path
import unittest
import design
import face_form
import face_review as f
import gallery
import quality
import viewer


def load_card(stem):
    return json.loads((Path(__file__).resolve().parents[1]/'references'/(stem+'.json')).read_text('utf8'))


class Forms(unittest.TestCase):
    def test_legacy(self):
        self.assertNotIn('face_form',design.validate(load_card('kohaku-13')))
        self.assertNotIn('portrait',design.validate(load_card('itsuki-10')))
        old=dict(style='chibi',name='X',request='Small',inferred='Test',face_form={})
        with self.assertRaises(ValueError):
            design.validate(old)

    def test_restore_cards(self):
        for stem in ('kohaku-110','itsuki-110'):
            card=design.validate(load_card(stem))
            self.assertEqual(card,design.rebuild_card(card))
            self.assertEqual(set(card['face_form']),set(design.FACE_FORM))

    def test_inheritance(self):
        mini=dict(style='anime',name='T',request='Face',inferred='Test',face_form={})
        c=design.validate(mini)
        self.assertTrue({'portrait','silhouette','relief','construction','sculpt','physique'}<=c.keys())
        self.assertEqual(set(c['face_form'].values()),{1})

    def test_ranges(self):
        card=load_card('itsuki-110')
        for name,(lo,hi) in design.FACE_FORM.items():
            for v in (lo,hi):
                self.assertEqual(v,design.validate(dict(card,face_form={name:v}))['face_form'][name])
            for v in (lo-.001,hi+.001,True,None,'1',float('inf'),float('nan')):
                with self.assertRaises(ValueError):
                    design.validate(dict(card,face_form={name:v}))
        for a in (False,[],{'smile':1}):
            with self.assertRaises(ValueError):
                design.validate(dict(card,face_form=a))

    def test_mouth_matches_intent(self):
        card=design.validate(load_card('kohaku-110'))
        z=face_form.mouth_line
        self.assertGreater(z(card,.3),z(card,0))
        self.assertAlmostEqual(z(card,1)-z(card,-1),2*card['sculpt']['smirk'])
        self.assertAlmostEqual(z(dict(card,expression='smile'),1)-z(card,1),.020)

    def test_each_control_affects_geometry(self):
        card=design.validate(load_card('itsuki-110'))
        def values(c):
            return [face_form.volumes(c,x,z,.02,.015,.003,.01)
                    for x,z in ((.14,.55),(.015,.154),(.021,.179),(.03,.269),(.01,.058))]
        for key in set(design.FACE_FORM)-{'lid_rim'}:
            a,b=design.FACE_FORM[key]
            low=dict(card,face_form=dict(card['face_form'],**{key:a}))
            high=dict(card,face_form=dict(card['face_form'],**{key:b}))
            self.assertGreater(max(abs(x-y) for x,y in zip(values(low),values(high))),.00005,key)
        def length(v):
            updated=dict(card,face_form=dict(card['face_form'],lid_rim=v))
            rows=face_form.lid_rows(1,True,updated,lambda u,upper:.5,lambda x,z:-.34,
                                    lambda x,y,z,t:(.44,y))
            return rows[-1][24][0][2]-rows[0][24][0][2]
        self.assertGreater(length(1.22),length(.83))

    def test_viewer_uses_actual_names(self):
        doc=dict(meshes=[dict(extras=dict(targetNames=['Blink',*f.CORRECTIONS])) for _ in range(32)])
        self.assertFalse(viewer.has_expressions(doc))
        doc['meshes'].append(dict(extras=dict(targetNames=['Smile','Curious'])))
        self.assertFalse(viewer.has_expressions(doc))
        doc['meshes'][-1]['extras']['targetNames'].append('Focus')
        self.assertTrue(viewer.has_expressions(doc))


class FaceEvidence(unittest.TestCase):
    def setUp(self):
        shape=dict(upper_lip=.007,lower_lip=.009,nose_tip=.044,left_ala=.003,right_ala=.003,
                   chin=.014,mouth_ink=.001,ink_max=.002)
        frames={}
        slides={}
        for frame,weight in f.FRAMES.items():
            row=frames[frame]={}
            for name in f.PARTS:
                size={'UpperRim':441,'LowerRim':441,'Lash':876,'Wing':300,'Waterline':684,'Lid':492}
                row[name]=dict(weight=weight,vertices=size[name[3:-2]],error=.0003,span=.006,root=.002,
                               section=.0004,height=.002,reveal=.002,lift=.005)
            slides[frame]={part+'/'+k:(.5 if float(frame)%1 else int(float(frame) in peaks))
                           for part in f.LAYERS for k,peaks in f.CORRECTIONS.items()}
        self.data=dict(schema=f.SCHEMA,features=shape,frames=frames,slides=slides,blockers=[],status='pass')
        self.views={k:dict(excluded_meshes=92,isolated='SM_Face',frame=1) for k in f.ISOLATED}
        self.views.update({k:dict(frame=v) for k,v in f.DETAILS.items()})
        self.tracks={part+'/Blink':[0.]*49 for part in f.LAYERS}
        self.tracks.update({part+'/'+key:[float(i in peaks) for i in range(1,50)]
                            for part in f.LAYERS for key,peaks in f.CORRECTIONS.items()})

    def test_valid(self):
        self.assertFalse(f.issues(self.data))
        self.assertFalse(f.view_issues(self.views,93))
        self.assertTrue(f.VIEWS<=gallery.LABELS.keys())
        self.assertEqual(64,len(f.correctives(self.tracks,required=True)))

    def test_missing_record(self):
        for key in ('schema','frames','features','slides'):
            for bad in (None,False,{},[],1):
                self.assertTrue(f.issues(dict(self.data,**{key:bad})))
        self.assertTrue(f.issues(None))

    def test_crease_evidence(self):
        shape=self.data['features']
        for key in shape:
            for bad in (float('nan'),float('inf'),-1,1,False,None):
                self.assertTrue(f.issues(dict(self.data,features=dict(shape,**{key:bad}))),key)
        self.assertTrue(f.issues(dict(self.data,features=dict(shape,ink_max=.0001))))

    def test_missing_blend_frame(self):
        for frame in f.FRAMES:
            copy=self.data['frames'].copy()
            del copy[frame]
            self.assertTrue(f.issues(dict(self.data,frames=copy)))

    def test_double_lid(self):
        row=self.data['frames']['17.5']
        for part in f.PARTS:
            v=row[part]
            for key,bad in [('vertices',0),('lift',.03),('weight',True),('reveal',-.01),
                            ('error',.01),('span',0),('root',.02),('height',0),('section',0)]:
                if key in ('height','section') and 'Rim.' in part:continue
                if key in ('error','span','root') and 'Rim.' not in part:continue
                row[part]=dict(v,**{key:bad})
                self.assertTrue(f.issues(self.data),(part,key))
            row[part]=v

    def test_stroke_frames(self):
        rows={str(i):{k:[.0007,.0016] for k in f.STROKES} for i in range(1,50)}
        self.assertFalse(f.stroke_issues(rows))
        for name in f.STROKES:
            for d in (None,{},[0,.001],[.002,.001],[.001,.009],[.0007,True],[.001,float('nan')]):
                broken=dict(rows)
                broken['4']=dict(rows['4'],**{name:d})
                self.assertTrue(f.stroke_issues(broken))
        del rows['4']['SM_Lip']
        self.assertTrue(f.stroke_issues(rows))
        del rows['4']
        self.assertTrue(f.stroke_issues(rows))
        self.assertTrue(f.stroke_issues(None))

    def test_slide_wrong_timing(self):
        row=self.data['slides']['20.5']
        row['SM_Lash.L/SlideLate']=1.
        self.assertTrue(f.issues(self.data))

    def test_slide_omitted(self):
        row=self.data['slides']['19']
        del row['SM_Glint.R/SlideEarly']
        self.assertTrue(f.issues(self.data))

    def test_missing_view_or_partial(self):
        for v in self.views:
            rest=self.views.copy()
            del rest[v]
            self.assertTrue(f.view_issues(rest,93))
        self.assertTrue(f.view_issues(self.views,98))
        self.views['skin_lips']['isolated']='SM_Mouth'
        self.assertTrue(f.view_issues(self.views,93))

    def test_wrong_sample(self):
        self.views['lid_half']['frame']=17
        self.assertTrue(f.view_issues(self.views,93))

    def test_missing_glb_layer(self):
        for name in ('SM_White.R/Blink','SM_UpperRim.L/SlideEarly','SM_Fleck1.R/SlideLate'):
            copy=self.tracks.copy()
            del copy[name]
            with self.assertRaises(ValueError):
                f.correctives(copy,required=True)
        self.assertFalse(f.correctives({}))
        with self.assertRaises(ValueError):
            f.correctives({},required=True)

    def test_misplaced_glb_sample(self):
        self.tracks['SM_White.R/SlideLate'][17]=0.
        with self.assertRaisesRegex(ValueError,'Invalid eye slide'):
            f.correctives(self.tracks)

    def test_clay_requires_prior_checks(self):
        info=dict(views=self.views,meshes=93,face_form=self.data,face_form_required=True,
                  atelier=False,geometry=dict(status='pass'))
        self.assertTrue(any('头脸' in msg for msg in quality.clay_blockers(info)))


if __name__=='__main__':
    unittest.main()
