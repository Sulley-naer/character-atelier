"""Validate an agent-authored design card. No Blender dependency."""
import re
from pathlib import Path

CHOICES = {
    'hair': ('cascade', 'bob', 'crop', 'buns'),
    'outfit': ('gown', 'pilot', 'sailor'),
    'pin': ('left', 'right', 'none', 'goggles'),
    'back': ('bow', 'plain'),
    'expression': ('smile', 'quiet'),
}
PALETTE = dict(hair='E57740', shadow='AD4229', highlight='FFAC59', eyes='AC4A16', iris_light='FFAC38',
               dress='FFF0DB', ribbon='30202A', accent='E87328', gold='F2AF51',
               boots='FFEDD4', skin='FFE1CE')
SCALES = {'head_scale':(.76,1.06), 'width_scale':(.90,1.20), 'leg_scale':(.85,1.55), 'eye_scale':(.88,1.1)}
IDENTITY = {
    'jaw': (.90, 1.30), 'chin': (.8, 1.45), 'nose': (.7, 1.45),
    'eye_gap': (.93, 1.07), 'eye_open': (.60, 1.08), 'eye_tilt': (-.016, .018),
    'brow_weight': (.75, 2), 'brow_angle': (-.02, .04), 'mouth_width': (.85, 1.32),
    'shoulders': (.94, 1.25), 'waist': (.94, 1.15), 'neck': (.94, 1.24)
}


# An omitted group preserves the legacy geometry. An empty group opts into
# the new construction with neutral offsets.
SCULPT = {
    'cheeks': (.89, 1.09), 'jaw_angle': (-1, 1), 'chin_depth': (-1, 1),
    'eye_level': (-.032, .032), 'iris': (.74, 1.1), 'lid_curve': (-1, 1),
    'bridge': (.55, 1.5), 'lip_height': (-.021, .021), 'smirk': (-.018, .018),
    'brow_lift': (-.022, .022)
}
PHYSIQUE = {
    'inseam': (.93, 1.07), 'pelvis': (.90, 1.15), 'ribcage': (.90, 1.16),
    'shoulder_drop': (-.09, .14), 'reach': (.93, 1.08), 'hands': (.90, 1.15),
    'upper_arm': (.88, 1.33), 'forearm': (.90, 1.26), 'thigh': (.90, 1.17),
    'calf': (.86, 1.21), 'stance': (.83, 1.48)
}


CONSTRUCTION = {
    'definition': (.65, 1.35), 'ease': (.8, 1.3), 'folds': (.5, 1.4),
    'volume': (.9, 1.15), 'flow': (.72, 1.28), 'part': (-.21, .21),
    'flare': (.90, 1.2)
}


# A relief block opts into multires sculpting and the matching hero details.
RELIEF = {
    'torso': (.60, 1.28), 'arms': (.66, 1.22), 'legs': (.65, 1.24),
    'hands': (.68, 1.22), 'nails': (.65, 1.18),
    'sleeve_fit': (.85, 1.14), 'crease': (.60, 1.32),
    'layering': (.72, 1.26), 'taper': (.78, 1.22)
}


# Explicitly opt in so older design cards still rebuild with the same guides.
FACE_FORM = {
    'brow_ridge': (.55,1.48), 'lid_rim': (.72,1.26), 'nose_wing': (.76,1.22),
    'lip_arch': (.53,1.55), 'upper_lip': (.69,1.24), 'lower_lip': (.68,1.23),
    'chin_pad': (.52,1.47)
}


PALM_FORM = {'arch': (.62, 1.24), 'pads': (.60, 1.25), 'lines': (.35, 1.2)}
DRAPE_FORM = {'pull': (-1., 1.), 'fan': (.6, 1.2), 'scallop': (.64, 1.22)}


GAZE_FORM = {
    'horizontal': (.72, 1.08), 'vertical': (.74, 1.09), 'catchlight': (.72, 1.)
}


BOOT_FORM = {
    'toe': (.83, 1.17), 'instep': (.87, 1.13),
    'shaft': (.86, 1.09), 'welt': (.74, 1.28)
}


SKIRT_FORM = {
    'release': (.72, 1.28), 'bias': (-1., 1.),
    'swell': (.72, 1.28), 'drop': (.58, 1.35)
}

TROUSER_FORM = {
    'knee': (.76, 1.26), 'crease': (.68, 1.35),
    'stack': (.70, 1.32), 'calf': (.60, 1.32)
}


SLEEVE_FORM = {
    'cap': (.64, 1.28), 'elbow': (.83, 1.13),
    'gather': (.67, 1.32), 'fullness': (.62, 1.37)
}


HAND_FORM = {
    'length': (.94, 1.08), 'fan': (.78, 1.17), 'cup': (.75, 1.22),
    'opposition': (.79, 1.17), 'nail_bed': (.84, 1.11)
}


BOB_LAYERS = {
    'graduation': (.68, 1.34), 'sweep': (-1., 1.),
    'separation': (.72, 1.24), 'temple': (.80, 1.18)
}


PORTRAIT = {
    'nose_tip': (.72,1.32), 'eye_depth': (.72,1.22), 'lip_volume': (.66,1.3),
    'cheek_plane': (.65,1.3), 'bob_turn': (.57,1.28)
}


SILHOUETTE = {
    'tie_height': (-1,1), 'swing': (-.84,.84), 'tail_length': (.72,1.25),
    'fan': (.78,1.25), 'bow': (.72,1.12), 'sleeve': (.76,1.25),
    'train': (.72,1.23), 'fringe': (-1,1)
}


