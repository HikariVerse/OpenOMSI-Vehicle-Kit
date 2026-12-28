"""Isolated openOMSI check, GLB, offscreen and input capture.
Adapted from K9B probe.py, rig.py, testdrive.py. Every run has a NEW output directory.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import wave

HOME = Path(__file__).resolve().parent.parent


def hashfile(f):
    with f.open('rb') as h:
        return hashlib.file_digest(h,'sha256').hexdigest()


def dump(f, obj):
    f.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def safe_files(root):
    if root.is_symlink() or getattr(root,'is_junction',lambda:False)():
        raise ValueError('no links in source')
    for f in root.rglob('*'):
        if f.is_symlink() or getattr(f,'is_junction',lambda:False)() or not f.resolve().is_relative_to(root):
            raise ValueError('linked path '+str(f))
        if f.is_file() and f.suffix.lower() in {'.exe','.dll','.cmd','.bat','.com','.ps1','.lnk'}:
            raise ValueError('lab accepts content, not executable files: '+str(f))
        if f.is_file():
            yield f


def environment(base, root, backend, seed):
    profile=base/'profile'
    has_pack=(root/'Sounds'/'pack.json').is_file()
    ambience=root/'Sounds' if has_pack else profile/'ambience-fixture'
    paths={'OMSI_ROOT':root,'OMSI_CONTENT':root,'OMSI_CACHE_DIR':profile/'cache',
           'HOME':profile,'OMSI_USER_DIR':profile/'user',
           'TEMP':profile/'temp','TMP':profile/'temp',
           'OMSI_AMBIENCE_DIR':ambience}
    for f in paths.values():
        f.mkdir(exist_ok=True,parents=True)
    pack=ambience/'pack.json'
    if has_pack:
        data=json.loads(pack.read_text(encoding='utf-8'))
        if not isinstance(data,dict) or not isinstance(data.get('takes'),list):
            raise ValueError('check the local Sounds/pack.json (expected a UTF-8 object with takes[])')
    else:
        # This build can fetch a large ambience archive automatically. Muting alone
        # doesn't prevent it, and offscreen record enables ambience independently.
        with pack.open('x',encoding='utf-8',newline='\n') as h:
            h.write('{"name":"Workshop isolated test","takes":[]}\n')
    (paths['OMSI_USER_DIR']/'settings.cfg').write_text(
        'version=6\nambient='+('1' if has_pack else '0')+'\n'+
        'navigator=0\ninfo_bar=0\nmirror_hud=0\nhardware_id=0\nshare_my_bus=0\nchat=0\nmachine_translation=0\nupdate_check=0\nupdate_notify=0\ndisable_plugins=1\npresence=0\ndiscord_status=0\n'
        'head_tracking=0\nff_enabled=0\nvoice_enabled=0\nvsync=0\nhead_movement=0\n'
        'resolution=960x540\nframe_generation=off\nrender_scale=1\nupscaler=off\n'
        'graphics_api='+backend+'\n',encoding='utf-8')
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('OMSI_','WGPU_','RUST_LOG'))}
    env.update({k:str(x) for k,x in paths.items()})
    env.update(OMSI_NO_UPDATE='1',OMSI_BACKGROUND='1',OMSI_MUTE='1',OMSI_SEED=str(seed),
               OMSI_TRACKIR_NATIVE='0',WGPU_BACKEND=backend,RUST_LOG='info',OMSI_FIXED_SCALE='1',
               OMSI_RENDER_OCCLUDED='1')
    return env


def digest(text, base):
    warnings=[line for line in text.splitlines() if re.search(r'\b(?:WARN|ERROR|panic|FATAL)\b',line,re.I)]
    (base/'warnings.txt').write_text('\n'.join(warnings),encoding='utf-8')
    rows=re.findall(r'input script: ([\w.$]+) = Some\(\((?:Some\(([-+.\deE]+)\)|None), "(.*?)"\)\)',text)
    with (base/'variables.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['order','name','value','text'])
        for i,row in enumerate(rows):
            w.writerow([i+1,*row])
    return len(warnings),rows


def sourced(root, path, suffix):
    f=(root/path).resolve()
    if not f.is_relative_to(root) or f.suffix.lower()!=suffix or not f.is_file():
        raise ValueError(f'not an entry below lab: {path}')
    return f.relative_to(root).as_posix()


SUMMARY = {'log pose':'bus at ', 'log clock':'clock ', 'log mouse':'mouse steering '}


def verify_inputs(data,rows,text):
    wanted=[c[4:] for _,c in data if c.startswith('log ') and c not in SUMMARY]
    faults=[]
    if wanted!=[row[0] for row in rows]:
        faults.append('log variables missing, extra or out of order')
    lines=[s.split('input script: ',1)[1] for s in text.splitlines() if 'input script: ' in s]
    for item,key in SUMMARY.items():
        found=[x for x in lines if x.startswith(key)]
        if len(found)!=sum(c==item for _,c in data) or any(x.startswith('bus at None') for x in found):
            faults.append('check '+item)
    bad=[x for x in lines if x.startswith('trigger ') and x.endswith('-> false')]
    if bad:
        faults+=bad
    return faults


def plan(file, seconds, delay=0, pixel_scale=1.0):
    if not 0.1<=pixel_scale<=10.0:
        raise ValueError('provide a physical-to-logical display ratio, such as 1.25')
    data=json.loads(file.read_text(encoding='utf-8-sig'))
    cues=[]
    for t,cmd in data:
        t=float(t)+delay
        if not 0<=float(t)<seconds or not re.fullmatch(
            r'(?:(?:trigger|key|keydown|keyup|log) [a-zA-Z0-9_.:$-]+|shot [a-zA-Z0-9_-]+\.png|move \d+,\d+|click(?: down| up)?|press|release|drag -?\d+,-?\d+)',cmd):
            raise ValueError('unknown or out of range cue: '+str([t,cmd]))
        if pixel_scale!=1.0 and cmd.startswith(('move ','drag ')):
            name,xy=cmd.split()
            cmd=name+' '+','.join(str(round(int(q)/pixel_scale)) for q in xy.split(','))
        cues.append((float(t),cmd))
    if not cues or cues!=sorted(cues,key=lambda c:c[0]):
        raise ValueError('expected ordered cues')
    shots=[c.split(' ',1)[1] for _,c in cues if c.startswith('shot ')]
    if len({s.lower() for s in shots})!=len(shots):
        raise ValueError('use a unique name per capture')
    return ';'.join(f't={t:.3f} {c}' for t,c in cues),shots,sum(c.startswith('log ') and c not in SUMMARY for _,c in cues)


def record_info(path,duration):
    with wave.open(str(path),'rb') as stream:
        if (stream.getframerate(),stream.getnchannels(),stream.getsampwidth())!=(48000,2,2):
            raise ValueError('expected stereo PCM16 48 kHz')
        frames=stream.getnframes()
        if not frames or abs(frames/48000-duration)>.10:
            raise ValueError(f'recording duration differs: {frames}/48000 vs {duration}')
        active=False
        todo=frames
        while todo:
            n=min(todo,48000)
            part=stream.readframes(n)
            if len(part)!=n*4:
                raise ValueError('truncated WAV')
            active=active or any(part)
            todo-=n
    return dict(frames=frames,seconds=frames/48000,nonzero=active,sha256=hashfile(path))


def execute(args):
    base=args.out.resolve()
    exe=args.exe.resolve(strict=True)
    original=args.lab.resolve(strict=True)
    if not (original/'.workshop-lab').is_file() or (original/'openomsi.exe').exists():
        raise ValueError('provide an isolated content root with .workshop-lab, never a game installation')
    if base.is_relative_to(original) or base.is_relative_to(exe.parent):
        raise ValueError('outputs belong outside content and program directories')
    bus=sourced(original,args.bus,'.bus')
    if args.mode in ('capture','session','bench','record'):
        scene=sourced(original,args.map,'.cfg')
    files=sorted(safe_files(original))
    base.mkdir(exist_ok=False,parents=True)
    root=base/'content'
    shutil.copytree(original,root)
    env=environment(base,root,args.backend,args.seed)
    index={f.relative_to(original).as_posix():hashfile(root/f.relative_to(original)) for f in files}
    identity=hashfile(exe)
    hot={}
    if args.warm_from:
        src=args.warm_from.resolve()
        if json.loads((src/'inputs.json').read_text(encoding='utf8'))['exe_sha256']!=identity:
            raise ValueError('different engine; use cold cache')
        for f in (src/'profile/cache').glob('pipelines-'+args.backend+'-*.bin'):
            if f.resolve().is_relative_to(src) and f.is_file():
                hot[f.name]=hashfile(f)
                shutil.copyfile(f,base/'profile/cache'/f.name)
        if not hot:
            raise ValueError('no matching pipeline file')
    soundpack=Path(env['OMSI_AMBIENCE_DIR'])/'pack.json'
    ambience={'kind':'provided' if soundpack.is_relative_to(root) else 'empty-local',
              'path':soundpack.relative_to(base).as_posix(),'sha256':hashfile(soundpack)}
    dump(base/'inputs.json',dict(exe_sha256=identity,bus=bus,files=index,mode=args.mode,warm=hot,ambience=ambience))
    common=['--root',str(root),'--bus',bus,'--no-plugins']
    if args.mode in ('capture','session','bench','record'):
        common+=['--map',scene,'--view',args.view,'--traffic','0','--radius',str(args.radius),
                 '--time',args.time,'--date',args.date,'--no-timetable-buses','--dirt','0','--riders','0']
        if args.hof:
            common+=['--hof',args.hof]
        if args.paint:
            common+=['--paint',args.paint]
        if args.weather:
            common+=['--weather',sourced(original,args.weather,'.owt')]
    if args.spawn:
        common+=['--spawn='+args.spawn]
    if args.autostart:
        common+=['--autostart']
    if args.idle:
        env['OMSI_DRIVE_PROFILE']='0 0 0'
    if getattr(args,'scenario',None):
        sys.path.insert(0,str(HOME))
        from production.capture import configure
        scenario=json.loads(args.scenario.read_text(encoding='utf-8-sig'))
        configure(common,env,scenario,args.seconds,base/'capture')
        dump(base/'scenario.json',scenario)
    def call(label, flags, wanted=(), nlogs=0):
        folder=base/label
        folder.mkdir()
        log=folder/'engine.log'
        err=folder/'stderr.log'
        cmd=[str(exe),*flags]
        dump(folder/'recipe.json',dict(command=cmd,environment={k:v for k,v in env.items() if k.startswith(('OMSI_','WGPU_','RUST_LOG'))}))
        print('RUN',label,flush=True)
        t=time.monotonic()
        code=None
        try:
            with log.open('wb') as out,err.open('wb') as e:
                opt={}
                if sys.platform=='win32':
                    si=subprocess.STARTUPINFO()
                    si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
                    si.wShowWindow=0
                    opt.update(startupinfo=si,creationflags=subprocess.CREATE_NO_WINDOW)
                if args.mode=='session':
                    if sys.platform!='win32':
                        raise RuntimeError('session mode requires Windows and pywin32')
                    import private_run
                    code=private_run.run(cmd,env,folder,out,e,args.timeout)
                else:
                    code=subprocess.run(cmd,cwd=folder,env=env,stdout=out,stderr=e,stdin=subprocess.DEVNULL,
                                        timeout=args.timeout,**opt).returncode
        finally:
            text=log.read_text(encoding='utf-8',errors='replace')+'\n'+err.read_text(encoding='utf-8',errors='replace')
            nw,rows=digest(text,folder)
            missing=[f for f in wanted if not (folder/f).is_file() or (folder/f).stat().st_size<16]
            result=dict(exit=code,wall_seconds=round(time.monotonic()-t,3),warning_lines=nw,
                        missing=missing,variables_observed=len(rows),variables_expected=nlogs)
            result['unexpected_fetch']=('ambience: downloading' in text.lower() or
                (base/'profile/user/ambience.zip.part').exists() or (base/'profile/user/ambience.unpacking').exists())
            if label=='session':
                result['input_faults']=verify_inputs(actions,rows,text)
                result['pixel_scale']=args.pixel_scale
                result['mouse_events']=re.findall(r'::mouse\] mouse event ([^\s]+)',text)
            if label=='record' and code==0 and 'take.wav' not in missing:
                try:
                    import mix
                    result['wav']=record_info(folder/'take.wav',args.seconds)
                    result['mix']=mix.export(folder/'mix.txt',folder/'voices.csv')
                    if result['wav']['frames']!=result['mix']['frames']:
                        raise ValueError('capture trace and WAV disagree')
                except (ValueError,OSError,EOFError,wave.Error) as exc:
                    result['record_error']=str(exc) or type(exc).__name__
            if label=='check' and code==0:
                try:
                    obj=json.loads(log.read_text(encoding='utf-8-sig'))
                    dump(folder/'report.json',obj)
                    result['json']=bool(obj.get('ok')) and obj.get('errors',0)==0
                    result['warnings']=obj.get('warnings')
                except ValueError:
                    result['json']=False
            dump(folder/'result.json',result)
            print(result,flush=True)
        if code or missing or result.get('unexpected_fetch') or result.get('record_error') or len(rows)<nlogs or result.get('input_faults') or result.get('json',True)==False:
            raise RuntimeError('output incomplete, inspect '+str(folder))
    if args.mode in ('check','bench'):
        call('check',['--check',str(root/bus),'--root',str(root),'--deep'])
    if args.mode in ('preview','bench'):
        call('preview',common+['--export-glb',str(base/'preview'/'readback.glb')],['readback.glb'])
    if args.mode=='record':
        folder=base/'record'
        env.update(OMSI_RECORD=str(args.picture_rate),OMSI_AUDIO_TRACE=str(folder/'mix.txt'))
        flags=common+['--offscreen',str(folder/'take.png'),'--size',args.size,'--drive',str(args.seconds)]
        if args.triggers:
            flags+=['--triggers',args.triggers]
        call('record',flags,['take.wav','mix.txt','take.png','take_frames/f00000.jpg'])
    if args.mode in ('capture','bench'):
        def capture(label,seconds,triggers):
            flags=common+['--offscreen',str(base/label/'frame.png'),'--size',args.size,'--drive',str(seconds)]
            if triggers:
                flags+=['--triggers',triggers]
            call(label,flags,['frame.png'])
        if args.mode=='capture':
            capture('capture',args.seconds,args.triggers)
        else:
            request='bench_on@0.05,bench_request@0.15'
            capture('locked',1.0,'bench_request@0.15')
            capture('half',.48,request)
            capture('arrived',1.0,request)
            capture('reset',1.88,request+',bench_reset@1.05')
    if args.mode=='session':
        env['OMSI_INPUT'],shots,nlogs=plan(args.cues,args.seconds,args.delay,args.pixel_scale)
        actions=json.loads(args.cues.read_text(encoding='utf-8-sig'))
        dump(base/'cues.json',actions)
        if args.perf:
            env.update(OMSI_PROFILE='1',OMSI_PROFILE_JSON=str(base/'session/profile.json'),
                       OMSI_GPU_TIMERS='1',OMSI_TRACE_LOOK=str(base/'session/frames.csv'))
        if args.audio:
            env.update(OMSI_AUDIO_TRACE=str(base/'session/mix.txt'))
        call('session',common+['--no-menu','--exit-after',str(args.seconds),'--drive-keys',args.keys],
             shots+(['profile.json','frames.csv'] if args.perf else [])+(['mix.txt'] if args.audio else []),nlogs)
    print('Process and file checks only. Inspect diagnostics and visuals before signing off.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['check','preview','capture','bench','session','record'])
    p.add_argument('--lab',type=Path,default=HOME/'examples/Lab')
    p.add_argument('--bus',default='Vehicles/Bench/Bench.bus')
    p.add_argument('--map',default='maps/Bench/global.cfg')
    p.add_argument('--exe',required=True,type=Path)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--seconds',type=float,default=20)
    p.add_argument('--warm-from',type=Path)
    p.add_argument('--delay',type=float,default=0)
    p.add_argument('--timeout',type=int,default=240)
    p.add_argument('--triggers',default='')
    p.add_argument('--picture-rate',type=float,default=.35,help='record mode JPEG frames/s')
    p.add_argument('--autostart',action='store_true',help='explicit autostart in capture/record only')
    p.add_argument('--idle',action='store_true',help='send zero drive profile in capture/record')
    p.add_argument('--spawn',help='three numbers e.g. --spawn=150,23,0 in capture/record')
    p.add_argument('--view',default='driver')
    p.add_argument('--size',default='960x540')
    p.add_argument('--time',default='12:00')
    p.add_argument('--date',default='2018-06-18')
    p.add_argument('--weather')
    p.add_argument('--seed',type=int,default=5291)
    p.add_argument('--radius',type=int,default=0)
    p.add_argument('--paint')
    p.add_argument('--hof')
    p.add_argument('--backend',default='dx12',choices=['dx12','vulkan'])
    p.add_argument('--keys',default='arrows',choices=['arrows','simple','omsi','wasd'])
    p.add_argument('--pixel-scale',type=float,default=1.0,
                   help='divide move and drag screenshot coordinates by display scale in session (125%% = 1.25)')
    p.add_argument('--cues',type=Path,default=HOME/'examples/cues.json')
    p.add_argument('--perf',action='store_true')
    p.add_argument('--audio',action='store_true')
    p.add_argument('--scenario',type=Path,help='Optional EVF-derived JSON for capture only. See manual 19.')
    args=p.parse_args()
    if args.scenario and (args.mode!='capture' or args.idle):
        p.error('scenario requires capture without --idle')
    if not 0<=args.seconds<=86400 or args.timeout<=0:
        p.error('check time limits')
    if args.mode=='record' and not (0.2<=args.seconds<=120 and 0<args.picture_rate<=60):
        p.error('record: 0.2..120s, picture rate >0 and <=60')
    if args.mode not in ('record','capture') and (args.idle or args.autostart or args.spawn or args.triggers):
        p.error('use --idle --autostart --spawn --triggers only with capture or record')
    if args.spawn and not re.fullmatch(r'-?\d+(?:\.\d+)?(?:,-?\d+(?:\.\d+)?){2}',args.spawn):
        p.error('--spawn=x,y,heading')
    execute(args)


if __name__=='__main__':
    main()
