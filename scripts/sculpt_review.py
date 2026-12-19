"""Verify the saved Multires grids in a fresh process. Validation also runs outside Blender."""
from math import hypot, isfinite

VIEWS={'clavicle','knees','calves','nails','palm','elbow','cuff','tips','reach','grip'}
PARTS=('trunk','arm.L','arm.R','leg.L','leg.R','palm.L','palm.R',
       'digits.L','digits.R','thumb.L','thumb.R')
POSES=('rest','motion','bend','grip')


def valid_stack(body):
    if body is None or [m.type for m in body.modifiers]!=['MULTIRES','ARMATURE']:
        return False
    mod,arm=body.modifiers
    return (body.name=='SM_Body' and body.get('atelier_role')=='body'
            and mod.total_levels==mod.sculpt_levels==mod.render_levels==3 and mod.levels==1
            and mod.show_viewport and mod.show_render and not mod.is_external
            and arm.show_viewport and arm.show_render and arm.object and body.find_armature()==arm.object
            and not body.data.shape_keys and body.data.users==1)


def issues(data,expected_parts,diagnostics=False):
    """Cross-check evidence. A record of the modifier settings alone is insufficient."""
    if not isinstance(data,dict):
        return ['缺少三级雕刻检查记录']
    problems=[]
    def number(v):
        return type(v) in (float,int) and isfinite(v)
    def positive(v):
        return type(v) is int and v>0
    if data.get('status')!='pass' or data.get('blockers')!=[]:
        problems.append('高雕检查失败，请查看 clay.json 的 relief.blockers')
    cage,low,high=[data.get(k) for k in ('cage','low','high')]
    if (data.get('levels')!=[1,3,3] or not all(map(positive,(cage,low,high)))
            or not cage<low<high or high!=16*(low-2)+2
            or data.get('samples')!=high or data.get('face_sets')!=len(PARTS)
            or data.get('topology_match') is not True):
        problems.append('雕刻层级、面组或同拓扑参照不完整')
    regions=data.get('regions')
    def valid_region(row):
        return (isinstance(row,dict) and positive(row.get('samples'))
                and positive(row.get('moved')) and 0<row['moved']<=row['samples']
                and number(row.get('rms_mm')) and number(row.get('peak_mm'))
                and .003<row['rms_mm']<=row['peak_mm'] and row['peak_mm']>.03)
    if (not isinstance(regions,dict) or set(regions)!=set(PARTS)
            or not all(map(valid_region,regions.values()))
            or not positive(high) or sum(r['samples'] for r in regions.values())!=high
            or not number(data.get('rms_mm')) or not number(data.get('peak_mm'))
            or not .02<data['rms_mm']<=data['peak_mm']
            or abs(data['rms_mm']-hypot(*(r['rms_mm']*(r['samples']/high)**.5 for r in regions.values())))>2e-6
            or data['peak_mm']!=max(r['peak_mm'] for r in regions.values())
            or not positive(data.get('moved')) or data['moved']!=sum(r['moved'] for r in regions.values())):
        problems.append('同一控制网格的无位移参照缺失，或局部雕刻起伏不足')
    poses=data.get('poses')
    if (not isinstance(poses,dict) or set(poses)!=set(POSES) or not positive(expected_parts)
            or any(not isinstance(row,dict) or row.get('hits')!=[]
                   or row.get('vertices')!=high or row.get('pairs')!=expected_parts-1
                   or row.get('self_checked') is not True for row in poses.values())):
        problems.append('三级雕刻缺少四姿势检查记录或存在穿插')
    if diagnostics:
        preview=data.get('preview')
        if (not isinstance(preview,dict) or preview.get('file')!='sculpt.glb'
                or preview.get('vertices')!=high or not positive(high)
                or preview.get('triangles')!=2*(high-2)
                or preview.get('pose')!='REST' or preview.get('reference')!='Smooth'):
            problems.append('缺少同拓扑的高雕对照文件')
    return problems


