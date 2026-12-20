"""Independently read Atelier clips and check the saved measurements, without Blender."""
import math
import struct

import construction_review
import layers
import rig_audit
import stage_checks
from quality import CORE_BLINK, read, require
from surface_review import read_glb

FRAMES = {str(i) for i in range(1, 50)}
VIEWS = {
    'perform': ['hero', 'calm', 'curious', 'blink', 'smile', 'focus', 'return', 'wave', 'flow'],
    'jacket': ['hero', 'front', 'back', 'wave', 'bust'],
    'edit': ['before-hero', 'hero', 'before-local', 'local', 'before-turn', 'turn'],
}


def number(x):
    return type(x) in (float, int) and math.isfinite(x)


def positive(x):
    return type(x) is int and x > 0


def floats(doc, data, index, count):
    """Read a scalar FLOAT accessor in a Blender-exported GLB, respecting byte offsets."""
    a = doc['accessors'][index]
    require(a['type'] == 'SCALAR' and a['componentType'] == 5126 and a['count'] == count
            and not a.get('normalized') and 'sparse' not in a, 'Unexpected animation accessor')
    view = doc['bufferViews'][a['bufferView']]
    offset = a.get('byteOffset', 0)
    start = view.get('byteOffset', 0)
    require(view['buffer'] == 0 and view.get('byteStride', 4) == 4 and 0 <= start
            and 0 <= offset <= view['byteLength'] - 4 * count
            and start + view['byteLength'] <= len(data), 'Missing animation samples')
    values = struct.unpack_from('<' + str(count) + 'f', data, start + offset)
    require(all(map(math.isfinite, values)), 'Invalid animation values')
    return values


def knee_tracks(doc,data,sampler,keys,fps):
    count=doc['accessors'][sampler['input']]['count']
    require(count in (2,49) and sampler.get('interpolation','LINEAR')=='LINEAR',
            'Unexpected knee sampling')
    times=floats(doc,data,sampler['input'],count)
    samples=floats(doc,data,sampler['output'],count*2)
    frames=(1,49) if count==2 else range(1,50)
    require(all(abs(t*fps-i)<.0001 for i,t in zip(frames,times)) and not any(samples),
            'Unexpected knee activation during greeting')
    return {'SM_Trousers/'+key:[0.]*49 for key in keys}


def clip(path, rig, visible=None):
    """Return per-mesh weight samples from the actual exchange file, including blink."""
    doc, data = read_glb(path)
    require(len(doc['animations']) == len(doc['skins']) == 1, 'Expected one animation and skin')
    joints = doc['skins'][0]['joints']
    require(len(joints) == len(set(joints)) == rig['bones'], 'Unexpected joint count')
    targets = {}
    names = set()
    for idx, node in enumerate(doc['nodes']):
        if 'mesh' not in node:
            continue
        name = node['name'].removeprefix('Geo_') if node['name'].startswith('Geo_SM_') else node['name']
        require(name not in names and node.get('skin') == 0, 'Duplicate or unbound mesh ' + name)
        names.add(name)
        mesh = doc['meshes'][node['mesh']]
        keys = mesh.get('extras', {}).get('targetNames', [])
        require(len(keys) == len(set(keys)) == len(mesh.get('weights', []))
                and all(len(p.get('targets', [])) == len(keys) for p in mesh['primitives']),
                'Incomplete morph targets ' + name)
        if keys:
            targets[idx] = (name, keys)
    require(len(names) == rig['skinned_meshes'] and (visible is None or names == set(visible)),
            'GLB visibility does not match the rig')
    result = {}
    clip_data = doc['animations'][0]
    for channel in clip_data['channels']:
        target = channel['target']
        if target['path'] != 'weights':
            continue
        require(target['node'] in targets, 'Duplicated or unexpected weight channel')
        name, keys = targets.pop(target['node'])
        sampler = clip_data['samplers'][channel['sampler']]
        # Blender collapses a dormant pair of FK knee correctives to the
        # endpoints of the greeting. Never relax any expressive channel.
        if name=='SM_Trousers' and set(keys)=={'KneeFlex.L','KneeFlex.R'}:
            result.update(knee_tracks(doc,data,sampler,keys,rig['fps']))
            continue
        times = floats(doc, data, sampler['input'], 49)
        require(sampler.get('interpolation', 'LINEAR') == 'LINEAR'
                and all(abs(t * rig['fps'] - i) < .0001 for i, t in enumerate(times, 1)),
                'Unexpected weight key times for ' + name)
        samples = floats(doc, data, sampler['output'], len(keys) * 49)
        for j, k in enumerate(keys):
            values = samples[j::len(keys)]
            require(abs(values[0] - values[-1]) < .000002, 'Missing return to rest ' + name)
            result[name + '/' + k] = values
    require(not targets and len(result) == rig['morph_channels'], 'Missing animated morphs')
    blink = {k[:-6]: v for k, v in result.items() if k.endswith('/Blink')}
    require(CORE_BLINK <= blink.keys() and all(
        all(abs(v[i] - expected) < .000002 for i, expected in ((0, 0), (18, 1), (48, 0)))
        and all(abs(a-b) < .000002 for a, b in zip(v, blink['SM_Eye.L']))
        for v in blink.values()), 'Incomplete blink or unsynchronised eye layers')
    from face_review import correctives
    correctives(result)
    from gaze_review import verify_tracks
    verify_tracks(result,required='gaze' in rig.get('surfaces',{}))
    return result


