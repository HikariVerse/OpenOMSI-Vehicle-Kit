"""Authoring primitives in vehicle-space metres. Each Part is one rigid, named unit.
The generated meshes keep editable rings, subdivisions, UVs and material tags.
"""
from math import pi,tau,sin,cos,atan2,hypot,acos,sqrt,radians,dist
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class Tile:
    """An atlas region in UV space (bottom left); equal ends sample a flat colour."""
    sheet: str
    rect: tuple

    @classmethod
    def cell(cls,sheet,i,j,cols,rows,pad=.22,flat=False):
        if not(0<=i<cols and 0<=j<rows and 0<=pad<.5):raise ValueError("invalid cell")
        a=.5 if flat else pad
        return cls(sheet,((i+a)/cols,1-(j+1-a)/rows,(i+1-a)/cols,1-(j+a)/rows))

def slot(m):return m.sheet if isinstance(m,Tile) else m
def mapuv(m,u,v):
    if not isinstance(m,Tile):return u,v
    x,y,r,t=m.rect
    return mix(x,r,u),mix(y,t,v)

from contextlib import contextmanager
X=(1.,0.,0.);Y=(0.,1.,0.);Z=(0.,0.,1.);O=(0.,0.,0.)
MX=(-1.,0.,0.);MY=(0.,-1.,0.);MZ=(0.,0.,-1.)
# Plane conventions for readable, outward graphics (right and up on the page).
FRONT=(MX,Z); REAR=(X,Z); RIGHT=(Y,Z); LEFT=(MY,Z); UP=(X,Y); DOWN=(X,MY)
def V(a,b,s=1.):return (a[0]+s*b[0],a[1]+s*b[1],a[2]+s*b[2])
def mul(a,s): return (a[0]*s,a[1]*s,a[2]*s)
def sub(a,b):return V(a,b,-1)
def dot(a,b):return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(v):
    k=hypot(*v)
    if k<1e-10: raise ValueError(('zero length',v))
    return mul(v,1/k)
def mix(a,b,t):return a+(b-a)*t
def lerp(a,b,t):return tuple(mix(i,j,t) for i,j in zip(a,b))
def lin(a,b,n): return [mix(a,b,i/n) for i in range(n+1)]
def clamp(a,l=0,h=1):return min(h,max(l,a))
def smooth(t):return clamp(t)**2*(3-2*clamp(t))
def interp(x,curve):
    if x<=curve[0][0]:return curve[0][1]
    for (a,b),(c,d) in zip(curve,curve[1:]):
        if x<=c:return mix(b,d,(x-a)/(c-a))
    return curve[-1][1]
def axes(n):
    n=unit(n)
    u=unit(cross(min((Z,Y,X),key=lambda a:abs(dot(n,a))),n))
    return u,cross(n,u)
def at(c,u,x,v,y):return V(V(c,u,x),v,y)
def rotaxis(p,n,t):
    n=unit(n)
    return V(V(mul(p,cos(t)),cross(n,p),sin(t)),n,dot(p,n)*(1-cos(t)))
def frame(c,u,v,w):
    return lambda q:V(at(c,u,q[0],v,q[1]),w,q[2])
def basis(c,plane):
    u,v=plane
    return frame(c,u,v,cross(u,v))
def rot(pivot,n,deg):return lambda p: V(pivot,rotaxis(sub(p,pivot),n,radians(deg)))
def circle(n,t0=0):return [(cos(t*tau/n+t0),sin(t*tau/n+t0)) for t in range(n)]
def rounded(w,h,r=0,n=3):
    a,b=w/2,h/2
    if min(a,b)<=0:raise ValueError(('bad extents',w,h))
    if r<1e-6: return [(-a,-b),(a,-b),(a,b),(-a,b)]
    r=min(r,a*.999,b*.999)
    out=[]
    for i,(sx,sy) in enumerate([(1,-1),(1,1),(-1,1),(-1,-1)]):
        for k in range(n+1):
            t=(i-1+k/n)*pi*.5
            out.append((sx*(a-r)+r*cos(t),sy*(b-r)+r*sin(t)))
    return out
def fillet(seq,r=.04,n=4,closed=False):
    if len(seq)<3 or r<1e-6:return seq
    out=[]
    for i,p in enumerate(seq):
        if not closed and (not i or i==len(seq)-1):
            out.append(p);continue
        a=seq[i-1]; b=seq[(i+1)%len(seq)]
        q=min(dist(a,p)*.475,dist(b,p)*.475,r)
        c=lerp(p,a,q/dist(a,p));d=lerp(p,b,q/dist(b,p))
        for t in lin(0,1,n):out.append(lerp(lerp(c,p,t),lerp(p,d,t),t))
    return out
