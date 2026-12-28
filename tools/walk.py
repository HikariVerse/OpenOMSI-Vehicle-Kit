"""Check the INTENDED direction of a single-section cabin graph, not in-game movement.

Use simple labelled CFGs. No include files, disabled sections, articulation or
editor exports with alternative syntax. Inputs are never edited. See manual 07.
0 = no static concerns here, 1 = inspect findings, 2 = unsupported or bad input.
"""
import argparse
from collections import deque
import hashlib
import json
import math
from pathlib import Path
import re
import sys

HOME = Path(__file__).resolve().parents[1]


def read_file(path, encoding):
    raw = path.read_bytes()
    if raw.startswith((b'\xff\xfe', b'\xfe\xff')):
        encoding = 'utf-16'
    elif raw.startswith(b'\xef\xbb\xbf'):
        encoding = 'utf-8-sig'
    return raw.decode(encoding).splitlines(), hashlib.sha256(raw).hexdigest()


def number(s):
    f = float(s)
    if not math.isfinite(f) or abs(f) > 1e6:
        raise ValueError('unexpected coordinate or height')
    return f


def point_index(s):
    if not re.fullmatch(r'[0-9]+', s):
        raise ValueError('expected a nonnegative index')
    return int(s)


def parse(lines, cabin):
    """Conservative subset. Preserve blank delimiters for seat variable names."""
    fields = (dict(entry=1, exit=1, passpos=5, drivpos=5, illumination_interior=4,
                   ticket_sale=4, stamper=4) if cabin else
              dict(pathpnt=3, pathlink=2, pathlink_oneway=2,
                   next_stepsound=1, next_roomheight=1, stepsoundpack=1))
    rows = []
    i = 0
    while i < len(lines):
        h = lines[i].strip().lower()
        i += 1
        n = i
        if not h or h.startswith("'"):
            continue
        if cabin and h in ('{noticketsale}', '{withbutton}'):
            doors = [record for record in rows if record[0] == 'entry']
            if not doors:
                raise ValueError(f'line {n}: entry flag without entry')
            doors[-1][-1].append(h)
            continue
        if not re.fullmatch(r'\[\w+\]', h) or h[1:-1] not in fields:
            raise ValueError(f'line {n}: unsupported block or text {h!r}')
        kind = h[1:-1]
        size = fields[kind]
        v = [s.strip() for s in lines[i:i+size]]
        if len(v) != size or not all(v):
            raise ValueError(f'line {n}: missing physical argument line in {kind}')
        i += size
        extra = []
        if kind == 'stepsoundpack':
            count = point_index(v[0])
            names = lines[i:i+count]
            if len(names) != count or any(not s.strip() or s.lstrip().startswith('[') for s in names):
                raise ValueError(f'line {n}: stepsoundpack count')
            i += count
        if kind == 'passpos':
            while i < len(lines) and len(extra) < 2:
                token = lines[i].strip()
                if not token or token[0] in '[{':
                    break
                if not re.fullmatch(r'[\w.$-]+', token):
                    raise ValueError(f'line {i+1}: ambiguous seat variable')
                extra.append(token)
                i += 1
        rows.append((kind, n, v, extra))
    return rows


def reachable(start, graph):
    """Independent unweighted traversal. Only tests existence of a directed path."""
    q = deque([start])
    seen = {start}
    while q:
        for pt in graph[q.popleft()]:
            if pt not in seen:
                seen.add(pt)
                q.append(pt)
    return seen


def near(at, coords, indices):
    """Cabin place proxy, matching the inspected XYZ height weight, not crowd geometry."""
    def score(i):
        x, y, z = coords[i]
        return math.hypot(x-at[0], y-at[1], (z-at[2])*5)
    return min(indices, key=score, default=None)


