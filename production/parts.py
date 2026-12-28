"""Unbranded component recipes. Fictional local dimensions. No installation stations."""
from .geometry import *
from .surfaces import inset

def sample(table,t):
 for (a,*lo),(b,*hi) in zip(table,table[1:]):
  if t<=b:
   s=max(0,(t-a)/(b-a))
   return [x+s*(y-x) for x,y in zip(lo,hi)]
 return table[-1][1:]
def outline(curve,r):
    # Tangent bisectors on a loop, oriented counter-clockwise in XZ.
    for i,p in enumerate(curve):
        a=curve[i-1];b=curve[(i+1)%len(curve)]
        u,v=(p[0]-a[0])/dist(a,p),(p[1]-a[1])/dist(a,p)
        x,y=(b[0]-p[0])/dist(b,p),(b[1]-p[1])/dist(b,p)
        s=r/max(1.1,1+u*x+v*y)
        yield (p[0]-(v+y)*s,p[1]+(u+x)*s)
def grip_back(p,m,stations,opening,warp,outer_roll=.003,inner_roll=.002):
    """stations: (height, half width, near grip edge, far grip edge).
    warp(x,h,depth_fraction) returns XYZ. Both grips share row indices."""
    SHAPE=list(stations)
    G0,G1=opening
    if not (0<G0<G1<len(SHAPE)-1 and all(0<a<b<r for h,r,a,b in SHAPE)
            and all(x[0]<y[0] for x,y in zip(SHAPE,SHAPE[1:]))):
        raise ValueError("invalid grip stations")
    shell_shape=warp
    # Faces on both sides with two rectangular topological holes. Fillet the
    # throat. Each grip remains open when viewed from the back or the seat.
    grid=[[(x,h) for x in (-r,-b,-a,-.5*a,0,.5*a,a,b,r)] for h,r,a,b in SHAPE]
    for depth in (0,1):
        ids=[p.row([shell_shape(*pt,depth) for pt in row]) for row in grid]
        for j,(bottom,top) in enumerate(zip(ids,ids[1:])):
            for i in range(8):
                if i in (1,6) and G0<=j<G1:continue
                p.indices(m,[bottom[i],bottom[i+1],top[i+1],top[i]],rev=bool(depth),sm=True)
    def lip(seq,r,inner):
        profiles=[(0,1),(1,.847),(1,.153),(0,0)]
        rings=[[shell_shape(*pt,d) for pt in outline(seq,s*r)] for s,d in profiles]
        p.grid(m,rings,loop=True,rev=inner)
    outer=grid[0]+[row[-1] for row in grid[1:-1]]+grid[-1][::-1]+[row[0] for row in grid[-2:0:-1]]
    lip(outer,-outer_roll,False)
    for k in (1,6):
        edge=[grid[j][k+1] for j in range(G0,G1+1)]+[grid[j][k] for j in range(G1,G0-1,-1)]
        lip(edge,inner_roll,True)

def seat(p,m,pad,w=.46,d=.43,h=.58):
    """Teaching profiles. The seat origin is at the cushion, facing +Y."""
    stations=[(h*z,w*r,w*a,w*b) for z,r,a,b in [
        (0,.47,.21,.32),(.52,.5,.24,.35),(.68,.49,.30,.36),
        (.72,.49,.25,.40),(.88,.46,.24,.38),(.93,.44,.29,.34),
        (1,.39,.22,.31)]]
    def warp(x,z,t):
        u=2*x/w
        return x,-d*.43-.14*z+.024*u*u+t*(.025+.006*abs(u)),z-.036*u*u*smooth(z/h)
    grip_back(p,m,stations,(2,5),warp)
    # R04 station interpolation and nonlinear cheek; close the pad at both ends.
    profile=[(0,.36,-.02),(.12,.45,.005),(.5,.475,0),(.90,.47,.009),(1,.41,-.026)]
    rows=[]
    for v in lin(0,1,15):
        width,z=sample(profile,v)
        rows.append([(w*width*u,d*(v-.45),z+.013*abs(u)**3.1) for u in lin(-1,1,12)])
    base=[[(x,y,-.055) for x,y,z in row] for row in rows]
    p.grid(pad,rows);p.grid(m,base,rev=True)
    for k in (0,-1):
        p.grid(m,[base[k],rows[k]],rev=k==-1)
        p.grid(m,[[row[k] for row in base],[row[k] for row in rows]],rev=k==0)

