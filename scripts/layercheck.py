"""Frame-resolved surface interference checks for existing Blender garments."""
from itertools import combinations, product
from html import escape
from math import isfinite, floor
import hashlib


def add_parser(sub):
    p=sub.add_parser('layercheck',help='Check evaluated garments for self and pair intersections')
    from pathlib import Path
    p.add_argument('source',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--mesh',action='append',required=True,help='Exact Blender mesh object name; repeat for multiple panels')
    p.add_argument('--against',action='append',default=[],help='Optional second set; compare only across sets')
    p.add_argument('--pairs-only',action='store_true',help='Skip self checks, e.g. for a body versus a prop')
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--frames',nargs='+',type=float,help='Specific frames, including subframes')
    group.add_argument('--range',nargs=2,type=int,metavar=('FIRST','LAST'),help='Inclusive integer frame range')


def plan(args):
    main=list(args.mesh)
    other=list(args.against)
    names=main+other
    if (not main or any(not isinstance(x,str) or not x.strip() for x in names)
            or len(set(names))!=len(names)):
        raise ValueError('Provide unique mesh object names and disjoint sets')
    frames=args.frames
    if args.range is not None:
        a,b=args.range
        if b<a or b-a>=100000:
            raise ValueError('Invalid or excessive frame range')
        frames=list(range(a,b+1))
    if not frames or not all(isfinite(f) and abs(f)<=1048574 for f in frames) or len(set(frames))!=len(frames):
        raise ValueError('Invalid or duplicate frames')
    pairs=list(product(main,other) if other else combinations(main,2))
    if args.pairs_only and not pairs:
        raise ValueError('At least two objects for a pair check')
    return dict(names=names,frames=sorted(frames),pairs=pairs,own=[] if args.pairs_only else main)


def measure(scene,cfg):
    import bpy
    import numpy as np
    from mathutils.bvhtree import BVHTree
    plan=cfg['plan']
    frames=plan['frames']
    objects={}
    for name in plan['names']:
        o=scene.objects.get(name)
        if not o or o.type!='MESH' or o.name not in bpy.context.view_layer.objects:
            raise ValueError('Expected an active mesh object '+name)
        objects[name]=o
    if frames[0]<scene.frame_start or frames[-1]>scene.frame_end:
        raise ValueError('A requested frame is outside the scene range')
    scale=1000.*scene.unit_settings.scale_length
    cache={}
    summaries={}
    first,sub=scene.frame_current,scene.frame_subframe
    def surface(name,graph):
        ev=objects[name].evaluated_get(graph)
        data=ev.data
        if not data or not data.polygons or ev.hide_render or not objects[name].visible_get():
            raise ValueError('Hidden or empty evaluated mesh '+name)
        xyz=np.empty(len(data.vertices)*3,'f')
        data.vertices.foreach_get('co',xyz)
        mat=np.array(ev.matrix_world,dtype=float)
        xyz=(xyz.reshape(-1,3)@mat[:3,:3].T+mat[:3,3])*scale
        tris=data.loop_triangles
        indices=np.empty(len(tris)*3,'i')
        tris.foreach_get('vertices',indices)
        tri=indices.reshape(-1,3)
        if not len(tri) or not np.isfinite(xyz).all():
            raise ValueError('Invalid geometry '+name)
        digest=hashlib.sha256(xyz)
        digest.update(indices)
        key=digest.digest()
        if name not in cache or key!=cache[name][0]:
            cache.pop(name,None)
            if np.linalg.det(mat[:3,:3])==0:
                raise ValueError('Collapsed transform '+name)
            # A collapsed shape key may leave a full vertex/triangle count
            # but no surface. Do not report it as an interference-free mesh.
            for start in range(0,len(tri),32768):
                a,b,c=xyz[tri[start:start+32768]].transpose(1,0,2)
                if np.any(np.cross(b-a,c-a)):
                    break
            else:
                raise ValueError('No non-degenerate surface '+name)
            tree=BVHTree.FromPolygons(xyz.tolist(),tri.tolist(),all_triangles=True)
            cache[name]=(key,tree,xyz,tri)
        return key
    def collision(a,b):
        _,tree,v,tri=cache[a]
        _,peer,w,t=cache[b]
        overlaps=tree.overlap(peer)
        if a==b:
            overlaps=[(i,j) for i,j in overlaps if i<j and not set(tri[i]).intersection(tri[j])]
        if not overlaps:
            return None
        i,j=overlaps[0]
        center=(v[tri[i]].mean(0)+w[t[j]].mean(0))*.5
        return dict(objects=[a,b],triangle_pairs=len(overlaps),sample_triangles=[int(i),int(j)],
                    approximate_center_mm=center.round(3).tolist())
    cases=[(k,k) for k in plan['own']]+[tuple(p) for p in plan['pairs']]
    result=[]
    try:
        for f in frames:
            scene.frame_set(floor(f),subframe=f-floor(f))
            if abs(scene.frame_current+scene.frame_subframe-f)>.00001:
                raise ValueError('Unexpected evaluated frame')
            graph=bpy.context.evaluated_depsgraph_get()
            keys={name:surface(name,graph) for name in objects}
            hits=[]
            for pair in cases:
                a,b=pair
                fingerprint=(keys[a],keys[b])
                if pair not in summaries or summaries[pair][0]!=fingerprint:
                    summaries[pair]=(fingerprint,collision(a,b))
                hit=summaries[pair][1]
                if hit:hits.append(hit)
            result.append(dict(frame=f,hits=hits))
            if hits or len(result)%12==0:
                print('Layer check',f,len(hits),flush=True)
    finally:
        scene.frame_set(first,subframe=sub)
    return dict(schema='atelier-layercheck-1',blender=bpy.app.version_string,source_sha256=cfg['digest'],
                status='intersections' if any(x['hits'] for x in result) else 'clear',
                plan=plan,samples=result,scale_mm_per_unit=scale,
                scope='Active view layer, evaluated triangle surfaces at requested times. Self checks ignore triangles sharing a vertex. No swept volumes or tests for containment. Centers approximate the first pair only.')


def summary(data):
    rows=[]
    for entry in data['samples']:
        for hit in entry['hits']:
            a,b=hit['objects']
            detail='自身' if a==b else escape(b)
            xyz=', '.join(str(x) for x in hit['approximate_center_mm'])
            rows.append(f"<tr><td>{entry['frame']:g}</td><td>{escape(a)}</td><td>{detail}</td>"
                        f"<td>{hit['triangle_pairs']}</td><td>{xyz}</td></tr>")
    plan=data['plan']
    title='检测到相交，需复核' if rows else '受检表面未发现相交'
    affected=sum(bool(item['hits']) for item in data['samples'])
    timeline=', '.join(f'{v:g}' for v in plan['frames'])
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>衣片检查</title>
<style>body{{max-width:1100px;margin:4vw auto;padding:0 16px;font:16px/1.65 system-ui;color:#172632;background:#faf9f5}}
table{{border-collapse:collapse;width:100%}}th,td{{text-align:left;padding:10px;border-bottom:1px solid #ccc}}
th{{position:sticky;top:0;background:#ede9df}}section{{overflow:auto}}a{{color:#13615a}}</style>
<small>CHARACTER ATELIER　 /　 BLENDER {escape(data['blender'])}</small><h1>{title}</h1>
<p>共 {len(plan['frames'])} 个采样时刻，其中 {affected} 个检测到相交。每次检查 {len(plan['own'])} 个网格的自交、{len(plan['pairs'])} 组网格间的穿插。</p>
<p>坐标为首对相交三角形的近似中心，单位为毫米。按场景比例换算，每个 Blender 单位为 {data['scale_mm_per_unit']:g} 毫米。缝合或故意重叠的部位需结合造型判断。未检查采样时刻之间的连续运动和完全包裹。</p>
<details><summary>受检时刻与对象</summary><p>{timeline}</p><ul>{''.join('<li>'+escape(k)+'</li>' for k in plan['names'])}</ul></details>
<section><table><thead><tr><th>帧</th><th>对象</th><th>与之相交</th><th>三角形对数</th><th>定位参考</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></section><p><a href="layers.json">读取逐帧数据</a></p></html>"""
