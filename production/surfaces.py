"""Section work from K9B R04 loft, surf and mesh. XYZ right/forward/up."""
from math import sqrt, copysign
from .geometry import *

def ellipse_corner(u,start):
 a=clamp((abs(u)-start)/(1.-start))
 return 1-sqrt(max(0,1-a*a))

def ease_into_pillar(u,start,end):
 # Quarter ellipse with its vertical tangent exactly on the aperture's last station.
 a=clamp((abs(u)-start)/(end-start))
 return 1-sqrt(max(0,1-a*a))

def shell(u,z,width,depth,return_depth,start,end=1.):
    """All station functions take z in metres. Signed return_depth sets wrap direction."""
    if not 0<=start<end<=1:raise ValueError('corner stations')
    return (width(z)*u,depth(z)+return_depth(z)*ease_into_pillar(u,start,end),z)

def loft(part,m,fn,us,zs,reverse=False,skip=None):
    """Cut holes on station boundaries. skip(i,j) masks a single patch."""
    if min(len(us),len(zs))<2 or any(a>=b for t in (us,zs) for a,b in zip(t,t[1:])):raise ValueError('unordered stations')
    # Arc length at a middle station, not independent per face.
    rows=[[fn(u,z) for u in us] for z in zs]
    def arc(ps):
        ds=[0.]
        for a,b in zip(ps,ps[1:]):ds.append(ds[-1]+dist(a,b))
        return [s/ds[-1] for s in ds]
    x=arc(rows[len(zs)//2]);y=arc([r[len(us)//2] for r in rows])
    idx=[part.row(r) for r in rows]
    normals={}
    for j,z in enumerate(zs):
        for i,u in enumerate(us):
            w=sub(fn(min(us[-1],u+.00028),z),fn(max(us[0],u-.00028),z))
            v=sub(fn(u,min(zs[-1],z+.0017)),fn(u,max(zs[0],z-.0017)))
            normals[idx[j][i]]=unit(cross(v,w) if reverse else cross(w,v))
            if not i or not j or (skip and skip(i-1,j-1)):continue
            part.indices(m,[idx[j-1][i-1],idx[j-1][i],idx[j][i],idx[j][i-1]],
                         [(x[i-1],y[j-1]),(x[i],y[j-1]),(x[i],y[j]),(x[i-1],y[j])],reverse,True)
    # Like R04 flowing_normals, apply on these vertices only, in author space.
    if part.transform is not None: return {}
    return normals

def extrude(part,m,profile,a,b,axis=0,smooth=False):
    profile=list(profile)
    area=sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(profile,profile[1:]+profile[:1]))
    if not area or a==b or axis not in (0,1,2):raise ValueError('degenerate profile')
    if (area<0)!=(axis==1):profile=profile[::-1]
    lo,hi=[[( (z,x,y),(x,z,y),(x,y,z) )[axis] for x,y in profile] for z in sorted((a,b))]
    part.grid(m,[lo,hi],sm=smooth,loop=True)
    part.face(m,lo,rev=True);part.face(m,hi)

def inset(part,m,center,w,h,plane,window,print_material=None):
    """R04 inset_uv constructed before triangulation. No backing quad under ink.
    window=(horizontal offset, vertical offset, width, height) in plane coordinates.
    Leave print_material empty for an opening."""
    x,y,a,b=window
    if min(a,b)<=0 or abs(x)+a/2>=w/2 or abs(y)+b/2>=h/2:raise ValueError('inset outside panel')
    u,v=plane
    outer=rounded(w,h)
    inner=[(x+copysign(a/2,i),y+copysign(b/2,j)) for i,j in outer]
    def points(row):return [at(center,u,i,v,j) for i,j in row]
    for j in range(4):
        row=[outer[j-1],outer[j],inner[j],inner[j-1]]
        part.face(m,points(row),[(.5+i/w,.5+k/h) for i,k in row])
    if print_material is not None:part.face(print_material,points(inner))

def repeat(part,draw,count,offset,mirror=None):
    """Copy geometry on one rigid. Reflection axis is local to each instance."""
    if mirror not in (None,0,1,2):raise ValueError(mirror)
    for i in range(count):
        def place(q):
            return V(tuple(-x if k==mirror else x for k,x in enumerate(q)),offset,i)
        with part.local(place,invert=mirror is not None):draw(part,i)
