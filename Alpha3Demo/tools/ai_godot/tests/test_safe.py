import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import harness as h
import safe_files as fs
if sys.platform == 'win32':
    from safe_edit import check_reply
    from safe_process import environment, verify_profile


class Boundaries(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.src = self.base/'source'
        self.src.mkdir()
        (self.src/'project.godot').write_bytes(b'project')

    def test_exclusions_and_delta(self):
        for key in ('.godot/cache','.ai_godot/runs/log','data.uid','x.import','t.tres','log.txt','user.png'):
            path = self.src/key
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(b'old')
        before = fs.manifest(self.src)
        self.assertEqual(set(before),{'project.godot','data.uid','x.import','t.tres','log.txt','user.png'})
        (self.src/'data.uid').write_bytes(b'new')
        (self.src/'x.import').unlink()
        (self.src/'a.gd').touch()
        diff = fs.changes(before,fs.manifest(self.src))
        self.assertEqual({k:v['kind'] for k,v in diff.items()},
                         {'a.gd':'added','x.import':'deleted','data.uid':'modified'})

    def test_conflicting_paths(self):
        for dest in (self.src,self.src/'child',self.base,self.base/'../escape'):
            with self.assertRaises(h.Failure):
                fs.claim(self.src,dest,'x')

    def test_lock_ownership(self):
        dest = self.base/'candidate'
        lock = fs.claim(self.src,dest,'first')
        for f in (lambda:fs.release(lock,'foreign'),lambda:fs.claim(self.src,dest,'other')):
            with self.assertRaises(h.Failure):
                f()
        self.assertTrue(lock.exists())
        fs.release(lock,'first')
        with self.assertRaises(h.Failure):
            fs.claim(self.src,dest,'first')

    def test_rebuild_without_shared_files(self):
        first = fs.manifest(self.src)
        for name in ('failed','fresh'):
            copy = self.base/name
            fs.copy_project(self.src,copy,first)
            self.assertFalse((copy/'project.godot').samefile(self.src/'project.godot'))
            self.assertEqual(fs.manifest(copy),first)
            (copy/'project.godot').write_text('abandoned')
        self.assertEqual(fs.manifest(self.src),first)

    def test_plan_binding(self):
        src = fs.PLUGIN.parents[1]
        data = json.loads((src/'qa/safe_label.json').read_text('utf8'))
        files = fs.manifest(src)
        plan = fs.build_plan(src,data,files)
        fs.verify_plan(src,plan,files,fs.digest(plan))
        for change in ({'allowed':['project.godot']},{'baseline':'stale'},{'schema':1}):
            changed = plan|change
            with self.assertRaises(h.Failure):
                fs.verify_plan(src,changed,files,fs.digest(changed))
        with self.assertRaises(h.Failure):
            fs.build_plan(src,data|{'script':'x'},files)

    @unittest.skipUnless(sys.platform=='win32','Windows')
    def test_protocol_identity(self):
        identity=dict(session='s',transaction='t',pid=78,scene='s.tscn',schema=2,seq=1,plan='p',op='apply')
        reply=dict(identity,ok=True,state={'root':'s.tscn'})
        check_reply(reply,identity)
        for field in identity:
            with self.assertRaises(h.Failure):
                check_reply(reply|{field:False},identity)
        with self.assertRaises(h.Failure):
            check_reply(reply|{'state':{'root':'other'}},identity)

    @unittest.skipUnless(sys.platform=='win32','Windows')
    def test_profile_escape(self):
        env=environment(self.base)
        self.assertTrue(Path(env['APPDATA']).is_relative_to(self.base))
        (self.base/'profile.log').write_text('USER_DIR='+str(self.src)+'\nSENTINEL_OK=abcd')
        with self.assertRaises(h.Failure):
            verify_profile(self.base,'abcd')
