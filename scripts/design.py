"""Validate an agent-authored design card. No Blender dependency."""
import re
from pathlib import Path

CHOICES = {
    'hair': ('cascade', 'bob'),
    'pin': ('left', 'right', 'none'),
    'back': ('bow', 'plain'),
    'expression': ('smile', 'quiet'),
}
PALETTE = dict(hair='E57740', shadow='AD4229', highlight='FFAC59', eyes='AC4A16',
               dress='FFF0DB', ribbon='30202A', accent='E87328', gold='F2AF51',
               boots='FFEDD4', skin='FFE1CE')
VIEWS = ('front', 'side', 'back', 'sheet')


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def check_fields(data, allowed, where):
    require(isinstance(data, dict), where+' must be an object')
    extra = set(data) - set(allowed)
    require(not extra, f'{where} unknown fields {sorted(extra)}')


def note(s, name):
    require(isinstance(s, str) and 0 < len(s.strip()) <= 2000, name+' must be non-empty text')
    return s.strip()


def reference(data, folder):
    check_fields(data, ('file','observed','samples'), 'reference')
    source = note(data.get('file'), 'reference file')
    path = (folder / source).resolve(strict=True)
    require(path.is_file() and path.suffix.lower() in ('.png','.jpg','.jpeg')
            and 0 < path.stat().st_size <= 32*1024**2, 'Use a local PNG or JPEG up to 32 MiB')
    points = data.get('samples', {})
    check_fields(points, PALETTE, 'samples')
    for role, xy in points.items():
        require(isinstance(xy, list) and len(xy)==2 and
                all(type(v) in (int,float) and 0<=v<=1 for v in xy), 'Invalid point '+role)
    return dict(file=str(path), observed=note(data.get('observed'), 'observed'), samples=points)


def validate(card, folder=Path('.')):
    check_fields(card, [*CHOICES,'name','request','inferred','palette','eye_scale','references'], 'design')
    result = {k:note(card.get(k),k) for k in ('name','request','inferred')}
    require(len(result['name'].encode()) <= 36, 'Use a short character name')
    for key, options in CHOICES.items():
        v = card.get(key, options[0])
        require(v in options, f'{key} expected one of {options}')
        result[key] = v
    scale = card.get('eye_scale',1)
    require(type(scale) in (int,float) and .88<=scale<=1.1, 'eye_scale range 0.88 to 1.10')
    result['eye_scale'] = scale
    palette = card.get('palette',{})
    check_fields(palette, PALETTE, 'palette')
    for k, color in palette.items():
        require(type(color) is str and re.fullmatch('[0-9a-fA-F]{6}',color), 'Expected RRGGBB for '+k)
    result['palette'] = {**PALETTE, **palette}
    refs = card.get('references',{})
    check_fields(refs,VIEWS,'references')
    result['references'] = {}
    claimed = set(palette)
    for view, spec in refs.items():
        ref = reference(spec,folder)
        require(not claimed.intersection(ref['samples']), 'More than one source for a color role')
        claimed.update(ref['samples'])
        result['references'][view] = ref
    return result


def rebuild_card(resolved):
    """Freeze the final colors without carrying over image paths or sampling instructions."""
    return validate({k:v for k,v in resolved.items() if k != 'references'})
