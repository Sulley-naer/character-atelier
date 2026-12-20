"""Optional local HairMesh adapter. Keep editable guides separate from skinned meshes."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
SCHEMA = 'atelier-hair-1'
ADDON = 'bl_ext.user_default.hairmesh'
VERSION = '1.2.0'


def add_parser(sub):
    p = sub.add_parser('hairmesh', help='Build editable HairMesh locks or rebake a .hairmesh project')
    p.add_argument('source', type=Path, help='Paired world-space edges (.json), or trusted .hairmesh')
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--head-blend', type=Path, help='Optional reference on a new guide card only')
    p.add_argument('--head-object', help='Mesh to copy without its rig, modifiers or materials')
    p.add_argument('--head-min-z', type=float, help='Keep only reference faces above this world Z in metres')
    p.add_argument('--scale', type=float, help='Metres per project unit for an imported .hairmesh')
    p.add_argument('--bind', type=Path, help='Optional joint mapping JSON used with --target')
    p.add_argument('--target', type=Path, help='Existing rest-pose .blend. Output is a new rigged copy.')
    q = sub.add_parser('haircheck', help='Sample lock intersections in a posed or animated Blender copy')
    q.add_argument('source', type=Path, help='A .blend with the generated hair collection')
    q.add_argument('--out', type=Path, required=True)
    q.add_argument('--frames', nargs='+', type=int, required=True)
    q.add_argument('--against', action='append', required=True, help='Exact mesh object name, repeatable')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(p):
    with open(p, 'rb') as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest()


def number(v, lo, hi):
    return type(v) in (int, float) and lo <= v <= hi and math.isfinite(v)


def label(x):
    return (type(x) is str and 0 < len(x.encode()) <= 42 and x == x.strip()
            and x.isprintable() and not any(c in x for c in '/\\:'))


def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def validate(card):
    require(isinstance(card, dict) and card.keys() == {'schema', 'name', 'step_mm', 'locks'}
            and card['schema'] == SCHEMA and label(card['name'])
            and number(card['step_mm'], 1, 40), 'Invalid guide card or sampling step')
    locks = card['locks']
    require(isinstance(locks, list) and 1 <= len(locks) <= 256, 'Provide 1 to 256 locks')
    names = set()
    for row in locks:
        require(isinstance(row, dict) and row.keys() == {'name', 'left', 'right', 'segments', 'bulge'}
                and label(row['name']) and row['name'] not in names, 'Invalid or duplicate lock')
        names.add(row['name'])
        require(type(row['segments']) is int and 2 <= row['segments'] <= 16
                and number(row['bulge'], .015, .65), 'Invalid width segmentation or bulge')
        a, b = row['left'], row['right']
        require(isinstance(a, list) and isinstance(b, list) and 3 <= len(a) == len(b) <= 128,
                'Use paired anchors of the same length, root to tip')
        for edge in (a, b):
            require(all(isinstance(p, list) and len(p) == 3 and all(number(x, -20, 20) for x in p)
                        for p in edge), 'Use finite XYZ triples in metres')
            steps = [math.dist(p, q) for p, q in zip(edge, edge[1:])]
            require(min(steps) >= .00001 and sum(steps) <= 8, 'Repeated anchor or implausible scale')
        widths = [math.dist(p, q) for p, q in zip(a, b)]
        require(min(widths) >= .0001 and max(widths) <= .5, 'Invalid width, keep a narrow open tip')
        for i in range(1, len(a)):
            dot = sum((u-v)*(x-y) for u,v,x,y in zip(a[i], b[i], a[i-1], b[i-1]))
            require(dot > 0, 'Opposite edge directions. Add an intermediate pair before twisting.')
    return card


def binding(data):
    require(isinstance(data, dict) and data.keys() == {'rig', 'chains'} and label(data['rig'])
            and isinstance(data['chains'], dict) and data['chains'], 'Supply rig and chains')
    for key, rows in data['chains'].items():
        require(label(key) and isinstance(rows, list) and 1 <= len(rows) <= 24, 'Invalid lock mapping')
        last = -1
        for row in rows:
            require(isinstance(row, list) and len(row) == 2 and number(row[0], 0, 1)
                    and row[0] > last and label(row[1]), 'Use increasing pairs of length fraction and bone name')
            last = row[0]
    return data


def weights(rows, t):
    if t <= rows[0][0]:
        return {rows[0][1]: 1.}
    for (a, left), (b, right) in zip(rows, rows[1:]):
        if t <= b:
            if left == right:
                return {left: 1.}
            u = (t-a)/(b-a)
            u = u*u*(3-2*u)
            return {n: w for n, w in ((left, 1-u), (right, u)) if w > 0}
    return {rows[-1][1]: 1.}


def worker(exe, mode, job):
    cmd = [exe, '-b', '--factory-startup', '--disable-autoexec', '-t', '8']
    if mode in ('guides', 'build'):
        cmd.extend(['--addons', ADDON])
    cmd.extend(['--python-exit-code', '1', '-P', str(HERE/'hair_worker.py'), '--', mode, str(job)])
    log = job.parent/'workers.log'
    with log.open('ab') as stream:
        result = subprocess.run(cmd, stdout=stream, stderr=subprocess.STDOUT, timeout=1200)
    if result.returncode:
        raise RuntimeError(log.read_text('utf8', errors='replace')[-1600:])


def samples(frames, against):
    require(1 <= len(frames) <= 256 and len(set(frames)) == len(frames)
            and all(type(f) is int and -1048574 <= f <= 1048574 for f in frames),
            'Specify 1 to 256 unique integer frames')
    require(1 <= len(against) <= 128 and len(set(against)) == len(against)
            and all(type(n) is str and n.strip() for n in against), 'Provide distinct mesh object names')


def run(args, exe):
    out = args.out.resolve()
    require(not out.exists() and not out.is_relative_to(HERE.parent), 'Choose a fresh external folder')
    src = args.source.resolve(strict=True)
    if args.cmd == 'haircheck':
        require(src.suffix.lower() == '.blend', 'Check a posed .blend copy')
        samples(args.frames, args.against)
        before = digest(src)
        out.mkdir(parents=True)
        job = out/'job.json'
        job.write_text(json.dumps(dict(source=str(src), frames=args.frames, against=args.against)), 'utf8')
        worker(exe, 'contacts', job)
        require(before == digest(src), 'Input changed during contact test')
        result = read(out/'contacts.json')
        require(list(result['samples']) == list(map(str, args.frames)), 'Incomplete sample list')
        job.unlink()
        result.update(input_sha256=before, visual='pending')
        (out/'hair-check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf8')
        print(json.dumps(result, ensure_ascii=False, indent=2))
        require(result['technical'] == 'pass', 'Contacts detected. Inspect hair-check.json before proceeding.')
        return
    card = src.suffix.lower() == '.json'
    require(card or src.suffix.lower() == '.hairmesh', 'Expected a JSON card or .hairmesh file')
    if card:
        validate(read(src))
    require(bool(args.head_blend) == bool(args.head_object) and (card or not args.head_blend),
            'Use --head-blend and --head-object together with a JSON card')
    require(args.head_min_z is None or (args.head_blend and number(args.head_min_z, -20, 20)),
            'Head crop needs an explicit head mesh')
    require(args.scale is None or (not card and number(args.scale, 1e-6, 100)),
            'Use --scale only for imports')
    require(bool(args.target) == bool(args.bind), 'Use --target and --bind together')
    if args.bind:
        binding(read(args.bind))
    files = {key: str(p.resolve(strict=True)) for key, p in
             [('source', src), ('head', args.head_blend), ('target', args.target), ('bind', args.bind)] if p}
    for key in ('head', 'target'):
        if key in files:
            require(Path(files[key]).suffix.lower() == '.blend', 'Use a local .blend as reference/target')
    before = {k: digest(p) for k, p in files.items()}
    out.mkdir(parents=True)
    cfg = dict(files=files, head_object=args.head_object, minimum=args.head_min_z, scale=args.scale or 1.)
    job = out / 'job.json'
    job.write_text(json.dumps(cfg, ensure_ascii=False), encoding='utf8')
    for mode in ['guides', 'build', 'check']:
        worker(exe, mode, job)
    require(before == {k: digest(p) for k, p in files.items()}, 'Input changed during bake')
    result = read(out/'reopened.json')
    proof = read(out/'conversion.json')
    require(result['meshes'] == proof['meshes'] and result['meshes'], 'Reopened hair differs from build')
    report = dict(schema=SCHEMA, technical='pass', visual='pending', inputs=before,
                  artifacts={p.name: digest(p) for p in sorted(out.iterdir())
                             if p.suffix in ('.blend', '.hairmesh', '.png', '.json') and p != job},
                  groups=len(proof['meshes']), quads=proof['audit']['totals']['quads'],
                  hairmesh=proof['version'], blender=proof['blender'], bound=bool(args.target), guides_reopened=True, scale=proof['scale'])
    job.unlink()
    (out/'hair-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
