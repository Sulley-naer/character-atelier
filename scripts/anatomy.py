"""Shape the clothed figure and its rest joints together in head-length units."""
from math import exp


def ramp(t):
    t = max(0, min(1, t))
    return t*t*(3-2*t)


def bell(x, centre, radius):
    return exp(-((x-centre)/radius)**2)


def section_width(vertices, edges, level):
    """Horizontal section in rest space, including rings moved by sculpting."""
    xs = []
    for i, j in edges:
        a, b = vertices[i], vertices[j]
        if a[2] > b[2]:
            a, b = b, a
        if not a[2] <= level <= b[2]:
            continue
        if a[2] == b[2]:
            xs.extend((a[0], b[0]))
        else:
            t = (level-a[2])/(b[2]-a[2])
            xs.append(a[0]+(b[0]-a[0])*t)
    if len(xs) < 2 or max(xs) <= min(xs):
        raise ValueError('Cannot measure jaw section. Check the face mesh.')
    return max(xs)-min(xs)


def form(p, c, region):
    x,y,z = p
    side = 1 if x >= 0 else -1
    f = c['physique']
    shape = c['identity']
    shoulder = shape['shoulders']
    if region == 'arm':
        # Local distance along the sleeve. Move the hand as a unit about
        # the wrist, preserving the bind points of all three phalanges.
        dx,dy,dz = abs(x)-.702,y-.005,z-5.847
        ax,ay,az = .276,-.065,-.959
        length = (ax*ax+ay*ay+az*az)**.5
        ax,ay,az = ax/length,ay/length,az/length
        d = dx*ax+dy*ay+dz*az
        hand = ramp((d-2.10)/.22)
        muscle = ((f['upper_arm']-1)*bell(d,.60,.61)
                  +(f['forearm']-1)*bell(d,1.62,.44))
        thick = (1+muscle+.07*bell(d,.51,.25)+.065*bell(d,1.52,.18))*(1-hand)+hand*f['hands']
        along = min(2.31,d)*f['reach']+max(0,d-2.31)*f['hands']
        offset = d*thick
        x = side*(.702*shoulder+dx*thick+ax*(along-offset))
        y = .005+dy*thick+ay*(along-offset)
        z = 5.847-f['shoulder_drop']+dz*thick+az*(along-offset)
        return x,y,z
    if region == 'leg':
        # Preserve the footwear and the kneecap while varying the upper
        # leg, calf and ankle spacing independently.
        a = ramp((z-2.05)/1.64)
        pivot = .343*(a*f['pelvis']+(1-a)*(1+(f['stance']-1)*(1-ramp((z-.4)/3.25))))
        q = (f['thigh']-1)*bell(z,2.99,.72)+(f['calf']-1)*bell(z,1.40,.33)
        k = 1+q+.055*bell(z,2.82,.50)-.052*bell(z,1.93,.17)
        # Leave room between the inner thighs when the pelvis is narrow.
        inner = ramp((.343-abs(x))/.25)*bell(z,3.14,.44)
        delta = (abs(x)-.343)*k
        if delta<0 and z<3.47:
            # Compress the inner thigh continuously instead of clipping many
            # vertices onto a single plane. Keep the shared centre at x=0.
            clearance = max(.0,.343*k-pivot+.02*inner)
            delta += clearance*ramp((.343-abs(x))/.343)
        waist = ramp((z-3.04)/.63)
        y = y*k-.026*bell(z,1.985,.18)+.018*bell(z,1.46,.28)
        x = side*(pivot+delta)*(1-waist)+x*f['pelvis']*waist
        y *= 1+.65*(f['pelvis']-1)*waist
        return x,y,z
    neck = ramp((z-5.89)/.16)
    chest = ramp((z-4.62)/.64)
    top = ramp((z-5.38)/.43)
    lower = ramp((z-3.62)/.86)
    scale = (1-lower)*f['pelvis']+lower*shape['waist']
    scale = scale*(1-chest)+chest*(f['ribcage']*(1-top)+top*shoulder)
    scale = scale*(1-neck)+neck*shape['neck']
    drop = ramp(abs(x)/.702)*ramp((z-5.18)/.55)
    z -= f['shoulder_drop']*drop
    y *= 1+.65*(scale-1)+.10*bell(z,5.31,.33)
    return x*scale,y,z
