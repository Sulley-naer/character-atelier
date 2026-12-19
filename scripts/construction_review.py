"""Independent surface checks for the constructed anime templates in a clay worker."""
from collections import Counter
from itertools import combinations
from math import isfinite

VIEWS={'foundation','shoulders','jacket','drape','nape','panel','sleeves','hand'}
CORE={'body':1,'front':2,'back':1,'insert':1,'sleeve':2,'cuff':2,'collar':1,'hair':4}
LOWER={'skirt','trousers'}
UPPER={'front','back','insert','edging'}


def check_pair(a,b):
    """Do not flag intentionally layered locks, trims or sewn seam returns."""
    if a==b:
        return False
    return (a in ('body','hair') or b in ('body','hair')
            or (a in LOWER and b in UPPER) or (b in LOWER and a in UPPER))


def components(count,edges):
    remaining=set(range(count))
    adj=[[] for _ in range(count)]
    for a,b in edges:
        adj[a].append(b)
        adj[b].append(a)
    result=0
    while remaining:
        result+=1
        stack=[remaining.pop()]
        while stack:
            for n in adj[stack.pop()]:
                if n in remaining:
                    stack.append(n)
                    remaining.remove(n)
    return result


def inventory(objects,card):
    counts=Counter(o['atelier_role'] for o in objects)
    missing=dict(CORE)
    missing['skirt' if card['outfit'] in ('orbit','haori') else 'trousers']=1
    if card['outfit']=='courier':
        missing.update(scarf=2,placket=1)
    else:
        missing.update(lapel=2)
    issues=[[role,'missing_piece'] for role,n in missing.items() if counts[role]<n]
    if counts['body']==1:
        body=next(o for o in objects if o['atelier_role']=='body')
        fingers={f'{name}_{joint:02}.{side}' for name in ('thumb','index','middle','ring','little')
                 for joint in (1,2,3) for side in ('L','R')}
        assigned={body.vertex_groups[g.group].name for v in body.data.vertices
                  for g in v.groups if g.weight>.05}
        if not fingers<=assigned:
            issues.append([body.name,'missing_finger_weights'])
    if counts['body']>1:
        issues.append(['body','multiple_foundations'])
    ids=set()
    thickness={}
    for o in objects:
        m=o.data
        if m.as_pointer() in ids:
            issues.append([o.name,'shared_mesh'])
        ids.add(m.as_pointer())
        if components(len(m.vertices),(edge.vertices[:] for edge in m.edges))!=1:
            issues.append([o.name,'disconnected'])
        if o['atelier_role'] in ('body','hair'):
            continue
        if o.get('atelier_layers')!=2:
            issues.append([o.name,'missing_lining'])
            continue
        # Paired vertices are adjacent on regular pattern grids. The fork
        # of the trousers has shared vertices and a separate second half.
        n=len(m.vertices)
        if o['atelier_role']=='trousers':
            pairs=((j,j+n//2) for j in range(n//2))
        else:
            if 2*o.get('atelier_rows',0)*o.get('atelier_cols',0)!=n:
                issues.append([o.name,'changed_grid'])
                continue
            pairs=((j,j+1) for j in range(0,n,2))
        lengths=[((o.matrix_world@m.vertices[i].co)-(o.matrix_world@m.vertices[j].co)).length
                 for i,j in pairs]
        if (not lengths or n%2 or not all(isfinite(r) and r>1e-6 for r in lengths)):
            issues.append([o.name,'collapsed_lining'])
        if lengths:
            thickness[o.name]=[round(1000*x,4) for x in (min(lengths),max(lengths))]
    return dict(parts=dict(counts),paired_span_mm=thickness,blockers=issues)


SEAM_LIMIT_MM=.1
ARMHOLE_SEGMENTS=36


def armhole_indices(front_cols,back_cols,start,segments,side):
    """Indices of the outer cloth vertices. Both panels share the poles."""
    if segments<4 or segments%2 or start<0 or min(front_cols,back_cols)<2 or side not in ('L','R'):
        raise ValueError('Invalid sleeve grid')
    for i in range(segments//2+1):
        row=start+i
        yield 'front',2*((row+1)*front_cols-1),2*((segments-i)%segments)
        yield 'back',2*(row*back_cols+(0 if side=='L' else back_cols-1)),2*i


def armhole_gaps(objects,coords):
    """Compare corresponding outer rim vertices after deformation, in mm."""
    parts={o.name:o for o in objects}
    seams={}
    for side in ('L','R'):
        front=parts.get('SM_Front.'+side)
        back=parts.get('SM_Back')
        sleeve=parts.get('SM_Sleeve.'+side)
        if any(o is None or o not in coords or len(o.data.vertices)!=len(coords[o])
               for o in (front,back,sleeve)):
            continue
        try:
            start=front['atelier_armhole_row']
            if back['atelier_armhole_row']!=start:
                continue
            grid=armhole_indices(front['atelier_cols'],back['atelier_cols'],start,
                                sleeve['atelier_cols'],side)
            distances=[(coords[front if tag=='front' else back][a]-coords[sleeve][b]).length*1000
                       for tag,a,b in grid]
        except (IndexError,KeyError,TypeError,ValueError):
            continue
        if distances and all(isfinite(x) for x in distances):
            seams[side]=dict(samples=len(distances),max_mm=round(max(distances),6))
    return seams


def seams_ok(record):
    return (isinstance(record,dict) and set(record)=={'L','R'} and all(
        isinstance(row,dict) and type(row.get('samples')) is int and row['samples']==ARMHOLE_SEGMENTS+2
        and type(row.get('max_mm')) in (int,float) and 0<=row['max_mm']<=SEAM_LIMIT_MM
        for row in record.values()))


def surface_sample(objects):
    """Evaluate intersections in world space. BVHs are rebuilt at every pose."""
    import bpy
    from mathutils.bvhtree import BVHTree
    deps=bpy.context.evaluated_depsgraph_get()
    checks=0
    hits=[]
    trees={}
    seams={}
    for ob in objects:
        ev=ob.evaluated_get(deps)
        mesh=ev.data
        coords=[ev.matrix_world@v.co for v in mesh.vertices]
        if ob['atelier_role'] in ('front','back','sleeve'):
            seams[ob]=coords
        faces=[p.vertices[:] for p in mesh.polygons]
        if not coords or not faces:
            hits.append([ob.name,'empty_evaluated_surface',1])
            continue
        tree=BVHTree.FromPolygons(coords,faces)
        trees[ob]=tree
        # A shared point or a shared seam edge is normal in one continuous mesh.
        overlaps=sum(1 for i,j in tree.overlap(tree) if i<j and set(faces[i]).isdisjoint(faces[j]))
        if overlaps:
            hits.append([ob.name,'self',overlaps])
    for a,b in combinations(trees,2):
        if not check_pair(a['atelier_role'],b['atelier_role']):
            continue
        checks+=1
        pairs=trees[a].overlap(trees[b])
        if pairs:
            hits.append([a.name,b.name,len(pairs)])
    return dict(meshes=len(trees),pairs=checks,hits=hits,armholes=armhole_gaps(objects,seams))


COVERAGE=.004


def crown_coverage(objects,card):
    """Measure the radial shell clearance in head lengths on the neutral base."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    parts={o.name:o for o in objects}
    face=parts.get('SM_Face')
    cap=parts.get('SM_Crown')
    if face is None or cap is None or not cap.data.polygons:
        return {}
    unit=card['height_cm']*.01/card['heads']
    chin=unit*(card['heads']-1)
    center=Vector((0,.034*unit,chin+.515*unit))
    tree=BVHTree.FromPolygons([cap.matrix_world@v.co for v in cap.data.vertices],
                             [p.vertices[:] for p in cap.data.polygons])
    margins=[]
    for v in face.data.vertices:
        point=face.matrix_world@v.co
        z=(point.z-chin)/unit
        # Exclude the forehead, hairline and exposed neckline.
        if z<.75 and not (point.y>.12*unit and z>.49):
            continue
        radial=(point-center).normalized()
        hit=tree.ray_cast(center+radial*unit,-radial,unit)
        margins.append((unit-hit[3]-(point-center).length)/unit if hit[0] is not None else -1.)
    return dict(samples=len(margins),uncovered=sum(x<COVERAGE for x in margins),
                minimum_heads=round(min(margins,default=-1.),7),required_heads=COVERAGE)


def coverage_ok(record):
    return (isinstance(record,dict) and type(record.get('samples')) is int and record['samples']>0
            and type(record.get('uncovered')) is int and record['uncovered']==0
            and record.get('required_heads')==COVERAGE
            and type(record.get('minimum_heads')) in (int,float)
            and COVERAGE<=record['minimum_heads']<1)


class Inspection:
    def __init__(self,objects,card):
        self.objects=[o for o in objects if o.get('atelier_role')]
        self.data=inventory(self.objects,card)
        self.data['coverage']=crown_coverage(objects,card)
        if not coverage_ok(self.data['coverage']):
            self.data['blockers'].append(['SM_Crown','scalp_coverage'])
        self.data['seam_limit_mm']=SEAM_LIMIT_MM
        self.data.update(status='fail' if self.data['blockers'] else 'pass',poses={},
                         scope=('Evaluated tagged meshes only. Non-adjacent self intersections, '
                                'foundation vs clothing and hair, hair vs clothing and waist overlap. '
                                'Excludes separate locks against each other, trim attachments, sewn '
                                'edges, boots and face. Sleeve gaps sample both outer armhole rims. '
                                'Spans are paired control vertices, '
                                'not a simulation, minimum clearance or artistic verdict.'))

    def check(self,pose):
        report=surface_sample(self.objects)
        self.data['poses'][pose]=report
        if not seams_ok(report['armholes']):
            self.data['status']='fail'
            self.data['blockers'].append([pose,'check_armhole_gaps'])
        if report['hits'] or not report['pairs'] or report['meshes']!=len(self.objects):
            self.data['status']='fail'
            self.data['blockers'].append([pose,'inspect_intersections'])
