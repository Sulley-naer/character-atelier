"""Independent checks for painted assets and their embedded glTF colour maps."""
import hashlib
import json
import math
from pathlib import Path
import struct

from quality import require,digest,read

EXTRA_VIEWS={'neutral','checker','cloth','fringe'}
ESSENTIAL={'SM_Face','SM_Body','SM_Sleeve.L','SM_Sleeve.R','SM_Iris.L','SM_Iris.R'}


def profile(style,card):
    if style=='auto':
        if 'silhouette' not in card:
            return 'palette'
        return 'plum' if card['outfit']=='haori' else 'satin'
    require(style in ('palette','plum','satin'),'Unknown surface profile')
    require(style=='palette' or (card.get('style')=='anime' and 'construction' in card),
            'Painted surfaces require anime with construction')
    return style


def image_files(folder,record):
    require(record.get('schema')=='atelier-surface-1' and record.get('status')=='pass' and
            record.get('profile') in ('satin','plum'),'Missing surface evidence')
    if record['profile']=='plum':
        require(len(record.get('mask_sha256') or '')==64,'Missing print source digest')
    charts=record['charts']
    require(ESSENTIAL<=charts.keys() and len(charts)==record['objects'],'Incomplete charts')
    for name,row in charts.items():
        require(row.get('collapsed')==row.get('overlap_pairs')==0 and row['charts']>0
                and row['triangles']>0 and 0<row['coverage']<=1.00001 and
                1<=row['stretch_median']<=row['stretch_p95'] and math.isfinite(row['stretch_p95']),
                'UV check failed '+name)
    zones=record['textures']
    require({'Portrait','Lock','Crown','Iris','Halo','SleeveL','SleeveR'}<=zones.keys(),
            'Missing required textures')
    mapped=set()
    result=[]
    for zone,img in zones.items():
        require(zone.isascii() and zone.isalnum() and img['file']=='textures/AT_'+zone+'.png',
                'Unexpected texture name')
        path=folder/img['file']
        require(path.is_file() and digest(path)==img['sha256'],'Texture changed '+zone)
        with path.open('rb') as stream:
            prefix=stream.read(24)
        require(prefix[:8]==b'\x89PNG\r\n\x1a\n' and list(struct.unpack('>II',prefix[16:24]))==img['size'],
                'Texture size changed '+zone)
        objects=set(img['objects'])
        require(objects and objects<=charts.keys() and not mapped.intersection(objects),
                'Invalid texture targets '+zone)
        mapped.update(objects)
        result.append(path)
    require(len(mapped)==record['textured'],'Texture count changed')
    return result


def read_glb(path):
    with path.open('rb') as f:
        magic,version,length,size,kind=struct.unpack('<4sIII4s',f.read(20))
        require((magic,version,kind)==(b'glTF',2,b'JSON') and path.stat().st_size==length,'Bad GLB')
        doc=json.loads(f.read(size))
        byte_count,kind=struct.unpack('<I4s',f.read(8))
        require(kind==b'BIN\0' and byte_count+size+28==length,'Bad GLB buffer')
        blob=f.read()
    require(len(doc['buffers'])==1 and 'uri' not in doc['buffers'][0],'External buffer')
    return doc,blob


def inspect_glb(glb,record):
    doc,data=read_glb(glb)
    # glTF stores texture images as data inside a GLB bufferView.
    images=[]
    for item in doc.get('images',[]):
        require('uri' not in item and item['mimeType']=='image/png','Expected embedded PNG')
        view=doc['bufferViews'][item['bufferView']]
        start=view.get('byteOffset',0)
        raw=data[start:start+view['byteLength']]
        images.append(hashlib.sha256(raw).hexdigest())
    targets={name:info for info in record['textures'].values() for name in info['objects']}
    seen={}
    mapped={}
    for node in doc['nodes']:
        if 'mesh' not in node:continue
        key=node['name'].removeprefix('Geo_') if node['name'].startswith('Geo_SM_') else node['name']
        require(key in record['charts'] and key not in seen,'Unexpected GLB geometry '+key)
        seen[key]=0
        for primitive in doc['meshes'][node['mesh']]['primitives']:
            attrs=primitive['attributes']
            require('TEXCOORD_0' in attrs,'GLB UV missing '+key)
            access=doc['accessors'][attrs['TEXCOORD_0']]
            require(access['type']=='VEC2' and access['count']==doc['accessors'][attrs['POSITION']]['count'],
                    'GLB UV length changed '+key)
            seen[key]+=access['count']
            material=doc['materials'][primitive['material']]
            if key not in targets:continue
            expected=targets[key]
            require(material['name']==expected['material'],'GLB material changed '+key)
            slot=material['pbrMetallicRoughness'].get('baseColorTexture')
            require(slot and slot.get('texCoord',0)==0,'GLB texture missing '+key)
            tex=doc['textures'][slot['index']]
            require(images[tex['source']]==expected['sha256'],'Embedded PNG differs '+key)
            mapped[key]=material['name']
    require(seen.keys()==record['charts'].keys() and mapped.keys()==targets.keys(),'GLB coverage lost')
    return dict(objects=len(seen),textured=len(mapped),images=len(images),uv_vertices=sum(seen.values()),
                embedded_sha256=sorted(images))


def validate(folder,record,report):
    require(record['profile']==report['surface'] and EXTRA_VIEWS<=set(report['views']),
            'Incomplete material views')
    paths=image_files(folder,record)
    if record['charts']['SM_Face'].get('layout')=='portrait':
        require(record['charts']['SM_Face']['stretch_p95']<=2.6,
                'Inspect portrait distortion before accepting this surface')
    result=read(folder/'surface-audit.json')
    require(result.get('status')=='pass' and result['reopened']['status']=='pass' and
            result['reopened']['objects']==record['objects'] and
            result['reopened']['textured']==record['textured'] and
            result['reopened']['preserved'] and result['glb']==inspect_glb(folder/'character.glb',record),
            'Material audit failed')
    require(digest(folder/'character.blend')==result['blend_sha256']
            and digest(folder/'character.glb')==result['glb_sha256'],'Stale material checks')
    require(digest(folder/'neutral.png')!=digest(folder/'front.png') and
            digest(folder/'checker.png')!=digest(folder/'front.png'),'Missing lighting or UV comparison')
    return [folder/'surface-audit.json',folder/'paint.json',*paths]
