import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import live
import harness as h

class LiveTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        for name in ('demo.tscn','panel.tscn'):
            (self.root/name).write_text('test')
        self.plan=dict(scene='res://demo.tscn',instance='res://panel.tscn',
                       parent='UI',name='Panel',label='UI/Label',text='Ready')

    def test_plan(self):
        self.assertEqual(live.validate(self.root,self.plan)['before'], h.hash_file(self.root/'demo.tscn'))
        for change in [dict(instance='res://demo.tscn'),dict(label='../Title'),dict(parent='/root'),
                       dict(instance='res://../external.tscn'),dict(name='x/y'),dict(script='x'),dict(text=1)]:
            with self.assertRaises(h.Failure):
                live.validate(self.root,self.plan|change)

    def test_disconnect(self):
        p=subprocess.Popen([sys.executable,'-c','pass'])
        p.wait(timeout=5)
        with self.assertRaisesRegex(h.Failure,'disconnected'):
            live.receive(self.root/'missing',0,p,1)

    def test_timeout_and_sequence(self):
        proc=SimpleNamespace(poll=lambda:None)
        with self.assertRaisesRegex(h.Failure,'timeout'):
            live.receive(self.root/'missing',0,proc,.01)
        h.write_json(self.root/'reply',dict(ok=True,seq=1))
        with self.assertRaisesRegex(h.Failure,'bad response'):
            live.receive(self.root/'reply',0,proc,.1)

    def test_capture_limits(self):
        trace=dict(type='trace',name='run',node='A/B',frames=60)
        args=h.parse(['play-test','spec.json','--graphical','--test-data-safe'])
        for change in [dict(frames=61),dict(name='../file'),dict(node='/root'),dict(frames=True),{}]:
            h.write_json(self.root/'spec.json',dict(scene='demo.tscn',steps=[dict(type='assert')]+[trace|change]*3))
            with self.assertRaises(h.Failure):
                h.play_test(args,self.root)
        args.resolution='9999x9999'
        h.write_json(self.root/'spec.json',dict(scene='demo.tscn',steps=[dict(type='assert')]))
        with self.assertRaises(h.Failure):
            h.play_test(args,self.root)
