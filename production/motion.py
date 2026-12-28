"""Door constraints, interpolated residuals and time inversion. No vehicle stations."""
from math import sin,cos,atan2,degrees,radians,hypot,sqrt,acos
from bisect import bisect_right
from .config import blk

def lut(rows,q):
    i=min(len(rows)-2,max(0,bisect_right(rows,(q,float('inf')))-1))
    (x,y),(z,t)=rows[i:i+2]
    return y+(t-y)*(q-x)/(z-x)

class Linkage:
    """Plan coordinates x outward, b from meeting stile towards jamb, metres."""
    def __init__(self,shaft,pin,guide,degrees_open,lower_shaft,roller,lever,plug,travel,stroke,steps=128):
        self.AX,self.AY=shaft;self.PX,self.PY=pin;self.GX,self.GY=guide
        self.LIMIT=degrees_open
        self.L=hypot(self.PX-self.AX,self.PY-self.AY)
        self.BETA=atan2(self.PX-self.AX,self.AY-self.PY)
        self.BX,self.BY=lower_shaft
        self.ROLLER,self.LEVER,self.PLUG,self.TRACK=roller,lever,plug,travel
        self.STROKE=list(map(tuple,stroke))
        if self.AY<=self.PY or min(steps,lever,travel,plug,degrees_open)<=0:raise ValueError('linkage branch or size')
        if self.STROKE[0]!=(0,0) or self.STROKE[-1]!=(1,1) or any(x>=y or a>b for (x,a),(y,b) in zip(self.STROKE,self.STROKE[1:])):raise ValueError('stroke')
        self.release=next(x for x,u in self.STROKE if u==1)
        if not 0<self.release<1:raise ValueError('need full plug before slide')
        self.tables=self.make_tables(steps)

    def entrance(self,q):
        """Moving P stays on circle A. Rotate panel until G lies on the straight slot."""
        t=radians(self.LIMIT*q)
        x=self.GX+(self.PX-self.GX)*cos(t)-(self.PY-self.GY)*sin(t)
        y=self.AY-sqrt(self.L**2-(x-self.AX)**2)
        return x-self.PX,y-self.PY,degrees(atan2(x-self.AX,self.AY-y)-self.BETA)

    def frontpoint(self,q,x,b):
        t=radians(self.LIMIT*q)
        dx,dy,_=self.entrance(q)
        return self.PX+dx+(x-self.PX)*cos(t)-(b-self.PY)*sin(t),self.PY+dy+(x-self.PX)*sin(t)+(b-self.PY)*cos(t)

    def lower(self,u):
        """A roller follows the lateral displacement only. The channel travels past it."""
        return degrees(acos((self.ROLLER-self.BX)/self.LEVER)-acos((self.ROLLER+self.PLUG*u-self.BX)/self.LEVER))

    def make_tables(self,steps):
        # Keep the same sample knots on the three front axes. Sample the rear
        # rocker more densely near the dead point to bound pin error.
        qs=[j/steps for j in range(steps+1)]
        front=[self.entrance(q) for q in qs]
        curves={k:[(u,v[j]) for u,v in zip(qs,front)]
                for j,k in enumerate(('kit_travel_x','kit_travel_y','kit_swing_angle'))}
        us=[1-(1-q)**2 for q in qs]
        curves['kit_lower_angle']=[(u,self.lower(u)) for u in us]
        curves['kit_outstroke']=self.STROKE
        return {k:[(round(a,7),round(b,7)) for a,b in rows] for k,rows in curves.items()}

    def values(self,q,r):
        if not (0<=q<=1 and 0<=r<=1):raise ValueError('travel outside 0..1')
        u=lut(self.tables['kit_outstroke'],r)
        rack=max(0,(r-self.release)/(1-self.release))
        v={k:lut(self.tables[k],q) for k in ('kit_travel_x','kit_travel_y','kit_swing_angle')}
        return dict(v,door_0=q,door_1=q,door_2=rack,door_3=rack,kit_plug=u,
                    kit_lower_angle=lut(self.tables['kit_lower_angle'],u),kit_f_angle=q*self.LIMIT,
                    kit_r_width=2*rack*self.TRACK)

    def residual(self,q,r):
        """Errors in metres; guide and roller b must remain within usable channels."""
        v=self.values(q,r)
        px=self.PX+v['kit_travel_x'];py=self.PY+v['kit_travel_y']
        t=radians(v['kit_f_angle']);a=self.BETA+radians(v['kit_swing_angle'])
        dx,dy=self.GX-self.PX,self.GY-self.PY
        t0=acos((self.ROLLER-self.BX)/self.LEVER)-radians(v['kit_lower_angle'])
        return dict(pin=hypot(px-self.AX-self.L*sin(a),py-self.AY+self.L*cos(a)),
                    slot=abs(px+dx*cos(t)-dy*sin(t)-self.GX),
                    guide_b=py+dx*sin(t)+dy*cos(t),
                    roller=abs(self.BX+self.LEVER*cos(t0)-self.ROLLER-self.PLUG*v['kit_plug']),
                    roller_b=self.BY-self.LEVER*sin(t0)-v['door_2']*self.TRACK)

    def osc(self):
        return f"""
(L.L.kit_r_q) (F.L.kit_outstroke) (S.L.kit_plug)
(L.L.kit_plug) (F.L.kit_lower_angle) (S.L.kit_lower_angle)
(L.L.door_0) (F.L.kit_travel_x) (S.L.kit_travel_x)
(L.L.door_0) (F.L.kit_travel_y) (S.L.kit_travel_y)
(L.L.door_0) (F.L.kit_swing_angle) (S.L.kit_swing_angle)
(L.L.door_0) {self.LIMIT} * (S.L.kit_f_angle)
(L.L.door_2) {2*self.TRACK} * (S.L.kit_r_width)
"""

