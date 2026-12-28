"""Procedural mono sources. Do not infer any licensing for recorded or speech inputs."""
from pathlib import Path
from math import pi
import re
from .config import blk
import numpy as np, scipy.signal as sp, hashlib,io,csv,wave
FS=48000
TAU=2*np.pi
def timeline(sec):return np.arange(round(FS*sec))/FS
def sin(phase):return np.sin(TAU*phase)
def wavefreq(f):return sin(np.cumsum(f)/FS)
def envelope(t,pairs):return np.interp(t,*zip(*pairs),left=0,right=0)
def pulse(t,delay=0,attack=.004,decay=.18):
    dt=np.maximum(t-delay,0)
    return -np.expm1(-dt/attack)*np.exp(-dt/decay)
def band(a,lo=38,hi=7400,n=2):
    return sp.sosfilt(sp.butter(n,[lo,hi],fs=FS,btype='bandpass',output='sos'),a)
def random(t,lo=80,hi=5400,seed=4):
    noise=band(np.random.default_rng(seed).normal(size=len(t)),lo,hi)
    return noise/max(1e-12,np.std(noise))
def normal(x):return x/max(1e-9,np.max(abs(x)))
def room(x,strength=1):
    a=x.copy()
    for d,g in [(3.8,.173),(5.03,.136),(8.17,-.098),(14.92,.073),(19.08,-.049),(31.97,.026),(63.4,.013)]:
        n=round(d*FS/1000)
        if n<len(a):a[n:]+=x[:-n]*(g*strength)
    return a
def taper(x,attack=.0017,end=.008):
    n=round(FS*attack);k=round(FS*end)
    x=x.copy()
    x[:n]*=.5-.5*np.cos(np.linspace(0,pi,n))
    x[-k:]*=.5+.5*np.cos(np.linspace(0,pi,k))
    return x
def looped(x,f=.157):
    n=int(FS*f)
    w=.5-.5*np.cos(np.linspace(0,pi,n))
    return np.r_[x[n:-n],x[-n:]*(1-w)+x[:n]*w]
def strike(t,when,base,tail,seed=1,tick=.2,bloom=.12):
    """Compound soft strike with a plate response, plastic edge and short glass tremor."""
    dt=t-when
    wave=0
    for i,(r,a,k) in enumerate([(1,.75,1),(1.59,.43,.76),(2.73,.39,.69),(4.17,.25,.43),(5.53,.106,.67),(9.18,.121,.39)]):
        wave+=a*pulse(t,when,.0011,tail*k)*sin(dt*base*r+.035*sin((5+i)*dt)+i*.135)
    wave+=random(t,61,547,seed+54)*pulse(t,when,.0013,tail*.461)*.64
    wave+=random(t,1040,6781,seed+13)*pulse(t,when,.0006,.012)*tick
    wave+=bloom*random(t,200,1764,seed+32)*pulse(t,when+.002,.0018,tail*1.109)
    return wave

def hiss(t,when,tail,seed,sharp=.72):
    s=random(t,744,9162,seed)+sharp*.647*random(t,3278,4707,seed+509)
    s*=pulse(t,when,.004,tail)*(.828+.17*sin(19*t)+.1*sin(33.1*t))
    s+=random(t,167,913,seed+810)*.53*pulse(t,when,.014,tail*1.2)
    return s

def actuation(t,delay,b,kinetic,seed):
    return strike(t,delay,b,.018,seed,.74,.07)+kinetic*strike(t,delay+.021,b*1.187,.029,seed+1,.52,.11)
