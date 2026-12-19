"""Blender integration test for the nine 0.8 template combinations. Use a new output root."""
import argparse
from itertools import product
from pathlib import Path
import subprocess
import sys

SCRIPTS=Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(SCRIPTS))
import quality


def check(root,case,card):
    path=root/(case+'.json')
    quality.write(path,card)
    result=root/case
    subprocess.run([sys.executable,'-B','-X','utf8',str(SCRIPTS/'atelier.py'),
                    'create',str(path),'--no-render','--out',str(result)],check=True)
    info=quality.read(result/'clay.json')
    problems=quality.construction_blockers(info['construction'])
    if problems or info['geometry']['status']!='pass':
        hits={k:v['hits'] for k,v in info['construction']['poses'].items() if v['hits']}
        raise RuntimeError(f'{case} {problems} {info["geometry"]["blockers"]} {hits}')
    status=quality.state(result)
    if status['evidence_ready'] or status['ready_to_develop'] or (result/'character.glb').exists():
        raise RuntimeError(f'{case} had incomplete visual evidence or an unexpected export')
    return {k:row['armholes'] for k,row in info['construction']['poses'].items()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    root=args.out.resolve()
    if root.is_relative_to(SCRIPTS.parent):
        parser.error('Use a new folder outside the skill')
    root.mkdir(parents=True,exist_ok=False)
    results={}
    failures=[]
    for hair,outfit in product(('swept','bob','long'),('courier','trousers','orbit')):
        case=hair+'-'+outfit
        card=dict(style='anime',name=case,request='Test geometry',inferred='Default proportions',
                  construction={},hair=hair,outfit=outfit)
        try:
            results[case]=check(root,case,card)
        except (RuntimeError,subprocess.CalledProcessError) as error:
            failures.append(str(error))
    if failures:
        raise SystemExit('\n'.join(failures))
    print('Passed',len(results),'combinations with 3 poses each')
    quality.write(root/'matrix.json',results)


if __name__=='__main__':
    main()
