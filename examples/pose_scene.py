"""Make a new .blend with two linked, slanted UV triangles. Run only via Blender -b."""
from pathlib import Path
import sys
import bpy

dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
if dest.suffix!='.blend' or dest.exists():
    raise ValueError('provide an unused .blend path')
dest.parent.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1
group=bpy.data.collections.new('Probe')
scene.collection.children.link(group)
nested=bpy.data.collections.new('Shared')
group.children.link(nested)
parent=bpy.data.objects.new('Locator',None)
group.objects.link(parent)
parent.location=(0,1.5,.8)
material=bpy.data.materials.new('Chip')
material['kit_texture']='swatch.png'
mesh=bpy.data.meshes.new('Slope')
mesh.from_pydata([(0,0,0),(.4,0,0),(.2,.1,.2)],[],[(0,1,2)])
mesh.materials.append(material)
mesh.update()
uv=mesh.uv_layers.new(name='Atlas')
for corner,value in zip(uv.data,[(.25,.75),(.75,.75),(.25,.125)]):
    corner.uv=value
for name,sign in [('Source',1),('Mirror',-1)]:
    obj=bpy.data.objects.new(name,mesh)
    nested.objects.link(obj)
    obj.parent=parent
    obj.location=(-.6*sign,0,0)
    obj.scale=(1.25*sign,.5,1.5)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(dest),check_existing=True)