def profile(points,closing=False,screen=None):
    """Ordered (seconds, observed travel), including both stops. screen(q) -> pixel."""
    if screen is not None:
        start=screen(0);span=screen(1)-start
        def projection(q):return (screen(q)-start)/span
        if not span or any(projection(i/128)>=projection((i+1)/128) for i in range(128)):
            raise ValueError('stile projection must be monotonic')
        def inverse(p):
            if p==0 or p==1:return p
            a,b=0,1
            for i in range(23):
                v=(a+b)/2
                if projection(v)<p:a=v
                else:b=v
            return round((a+b)*.5,7)

        def angular(points):
            # The meeting stile has very little projected travel as the door leaves
            # its seal. A frame of measurement error there implies a large angular jerk.
            # Match the measured 10..100% knots with a monotone cubic, leaving the stop
            # at rest. Keep the opening/closing inverse strictly one-to-one.
            pts=[(t,v) for t,v in points if v==0 or v>=inverse(.10)]
            d=[(b-a)/(y-x) for (x,a),(y,b) in zip(pts,pts[1:])]
            slopes=[0.]+[2*p*q/(p+q) for p,q in zip(d,d[1:])]+[0.]
            for i,((x,a),(y,b)) in enumerate(zip(pts,pts[1:])):
                n=max(3,round(80*(y-x)))
                for j in range(n):
                    u=j/n
                    h=a+(b-a)*u*u*(3-2*u)+(y-x)*u*(1-u)*((1-u)*slopes[i]-u*slopes[i+1])
                    yield x+(y-x)*u,h
            yield pts[-1]

    sec=points[-1][0]
    curve=[(t/sec,inverse(v) if screen is not None else v) for t,v in points]
    if closing:curve=[(1-t,v) for t,v in reversed(curve)]
    def ordered(c):
        if c[0]!=(0,0) or c[-1]!=(1,1) or any(x>=y or a>=b for (x,a),(y,b) in zip(c,c[1:])):
            raise ValueError('stop overshoot, repeated travel or missing endpoint')
    ordered(curve)
    if screen is not None:curve=list(angular(curve))
    curve=[(round(x,7),round(y,7)) for x,y in curve]
    ordered(curve)
    return sec,curve,[(y,x) for x,y in curve]

def constants(values,curves):
    return ''.join(blk('const',k,v) for k,v in values.items())+''.join(
        blk('newcurve',k)+''.join(blk('pnt',x,y) for x,y in points)
        for k,points in curves.items())
