"""Shared, offline single-character preview. Gallery evidence stays available below it."""
from urllib.parse import quote
import json
from pathlib import Path
import re

ASSETS = Path(__file__).resolve().parents[1] / 'assets'


def originals(folder, base):
    """Verify the archived art and link it without duplicating large images in the page."""
    import quality
    board = folder / 'three-view.json'
    if not board.is_file() or board.is_symlink():
        return {}
    record = json.loads(board.read_text(encoding='utf8'))
    result = {}
    for role in ('front', 'side', 'back', 'sheet'):
        name = record.get('files', {}).get(role)
        if not name:
            continue
        if not re.fullmatch(r'original-' + role + r'\.(?:png|jpe?g)', name):
            raise ValueError('Invalid local reference name')
        source = folder / name
        if source.is_symlink() or not source.is_file() or source.stat().st_size > 32*1024*1024:
            raise ValueError('Missing or unsafe reference: ' + role)
        if quality.digest(source) != record['originals'].get(role):
            raise ValueError('Changed reference: ' + role)
        result[role] = quote(quality.label(source, base), safe='/:')
    return result


def component(options):
    def asset(ext):
        return (ASSETS / ('review-room.' + ext)).read_text(encoding='utf8')
    data = json.dumps(options, ensure_ascii=False, sort_keys=True, allow_nan=False).replace('<', r'\u003c')
    return ('<style>'+asset('css')+'</style>'+asset('html')+
            '<script id="review-settings" type="application/json">'+data+'</script>'+
            '<script>'+asset('js')+'</script>')


def attach_model(template, controls, meta, fingerprint, source, base):
    """Keep the checked GLB player and attach controls inside its existing closure."""
    options = dict(name=meta.get('name', ''), model=True, painted=bool(meta.get('painted')),
                   revision=fingerprint, refs=originals(source, base) if source else {})
    hook = "    document.body.classList.add('ready');"
    marker = '<script>__CONTROLS__</script>'
    anchors = (hook, '    function updateMeshes(){', '        o.material=!config.painted', "closest('button,input,a')")
    if any(controls.count(key) != 1 for key in anchors) or template.count(marker) != 1:
        raise ValueError('Unexpected preview template')
    adapter = (ASSETS/'review-3d.js').read_text(encoding='utf8')
    controls = controls.replace(hook, hook+'\n'+adapter)
    controls = controls.replace('    function updateMeshes(){', '    let hairOff=false;\n    function updateMeshes(){')
    controls = controls.replace('        o.material=!config.painted',
                                "        if(part==='all' && hairOff && layer==='hair')o.visible=false;\n        o.material=!config.painted")
    controls = controls.replace("closest('button,input,a')", "closest('button,input,a,textarea,dialog')")
    # Template expansion is done by viewer.render, never interpolate user data twice.
    template = re.sub(r'<style>.*?</style>', '', template, count=1, flags=re.S)
    template = template.replace('img-src data: blob:', "img-src 'self' file: data: blob:")
    return template.replace(marker, '__ROOM__'+marker), controls, component(options)


def still(page, name, groups, labels, revision, viewer=None, source=None, base=None, refs=None):
    """Present real rendered views only. Keep the original report intact and reachable."""
    options = dict(name=name, model=False, revision=revision, viewer=viewer,
                   groups=groups, labels={k: labels[k][0] for g in groups.values() for k in g},
                   refs=originals(source, base) if source else (refs or {}))
    pos = page.rindex('</html>')
    return page[:pos].rstrip().removesuffix('</body>') + component(options) + '</body></html>'


def gallery(page, folder, entry, labels, base):
    import quality
    parent = reference_folder(folder)
    groups = {'white' if entry['clay'] else 'colour': entry['views']}
    return still(page, entry['name'], groups, labels, quality.digest(folder/'report.json'),
                 entry['viewer'], parent, base)


def reference_folder(folder):
    snap = folder/'quality.json'
    if snap.is_file() and not snap.is_symlink():
        prior = json.loads(snap.read_text(encoding='utf8')).get('prior')
        if prior:
            return (folder/prior['folder']).resolve()
    return folder


def handoff(page, meta, labels):
    groups = {g: {k: 'views/'+g+'/'+k+'.png' for k in keys}
              for g, keys in meta['views'].items()}
    # Never add loose original art to portable packages. Allow a local, temporary comparison.
    return still(page.replace("img-src 'self' file:;", "img-src 'self' file: blob: data:;"),
                 meta['name'], groups, labels, meta['head'], 'viewer.html')


def standalone(name, mode, views, refs, out):
    """Use the same layout for local renders from hand-edited or custom assets."""
    import hashlib
    import gallery as book
    import quality
    out = out.resolve()
    if out.suffix.lower() != '.html' or out.is_relative_to(ASSETS.parent):
        raise ValueError('Choose a new .html outside the skill')
    fingerprint = hashlib.sha256()
    def image_paths(items, allowed):
        paths = {}
        for value in items:
            key, sep, filename = value.partition('=')
            if not sep or key not in allowed or key in paths:
                raise ValueError('Unknown or repeated view: ' + key)
            path = Path(filename).resolve(strict=True)
            if not path.is_file() or path.suffix.lower() not in ('.jpg','.jpeg','.png','.webp'):
                raise ValueError('Expected a local image')
            paths[key] = quote(quality.label(path, out.parent), safe='/:')
            fingerprint.update((key+'='+quality.digest(path)).encode())
        return paths
    shots = image_paths(views, book.LABELS)
    if not shots or mode not in ('white','colour'):
        raise ValueError('Select actual views and their stage')
    art = image_paths(refs, ('front','side','back','sheet'))
    page = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>角色审阅室</title></head><body></body></html>')
    result = still(page,name,{mode:shots},book.LABELS,fingerprint.hexdigest(),refs=art)
    with out.open('x',encoding='utf8',newline='\n') as f:
        f.write(result)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=standalone.__doc__)
    parser.add_argument('--name', required=True)
    parser.add_argument('--mode', choices=['white','colour'], required=True)
    parser.add_argument('--view', action='append', required=True, metavar='VIEW=IMAGE')
    parser.add_argument('--ref', action='append', default=[], metavar='ROLE=IMAGE')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    standalone(args.name, args.mode, args.view, args.ref, args.out)
