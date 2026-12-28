"""Prepare a NEW copy of the tiny panel lab with axis or paint exercises."""
import argparse
import json
import shutil
import struct
import zlib
from pathlib import Path
import jig


def palette():
    """A 6-bin RGB calibration target, no artwork or image library required."""
    def chunk(tag, data):
        return (struct.pack('>I',len(data))+tag+data+
                struct.pack('>I',zlib.crc32(tag+data)))
    colors=[(25,43,68),(181,193,191),(24,150,203),(80,253,114),(255,210,89),(220,48,39)]
    row=b'\0'+b''.join(bytes(rgb)*64 for rgb in colors)
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',384,64,8,2,0,0,0))+
            chunk(b'IDAT',zlib.compress(row*64,9))+chunk(b'IEND',b''))


def paint(original,dest):
    vehicle=Path('Vehicles/Bench')
    panel=vehicle/'Model/panel.cfg'
    config=(original/panel).read_text(encoding='ascii')
    header='[CTC]\nColorscheme\nTexture\\Styles\n0\n\n[CTCTexture]\nbench_body\nswatch.png\n\n'
    # A second, offset marker above the moving piece indicates that the setvar arrived.
    # The original rightmost lamp always reflects the true end-of-stroke state.
    marker=('\n[mesh]\nLampOn.o3d\n\n[visible]\nbench_band\n1\n\n[newanim]\n'
            'origin_trans\n0\n0\n0\norigin_rot_x\n0\norigin_rot_y\n0\norigin_rot_z\n0\n'
            'anim_trans\nbench_band\n-0.68\n')
    shutil.copytree(original,dest)
    (dest/panel).write_text(header+config+marker,encoding='ascii',newline='\n')
    with (dest/vehicle/'Script/vars.txt').open('a',encoding='ascii',newline='\n') as h:
        h.write('\nbench_band\n')
    folder=dest/vehicle/'Texture/Styles'
    folder.mkdir()
    shutil.copyfile(original/vehicle/'Texture/swatch.png',folder/'citrus.png')
    (folder/'harbour.png').write_bytes(palette())
    (folder/'options.cti').write_text(
        '[item]\nCitrus\nbench_body\ncitrus.png\n\n[setvar]\nbench_band\n0\n\n'
        '[item]\nHarbour\nbench_body\nharbour.png\n\n[setvar]\nbench_band\n1\n',
        encoding='utf-8-sig',newline='\r\n')


def create(name,output):
    if name not in ('rise','hinge','paint'):
        raise ValueError('exercise must be rise, hinge or paint')
    data=Path(__file__).resolve().parents[1]/'examples'
    original=data/'Lab'
    dest=Path(output).resolve()
    if dest.is_relative_to(original):
        raise ValueError('use a new folder outside the fixture')
    if name=='paint':
        paint(original,dest)
        print('Prepared',name,dest)
        return
    panel=Path('Vehicles/Bench/Model/panel.cfg')
    text=(original/panel).read_text(encoding='ascii')
    def block(key):
        return jig.render(json.loads((data/(key+'.json')).read_text(encoding='utf-8-sig')))[0]
    old=block('slide')
    if text.count(old)!=1:
        raise ValueError('original panel animation does not match slide.json')
    result=text.replace(old,block(name)+('\n'+old if name=='hinge' else ''))
    shutil.copytree(original,dest)
    (dest/panel).write_text(result,encoding='ascii',newline='\n')
    print('Prepared',name,dest)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('exercise',choices=['rise','hinge','paint'])
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    create(args.exercise,args.out)
