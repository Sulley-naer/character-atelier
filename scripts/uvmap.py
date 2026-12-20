"""Per-piece UV charts for Atelier's constructed meshes, in a disposable Blender worker."""
import hashlib
from math import pi
import numpy as np
from mathutils import geometry

LAYER='AtelierUV'


def array(items, key, width, dtype=np.float32):
    data=np.empty(len(items)*width,dtype=dtype)
    items.foreach_get(key,data)
    return data.reshape(-1,width)


def cross(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]


def hits(triangles, limit=32):
    """Positive-area triangle overlaps only. Ignore shared borders including UV seams."""
    triangles=np.asarray(triangles,dtype=float)
    # A 3D BVH intersection can discard all coplanar pairs. Bin the exact
    # 2D bounding boxes instead, testing each candidate in its first shared cell.
    n=len(triangles)
    if n<2:return []
    low,high=triangles.min(1),triangles.max(1)
    size=max(4,min(192,int(np.sqrt(n)*.70)))
    lo=np.clip((low*size).astype(np.int32),0,size-1)
    hi=np.clip((high*size).astype(np.int32),0,size-1)
    width,height=(hi-lo+1).T
    spans=width*height
    if spans.sum()>3000000:raise ValueError('UV intersection workload exceeded')
    ids=np.repeat(np.arange(n,dtype=np.int32),spans)
    rank=np.arange(len(ids),dtype=np.int32)-np.repeat(spans.cumsum(dtype=np.int32)-spans,spans)
    cells=(lo[ids,0]+rank%width[ids])+size*(lo[ids,1]+rank//width[ids])
    order=cells.argsort()
    ids=ids[order]
    bins=np.bincount(cells)
    # Sorted triangle pairs inside each occupied cell.
    right=np.repeat(bins.cumsum(),bins)-np.arange(len(ids))-1
    if right.sum()>6000000:raise ValueError('Excessive UV pile-up')
    x=np.repeat(np.arange(len(ids),dtype=np.int32),right)
    y=x+1+np.arange(len(x),dtype=np.int32)-np.repeat(right.cumsum(dtype=np.int32)-right,right)
    i,j=ids[x],ids[y]
    start=np.maximum(lo[i],lo[j])
    keep=(start[:,0]+size*start[:,1]==cells[order[x]])
    keep&=(np.minimum(high[i],high[j])>np.maximum(low[i],low[j])).all(1)
    pairs=np.stack((i[keep],j[keep]),axis=1)
    def separated(a,b):
        # A triangle edge is a separating axis when every vertex of the
        # other triangle is on or outside the boundary.
        edge=np.roll(a,-1,axis=1)-a
        sign=np.sign(cross(edge[:,0],edge[:,1]))
        test=cross(edge[:,:,None,:],b[:,None,:,:]-a[:,:,None,:])*sign[:,None,None]
        return (test.max(2)<=1e-14).any(1)
    found=[]
    for i in range(0,len(pairs),32768):
        subset=pairs[i:i+32768]
        a,b=triangles[subset[:,0]],triangles[subset[:,1]]
        mask=~(separated(a,b)|separated(b,a))
        if mask.any():
            found.extend(subset[mask].tolist())
            if len(found)>=limit:
                break
    return found[:limit]


def uv_metrics(mesh,uv,xyz):
    if not np.isfinite(uv).all() or uv.min()<0 or uv.max()>1:
        raise ValueError('UV outside 0..1 in '+mesh.name)
    lt=mesh.loop_triangles
    loops=array(lt,'loops',3,np.int32)
    triangles=uv[loops].astype(float)
    a=triangles[:,1]-triangles[:,0]
    b=triangles[:,2]-triangles[:,0]
    areas=cross(a,b)
    if (np.abs(areas)<1e-15).any():
        raise ValueError('Collapsed UV triangles in '+mesh.name)
    collisions=hits(triangles)
    if collisions:
        idx=np.array(collisions[0])
        raise ValueError(f'Overlapping UV in {mesh.name} triangles {idx} {triangles[idx]}')
    # Singular value ratio measures directional distortion independent of scale.
    corners=xyz[array(lt,'vertices',3,np.int32)].astype(float)
    x,y=corners[:,1]-corners[:,0],corners[:,2]-corners[:,0]
    t=x*b[:,1,None]-y*a[:,1,None]
    u=y*a[:,0,None]-x*b[:,0,None]
    t2,u2,tu=[(e*f).sum(1) for e,f in ((t,t),(u,u),(t,u))]
    hi=.5*(t2+u2+np.sqrt((t2-u2)**2+4*tu*tu))
    weight=np.linalg.norm(np.cross(x,y),axis=1)
    ratio=hi/np.maximum(1e-22,np.abs(areas)*weight)
    order=ratio.argsort()
    cumulative=weight[order].cumsum()
    def percentile(q):
        return round(float(ratio[order[np.searchsorted(cumulative,q*cumulative[-1])]]),3)
    return dict(triangles=len(lt),coverage=round(float(abs(areas).sum())*.5,6),
                stretch_median=percentile(.50),stretch_p95=percentile(.95),
                overlap_pairs=0,collapsed=0,sha256=hashlib.sha256(uv.astype('<f4').tobytes()).hexdigest())


def fraction(x):
    total=x.sum()
    if not total>1e-9:
        raise ValueError('Empty UV interval')
    return np.r_[0.,np.cumsum(x/total)]


def sweep(obj,xyz,ids,*,fit_face=False):
    """Map regularly swept grids in row order, then detach caps and selvedges."""
    mesh=obj.data
    shell=bool(obj.get('atelier_rows'))
    count=2 if shell else 1
    cols=obj.get('atelier_cols') if shell else max(mesh.polygons[0].vertices)-min(mesh.polygons[0].vertices)-1
    rows=obj.get('atelier_rows') if shell else len(xyz)//max(1,cols)
    if not cols or rows<2 or count*rows*cols!=len(xyz):
        raise ValueError('Unrecognized grid: '+obj.name)
    split_sole=obj.get('atelier_boot')=='sole' and len(mesh.polygons)==(rows-1)*cols+4
    wrapped=split_sole or len(mesh.polygons)==(2*rows*cols if shell else (rows-1)*cols+2)
    cells=cols-int(not wrapped)
    expected=(2*(rows*cols-1) if shell else (rows-1)*cells)
    if not wrapped and len(mesh.polygons)!=expected:
        raise ValueError('Grid topology changed: '+obj.name)
    xyz=xyz.reshape(rows,cols,count,3).astype(float)
    # The cut lies on the back of the head and skirt and under the arm.
    seam=0
    if wrapped:
        if obj.get('atelier_role') in ('skirt','band') or obj.name=='SM_Face':
            seam=int(xyz[:,:,0,1].mean(0).argmax())
        elif obj.get('atelier_role') in ('cuff','sleeve'):
            seam=int(np.abs(xyz[:,:,0,0]).mean(0).argmin())
    grid=np.roll(xyz,-seam,axis=1)
    if wrapped:
        grid=np.concatenate([grid,grid[:,:1]],axis=1)
    lengths=np.linalg.norm(np.diff(grid,axis=1),axis=-1).mean(2)
    heights=np.linalg.norm(np.diff(grid,axis=0),axis=-1).mean((1,2))
    v=fraction(heights)
    if obj.name=='SM_Face':
        v=fraction(abs(np.diff(xyz[:,:,0,2].mean(1))))
    # A common longitudinal coordinate lets artists paint across each lock.
    # Use true arc lengths along the seams and the torso and hem widths.
    u=fraction(lengths.mean(0))
    main=2*(rows-1)*cells if shell else (rows-1)*cells
    uv=np.empty((len(ids),2),dtype='f')
    layer=ids%count
    i=ids//count//cols
    j=(ids//count%cols-seam)%cols
    if wrapped:
        end=4*(main+2*cells) if shell else 4*main
        j4=j[:end].reshape(-1,4)
        edge=(j4.max(1)-j4.min(1))>1
        j4[edge]=np.where(j4[edge]==0,cols,j4[edge])
    width=float(np.median(lengths.sum(1)))
    height=float(heights.sum())
    aspect=width/height
    if shell:
        # Arrange tall cuts side-by-side, wide cuts vertically. Keep the exterior
        # first in each pair and reserve a separate allowance for the returns.
        vertical=aspect<1
        capacity=(.463,.914) if vertical else (.96,.435)
        du=min(capacity[0],capacity[1]*aspect)
        dv=min(capacity[1],capacity[0]/aspect)
        left=.016 if vertical else .02
        base=.074 if vertical else .536
        offset=(.49*layer if vertical else 0)
        uv[:,0]=left+offset+du*u[j]
        uv[:,1]=base+dv*v[i]-(0 if vertical else .46*layer)
        obj['atelier_chart']=[left,base,du,dv]
        # Set selvedge width from its mean thickness. Space each strip on its own.
        thick=np.linalg.norm(grid[:,:,0,:]-grid[:,:,1,:],axis=-1)
        start=4*main
        if obj.get('atelier_boot')=='stitch':
            # The short boot's piping is much thicker relative to its length
            # than the tall boot's. Place all four returns beside the strips
            # at the same texel density instead of squeezing the long edges.
            scale=min(.91/height,.43/(width+3*thick.max()))
            du,dv=width*scale,height*scale
            uv[:,0]=.016+.49*layer+du*u[j]
            uv[:,1]=.04+dv*v[i]
            obj['atelier_chart']=[.016,.04,du,dv]
            for k in range(4):
                stop=start+4*(cells if k<2 else rows-1)
                idx=slice(start,stop)
                l=layer[idx]
                side=k%2
                x=.032+.49*side+du
                if k<2:
                    uv[idx,0]=x+l*thick[-1 if k else 0].mean()*scale
                    uv[idx,1]=.04+du*u[j[idx]]
                else:
                    uv[idx,0]=x+.016+(1+l)*thick.max()*scale
                    uv[idx,1]=.04+dv*v[i[idx]]
                start=stop
            if uv.max()>=1:
                raise ValueError('Boot piping return outside chart')
            return uv,'cut-and-sewn',6
        for k in range(2 if wrapped else 4):
            stop=start+4*(cells if k<2 else rows-1)
            idx=slice(start,stop)
            t=u[j[idx]] if k<2 else v[i[idx]]
            delta=(thick[0 if k==0 else -1].mean() if k<2 else thick[:,0 if k==2 else -1].mean())
            uv[idx,0]=.02+t*(du if k<2 else dv)
            uv[idx,1]=.007+k*.016+layer[idx]*max(.0005,min(.009,delta*du/width))
            start=stop
        return uv,'cut-and-sewn',4 if wrapped else 6
    if not wrapped and obj.name.startswith(('SM_UpperRim.','SM_LowerRim.')):
        # The taper at both corners is part of the shape. Project it to the
        # chart instead of stretching a rectangular strip over the ends.
        flat=xyz[:,:,0,:].reshape(-1,3)[:,(0,2)]
        extents=np.ptp(flat,axis=0)
        factor=.97/extents.max()
        uv[:]=.015+factor*(flat[ids]-flat.min(0))
        obj['atelier_chart']=[.015,.015,*(extents*factor)]
        return uv,'eye-patch',1
    if not wrapped:
        # Keep separate, nearly closed eye layers editable even where clipped.
        du,dv=min(.97,.97*aspect),min(.97,.97/aspect)
        uv[:,0]=.015+du*j/(cols-1)
        uv[:,1]=.015+dv*i/(rows-1)
        obj['atelier_chart']=[.015,.015,du,dv]
        return uv,'eye-patch',1
    # In long locks, use the average circumference of a lock at its fullest.
    # Leave the gradient aligned along the guide even when tips spread apart.
    full=float(np.max(lengths.sum(1)))
    if obj.name=='SM_Face':
        # Preserve the horizontal angle to register the cheek and lip shading.
        u=np.linspace(0,1,cols+1)
        taper=1.
        du,dv=.96,.49
        if fit_face:
            # Approximate conformal latitude. A lower bound on local girth
            # keeps the forehead from consuming all the painting resolution.
            girth=lengths.sum(1)
            strips=heights/np.maximum(.36*full,.5*(girth[1:]+girth[:-1]))
            if not np.isfinite(strips).all() or not (strips>0).all():
                raise ValueError('Cannot map the face rings')
            dv=min(.885,.96*strips.sum())
            du=dv/strips.sum()
            obj['atelier_face_z']=v.tolist()
            v=fraction(strips)
            obj['atelier_face_v']=v.tolist()
    else:
        du,dv=min(.96,.89*full/height),min(.89,.96*height/full)
        taper=np.maximum(.032,(lengths.sum(1)/full))**.72
        taper=taper[i]
    uv[:,0]=.5+du*(u[j]-.5)*taper
    uv[:,1]=.09+dv*v[i]
    obj['atelier_chart']=[.5-.5*du,.09,du,dv]
    for k in range(2):
        # The two materials share a chord on each sole cap. Give the two
        # duplicate chord endpoints the same UVs to keep a single island.
        cap_size=cols+(2 if split_sole else 0)
        idx=slice(4*main+k*cap_size,4*main+(k+1)*cap_size)
        angle=2*pi*j[idx]/cols
        uv[idx,0]=.052+k*.09+.033*np.cos(angle)
        uv[idx,1]=.045+.033*np.sin(angle)
    return uv,('portrait' if obj.name=='SM_Face' and fit_face else 'swept'),3

def complex_charts(mesh,xyz,ids):
    """Split the branching torso, fingers and lined trousers at strong changes of normal."""
    normals=array(mesh.polygons,'normal',3)
    axes=np.argmax(np.abs(normals),axis=1)
    groups=2*axes+(normals[np.arange(len(axes)),axes]<0)
    edges=array(mesh.loops,'edge_index',1,np.int32).ravel()
    count=array(mesh.polygons,'loop_total',1,np.int32).ravel()
    faces=np.repeat(np.arange(len(count)),count)
    graph=[[] for _ in count]
    pairs={}
    for k,e in enumerate(edges):
        f=faces[k]
        if e in pairs:
            g=pairs[e]
            if groups[f]==groups[g]:
                graph[f].append(g)
                graph[g].append(f)
        else:
            pairs[e]=f
    start=np.cumsum(count)-count
    seen=set()
    patches=[]
    for seed in range(len(count)):
        if seed in seen:continue
        queue=[seed]
        seen.add(seed)
        for f in queue:
            for g in graph[f]:
                if g not in seen:
                    queue.append(g)
                    seen.add(g)
        patches.append(queue)
    # Overlaps inside a projection can occur at a tightly bent thumb or crotch.
    # Isolate and reorient only the affected faces, leaving adjacent patches intact.
    tri=array(mesh.loop_triangles,'loops',3,np.int32)
    by_face=array(mesh.loop_triangles,'polygon_index',1,np.int32).ravel()
    def layout():
        boxes=[]
        local=[]
        for j,patch in enumerate(patches):
            loops=np.array([k for f in patch for k in range(start[f],start[f]+count[f])])
            direct=groups[patch[0]]
            axis=direct//2
            coords=xyz[ids[loops]][:,[int((axis+1)%3),int((axis+2)%3)]].astype(float)
            if direct%2:coords[:,0]*=-1
            coords-=coords.min(0)
            size=coords.max(0)
            border=.005
            boxes.append([0.,0.,float(size[0])+2*border,float(size[1])+2*border,j])
            local.append((loops,coords+border))
        width,height=geometry.box_pack_2d(boxes)
        uv=np.zeros((len(ids),2),dtype='f')
        for x,y,w,h,j in boxes:
            loops,coords=local[j]
            uv[loops]=(coords+[x,y])/max(width,height)
        return uv
    for step in range(3):
        uv=layout()
        failures=hits(uv[tri].astype(float),512)
        if not failures:
            break
        redo=set(int(by_face[k]) for pair in failures for k in pair)
        clean=[[k for k in part if k not in redo] for part in patches]
        patches=[p for p in clean if p]+[[k] for k in sorted(redo)]
    return uv,'anatomical-patches',len(patches)


def seams(mesh,uv,ids):
    edge=array(mesh.loops,'edge_index',1,np.int32).ravel()
    count=array(mesh.polygons,'loop_total',1,np.int32).ravel()
    starts=count.cumsum()-count
    after=np.arange(1,len(ids)+1)
    after[starts+count-1]=starts
    idx=np.stack([np.minimum(ids,ids[after]),np.maximum(ids,ids[after])],1)
    data=np.where((ids==idx[:,0])[:,None],uv,uv[after])
    end=np.where((ids==idx[:,0])[:,None],uv[after],uv)
    first=np.zeros((len(mesh.edges),4),dtype='f')
    values=np.concatenate([data,end],1)
    first[edge]=values
    result=np.zeros(len(mesh.edges),dtype=bool)
    result[edge[(first[edge]!=values).any(1)]]=True
    return result


def build(obj,*,fit_face=False):
    mesh=obj.data
    if mesh.uv_layers or any(e.use_seam for e in mesh.edges):
        raise ValueError('Manual seams or UVs on '+obj.name+'. Preserve them with --surface palette.')
    mesh.calc_loop_triangles()
    ids=array(mesh.loops,'vertex_index',1,np.int32).ravel()
    xyz=array(mesh.vertices,'co',3)
    if obj.get('atelier_role') in ('body','trousers'):
        uv,kind,islands=complex_charts(mesh,xyz,ids)
    else:
        uv,kind,islands=sweep(obj,xyz,ids,fit_face=fit_face)
    if len(uv)!=len(mesh.loops):
        raise ValueError('Loop mismatch '+obj.name)
    layer=mesh.uv_layers.new(name=LAYER,do_init=False)
    layer.uv.foreach_set('vector',uv.ravel())
    layer.active_render=True
    seam=seams(mesh,uv,ids)
    mesh.edges.foreach_set('use_seam',seam)
    mesh.update()
    return dict(layout=kind,charts=islands,seams=int(seam.sum()),**inspect(obj))


def inspect(obj):
    mesh=obj.data
    if not mesh.uv_layers.active or mesh.uv_layers.active.name!=LAYER:
        raise ValueError('Missing UV '+obj.name)
    mesh.calc_loop_triangles()
    uv=array(mesh.uv_layers.active.uv,'vector',2)
    xyz=array(mesh.vertices,'co',3)
    return uv_metrics(mesh,uv,xyz)