def bez(a,b,c,d,n=10):
    return [lerp(lerp(lerp(a,b,t),lerp(b,c,t),t),lerp(lerp(b,c,t),lerp(c,d,t),t),t) for t in lin(0,1,n)]
def motion(name,gain,axis=X,c=O,kind='rot'):return (kind,name,gain,axis,c)
def slide(name,gain,axis=X):return motion(name,gain,axis,kind='trans')
def spin(name,gain,c,axis=Z):return motion(name,gain,axis,c)
class Scene:
    def __init__(self,prefix="Sample",common="Common"):
        self.prefix=prefix;self.common=common;self.parts={};self.keys=set();self.group='00 Body';self.shared=True
    def part(self,name,group=None,*,shared=None,anim=(),event='',show=None,shadow=False,inside=False,unsprung=False,extra='',tip='',origin=None,option='',uvlight=None):
        key=(self.common if (self.shared if shared is None else shared) else self.prefix)+'_'+name
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,60}',key) or key.lower() in self.keys:raise ValueError('repeated part '+key)
        meta=dict(group=group or self.group,anim=anim,event=event,show=show,shadow=shadow,inside=inside,unsprung=unsprung,extra=extra,tip=tip,option=option,uvlight=uvlight)
        p=Part(key,meta,origin)
        self.keys.add(key.lower())
        self.parts[key]=p
        return p