def check(paths, cabin, encoding='utf-8-sig'):
    a, ha = read_file(paths, encoding)
    b, hb = read_file(cabin, encoding)
    route, layout = parse(a, False), parse(b, True)
    points = [list(map(number, v)) for tag, _, v, _ in route if tag == 'pathpnt']
    if not points:
        raise ValueError('no points')
    ids = range(len(points))
    forward, reverse = ([set() for _ in ids] for _ in range(2))
    links, entries, exits, places, drivers, notes = [], [], [], [], [], []

    def ref(s, origin, line):
        k = point_index(s)
        if k not in ids:
            raise ValueError(f'{origin}:{line}: point {k} not in 0..{len(points)-1}')
        return k

    for tag, n, v, _ in route:
        if tag not in ('pathlink', 'pathlink_oneway'):
            continue
        u, w = [ref(s, 'paths', n) for s in v]
        one = tag == 'pathlink_oneway'
        links.append(dict(line=n, start=u, end=w, one_way=one))
        if points[u] == points[w]:
            notes.append(f'line {n}: coincident link endpoints')
        if w in forward[u] or (not one and u in forward[w]):
            notes.append(f'line {n}: redundant arc')
        forward[u].add(w)
        reverse[w].add(u)
        if not one:
            forward[w].add(u)
            reverse[u].add(w)
    for tag, n, v, extra in layout:
        if tag in ('entry', 'exit', 'ticket_sale', 'stamper'):
            pt = ref(v[0], 'cabin', n)
            if tag == 'entry':
                entries.append(dict(index=len(entries), point=pt, flags=extra))
            elif tag == 'exit':
                exits.append(dict(index=len(exits), point=pt))
        elif tag in ('passpos', 'drivpos'):
            x, y, z, height, angle = map(number, v)
            if height < 0:
                raise ValueError(f'cabin:{n}: negative seat height')
            row = dict(line=n, file_index=len(places)+len(drivers), pos=[x,y,z],
                       height=height, angle=angle, variables=extra)
            if tag == 'drivpos':
                drivers.append(row)
            else:
                row['kind'] = 'seat' if height > 0.01 else 'standing'
                places.append(row)
    if not (entries and exits and places):
        raise ValueError('expect at least one entry, one exit and one passenger place')
    arrivals = [reachable(r['point'], forward) for r in entries]
    departures = [reachable(r['point'], reverse) for r in exits]
    inbound, outbound = set().union(*arrivals), set().union(*departures)
    missing_in = sorted(set(ids)-inbound)
    missing_out = sorted(set(ids)-outbound)
    if missing_in:
        notes.append('no entry can reach points '+str(missing_in))
    if missing_out:
        notes.append('no exit from points '+str(missing_out))
    for r in places:
        x, y, z = r['pos']
        allowed = [k for k in ids if points[k][2] <= z <= points[k][2]+2.0]
        pt = r['point'] = near((x,y,z), points, allowed)
        label = 'place '+str(r['file_index'])
        r['entry_indices'] = [i for i, group in enumerate(arrivals) if pt in group]
        r['exit_indices'] = [i for i, group in enumerate(departures) if pt in group]
        if pt is None:
            notes.append(label+': no point on eligible level, inspect fallback')
            continue
        e = near(points[pt], points, [door['point'] for door in exits])
        r['nearest_exit_point'] = e
        if not r['entry_indices']:
            notes.append(label+': no declared route from entry')
        if not r['exit_indices']:
            notes.append(label+': no declared route to exit')
        elif pt not in departures[next(i for i, door in enumerate(exits) if door['point']==e)]:
            notes.append(label+': nearest exit unreachable although another is reachable')
    seated = sum(r['kind']=='seat' for r in places)
    summary = dict(points=len(points), links=len(links), one_way=sum(e['one_way'] for e in links),
                   entries=len(entries), exits=len(exits), drivers=len(drivers), seated=seated,
                   standing=len(places)-seated, switched=sum(bool(r['variables']) for r in places),
                   no_level=sum(r['point'] is None for r in places),
                   no_entry=sum(not r['entry_indices'] for r in places),
                   no_exit=sum(not r['exit_indices'] for r in places), review=len(notes))
    return dict(scope='Declared directed graph and proxy place selection only. No runtime fallback, routing, collision or service test.',
                paths_sha256=ha, cabin_sha256=hb, summary=summary, review=notes,
                points=points, links=links, entries=entries, exits=exits, drivers=drivers, places=places,
                unreachable_from_entries=missing_in, cannot_reach_exit=missing_out)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('paths', type=Path)
    cli.add_argument('cabin', type=Path)
    cli.add_argument('--encoding', default='utf-8-sig', help='fallback for BOM-less files')
    cli.add_argument('--out', type=Path, help='new JSON file outside kit in an existing folder')
    opt=cli.parse_args()
    try:
        result=check(opt.paths, opt.cabin, opt.encoding)
        if opt.out:
            if opt.out.resolve().is_relative_to(HOME):
                raise ValueError('write outside the toolkit')
            with opt.out.open('x', encoding='utf8', newline='\n') as h:
                json.dump(result,h,indent=2,ensure_ascii=False)
                h.write('\n')
        print(json.dumps(result['summary']))
        for row in result['review'][:12]:
            print(row)
        if len(result['review'])>12:
            print('See --out for remaining review items.')
        return int(bool(result['review']))
    except (OSError, ValueError, LookupError) as exc:
        cli.error(str(exc))


if __name__ == '__main__':
    sys.exit(main())
