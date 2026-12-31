"""EVF render_compare adapted to lab capture folders, pair by case name."""
import re,json,math
import numpy as np
from PIL import Image
def frame(d):
    state=json.loads((d/'result.json').read_text('utf8'))
    if state['exit'] or state.get('faults') or state.get('missing'):raise ValueError(d)
    s=next((x for x in (d/'engine.log').read_text(encoding='utf8',errors='replace').splitlines() if 'rendered ' in x and 'GPU memory:' in x),'')
    mem=re.search(r'([.0-9]+) ms; GPU memory: textures (\d+) MB, meshes (\d+) MB',s)
    if not mem:
        with Image.open(d/'frame.png')as im:return np.asarray(im.convert('RGB'),dtype=np.int16),{}
    t,a,b=mem.groups()
    with Image.open(d/'frame.png')as im:x=np.asarray(im.convert('RGB'),dtype=np.int16)
    return x,dict(elapsed_ms=float(t),texture_MB=int(a),mesh_MB=int(b))

def wheel_residuals(reference, candidate):
    """Compare points on matched side views in top-left pixel coordinates.

    Label the same two wheel centres 'front' and 'rear' in both mappings.
    Fit candidate to reference by translation, uniform scale and rotation.
    Score only independent points. This does not solve perspective or axle scale.
    """
    if (not isinstance(reference, dict) or not isinstance(candidate, dict)
            or reference.keys() != candidate.keys()
            or not {'front', 'rear'} < reference.keys()
            or not all(isinstance(k, str) and k.strip() for k in reference)):
        raise ValueError('need matching front, rear and at least one independent point')

    def point(xy):
        if (not isinstance(xy, (list, tuple)) or len(xy) != 2
                or any(isinstance(x, bool) or not isinstance(x, (int, float))
                       or not math.isfinite(x) for x in xy)):
            raise ValueError('expected finite pixel pairs')
        return complex(*xy)

    def axis(points):
        delta = point(points['front']) - point(points['rear'])
        if abs(delta) < 1 or not math.isfinite(abs(delta)):
            raise ValueError('unusable projected wheelbase')
        return delta

    ref, current = axis(reference), axis(candidate)
    ratio = ref / current
    if ratio.real <= 0:
        raise ValueError('check front/rear labels and view direction')
    base, origin = point(reference['rear']), point(candidate['rear'])
    residuals = {}
    for key in sorted(reference.keys() - {'front', 'rear'}):
        error = base + (point(candidate[key]) - origin) * ratio - point(reference[key])
        if not math.isfinite(abs(error)):
            raise ValueError('non-finite residual')
        residuals[key] = dict(dx_px=error.real, dy_px=error.imag,
                              distance_px=abs(error), per_1000=abs(error)/abs(ref)*1000)
    return dict(scale=abs(ratio), rotation_deg=math.degrees(math.atan2(ratio.imag, ratio.real)),
                reference_wheelbase_px=abs(ref), candidate_wheelbase_px=abs(current),
                points=residuals, worst=max(residuals, key=lambda k: residuals[k]['distance_px']))


def _delta(dv):
    p = dv.max(axis=-1)
    return dict(changed_pct=round(100*np.mean(p>0),5), mae=round(float(dv.mean()),6),
                chg_over_16_pct=round(100*np.mean(p>16),5), pixel_max=int(p.max()))


def _regions(dv, boxes):
    """Half-open (left, top, right, bottom) rectangles at native resolution."""
    h, w = dv.shape[:2]
    if not isinstance(boxes, dict) or not boxes:
        raise ValueError('expected named regions')
    output = {}
    for label, box in boxes.items():
        if (not isinstance(label, str) or not label.strip()
                or not isinstance(box, (list, tuple)) or len(box) != 4
                or not all(type(i) is int for i in box)):
            raise ValueError('expected a label and four integer pixel bounds')
        x, y, right, bottom = box
        if not (0 <= x < right <= w and 0 <= y < bottom <= h):
            raise ValueError('empty or out-of-frame region: '+label)
        output[label] = dict(box=list(box), **_delta(dv[y:bottom, x:right]))
    return output


def measure(d,e,*,regions=None):
    """Optional regions={case: {label: (left, top, right, bottom)}}.
    No resampling. Without regions the result keeps the original schema.
    """
    pairs={}
    images=lambda root:{p.parent.parent.name:p for p in root.glob('*/capture/frame.png')}
    one,two=images(d),images(e)
    if one.keys()!=two.keys():raise ValueError('unmatched shots')
    if regions is not None and (not isinstance(regions, dict) or not regions
                                or not regions.keys() <= one.keys()):
        raise ValueError('regions must refer to known capture cases')
    for tag,i in sorted(one.items()):
        a,b=frame(i.parent)
        c,f=frame(two[tag].parent)
        if a.shape!=c.shape:raise ValueError(tag)
        dv=np.abs(a-c)
        pairs[tag] = dict(original=b, updated=f, **_delta(dv))
        if regions is not None and tag in regions:
            pairs[tag]['regions'] = _regions(dv, regions[tag])
    if not pairs:raise ValueError('no common cases')
    worst=max(pairs,key=lambda k:pairs[k]['mae'])
    return dict(count=len(pairs),before=d.name,after=e.name,worst=worst,pairs=pairs)
