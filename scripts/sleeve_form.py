"""Cut and animate a two-layer set-in sleeve. All dimensions are in head lengths."""
from math import sin,cos,pi
from weave import bump,ease,arm_point,TAU
from figure import mapped

ROWS=80
START=.755
END=2.045
CUFF=(.159,.146)
LINING=.010


def pleat(x):
    return bump(x)-.49*bump((x+1.61)/1.22)-.29*bump((x-1.39)/1.06)


def station(j):
    return START+(END-START)*(j-14)/(ROWS-15)


def fabric(d,a,s,r,h,cut):
    """Ease at the triceps, diagonal creases and unequal gathers under a fixed band."""
    u,v=-cos(a),sin(a)
    behind=ease((v+.35)/1.16)
    cap=cut['cap']
    elbow=cut['elbow']
    gather=cut['gather']
    fullness=cut['fullness']
    deltoid=bump((d-.34)/.35)*(.56+.44*u)
    pad=cap*(.022*deltoid+.011*behind*bump((d-.56)/.32))
    pull=.013*pleat((d-.616-.24*v+.125*u-.019*s)/.078)*bump((u+.60)/.52)
    pull+=.010*pleat((d-.515+.187*u-.039*v)/.067)*bump((v+.73)/.42)
    # The elbow point needs more length on the outside of the bend. On
    # the opposite side compression terminates in two off-axis fold fans.
    point=bump((d-1.186)/.232)
    pad+=.019*elbow*point*(.61-.39*u)
    fold=pleat((d-1.096+.106*u-.114*v-.022*s)/.051)*(.51+.49*u)
    fold+=.82*pleat((d-1.35-.119*u+.141*v)/.049)*(.52-.48*v)
    fold+=.59*pleat((d-1.55+.164*v-.085*u)/.077)*(.52+.48*v)
    spread=ease((d-1.34)/.485)*ease((END-d)/.217)
    # Gather lengths and directions follow a biased seam instead of a
    # repeated sine around the wrist. Let the low side billow and drop.
    ripples=0.
    for centre,k,length,bias,width in ((.34,1.,.265,-1.26,.201),
            (1.33,.68,.159,.93,.16),(2.39,.96,.23,.66,.19),
            (3.04,.59,.14,-1.92,.16),(3.94,.88,.29,1.31,.201),
            (4.70,1.16,.212,-1.34,.202),(5.51,.90,.172,.57,.157)):
        delta=a-centre-bias*(END-d)-.106*s
        ripples+=k*pleat(2*sin(delta*.5)/width)*bump((d-1.998)/length)
    tuck=ease((END-d)/.081)
    volume=.033*fullness*spread*(.83-.27*u+.11*v)
    volume+=.022*gather*ripples*tuck
    volume+=.014*gather*pleat((d-1.904-.066*u+.036*v*s)/.055)*(.57-.43*u)*tuck
    extra=pad+cap*pull+.016*elbow*fold+volume
    # Clip the old overshoot at the joining line. Keep the last row
    # exactly on the inside of the cuff even with a loose oversleeve.
    blend=ease((d-1.933)/.112)
    return tuple((base+extra)*(1-blend)+(radius-LINING)*blend
                 for base,radius in zip((r,h),CUFF))


def crown(point,a,f,s,card):
    from mathutils import Vector
    strength=card['sleeve_form']['cap']
    high=ease((-cos(a)+.48)/1.39)
    lift=.024*high+.008*pleat((sin(a)-.28)/.26)*high
    front=.016*sin(a)*(.24+.76*high)
    unit=card['height_cm']*.01/card['heads']
    return point+Vector((s*.015*high,front,lift))*(strength*unit*sin(pi*f))


def flex(sleeve,card,s,side):
    """An editable corrective for the right-arm greeting, sampled from the actual pose."""
    if side!='.R':
        return
    import bpy
    scene=bpy.context.scene
    rig=sleeve.find_armature()
    cols=sleeve['atelier_cols']
    spec=card['sleeve_form']
    # Wide, short arms leave less space for cloth on the inside of a deep
    # bend. Slide the ease outwards instead of thinning the lining.
    shape=card['physique']
    girth=card['width_scale']*(shape['upper_arm']+shape['forearm'])/(2*shape['reach'])
    crowd=ease((girth-1.16)/.24)
    sleeve.shape_key_add(name='Basis',from_mix=False)
    key=sleeve.shape_key_add(name='SleeveFlex',from_mix=False)
    for row in range(15,ROWS):
        d=station(row)
        if not .71<d<1.72:
            continue
        extent=ease((d-.71)/.22)*ease((1.72-d)/.23)
        for i in range(cols):
            a=TAU*i/cols
            u,v=-cos(a),sin(a)
            # Favour the outside so the forearm does not pinch through
            # the upper sleeve. Both skins participate in the corrective.
            tension=spec['elbow']*extent
            outer=bump((d-1.211)/.248)
            widen=(.087*u-.053-.024*crowd)*outer
            compress=.012*pleat((d-1.065-.095*v)/.053)
            compress+=.014*pleat((d-1.342+.084*v)/.063)
            compression=compress*ease((u+.51)/1.43)*(1-.46*crowd)
            for layer in range(2):
                x=widen*(1-.06*layer)+compression*u
                y=v*(.009*outer+compression)
                origin=mapped(arm_point(s,d,0,0),card,region='arm')
                offset=mapped(arm_point(s,d,x,y),card,region='arm')-origin
                key.data[(row*cols+i)*2+layer].co+=offset*tension
    before=scene.frame_current
    try:
        for frame in range(1,50):
            scene.frame_set(frame)
            angle=rig.pose.bones['forearm'+side].rotation_quaternion.normalized().angle
            key.value=min(1.,(1-cos(angle*.5))/(1-cos(109*pi/360)))
            key.keyframe_insert('value',frame=frame)
    finally:
        scene.frame_set(before)
    sleeve.data.shape_keys.animation_data.action.name=card['name']+'_SleeveFlex'
