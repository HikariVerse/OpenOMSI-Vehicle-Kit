"""Cabin and display bindings. Inputs are already in vehicle XYZ, before sag."""
from .config import blk
from typing import NamedTuple
import re

class Screen(NamedTuple):
    var:str
    font:str
    width:int
    height:int
    rgb:tuple
    align:int=0

def declarations(slots,batch,offset=0):
    """Reserve indices only for placeholders actually in the exported model."""
    used={m['texture'][3:-4] for o in batch['objects'] for m in o['materials']
          if m['texture'].startswith('tt_') and m['texture'].endswith('.png')}
    if used-slots.keys():raise KeyError(used-slots.keys())
    table={};body=''
    for k,sc in slots.items():
        if k not in used:continue
        table['tt_'+k+'.png']={'text':offset+len(table)}
        body+=blk('texttexture_enh',sc.var,sc.font,sc.width,sc.height,0,*sc.rgb,sc.align,1)
    return body,table

class Cabin:
    def __init__(self,sag=0.):
        self.sag=sag;self.points=[];self.links=[];self.places=[]
    def point(self,x,y,z):
        self.points.append((x,y,z+self.sag))
        return len(self.points)-1
    def chain(self,*indices,oneway=False):
        if len(indices)<2 or any(i<0 or i>=len(self.points) for i in indices):raise ValueError(indices)
        for a,b in zip(indices,indices[1:]):
            if self.points[a]==self.points[b]:raise ValueError('zero link')
            self.links.append((a,b,oneway))
    def place(self,x,y,z,height,angle,fold=(),light=''):
        """height=0 standing. For a flip seat supply (available,taken) variable names."""
        if len(fold) not in (0,2) or height<0:raise ValueError('passpos')
        self.places.append(blk('passpos',x,y,z+self.sag,height,angle,*fold)+light)
    def emit(self,entries,exits,driver,driver_light='',no_sale=True):
        if not entries or not exits or not self.links:raise ValueError('incomplete cabin graph')
        if not all(0<=i<len(self.points) for i in [*entries,*exits]):raise ValueError('invalid portal')
        x,y,z,h,a=driver
        path=''.join(blk('pathpnt',*p) for p in self.points)+''.join(blk('pathlink_oneway' if one else 'pathlink',a,b) for a,b,one in self.links)
        cabin=''.join(blk('entry',i)+('{noticketsale}\n\n' if no_sale else '') for i in entries)
        cabin+=''.join(blk('exit',i) for i in exits)
        cabin+=blk('drivpos',x,y,z+self.sag,h,a)+driver_light+''.join(self.places)
        return path,cabin

def bindings(*texts):
    """Inventory local variables and external requirements. Does not infer host ownership."""
    groups={}
    for text in texts:
        for line in text.splitlines():
            if line.strip().startswith("'"):continue
            for op,key in re.findall(r'\(([A-Z]\.[A-Z$])\.([A-Za-z0-9_]+)\)',line):
                groups.setdefault(op,set()).add(key)
    return {k:sorted(v) for k,v in groups.items()}

EMPTY_SERVICE="""{macro:kit_announce_init}
-1 (S.L.IBIS_TerminusIndex) (S.L.IBIS_TerminusCode) (S.L.IBIS_RouteIndex) (S.L.target_index_int)
-1 (S.L.kit_prior_row) (S.L.kit_prior_code) (S.L.kit_prior_ri) (S.L.kit_prev_stop) (S.L.kit_tt_row)
0 (S.L.IBIS_busstop) (S.L.IBIS_LinieKurs) (S.L.IBIS_Linie_Suffix) (S.L.IBIS_Linie_Complex)
' Empty in free play until an actual sign choice or a duty is received.
' The passenger simulation reads the route in the very first frame, even unpowered.
1 (S.L.kit_refresh)
-1 (S.L.kit_ledfont) (S.L.kit_uifont)
{end}
{trigger:ai_scheduled_settarget}
(L.L.AI_target_index) (S.L.IBIS_TerminusIndex) (M.V.GetTerminusCode) (S.L.IBIS_TerminusCode)
(L.$.SetLineTo) $RemoveSpaces (S.$.kit_line)
1 (S.L.kit_explicit) (S.L.kit_refresh)
{end}
"""
