"""Blender authoring bridge. In a new file, pass one fresh collection and one material cache."""
import bpy,json
from pathlib import Path

def shader(name, file, params=(1.,1.,1.,1.,.04,.04,.04,0.,0.,0.,22.), *,
           companions=False, alpha=0, emission=0, metal=0, rough=.45):
    file=Path(file).resolve(strict=True)
    mat=bpy.data.materials.new(name=name)
    if not mat.node_tree:mat.use_nodes=True
    mat['kit_texture']=file.name
    mat['kit_material']=list(params)
    nodes=mat.node_tree.nodes
    bsdf=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    connect=mat.node_tree.links.new
    def image(path,x,y,raw=False):
        node=nodes.new('ShaderNodeTexImage')
        node.image=bpy.data.images.load(str(path),check_existing=True)
        if raw:node.image.colorspace_settings.name='Non-Color'
        node.location=(x,y)
        return node
    tex=image(file,-450,310)
    connect(tex.outputs['Color'],bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value=rough
    bsdf.inputs['Metallic'].default_value=metal
    if alpha:
        connect(tex.outputs['Alpha'],bsdf.inputs['Alpha'])
        mat.surface_render_method='BLENDED' if alpha==2 else 'DITHERED'
        mat.show_transparent_back=False
    if emission:
        connect(tex.outputs['Color'],bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value=emission
    if companions:
        def aux(s,xy):return image(file.with_name(file.stem+s+'.png'),*xy,raw=True)
        nm=nodes.new('ShaderNodeNormalMap');nm.location=(-420,-266)
        nm.inputs['Strength'].default_value=.84
        connect(aux('_nn_gl',(-753,-214)).outputs[0],nm.inputs['Color'])
        connect(nm.outputs[0],bsdf.inputs['Normal'])
        sep=nodes.new('ShaderNodeSeparateColor');sep.location=(-435,59)
        connect(aux('_orm',(-740,84)).outputs[0],sep.inputs[0])
        connect(sep.outputs[1],bsdf.inputs['Roughness'])
        connect(sep.outputs[2],bsdf.inputs['Metallic'])
    mat.use_backface_culling=True
    return mat

def geometry(part,coll,material,sag=0.,normals=None):
    me=bpy.data.meshes.new(part.key)
    x,y,z=part.origin
    me.from_pydata([(i-x,j-y,k-z) for i,j,k in part.verts],[],part.faces)
    if me.validate(verbose=True):raise ValueError('invalid faces '+part.key)
    for name in part.mats:me.materials.append(material(name))
    if len(part.uv)!=len(me.loops):raise ValueError('lost UVs '+part.key)
    uv=me.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv',[x for v in part.uv for x in v])
    me.polygons.foreach_set('material_index',part.ids)
    me.polygons.foreach_set('use_smooth',part.smooth)
    me.update()
    if normals:me.normals_split_custom_set_from_vertices([normals.get(i,(0,0,0)) for i in range(len(me.vertices))])
    obj=bpy.data.objects.new(part.key,me)
    obj.location=part.origin if part.meta['unsprung'] else (x,y,z+sag)
    if obj.name!=part.key:raise ValueError('duplicate key '+part.key)
    coll.objects.link(obj)
    if part.meta['inside']:
        span=[v[1] for v in part.verts]
        part.meta['y_span']=[round(min(span),4),round(max(span),4)]
    obj['kit_meta']=json.dumps(part.meta,ensure_ascii=False)
    if part.meta['event']:obj['Input']=part.meta['event']
    if part.meta['show']:obj['Display']=str(part.meta['show'])
    obj['kit_sag']=sag
    return obj
