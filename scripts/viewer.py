"""Build an offline, neutral turntable from an audited Atelier diagnostic GLB."""
import argparse
import base64
import html
import json
import re
import zlib
from pathlib import Path

import quality


ASSETS=Path(__file__).resolve().parent.parent/'assets'


def inline(text):
    return re.sub(r'</script',r'<\\/script',text,flags=re.I)


def build(folder, out=None, links=()):
    folder=folder.resolve()
    out=out or folder/'viewer.html'
    state=quality.state(folder)
    report=quality.read(folder/'report.json')
    if state['technical']!='pass' or 'construction' not in report or not report.get('views'):
        raise ValueError('Use a rendered construction card with --diagnostics')
    card=quality.read(folder/'design.json')
    measurements=report['measurements']
    meta=dict(name=card['name'],height=measurements['height_cm']/100,heads=measurements['heads'],
              frame_count=49,fps=24,verified=state['evidence_ready'])
    for key in ('hair','outfit'):
        meta[key]=card[key]
    sculpt=''
    if report.get('relief')=='pass' and state['evidence_ready']:
        review=quality.read(folder/'clay.json')['relief']
        meta['sculpt']=dict(vertices=review['high'],low=review['low'],moved=review['moved'],
                            knee=measurements['traits']['knee_height_cm']/100)
        sculpt=base64.b64encode(zlib.compress((folder/'sculpt.glb').read_bytes(),3)).decode('ascii')
    emit(folder,out,links,meta,sculpt)


def variant(folder, out=None, links=()):
    folder=folder.resolve()
    report,outfit=quality.verified_variant(folder)
    card=quality.read(folder/'design.json')
    rig=quality.read(folder/'rig-report.json')
    meta=dict(name=card['name'],height=card['height_cm']/100,heads=card['heads'],
              frame_count=rig['frames'],fps=rig['fps'],verified=True,hair=card['hair'],
              outfit=card['outfit'],painted=True,coat=outfit['jacket'] if outfit['state']=='on' else [],
              expected=outfit['visible'],expressions=report['morph_channels']>28)
    emit(folder,out or folder/'viewer.html',links,meta,'')


def emit(folder,out,links,meta,sculpt):
    def url(p):
        from urllib.parse import quote
        return quote(quality.label(p.resolve(),out.parent.resolve()),safe='/:')
    nav=''.join(f'<a href="{url(file)}">{html.escape(title)}</a>' for file,title in
                [(folder/'review.html','多视角审阅'),*links])
    data=base64.b64encode((folder/'character.glb').read_bytes()).decode('ascii')
    config=json.dumps(meta,ensure_ascii=False).replace('<',r'\u003c')
    runtime=inline((ASSETS/'three-atelier.min.js').read_text('utf8'))
    controls=inline((ASSETS/'turntable.js').read_text('utf8'))
    template=(ASSETS/'turntable.html').read_text('utf8')
    values=dict(NAV=nav,MODEL=data,SCULPT=sculpt,CONFIG=config,RUNTIME=runtime,CONTROLS=controls)
    rendered=re.sub(r'__([A-Z]+)__',lambda m:values[m[1]],template)
    with out.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(rendered)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    if (args.folder/'variant.json').exists():variant(args.folder,args.out)
    else:build(args.folder,args.out)
