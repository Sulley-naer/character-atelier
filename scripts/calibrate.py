"""Fit an adult anime card to measured, front-facing orthographic landmarks."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from design import IDENTITY, PHYSIQUE, validate, require, check_fields
from quality import read, write

PAIR = ('shoulder', 'hip', 'knee', 'ankle', 'wrist')
NAMES = ('crown','chin','ground',*(k+s for k in PAIR for s in ('L','R')))
HIP, CHIN = 3.74, 6.25
SCALE = math.sqrt(.276**2+.065**2+.959**2)


def dimensions(c):
    total=c['heads']
    leg=(HIP+(total-7.25)*.60)/HIP
    if 'physique' in c:
        leg*=c['physique']['inseam']
    top=(total-1-HIP*leg)/(CHIN-HIP)
    return leg,top,c['height_cm']*.01/total


def project(c, centre, floor, span):
    """Rest joints projected onto the plane of a front image. Subject L is image right."""
    h=c['heads']
    leg,torso,_=dimensions(c)
    f=c['physique']
    w=c['width_scale']
    z=HIP*leg
    shoulder_z=z+(5.847-f['shoulder_drop']-HIP)*torso
    shoulder_x=.702*c['identity']['shoulders']
    arm=2.31*f['reach']/SCALE
    k=.5*(1+(f['stance']-1)*(1-(1.585/3.25)**2*(3-2*1.585/3.25)))
    joints={'shoulder':(shoulder_x,shoulder_z),'hip':(.343*f['pelvis'],z),
            'knee':(.686*k,1.985+1.605*HIP*(leg-1)/(HIP-.38)),
            'ankle':(.343*f['stance'],.341),
            'wrist':(shoulder_x+.276*arm,shoulder_z-.959*arm*h/7.25)}
    px=span/h
    points={'crown':[centre,floor-span],'chin':[centre,floor-span+px],'ground':[centre,floor]}
    for key,(x,z) in joints.items():
        for suffix,sign in (('L',1),('R',-1)):
            points[key+suffix]=[centre+sign*x*w*px,floor-z*px]
    return points


def solve(card, marks, clamp=False):
    require(card.get('style')=='anime' and 'physique' in card,
            'Use an anime card with physique, construction, relief or silhouette')
    check_fields(marks, ('schema','width','height','sha256','points'), 'landmarks')
    require(marks.get('schema')=='atelier-front-1','Unknown landmark format')
    width,height=marks.get('width'),marks.get('height')
    require(all(type(v)==int and 32<=v<=65535 for v in (width,height)),'Image dimensions')
    pts=marks.get('points')
    check_fields(pts,NAMES,'points')
    for key in NAMES:
        p=pts.get(key)
        require(isinstance(p,list) and len(p)==2 and all(
            type(v) in (int,float) and 0<=v<bound for v,bound in zip(p,(width,height))),
            'Missing or invalid landmark '+key)
    a=pts['crown'][1]
    ground=pts['ground'][1]
    span=ground-a
    centre=pts['ground'][0]
    require(span>=80,'Use a larger front image')
    def y(k):
        return (pts[k+'L'][1]+pts[k+'R'][1])/2
    def dx(k):
        return (pts[k+'L'][0]-pts[k+'R'][0])/2
    require(a<pts['chin'][1]<y('shoulder')<y('hip')<y('knee')<y('ankle')<ground
            and y('shoulder')<y('wrist')<y('knee'),'Check landmark height order')
    for k in PAIR:
        require(dx(k)>0,'Use character left (screen right) for L at '+k)
        require(abs(pts[k+'L'][1]-pts[k+'R'][1])<.04*span and
                abs((pts[k+'L'][0]+pts[k+'R'][0])/2-centre)<.04*span,
                'Require symmetric standing front pose at '+k)
    limits={}
    def bound(name,value,rng):
        low,high=rng
        result=round(max(low,min(high,value)),6)
        if value<low-1e-5 or value>high+1e-5:
            limits[name]={'estimated':round(value,6),'used':result}
        return result
    h=bound('heads',span/(pts['chin'][1]-a),(6.8,8.0))
    px=span/h
    w=card['width_scale']
    c={**card,'heads':h,'identity':dict(card['identity']),'physique':dict(card['physique'])}
    def fit(key,value):
        c['physique'][key]=bound(key,value,PHYSIQUE[key])
    c['identity']['shoulders']=bound('shoulders',dx('shoulder')/(.702*w*px),IDENTITY['shoulders'])
    fit('pelvis',dx('hip')/(.343*w*px))
    fit('stance',dx('ankle')/(.343*w*px))
    fit('inseam',(ground-y('hip'))/px/(HIP+(h-7.25)*.60))
    leg,top,_=dimensions(c)
    fit('shoulder_drop',5.847-HIP-((ground-y('shoulder'))/px-HIP*leg)/top)
    ux,uy=.276*w*2.31/SCALE,.959*h/7.25*2.31/SCALE
    fit('reach',((dx('wrist')-dx('shoulder'))*ux+(y('wrist')-y('shoulder'))*uy)/px/(ux*ux+uy*uy))
    require(not limits or clamp,'Outside card limits, inspect markers first. '+str(limits))
    pred=project(c,centre,ground,span)
    errors={k:round(math.dist(pts[k],v),4) for k,v in pred.items()}
    worst=max(errors.values())
    report=dict(schema='atelier-fit-1',width=width,height=height,
                span_px=span,heads=h,height_cm=c['height_cm'],width_scale=w,clamped=limits,
                target=pts,projected=pred,error_px=errors,worst_px=worst,
                max_percent_of_height=round(100*worst/span,4),
                check_pose=bool(limits or worst>.012*span),
                assumptions=['Orthographic standing pose, crown without hair, left and right of character',
                             'Height, width scale and unobserved depth follow the input card',
                             'Knees and ankle height are checks, not independent parameters'])
    return c,report


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('card',type=Path)
    p.add_argument('front',type=Path)
    p.add_argument('markers',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--allow-clamp',action='store_true',help='Report a bounded candidate for out-of-range measurements')
    args=p.parse_args(argv)
    image=args.front
    require(image.suffix.lower() in ('.png','.jpg','.jpeg') and 0<image.stat().st_size<=32*1024**2,
            'Use a local PNG or JPEG up to 32 MiB')
    data=image.read_bytes()
    require(data.startswith((b'\x89PNG\r\n\x1a\n',b'\xff\xd8\xff')),'Invalid image type')
    digest=hashlib.sha256(data).hexdigest()
    marks=read(args.markers)
    require(isinstance(marks,dict) and marks.get('sha256')==digest,'Reference mismatch')
    if data.startswith(b'\x89PNG'):
        require([int.from_bytes(data[i:i+4],'big') for i in (16,20)]==
                [marks.get('width'),marks.get('height')],'Wrong PNG dimensions')
    raw=read(args.card)
    card=validate(raw,args.card.resolve().parent)
    fitted,report=solve(card,marks,args.allow_clamp)
    report.update(reference_sha256=digest,card_sha256=hashlib.sha256(args.card.read_bytes()).hexdigest())
    target=args.out.resolve()
    require(not target.is_relative_to(Path(__file__).resolve().parents[1]),'Keep output outside the skill')
    target.mkdir(parents=True,exist_ok=False)
    # Preserve unclaimed roles for sampling. Normalisation fills unused defaults.
    fitted['palette']=raw.get('palette',{})
    validate(fitted)
    write(target/'fitted.json',fitted)
    write(target/'fit-report.json',report)
    print('Review required' if report['check_pose'] else 'Candidate',target,
          'max error',report['worst_px'],'px',flush=True)


if __name__=='__main__':
    main()
