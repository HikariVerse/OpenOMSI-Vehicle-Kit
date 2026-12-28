"""Strict plain O3D profile. Based on Project-K9B R06/source/meshio.py.
Read v1/v7. Write v7 with short indices, world vertices XZY and explicit matrix.
No dependency on the vehicle project, bpy, numpy or an installed add-on.
"""
import math
import struct
from pathlib import Path

SWAP = (1.,0.,0.,0., 0.,0.,1.,0., 0.,1.,0.,0., 0.,0.,0.,1.)
IDENTITY = (1.,0.,0.,0., 0.,1.,0.,0., 0.,0.,1.,0., 0.,0.,0.,1.)


class Unsupported(ValueError):
    """Outside the tool's intentionally narrow format coverage."""


def scan(path):
    data = memoryview(Path(path).read_bytes())
    pos = 0

    def read(n):
        nonlocal pos
        if n < 0 or pos + n > len(data):
            raise ValueError(f'truncated at 0x{pos:X}, want {n} bytes')
        pos += n
        return data[pos-n:pos]

    def num(fmt):
        fmt = '<' + fmt
        return struct.unpack(fmt, read(struct.calcsize(fmt)))[0]

    def string():
        return bytes(read(num('B'))).decode('cp1252', errors='replace').rstrip('\0')

    if bytes(read(2)) != b'\x84\x19':
        raise ValueError('O3D magic')
    version = num('B')
    if version not in (1, 7):
        raise Unsupported(f'version {version}')
    wide = False
    if version == 7:
        flags = num('B')
        if bytes(read(4)) != b'\xff' * 4 or flags & ~3:
            raise Unsupported('not a supported plain stream')
        wide = bool(flags & 1)
    seen, mats, used = set(), [], set()
    nvert = ntri = max_index = bones = flat = badnormal = 0
    matrix = None
    lower, upper = [math.inf]*3, [-math.inf]*3
    while pos < len(data):
        tag = num('B')
        if tag in seen or tag not in (23, 73, 38, 84, 121):
            raise Unsupported(f'nonstandard or repeated block 0x{tag:02x} at {pos-1}')
        seen.add(tag)
        if tag == 0x79:
            matrix = struct.unpack('<16f', read(64))
            if not all(map(math.isfinite, matrix)):
                raise ValueError('matrix not finite')
            continue
        count = num('H' if tag in (0x26, 0x54) or version == 1 else 'I')
        if tag == 0x17:
            nvert = count
            for row in struct.iter_unpack('<8f', read(32 * count)):
                if not all(map(math.isfinite, row)):
                    raise ValueError('non-finite vertex/normal/uv')
                length_sq = row[3]**2 + row[4]**2 + row[5]**2
                if abs(length_sq - 1) > .05:
                    badnormal += 1
                for i in range(3):
                    if row[i] < lower[i]:
                        lower[i] = row[i]
                    if row[i] > upper[i]:
                        upper[i] = row[i]
        elif tag == 0x49:
            ntri = count
            fmt = '<IIIH' if wide else '<4H'
            for a, b, c, slot in struct.iter_unpack(fmt, read(count * struct.calcsize(fmt))):
                max_index = max(max_index, a, b, c)
                used.add(slot)
                if a == b or b == c or a == c:
                    flat += 1
        elif tag == 0x26:
            for _ in range(count):
                values = struct.unpack('<11f', read(44))
                if not all(map(math.isfinite, values)):
                    raise ValueError('material not finite')
                mats.append(dict(texture=string(), rgba=list(values[:4]), spec=list(values[4:7]),
                                 emit=list(values[7:10]), power=values[10]))
        elif tag == 0x54:
            bones = count
            for _ in range(count):
                string()
                for j in range(num('H')):
                    max_index = max(max_index, num('I' if wide else 'H'))
                    if not math.isfinite(num('f')):
                        raise ValueError('non-finite bone weight')
    if not nvert or not ntri:
        raise ValueError('missing or empty vertices/faces')
    if max_index >= nvert or max(used) >= max(len(mats), 1):
        raise ValueError('out-of-range vertex or material index')
    return dict(version=version, vertices=nvert, triangles=ntri, material_slots=len(mats),
                used_slots=sorted(used), materials=mats, bones=bones, matrix=matrix, raw_bounds=[lower,upper],
                repeated_corner_faces=flat, nonunit_normals=badnormal, wide=wide)


def from_blender(face, determinant=1.0):
    """Indices for world points/normals already swizzled XZY on disk.
    One reflection from the axis swap cancels a mirrored object transform.
    Never apply this to indices already in O3D order.
    """
    if len(face)!=3 or not math.isfinite(determinant) or abs(determinant)<1e-10:
        raise ValueError('need a triangle and nonsingular object transform')
    return (face[0],face[2],face[1]) if determinant>0 else tuple(face)


def write(path, verts, faces, slots, matrix=SWAP):
    """Write a NEW file. Slots are (file name, tuple of 11 material floats)."""
    if not 0 < len(verts) < 65536 or not len(faces) or not 0 < len(slots) < 65536:
        raise ValueError('split this mesh or provide vertices, faces and slots')
    data = bytearray(b'\x84\x19\x07\x02\xff\xff\xff\xff')
    data.extend(struct.pack('<BI',0x17,len(verts)))
    for row in verts:
        if len(row) != 8 or not all(map(math.isfinite, row)):
            raise ValueError('bad vertex')
        data.extend(struct.pack('<8f',*row))
    data.extend(struct.pack('<BI',0x49,len(faces)))
    for a,b,c,m in faces:
        if min(a,b,c) < 0 or max(a,b,c) >= len(verts) or len({a,b,c}) < 3 or not 0 <= m < len(slots):
            raise ValueError('bad face')
        data.extend(struct.pack('<4H',a,b,c,m))
    data.extend(struct.pack('<BH',0x26,len(slots)))
    for name,values in slots:
        raw=name.encode('cp1252')
        if len(raw)>255 or len(values)!=11 or not all(map(math.isfinite,values)):
            raise ValueError('bad material')
        data.extend(struct.pack('<11fB',*values,len(raw))+raw)
    if len(matrix)!=16 or not all(map(math.isfinite,matrix)):
        raise ValueError('bad matrix')
    data.extend(struct.pack('<B16f',0x79,*matrix))
    with Path(path).open('xb') as f:
        f.write(data)
    return scan(path)
