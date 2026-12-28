"""Independent readback of the two *known layout* triangles in pose_scene.py.
No arbitrary files: this deliberately expects the fixture's v7 layout and UV values.
"""
from pathlib import Path
import argparse
import math
import struct

def check(path,sign):
    data=path.read_bytes()
    if data[:13]!=b'\x84\x19\x07\x02\xff\xff\xff\xff\x17\x03\x00\x00\x00':
        raise ValueError('fixture header/count mismatch')
    xyzuv=[(-.6*sign,.8,1.5,.25,.25),(-.1*sign,.8,1.5,.75,.25),(-.35*sign,1.1,1.55,.25,.875)]
    verts=list(struct.iter_unpack('<8f',data[13:109]))
    def close(v,w):
        return len(v)==len(w) and all(math.isclose(x,y,abs_tol=2e-6) for x,y in zip(v,w))
    for v,e in zip(verts,xyzuv):
        if not close(v[:3]+v[6:],e):
            raise ValueError('position or UV mismatch')
        if not close(v[3:6],(0,1/math.sqrt(37),-6/math.sqrt(37))):
            raise ValueError('inverse-transpose normal mismatch')
    if data[109:114]!=b'\x49\x01\x00\x00\x00':
        raise ValueError('fixture face header mismatch')
    i,j,k,slot=struct.unpack_from('<4H',data,114)
    if slot!=0 or sorted([i,j,k])!=[0,1,2]:
        raise ValueError('fixture face indices')
    a=[verts[j][q]-verts[i][q] for q in range(3)]
    b=[verts[k][q]-verts[i][q] for q in range(3)]
    cross=[a[q-2]*b[q-1]-a[q-1]*b[q-2] for q in range(3)]
    dot=sum(v*w for v,w in zip(cross,verts[i][3:6]))/math.hypot(*cross)
    if not math.isclose(dot,1,abs_tol=2e-6):
        raise ValueError('face opposes normal in XZY payload')
    print(path.name,'OK',i,j,k,'dot',round(dot,6))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('batch',type=Path)
    path=p.parse_args().batch/'Model'
    for name,sign in [('Source',1),('Mirror',-1)]:
        check(path/(name+'.o3d'),sign)
