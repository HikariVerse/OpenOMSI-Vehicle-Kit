"""Procedural part of R06 roll_resonance. No clip bank, mic or vehicle events."""
import math
import numpy as np
from scipy import signal
SR=48000
TAU=2*math.pi
def grid(sec):
    return np.arange(round(SR*sec))/SR
def fade(t,start,width):
    return np.sin(np.clip((t-start)/width,0,1)*math.pi*.5)**2
def gate(t,start,duration,attack=.01,release=.035):
    return fade(t,start,attack)*(1.-fade(t,start+duration-release,release))
def filt(x,lo,hi,n=2):
    return signal.sosfilt(signal.butter(n,[lo,hi],fs=SR,btype='bandpass',output='sos'),x)
def scale(x):
    return x/max(1e-7,x.std())
def tone(f):return np.sin(TAU*np.cumsum(f)/SR)
MODES={
 'steel':[(404,.038,.24),(955,.023,.34),(1547,.047,.27),(2345,.019,.35),(3013,.031,.2),(4679,.014,.13)],
 'trim':[(214,.022,.32),(376,.019,.35),(713,.012,.41),(1069,.011,.31),(1610,.007,.14),(2507,.004,.09)],
 'pane':[(157,.067,.37),(311,.041,.44),(422,.032,.22),(782,.047,.19),(1136,.023,.177),(2124,.031,.07)],
 'floor':[(81,.046,.47),(126,.031,.57),(185,.067,.36),(211,.077,.22),(382,.024,.21),(1086,.016,.095)],
 'bracket':[(121,.032,.22),(239,.037,.24),(283,.054,.32),(660,.039,.28),(985,.026,.31),(1625,.048,.16),(2464,.018,.105)]
}
class Hit:
    def __init__(self,duration,seed):
        self.r=np.random.default_rng(seed);self.t=grid(duration)
        self.x=self.t*0
    def noise(self,a,b):
        return scale(filt(self.r.standard_normal(len(self.x)),a,b))
    def strike(self,start,g,kind,rate=1.,length=1.,frict=.33):
        u=self.t-start
        active=(u>=0)&(u<.57);t=u[active]
        if not len(t):raise ValueError("strike outside buffer")
        burst=self.r.standard_normal(len(t))
        y=np.zeros_like(t)
        for pitch,duration,weight in MODES[kind]:
            f=pitch*rate*(1.+self.r.uniform(-.012,.012))
            fall=duration*length*self.r.uniform(.91,1.09)
            y+=weight*np.exp(-t/fall)*np.sin(TAU*f*(t-.00009*np.exp(-t*147))+self.r.uniform(-.8,.8))
        y+=frict*scale(filt(burst,310,7200 if kind=='steel' else 2850))*np.exp(-t/(.004*length))
        y+=.26*frict*scale(filt(burst,98,710))*np.exp(-t/(.028*length))
        self.x[active]+=g*y*fade(t,0,.00072)
    def hits(self,pattern):
        for item in pattern:self.strike(*item)
        return self
    def scrub(self,start,end,g,band):
        t=self.t
        buff=.76+.24*scale(filt(self.r.standard_normal(len(t)),9,80))
        self.x+=g*gate(t,start,end-start,.013,.036)*buff*self.noise(*band)
        return self
    def tail(self):
        sig=filt(self.x,100,3900)
        for delta,g in [(6.5,.083),(12.9,.105),(21.4,-.092),(28.3,.081),(46.82,-.068),(79.4,.042),(105.4,.037),(147.1,.023),(213.2,-.009)]:
            n=round(SR*.001*delta)
            self.x[n:]+=g*sig[:-n]
        return self.x
