"""Build a collection from adjacent, verified deliveries without touching their contents."""
import argparse
import json
from pathlib import Path
from urllib.parse import quote

import delivery
import gallery
import handoff
import quality


def item(folder,base):
    path=folder.resolve(strict=True)
    quality.require(path!=base and path.is_relative_to(base),'Keep the collection above its copies')
    result=delivery.verify(path)
    meta=quality.read(path/'manifest.json')
    history=quality.read(path/'records/reviews.json')['history']
    dims=meta['measurements']
    final='final' if 'final' in meta['views'] else 'colour'
    label=handoff.ACTIONS.get(result['operation'],'上色版')
    if result['operation']=='jacket':
        label+=' · '+('穿上' if history[-1]['jacket']=='on' else '脱下')
    return dict(name=result['name'],operation=label,selection=handoff.DECISIONS[result['decision']],
                bones=result['bones'],morphs=result['morph_channels'],frames=result['frames'],
                sizes=(f"{dims['height_cm']:g} cm　·　{dims['heads']:.2f} 头身" if dims else 'Q 版'),
                url=quote(path.relative_to(base).as_posix(),safe='/')+'/',views=meta['views'],
                final=final,manifest=result['manifest_sha256'])


def build(folders,out):
    dest=out.resolve()
    base=dest.parent
    quality.require(not dest.exists() and dest.suffix.lower()=='.html','Use a new HTML file')
    quality.require(folders and len(set(d.resolve() for d in folders))==len(folders),
                    'Choose distinct model directories')
    quality.require(not any((p/'manifest.json').exists() and (p/'records/reviews.json').exists()
                            for p in [base,*base.parents]),'Save the collection outside each delivery')
    rows=[item(d,base) for d in folders]
    sections={}
    for key,title in [('final','定稿'),('white','白模'),('colour','初次上色')]:
        groups=[r['views'][r['final'] if key=='final' else key] for r in rows]
        common=[k for k in groups[0] if all(k in g for g in groups)]
        if common:
            sections[key]=dict(title=title,views={k:gallery.LABELS[k][0] for k in common})
    payload=json.dumps(dict(rows=rows,sections=sections,version=delivery.VERSION),
                       ensure_ascii=False,allow_nan=False).replace('<',r'\u003c')
    template=Path(__file__).resolve().parents[1]/'assets'/'collection.html'
    with dest.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(template.read_text('utf8').replace('__COLLECTION__',payload))
    return len(rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders',type=Path,nargs='+')
    parser.add_argument('--out',required=True,type=Path)
    opts=parser.parse_args()
    print(build(opts.folders,opts.out),'verified deliveries in',opts.out)
