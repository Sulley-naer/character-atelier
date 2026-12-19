"""Orthographic measurements on construction geometry. No artistic decisions."""
import math
import statistics

EYES=('White','Eye','Iris','Pupil')
VIEWS={'temple','features'}


def check(objects,card):
    from mathutils import Vector as V
    from mathutils.bvhtree import BVHTree
    parts={o.name:o for o in objects}
    def points(o):
        return [o.matrix_world@v.co for v in o.data.vertices]
    def make_tree(group):
        xyz,faces=[],[]
        for ob in group:
            offset=len(xyz)
            faces.extend([offset+j for j in poly.vertices] for poly in ob.data.polygons)
            xyz.extend(points(ob))
        return BVHTree.FromPolygons(xyz,faces)
    hair=make_tree([o for o in objects if o.get('atelier_role')=='hair'])
    skin=make_tree([parts['SM_Face']])
    unit=card['height_cm']*.01/card['heads']
    def gap(surface,p):
        hit=surface.ray_cast(p-V((0,1,0)),V((0,1,0)),2.)[0]
        return (hit.y-p.y)/unit if hit is not None else None
    def measure(ob):
        pts=points(ob)
        d=[gap(skin,q) for q in pts]
        valid=[v for v in d if v is not None]
        covered=sum((v:=gap(hair,q)) is not None and v<=0 for q in pts)
        return dict(samples=len(pts),over_skin=len(valid),obscured=covered,
                    min_depth=round(min(valid,default=-1.),7),
                    max_depth=round(max(valid,default=-1.),7))
    layers={name:measure(parts[name]) for side in 'LR' for k in EYES
            if (name:='SM_'+k+'.'+side) in parts}
    pin=None
    if card['pin']!='none':
        crescent=parts.get('SM_Crescent')
        stud=parts.get('SM_PinPost')
        if crescent and stud:
            body=points(crescent)
            obs=[gap(hair,p) for p in body]
            sign=1 if card['pin']=='left' else -1
            near=[hair.find_nearest(q)[3]/unit for q in body]
            post=make_tree([stud])
            pin=dict(samples=len(body),obscured=sum(v is not None and v<=0 for v in obs),
                     anchor_faces=len(post.overlap(hair)),rim_faces=len(post.overlap(make_tree([crescent]))),
                     side_ok=all(sign*p.x>0 for p in body),
                     nearest=round(min(near),7),median=round(statistics.median(near),7))
    result=dict(eyes=layers,pin=pin,side=card['pin'],
                scope='Neutral mesh, front rays against hair and face. Depth in head lengths. '
                      'Attachment checks the pin post against the crescent and hair. '
                      'Excludes swinging accessories and expression deformation.')
    result['blockers']=issues(result,card['pin'])
    result['status']='fail' if result['blockers'] else 'pass'
    return result


def issues(report,side):
    if not isinstance(report,dict) or report.get('side')!=side or side not in ('none','left','right'):
        return ['缺少眼部与发饰检查']
    result=[]
    def count(x):
        return type(x) is int and x>0
    def number(x):
        return type(x) in (int,float) and math.isfinite(x)
    def valid(row,occlusion):
        return (isinstance(row,dict) and count(row.get('samples'))
                and type(row.get('obscured')) is int and 0<=row['obscured']<=occlusion*row['samples'])
    layers=report.get('eyes')
    for suffix in 'LR':
        for k in EYES:
            key='SM_'+k+'.'+suffix
            row=layers.get(key) if isinstance(layers,dict) else None
            if not (valid(row,.12 if k=='White' else .04) and row.get('over_skin')==row['samples']
                    and number(row.get('min_depth')) and number(row.get('max_depth'))
                    and 0<row['min_depth']<=row['max_depth']<.014):
                result.append('检查眼片贴合和刘海遮挡 '+key)
    pin=report.get('pin')
    if side=='none':
        if pin is not None:
            result.append('不应有月牙发饰')
    elif not (valid(pin,.045) and pin.get('side_ok') is True and count(pin.get('anchor_faces'))
              and count(pin.get('rim_faces')) and number(pin.get('nearest')) and number(pin.get('median'))
              and 0<=pin['nearest']<=.022 and pin['nearest']<=pin['median']<.046):
        result.append('检查月牙发饰的左右、固定点与刘海遮挡')
    return result