class Part:
    def __init__(self,key,meta,origin=None):
        self.key=key;self.meta=meta
        self.origin=origin if origin is not None else next((a[4] for a in meta['anim'] if a[0]=='rot'),O)
        self.verts=[]; self.faces=[]; self.uv=[]; self.smooth=[]; self.mats=[];self.ids=[];self.transform=None;self.reverse=False
    @contextmanager
    def local(self,f,invert=False):
        old=self.transform; was=self.reverse
        self.transform=f if old is None else lambda p:old(f(p))
        self.reverse=invert^was
        try:yield self
        finally:self.transform=old; self.reverse=was
    def vertex(self,v):
        i=len(self.verts)
        self.verts.append(self.transform(v) if self.transform else v)
        return i
    def row(self,pts):return [self.vertex(v) for v in pts]
    def indices(self,m,ids,uv=None,rev=False,sm=False):
        key=slot(m)
        if key not in self.mats:self.mats.append(key)
        self.ids.append(self.mats.index(key))
        n=len(ids)
        if uv is None:
            uv=[(0,0),(1,0),(1,1),(0,1)][:n] if n<=4 else [(.5+x*.5,.5+y*.5) for x,y in circle(n)]
        if len(uv)!=n or n<3: raise ValueError((self.key,'bad uv',n,len(uv)))
        if rev^self.reverse:ids=ids[::-1];uv=uv[::-1]
        self.faces.append(ids)
        self.uv.extend([mapuv(m,u,v) for u,v in uv])
        self.smooth.append(sm)
    def face(self,m,pts,uv=None,rev=False,sm=False,two=False):
        self.indices(m,self.row(pts),uv,rev,sm)
        if two:self.indices(m,self.row(pts),uv,not rev,sm)
    def quad(self,m,a,b,c,d,**kw):self.face(m,[a,b,c,d],**kw)
    def glass(self,m,c,w,h,plane,**opts):
        exterior=opts.pop('exterior','outer')
        self.plane(exterior,c,w,h,plane,**opts)
        self.plane(m,c,w,h,plane,rev=True,**opts)
    def plane(self,m,c,w,h,plane=REAR,r=0,n=3,uv=(0,0,1,1),two=False,rev=False):
        u,v=plane
        rect=rounded(w,h,r,n)
        self.face(m,[at(c,u,x,v,y) for x,y in rect],[(mix(uv[0],uv[2],.5+x/w),mix(uv[1],uv[3],.5+y/h)) for x,y in rect],rev=rev,two=two)
    def grid(self,m,rows,uv=None,*,rev=False,sm=True,loop=False,wrap=False,two=False):
        # Increasing column × increasing row is outward.
        jn=len(rows); k=len(rows[0])
        if jn<2 or k<2 or any(len(a)!=k for a in rows):raise ValueError((self.key,'bad grid'))
        ids=[self.row(r) for r in rows]
        for j in range(jn-1+wrap):
            l=(j+1)%jn
            for i in range(k-1+loop):
                ip=(i+1)%k
                idx=[ids[j][i],ids[j][ip],ids[l][ip],ids[l][i]]
                if uv is not None:
                    tx=[uv[j][i],uv[j][i+1],uv[j+1][i+1],uv[j+1][i]]
                else:tx=None
                self.indices(m,idx,tx,rev,sm)
        if two:self.grid(m,rows,uv,rev=not rev,sm=sm,loop=loop,wrap=wrap)
    def block(self,m,a,b):
        if any(x>=y for x,y in zip(a,b)):raise ValueError((self.key,a,b))
        v=self.row([(x,y,z) for z in (a[2],b[2]) for y in (a[1],b[1]) for x in (a[0],b[0])])
        for f in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]:
            self.indices(m,[v[j] for j in f])
    def box(self,m,c,w,d,h):
        delta=(w/2,d/2,h/2)
        self.block(m,sub(c,delta),V(c,delta))
    def panel(self,m,c,w,h,t,plane=REAR,r=0,n=3,bevel=0,front=None,back=None,openfront=False):
        # Centred rounded extrusion, with a chamfer in the local normal direction.
        u,v=plane; nz=cross(u,v); b=min(bevel,t*.48,min(w,h)*.46)
        d=t/2
        def ring(z,a):
            p=V(c,nz,z)
            return [at(p,u,x,v,y) for x,y in rounded(w-2*a,h-2*a,max(.00001,r-a) if r else 0,n)]
        sections=[ring(-d+b,0),ring(d-b,0)]
        if b>0:sections=[ring(-d,b)]+sections+[ring(d,b)]
        self.grid(m,sections,sm=r>0,loop=True)
        if back!='-':self.face(back or m,sections[0],rev=True)
        if not openfront:
            tx=[(.5+dot(sub(p,c),u)/w,.5+dot(sub(p,c),v)/h) for p in sections[-1]]
            self.face(front or m,sections[-1],tx)
    def rim(self,m,c,w,h,r,b,plane=REAR,n=3):
        u,v=plane
        rows=[[at(c,u,x,v,y) for x,y in rounded(w-2*a,h-2*a,max(.00001,r-a) if r else 0,n)] for a in (0,b)]
        self.grid(m,rows,loop=True,sm=False)
    def revolve(self,m,c,axis,profile,n=24,sm=True,caps=True,phase=0,uv=None):
        # profile pairs (axial offset, radius) from - to +. Increasing azimuth × axis.
        axis=unit(axis);u,v=axes(axis)
        cs=circle(n,phase)
        rows=[[at(V(c,axis,h),u,x*rad,v,y*rad) for x,y in cs] for h,rad in profile]
        self.grid(m,rows,sm=sm,loop=True,uv=uv)
        if caps:
            tx=[(.5+x*.5,.5+y*.5) for x,y in cs]
            self.face(m,rows[0],tx,rev=True)
            self.face(m,rows[-1],tx)
    def cyl(self,m,a,b,r,n=12,r2=None,caps=True,sm=True):
        self.revolve(m,a,sub(b,a),[(0,r),(dist(a,b),r if r2 is None else r2)],n,sm,caps)
    def disc(self,m,c,axis,r,n=20,two=False):
        u,v=axes(axis); cs=circle(n)
        self.face(m,[at(c,u,x*r,v,y*r) for x,y in cs],[(.5+x*.5,.5+y*.5) for x,y in cs],two=two)
    def tube(self,m,seq,r=.016,n=8,bend=0,closed=False,caps=True,sm=True,steps=4,uv_rate=None):
        seq=list(seq)
        if len(seq)<2+closed or min(dist(a,b) for a,b in zip(seq,seq[1:]+seq[:int(closed)]))<1e-9:raise ValueError('short or repeated path point')
        pts=fillet(seq,bend,steps,closed)
        path=[unit(sub(b,a)) for a,b in zip(pts,pts[1:]+([pts[0]] if closed else []))]
        rows=[]; cs=circle(n)
        for i,q in enumerate(pts):
            t=unit(V(path[i-1],path[i%len(path)])) if closed or 0<i<len(pts)-1 else path[0 if not i else -1]
            if not i:u=axes(t)[0]
            else:
                trial=V(u,t,-dot(u,t))
                # Orthogonal corners can align the old radial vector with the new tangent.
                # Recover in the old binormal plane without disturbing earlier meshes.
                u=unit(cross(v,t)) if hypot(*trial)<1e-8 else unit(trial)
            v=cross(t,u)
            rows.append([at(q,u,x*r,v,y*r) for x,y in cs])
        uv=None
        if uv_rate is not None or m=='inox':
            if uv_rate is None:uv_rate=.406
            # One cylindrical highlight profile, with a mild brushed finish along the pipe.
            lengths=[0]
            for a,b in zip(pts,pts[1:]+([pts[0]] if closed else [])):
                lengths.append(lengths[-1]+dist(a,b))
            uv=[[(i/n,s*uv_rate) for i in range(n+1)] for s in lengths]
        self.grid(m,rows,uv,loop=True,wrap=closed,sm=sm)
        if caps and not closed:self.face(m,rows[0],rev=True);self.face(m,rows[-1])
    def torus(self,m,c,axis,R,r,n=32,k=8):
        u,v=axes(axis)
        self.tube(m,[at(c,u,x*R,v,y*R) for x,y in circle(n)],r,k,closed=True)