def audit_rig(rig, anime=True):
    """Recheck the underlying error bounds. The status string alone is insufficient."""
    skin = rig['skin']
    require(rig['status'] == 'pass' and rig['errors'] == [] and rig['frames'] == 49
            and rig['bones'] == (52 if anime else 22) and positive(rig['skinned_meshes'])
            and positive(rig['morph_channels']) and number(rig['fps']) and rig['fps'] > 0
            and rig['tolerance'] == .0005 and set(rig['max_abs_delta']) == {'rest', 'pose', 'morph'}
            and all(number(v['error']) and 0 <= v['error'] <= .0005
                    for v in rig['max_abs_delta'].values())
            and skin['position_tolerance'] == rig_audit.POSITION_EPS
            and skin['weight_tolerance'] == rig_audit.WEIGHT_EPS
            and positive(skin['source_vertices']) and positive(skin['imported_vertices'])
            and skin['mismatched_meshes'] == {}, 'Invalid rig or skin audit')
    if anime:
        s = rig['surfaces']
        require(s['status'] == 'pass' and s['weighted_finger_bones'] == 30
                and s['blender'] == rig['blender'] and s['frames'] == 49
                and s['skinned_meshes'] == rig['skinned_meshes']
                and s['vertices_per_frame'] == skin['source_vertices'] and s['tolerance_m'] == .00001
                and number(s['max_observed_distance_m']) and 0 <= s['max_observed_distance_m'] <= .00001,
                'Incomplete per-frame deformation or finger check')


def high_check(high):
    require(positive(high['vertices']) and high['tolerance_mm'] == .005
            and number(high['max_mm']) and 0 <= high['max_mm'] <= .005, 'High sculpt changed')


def contacts(data, high):
    require(data['status'] == 'pass' and data['errors'] == [] and data['frames'].keys() == FRAMES,
            'Missing or failed contact frames')
    first = data['frames']['1']
    for key, row in data['frames'].items():
        detail = row['high']
        distance = detail['motion_mm']
        require(row['hits'] == [] and positive(row['meshes']) and row['meshes'] == first['meshes']
                and positive(row['pairs']) and row['pairs'] == first['pairs']
                and construction_review.seams_ok(row['armholes']) and detail['hits'] == []
                and detail['self_checked'] is True and positive(detail['pairs'])
                and detail['pairs'] == row['meshes'] - 1 and detail['vertices'] == high['vertices']
                and number(distance) and distance >= 0
                and (key != '1' or distance == 0) and (key != '23' or distance > 1)
                and (key != '49' or distance <= .01), 'Failed contact, seam or return at frame ' + key)


def performance(data, plan, tracks, report, *, sleeves=False, knees=False):
    targets, curves = plan['targets'], plan['curves']
    core = {'SM_Mouth', 'SM_Lip', 'SM_Brow.L', 'SM_Brow.R', 'SM_Face'}
    face = {'Smile', 'Curious', 'Focus'}
    require(data['channels'].keys() == targets.keys() and report['contacts'] == 'pass'
            and face | {'WispLeft', 'WispRight'} <= targets.keys()
            and set(curves) == face | {'Lock', 'Wisp', 'Hem'}
            and number(plan['gain']) and .1 <= plan['gain'] <= 1, 'Incomplete performance')
    require(all(len(v) == 49 and all(map(number, v)) and v[0] == v[-1] == 0
                for v in curves.values()), 'Missing or invalid curve samples')
    expected, objects = set(), set()
    for channel, names in targets.items():
        require(names and len(names) == len(set(names)), 'Duplicate performance mesh')
        if channel in face:
            require(core <= set(names), 'Missing expression parts')
        else:
            group = channel.removesuffix('Left').removesuffix('Right')
            require(group in ('Wisp', 'Lock', 'Hem') and targets.get(group+'Left') == names
                    and targets.get(group+'Right') == names, 'Unpaired motion')
        weights = stage_checks.weights(curves, channel)
        peak = data['channels'][channel]
        require(0 <= min(weights) and .001 < max(weights) <= 1
                and peak['objects'] == len(names) and peak['frame'] == weights.index(max(weights)) + 1
                and number(peak['peak_mm']) and peak['peak_mm'] > .001, 'Invalid motion peak ' + channel)
        for name in names:
            k = name + '/' + channel
            require(k in tracks and all(abs(a-b) < .000002 for a, b in zip(tracks[k], weights)),
                    'GLB differs from motion plan ' + k)
            expected.add(k)
            objects.add(name)
    from face_review import correctives
    from sleeve_review import CHANNEL
    original=correctives(tracks)
    if sleeves:
        require(CHANNEL in tracks,'Missing sleeve corrective')
        original=original|{CHANNEL}
    if knees:
        from lower_review import KNEES
        require(KNEES<=tracks.keys(),'Missing knee correctives')
        original=original|KNEES
    require(expected == {k for k in tracks if not k.endswith('/Blink')}-original
            and report['new_channels'] == len(expected) and report['modified_meshes'] == len(objects),
            'Motion count or targets changed')


