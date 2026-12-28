"""Check short deterministic openOMSI session readouts against ordered ranges.
Deliberately no expression evaluation. Rows pair by ordinal and exact variable.
"""
import argparse
import csv
import json
import math
from pathlib import Path


def load(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def compare(rules, rows):
    if not rules:
        raise ValueError('empty expectation list')
    if len(rows)!=len(rules):
        raise ValueError(f'{len(rules)} samples expected, {len(rows)} recorded')
    results=[]
    for i,(rule,actual) in enumerate(zip(rules,rows,strict=True),1):
        if int(rule['order'])!=i or int(actual['order'])!=i or actual['name']!=rule['name']:
            raise ValueError(f'{i}: log sequence does not match {rule["name"]}')
        if rule['kind']=='number':
            low,high=float(rule['min']),float(rule['max'])
            if not (math.isfinite(low) and math.isfinite(high) and low<=high):
                raise ValueError(f'{i}: invalid range')
            try:
                val=float(actual['value'])
            except ValueError:
                val=math.nan
            ok=math.isfinite(val) and low<=val<=high
            observed=actual['value']
            expected=[low,high]
        elif rule['kind']=='text':
            expected=rule['text']
            observed=actual['text']
            ok=observed==expected
        else:
            raise ValueError(f'{i}: use number or text')
        results.append(dict(order=i,phase=rule['phase'],name=rule['name'],
                            observed=observed,expected=expected,ok=ok))
    return results


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('variables',type=Path)
    p.add_argument('rules',type=Path)
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    rows=compare(load(args.rules),load(args.variables))
    failed=[r for r in rows if not r['ok']]
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with args.out.open('x',encoding='utf-8') as f:
            json.dump(rows,f,ensure_ascii=False,indent=2)
    for r in failed:
        print(r)
    print(len(rows),'observations,',len(failed),'mismatches')
    return 1 if failed else 0


if __name__=='__main__':
    raise SystemExit(main())
