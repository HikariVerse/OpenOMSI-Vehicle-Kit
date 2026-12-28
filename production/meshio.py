"""Short-index, plain rigid R06 reader with kit policy, subset and Blender round trip.
Use only on your own ordinary exports. Keep the original matrix and winding on subset."""
from pathlib import Path
import numpy as np
import struct
from tools import o3d

class O3D:
    def __init__(self,path):
        path=Path(path)
        info=o3d.scan(path)
        if info['wide'] or info['bones'] or not info['materials'] or tuple(info['matrix'] or ())!=o3d.SWAP:
            raise ValueError('requires rigid XZY kit export with material slots and SWAP')
        b=self.data=path.read_bytes()
        assert b[0:2]==b'\x84\x19',path
        self.version=b[2];assert b[2] in (1,7),path
        p=3;wide=self.version>3;long_indices=False
        if wide:
            assert b[4:8]==b'\xff'*4,path
            long_indices=bool(b[3]&1);p=8
        self.countfmt='<I' if wide else '<H'
        self.material=[];self.matrix=None
        while p<len(b):
            section=b[p];p+=1
            if section==0x79:
                self.matrix=struct.unpack_from('<16f',b,p);p+=64;continue
            countfmt='<H' if section==0x26 else self.countfmt
            n=struct.unpack_from(countfmt,b,p)[0]
            if section==0x49:self.tri_count_off=p
            p+=struct.calcsize(countfmt)
            if section==0x17:
                self.v=np.frombuffer(b,'<f4',count=n*8,offset=p).reshape(n,8);p+=n*32
            elif section==0x49:
                assert not long_indices,path
                self.tri=np.frombuffer(b,'<u2',count=n*4,offset=p).reshape(n,4);p+=n*8;self.tri_end=p
            elif section==0x26:
                for i in range(n):
                    values=struct.unpack_from('<11f',b,p)
                    name=b[p+45:p+45+b[p+44]].decode('cp1252','replace').rstrip('\0')
                    self.material.append((name,values))
                    p+=45+b[p+44]
            elif section==0x54:
                for i in range(n):
                    p+=1+b[p];p+=2+6*struct.unpack_from('<H',b,p)[0]
            else:raise ValueError((str(path),section,p))
        assert p==len(b) and hasattr(self,'v') and hasattr(self,'tri'),path
        if len(self.tri):
            assert self.tri[:,:3].max()<len(self.v),path
            assert self.tri[:,3].max()<max(len(self.material),1),path
        self.counts=np.bincount(self.tri[:,3],minlength=len(self.material))

    def subset(self,mask,path,compact=True):
        faces=self.tri[mask].copy();assert len(faces)>0
        selected,idx=np.unique(faces[:,:3],return_inverse=True)
        faces[:,:3]=idx.reshape(len(faces),3)
        v=self.v[selected].copy();mats=self.material
        if compact:
            m,ix=np.unique(faces[:,3],return_inverse=True)
            faces[:,3]=ix
            mats=[self.material[i] for i in m]
        o3d.write(Path(path),v,faces,mats,self.matrix)
        return [e[0] for e in mats]

    def triangles(self):
        return self.v[:,[0,2,1]].astype(float)[self.tri[:,[0,2,1]]]

    def blender(self,collection,material):
        """material(index, texture, parameters) -> bpy.types.Material"""
        import bpy
        me=bpy.data.meshes.new("Imported")
        me.from_pydata(self.v[:,[0,2,1]].tolist(),[],self.tri[:,[0,2,1]].tolist())
        if me.validate():raise ValueError("invalid imported topology")
        for i,(tex,params) in enumerate(self.material):me.materials.append(material(i,tex,params))
        me.polygons.foreach_set("material_index",self.tri[:,3].astype('i').tolist())
        layer=me.uv_layers.new(name="UVMap")
        for loop in me.loops:
            u,v=self.v[loop.vertex_index,6:]
            layer.data[loop.index].uv=(u,1-v)
        for f in me.polygons:f.use_smooth=True
        me.update()
        me.normals_split_custom_set_from_vertices(self.v[:,[3,5,4]].tolist())
        ob=bpy.data.objects.new("Imported",me)
        collection.objects.link(ob)
        return ob
