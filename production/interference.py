"""EVF jointscan BVH + SAT. Optional Numba acceleration, no on-disk cache."""
import numpy as np, math
try:
    from numba import njit
except ImportError:
    def njit(**kw):return lambda fn:fn

def direction(v):
    n=np.asarray(v,dtype=float)
    return n/np.linalg.norm(n)

def move(t,anims,values):
    # Input angles on the authoring side of jig.py are right handed.
    # Apply newanim in declaration order. Omitted variables are zero.
    for kind,k,gain,axis,pivot in anims:
        val=values.get(k,0.)*gain
        if not val:continue
        n=direction(axis)
        if kind=='rot':
            a=math.radians(val);v=t-pivot
            cross=np.cross(n,v)
            t=v+math.sin(a)*cross+(1-math.cos(a))*np.cross(n,cross)+pivot
        elif kind=='trans':
            t=t+n*val
        else:raise ValueError(kind)
    return t

def broad(t,lo,hi):
    return (t.max(1)>=np.asarray(lo)-1.e-6).all(1)&(t.min(1)<=np.asarray(hi)+1.e-6).all(1)
@njit(cache=False)
def envelopes(t,layout):
    n=len(layout)
    env=np.empty((n,6))
    for j in range(n-1,-1,-1):
        a,b,l,r=layout[j]
        for ax in range(3):
            if l<0:
                lo=1e8;hi=-1e8
                for i in range(a,b):
                    for u in range(3):
                        x=t[i,u,ax];lo=min(lo,x);hi=max(hi,x)
            else:
                lo=min(env[l,ax],env[r,ax]);hi=max(env[l,ax+3],env[r,ax+3])
            env[j,ax]=lo;env[j,ax+3]=hi
    return env
@njit(inline='always')
def bounds_gap(a,b,d):
    for ax in range(3):
        if a[ax]-b[ax+3]>d or b[ax]-a[ax+3]>d:return True
    return False
@njit(inline='always')
def v(a,i):
    return a[i,0],a[i,1],a[i,2]
@njit(inline='always')
def delta(a,b):
    return a[0]-b[0],a[1]-b[1],a[2]-b[2]
@njit(inline='always')
def norm(a,b):
    return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]
@njit(inline='always')
def dot3(a,b):
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
@njit(cache=False)
def outside(x,y,n,d):
    size=dot3(n,n)
    if size<1e-34:return False
    ar=dot3(v(x,0),n);br=dot3(v(x,1),n);cr=dot3(v(x,2),n)
    a=dot3(v(y,0),n);b=dot3(v(y,1),n);c=dot3(v(y,2),n)
    z=math.sqrt(size)*d
    return (min(a,b,c)-max(ar,br,cr)>z or min(ar,br,cr)-max(a,b,c)>z)
@njit(cache=False)
def overlap(x,y,d):
    for ax in range(3):
        if min(x[0,ax],x[1,ax],x[2,ax])-max(y[0,ax],y[1,ax],y[2,ax])>d:return False
        if min(y[0,ax],y[1,ax],y[2,ax])-max(x[0,ax],x[1,ax],x[2,ax])>d:return False
    u=(delta(v(x,1),v(x,0)),delta(v(x,2),v(x,1)),delta(v(x,0),v(x,2)))
    w=(delta(v(y,1),v(y,0)),delta(v(y,2),v(y,1)),delta(v(y,0),v(y,2)))
    n=norm(u[0],u[1]);m=norm(w[0],w[1])
    if outside(x,y,n,d) or outside(x,y,m,d):return False
    for i in range(3):
        if outside(x,y,norm(n,u[i]),d) or outside(x,y,norm(m,w[i]),d):return False
        for j in range(3):
            if outside(x,y,norm(u[i],w[j]),d):return False
    return True
@njit(cache=False)
def match(f,u,U,g,v,V,d):
    pairs=[(0,0)];hits=[(-1,-1)];hits.pop()
    while pairs:
        i,j=pairs.pop()
        if bounds_gap(U[i],V[j],d):continue
        a,b,l,r=u[i];c,e,s,t=v[j]
        if l>=0 and (s<0 or b-a>=e-c):
            pairs.append((l,j));pairs.append((r,j))
        elif s>=0:
            pairs.append((i,s));pairs.append((i,t))
        else:
            for p in range(a,b):
                for q in range(c,e):
                    if overlap(f[p],g[q],d):hits.append((p,q))
    return hits
def tree(t):
    mid=t.mean(axis=1)
    ids=np.arange(len(t))
    nodes=[]
    def build(a,b):
        i=len(nodes);nodes.append(None)
        if b-a<=6:l=r=-1
        else:
            ix=ids[a:b]
            k=np.ptp(mid[ix],axis=0).argmax()
            c=(a+b)//2
            ids[a:b]=ix[np.argpartition(mid[ix,k],c-a)]
            l=build(a,c);r=build(c,b)
        nodes[i]=(a,b,l,r)
        return i
    build(0,len(t))
    return np.ascontiguousarray(t[ids],dtype=np.float64),np.array(nodes),ids
class Solid:
    def __init__(self,t):
        self.src,self.layout,self.ids=tree(t)
        self.transform(self.src)
    def transform(self,t):
        self.t=np.ascontiguousarray(t)
        self.env=envelopes(self.t,self.layout)
        self.data=(self.t,self.layout,self.env)
    def contact(self,b,tol=.000001):
        m=match(*self.data,*b.data,tol)
        if not m:return
        i,j=np.asarray(m).T
        return self.t[i],b.t[j],self.ids[i],b.ids[j]

def sweep(left,right,left_axes,right_axes,states,tolerance=1e-6):
    """Sample actual composed animations. Returns original triangle IDs, not BVH offsets."""
    if tolerance<0:raise ValueError('negative tolerance')
    left_axes=list(left_axes);right_axes=list(right_axes)
    def solid(t):
        a=np.asarray(t,float)
        if not len(a) or a.shape[1:]!=(3,3) or not np.isfinite(a).all():raise ValueError("expected finite triangle soup")
        return Solid(a)
    a,b=solid(left),solid(right)
    for i,state in enumerate(states):
        for obj,axes in ((a,left_axes),(b,right_axes)):
            for kind,k,g,n,p in axes:
                if k not in state or not np.isfinite(state[k]) or np.linalg.norm(n)<1e-10:raise ValueError(k)
            obj.transform(move(obj.src,axes,state))
        hit=a.contact(b,tolerance)
        if hit is not None:yield i,state,hit[2],hit[3]
