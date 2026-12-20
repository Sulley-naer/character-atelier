"""Dress an independent, lined skirt or a pair of articulated trouser legs."""
from math import pi,cos,sin
from weave import ease,bump

# A full fold need not begin at the belt. The long side pleats start
# higher than the shallow intervening tucks. Angles are from centre front.
PANELS=(
    (-.12,.115,.26,.64,-.079),(.38,.151,.14,1.05,.094),(.86,.101,.32,.89,.117),
    (1.29,.163,.11,1.21,-.106),(1.79,.134,.27,.76,-.167),
    (2.27,.165,.12,1.08,.068),(2.84,.118,.26,.86,-.135),
    (3.26,.183,.095,1.24,.055),(3.88,.111,.31,.74,.148),
    (4.29,.168,.105,1.15,.066),(4.89,.142,.19,1.01,-.104),
    (5.32,.104,.33,.66,-.071),(5.69,.157,.145,1.09,.035))
COLS=260
BANDS=(.891,.968)
BINDINGS=tuple((v,.012+lift) for v,lift in
               ((0.,0.),(.004,.002),(.012,.003),(.019,.002),(.022,0.)))
KASANE=((.729,.013),(.744,.015),(.778,.016),(.81,.014),(.832,.013),(.837,.012))
BRAID=((.818,.029),(.825,.031),(.833,.029))
SKIRT_ROWS=tuple(sorted({i/32 for i in range(33)} |
                         {round(t+v,4) for t in BANDS for v,_ in BINDINGS} |
                         {t for t,_ in KASANE+BRAID}))
LINING=(.71,.756,.803,.865,.916,.957,.99,1.016,1.035,1.049,1.054)
LEG_ROWS=81
LEG_COLS=48
# The second leg starts after a complete first fork and seven half-waist
# rows. The inner shell shares its centre seam only within that layer.
LEG=LEG_ROWS*LEG_COLS
NEXT_LEG=LEG+48+48+7*33
INSIDE=2*NEXT_LEG-17-7*2


def drape(a,t,spec,folds,gather=None):
    drift=spec['bias']*(.178*t*t+.048*t*sin(2*a+.64))
    cross=.034*sin(3*a+.61)*t+.058*sin(2*a-1.03)*t*t
    pleats=0.
    scallop=0.
    for centre,width,start,volume,lateral in PANELS:
        opening=ease((t-start/spec['release'])/(.53+.085*volume))
        travel=lateral*t*(1.72-.72*t)+drift+cross
        delta=a-centre-travel
        # atan2-free signed distance on the circle, also across the back seam.
        radius=width*(.77+.23*ease(t/.76))
        d=2*sin(.5*delta)
        ridge=bump(d/radius)
        fall=bump(2*sin(.5*(delta+width*1.12))/(radius*.61))
        sink=bump(2*sin(.5*(delta-width*1.51))/(radius*.88))
        pleats+=opening*volume*(ridge-.54*fall-.28*sink)
        scallop+=opening*volume*(.045*ridge-.021*sink)
    release=ease((t-.085)/.54)
    roll=release*(.021*cos(4*a-1.37*t+.2)+.014*sin(7*a+.85*t))
    slack=.008*sin(6*a+.47)*bump((t-.23)/.12)
    cloth=spec['swell']*(.104*pleats*(.78+.22*t)+roll)+slack
    # Keep a smooth envelope at the hip and resolve the free fold lower down.
    amount=folds*cloth
    depth=max(-(.014+.061*release),amount)
    drop=spec['drop']*(scallop+.049*sin(3*a-.65)*release+.023*sin(5*a+1.41*t)*t)
    if gather:
        # Model the lining, trims and adjacent rings from one continuous
        # height field. The free hem rises most on the selected side.
        pull=gather['pull']
        pinch=0.
        tension=0.
        for side in (-1,1):
            strength=.59+.38*side*pull
            u=side*a
            zone=bump(2*sin(.5*(u-1.14))/.687)
            pinch+=strength*zone
            middle=.48+.225*sin(u-.98)+.035*side*pull
            q=(t-middle)/.073
            tension+=strength*zone*(bump(q)-.62*bump((q-.99)/.85)+.46*bump((q-2.08)/1.1))
        length=ease((t-.244)/.69)
        depth+=.034*gather['fan']*tension*ease((t-.255)/.20)
        drop+=.123*pinch*length+.023*gather['scallop']*length*(sin(5*a+.16)+.38*sin(9*a-.42))
    return depth,drop


def embroidered_arc(index,point,unit):
    """Follow an individual scallop with a transported frame and continuous weights."""
    from mathutils import Vector
    from couture import grid
    from weave import influences
    route=[]
    samples=80
    for j in range(samples+1):
        a=2*pi*(index+j/samples)/13
        p,w=point(a,.788+.083*sin(pi*j/samples),.023)
        route.append((p,influences(w)))
    weights=[]
    rings=[]
    normal=Vector((0,0,1))
    for j,(p,w) in enumerate(route):
        tangent=(route[min(samples,j+1)][0]-route[max(j-1,0)][0]).normalized()
        normal=(normal-normal.dot(tangent)*tangent).normalized()
        radial=tangent.cross(normal)
        rings.append([p+(.0048*unit)*(normal*cos(k*pi/3)+radial*sin(k*pi/3)) for k in range(6)])
        weights.extend([w]*6)
    sequence=iter(weights)
    obj=grid('Orbit',rings,'gold',lambda _:next(sequence))
    obj['atelier_fitted']=True


