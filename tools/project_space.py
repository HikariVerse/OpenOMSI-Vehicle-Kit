"""Read-only footprint of one explicitly selected project. No install autodetection."""
import os,sys,collections
from pathlib import Path
def scope(p):
    if p[0]=='Governance':return '治理与验证'
    if p[0]=='Film':return '/'.join(p[:2])
    if 'runs' not in p:return '/'.join(p[:2]) if p[0]=='NJL' and len(p)>2 else p[0]
    if 'cache' in p and ('profile' in p or 'Session' in p):return 'runs / 引擎缓存'
    if 'content' in p or 'Install' in p:return 'runs / 隔离部署'
    if p[-1].endswith(('.png','.jpg','.wav','.mp4')):return 'runs / 图像与声音'
    if p[-1].endswith(('.log','.txt','.trace','.csv')):return 'runs / 测量与日志'
    return 'runs / 其他'
def measure(root):
    stats=collections.defaultdict(lambda:[0,0]); todo=[(root,())];skip=0
    while todo:
        d,p=todo.pop()
        with os.scandir(d) as it:
            for f in it:
                a=p+(f.name,)
                s=f.stat(follow_symlinks=False)
                if f.is_symlink() or getattr(s,'st_file_attributes',0)&1024:skip+=1;continue
                if f.is_dir(follow_symlinks=False):todo.append((f.path,a));continue
                b=stats[scope(a)];b[0]+=s.st_size;b[1]+=1
    for k,(n,c) in sorted(stats.items(),key=lambda x:-x[1][0]):print(f'{n/1e9:9.3f} GB {c:8d}  {k}')
    print('总字节与文件数',*map(sum,zip(*stats.values())),'跳过链接',skip)
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('project_space.py <directory>')
    measure(Path(sys.argv[1]).resolve(strict=True))
