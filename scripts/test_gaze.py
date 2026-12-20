"""Design, clips and independent eye evidence on plain Python."""
import json
import math
import tempfile
from pathlib import Path
import unittest
import design,gaze,gaze_review as check,gallery,viewer
from rig_audit import POSITION_EPS


def card():
    return design.validate(dict(name='M',style='anime',request='one',inferred='two',gaze_form={}))


def record():
    settings=check.settings(card())
    rows={}
    for t in check.FRAMES:
        x,z=gaze.aim(float(t))
        row=rows[t]={}
        for name in gaze.LAYERS:
            row[name]=dict(x=x*settings['width'],z=z*settings['height'],gap=.001,skin=.002,
                leak=0,blocked=0,area_ratio=1.,visible=350,clear=451,overlap=402)
    trims={k:dict(weights=0,idle=0,iris=.00001,layers=.0009) for k in check.TRIMS}
    return dict(schema=check.SCHEMA,settings=settings,trims=trims,frames=rows,drivers=len(check.TRACKS),
                peak_weight_error=1e-7,blockers=[],status='pass')


class Gaze(unittest.TestCase):
    def test_all_anchors_covered(self):
        self.assertEqual(len(gaze.LAYERS),18)
        self.assertEqual(len(check.TRACKS),180)
        for name,pair in gaze.DIRECTIONS.items():
            w=gaze.weights(*pair)
            self.assertEqual(w[name],1)
            self.assertEqual(sum(w.values()),1)

    def test_projection_of_mixture(self):
        for i in range(-20,21):
            for j in range(-20,21):
                x,z=i/20,j/20
                w=gaze.weights(x,z)
                for axis,expected in enumerate((x,z)):
                    self.assertAlmostEqual(sum(w[k]*v[axis] for k,v in gaze.DIRECTIONS.items()),expected)
                self.assertAlmostEqual(sum(w[k] for k in gaze.DIRECTIONS),max(abs(x),abs(z)))
                self.assertTrue(all(0<=n<=1 for n in w.values()))
                self.assertAlmostEqual(w['LookArcX'],gaze.weights(-x,z)['LookArcX'])
                self.assertAlmostEqual(w['LookArcZ'],gaze.weights(x,-z)['LookArcZ'])

    def test_sector_crossings_match_glb(self):
        self.assertEqual(len(check.SUBFRAMES),78)
        for i in range(1,49):
            a,b=[gaze.weights(*gaze.aim(t)) for t in (i,i+1)]
            for dt in (.125,.25,.5,.75,.875):
                for k,v in gaze.weights(*gaze.aim(i+dt)).items():
                    self.assertAlmostEqual(v,(1-dt)*a[k]+dt*b[k],msg=f'{i+dt} {k}')

    def test_return_and_blink(self):
        self.assertEqual(gaze.aim(6),(-.9,.32))
        self.assertEqual(gaze.aim(31),(.62,-.39))
        for f in (1,*range(16,23),49):
            self.assertEqual(gaze.aim(f),(0,0))
        for v in (1.1,-1.1,math.nan,math.inf):
            with self.assertRaises(ValueError):gaze.weights(v,.1)
            with self.assertRaises(ValueError):gaze.weights(0,v)
        for f in (0,50,math.nan):
            with self.assertRaises(ValueError):gaze.aim(f)

    def test_views(self):
        self.assertEqual(set(check.VIEWS),{'gaze_home','gaze_right','gaze_left','gaze_return'})
        self.assertLessEqual(check.VIEWS.keys(),gallery.LABELS.keys())
        views={k:dict(frame=f,angle=a) for k,(f,a) in check.VIEWS.items()}
        self.assertFalse(check.view_issues(views))
        views['gaze_home']['frame']=True
        views['gaze_left']['angle']=30
        del views['gaze_return']
        self.assertEqual(len(check.view_issues(views)),3)

    def test_surface_samples(self):
        data=dict(space='first-pose head',meshes=18,frame_error_m=dict.fromkeys(check.SUBFRAMES,.000001))
        rig=dict(surfaces=dict(gaze=data))
        self.assertTrue(check.exchange_ok(rig))
        for v in (-1,None,False,float('nan'),POSITION_EPS*1.01):
            data['frame_error_m']['3.25']=v
            self.assertFalse(check.exchange_ok(rig))
        del data['frame_error_m']['3.25']
        self.assertFalse(check.exchange_ok(rig))
        self.assertFalse(check.exchange_ok({}))

    def test_actual_curves_required(self):
        check.verify_tracks({})
        with self.assertRaises(ValueError):check.verify_tracks({},True)
        tracks={k:[gaze.weights(*gaze.aim(i))[k.split('/')[1]] for i in range(1,50)]
                for k in check.TRACKS}
        check.verify_tracks(tracks,True)
        name='SM_Pupil.L/LookRU'
        for v in (None,[],[0]*49,[float('nan')]*49,tracks[name][::-1]):
            with self.assertRaises(ValueError):check.verify_tracks(dict(tracks,**{name:v}))
        del tracks[name]
        with self.assertRaises(ValueError):check.verify_tracks(tracks)

    def test_damaged_evidence(self):
        data=record()
        self.assertEqual(check.issues(data,card()),[])
        for k,v in [('drivers',179),('peak_weight_error',1e-3),('schema','wrong'),('settings',{})]:
            with self.subTest(k=k):
                self.assertTrue(check.issues(dict(data,**{k:v}),card()))
        other=card()
        other['gaze_form']['vertical']=.8
        self.assertTrue(check.issues(data,other))
        del data['frames']['4.5']['SM_Halo.R']
        self.assertTrue(check.issues(data))
        del data['frames']['4.5']
        self.assertTrue(check.issues(data))

    def test_partial_frozen_highlight(self):
        data=record()
        data['frames']['6']['SM_Star.R']['z']=0
        self.assertTrue(check.issues(data))
        data['frames']['6']['SM_Star.R']['z']=-.001
        self.assertTrue(check.issues(data))

    def test_independent_trim_evidence(self):
        self.assertEqual(len(check.TRIMS),20)
        for key,val in (('iris',.002),('idle',.001),('layers',math.inf),('weights',.05)):
            data=record()
            data['trims']['L/LookRight'][key]=val
            self.assertTrue(check.issues(data))
        del data['trims']['L/LookRight']
        self.assertFalse(check.trim_ok(data['trims']))

    def test_displacement_and_visibility(self):
        data=record()
        for time,field,value in (('6','x',0),('6','z',0),('49','x',.00006),
                ('1','gap',0),('30.5','area_ratio',None),('6','skin',math.nan),
                ('1','leak',.001),('31','visible',11),('6','blocked',.009),
                ('31','clear',450),('31','overlap',400.25)):
            row=data['frames'][time]['SM_Pupil.L']
            old=row[field]
            row[field]=value
            self.assertTrue(check.issues(data,card()),(time,field))
            row[field]=old

    def test_optional_without_boot_panel(self):
        c=card()
        self.assertEqual(c['blink_mode'],'occlusion')
        self.assertTrue({'sculpt','face_form','relief','portrait'}<=c.keys())
        meta={}
        viewer.boot_config(c,meta)
        self.assertEqual(meta,dict(gaze=sorted(gaze.LAYERS)))
        self.assertEqual(design.rebuild_card(c),c)

    def test_assembled_viewer_is_opt_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'character.glb').write_bytes(b'test')
            def render(meta):
                return viewer.render(root,root/'viewer.html',[],meta,'')
            self.assertNotIn('id="lookX"',render({}))
            for meta in ({'gaze':sorted(gaze.LAYERS)},{'gaze':sorted(gaze.LAYERS),'boots':['SM_Toe.L']}):
                view=render(meta)
                self.assertEqual(view.count('id="lookX"'),1)
                self.assertEqual(view.count('function restoreLook()'),1)
                self.assertIn('gazePanel.hidden=want||boots',view)
                self.assertIn('if(on&&returnTime!==null)seek(returnTime)',view)

    def test_existing_examples_are_opt_in(self):
        refs=Path(__file__).resolve().parents[1]/'references'
        for name in ('kohaku','itsuki'):
            old,new=[design.validate(json.loads((refs/(name+'-'+version+'.json')).read_text('utf8')))
                     for version in ('170','180')]
            self.assertEqual(design.rebuild_card(new),new)
            extra={'palm_form','gaze_form'}|({'drape_form'} if name=='kohaku' else set())
            self.assertEqual(new.keys()-old.keys(),extra)
            self.assertEqual(old,{k:v for k,v in new.items() if k not in extra})


if __name__=='__main__':unittest.main()
