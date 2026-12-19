"""Non-destructive animated shape layers for constructed characters."""
import json
from envelopes import envelopes


def channels(scene,rig,unit):
    head=[]
    arm=[]
    for i in range(1,50):
        scene.frame_set(i)
        head.append(rig.pose.bones['head'].tail.x/unit)
        arm.append(rig.pose.bones['hand.R'].tail.z/unit)
    scene.frame_set(1)
    return envelopes(49,head,arm,scene.render.fps/scene.render.fps_base)


def add(obj,name,coords,values):
    import numpy as np
    if obj.type!='MESH' or obj.data.users!=1 or any(m.type!='ARMATURE' for m in obj.modifiers):
        raise ValueError('Use a single-user bound mesh '+obj.name)
    if not obj.data.shape_keys:
        obj.shape_key_add(name='Basis',from_mix=False)
    if name in obj.data.shape_keys.key_blocks:
        raise ValueError('Existing morph '+obj.name+'/'+name)
    key=obj.shape_key_add(name=name,from_mix=False)
    key.data.foreach_set('co',np.ascontiguousarray(coords,dtype='f').ravel())
    for i,value in enumerate(values,1):
        key.value=value
        key.keyframe_insert('value',frame=i,group='Atelier')
    key.value=0.


def points(obj):
    import numpy as np
    a=np.empty(len(obj.data.vertices)*3,dtype='f')
    obj.data.vertices.foreach_get('co',a)
    return a.reshape(-1,3).astype(float)


def fit_ink(ob,basis,xyz,tree,unit):
    """Keep stroke centres on curved skin, including the path towards each key."""
    def surface(x,z):
        pos=tree.ray_cast((x,-2*unit,z),(0,1,0),4*unit)[0]
        if pos is None:
            raise ValueError('Missing facial surface under '+ob.name)
        return pos.y
    brow=ob.name.startswith('SM_Brow')
    original=basis.reshape(-1,8,3).mean(axis=1)
    # The brow plane is almost stationary under the three expressions. Bound
    # its chord error along the slide, keeping the whole arch in proportion.
    # The full evaluated face is checked separately at every exported frame.
    for scale in (1.,.90,.80,.70,.60,.50,.40,.30):
        end=basis+scale*(xyz-basis)
        for ring,start in zip(end.reshape(-1,8,3),original):
            x,y,z=ring.mean(axis=0)
            line=surface(x,z)-(.0044 if brow else .00118)*unit
            if brow:
                lo,hi=.0013*unit,.0072*unit
                for i in range(1,12):
                    t=i/12
                    px=start[0]+t*(x-start[0])
                    pz=start[2]+t*(z-start[2])
                    clearance=surface(px,pz)-(start[1]+t*(line-start[1]))
                    lo=max(lo,.0044*unit+(.0011*unit-clearance)/t)
                    hi=min(hi,.0044*unit+(.0076*unit-clearance)/t)
                if lo>hi:
                    break
                line+=.0044*unit-min(hi,max(lo,.0044*unit))
            ring[:,1]+=line-y
        else:
            xyz[:]=end
            return
    raise ValueError('Brow path leaves the facial surface '+ob.name)


def cheek_falloff(x,z,lower):
    """Fade the expression towards the actual lower rim, in head units."""
    import numpy as np
    # Reserve one strip of skin for the lid. At larger eye openings the
    # cheek can otherwise advance through the eye as a smile peaks.
    edge=np.interp(x,lower[:,0],lower[:,1])
    t=np.clip((edge-z-.016)/.056,0.,1.)
    return t*t*t*(10+t*(-15+6*t))


