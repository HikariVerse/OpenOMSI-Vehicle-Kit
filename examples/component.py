"""Construct a small free-standing request button & rail in a NEW Blender scene.
Usage from workshop root: blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P examples/component.py -- ../Post01
The script creates no bus and does not start the game.
"""
import sys,json
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import bpy
from production.geometry import Scene, FRONT, MY, slide
from production.parts import rail,button
from production.author import geometry,shader
from production.config import from_object,model
from tools import blend_export

def construct():
    s=Scene()
    rail(s.part('Post',inside=True),'alloy','boot',[(0,0,0),(0,0,.6),(.27,0,.6)])
    p=s.part('Case',shadow=True)
    p.panel('shell',(0,.039,.34),.094,.135,.048,FRONT,r=.017,bevel=.005)
    p=s.part('Key',event='kit_request',anim=[slide('kit_pressed',.003,MY)])
    button(p,(0,.072,.34),FRONT,'boot','red',w=.062,h=.064,depth=.019)
    return s

def main(folder):
    if not bpy.app.background:raise RuntimeError('use a disposable background session')
    folder.mkdir(parents=True,exist_ok=False)
    batch=folder/'export'
    for key in ('Texture','Model'):(batch/key).mkdir(parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    coll=bpy.data.collections.new('EXPORT')
    bpy.context.scene.collection.children.link(coll)
    palette={'boot':(.036,.042,.052),'alloy':(.46,.5,.53),'shell':(.96,.51,.028),'red':(.77,.022,.009)}
    mats={}
    for k,c in palette.items():
        im=bpy.data.images.new(k,width=16,height=16)
        im.pixels=list((*c,1))*256
        path=batch/'Texture'/(k+'.png')
        im.file_format='PNG';im.filepath_raw=str(path);im.save()
        mats[k]=shader(k,path,metal=.42 if k=='alloy' else 0.)
    records=[from_object(geometry(part,coll,mats.__getitem__)) for part in construct().parts.values()]
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'post.blend'),relative_remap=True)
    ctx=bpy.context.evaluated_depsgraph_get()
    objs=[blend_export.export(ob,ctx,batch) for ob in coll.objects]
    data=dict(blender=bpy.app.version_string,objects=objs)
    (batch/'batch.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    (batch/'meshes.txt').write_text(''.join('[mesh]\n'+r['name']+'.o3d\n\n' for r in objs),encoding='ascii')
    (folder/'records.json').write_text(json.dumps(records,indent=2),encoding='utf8')
    (folder/'key.cfg').write_text(model(records,data,{'alloy.png':dict(metal=.42,rough=.31)}),encoding='utf8')

if __name__=='__main__':main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