def press(z,u,v,s,spec):
    """A pressed front line, oblique tension at the knee and a broken boot stack."""
    def crease(x):
        return bump(x)-.44*bump((x+1.49)/1.15)-.36*bump((x-1.52)/1.2)
    front=max(0.,-v)
    back=max(0.,v)
    outer=ease((u+.76)/1.35)
    lower=ease((z-.89)/.29)*ease((1.956-z)/.41)
    shin=spec['calf']*lower*(.018+.007*outer)
    knee=bump((z-1.984)/.257)
    bend=.012*knee+.018*crease((z-1.858+.161*u-.046*v+.036*s)/.050)*(.48+.52*back)
    bend+=.020*crease((z-2.071-.133*u-.077*v-.016*s)/.055)*(.50+.50*back)
    bend+=.018*crease((z-2.258+.177*u+.022*s)/.060)*outer
    bend+=.016*crease((z-1.656-.155*u+.056*v)/.075)*(.53+.47*outer)
    # Drape one boot break to the outside, the other across the shin.
    end=.024*crease((z-1.078-.097*u-.051*v*s+.028*s)/.056)*(.59+.41*outer)
    end+=.024*crease((z-1.236+.135*u+.043*v-.014*s)/.059)*(.51+.49*front)
    end+=.018*crease((z-1.367+.082*u-.083*v)/.069)*outer
    end+=.013*crease((z-1.015+.061*u-.035*v)/.049)*back
    radius=shin+spec['knee']*bend*(1-.69*front**3)+spec['stack']*end
    radius+=.016*spec['crease']*bump((u-.99)/.035)*ease((z-.89)/.245)*ease((3.15-z)/.27)
    line=spec['crease']*(.016*front**63+.010*back**44)
    line*=ease((z-1.052)/.28)*ease((3.093-z)/.48)*(1-.73*knee)
    return max(-.012,radius*(.44+.56*outer)),line


def flex(ob,card,starts):
    """Drive each editable knee from the positive flexion of its own FK shin."""
    from mathutils import Vector
    import bpy
    from figure import mapped
    from couture import SIDES
    rig=ob.find_armature()
    spec=card['lower_form']
    ob.shape_key_add(name='Basis',from_mix=False)
    for s,side in SIDES:
        key=ob.shape_key_add(name='KneeFlex'+side,from_mix=False)
        for j in range(LEG_ROWS):
            z=.788+2.412*j/(LEG_ROWS-1)
            if not 1.49<z<2.49:
                continue
            strength=bump((z-1.985)/.226)*ease((.49-abs(z-1.985))/.14)
            origin=mapped((s*.343,0,z),card,region='leg')
            for i in range(LEG_COLS):
                a=pi*((i/32-.5)*1.36 if i<=32 else .68+(i-32)*.04)
                u,v=cos(a),sin(a)
                # The outer arc takes most of the extra length. Leave clear
                # space at the inner bend for the shin to approach the thigh.
                dx=.012*u*strength
                dy=(.043*v-.036)*strength
                fold=.007*spec['knee']*(bump((z-1.926+.072*u)/.054)
                                        +.84*bump((z-2.079-.073*u)/.058))
                dy+=fold*max(0,v)**2
                for inside in (False,True):
                    k=.96 if inside else 1.
                    offset=mapped((s*(.343+k*dx),dy*k,z),card,region='leg')-origin
                    index=starts[side,inside]+j*LEG_COLS+i
                    key.data[index].co+=offset
        # Use simple arithmetic supported with auto-execution disabled. The
        # projected quaternion vector ignores lateral roll and hip rotation.
        driver=key.driver_add('value').driver
        driver.type='SCRIPTED'
        bone=rig.pose.bones['shin'+side]
        axis=bone.bone.matrix_local.to_quaternion().inverted()@Vector((1,0,0))
        for idx,name in enumerate('wxyz'):
            var=driver.variables.new()
            var.name=name
            var.type='SINGLE_PROP'
            var.targets[0].id=rig
            var.targets[0].data_path=bone.path_from_id('rotation_quaternion')+'['+str(idx)+']'
        projection='+'.join(f'({coef:.10f}*{name})' for name,coef in zip('xyz',axis))
        q=f'max(0,({projection})*(1 if w>=0 else -1))'
        driver.expression=f'min(1,{q}*{q}/{sin(39*pi/180)**2:.11f})'
        if not driver.is_simple_expression:
            raise ValueError('Unexpected knee driver expression '+driver.expression)
    bpy.context.view_layer.update()