def expressions(scene,card,control,unit,targets):
    import numpy as np
    chin=unit*(card['heads']-1)
    lip=.16+card['sculpt']['lip_height']
    width=.078*card['identity']['mouth_width']
    gap=.152*card['identity']['eye_gap']
    lower=None
    if card.get('blink_mode')=='occlusion':
        lower=np.concatenate([points(scene.objects['SM_White.'+side])[:41,[0,2]]
                              for side in 'LR'])
        lower=(lower[lower[:,0].argsort()]-[0.,chin])/unit
    # Move the same skin neighbourhood and its overlaid ink together.
    names=['SM_Face','SM_Mouth','SM_Lip','SM_Brow.L','SM_Brow.R']
    formed='face_form' in card
    if formed:
        from mathutils.bvhtree import BVHTree
        names.append('SM_Nose')
        surfaces={}
        polys=[p.vertices[:] for p in scene.objects['SM_Face'].data.polygons]
    names.extend(o.name for o in scene.objects if o.name.startswith(('SM_Freckle','SM_Blush','SM_BeautySpot')))
    for name in names:
        obj=scene.objects[name]
        data=points(obj)
        x,y,z=(data/np.array([unit,unit,unit])).T
        z=z-chin/unit
        near=np.clip((-y-.08)/.13,0,1)
        if lower is not None and not name.startswith('SM_Brow'):
            near*=cheek_falloff(x,z,lower)
        for kind in ('Smile','Curious','Focus'):
            xyz=data.copy()
            if name.startswith('SM_Brow'):
                u=np.clip((abs(x)-gap)/.096,-1,1)
                if kind=='Curious':
                    move=(.039 if name.endswith('L') else .016)-.013*u
                elif kind=='Focus':
                    move=-.019+.027*u
                else:
                    move=.010-.006*u
                xyz[:,2]+=unit*move
                xyz[:,1]-=unit*(.003+move*.068)
            else:
                # A twice differentiable falloff across the centre of the lip.
                u=x/width
                mask=np.exp(-((z-lip-.007)/.079)**2-(u/1.42)**6)
                corner=mask*(u*u)
                middle=mask*np.exp(-(u/.72)**2)
                cheeks=np.exp(-((abs(x)-.168)/.093)**2-((z-.282)/.072)**2)
                if kind=='Smile':
                    dx=.012*u*mask
                    dz=(.017 if card['expression']=='smile' else .027)*corner-.002*middle+.010*cheeks
                    dy=-.006*cheeks-.002*corner
                elif kind=='Curious':
                    dx=-.009*u*mask
                    dz=(-.022 if card['expression']=='smile' else -.008)*corner+.002*middle-.006*u*mask
                    dy=-.006*middle
                else:
                    dx=.002*u*mask
                    dz=(-.037 if card['expression']=='smile' else -.014)*corner+.002*middle
                    dy=-.002*middle
                xyz+=unit*near[:,None]*np.stack([dx,dy,dz],axis=1)
            if formed:
                if name=='SM_Face':
                    surfaces[kind]=BVHTree.FromPolygons(xyz.tolist(),polys)
                elif name.startswith('SM_Brow') or name=='SM_Nose':
                    fit_ink(obj,data,xyz,surfaces[kind],unit)
            if np.max(abs(xyz-data))>1e-6:
                add(obj,kind,xyz,control[kind])
                targets.setdefault(kind,[]).append(name)


def secondary(scene,control,unit,targets,gain):
    import numpy as np
    skirt=scene.objects.get('SM_Skirt')
    if skirt:
        waist=points(skirt)[:,2].max()
    tail=[points(o)[:,2]/unit for o in scene.objects if o.get('atelier_flow')=='tail']
    if tail:
        start=max(a.max() for a in tail)
        span=start-min(a.min() for a in tail)
    for obj in scene.objects:
        lock=obj.get('atelier_lock')
        if obj.get('atelier_flow')=='tail' or lock in ('BackLock','Feather','Veil','FrontTress'):
            group='Lock'
        elif lock in ('SideWisp','Tendril','Sideburn','TempleFlare','FringeTip'):
            group='Wisp'
        elif skirt and (obj.get('atelier_role')=='skirt' or obj.name.startswith('SM_Orbit')):
            group='Hem'
        else:
            continue
        xyz=points(obj)
        x,y,z=(xyz/unit).T
        if group=='Hem':
            # All layers use the same function of height, including the piping.
            t=np.clip((waist/unit-z-.23)/2.35,0,1)
            amount=t*t*(3-2*t)
            shift=np.stack([.082*amount,.019*amount,.025*x*amount],axis=1)
        else:
            # The separate end pieces share the ponytail's height coordinate.
            # Restarting a bend for each mesh would split the tips.
            t=np.clip((start-z)/max(.01,span) if obj.get('atelier_flow')=='tail'
                      else (z.max()-z)/max(.01,np.ptp(z)),0,1)
            amount=np.maximum(0,(t-.27)/.73)**1.75
            scale=.244 if obj.get('atelier_flow')=='tail' else (.076 if group=='Lock' else .039)
            shift=np.stack([scale*amount,-.17*scale*amount,.03*scale*amount],axis=1)
        for sign,direction in ((1,'Left'),(-1,'Right')):
            key=group+direction
            add(obj,key,xyz+sign*unit*gain*shift,[max(0.,sign*v) for v in control[group]])
            targets.setdefault(key,[]).append(obj.name)


def build(scene,gain=1.):
    if not scene.get('atelier_surface') or scene.get('atelier_clay') or scene.get('atelier_performance'):
        raise ValueError('Use a painted, unmodified Atelier performance source')
    if (scene.frame_start,scene.frame_end)!=(1,49) or not .1<=gain<=1:
        raise ValueError('Expected 49 frames and gain 0.1 to 1')
    card=json.loads(scene['design'])
    if (not {'construction','relief','sculpt','physique','identity'}<=card.keys()
            or card.get('style')!='anime' or scene.render.fps/scene.render.fps_base!=24
            or scene.get('atelier_jacket_hidden')):
        raise ValueError('Expected a 24 fps, dressed, painted high-sculpt anime master')
    unit=card['height_cm']*.01/card['heads']
    rig=scene.objects['SM_Body'].find_armature()
    controls=channels(scene,rig,unit)
    targets={}
    expressions(scene,card,controls,unit,targets)
    secondary(scene,controls,unit,targets,gain)
    if not {'Smile','Curious','Focus','WispLeft','WispRight'}<=targets.keys():
        raise ValueError('Missing performance targets')
    scene.frame_set(1)
    scene['atelier_performance']=1
    for frame,title in ((8,'Curious'),(24,'Smile'),(40,'Focus')):
        scene.timeline_markers.new(title,frame=frame)
    return dict(targets=targets,curves=controls,gain=gain)
