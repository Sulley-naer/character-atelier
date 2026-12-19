"""Movable eyelid surfaces above the independently editable eye patches."""


def spacing(front,lid,close,gap,width,separation):
    """Reserve depth from the worst chord of this eye's animated socket.

    The glTF blends the sampled shapes linearly. A brow that curves towards
    the viewer needs room above the white. A deep socket needs room behind
    it. Bound both errors over the actual rows before placing the ink.
    """
    steps=(0.,7/27,20/27,1.)
    shallow=1.
    overshoot=0.
    for i in range(41):
        u=-.9998+1.9996*i/40
        x=gap+width*u
        lower,upper=lid(u,False),lid(u,True)
        seam,_=close(x,0.,lower,False)
        for j in range(11):
            z=lower+(upper-lower)*j/10
            start=(.003+.005*(1-u*u))*.60*separation
            keys=[]
            for t in steps:
                h=z+(seam-z)*t
                d=start*(1-t)+.0031*separation*t
                keys.append((h,front(x,h)-d))
            for k,((a,p),(b,q)) in enumerate(zip(keys,keys[1:])):
                for factor in (.25,.5,.75):
                    height=a+(b-a)*factor
                    depth=front(x,height)-(p+(q-p)*factor)
                    press=steps[k]**2+(steps[k+1]**2-steps[k]**2)*factor
                    ink=(.006+.005*(1-u*u))*.60*separation-.0011*separation*press
                    shallow=min(shallow,depth)
                    overshoot=max(overshoot,depth-ink)
    white=max(0.,.00052-shallow)
    return white,max(.00165,overshoot+white+.00065)


def cover(t, length, lifted, closure, depth, end, extra):
    """Return the open and shut heights and their common stand-off.

    The inner strip unrolls to span the original eye opening. Its outer
    rows remain at the socket and blend back into the skin. Both
    lids meet at the same closed point, including depth. Units are head lengths.
    """
    from math import sin, pi
    # A deeper socket needs an additional row across the opening so the
    # chord through the brow ridge cannot intersect the resting iris.
    reserve=min(1.,max(0.,(extra-.00165)/.00052))
    reach=.375+.125*reserve
    travel=max(0.,1-t/reach)
    height=lifted+t*length*(1.32-.26*reserve)
    corner=min(1.,max(0.,(end-.112)/.735))
    blend=.046+.954*corner*corner*(3-2*corner)
    margin=(.0142*depth+.00125+extra+reserve*(.0014*depth+.0004))*blend
    join=.24+.26*reserve
    back=max(0.,(t-join)/(1-join))
    roll=(.00039+.00084*end+.00077*reserve)*sin(pi*min(1.,t/reach))*blend
    # Start the tangent return early so the lower lid does not form
    # a second, ring-shaped ledge at its junction with the cheek.
    support=(margin+roll)*(1-back)**3*(1+3*back)-.00011*back*back
    return height,height+(closure-lifted)*travel,support


def seat(obj, separation):
    """Allow a slight depth change under lid pressure, never flatten the iris.

    All layers share this offset so a specular dot cannot slip through the
    pattern below. Correctives follow the curvature of the seating motion.
    """
    keys=obj.data.shape_keys.key_blocks
    base=keys['Basis'].data
    for name,t in (('Blink',1.),('SlideEarly',7/27),('SlideLate',20/27)):
        offset=.0011*separation*(1. if t==1 else t*t-t)
        for p,q in zip(base,keys[name].data):
            q.co=p.co
            q.co.y+=offset


def sync(obj):
    """Match Blender subframes to the LINEAR samples in the GLB."""
    keys=obj.data.shape_keys
    blink=keys.key_blocks['Blink']
    for f,value in ((17,7/27),(18,20/27),(20,20/27),(21,7/27)):
        blink.value=value
        blink.keyframe_insert('value',frame=f)
    blink.value=0.
    for layer in keys.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    if curve.data_path in {keys.key_blocks[k].path_from_id('value')
                                           for k in ('Blink','SlideEarly','SlideLate')}:
                        for point in curve.keyframe_points:
                            point.interpolation='LINEAR'
                        curve.update()
