"""Decode the exported knee offsets, including sparse and seam-split targets."""
from hashlib import sha256
import math
import struct


def fingerprint(samples):
    # The glTF exporter can split a vertex at UV seams. Check the set of
    # unique rest point/delta pairs instead of relying on vertex order.
    rows=set()
    for pos,diff in samples:
        if not all(math.isfinite(v) for v in (*pos,*diff)):
            raise ValueError('Non-finite trouser surface')
        if any(diff):
            rows.add(struct.pack('<6f',*(0. if v==0 else v for v in (*pos,*diff))))
    return dict(count=len(rows),sha256=sha256(b''.join(sorted(rows))).hexdigest())


def basis(key):
    def gl(p):
        return p.x,p.z,-p.y
    return fingerprint((gl(a.co),gl(b.co-a.co)) for a,b in zip(key.relative_key.data,key.data))


def read(doc,blob,desc,count,fmt):
    view=doc['bufferViews'][desc['bufferView']]
    size=struct.calcsize('<'+fmt)
    start=view.get('byteOffset',0)
    stride=view.get('byteStride',size)
    offset=desc.get('byteOffset',0)
    if not (view['buffer']==0 and 0<=start<=len(blob)-view['byteLength']
            and 0<count<=1000000 and size<=stride<=252 and offset>=0
            and offset+(count-1)*stride+size<=view['byteLength']):
        raise ValueError('Invalid trouser buffer')
    return [struct.unpack_from('<'+fmt,blob,start+offset+i*stride) for i in range(count)]


def vectors(doc,blob,idx):
    a=doc['accessors'][idx]
    count=a['count']
    if (a['type']!='VEC3' or a['componentType']!=5126 or a.get('normalized')
            or not 0<count<=1000000):
        raise ValueError('Expected three-component offsets')
    values=read(doc,blob,a,count,'fff') if 'bufferView' in a else [(0.,0.,0.)]*count
    if 'sparse' in a:
        sparse=a['sparse']
        index=sparse['indices']
        fmt={5121:'B',5123:'H',5125:'I'}[index['componentType']]
        ids=read(doc,blob,index,sparse['count'],fmt)
        updates=read(doc,blob,sparse['values'],sparse['count'],'fff')
        last=-1
        for (i,),v in zip(ids,updates):
            if not last<i<count:
                raise ValueError('Invalid sparse knee indices')
            values[i]=v
            last=i
    return values


def exported(doc,blob,mesh):
    keys=mesh['extras']['targetNames']
    if set(keys)!={'KneeFlex.L','KneeFlex.R'} or len(keys)!=2:
        raise ValueError('Missing independent knee shapes')
    rows={k:[] for k in keys}
    for p in mesh['primitives']:
        points=vectors(doc,blob,p['attributes']['POSITION'])
        if len(p['targets'])!=2:
            raise ValueError('Missing knee surface')
        for name,target in zip(keys,p['targets']):
            delta=vectors(doc,blob,target['POSITION'])
            if len(delta)!=len(points):
                raise ValueError('Truncated knee surface')
            rows[name].extend(zip(points,delta))
    return {k[-1]:fingerprint(v) for k,v in rows.items()}


def matches(path,expected):
    from surface_review import read_glb
    try:
        doc,blob=read_glb(path)
        node,=[o for o in doc['nodes'] if o.get('name') in ('SM_Trousers','Geo_SM_Trousers')]
        return exported(doc,blob,doc['meshes'][node['mesh']])==expected
    except (ValueError,TypeError,KeyError,IndexError,struct.error,OverflowError):
        return False
