"""K9B artkit + EVF floor_art, driver_art & weatherkit. Returns PIL images."""
from math import sin,cos
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter

def grain(im,sigma=2.2,seed=9):
    a=np.float32(im);a[:,:,:3]+=np.random.default_rng(seed).normal(0,sigma,(*a.shape[:2],1)).astype('f')
    return Image.fromarray(np.uint8(np.clip(a,0,255)))

def screw2d(draw,x,y,r=8):
    for s,c,dx,dy in [(1.25,'#20282b',2,3),(1.14,'#11181d',0,0),(1,'#858482',0,0),(.88,'#cbc7ae',-1,-1),(.69,'#9e9b8e',0,0)]:
        s*=r;draw.ellipse((x-s+dx,y-s+dy,x+s+dx,y+s+dy),c)
    for a in (.49,2.061):
        u,v=cos(a)*r*.6,sin(a)*r*.6
        draw.line((x-u,y-v,x+u,y+v),'#323130',max(2,round(r*.31)))
def surface_maps(z,roughness,metal,occlusion,strength):
    # Height gradients in continuous texture space. Write companion maps
    # recognised by Enhanced, with the original diffuse left usable alone.
    dx=(np.roll(z,-1,1)-np.roll(z,1,1))*.5*strength
    dy=(np.roll(z,-1,0)-np.roll(z,1,0))*.5*strength
    nn=np.dstack((-dx,dy,np.ones_like(dx)))
    normal=127.5+127.5*nn/np.linalg.norm(nn,axis=2,keepdims=True)
    orm=np.dstack([np.broadcast_to(v,z.shape) for v in (occlusion,roughness,metal)])
    return tuple(Image.fromarray(image.clip(0,255).astype('uint8')) for image in (normal,255*orm))

def stock(seed,n,palette,base,yellow=False):
    if n<64 or n%2 or len(palette)<7:raise ValueError('even n>=64 and seven colours')
    rng=np.random.default_rng(seed)
    def soften(a,s):return gaussian_filter(a,s,mode='wrap')
    def noise(s):
        g=soften(rng.standard_normal((n,n)).astype('f'),s)
        return (g-g.mean())/g.std()
    grain=noise(.39)
    roll=noise((6.1,1.45))
    tone=noise(19.52)
    g=grain*3.011+roll*1.471+tone*1.36
    rgb=g[:,:,None]+np.array(base,dtype='f')
    bed=np.zeros((n,n),dtype='f')
    colors=np.array(palette,dtype='f')
    # A population of narrow and broad chips with random shear and orientation.
    for count,radius,ratio,inds,gain in [
        (.014,(.44,1.4),(.35,1.04),[0,1,2],.71),
        (.0035,(.914,2.44),(.357,.96),[1,3,4,0,5],.87),
        (.0019,(1.1,3.24),(.316,.878),[3,5,3,6],.81)]:
        m=round(n*n*count*(.694 if yellow else 1))
        def u(a,b):return rng.uniform(a,b,m)
        x=rng.integers(0,n,m);y=rng.integers(0,n,m)
        sx=u(-.5,.5);sy=u(-.5,.5);t=u(0,np.pi);c=np.cos(t);s=np.sin(t)
        a=u(*radius);b=a*u(*ratio);skew=u(-.45,.45)
        col=colors[rng.choice(inds,m)]*u(.859,1.15)[:,None]
        fade=u(.68,1.)*gain
        extent=round(radius[1]+1.22)
        for i in range(-extent,extent+1):
            for j in range(-extent,extent+1):
                dx=i+sx;dy=j+sy
                l=(c*dx+s*dy)/a;v=(dy*c-dx*s)/b
                r=(l+skew*np.abs(v))**2+v*v
                alpha=fade*((u(1.04,1.511)-r)*1.388).clip(0,1)
                ok=alpha>.01; xx=(x[ok]+i)%n; yy=(y[ok]+j)%n;k=alpha[ok]
                bed[yy,xx]=np.maximum(bed[yy,xx],k)
                rgb[yy,xx]+=(col[ok]-rgb[yy,xx])*k[:,None]
    # Hairline brush scuffs. Several fibres roughly follow each shoe stroke.
    rub=np.zeros_like(bed)
    for _ in range(n//5):
        a=rng.uniform(-1.11,1.11)
        cx,cy=rng.uniform(0,n,2)
        dist=rng.integers(12,123)
        shift=rng.uniform(-6,6)
        for strand in range(rng.integers(1,5)):
            t=np.linspace(-.5,.5,dist*2)
            f=(t*t*shift+rng.normal(0,.23,len(t))+rng.uniform(-4.,4.))
            d=dist*t*rng.uniform(.61,1.21)+rng.uniform(-12,12)
            x=np.rint(cx+np.sin(a)*d+np.cos(a)*f).astype('i')%n
            y=np.rint(cy+np.cos(a)*d-np.sin(a)*f).astype('i')%n
            rub[y,x]=rng.uniform(.2,1.)*(1-4*t*t)
    rub=soften(rub,.46)
    rgb+=rub[...,None]*[15,13,10]
    tex=Image.fromarray((rgb*.74+soften(rgb,(.64,.64,0))*.26).clip(0,255).astype('uint8'))

    height=.046*grain+.018*roll-.048*rub+.137*soften(bed,.57)
    rough=(.592 if yellow else .584)+.037*grain+.022*roll+.025*tone-.039*bed+.101*rub
    # Companion maps remain resident even at small screen footprints.
    # In a waxed sheet the relief is much softer than the colour details.
    def half(a):return a.reshape(n//2,2,n//2,2).mean(axis=(1,3))
    return tex,*surface_maps(half(height),half(rough.clip(.312,.77)),0,half(.986-.043*np.abs(rub)),1.69)
def rain_texture(seed=9167,w=2048,h=1024,count=18870):
    from PIL import Image,ImageDraw
    from random import Random
    rng=Random(seed)
    im=Image.new('RGBA',(w,h),(124,151,172,3))
    d=ImageDraw.Draw(im)
    for i in range(count):
        x=rng.uniform(-5,w+5);y=rng.uniform(-5,h+5)
        r=.65+(rng.random()**4)*3.61
        a=r*(.81+rng.random()*.251)
        b=r*(1+rng.random()*.587)
        def rect(x1,y1,x2,y2):return (x+a*x1,y+b*y1,x+a*x2,y+b*y2)
        if r>3.1 and rng.random()<.23:
            length=rng.uniform(6,28)
            d.line([(x,y),(x+rng.uniform(-2,2),y-length)],fill=(118,159,194,42),width=2)
        d.ellipse(rect(-1,-1,1,1),fill=(32,51,74,rng.randrange(68,168)))
        d.ellipse(rect(-.67,-.91,.96,.72),fill=(137,177,204,74))
        d.ellipse(rect(-.63,-.9,.15,-.39),fill=(235,245,255,rng.randrange(90,221)))
        d.arc(rect(-.91,-.83,1,.94),28,137,fill=(183,208,234,174),width=1)
    return im
