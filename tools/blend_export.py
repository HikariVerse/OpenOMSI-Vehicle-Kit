"""Blender background exporter. Portable subset of R04 export.collect + R06 meshio.
Usage: blender -b --factory-startup --disable-autoexec part.blend --python-exit-code 1
       -P blend_export.py -- --collection EXPORT --out NEW_FOLDER
Or omit the source file and add --fixture. No external add-ons needed.
"""
import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import o3d


def make_fixture(folder):
    """Entire test asset is constructed in memory. X right, Y forward, Z up, metres."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    coll = bpy.data.collections.new("EXPORT")
    bpy.context.scene.collection.children.link(coll)
    colors = [(.043,.077,.103),(.30,.39,.43),(.98,.26,.038),(.075,.59,.47),(.8,.84,.84),(.52,.088,.056)]
    # Linear values, no external reference image.
    im = bpy.data.images.new('swatch.png', width=64*len(colors), height=64)
    im.pixels = [k for _ in range(64) for c in colors for i in range(64) for k in (*c,1)]
    im.filepath_raw = str(folder/'Texture'/'swatch.png')
    im.file_format = 'PNG'
    im.save()
    mat = bpy.data.materials.new("Plastic")
    if not mat.node_tree:
        mat.use_nodes = True  # pre-5 builds
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = im
    mat.node_tree.links.new(tex.outputs['Color'],mat.node_tree.nodes.get("Principled BSDF").inputs['Base Color'])

    def build(name, boxes, loc=(0,0,0)):
        verts, faces, samples = [], [], []
        for x,y,z,w,d,h,tone in boxes:
            n = len(verts)
            verts += [(x+i*w/2,y+j*d/2,z+k*h/2) for k in [-1,1] for j in [-1,1] for i in [-1,1]]
            faces += [[n+i for i in f] for f in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]]
            samples.extend([tone]*6)
        m = bpy.data.meshes.new(name)
        m.from_pydata(verts,[],faces)
        m.update()
        m.materials.append(mat)
        uv = m.uv_layers.new(name="UVMap")
        for f,c in zip(m.polygons,samples):
            for l,(u,v) in zip(f.loop_indices,[(.25,.25),(.75,.25),(.75,.75),(.25,.75)]):
                uv.data[l].uv = ((c+u)/len(colors), v)
        obj=bpy.data.objects.new(name,m)
        obj.location = loc
        coll.objects.link(obj)

    bezel = [(0,.08,1.34,3.34,.20,1.9,0),(0,-.04,1.37,3.16,.065,1.16,1)]
    bezel.extend((x,-.04,2.05,.22,.04,.06,4) for x in [-1.38,-1.07,-.76])
    for i in range(13):
        bezel.append(((i-6)*.238,-.04,.59,.022,.055,.12 if i%3==0 else .06,4))
    build("Rig",bezel)
    build("LampOff",[(0,0,0,.54,.04,.125,5)],(1.16,-.055,2.08))
    build("LampOn",[(0,0,0,.54,.04,.125,3)],(1.16,-.055,2.08))
    build("Slide",[(0,0,0,1.245,.12,1.095,2),(-.29,-.075,.10,.47,.032,.71,0),
                   (.38,-.087,0,.056,.061,.31,4),(0,-.005,-.62,.067,.15,.15,2)],(-.715,-.16,1.375))


def texture(mat, root):
    if not mat:
        raise ValueError('empty material slot')
    if mat.get('kit_texture'):
        base=str(mat['kit_texture'])
        src=None
    else:
        nodes=mat.node_tree.nodes if mat.node_tree else []
        images=[n.image for n in nodes if n.type=='TEX_IMAGE' and n.image]
        if len(images)!=1:
            raise ValueError(f'{mat.name}: use one image node or kit_texture')
        img=images[0]
        src=Path(bpy.path.abspath(img.filepath,library=img.library))
        base=src.name
    if not re.fullmatch(r'[A-Za-z0-9_.-]+\.(png|bmp|jpg|tga|dds)',base,re.I):
        raise ValueError(f'{mat.name}: give the game texture a simple ASCII filename')
    # For user projects emit a dependency list, do not read or unpack user images.
    return base


def export(obj, ctx, root):
    evaluated=obj.evaluated_get(ctx)
    mesh=evaluated.to_mesh()
    try:
        if not mesh.uv_layers.active:
            raise ValueError(f'{obj.name}: no active UV')
        uv=mesh.uv_layers.active.data
        mesh.calc_loop_triangles()
        if len(mesh.corner_normals)!=len(mesh.loops):
            raise ValueError(f'{obj.name}: corner normals not available')
        world=evaluated.matrix_world.copy()
        a=world.to_3x3()
        if abs(a.determinant())<1e-10:
            raise ValueError(f'{obj.name}: singular transform')
        nt=a.inverted().transposed()
        idx, verts, faces, mats, ids = {},[],[],[],{}
        for t in mesh.loop_triangles:
            mi=t.material_index
            if mi>=len(evaluated.material_slots):
                raise ValueError(f'{obj.name}: unassigned material')
            if mi not in ids:
                mat=evaluated.material_slots[mi].material
                fname=texture(mat,root)
                params=tuple(mat.get('kit_material',(1,1,1,1,.04,.04,.04,0,0,0,22)))
                ids[mi]=len(mats)
                mats.append((fname,params))
            face=[]
            for loop in t.loops:
                x,y,z=world @ mesh.vertices[mesh.loops[loop].vertex_index].co
                nx,ny,nz=(nt @ mesh.corner_normals[loop].vector).normalized()
                u,v=uv[loop].uv
                key=(x,z,y,nx,nz,ny,u,1-v)
                if key not in idx:
                    idx[key]=len(verts)
                    verts.append(key)
                face.append(idx[key])
            faces.append((*o3d.from_blender(face, a.determinant()),ids[mi]))
        meta=o3d.write(root/'Model'/(obj.name+'.o3d'),verts,faces,mats)
        meta.update(name=obj.name, origin_xyz_m=list(world.translation),
                    sha256=hashlib.sha256((root/'Model'/(obj.name+'.o3d')).read_bytes()).hexdigest())
        return meta
    finally:
        evaluated.to_mesh_clear()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--fixture',action='store_true')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--collection',default='EXPORT')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    folder=args.out.resolve()
    folder.mkdir(exist_ok=False,parents=True)
    (folder/'Texture').mkdir()
    (folder/'Model').mkdir()
    if args.fixture:
        make_fixture(folder)
    if abs(bpy.context.scene.unit_settings.scale_length-1.0)>1e-6:
        raise ValueError('use metres at unit scale 1, bake size in a copy')
    col=bpy.data.collections.get(args.collection)
    if not col:
        raise ValueError('collection not found: '+args.collection)
    bpy.context.view_layer.update()
    ctx=bpy.context.evaluated_depsgraph_get()
    rows=[]
    seen=set()
    for ob in sorted(col.all_objects, key=lambda o:o.name):
        if ob.type!='MESH':
            continue
        if not re.fullmatch('[A-Za-z0-9_-][A-Za-z0-9_.-]*',ob.name) or ob.name.lower() in seen:
            raise ValueError(f'rename {ob.name}')
        seen.add(ob.name.lower())
        rows.append(export(ob,ctx,folder))
    if not rows:
        raise ValueError('no mesh in collection')
    (folder/'meshes.txt').write_text(''.join('[mesh]\n'+r['name']+'.o3d\n\n' for r in rows),encoding='ascii')
    (folder/'batch.json').write_text(json.dumps(dict(blender=bpy.app.version_string,objects=rows),indent=2),encoding='utf-8')
    print('Exported',len(rows),'files;',sum(r['triangles'] for r in rows),'triangles')


if __name__=='__main__':
    main()
