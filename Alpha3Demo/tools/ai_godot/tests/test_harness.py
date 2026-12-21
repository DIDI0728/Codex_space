import contextlib, io, json, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import harness as h
from PIL import Image, ImageDraw

class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name).resolve(); (self.root/'project.godot').write_text('config_version=5'); (self.root/'assets').mkdir()
        self.sheet=self.root/'assets'/'乱名.png'; im=Image.new('RGBA',(128,16)); draw=ImageDraw.Draw(im); draw.rectangle((3,2,11,14),fill=(10,20,30,255)); im.save(self.sheet)
        self.original=h.hash_file(self.sheet)
    def tearDown(self): self.tmp.cleanup()
    def call(self,*args):
        stream=io.StringIO()
        with contextlib.redirect_stdout(stream): code=h.main(['--project',str(self.root),*args])
        return code,json.loads(stream.getvalue())
    def plan(self):
        code,result=self.call('sprite-plan','assets/乱名.png','assets/frames.tres','--rows','1','--cols','8','--animation','walk:0:10:true'); self.assertEqual(code,0); return Path(result['plan']),result
    def test_scan_duplicates_and_semantics_not_invented(self):
        (self.root/'assets'/'copy.png').write_bytes(self.sheet.read_bytes()); (self.root/'assets'/'broken.png').write_bytes(b'bad')
        code,report=self.call('scan'); self.assertEqual(code,0); self.assertEqual(report['images'],3); self.assertEqual(report['decoded'],2)
        records=h.read_json(Path(report['catalog']))['assets']; self.assertTrue(any(r['duplicate_of'] for r in records)); self.assertTrue(all(r['semantic_status']=='UNREVIEWED' for r in records)); self.assertTrue(Path(report['contact_sheets'][0]).is_file()); self.assertEqual(h.hash_file(self.sheet),self.original)
    def test_sprite_grid(self):
        path,result=self.plan(); p=h.read_json(path); self.assertEqual((p['cell_width'],p['cell_height']),(16,16)); self.assertEqual(p['animations'][0]['frames'],list(range(8))); self.assertEqual(p['source_sha256'],self.original); m=h.read_json(Path(result['metrics'])); self.assertEqual(len(m),8); self.assertEqual(m[-1]['region'],[112,0,16,16]); self.assertTrue(m[-1]['fully_transparent']); self.assertEqual(h.hash_file(self.sheet),self.original)
    def test_zip_no_extraction_and_animation(self):
        import zipfile
        data=io.BytesIO()
        Image.new('RGB',(6,5),'red').save(data,format='GIF',save_all=True,
            append_images=[Image.new('RGB',(6,5),'green')],duration=[80,120])
        with zipfile.ZipFile(self.root/'assets'/'images.zip','w') as z:
            z.writestr('../outside.png',self.sheet.read_bytes())
            z.writestr('a/b.gif',data.getvalue())
        self.assertEqual(self.call('scan')[1]['images'],1)
        code,report=self.call('scan','--zip')
        self.assertEqual((code,report['decoded']),(0,3))
        items=h.read_json(Path(report['catalog']))['assets']
        self.assertEqual(next(a for a in items if a['format']=='GIF')['duration_ms'],[80,120])
        self.assertFalse((self.root/'outside.png').exists())
        self.assertFalse((self.root/'assets'/'a').exists())
    def test_bad_zip_blocked(self):
        (self.root/'assets'/'bad.zip').write_bytes(b'bad')
        self.assertEqual(self.call('scan','--zip')[0],2)
    def test_preview_nearest_enlargement(self):
        _,result=self.plan()
        with Image.open(result['preview']) as preview:
            self.assertEqual(preview.getpixel((33,23)),(10,20,30))
            self.assertEqual(preview.getpixel((32,21)),(27,30,37))
    def test_non_divisible_grid(self):
        code,_=self.call('sprite-plan','assets/乱名.png','assets/frames.tres','--rows','1','--cols','7','--animation','walk:0:10:true'); self.assertEqual(code,2)
    def test_plan_requires_review(self):
        path,_=self.plan(); code,report=self.call('sprite-build',str(path)); self.assertEqual(code,2); self.assertIn('Review',report['reason']); self.assertFalse((self.root/'assets'/'frames.tres').exists())
    def test_source_change_refused(self):
        path,_=self.plan(); p=h.read_json(path); p['review_status']='REVIEWED'; h.write_json(path,p); Image.new('RGBA',(128,16),(1,2,3,255)).save(self.sheet); code,report=self.call('sprite-build',str(path)); self.assertEqual(code,2); self.assertIn('Source changed',report['reason'])
    def test_overwrite_refused(self):
        path,_=self.plan(); p=h.read_json(path); p['review_status']='REVIEWED'; h.write_json(path,p); dest=self.root/'assets'/'frames.tres'; dest.write_text('user resource'); code,report=self.call('sprite-build',str(path)); self.assertEqual(code,2); self.assertEqual(dest.read_text(),'user resource')
    def test_path_escape(self):
        code,report=self.call('scan','--directory','..'); self.assertEqual(code,2); self.assertIn('outside',report['reason'])
    def test_missing_ref_candidate(self):
        (self.root/'test.gd').write_text('const A = preload("res://assets/missing.png")'); code,r=self.call('check','test.gd'); self.assertEqual(code,1); self.assertEqual(r['status'],'REVIEW_REQUIRED'); self.assertEqual(r['missing_candidates'][0]['target'],'res://assets/missing.png')
    def test_existing_ref(self):
        (self.root/'test.gd').write_text('const A = preload("res://assets/乱名.png")'); code,r=self.call('check','test.gd'); self.assertEqual(code,0); self.assertEqual(r['status'],'PASS')
    def test_missing_engine(self):
        with patch.object(h,'engine_path',return_value=None):
            code,r=self.call('doctor'); self.assertEqual(code,0); self.assertEqual(r['capabilities']['godot_cli']['status'],'UNAVAILABLE'); self.assertEqual(r['capabilities']['render_capture']['status'],'UNVERIFIED'); code,r=self.call('import'); self.assertEqual(code,2)
    def test_save_ack_required(self):
        code,r=self.call('smoke'); self.assertEqual(code,2); self.assertIn('test-data-safe',r['reason'])
    def test_headless_visual_refused(self):
        (self.root/'sample.tscn').write_text('[gd_scene format=3]'); h.write_json(self.root/'test.json',{'scene':'res://sample.tscn','steps':[{'type':'assert','property':'name','value':'x'},{'type':'screenshot'}]}); code,r=self.call('play-test','test.json','--test-data-safe'); self.assertEqual(code,2); self.assertIn('graphical',r['reason'])
    def test_scenario_no_assert_refused(self):
        (self.root/'sample.tscn').write_text('[gd_scene format=3]'); h.write_json(self.root/'test.json',{'scene':'res://sample.tscn','steps':[{'type':'wait'}]}); code,r=self.call('play-test','test.json','--test-data-safe'); self.assertEqual(code,2); self.assertIn('assertion',r['reason'])
    def test_exit_zero_with_errors_is_fail(self):
        with patch.object(h,'invoke',return_value=(0,'SCRIPT ERROR: fake diagnostic',False)),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(h.result_run(self.root,'test',['fake'],1),1)
    def test_missing_native_report_fails(self):
        with patch.object(h,'invoke',return_value=(0,'',False)),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(h.result_run(self.root,'test',['fake'],1,self.root/'missing.json'),1)
    def test_timeout_fails(self):
        with patch.object(h,'invoke',return_value=(124,'TIMEOUT',True)),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(h.result_run(self.root,'test',['fake'],1),1)
    def test_demo_generation(self):
        target=self.root.parent/(self.root.name+'_demo'); self.addCleanup(lambda: __import__('shutil').rmtree(target,ignore_errors=True)); script=Path(h.__file__).with_name('make_demo.py'); r=subprocess.run([sys.executable,str(script),str(target)],capture_output=True,text=True); self.assertEqual(r.returncode,0,r.stderr); self.assertTrue((target/'project.godot').is_file()); self.assertTrue((target/'assets'/'demo_frames.tres').is_file()); self.assertTrue((target/'qa'/'ui_visual.json').is_file()); r=subprocess.run([sys.executable,str(script),str(target)],capture_output=True,text=True); self.assertNotEqual(r.returncode,0)

if __name__=='__main__': unittest.main()