def outfit(info):
    require(info['state'] in ('on', 'off') and all(
        info[k] == sorted(set(info[k])) for k in ('jacket', 'visible', 'complete')),
        'Duplicated parts or invalid jacket state')
    layers.validate(set(info['complete']), set(info['jacket']), set(info['visible']), info['state'] == 'off')


def variant(folder, report, painted, rig, evidence):
    audit_rig(rig)
    card=read(folder/'design.json')
    if 'gaze_form' in card:
        import gaze_review
        require(gaze_review.exchange_ok(rig),'Missing gaze subframe comparison')
    if card.get('blink_mode')=='occlusion':
        import occlusion_review
        require(occlusion_review.exchange_ok(rig),'Missing eye subframe comparison')
    look = painted['outfit']
    outfit(look)
    tracks = clip(folder/'character.glb', rig, look['visible'])
    if 'boot_form' in card:
        import boot_review
        require(boot_review.exchange_ok(rig),'Variant lost independent boot movement')
    if 'sleeve_form' in card:
        from sleeve_review import CHANNEL
        require((CHANNEL in tracks)==(look['state']=='on'),'Sleeve motion and jacket visibility disagree')
    require(rig['morph_channels'] == report['morph_channels'] and
            rig['skin']['imported_vertices'] == report['paint']['uv_vertices'], 'GLB totals changed')
    high = read(folder/'high-error.json')
    high_check(high)
    op = report['operation']
    require(report.get('high', high) == high, 'Inconsistent high sculpt data')
    views = VIEWS.get(op, VIEWS['edit'])
    if op == 'perform':
        data = read(folder/'contacts.json')
        plan = read(folder/'performance.json')
        contacts(data, high)
        if 'lower_form' in card and card['outfit'] in ('orbit','haori'):
            import lower_review
            require(lower_review.motion_ok(data.get('lower_motion'),card['outfit']),
                    'Missing or failed hem motion evidence')
        if 'face_form' in card:
            import face_review
            require(not face_review.stroke_issues(data.get('strokes'))
                    and all('SM_Nose' in plan['targets'][k] for k in ('Smile','Curious','Focus')),
                    'Missing or failed facial attachment')
        performance(data, plan, tracks, report,sleeves='sleeve_form' in card,
                    knees='lower_form' in card and card['outfit'] not in ('orbit','haori'))
        if 'HemLeft' in plan['targets']:
            views = views + ['flutter']
    elif op == 'jacket':
        switch = read(folder/'switch.json')
        before = switch['before']
        outfit(before)
        require(switch['after'] == look and look['state'] == report['state'] != before['state']
                and before['complete'] == look['complete'] and before['jacket'] == look['jacket']
                and report['jacket'] == len(look['jacket']), 'Unexpected jacket membership or state')
    else:
        edit = read(folder/'review.json')
        value = edit['roughness']
        require(edit['field_check'] == 'pass' and edit['candidate_hash'] == evidence['candidate.blend']
                and edit['source_hash'] == report['source_sha256'] and number(value) and 0 <= value <= 1
                and edit['target'] == report['target'] and type(edit['slot']) is int
                and edit['slot'] == report['slot'] >= 0 and edit['target'] in look['visible']
                and any(abs(v - value) < .000002 for _, v in painted['expected'][edit['target']]),
                'Missing local edit evidence')
        if 'difference.json' in evidence:
            delta = read(folder/'difference.json')['local']
            require(positive(delta['above_002']) and delta['above_002'] <= delta['changed'] <= delta['pixels'],
                    'Missing local comparison')
    require(report['views'] == views or (op in ('perform','jacket') and report['views'] == []),
            'Incomplete variation views')
