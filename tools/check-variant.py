"""Test a local variant in isolation and verify failures on tampered copies."""
from pathlib import Path
import hashlib
import argparse
import json
import sys
import tempfile
import shutil

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import quality


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    args=ap.parse_args()
    folder=args.folder.resolve()
    report,look=quality.verified_variant(folder)
    manifest=quality.read(folder/'variant.json')
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        target=Path(tmp)
        for rel in ['variant.json',*manifest['evidence']]:
            dst=target/rel
            quality.require(dst.parent==target,'Only flat variant files are supported')
            shutil.copyfile(folder/rel,dst)
        quality.require(quality.verified_variant(target)==(report,look),'Cannot reopen variant copy')
        def blocked(name,edit,refresh=False):
            path=target/name
            raw=path.read_bytes()
            try:
                path.write_bytes(edit(raw))
                if refresh:
                    adjusted=json.loads((folder/'variant.json').read_text('utf8'))
                    adjusted['evidence'][name]=hashlib.sha256(path.read_bytes()).hexdigest()
                    (target/'variant.json').write_text(json.dumps(adjusted),'utf8')
                try:
                    quality.verified_variant(target)
                except (ValueError,KeyError):
                    print('Blocked',name)
                    return
                raise AssertionError('Accepted changed '+name)
            finally:
                path.write_bytes(raw)
                shutil.copyfile(folder/'variant.json',target/'variant.json')
        def alter(**changes):
            return lambda raw: json.dumps({**json.loads(raw),**changes}).encode()
        def nested(*keys,value):
            def change(raw):
                result=row=json.loads(raw)
                for k in keys[:-1]:
                    row=row[k]
                row[keys[-1]]=value
                return json.dumps(result).encode()
            return change
        blocked('character.glb',lambda data:data[:-1])
        blocked('report.json',alter(morph_channels=1),True)
        blocked('rig-report.json',nested('skin','mismatched_meshes',value={'SM_Eye.L':1}),True)
        blocked('rig-report.json',nested('max_abs_delta','pose','error',value=.01),True)
        blocked('painted.json',nested('outfit','jacket',value=['SM_Face']),True)
        blocked('report.json',alter(visible=1),True)
        blocked('rig-report.json',alter(bones=51),True)
        blocked('high-error.json',alter(max_mm=.2),True)
        if report['views']:
            blocked(report['views'][0]+'.png',lambda data:data[:-1])
        if report['operation']=='perform':
            blocked('contacts.json',alter(status='pass',frames={}),True)
            frames=quality.read(folder/'contacts.json')['frames']
            frames['50']=frames.pop('8')
            blocked('contacts.json',alter(frames=frames),True)
            blocked('contacts.json',nested('frames','6','armholes','L','max_mm',value=1.),True)
            for frame,key,v in [('14','vertices',3),('15','pairs',0),('21','self_checked',False),
                                ('23','motion_mm',0),('49','motion_mm',.1)]:
                blocked('contacts.json',nested('frames',frame,'high',key,value=v),True)
            blocked('performance.json',nested('curves','Smile',23,value=.9),True)
            blocked('report.json',alter(new_channels=1),True)
        if report['operation']=='jacket':
            blocked('switch.json',alter(after={}),True)
            blocked('switch.json',nested('before','state',value=look['state']),True)
            blocked('switch.json',nested('before','jacket',value=[]),True)
        if report['operation'] in ('finish','replay','undo-finish'):
            blocked('review.json',alter(field_check='blocked'),True)
            blocked('review.json',alter(target='SM_NoSuchPanel'),True)
            blocked('review.json',alter(roughness=.227619),True)
        quality.require(quality.verified_variant(target)==(report,look),'Missing restored data')
    quality.require(quality.verified_variant(folder)==(report,look),'Input was modified')
    print(folder.name,'passed')


if __name__=='__main__':
    main()