def export_pair(dest,mesh,positions,normals,flat,flat_normals):
    """Static high surface and its smooth reference as one neutral glTF morph."""
    import json
    import struct
    import numpy as np
    mesh.calc_loop_triangles()
    indices=np.empty(3*len(mesh.loop_triangles),dtype=np.int32)
    mesh.loop_triangles.foreach_get('vertices',indices)
    if indices.min()<0 or indices.max()>=len(positions):
        raise ValueError('Invalid preview triangles')
    doc={'asset':{'version':'2.0','generator':'Character Atelier 0.9'},
         'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0,'name':'Sculpt'}],
         'meshes':[{'name':'Foundation','weights':[0.],'extras':{'targetNames':['Smooth']},
                    'primitives':[{'indices':0,'attributes':{'POSITION':1,'NORMAL':2},
                                   'targets':[{'POSITION':3,'NORMAL':4}]}]}],
         'accessors':[],'bufferViews':[]}
    payload=bytearray()
    for i,a in enumerate((indices,positions,normals,flat-positions,flat_normals-normals)):
        if i:
            # Right-handed Z-up to glTF Y-up, preserving winding.
            a=np.ascontiguousarray(a[:,[0,2,1]],dtype='<f4')
            a[:,2]*=-1
        else:
            a=a.astype('<u4',copy=False)
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(payload),byteLength=a.nbytes,
                                       target=34962 if i else 34963))
        desc=dict(bufferView=i,count=len(a),componentType=5126 if i else 5125,
                  type='VEC3' if i else 'SCALAR')
        if i in (1,3):
            desc.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
        doc['accessors'].append(desc)
        payload.extend(a.tobytes())
    doc['buffers']=[{'byteLength':len(payload)}]
    header=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf8')
    header+=b' '*(-len(header)%4)
    with dest.open('xb') as stream:
        stream.write(struct.pack('<4sIII4s',b'glTF',2,28+len(header)+len(payload),len(header),b'JSON'))
        stream.write(header)
        stream.write(struct.pack('<I4s',len(payload),b'BIN\0'))
        stream.write(payload)
    return dict(file=dest.name,vertices=len(positions),triangles=len(indices)//3,
                pose='REST',reference='Smooth')


def field(rows,name):
    import numpy as np
    result=np.empty(len(rows),dtype=np.int32)
    rows.foreach_get(name,result)
    return result


def measure(body,preview=None):
    """Rebuild subdivision from cage connectivity only, never copy the displacement grids."""
    import bpy
    import numpy as np
    from highform import add_levels,evaluated,coords
    mod=body.modifiers[0]
    rig=body.find_armature()
    base=body.data
    fs=base.attributes.get('.sculpt_face_set')
    if not fs or fs.domain!='FACE' or fs.data_type!='INT':
        raise ValueError('Missing foundation face sets')
    regions=field(fs.data,'value')
    if set(regions)!=set(range(1,len(PARTS)+1)):
        raise ValueError('Unexpected foundation face sets')
    saved_pose=rig.data.pose_position
    original=mod.levels
    empty=bpy.data.meshes.new('Atelier reference cage')
    copy=bpy.data.objects.new('Atelier smooth reference',empty)
    bpy.context.scene.collection.objects.link(copy)
    try:
        rig.data.pose_position='REST'
        low=len(evaluated(body).data.vertices)
        mod.levels=3
        empty.from_pydata(coords(base).tolist(),[e.vertices[:] for e in base.edges],
                          [p.vertices[:] for p in base.polygons])
        attr=empty.attributes.new('region','INT','FACE')
        attr.data.foreach_set('value',regions)
        empty.update()
        add_levels(copy)
        reference=evaluated(copy).data
        surface=evaluated(body).data
        hi=coords(surface)
        blank=coords(reference)
        loops=field(reference.loops,'vertex_index')
        if (hi.shape!=blank.shape or not np.array_equal(loops,field(surface.loops,'vertex_index'))
                or len(loops)!=4*len(reference.polygons)):
            raise ValueError('Different subdivision ordering')
        delta=np.linalg.norm(hi-blank,axis=1)*1000
        if not np.isfinite(delta).all():
            raise ValueError('Invalid surface positions')
        # Assign shared boundary points once in a stable order.
        labels=np.zeros(len(delta),dtype=np.int32)
        np.maximum.at(labels,loops,np.repeat(field(reference.attributes['region'].data,'value'),4))
        def stats(d):
            if not len(d):
                raise ValueError('Empty sculpt region')
            return dict(samples=len(d),moved=int(np.count_nonzero(d>.03)),
                        peak_mm=round(float(np.max(d)),6),rms_mm=round(float(np.sqrt(np.mean(d*d))),6))
        report=dict(levels=[original,mod.sculpt_levels,mod.render_levels],cage=len(base.vertices),
                    low=low,high=len(hi),face_sets=len(PARTS),topology_match=True,
                    regions={name:stats(delta[labels==i]) for i,name in enumerate(PARTS,1)},**stats(delta))
        if preview:
            report['preview']=export_pair(preview,surface,hi,coords(surface,'normal'),
                                          blank,coords(reference,'normal'))
        return report
    finally:
        bpy.data.objects.remove(copy,do_unlink=True)
        bpy.data.meshes.remove(empty)
        mod.levels=original
        rig.data.pose_position=saved_pose
        bpy.context.view_layer.objects.active=body
        bpy.context.view_layer.update()


