"""R06 column envelope and eye checks. Angles in degrees. Triangles in author XYZ."""
import numpy as np, math
from scipy.spatial.transform import Rotation
def box(tris,c,axis):
    w=tris-c
    z=w@axis
    p=w-z[:,:,None]*axis
    # min projection onto any fixed radial vector lower-bounds the norm of every point in the triangle.
    t=p.mean(axis=1)
    t/=np.maximum(1.e-12,np.linalg.norm(t,axis=1)[:,None])
    ri=np.maximum(0.,(p*t[:,None,:]).sum(2).min(1))
    ro=np.sqrt((p*p).sum(2).max(1))
    return np.array([ri,ro,z.min(1),z.max(1)]).T

def split(t):
    a,b,c=np.moveaxis(t,1,0);ab=(a+b)*.5;ac=(a+c)*.5;bc=(b+c)*.5
    return np.concatenate([np.stack(i,axis=1)for i in [(a,ab,ac),(ab,b,bc),(bc,c,ac),(ab,bc,ac)]])

def wheelsurface(q,origin,axis,pitch=.003):
    axis=np.asarray(axis,float);axis=axis/np.linalg.norm(axis)
    b=box(q,origin,axis)
    # Circular radius bins of 3 mm. Only use bins that intersect actual faces.
    edges=np.arange(0,b[:,1].max()+2*pitch,pitch)
    assert b[:,1].max()<edges[-1]
    bins=[]
    for a,d in zip(edges,edges[1:]):
        m=b[(b[:,0]<=d)&(b[:,1]>=a)]
        if len(m):bins.append([a,d,m[:,2].min(),m[:,3].max()])
    return np.array(bins)

def margin(shape,face,c,axis,want=.13):
    axis=np.asarray(axis,float);axis=axis/np.linalg.norm(axis)
    def distance(t):
        b=box(t,c,axis)
        r0,r1,z0,z1=np.moveaxis(b[:,:,None],1,0)
        x0,x1,y0,y1=shape.T
        dr=np.maximum(0,np.maximum(r0-x1,x0-r1))
        dz=np.maximum(0,np.maximum(z0-y1,y0-z1))
        return np.sqrt((dr*dr+dz*dz).min(1))
    nearest=want
    for i in range(7):
        d=distance(face)
        if not len(d):break
        if i==6:
            nearest=min(nearest,d.min())
            break
        idx=(d<nearest)&(np.linalg.norm(face[:,1:]-face[:,:1],axis=2).max(1)>.0006)
        if (~idx).any():nearest=min(nearest,d[~idx].min())
        face=split(face[idx&(d<nearest)])
    return nearest
def rot(t):return Rotation.from_euler('x',t,degrees=True)
def direction(pose):
    yaw,pitch=pose[-2:]
    return rot(-pitch)*Rotation.from_euler('z',yaw,degrees=True)

def project(a,pose,extra=(0.,0.,0.),size=(2560,1440)):
    d=np.array(pose[:3])+np.array(extra)
    v=direction(pose).apply(a-d)
    assert v[:,1].min()>0.09
    f=size[1]/(2*math.tan(math.radians(pose[3]/2)))
    return np.array(size)*.5+f*v[:,[0,2]]/v[:,1:2]*[1,-1]

def inside(a,w,h):
    for axis,bound,sign in [(0,0,1),(1,0,1),(0,w,-1),(1,h,-1)]:
        result=[]
        if not len(a):break
        p=a[-1];ep=(p[axis]-bound)*sign
        for q in a:
            eq=(q[axis]-bound)*sign
            if (ep<0)!=(eq<0):result.append(p+(q-p)*(ep/(ep-eq)))
            if eq>=0:result.append(q)
            p,ep=q,eq
        a=np.array(result)
    return a

def area(poly):
    if len(poly)<3:return 0.
    p,q=poly.T
    return abs(p@np.roll(q,1)-q@np.roll(p,1))*.5

def silhouette(mesh,edges,coord):
    # Scan polygon edges at subpixel resolution over the central pad. All upper edges,
    # including the top radius, count as occluders. No rim, no badge, no back cap.
    e=mesh[edges]
    a,b=np.moveaxis(e,1,0)
    keep=(a[:,0]-b[:,0])**2>1.e-16
    a,b=a[keep],b[keep]
    qs=(coord[:,None]-a[:,0])/(b[:,0]-a[:,0])
    uv=a[:,1]+qs*(b[:,1]-a[:,1])
    uv[(qs < -1e-9)|(qs > 1+1e-9)]=np.inf
    return uv.min(1,initial=np.inf)

def segment_index(faces):
    return np.unique(np.sort(np.concatenate([faces[:,[0,1]],faces[:,[0,2]],faces[:,[1,2]]]),axis=1),axis=0)

def coverage(points,pose,size=(1920,1080)):
    """pose=(eye_x,eye_y,eye_z,vertical_fov,yaw,pitch). Supply a connected convex outline."""
    p=project(np.asarray(points,float),pose,size=size)
    if area(p)<=0:raise ValueError("edge-on target")
    return area(inside(p,*size))/area(p)