def detail(group, data, limits):
    check_fields(data, limits, group)
    result = {}
    for key, (low, high) in limits.items():
        value = data.get(key, 0 if low < 0 else 1)
        require(type(value) in (int,float) and low <= value <= high,
                f'{group}.{key} range {low} to {high}')
        result[key] = value
    return result


def identity(values):
    check_fields(values, IDENTITY, 'identity')
    result = {}
    for key, (low, high) in IDENTITY.items():
        value = values.get(key, 0 if low < 0 else 1)
        require(type(value) in (int, float) and low <= value <= high,
                f'identity.{key} range {low} to {high}')
        result[key] = value
    return result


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
    require(isinstance(card,dict),'Expected a design card')
    style=card.get('style','chibi')
    require(style in ('anime','chibi'),'Unknown style')
    anime=style=='anime'
    choices=CHOICES if not anime else dict(hair=('long','bob','swept','pony','chignon'),outfit=('orbit','trousers','courier','haori','gi'),
        earrings=('drop','stud','none'),blush=('lines','none'),
        pin=('left','right','none'),expression=CHOICES['expression'])
    scales=SCALES if not anime else dict(heads=(6.8,8.0),height_cm=(150,195),width_scale=(.93,1.10),eye_scale=(.9,1.06))
    check_fields(card, [*choices,*(['identity','sculpt','physique','mark','construction','relief','silhouette','portrait','face_form','blink_mode','bob_layers','hand_form','sleeve_form','lower_form','boot_form','gaze_form','palm_form','drape_form'] if anime else []),'name','request','inferred','palette',*scales,'references','style'], 'design')
    result = {k:note(card.get(k),k) for k in ('name','request','inferred')}
    require(len(result['name'].encode()) <= 36, 'Use a short character name')
    result["style"]=style
    if anime:
        result['identity']=identity(card.get('identity',{}))
        if 'palm_form' in card:
            result['palm_form']=detail('palm_form',card['palm_form'],PALM_FORM)
            card={'hand_form':{},**card}
        if 'drape_form' in card:
            require(card.get('outfit','orbit') in ('orbit','haori'),'drape_form requires a skirt')
            result['drape_form']=detail('drape_form',card['drape_form'],DRAPE_FORM)
            card={'lower_form':{},**card}
        if 'boot_form' in card:
            result['boot_form']=detail('boot_form',card['boot_form'],BOOT_FORM)
            card={'lower_form':{},**card}
        if 'lower_form' in card:
            skirt=card.get('outfit','orbit') in ('orbit','haori')
            result['lower_form']=detail('lower_form',card['lower_form'],SKIRT_FORM if skirt else TROUSER_FORM)
            card={'relief':{},**card}
        if 'sleeve_form' in card:
            result['sleeve_form']=detail('sleeve_form',card['sleeve_form'],SLEEVE_FORM)
            card={'relief':{},**card}
        if 'hand_form' in card:
            result['hand_form']=detail('hand_form',card['hand_form'],HAND_FORM)
            card={'relief':{},**card}
        if 'bob_layers' in card:
            require(card.get('hair')=='bob','bob_layers requires the bob haircut')
            result['bob_layers']=detail('bob_layers',card['bob_layers'],BOB_LAYERS)
            card={'portrait':{},**card}
        if 'gaze_form' in card:
            result['gaze_form']=detail('gaze_form',card['gaze_form'],GAZE_FORM)
            card={'blink_mode':'occlusion',**card}
        if 'blink_mode' in card:
            require(card['blink_mode']=='occlusion','Unknown eyelid mode')
            result['blink_mode']='occlusion'
            card={'face_form':{},**card}
        if 'face_form' in card:
            result['face_form']=detail('face_form',card['face_form'],FACE_FORM)
            card={'portrait':{},**card}
        if 'portrait' in card:
            result['portrait']=detail('portrait',card['portrait'],PORTRAIT)
            card={'silhouette':{},**card}
        if ('silhouette' in card or card.get('hair') in ('pony','chignon')
                or card.get('outfit') in ('haori','gi')):
            result['silhouette']=detail('silhouette',card.get('silhouette',{}),SILHOUETTE)
            card={'relief':{},**card}
        if 'relief' in card:
            result['relief']=detail('relief',card['relief'],RELIEF)
            card={'construction':{},**card}
        if 'construction' in card:
            result['construction']=detail('construction',card['construction'],CONSTRUCTION)
            card={'physique':{},'sculpt':{},**card}
        for group,limits in [('sculpt',SCULPT),('physique',PHYSIQUE)]:
            if group in card:
                result[group]=detail(group,card[group],limits)
        if 'mark' in card or 'sculpt' in card:
            require('sculpt' in result,'mark requires sculpt')
            result['mark']=card.get('mark','none')
            require(result['mark'] in ('none','freckles','left','right'),'Invalid mark')
    for key, options in choices.items():
        default = 'plain' if key=='back' and result['outfit']!='gown' else options[0]
        v = card.get(key, default)
        require(v in options, f'{key} expected one of {options}')
        result[key] = v
    require(anime or result['outfit']=='gown' or result['back']=='plain','Back bow requires the gown')
    for key,(lo,hi) in scales.items():
        scale = card.get(key,{'height_cm':168,'heads':7.25}.get(key,1))
        require(type(scale) in (int,float) and lo<=scale<=hi, f'{key} range {lo} to {hi}')
        result[key] = scale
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