def contacts(body,others):
    """Check just the surfaces changed by switching the foundation to level 3."""
    import bpy
    from mathutils.bvhtree import BVHTree
    from mathutils import Matrix
    mod=body.modifiers[0]
    original=mod.levels
    try:
        mod.levels=3
        bpy.context.view_layer.update()
        deps=bpy.context.evaluated_depsgraph_get()
        def tree(ob):
            ev=ob.evaluated_get(deps)
            if ev.matrix_world==Matrix.Identity(4):
                return BVHTree.FromObject(ob,deps)
            return BVHTree.FromPolygons([ev.matrix_world@v.co for v in ev.data.vertices],
                                        [p.vertices[:] for p in ev.data.polygons])
        hi=body.evaluated_get(deps).data
        bvh=tree(body)
        hits=[]
        count=sum(1 for i,j in bvh.overlap(bvh) if i<j and
                  set(hi.polygons[i].vertices).isdisjoint(hi.polygons[j].vertices))
        if count:
            hits.append([body.name,'self',count])
        for other in others:
            pairs=bvh.overlap(tree(other))
            if pairs:
                hits.append([body.name,other.name,len(pairs)])
        return dict(vertices=len(hi.vertices),pairs=len(others),hits=hits,self_checked=True)
    finally:
        mod.levels=original
        bpy.context.view_layer.update()


class Review:
    def __init__(self,objects,preview):
        self.body=next((o for o in objects if o.name=='SM_Body'),None)
        self.others=[o for o in objects if o!=self.body]
        self.data=dict(status='pass',poses={},blockers=[],
                       scope='Multires at rest against the same smooth cage. Moved = over 0.03 mm. '
                             'Four high poses test self-intersection and the tagged clothes and hair. '
                             'Excludes head and boots. Artist review required.')
        if not valid_stack(self.body):
            self.fail('unexpected_multires_stack')
            return
        try:
            self.data.update(measure(self.body,preview))
        except ValueError as err:
            self.fail(str(err))
            return
        if any(r['moved']==0 or r['rms_mm']<=.003 for r in self.data['regions'].values()):
            self.fail('missing_displacements')

    def fail(self,problem):
        self.data['status']='fail'
        self.data['blockers'].append(problem)

    def check(self,pose):
        if 'high' not in self.data:
            return
        row=contacts(self.body,self.others)
        self.data['poses'][pose]=row
        if row['hits'] or row['vertices']!=self.data['high']:
            self.fail('check_high_'+pose)
