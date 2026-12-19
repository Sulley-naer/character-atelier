"""Time curves for the Atelier greeting. No Blender dependency."""
from math import isfinite,pi,tanh


def ease(x):
    t=min(1.,max(0.,x))
    return t*t*(3-2*t)


def pulse(frame,start,peak,end):
    if not start<peak<end:
        raise ValueError('Expected increasing times')
    return ease((frame-start)/(peak-start))*ease((end-frame)/(end-peak))


def follow(samples,fps,frequency,damping,limit,gain):
    """Relative lag of a mass on a moving support, with a smooth loop closure."""
    if (len(samples)<8 or not all(isfinite(x) for x in samples)
            or not all(isfinite(x) and x>0 for x in (fps,frequency,damping,limit,gain))
            or frequency>fps/3 or damping>2):
        raise ValueError('Invalid motion data')
    speed=offset=previous=0.
    w=2*pi*frequency
    dt=1/(fps*12)
    result=[0.]
    for index,(a,b) in enumerate(zip(samples,samples[1:]),1):
        velocity=(b-a)*fps
        acceleration=(velocity-previous)*fps
        previous=velocity
        for _ in range(12):
            speed+=dt*(-w*w*offset-2*w*damping*speed-gain*acceleration)
            offset+=dt*speed
        fade=ease(index/4)*ease((len(samples)-1-index)/7)
        result.append(limit*tanh(offset/limit)*fade)
    return result


def envelopes(frames,head,hand,fps):
    if len(head)!=frames or len(hand)!=frames or frames!=49:
        raise ValueError('Use the complete 49-frame greeting')
    return {
        'Smile':[pulse(i,10,24,39) for i in range(1,50)],
        'Curious':[pulse(i,1,8,16) for i in range(1,50)],
        'Focus':[pulse(i,32,40,49) for i in range(1,50)],
        'Lock':follow(head,fps,1.8,.45,1.,48.),
        'Wisp':follow(head,fps,2.5,.55,1.,68.),
        'Hem':follow(hand,fps,1.65,.56,1.,1.8),
    }
