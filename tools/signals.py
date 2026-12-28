"""Add a training-only state controller, bitmap segment font and indicator to the lab."""
import argparse
from pathlib import Path
import shutil
import struct
from lab import HOME
from workshop import newdir
import o3d

# Each of the seven rows is a five-bit integer, leftmost pixel high.
GLYPHS={
 '0':[14,17,19,21,25,17,14], '1':[4,12,4,4,4,4,14], '2':[14,17,1,2,4,8,31],
 '3':[30,1,1,14,1,1,30], '4':[2,6,10,18,31,2,2], '5':[31,16,16,30,1,1,30],
 '6':[14,16,16,30,17,17,14], '7':[31,1,2,4,8,8,8], '8':[14,17,17,14,17,17,14],
 '9':[14,17,17,15,1,2,12], '-':[0,0,0,14,0,0,0],
 'A':[14,17,17,31,17,17,17], 'C':[15,16,16,16,16,16,15],
 'F':[31,16,16,30,16,16,16], 'K':[17,18,20,24,20,18,17], 'L':[16,16,16,16,16,16,31],
 'N':[17,25,25,21,19,19,17], 'O':[14,17,17,17,17,17,14],
 'P':[30,17,17,30,16,16,16], 'R':[30,17,17,30,20,18,17],
 'U':[17,17,17,17,17,17,14], 'X':[17,17,10,4,10,17,17],
}


def font(folder):
    folder.mkdir()
    # Technical texture for a self-drawn 5x7 readout. 24-bit BMP, bottom row first.
    cell,height=24,32
    width=len(GLYPHS)*cell
    raw=bytearray(width*height*3)
    lines=['[newfont]','Bench5','Bench5.bmp','Bench5.bmp',str(height),'0','']
    for i,(name,rows) in enumerate(GLYPHS.items()):
        left=i*cell
        lines+=['[char]',name,str(left),str(left+cell-1),'0','']
        for y,row in enumerate(rows):
            for x in range(5):
                if row & (16>>x):
                    for yy in range(2+4*y,6+4*y):
                        pos=((height-1-yy)*width+left+4*x+2)*3
                        raw[pos:pos+12]=bytes([255])*12
    head=struct.pack('<2sIHHI',b'BM',54+len(raw),0,0,54)
    info=struct.pack('<IiiHHIIiiII',40,width,height,1,24,0,len(raw),2835,2835,0,0)
    (folder/'Bench5.bmp').write_bytes(head+info+raw)
    (folder/'Bench5.oft').write_text('\n'.join(lines),encoding='ascii',newline='\r\n')


def make(folder,reverse_indicator=False):
    lab=HOME/'examples/Lab'
    spec=HOME/'examples/signals'
    root=newdir(folder,lab,spec)
    shutil.copytree(lab,root,dirs_exist_ok=True)
    d=root/'Vehicles/Bench'
    font(root/'Fonts')
    for a,b in [('names.txt','vars.txt'),('strings.txt','strings.txt'),
                ('control.osc','panel.osc'),('map.txt','rates.txt')]:
        shutil.copyfile(spec/a,d/'Script'/b)
    bus=d/'Bench.bus'
    text=bus.read_text(encoding='ascii')
    assert text.count('[script]')==1
    bus.write_text(text.replace('[script]','[stringvarnamelist]\n1\nScript\\strings.txt\n\n[script]'),encoding='ascii',newline='\r\n')
    model=d/'Model'
    cfg=model/'panel.cfg'
    old=cfg.read_text(encoding='ascii').replace('bench_arrived','bench_permit')
    header='[texttexture]\nbench_status\nBench5\n168\n32\n0\n98\n255\n226\n\n'
    footer=('\n[mesh]\nIndicator.o3d\n\n[matl]\ndisplay.png\n0\n[matl_alpha]\n2\n'
            '[matl_noZwrite]\n[useTextTexture]\n0\n')
    cfg.write_text(header+old+footer,encoding='ascii',newline='\r\n')
    shutil.copyfile(d/'Texture/swatch.png',d/'Texture/display.png')
    # World X right, Y forwards, Z up. Raw vertices and normals are XZY.
    points=[(-.47,1.995,0,1),(.62,1.995,1,1),(.62,2.205,1,0),(-.47,2.205,0,0)]
    verts=[(x,z,-.039,0,0,-1,u,v) for x,z,u,v in points]
    tris=[o3d.from_blender(t) for t in [(0,1,2),(0,2,3)]]
    if reverse_indicator:  # Deliberate negative control: no normals or UVs changed.
        tris=[(a,c,b) for a,b,c in tris]
    o3d.write(model/'Indicator.o3d',verts,[(*t,0) for t in tris],
              [('display.png',(1,1,1,1,0,0,0,1,1,1,1))])
    print('Ready:',root)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--reverse-indicator',action='store_true',help='intentional culling fault for lesson F61')
    args=p.parse_args()
    make(args.output,args.reverse_indicator)
