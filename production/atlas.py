"""Row pack decals, grow RGB but preserve alpha. Supply your own licensed text painter."""
from PIL import Image,ImageFilter
from .geometry import Tile
def canvas(w,h,bg=None):
    return Image.new('RGBA',(int(w),int(h)),bg or (0,0,0,0))
class Decals:
    def __init__(self,name,W=2048,H=2048,gap=9):
        self.name=name;self.W=W;self.H=H;self.gap=gap;self.tiles={}
    def new(self,key,w,h,bg=None):
        if key in self.tiles:raise ValueError('duplicate decal '+key)
        im=canvas(w,h,bg)
        self.tiles[key]=im
        return im
    def render(self):
        atlas=canvas(self.W,self.H)
        x=y=self.gap
        line=0;uv={}
        for key,im in sorted(self.tiles.items(),key=lambda p:-p[1].height):
            w,h=im.size
            if x+w+self.gap>atlas.width:
                y+=line+self.gap*2;x=self.gap;line=0
            if y+h+self.gap>atlas.height or x+w+self.gap>atlas.width:
                raise ValueError((self.name,'atlas full',key,x,y,w,h))
            atlas.alpha_composite(im,(x,y))
            uv[key]=[(x+.5)/self.W,1-(y+h-.5)/self.H,(x+w-.5)/self.W,1-(y+.5)/self.H]
            x+=w+2*self.gap;line=max(h,line)
        # Underpaint transparent edges so mip filtering does not leave black edges.
        alpha=atlas.getchannel('A')
        bg=atlas.convert('RGB')
        for n in range(2):
            mask=alpha.filter(ImageFilter.MaxFilter(3))
            ext=bg.filter(ImageFilter.MaxFilter(3))
            bg.paste(ext,(0,0),Image.eval(alpha,lambda x:255 if x<12 else 0))
            alpha=mask
        bg.putalpha(atlas.getchannel('A'))
        return bg,{key:Tile(self.name,tuple(rect)) for key,rect in uv.items()}
