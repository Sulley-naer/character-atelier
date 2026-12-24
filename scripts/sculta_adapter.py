"""Optional, single rigid part adapter for Sculta 0.5.0. No network or shell."""
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import time
import zipfile

import quality as q
import threeview as tv

VERSION='0.5.0'
REVISION='9e02c2abf1d303bf18645a70657614dcfc574c85'
SCHEMA='atelier-sculta-1'
# Upstream v0.5.0 source archive. Install only the offline CLI and license.
PACKAGE={
    'LICENSE':'3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986',
    'package.json':'f0edff1249ca95cea0b429daa8d1233f9c2fef9b30b6decdf2d8f73fd51b50b7',
    'bin/sculta.mjs':'fa434d986ebf034d489518744eb6559382af10265c2027ea84225dc62cf63e02',
    'bin/blend-bridge.mjs':'9f8b418bbf7d0de92163ad35a6faa56eee1bb7aea4526274c2a24229baa4d327',
    'lib/index.mjs':'eecd38c5bc1cb002d975226c5b183742c88e2f9a5ef33950736a6eb42202dc48',
    'lib/edge.mjs':'acf13d706e9c87ea6b9c38d589efe77b3c5b543391b0425d7c431badd7f2a87f',
    'wasm/sculta.wasm':'1922f28e729b9edbe04ff131b8edfb7e9b8af0567c9b4e4f018b1bd71f0171c4'}
VIEWS={'front':'front','side':'right','back':'back'}
ARTIFACTS=('recipe.json','part.sculta','part.glb','front.png','side.png','back.png')
need=q.require


def new_folder(path):
    path=path.resolve()
    need(not path.is_relative_to(Path(__file__).resolve().parents[1]),'请在技能目录之外创建新的输出目录')
    path.mkdir(parents=True,exist_ok=False)
    return path


def setup(source,out):
    data={}
    if source.is_dir():
        for name in PACKAGE:
            path=source/name
            need(path.stat().st_size<=4_000_000,'Unexpected package size')
            data[name]=path.read_bytes()
    else:
        with zipfile.ZipFile(source) as z:
            for name in PACKAGE:
                entries=[i for i in z.infolist() if i.filename in
                         (name,'sculta-'+VERSION+'/'+name,'sculta-'+REVISION+'/'+name)]
                need(len(entries)==1 and entries[0].file_size<=4_000_000,'需要官方 v0.5.0 源码 ZIP，缺少 '+name)
                data[name]=z.read(entries[0])
    for name,raw in data.items():
        need(hashlib.sha256(raw).hexdigest()==PACKAGE[name],'Sculta v0.5.0 文件校验失败 '+name)
    root=new_folder(out)
    for name,raw in data.items():
        p=root/name
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:
            f.write(raw)
    return dict(version=VERSION,engine=str(root/'bin/sculta.mjs'),upstream=REVISION)


def command(args):
    path=args.engine or os.getenv('SCULTA_CLI')
    if not path:
        local=Path(__file__).resolve().parents[2]/('sculta-'+VERSION)/'bin/sculta.mjs'
        path=local if local.is_file() else shutil.which('sculta')
    need(path,'未找到 Sculta。使用 sculta setup 或 --engine 指向本地 CLI。原有 Blender 工作流仍可独立使用。')
    cli=Path(path).resolve()
    need(cli.is_file(),'Sculta CLI 不存在')
    if cli.suffix.lower()=='.mjs':
        node=args.node or os.getenv('SCULTA_NODE') or shutil.which('node')
        need(node and Path(node).is_file(),'需要本地 Node.js 18+，可指定 --node')
        return [str(Path(node).resolve()),str(cli)]
    need(cli.suffix.lower() not in ('.cmd','.bat','.ps1'),'请指定原生可执行文件或 bin/sculta.mjs')
    return [str(cli)]


def execute(cmd,options,root=None,source=''):
    proc=subprocess.run([*cmd,*options],cwd=root,input=source,encoding='utf8',errors='replace',
                        capture_output=True,timeout=60,check=False)
    need(proc.returncode==0,'Sculta 执行失败 '+(proc.stderr or proc.stdout)[-700:])
    return proc.stdout.strip()


def doctor(cmd):
    version=execute(cmd,['--version'])
    need(re.fullmatch(r'(?:sculta(?:-3d)?\s+)?v?0\.5\.0',version,re.I),'请使用已适配的 Sculta 0.5.0，实际为 '+version[:90])
    return dict(version=VERSION,runtime='wasm' if len(cmd)==2 else 'native')


def vector(values,positive=False):
    return isinstance(values,(tuple,list)) and len(values)==3 and all(
        type(n) in (float,int) and abs(n)<=100000 and math.isfinite(n) and
        (not positive or n>0) for n in values)


