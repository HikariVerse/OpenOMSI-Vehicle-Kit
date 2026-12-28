"""Read-only exact delta check for two complete, merge-compatible Install trees.
No ZIP extraction or writes. Pass the three directories inside the unpacked packages.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from workshop import inventory, release_name


def compare(public, private, patch):
    roots=[p.resolve(strict=True) for p in (public,private,patch)]
    if any(a.is_relative_to(b) for i,a in enumerate(roots) for j,b in enumerate(roots) if i!=j):
        raise ValueError('use three independent roots')
    a,b,d=inventory(public,True),inventory(private,True),inventory(patch)
    for name in d:
        release_name(name)
    changed={k:v for k,v in b.items() if a.get(k)!=v}
    failures={
        'lost_on_forward_copy':sorted(a.keys()-b.keys()),
        'left_over_after_reverse':sorted(b.keys()-a.keys()),
        'missing_patch':sorted(changed.keys()-d.keys()),
        'extra_patch':sorted(d.keys()-changed.keys()),
        'incorrect_payload':sorted(k for k in changed.keys()&d.keys() if changed[k]!=d[k]),
    }
    forward=a|d
    return dict(ok=not any(failures.values()) and forward==b and forward|a==a,
                public=len(a),private=len(b),patch=len(d),
                delta_by_folder=dict(Counter(k.split('/')[0] for k in changed)),
                forward_matches_private=forward==b,reverse_matches_public=forward|a==a,
                changed_audio=sorted(k for k in a.keys()|b.keys() if '/sound/' in k.lower() and a.get(k)!=b.get(k)),
                problems={k:v for k,v in failures.items() if v})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('public','private','patch'):
        parser.add_argument(name,type=Path)
    try:
        result=compare(**vars(parser.parse_args()))
    except (OSError,ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    sys.exit(0 if result['ok'] else 1)
