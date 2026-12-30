"""Offline tests. A fresh synthetic copy per test. No Blender/engine/third party packages."""
import contextlib
import csv
import io
import json
from pathlib import Path
import shutil
import struct
import tempfile
import types
import unittest
import audit
import jig
import math
import lab
import observe
import lesson
import signals
import mix
import road
import o3d
import workshop
import overlay_check
import handoff
import mount
import walk
from trace import measure


class Tests(unittest.TestCase):
    def test_install_language_roundtrip(self):
        p=self.content/'Languages/ENG_key_Sample.olf'
        p.parent.mkdir()
        p.write_text('ENG\nKY_demo\tExample\n',encoding='utf-8-sig')
        out=self.output/'release'
        with contextlib.redirect_stdout(self.messages):
            workshop.pack(self.content,out)
            workshop.verify(out,self.content)
        self.assertIn('Languages/ENG_key_Sample.olf',json.loads((out/'manifest.json').read_text()))
        for name in ['Languages/eng.log','Languages/sub/en.olf','Vehicles/Example/aux.png','Fonts/../secret.txt']:
            with self.assertRaises(ValueError):
                workshop.release_name(name)

    def test_copy_both_ways(self):
        private=self.output/'private'
        patch=self.output/'delta'
        shutil.copytree(self.content,private)
        for root in [private,patch]:
            target=root/'Vehicles/Bench/Bench.bus'
            target.parent.mkdir(exist_ok=True,parents=True)
            target.write_bytes(b'chosen')
        def report():
            return overlay_check.compare(self.content,private,patch)
        self.assertTrue(report()['ok'])
        (patch/'Vehicles/Bench/Bench.bus').write_bytes(b'old')
        self.assertFalse(report()['forward_matches_private'])
        (patch/'Vehicles/Bench/Bench.bus').unlink()
        self.assertTrue(report()['problems']['missing_patch'])
        (patch/'Vehicles/Bench/Bench.bus').write_bytes(b'chosen')
        for root in [patch,private]:
            (root/'Vehicles/Bench/orphan.png').write_bytes(b'orphan')
        self.assertTrue(report()['forward_matches_private'])
        self.assertFalse(report()['reverse_matches_public'])
        self.assertFalse(report()['ok'])
        with self.assertRaises(ValueError):
            overlay_check.compare(private,private,patch)

    def test_no_ambient_pack(self):
        before=workshop.inventory(self.base)
        env=lab.environment(self.output/'trial',self.base,'dx12',7)
        pack=Path(env['OMSI_AMBIENCE_DIR'])/'pack.json'
        self.assertTrue(pack.is_relative_to(self.output/'trial/profile'))
        self.assertEqual(json.loads(pack.read_text())['takes'],[])
        self.assertEqual(before,workshop.inventory(self.base))
        self.assertIn('ambient=0\n',(Path(env['OMSI_USER_DIR'])/'settings.cfg').read_text())

    def test_supplied_ambient_pack(self):
        f=self.base/'Sounds/pack.json'
        f.parent.mkdir(exist_ok=True)
        f.write_text('{"name":"local","takes":[]}',encoding='utf8')
        env=lab.environment(self.output/'trial',self.base,'dx12',7)
        self.assertEqual(Path(env['OMSI_AMBIENCE_DIR'])/'pack.json',f)
        self.assertIn('ambient=1\n',(Path(env['OMSI_USER_DIR'])/'settings.cfg').read_text())
        self.assertEqual(json.loads(f.read_text())['name'],'local')
        f.write_text('{"name":"missing list"}',encoding='utf8')
        with self.assertRaises(ValueError):
            lab.environment(self.output/'other',self.base,'dx12',8)

    def test_orientation(self):
        self.assertEqual(o3d.from_blender((0,1,2)),(0,2,1))
        self.assertEqual(o3d.from_blender((0,1,2),-1.0),(0,1,2))
        for d in [0,math.nan,math.inf]:
            with self.assertRaises(ValueError):
                o3d.from_blender([0,1,2],d)

    def test_fixture_face_dot(self):
        # Only the kit's own SWAP, short-index, flat-shaded, vertex-first v7 stream.
        # Wrongly reversing all faces could pass a silhouette test on a closed box.
        count=0
        for mesh in sorted((self.v/'Model').glob('*.o3d')):
            b=mesh.read_bytes()
            n=struct.unpack_from('<I',b,9)[0]
            vertices=list(struct.iter_unpack('<8f',b[13:13+n*32]))
            offset=13+n*32
            nt=struct.unpack_from('<I',b,offset+1)[0]
            for a,b1,c,_ in struct.iter_unpack('<4H',b[offset+5:offset+5+8*nt]):
                p,q,r=[vertices[i] for i in (a,b1,c)]
                u=[q[i]-p[i] for i in range(3)]
                w=[r[i]-p[i] for i in range(3)]
                dot=sum((u[i]*w[j]-u[j]*w[i])*p[3+k] for i,j,k in ((1,2,0),(2,0,1),(0,1,2)))
                self.assertGreater(dot,0,mesh.name)
            count+=nt
        self.assertEqual(count,288)

    def test_display_pair(self):
        one,two=self.output/'right',self.output/'backwards'
        with contextlib.redirect_stdout(self.messages):
            signals.make(one)
            signals.make(two,True)
        diff=[x.relative_to(one).as_posix() for x in one.rglob('*') if x.is_file() and
              x.read_bytes()!=(two/x.relative_to(one)).read_bytes()]
        self.assertEqual(diff,['Vehicles/Bench/Model/Indicator.o3d'])
        for base in (one,two):
            data=audit.Audit(base,base/'Vehicles/Bench/Bench.bus',prefix='bench_').run()
            self.assertEqual(data['summary']['triangles_all_entries'],290)
            self.assertFalse(data['findings'])
        rows=observe.load(lab.HOME/'examples/signals/rules.csv')
        self.assertEqual(len(rows),53)
        self.assertTrue(all(set(q['text'])<=signals.GLYPHS.keys() for q in rows))

    def test_pivot(self):
        job=json.loads((lab.HOME/'examples/pivot.json').read_text(encoding='utf-8'))
        section,rows=jig.render(job)
        self.assertIn('origin_rot_y\n90\n',section)
        self.assertIn('anim_rot\ndemo_pos\n-90\n',section)
        self.assertAlmostEqual(rows[-1][2],.4)
        self.assertAlmostEqual(rows[-1][3],.7)
        for row in rows:
            self.assertAlmostEqual(row[-1],.5)
        with self.assertRaises(ValueError):
            jig.render(dict(job,axis=[0,0,0]))

    def test_bank(self):
        for n in [(1,0,0),(0,0,-1),(0,1,0),(-1,-1,2),(.2,-.8,.1)]:
            _,y,z=map(math.radians,jig.coord(n))
            output=(math.cos(y)*math.cos(z),math.sin(z),-math.sin(y)*math.cos(z))
            self.assertLess(math.dist(output,jig.unit(n)),1e-8)

    def test_slide_binding(self):
        job=json.loads((lab.HOME/'examples/slide.json').read_text(encoding='utf-8'))
        section,rows=jig.render(job)
        cfg=(lab.HOME/'examples/Lab/Vehicles/Bench/Model/panel.cfg').read_text(encoding='utf-8')
        self.assertIn(section,cfg)
        self.assertAlmostEqual(rows[1][2],0)
        self.assertAlmostEqual(rows[-1][2],.715)

    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.output=Path(t.name)
        self.base=self.output/'lab'
        shutil.copytree(lab.HOME/'examples/Lab',self.base)
        self.content=self.output/'content'
        shutil.copytree(self.base/'Vehicles',self.content/'Vehicles')
        self.v=self.base/'Vehicles/Bench'
        self.entry=self.v/'Bench.bus'
        self.rig=self.v/'Model/Rig.o3d'
        self.cfg=self.v/'Model/panel.cfg'
        self.osc=self.v/'Script/panel.osc'
        self.messages=io.StringIO()

    def scan(self):
        return audit.Audit(self.base,self.entry,prefix='bench_').run()

    def find(self,c):
        self.assertIn(c,[z['code'] for z in self.scan()['findings']])

    def change(self,f,old,new):
        x=f.read_text(encoding='utf-8')
        self.assertIn(old,x)
        f.write_text(x.replace(old,new,1),encoding='utf-8')

    def gallery_aisle(self, flow='flow'):
        folder=lab.HOME/'examples/aisle'
        paths=self.output/'paths.cfg'
        cab=self.output/'people.cfg'
        shutil.copyfile(folder/(flow+'.cfg'), paths)
        shutil.copyfile(folder/'people.cfg', cab)
        return paths,cab

    def test_aisle_flags_and_indices(self):
        a,b=self.gallery_aisle()
        r=walk.check(a,b)
        self.assertFalse(r['review'])
        self.assertEqual(r['entries'][0]['flags'],['{noticketsale}'])
        self.assertEqual([(s['file_index'],s['kind'],s['point']) for s in r['places']],
                         [(1,'seat',1),(2,'standing',2),(3,'seat',3)])
        self.assertEqual(r['places'][-1]['variables'],['demo_allowed','demo_taken'])
        self.assertEqual([e['index'] for e in r['exits']],[0])

    def test_aisle_one_way(self):
        r=walk.check(*self.gallery_aisle('trap'))
        self.assertEqual(r['unreachable_from_entries'],[3,4])
        self.assertEqual(r['cannot_reach_exit'],[0,1,2])
        self.assertEqual([s['file_index'] for s in r['places'] if not s['exit_indices']],[1,2])
        self.assertEqual([s['file_index'] for s in r['places'] if not s['entry_indices']],[3])

    def test_aisle_unusable_height(self):
        a,b=self.gallery_aisle()
        self.change(b,'\n0.84\n','\n0.39\n')
        r=walk.check(a,b)
        self.assertEqual(r['summary']['no_level'],1)
        self.assertIsNone(r['places'][0]['point'])
        self.assertIn('fallback',' '.join(r['review']))

    def test_aisle_exit_choice(self):
        a,b=self.gallery_aisle()
        self.change(b,'[exit]\n4','[exit]\n0\n\n[exit]\n4')
        r=walk.check(a,b)
        self.assertEqual(r['summary']['no_exit'],0)
        self.assertEqual(r['places'][0]['exit_indices'],[1])
        self.assertIn('nearest exit unreachable',' '.join(r['review']))

    def test_aisle_syntax(self):
        a,b=self.gallery_aisle()
        raw=b.read_text(encoding='utf-8')
        for v in [raw.replace('[exit]\n4','[exit]\n5'),raw.replace('0.84','nan'),
                  raw+'\n[linkToNextVeh]\n3\n',raw.replace('[entry]\n0','[entry]\n\n0')]:
            b.write_text(v,encoding='utf-8')
            with self.assertRaises(ValueError):
                walk.check(a,b)

    def test_aisle_bom_and_levels(self):
        a,b=self.gallery_aisle()
        b.write_text(b.read_text(encoding='utf-8'),encoding='utf-16')
        self.assertEqual(walk.check(a,b)['summary']['switched'],1)
        self.assertEqual(walk.near((0,0,1),[(0,0,0.6),(0.9,0,1)],[0,1]),1)
        self.assertEqual(walk.near((0,0,1),[(0,0,1),(0,0,1)],[1,0]),1)

    def test_baseline(self):
        data=self.scan()
        self.assertEqual(data['summary']['triangles_all_entries'],288)
        self.assertEqual(data['summary']['mesh_entries'],4)
        self.assertFalse(data['findings'])

    def test_repeated_file(self):
        self.change(self.cfg,'Rig.o3d','Rig.o3d\n\n[mesh]\nRig.o3d')
        s=self.scan()['summary']
        self.assertEqual(s['triangles_all_entries'],504)
        self.assertEqual(s['triangles_unique_files'],288)

    def test_missing_mesh(self):
        self.change(self.cfg,'Rig.o3d','gone.o3d')
        self.find('MISSING_MESH')

    def test_missing_texture(self):
        (self.v/'Texture/swatch.png').rename(self.v/'Texture/lost.png')
        self.find('MISSING_TEXTURE')

    def test_bad_image(self):
        (self.v/'Texture/swatch.png').write_bytes(b'truncated')
        self.find('IMAGE')

    def test_index(self):
        raw=bytearray(self.rig.read_bytes())
        ofs=13+32*struct.unpack_from('<I',raw,9)[0]
        self.assertEqual(raw[ofs],0x49)
        struct.pack_into('<H',raw,ofs+5,65535)
        self.rig.write_bytes(raw)
        self.find('O3D')

    def test_nonfinite(self):
        raw=bytearray(self.rig.read_bytes())
        struct.pack_into('<f',raw,13,float('nan'))
        self.rig.write_bytes(raw)
        self.find('O3D')

    def test_truncated(self):
        self.rig.write_bytes(self.rig.read_bytes()[:-10])
        self.find('O3D')

    def test_out_of_profile(self):
        raw=bytearray(self.rig.read_bytes())
        raw[2]=6
        self.rig.write_bytes(raw)
        self.find('O3D_PROFILE')

    def test_v1(self):
        xyz=[(0,0,0),(0,1,0),(1,0,0)]
        data=b'\x84\x19\x01\x17\x03\x00'+b''.join(struct.pack('<8f',*p,0,0,1,0,0) for p in xyz)
        self.rig.write_bytes(data+struct.pack('<BH4H',73,1,0,1,2,0))
        self.assertEqual(o3d.scan(self.rig)['triangles'],1)
        self.find('NO_MATERIAL')

    def test_count(self):
        self.change(self.entry,'[script]\n1','[script]\n2')
        self.find('COUNT')

    def test_case_and_prefix(self):
        self.change(self.osc,'(L.L.bench_target)','(L.L.bench_taRgEt)')
        self.assertEqual(self.scan()['errors'],0)
        self.change(self.osc,'(L.L.bench_taRgEt)','(L.L.bench_typo)')
        self.find('UNRESOLVED_NUM')

    def test_const(self):
        self.change(self.osc,'(C.L.bench_rate)','(C.L.not_here)')
        self.find('UNRESOLVED_CONST')

    def test_macro(self):
        self.change(self.osc,'(M.L.bench_step)','(M.L.not_here)')
        self.find('UNRESOLVED_MACRO')

    def test_script_nesting(self):
        self.change(self.osc,'{endif}','')
        self.find('NESTING')

    def test_traversal(self):
        self.change(self.cfg,'Rig.o3d','../../../../unrelated.o3d')
        self.find('OUTSIDE')

    def test_text_slot(self):
        self.change(self.cfg,'Rig.o3d','Rig.o3d\n[useTextTexture]\n2')
        self.find('TEXT_INDEX')

    def test_bad_path(self):
        self.change(self.entry,'[model]','[paths]\nModel/test.cfg\n[model]')
        (self.v/'Model/test.cfg').write_text('[pathpnt]\n0\n0\n0\n[pathlink]\n0\n2\n',encoding='utf8')
        self.find('PATH_INDEX')

    def test_prevent_overwrite(self):
        with self.assertRaises(FileExistsError):
            workshop.newdir(self.base)

    def test_cues(self):
        cmd,shots,n=lab.plan(lab.HOME/'examples/cues.json',22,12)
        self.assertEqual((len(shots),n),(3,6))
        with self.assertRaises(ValueError):
            lab.plan(lab.HOME/'examples/cues.json',15,12)
        f=self.output/'bad.json'
        f.write_text('[[1,"shot ../bad.png"]]',encoding='ascii')
        with self.assertRaises(ValueError):
            lab.plan(f,5)

    def test_init(self):
        here=self.output/'blank'
        with contextlib.redirect_stdout(self.messages):
            workshop.init(types.SimpleNamespace(key='Trial_01',out=here))
        self.assertTrue((here/'content/Vehicles/Trial_01/Script').is_dir())
        self.assertFalse(list(here.rglob('*.bus')))
        for f in here.glob('*.csv'):
            with f.open(encoding='utf-8-sig') as h:
                table=list(csv.reader(h))
                self.assertTrue(all(len(row)==len(table[0]) for row in table),f.name)

    def test_merge_conflict(self):
        self.change(self.cfg,'Rig.o3d','gone.o3d')
        with self.assertRaises(ValueError):
            workshop.stage(self.content,self.output/'stage',self.base)

    def test_diff_stage_pack_and_corruption(self):
        z=self.output/'candidate'
        stage=self.output/'stage'
        delta=self.output/'diff'
        with contextlib.redirect_stdout(self.messages):
            workshop.stage(self.content,stage,self.base)
            workshop.pack(self.content,z)
            workshop.verify(z,self.content)
            self.change(stage/'Vehicles/Bench/Model/panel.cfg','1.43','1.12')
            workshop.compare(self.base,stage,delta,'utf-8-sig')
        self.assertEqual(json.loads((delta/'changes.json').read_text(encoding='utf8'))['changed'],['Vehicles/Bench/Model/panel.cfg'])
        self.assertIn('+1.12',(delta/'changes.diff').read_text(encoding='utf8'))
        with (z/'content.zip').open('ab') as h:
            h.write(b'mismatch')
        with self.assertRaises(ValueError):
            workshop.verify(z)

    def test_unwanted_file(self):
        (self.content/'Vehicles/Bench/QA_dev.bus').write_bytes(b'')
        with self.assertRaises(ValueError):
            workshop.pack(self.content,self.output/'unwanted')

    def test_lessons(self):
        for name in ('rise','hinge','paint'):
            root=self.output/name
            with contextlib.redirect_stdout(self.messages):
                lesson.create(name,root)
            report=audit.Audit(root,root/'Vehicles/Bench/Bench.bus',prefix='bench_').run()
            self.assertEqual(report['findings'],[])
            if name=='paint':
                self.assertEqual(report['summary']['cti_schemes'],2)
                self.assertEqual(report['summary']['paint_settings'],2)

    def test_setvar_order(self):
        root=self.output/'paint'
        with contextlib.redirect_stdout(self.messages):
            lesson.create('paint',root)
        cti=root/'Vehicles/Bench/Texture/Styles/options.cti'
        with cti.open('a',encoding='ascii') as h:
            h.write('\n[item]\ncITRUS\nbench_body\ncitrus.png\n[setvar]\nbench_band\nnan\n')
        errors=audit.Audit(root,root/'Vehicles/Bench/Bench.bus',prefix='bench_').run()['findings']
        self.assertTrue({'CTI_SET_ORDER','CTI_SET_REPEAT','CTI_REPEAT','CTI_SET_VALUE'}<={x['code'] for x in errors})

    def test_ctc_not_folder(self):
        self.change(self.cfg,'[mesh]','[CTC]\nColorscheme\nTexture/swatch.png\n0\n\n[mesh]')
        self.find('CTC_NOT_FOLDER')

    def test_readback(self):
        rules=observe.load(lab.HOME/'examples/bench-rules.csv')
        rows=observe.load(lab.HOME/'evidence/live/bench.csv')
        self.assertTrue(all(r['ok'] for r in observe.compare(rules,rows)))
        self.assertRaises(ValueError,observe.compare,rules,rows[1:])
        self.assertRaises(ValueError,observe.compare,rules,list(reversed(rows)))
        rows[1]['value']='nan'
        self.assertFalse(observe.compare(rules,rows)[1]['ok'])

    def test_text_readback(self):
        rule={'order':'1','phase':'demo','name':'board','kind':'text','text':'临时停驶'}
        row={'order':'1','name':'board','text':'临时停驶'}
        self.assertTrue(observe.compare([rule],[row])[0]['ok'])
        row['text']=''
        self.assertFalse(observe.compare([rule],[row])[0]['ok'])

    def test_mix(self):
        trace=self.output/'record.txt'
        trace.write_text('# openomsi audio trace 1\nE capture\nM 12000\n'
                         '+ 1 folder/seat side/sound.wav g=0.1 p=1.00 loop=0 at=- r=1 from=0\n'
                         '~ 1 g=0.5\nM 800\n- 1\nM 800\nx 1\n',encoding='utf8')
        samples,events=mix.voices(trace)
        self.assertEqual(samples,13600)
        self.assertEqual(events[0]['request_s'],.25)
        self.assertEqual(events[0]['file'],'sound.wav')
        self.assertEqual(events[0]['updates'],1)
        self.assertLess(events[0]['stop_s'],events[0]['release_s'])
        self.change(trace,'E capture','E device')
        with self.assertRaises(ValueError):
            mix.voices(trace)

    def test_wave(self):
        import wave
        path=self.output/'audio.wav'
        with wave.open(str(path),'wb') as f:
            f.setparams((2,2,48000,0,'NONE',''))
            f.writeframes(bytes(48000*4))
        self.assertFalse(lab.record_info(path,1)['nonzero'])
        with self.assertRaises(ValueError):
            lab.record_info(path,1.5)
        self.change_bytes(path)
        with self.assertRaises(ValueError):
            lab.record_info(path,1)

    @staticmethod
    def change_bytes(path):
        with path.open('r+b') as h:
            h.truncate(path.stat().st_size-4)

    def test_click(self):
        cmd,shots,n=lab.plan(lab.HOME/'examples/clicks.json',26,12)
        self.assertIn(' click;',cmd)
        self.assertIn('move ',cmd)
        self.assertEqual(shots,['moved.png','parked.png'])
        self.assertEqual(n,12)
        scaled,*_=lab.plan(lab.HOME/'examples/clicks.json',26,12,1.25)
        self.assertIn('move 276,244;',scaled)
        with self.assertRaises(ValueError):
            lab.plan(lab.HOME/'examples/clicks.json',26,12,0)
        bad=self.output/'badclick.json'
        bad.write_text('[[0.01,"click 1,2"]]',encoding='ascii')
        with self.assertRaises(ValueError):
            lab.plan(bad,4,0)

    def test_input_plan(self):
        cues=[(1,'log pose'),(1,'log v')]
        records=[('v','4','')]
        self.assertEqual(lab.verify_inputs(cues,records,'input script: bus at Some(1)'),[])
        self.assertTrue(lab.verify_inputs(cues,records,'input script: bus at None'))
        self.assertTrue(lab.verify_inputs([],[],'input script: trigger wrong -> false'))

    def test_road(self):
        root=lab.HOME/'evidence/live/straight'
        text=(root/'session/stderr.log').read_text(encoding='utf8')
        cues=json.loads((root/'cues.json').read_text(encoding='utf8'))
        records=road.data(root/'session/variables.csv')
        pts=road.pivot(cues,records,text)
        q=road.metrics(pts)
        self.assertEqual(q['count'],21)
        self.assertAlmostEqual(q['max_wheel_ground_gap_kmh'],2.104665,places=5)
        self.assertAlmostEqual(q['net_xy_displacement_m'],15.06853,places=4)
        self.assertRaises(ValueError,road.pivot,cues,records[:-1],text)
        self.assertRaises(ValueError,road.pivot,cues,records,text.replace('ground Some(0.0)','ground None'))
        self.assertRaises(ValueError,road.metrics,pts[::-1])
        self.assertRaises(ValueError,road.metrics,pts,start=200)
        self.assertRaises(ValueError,road.metrics,pts,wheel='Velocity_Ground')

    def ledger(self):
        work=self.output/'project'
        with contextlib.redirect_stdout(self.messages):
            workshop.init(types.SimpleNamespace(key='Bench',out=work))
            shutil.copytree(self.content,work/'content',dirs_exist_ok=True)
            folder=work/'change/rc1'
            stamp=handoff.plan(work,folder)
        return work,folder,stamp

    def revise(self,path,callback):
        fields,rows=handoff.table(path)
        with path.open('w',encoding='utf-8-sig',newline='') as h:
            w=csv.DictWriter(h,fields)
            w.writeheader()
            w.writerows(callback(rows))

    def test_handoff_not_pass(self):
        project,folder,stamp=self.ledger()
        result=handoff.check(project,folder)
        expected=handoff.table(workshop.HOME/'templates/acceptance.csv','id')
        self.assertEqual(len(expected),81)
        self.assertIn('DOOR-01', expected)
        self.assertTrue({f'T{i:02d}' for i in range(61,73)} <= expected.keys())
        self.assertEqual(stamp['tests'],len(expected))
        self.assertEqual(result['counts'],{'待测':stamp['tests']})
        self.assertGreater(result['issues'],stamp['tests'])
        path=folder/'matrix.csv'
        self.revise(path,lambda r:[r[1],*r[1:]])
        messages=[x[1] for x in handoff.check(project,folder)['findings']]
        self.assertIn('重复或非计划记录',messages)
        self.assertIn('缺测，记录被移除',messages)

    def test_handoff_records(self):
        # Synthetic ledgers for format tests only. No acceptance claim.
        project,folder,stamp=self.ledger()
        self.revise(project/'runs.csv',lambda _:[dict(id='demo',build_hash=stamp['content_id'],engine_hash='fixture',结论='fixture')])
        self.revise(project/'sources.csv',lambda _:[dict(id='ref',资产或事实='sample',权利依据='fixture',许可范围='仅本地')])
        self.revise(folder/'matrix.csv',lambda rows:[a|dict(实测结论='unit',状态='通过',运行编号='demo',证据文件='brief.md') for a in rows])
        self.revise(folder/'dependencies.csv',lambda rows:[a|dict(来源ID='ref',用途='fixture',处置='仅本地',许可范围='内部',依据与署名='fixture') for a in rows])
        self.assertEqual(handoff.check(project,folder)['issues'],0)
        self.assertGreater(handoff.check(project,folder,True)['issues'],0)
        self.assertFalse(handoff.present(project,'../lab/Vehicles/Bench/Bench.bus'))
        (project/'brief.md').write_bytes(b'')
        self.assertEqual(handoff.check(project,folder)['issues'],stamp['tests'])
        f=project/'content/Vehicles/Bench/Script/panel.osc'
        f.write_bytes(f.read_bytes()+b'\n')
        self.assertGreater(handoff.check(project,folder)['issues'],stamp['tests'])
        newer=project/'change/rc2'
        with contextlib.redirect_stdout(self.messages):
            handoff.plan(project,newer,folder/'dependencies.csv')
        d=handoff.table(newer/'dependencies.csv','成品路径')
        self.assertEqual(d['Vehicles/Bench/Script/panel.osc']['处置'],'')
        self.assertEqual(d['Vehicles/Bench/Bench.bus']['处置'],'仅本地')

    def test_unplanned_bus(self):
        project,folder,stamp=self.ledger()
        path=project/'content/Vehicles/Bench/Other.bus'
        shutil.copyfile(self.entry,path)
        self.assertRaises(ValueError,handoff.definition,project)

    def mount_inputs(self):
        new=self.output/'batch'
        for kind in ('Model','Texture'):
            (new/kind).mkdir(exist_ok=True,parents=True)
        for f in self.v.rglob('*'):
            if f.suffix in {'.o3d','.png'}:
                shutil.copyfile(f,new/f.relative_to(self.v))
        shutil.copyfile(lab.HOME/'evidence/live/batch.json',new/'batch.json')
        return new,lab.HOME/'examples/bench-replace.json'

    def test_fresh_mount(self):
        new,confirmed=self.mount_inputs()
        out=self.output/'candidate'
        with self.assertRaises(ValueError):
            mount.mount(self.base,new,'Bench',out)
        with contextlib.redirect_stdout(self.messages):
            m=mount.mount(self.base,new,'Bench',out,confirmed)
        self.assertEqual(m['triangles'],288)
        self.assertEqual(workshop.inventory(self.base),workshop.inventory(out/'tree'))
        self.rig.write_bytes(b'outdated')
        self.assertRaises(ValueError,mount.mount,self.base,new,'Bench',self.output/'other',confirmed)

    def test_altered_batch(self):
        new,confirmed=self.mount_inputs()
        size=(new/'Model/Rig.o3d').stat().st_size
        (new/'Model/Rig.o3d').write_bytes(b'0'*size)
        out=self.output/'candidate'
        self.assertRaises(ValueError,mount.mount,self.base,new,'Bench',out,confirmed)
        self.assertFalse(out.exists())

    def test_clean_mount(self):
        new,_=self.mount_inputs()
        clean=self.output/'author'
        for f in self.v.rglob('*'):
            if f.is_file() and f.suffix not in ('.o3d','.png'):
                dest=clean/f.relative_to(self.base)
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(f,dest)
        out=self.output/'new'
        with contextlib.redirect_stdout(self.messages):
            mount.mount(clean,new,'Bench',out)
        self.assertEqual(workshop.inventory(out/'tree'),workshop.inventory(self.content))

    def test_frames(self):
        f=self.output/'frames.csv'
        f.write_text('t,what\n'+''.join(f'{i/1000},frame\n' for i in range(1001)),encoding='ascii')
        q=measure(f,0,1.001)
        self.assertAlmostEqual(q['fps'],1000)
        self.assertAlmostEqual(q['low1_fps'],1000)
        self.assertIsNone(measure(f,0,.1)['p99_ms'])
        with f.open('a') as g:
            g.write('0.5,frame\n')
        with self.assertRaises(ValueError):
            measure(f,0,1.001)


def load_tests(loader, tests, pattern):
    import test_handover
    tests.addTests(loader.loadTestsFromModule(test_handover))
    import test_transit
    tests.addTests(loader.loadTestsFromModule(test_transit))
    return tests


if __name__=='__main__':
    unittest.main(verbosity=2)
