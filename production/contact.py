"""R04 contact.cast: cosine-weighted short-range occlusion on a flat receiver.
Run in Blender. Coordinate origin is the receiver's lower-left corner."""
from math import sqrt,sin,cos
import numpy as np
def bake(receiver,casters,corner,right,up,width,height,nx,ny,radi=.35,ns=60,push_m=.0011):
    from mathutils import Vector as V
    from mathutils.bvhtree import BVHTree as BV
    if min(nx,ny,ns,width,height,radi,push_m)<=0:raise ValueError('positive dimensions')
    def tree(parts):
        vv=[];ff=[]
        for o in parts:
            j=len(vv);vv.extend(o.verts)
            ff.extend(tuple(j+k for k in ix) for ix in o.faces)
        if not ff:raise ValueError("empty geometry")
        return BV.FromPolygons(vv,ff)
    hitmesh=tree([receiver]);castmesh=tree(casters)
    u=V(right).normalized();v=V(up).normalized()
    if abs(u.dot(v))>1e-6 or min(u.length,v.length)<.99:raise ValueError("orthogonal receiver axes required")
    n=u.cross(v)
    samples=[]
    for j in range(ns):
        r=sqrt((j+.5)/ns);a=j*2.399963229728653
        samples.append(u*(r*cos(a))+v*(r*sin(a))+n*sqrt(1-r*r))
    dst=np.full((ny,nx),np.nan,dtype=np.float32)
    p0=V(corner)+n*1.28
    ux=u*(width/nx);vy=v*(height/ny);push=n*push_m
    ray=castmesh.ray_cast
    for j in range(ny):
        row=p0+vy*(j+.5)
        for i in range(nx):
            p,_,_,_=hitmesh.ray_cast(row+ux*(i+.5),-n,2.6)
            if p is None:continue
            p+=push;f=0.
            for d in samples:
                _,_,ix,dist=ray(p,d,radi)
                if ix is not None:f+=(1.-dist/radi)**1.6
            dst[ny-j-1,i]=f/ns
    return dst
