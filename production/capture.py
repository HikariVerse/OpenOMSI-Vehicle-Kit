"""Opt-in features of the EVF capture harness. No subprocess or shell here."""
from pathlib import Path
import re,csv,math
from math import atan2,degrees,hypot
def look(loc,target,fov,SAG=0.):
    x,y,z=loc
    dx,dy,dz=(b-a for a,b in zip(loc,target))
    return tuple(round(q,5) for q in (x,y,z+SAG,degrees(atan2(dx,dy)),degrees(atan2(dz,hypot(dx,dy))),fov))

def num(x,d=4):
    if not math.isfinite(x):raise ValueError('nonfinite input')
    return f'{x:.{d}f}'.rstrip('0').rstrip('.') or '0'

def drive_str(cmd):
    parts=[]
    for t,th,br,wh in cmd:
        a=' '.join((num(th),num(br),num(wh,5)))
        if parts and parts[-1].split(' ',1)[1]==a:continue
        parts.append(num(max(t-.004,0),3)+' '+a)
    text='/'.join(parts)
    if len(text)>31760:raise ValueError(len(text))
    return text

def configure(flags,env,case,seconds,folder):
    """Modify only the lab-created copy and process-local env. Reject arbitrary CLI/env strings."""
    allowed=set('camera drive snapshots passengers riders traffic timetable duty fields interval suspension settings'.split())
    if not isinstance(case,dict) or set(case)-allowed:raise ValueError('unknown case field')
    def integer(x):
        if type(x)!=int or x<0:raise ValueError(x)
        return str(x)
    for q in ('traffic','riders'):
        flags[flags.index('--'+q)+1]=integer(case.get(q,0))
    for key in ('passengers','timetable','suspension'):
        if type(case.get(key,False))!=bool:raise ValueError(key)
    if case.get('timetable'):flags.remove('--no-timetable-buses')
    if case.get('passengers') or case.get('riders') or case.get('duty'):
        flags.append('--passengers')
        env.update(OMSI_TRACE_PAX='pax.trace',OMSI_DEBUG_PAX='1',OMSI_DEBUG_HUMANS='1')
    if 'duty' in case:
        line,tour,trip=case['duty']
        if not all(re.fullmatch(r'[\w.-]+',x) for x in (line,tour)) or not re.fullmatch(r'\d{1,2}:\d{2}',trip):
            raise ValueError('line, tour and departure required')
        flags.extend(['--schedule','--line',line,'--tour',tour,'--trip',trip,'--keep-time'])
    if 'camera' in case:
        c=case['camera']
        if len(c)!=6 or not 0<c[-1]<180:raise ValueError('camera xyz yaw pitch fov')
        env['OMSI_CAM_VEHICLE']=','.join(num(x,5) for x in c)
    snaps=case.get('snapshots',[])
    if snaps:
        if sorted(set(snaps))!=snaps or not 0<snaps[0]<=snaps[-1]<seconds:raise ValueError('snapshot times')
        flags.extend(['--snapshots',','.join(num(x) for x in snaps)])
    if 'drive' in case:
        seq=case['drive'];prev=-1
        for t,a,b,w in seq:
            if not prev<t<=seconds or not (0<=a<=1 and 0<=b<=1 and -1<=w<=1):raise ValueError('drive samples')
            prev=t
        if not seq or seq[0][0]!=0:raise ValueError('need t=0')
        env['OMSI_DRIVE_PROFILE']=drive_str(seq)
    if 'fields' in case:
        names=case['fields'];interval=case.get('interval',.05)
        if not names or len(set(names))!=len(names) or not all(re.fullmatch('[A-Za-z_][A-Za-z_0-9]*',k) for k in names) or not .001<=interval<=seconds:raise ValueError('fields/interval')
        env.update(OMSI_DEBUG_VARS=','.join(names),OMSI_DEBUG_VARS_EVERY=str(interval))
    if case.get('suspension'):
        env.update(OMSI_SUSP_TRACE=str(folder/'susp.csv'),OMSI_WHEEL_TRACE='1',OMSI_DEBUG_PHYSICS=str(seconds))
    if 'settings' in case:
        cfg=Path(env['OMSI_USER_DIR'])/'settings.cfg'
        with cfg.open('a',encoding='utf8') as out:
            for k,v in case['settings'].items():
                if k not in ('standing_chance','ai_max_humans','passenger_mass','pax_no_ticket'):raise ValueError(k)
                out.write(k+'='+integer(v)+'\n')

def variables(log,fields):
    """Numeric debug channel only. Unknown string formats require original log."""
    rx=r'\] t=([\d.]+): ('+re.escape(fields[0])+r'=[^\r\n]+)'
    for t,line in re.findall(rx,Path(log).read_text(encoding='utf8',errors='replace')):
        data=dict(item.split('=',1) for item in line.split())
        yield dict(t=float(t),**{k:float(data[k]) for k in fields})

def moves(d):
    states={}
    with (d/'pax.trace').open('r',encoding='utf8') as fp:
        f=csv.reader(fp);next(f)
        for r in f:
            t,i,z=r[:3]
            if i not in states:states[i]={}
            if z not in states[i]:states[i][z]=float(t)
    return states

def passengers(folder):
    """Keep repeated visits. A rider may start seated or approach more than once."""
    history={}
    with (Path(folder)/'pax.trace').open(encoding='utf-8-sig',newline='') as f:
        rows=csv.reader(f);next(rows)
        for row in rows:
            t,rider,state=row[:3]
            path=history.setdefault(rider,[])
            if path and float(t)<path[-1][0]:raise ValueError('out-of-order passenger trace')
            if not path or path[-1][1]!=state:path.append((float(t),state))
    if not history:raise ValueError('no passenger evidence')
    def visited(s):return {k for k,p in history.items() if any(z==s for t,z in p)}
    entered=visited('WalkingInBusToPlace')
    return dict(history=history,initial=sorted(k for k,p in history.items() if p[0][1]=='SittingInBus'),
                approaching=sorted(visited('WalkingToBus')),boarded=sorted(entered),
                candidates_left=sorted(visited('BusComing')-entered),
                seated_after_entry=sorted(k for k in entered if any(s=='SittingInBus' and any(
                    y=='WalkingInBusToPlace' for _,y in history[k][:i]) for i,(_,s) in enumerate(history[k]))))