def rail(p,m,clamp_mat,path,r=.016,bend=.072,collar=.036):
    p.tube(m,path,r,12,bend,steps=6,uv_rate=.5)
    for q,b in ((path[0],path[1]),(path[-1],path[-2])):
        if dist(q,b)<2*collar:raise ValueError('extend straight before clamp')
        p.revolve(clamp_mat,q,sub(b,q),[(0,1.9*r),(.2*collar,1.9*r),
                  (.34*collar,1.36*r),(.93*collar,1.27*r),(collar,1.12*r)],16)

def window(p,c,w,h,plane,trim,inner,outer,b=.025,r=.053,depth=.035):
    u,v=plane
    def ring(t,k):
        return [at(V(c,cross(u,v),t),u,x,v,y) for x,y in rounded(w-2*k,h-2*k,max(.001,r-k),6)]
    a=depth/2
    p.grid(trim,[ring(-a,0),ring(a,0),ring(a,b),ring(-a,b)],loop=True,wrap=True,sm=False)
    p.glass(inner,c,w-b,h-b,plane,exterior=outer,r=max(.001,r-b/2),n=6)

def door_leaf(p,c,w,h,plane,trim,inner,outer,bar=.064,kick=.22):
    u,v=plane
    glass_h=h-kick-2*bar
    center=V(c,v,kick/2)
    inset(p,trim,c,w,h,plane,(0,kick/2,w-2*bar,glass_h))
    window(p,center,w-2*bar,glass_h,plane,trim,inner,outer,r=.001)
    for sign in (-1,1):
        p.panel(trim,V(c,u,sign*(w/2-.013)),.026,h,.037,plane,r=.006,bevel=.002)

def tire(p,m,c,axis,r,width,bore,n=56):
    if not 0<bore<.84*r or width<=0:raise ValueError('tire dimensions')
    ring=[(-.38*width,bore),(-.48*width,.83*r),(-.5*width,.9*r),
          (-.465*width,.972*r),(-.398*width,r)]
    profile=ring[:]
    for k in (-.24,0,.24):
        profile.extend([(width*(k+b),r*s) for b,s in ((-.022,1),(-.014,.978),(.014,.978),(.022,1))])
    profile.extend([(-x,y) for x,y in reversed(ring)])
    profile.append(profile[0])
    p.revolve(m,c,axis,profile,n,caps=False,uv=[[(i/n,j/(len(profile)-1)) for i in range(n+1)] for j in range(len(profile))])

def dial(p,c,plane,body,face,ticks,r=.072,count=41):
    u,v=plane;n=cross(u,v)
    p.revolve(body,c,n,[(-.021,r),(.004,r),(.007,.96*r),(.007,.89*r),(0,.89*r)],48,caps=False)
    p.disc(face,c,n,.9*r,48)
    for j,a in enumerate(lin(radians(-130),radians(130),count-1)):
        t=V(mul(v,cos(a)),u,sin(a));x=cross(t,n)
        p.plane(ticks,V(V(c,n,.0009),t,.78*r),r*.022,r*(.16 if j%5==0 else .078),(x,t))

def button(p,c,plane,case,legend,w=.031,h=.044,depth=.014):
    p.panel(case,c,w,h,depth,plane,r=min(w,h)*.12,bevel=.002,front=legend)

def lamp(p,c,plane,reflector,emit,glass,r=.05):
    n=cross(*plane)
    p.revolve(reflector,c,n,[(-.64*r,.2*r),(-.35*r,.69*r),(0,r),(.05*r,r)],32,caps=False)
    p.disc(emit,V(c,n,-.35*r),n,.68*r,32)
    p.disc(glass,V(c,n,.048*r),n,r,32)