def parse_recipe(recipe):
    need(isinstance(recipe,dict) and set(recipe)=={'object','size_mm','pipe'},'配件卡只含 object、size_mm 和 pipe')
    name=recipe['object']
    need(isinstance(name,str) and re.fullmatch(r'[\w.-]{1,60}',name) and len(name.encode())<=60,'需要简短、明确的物件名')
    need(vector(recipe['size_mm'],True),'按 X、Y、Z 写出预期毫米尺寸')
    code=recipe['pipe']
    need(isinstance(code,str) and len(code)<=3000 and re.fullmatch(r'[A-Za-z0-9_ .,+()=|\-]+',code)
         and code.count('|')<=32 and code.count('(')<=80,'只接受单行几何表达式')
    # Deliberately no strings, loads, files, macros, scene operations, loops or unit overrides.
    allowed={'box','cyl','sphere','cone','torus','pipe','cut','add','intersect','bevel',
             'move','rot','scale','mirror','segs','at','axis','x','y','z','edges','vertical',
             'horizontal','top_rim','bottom_rim','outer_rim','sharp','shape','z0'}
    names=re.findall('[A-Za-z_][A-Za-z_0-9]*',code)
    need(names and set(names)<=allowed and re.match(r'^(box|cyl|sphere|cone|torus|pipe) *\(',code),
         '仅支持单个静态硬表面零件，禁止读取文件、整模转换或场景脚本')
    return 'piece = '+code+'\n'


def check_size(actual,expected):
    need(vector(actual,True) and vector(expected,True) and
         all(math.isclose(a,b,rel_tol=1e-5,abs_tol=.01) for a,b in zip(actual,expected)),
         '配件尺寸或坐标轴不符，实测毫米 '+str(actual))


def validate_observation(obs,expected):
    need(obs.get('ok') is True and obs.get('boolean_approximate') is False and not obs.get('warnings')
         and set(obs.get('parts',{}))=={'piece'},'严格布尔检查失败、出现警告或输出不是单个配件')
    part=obs['parts']['piece']
    need(part.get('watertight') is True and part.get('consistent_winding') is True and
         part.get('components')==1 and 0<part['tris']<=200000 and part['signed_volume']>0 and
         all(part.get(k)==0 for k in ('non_manifold_edges','non_manifold_verts','boundary_edges',
                                       'degenerate_faces','nan_verts')),'需要闭合、连通、绕向一致的实体')
    check_size(part['size'],expected)
    return part


def mesh(path,expected):
    """Read only Sculta's static GLB subset. No scene import, external files or Blender operators."""
    need(32<=path.stat().st_size<=64*1024*1024,'配件 GLB 大小异常')
    raw=path.read_bytes()
    magic,ver,size,n,tag=struct.unpack_from('<4sIII4s',raw)
    need((magic,ver,size,tag)==(b'glTF',2,len(raw),b'JSON') and 20+n+8<=size,'Invalid GLB header')
    doc=json.loads(raw[20:20+n])
    length,tag=struct.unpack_from('<I4s',raw,20+n)
    data=memoryview(raw)[28+n:]
    need(tag==b'BIN\0' and len(data)==length and len(doc['buffers'])==1 and 'uri' not in doc['buffers'][0],
         'Only one embedded GLB buffer is allowed')
    meta=doc['asset']['extras']
    need(meta.get('sculta_version')==VERSION and meta.get('sculta_unit')=='mm' and meta.get('sculta_yup') is True
         and not meta.get('boolean_approximate'),'Expected exact Sculta GLB in mm converted to Y up')
    need(not set(doc).intersection(('skins','animations','textures','materials','images','cameras','extensions'))
         and len(doc['meshes'])==len(doc['nodes'])==len(doc['scenes'])==1
         and set(doc['nodes'][0])<={'mesh','name','extras'} and doc['nodes'][0]['mesh']==0
         and doc['scenes'][0]['nodes']==[0],'禁止整角色、外链、变换、骨架、动画或材质')
    primitives=doc['meshes'][0]['primitives']
    need(len(primitives)==1,'Expected one primitive')
    p=primitives[0]
    need(p.get('mode',4)==4 and not p.get('targets') and not p.get('extensions')
         and set(p['attributes'])<={'POSITION','NORMAL'},'只允许静态三角形配件')
    def array(idx,kind,types):
        a=doc['accessors'][idx]
        v=doc['bufferViews'][a['bufferView']]
        end=v.get('byteOffset',0)+v['byteLength']
        start=v.get('byteOffset',0)+a.get('byteOffset',0)
        need(a['type']==kind and a['componentType'] in types and 'sparse' not in a and v['buffer']==0
             and 'byteStride' not in v and 0<a['count']<=600000,'Invalid accessor')
        fmt=types[a['componentType']]
        stop=start+struct.calcsize(fmt)*a['count']
        need(0<=v.get('byteOffset',0)<=start<stop<=end<=len(data),'Invalid accessor range')
        return struct.iter_unpack(fmt,data[start:stop])
    # Sculta splits vertices at sharp edges. Weld identical positions on this isolated part only.
    vertices=[]
    index={}
    remap=[]
    for x,y,z in array(p['attributes']['POSITION'],'VEC3',{5126:'<fff'}):
        point=(x,-z,y)
        need(vector(point),'Nonfinite GLB vertex')
        if point not in index:
            index[point]=len(vertices)
            vertices.append(point)
        remap.append(index[point])
    ids=[remap[i] for (i,) in array(p['indices'],'SCALAR',{5123:'<H',5125:'<I'})]
    need(len(ids)%3==0 and len(set(ids))==len(vertices),'Invalid or unused vertices')
    faces=[]
    edges=Counter()
    for i in range(0,len(ids),3):
        a,b,c=ids[i:i+3]
        need(len({a,b,c})==3,'Collapsed triangle')
        faces.append((a,b,c))
        edges.update(((a,b),(b,c),(c,a)))
    need(all(count==1 and edges[y,x]==1 for (x,y),count in edges.items()),'GLB 边界或绕向异常')
    check_size([(max(col)-min(col))*1000 for col in zip(*vertices)],expected)
    return vertices,faces


