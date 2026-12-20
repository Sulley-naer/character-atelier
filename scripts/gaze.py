"""Sight lines for the layered anime eye, in local head coordinates.

The iris is an editable curved patch. Move the complete ellipse under the lids
and turn its projected plane about the visual axis. The lid, white and head
are separate meshes. Positive horizontal values look to the character's left.
"""
from math import sqrt

# Each patch has the same vertex order at every anchor. Eight positive
# directional samples and two curvature corrections work in GLB as well.
DIRECTIONS={'LookLeft':(1,0),'LookRight':(-1,0),'LookUp':(0,1),'LookDown':(0,-1),
            'LookLU':(1,1),'LookLD':(1,-1),'LookRU':(-1,1),'LookRD':(-1,-1)}
KEYS=(*DIRECTIONS,'LookArcX','LookArcZ')
PARTS=('Eye','Iris','Halo','Pupil','Star','Glint','Fleck0','Fleck1','Fleck2')
LAYERS={f'SM_{k}.{s}' for k in PARTS for s in 'LR'}
# The eyes lead the hand. Keep the original 16-22 blink for comparison.
CUES=((1,0,0),(3,0,0),(4,-.25,.08),(5,-.5,.23),(6,-.9,.32),
      (9,-.9,.32),(11,-.78,.29),(12,-.5,.21),(13,-.23,.11),(14,-.05,.03),(15,0,0),
      (28,0,0),(29,.12,-.08),(30,.5,-.28),(31,.62,-.39),
      (34,.62,-.39),(37,.50,-.31),(40,.13,-.08),(42,0,0),(49,0,0))


def aim(frame):
    for (a,x,z),(b,u,v) in zip(CUES,CUES[1:]):
        if a<=frame<=b:
            t=(frame-a)/(b-a)
            return x+(u-x)*t,z+(v-z)*t
    raise ValueError('Frame outside greeting')


def weights(x,z):
    if not (-1<=x<=1 and -1<=z<=1):
        raise ValueError('Gaze outside socket')
    # Piecewise linear interpolation in eight sectors. The keys in CUES
    # cross sector boundaries and half-angle breakpoints on whole frames,
    # so the GLB has the same path between frames as the master.
    def at(i,j):
        if i and j:
            return max(0.,min(i*x,j*z))
        return max(0.,i*x+j*z-abs(z if i else x))
    def arc(t):
        return .5*min(abs(t),1.-abs(t))
    return {**{name:at(i,j) for name,(i,j) in DIRECTIONS.items()},
            'LookArcX':arc(x),'LookArcZ':arc(z)}


def controls(rig):
    """Two animated properties and four independent per-eye trims."""
    for axis,label in [('X','+ character left, - right'),('Z','+ up, - down')]:
        prop='Gaze'+axis
        for side in ('','.L','.R'):
            rig[prop+side]=0.
            rig.id_properties_ui(prop+side).update(default=0.,min=-1.,max=1.,
                description=('Eye trim ' if side else 'Paired gaze ')+label)
        for frame,x,z in CUES:
            rig[prop]=float(x if axis=='X' else z)
            rig.keyframe_insert(data_path='["'+prop+'"]',frame=frame,group='Gaze')
    for layer in rig.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    if curve.data_path in ('["GazeX"]','["GazeZ"]'):
                        for point in curve.keyframe_points:
                            point.interpolation='LINEAR'
                        curve.update()


def drive(obj,key,side):
    drv=key.driver_add('value').driver
    drv.type='SCRIPTED'
    for var,path in [('a','GazeX'),('b','GazeZ'),('c','GazeX'+side),('d','GazeZ'+side)]:
        v=drv.variables.new()
        v.type='SINGLE_PROP'
        v.name=var
        v.targets[0].id=obj.parent
        v.targets[0].data_path='["'+path+'"]'
    x='min(1,max(-1,a+c))'
    z='min(1,max(-1,b+d))'
    if key.name in DIRECTIONS:
        i,j=DIRECTIONS[key.name]
        if i and j:
            drv.expression=f'max(0,min({i}*{x},{j}*{z}))'
        else:
            main,other=(x,z) if i else (z,x)
            drv.expression=f'max(0,{i or j}*{main}-abs({other}))'
    else:
        t=x if key.name.endswith('X') else z
        drv.expression=f'.5*min(abs({t}),1-abs({t}))'
    if not drv.is_simple_expression:
        raise ValueError('Unsupported gaze driver '+key.name)


def project(card,sign,kind,centre,rx,rz,d,front,chin,lid,ink_pad):
    """Project all target grids onto the actual socket, including oblique looks."""
    import numpy as np
    spec=card['gaze_form']
    size=card['eye_scale']
    width=.111*size
    gap=.152*card['identity']['eye_gap']
    height=.438+card['sculpt']['eye_level']
    opening=.064*card['identity']['eye_open']*size
    depth=.48*card['portrait']['eye_depth']
    cx,cz=centre
    origin=gap-.006*size
    axis=height+.005
    gloss=kind in ('Star','Glint')
    span=.0305*size*spec['horizontal']
    lift=.266*opening*spec['vertical']
    def pose(h,v):
        # The highlight follows the iris partway. It stays on the same side
        # of the pupil in both eyes. Eye side only affects local coordinates.
        gain=spec['catchlight'] if gloss else 1.
        dx=sign*h*span*gain
        dz=v*lift*gain
        u=dx/(.112*size)
        w=dz/(.109*size)
        cosine=sqrt(1-u*u)
        tilt=sqrt(1-w*w)
        rows=[]
        for i in range(41):
            t=-.9998+i*1.9996/40
            tx=cx+rx*t-origin
            x=origin+dx+cosine*tx
            mid=axis+dz+tilt*(cz-axis)-u*w*tx
            half=rz*sqrt(1-t*t)*tilt
            rel=(x-gap)/width
            low,high=lid(rel,False),lid(rel,True)
            # Preserve the full visible arc. Only compress the hidden return
            # so that it runs under the rolled rim rather than through skin.
            def under(z):
                if low<=z<=high:
                    return z
                edge=high if z>high else low
                overlap=z-edge
                return edge+overlap/(1+abs(overlap)/.010)
            yr=(d+.005*(1-rel*rel))*.60*depth+ink_pad
            col=[]
            for j in range(11):
                z=under(mid+half*(j/5-1))
                col.append((sign*x,front(x,z)-yr,chin+z))
            rows.append(col)
        return np.array(rows[::sign]).transpose(1,0,2).reshape(-1,3)
    rest=pose(0,0)
    targets={k:pose(*p) for k,p in DIRECTIONS.items()}
    for t,a,b in (('X','Left','Right'),('Z','Up','Down')):
        targets['LookArc'+t]=rest+(rest-(targets['Look'+a]+targets['Look'+b])*.5)
    return rest,targets


def add(obj,side,targets):
    import numpy as np
    if 'GazeX' not in obj.parent:
        controls(obj.parent)
    for name,coords in targets.items():
        key=obj.shape_key_add(name=name,from_mix=False)
        key.data.foreach_set('co',np.asarray(coords,dtype='f').ravel())
        drive(obj,key,side)
    obj.parent.update_tag()
    obj.data.shape_keys.update_tag()
    obj.data.update()
