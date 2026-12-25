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


def boot_config(card,meta):
    if 'gaze_form' in card:
        from gaze import LAYERS
        meta['gaze']=sorted(LAYERS)
    if 'boot_form' in card:
        from boot_review import NAMES
        meta['boots']=sorted(NAMES)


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
    boot_config(card,meta)
    emit(folder,out,links,meta,sculpt)


def has_expressions(doc):
    keys={k for mesh in doc['meshes'] for k in mesh.get('extras',{}).get('targetNames',[])}
    return {'Smile','Focus','Curious'}<=keys


def variant(folder, out=None, links=()):
    folder=folder.resolve()
    from surface_review import read_glb
    report,outfit=quality.verified_variant(folder)
    card=quality.read(folder/'design.json')
    rig=quality.read(folder/'rig-report.json')
    meta=dict(name=card['name'],height=card['height_cm']/100,heads=card['heads'],
              frame_count=rig['frames'],fps=rig['fps'],verified=True,hair=card['hair'],
              outfit=card['outfit'],painted=True,coat=outfit['jacket'] if outfit['state']=='on' else [],
              expected=outfit['visible'],expressions=has_expressions(read_glb(folder/'character.glb')[0]))
    boot_config(card,meta)
    emit(folder,out or folder/'viewer.html',links,meta,'')


def delivery_config(folder, card, clay, rig, painted):
    """Preview the exact portable GLB without linking outside its delivery directory."""
    from surface_review import read_glb
    doc,_=read_glb(folder/'character.glb')
    names=[node['name'].removeprefix('Geo_') for node in doc['nodes'] if 'mesh' in node]
    q=card['style']=='chibi'
    face=clay['views']['face']
    height=clay['span'][2] if q else card['height_cm']/100
    meta=dict(name=card['name'],height=height,heads=height/(face['ortho_scale']/1.75) if q else card['heads'],
              frame_count=rig['frames'],fps=rig['fps'],verified=True,hair=card['hair'],outfit=card['outfit'],
              painted=True,expressions=has_expressions(doc),expected=names,coat=[],
              simple=not painted,chibi=q,faceCenter=face['target'][2],faceScale=face['ortho_scale'])
    if painted and painted['outfit']['state']=='on':
        meta['coat']=painted['outfit']['jacket']
    boot_config(card,meta)
    return meta


def developed(folder, out=None, links=()):
    """Preview the audited colour candidate before a performance or delivery exists."""
    folder=folder.resolve()
    state=quality.state(folder)
    snap=quality.read(folder/'quality.json')
    quality.require(snap.get('prior') and 'design.json' in snap['evidence']
                    and state['technical']=='pass' and state['evidence_ready'],
                    'Use a developed and audited candidate')
    parent=folder/snap['prior']['folder']
    card=quality.read(folder/'design.json')
    clay=quality.read(parent/'clay.json')
    rig=quality.read(folder/'rig-report.json')
    meta=delivery_config(folder,card,clay,rig,None)
    # Jacket membership is only verified after a stage or delivery inventory.
    meta['simple']='construction' not in card
    emit(folder,out or folder/'viewer.html',links,meta,'')


def delivery(folder,card,clay,rig,painted):
    meta=delivery_config(folder,card,clay,rig,painted)
    emit(folder,folder/'viewer.html',(),meta,'',home='index.html')


def render(folder,out,links,meta,sculpt,home='review.html',legacy=False,studio=True,room=True):
    def url(p):
        from urllib.parse import quote
        return quote(quality.label(p.resolve(),out.parent.resolve()),safe='/:')
    nav=''.join(f'<a href="{url(file)}">{html.escape(title)}</a>' for file,title in
                [(folder/home,'多视角审阅' if home=='review.html' else '返回交付页'),*links])
    data=base64.b64encode((folder/'character.glb').read_bytes()).decode('ascii')
    config=json.dumps(meta,ensure_ascii=False).replace('<',r'\u003c')
    runtime=inline((ASSETS/'three-atelier.min.js').read_text('utf8'))
    # Verification reproduces earlier deposited pages byte-for-byte.
    active=room and studio and not legacy
    script='turntable.js' if active or meta.get('boots') or meta.get('gaze') else 'turntable-16.js'
    controls=inline((ASSETS/script).read_text('utf8'))
    template=(ASSETS/'turntable.html').read_text('utf8')
    if not legacy:
        template=template.replace('</style>',(ASSETS/'pearl.css').read_text('utf8')+'</style>')
    if meta.get('boots'):
        template=template.replace('<button id="jacket"', '<button data-part="boots">双靴</button><button id="jacket"')
        panel=(ASSETS/'boot-panel.html').read_text('utf8')
        template=template.replace('<div id="pair"',panel+'<div id="pair"')
    if meta.get('gaze'):
        # Prior deliveries are compared byte-for-byte. Keep their templates
        # unchanged and require each v1.8 insertion point exactly once.
        def once(text,anchor,value):
            if text.count(anchor)!=1:
                raise ValueError('Unexpected turntable template at '+anchor.strip())
            return text.replace(anchor,value)
        panel=(ASSETS/'gaze-panel.html').read_text('utf8')
        template=once(template,'<div class="controls" id="motion">',panel+'<div class="controls" id="motion">')
        extra=inline((ASSETS/'gaze-panel.js').read_text('utf8'))
        hook='    function seek(seconds){'
        controls=once(controls,hook,extra+'\n'+hook+'\n      restoreLook();')
        controls=once(controls,'      mixer.setTime(Math.fround(start+t));','      mixer.setTime(Math.fround(start+t));gazeReadout();')
        controls=once(controls,'      playing=on;', '      if(on&&returnTime!==null)seek(returnTime);\n      playing=on;')
        controls=once(controls,'if(config.boots&&!config.painted)', 'if((config.boots||config.gaze)&&!config.painted)')
        controls=once(controls,"      $('#motion').hidden=want||boots;", "      gazePanel.hidden=want||boots;$('#motion').hidden=want||boots;")
        controls=once(controls,"'Halo','Fleck0'", "'UpperRim','LowerRim','Halo','Fleck0'")
        controls=once(controls,"extent=1.81*unit;width=1.45*unit","extent=1.29*unit;width=1.14*unit")
    # Keep 1.8.2 and earlier pages reproducible for manifest verification.
    room_html=''
    if active:
        import review_room
        source=None if home=='index.html' else review_room.reference_folder(folder)
        template,controls,room_html=review_room.attach_model(
            template,controls,meta,quality.digest(folder/'character.glb'),source,out.parent.resolve())
    elif studio and not legacy:
        layout=(ASSETS/'studio.html').read_text('utf8')
        template=template.replace('</body>',layout+'</body>')
    values=dict(ROOM=room_html,NAV=nav,MODEL=data,SCULPT=sculpt,CONFIG=config,RUNTIME=runtime,CONTROLS=controls)
    return re.sub(r'__([A-Z]+)__',lambda m:values[m[1]],template)


def emit(folder,out,links,meta,sculpt,home='review.html'):
    rendered=render(folder,out,links,meta,sculpt,home)
    with out.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(rendered)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    if (args.folder/'variant.json').exists():variant(args.folder,args.out)
    elif quality.read(args.folder/'quality.json').get('prior'):developed(args.folder,args.out)
    else:build(args.folder,args.out)