def plan_for(path,name):
    if not path:
        return None,None
    base,plan=tv.load_plan(path.resolve())
    need(not plan.get('fields') and not plan.get('remove_objects') and plan['camera']['collection'] is None,
         '请为单件配件制定单独计划，基准需包含完整角色')
    if plan['kind']=='restore':
        need(plan['allow_objects']==[name] and name not in q.read(base/'clay.json')['objects'],
             '只可补回原图中可见、计划精确指定的一件缺件')
    else:
        need(plan['kind']=='correct' and plan['part']==name and name in q.read(base/'clay.json')['objects'],
             '纠偏只允许同名、由本流程生成的硬表面配件')
    return base,plan


def build(args):
    recipe=q.read(args.recipe)
    code=parse_recipe(recipe)
    plan_for(args.plan,recipe['object'])
    stamp=q.digest(args.plan) if args.plan else None
    cmd=command(args)
    env=doctor(cmd)
    out=new_folder(args.out)
    q.write(out/'recipe.json',recipe)
    (out/'part.sculta').write_text(code,encoding='utf8')
    start=time.perf_counter()
    for view,angle in VIEWS.items():
        opt=['eval','--strict','--unit','mm','--json','--render',view+'.png','--view',angle,'--size','512']
        if view=='front':
            opt+=['--out','part.glb']
        obs=json.loads(execute(cmd,[*opt,'-'],out,code))
        stats=validate_observation(obs,recipe['size_mm'])
        if view=='front':
            part=stats
        need(part==stats and (out/(view+'.png')).read_bytes().startswith(b'\x89PNG\r\n\x1a\n'),
             '预览与几何不一致或缺少图片')
    verts,faces=mesh(out/'part.glb',recipe['size_mm'])
    need(len(faces)==part['tris'],'GLB triangle count changed')
    manifest=dict(schema=SCHEMA,**env,plan_sha256=stamp,object=recipe['object'],
                  size_mm=part['size'],triangles=len(faces),vertices=len(verts),
                  seconds=round(time.perf_counter()-start,4),review='pending',
                  evidence={n:q.digest(out/n) for n in ARTIFACTS})
    q.write(out/'part.json',manifest)
    return manifest


def verify_part(root,plan_hash):
    record=q.read(root/'part.json')
    need(record['schema']==SCHEMA and record['version']==VERSION and record.get('plan_sha256')==plan_hash
         and set(record['evidence'])==set(ARTIFACTS),'配件与三视图计划不一致，使用同一 --plan 重新生成')
    q.verify(root,record['evidence'])
    recipe=q.read(root/'recipe.json')
    need(recipe['object']==record['object'] and parse_recipe(recipe)==(root/'part.sculta').read_text('utf8'),
         '配件名或建模指令不一致')
    check_size(record['size_mm'],recipe['size_mm'])
    verts,faces=mesh(root/'part.glb',recipe['size_mm'])
    need((len(verts),len(faces))==(record['vertices'],record['triangles']),'配件几何记录已变化')
    return record


