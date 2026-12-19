"""A continuous two-leg pattern. Coordinates in head units, before fitting."""
from math import sin, cos, pi, exp


def trousers(straight):
    # The two inner arcs meet along one U-shaped saddle. Their outer arcs
    # continue into one waistband. No hidden sphere or overlapping leg caps.
    outside, inside = 32, 16
    count = outside+inside
    pts, faces = [], []
    def vertex(p):
        pts.append(p)
        return len(pts)-1
    def strip(bottom, top, reverse=False, closed=True):
        for i in range(len(bottom) if closed else len(bottom)-1):
            j = (i+1)%len(bottom)
            quad = (bottom[i], bottom[j], top[j], top[i])
            faces.append(quad[::-1] if reverse else quad)
    def leg(z, w, d, y):
        ring = []
        for i in range(count):
            t = (i/outside-.5)*1.36*pi if i<=outside else (.68+.64*(i-outside)/inside)*pi
            # Small changes in the outside and inside curve break the tube
            # silhouette. Preserve the clearance at the inner thigh.
            outer, front = cos(t), -sin(t)
            knee = exp(-((z-1.97)/.23)**2)
            ankle = exp(-((z-1.03)/.22)**2)
            fold = .018*cos((z-2.03)*28+outer*2.4)*knee+.015*sin(34*z+outer*2)*ankle
            outer_w = .014*exp(-((z-2.59)/.57)**2)-.014*exp(-((z-1.50)/.36)**2)
            crease = .009*max(0,front)**14
            x = .343+(w+fold+outer_w*max(0,outer))*outer
            ring.append((x,y-(d+fold+crease)*front,z))
        return ring
    widths = [.11,.14,.19,.224,.212,.201,.199,.201,.209,.213,.221,.231]
    if not straight:
        widths = [.11,.14,.18,.211,.19,.176,.18,.184,.184,.19,.205,.216]
    profile = [(z,widths[i],d,y) for i,(z,d,y) in enumerate([
        (.67,.125,.018),(.905,.151,.019),(1.058,.217,.034),(1.32,.251,.032),
        (1.58,.245,.009),(1.78,.216,-.021),(1.87,.223,-.034),(1.97,.227,-.044),
        (2.04,.224,-.039),(2.123,.218,-.019),(2.23,.235,-.011),(2.42,.249,.004)])]
    profile += [(2.66,.248,.274,.02),(2.92,.275,.302,.032),(3.145,.294,.318,.031)]
    def half(z, w, d, y, notch=0):
        return [(w*sin(pi*i/outside),y-d*cos(pi*i/outside),
                 z+notch*sin(pi*i/outside)**2) for i in range(outside+1)]
    lower = [leg(*row) for row in profile]
    saddle = half(3.49,.644,.317,.016,.015)
    for k in range(1,inside):
        t = pi*k/inside
        saddle.append((0,.016+.317*cos(t),3.49-.178*sin(t)))
    transition = []
    for (x,y,z),(a,b,h) in zip(lower[-1],saddle):
        transition.append((.43*x+.57*a+.018*max(0,(x-.343)/.30),
                           .44*y+.56*b+.014*(y-.02), .51*z+.49*h))
    lower.append(transition)
    shared = {}
    for side in (1,-1):
        def add(row, seam=None):
            indices = []
            for i,(x,y,z) in enumerate(row):
                key = (seam,i)
                if seam and (i==0 or i>=outside):
                    if key not in shared:
                        shared[key]=vertex((0,y,z))
                    indices.append(shared[key])
                else:
                    indices.append(vertex((side*x,y,z)))
            return indices
        ring = add(lower[0])
        faces.append(tuple(ring[::-1] if side==1 else ring))
        for row in lower[1:]:
            new = add(row)
            strip(ring,new,side<0)
            ring = new
        join = add(saddle,'crotch')
        strip(ring,join,side<0)
        ring = join[:outside+1]
        for z,w,d,y in [(3.64,.649,.361,.018),(3.806,.630,.377,.016),
                        (3.998,.565,.354,.008),(4.137,.517,.307,0),
                        (4.246,.473,.284,0)]:
            new = add(half(z,w,d,y),z)
            strip(ring,new,side<0,False)
            ring = new
        if side==1:
            front = ring
        else:
            faces.append(tuple(front+ring[-2:0:-1]))
    return pts, faces


def bind(p):
    x,y,z = p
    side = '.L' if x>0 else '.R'
    def ramp(d):
        t=max(0,min(1,d))
        return t*t*(3-2*t)
    if z < 2.6:
        w = ramp((z-1.71)/.54)
        return {'shin'+side:1-w,'thigh'+side:w}
    w = ramp((z-3.18-.13*y)/.81)
    # Both legs contribute at the middle of the seam.
    l = ramp((x+.105)/.21)
    return {'spine_01':w,'thigh.L':l*(1-w),'thigh.R':(1-l)*(1-w)}