def piezo(t,f,duration,offset=0,seed=1):
    u=np.maximum(t-offset,0)
    # Ceramic resonator, attack chirp, softening voltage and a small ring-down.
    phase=f*u+.108*sin(11.81*u)*np.exp(-25*u)+.035*sin(8.1*u)+.171*(1-np.exp(-77*u))
    signal=sin(phase)+.098*sin(phase*2+.127)+.064*sin(phase*3+.31)+.017*sin(phase*4+.8)
    signal*=1+.037*sin(52.173*u)+.013*sin(106*u)
    env=(1-np.exp(-u/.00383))*(.84+.16*np.exp(-u/.087))*np.exp(-np.maximum(u-duration,0)/.0129)
    c=random(t,1251,7503,seed)*.026*pulse(t,offset,.0009,.0176)
    return signal*env+c
def randomcycle(t,lo,hi,seed):
    return looped(random(timeline(len(t)/FS+.125),lo,hi,seed),.125)

def orders(t,modes,seed,depth,base=40):
    # Exactly four seconds at 48 kHz, integral sideband cycles at the seam.
    if len(t)!=4*FS:raise ValueError('orders requires timeline(4)')
    x=0.
    n=randomcycle(t,22,137,seed)
    ph0=.0033*sin(1.5*t+seed*.021)+.00124*sin(11.25*t)+.00039*n
    for i,(order,gain) in enumerate(modes):
        a=base*order
        if abs(round(a*4)-a*4)>=.00001 or not 0<a<FS*.45:raise ValueError('nonperiodic or aliased mode')
        phase=a*t+ph0*order+.036*sin(t*(i+9)*.75+seed*.0133)
        amp=1+depth*sin((3+.25*i)*t+.39*i)+.028*sin(13.5*t)+.026*n
        x=x+amp*gain*sin(phase+.165*i**2+seed*.003)
    return x

class Bank:
    def __init__(self,folder):
        self.assets={}
        self.root=Path(folder)
        self.root.mkdir(exist_ok=False,parents=True)
    def add(self,key,x,peak,description,loop=False,recipe=''):
        if not re.fullmatch('[A-Za-z][A-Za-z_0-9-]*',key) or key in self.assets:raise ValueError(key)
        x=np.asarray(x,dtype=float)
        if not 0<peak<.992 or x.ndim!=1 or len(x)<512 or not np.isfinite(x).all():raise ValueError(key)
        if not loop:x=taper(x)
        if np.max(np.abs(x))<1e-6:raise ValueError("silent source")
        x=normal(x)*peak
        path=self.root/(key+'.wav')
        with path.open('xb') as sink,wave.open(sink,'wb') as h:
            h.setparams((1,2,FS,0,'NONE',''))
            h.writeframes(np.rint(x*32767).astype('<i2').tobytes())
        self.assets[key]=[path.name,description,recipe,len(x),FS,1,round(peak,4),round(np.sqrt(np.mean(x*x)),5),loop,hashlib.sha256(path.read_bytes()).hexdigest()]
    def manifest(self):
        out=io.StringIO()
        w=csv.writer(out,lineterminator='\n')
        w.writerow('file description recipe samples rate channels peak rms loop sha256'.split())
        w.writerows(self.assets.values())
        return out.getvalue()

class Mix:
    def __init__(self,bank,sag=0.,running=(),gain=1.):
        self.bank=bank;self.sag=sag;self.running=set(running);self.gain=gain;self.code=''
    def put(self,name,level,pos=None,r=2.,event='',rate=None,curves=(),gates=(),once=False,kind='',view=0):
        assert name in self.bank.assets,name
        if name in self.running:
            assert not event and rate is not None and not once
            level*=self.gain
        file=name+'.wav'
        m=blk('sound',file,level) if rate is None else blk('loopsound',file,FS,*rate,level)
        if pos is not None:m+=blk('3d',pos[0],pos[1],pos[2]+self.sag,r)
        if kind:m+=blk(kind)
        if view:m+=blk('viewpoint',view)
        for key,pts in curves:
            m+=blk('volcurve',key)+''.join(blk('pnt',*p) for p in pts)
        for key,q,rel in gates:m+=blk('conditionSingle',key,q,rel)
        if event:m+=blk('trigger',event)
        elif once:m+=blk('noloop')
        self.code+=m