def add_parser(sub):
    p=sub.add_parser('sculta',help='Optional offline hard-surface parts')
    commands=p.add_subparsers(dest='operation',required=True)
    for op in ('setup','doctor','build','fit'):
        parser=commands.add_parser(op)
        if op!='doctor':
            parser.add_argument('--out',required=True,type=Path)
        if op in ('doctor','build'):
            parser.add_argument('--engine',type=Path)
            parser.add_argument('--node',type=Path)
        if op=='setup':
            parser.add_argument('source',type=Path,help='Official v0.5.0 source ZIP or directory')
        if op=='build':
            parser.add_argument('recipe',type=Path)
            parser.add_argument('--plan',type=Path)
        if op=='fit':
            parser.add_argument('part',type=Path)
            parser.add_argument('--plan',type=Path,required=True)
            parser.add_argument('--position',type=float,nargs=3,help='World position of part origin in Blender metres')
            parser.add_argument('--rotation',type=float,nargs=3,help='XYZ degrees')
            parser.add_argument('--rig')
            parser.add_argument('--bone')
            parser.add_argument('--diagnostics',action='store_true')


FIT_FILES=('sculta-fit.json','sculta-reopen.json',*('sculta/'+name for name in ('part.json',*ARTIFACTS)))


def validate_fit(root,snap,board):
    need(set(FIT_FILES)<=snap['evidence'].keys(),'缺少配件或重开记录')
    report=q.read(root/'sculta-fit.json')
    reopened=q.read(root/'sculta-reopen.json')
    part=verify_part(root/'sculta',report['plan_sha256'])
    plan=board['plan']
    name=part['object']
    need(report==reopened and report['object']==name and report['kind']==plan['kind']
         and report['part_sha256']==part['evidence']['part.glb']
         and report['source_sha256']==plan['source_sha256']
         and report['candidate_sha256']==snap['evidence'][snap['source']]
         and name in q.read(root/'clay.json')['objects'] and not board['removed']
         and ((plan['kind']=='restore' and board['added']==plan['allow_objects']==[name]) or
              (plan['kind']=='correct' and plan['part']==name and not board['added'])),
         '配件、重开记录或物件范围与计划不符')


def fit(args,launch,clay_job):
    stamp=q.digest(args.plan)
    part=args.part.resolve()
    record=verify_part(part,stamp)
    base,plan=plan_for(args.plan,record['object'])
    info=q.read(base/'clay.json')
    src=(base/q.read(base/'quality.json')['source']).resolve(strict=True)
    need(src.suffix.lower()=='.blend' and q.digest(src)==plan['source_sha256'],'母版已变化')
    if plan['kind']=='restore':
        need(vector(args.position) and vector(args.rotation or [0]*3),'补回缺件需要明确的 --position X Y Z（米）')
        need(bool(args.rig)==bool(args.bone),'--rig 与 --bone 必须同时指定')
    else:
        need(all(v is None for v in (args.position,args.rotation,args.rig,args.bone)),
             '纠偏沿用原物件位置和绑定，请勿传变换或骨骼参数')
    args.cmd='clay'
    args.no_render=False
    args.ref=[]
    args.size=plan['camera']['size']
    args.samples=plan['camera'].get('samples',8)
    need(256<=args.size<=2048 and 1<=args.samples<=128,'基准渲染设置超出范围')
    args.face_object=info.get('face_object')
    args.motion_frame=info.get('motion_frame')
    args.diagnostics=(args.diagnostics or q.read(base/'report.json').get('rig')=='pass'
                      or (info.get('model_goal') or {}).get('profile') in ('game','motion'))
    args.tri_plan=tv.preflight(args)
    need(args.tri_plan==plan and stamp==q.digest(args.plan),'优化计划已变化')
    root=new_folder(args.out)
    dest=root/'sculta'
    dest.mkdir()
    for name in ('part.json',*ARTIFACTS):
        shutil.copyfile(part/name,dest/name)
    need(verify_part(dest,stamp)==record,'配件在复制期间改变')
    options=dict(plan_hash=stamp,kind=plan['kind'],source_hash=plan['source_sha256'],frame=args.rest_frame,
                 position=args.position,rotation=args.rotation or [0]*3,rig=args.rig,bone=args.bone)
    candidate=root/'character.blend'
    launch('sculta-fit',src,**options)
    launch('sculta-reopen',candidate,**options)
    need(q.digest(src)==plan['source_sha256'],'原工程已改变')
    clay_job(candidate)
    state=q.state(root)
    need(not state['blockers'],'未通过白模复测，请查看 three-view.html 与 quality.json '+str(state['blockers']))
    return dict(object=record['object'],kind=plan['kind'],review=state['pending'],
                ready_to_develop=state['ready_to_develop'],comparison=str(root/'three-view.html'))
