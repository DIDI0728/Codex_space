"""Check captured values against the game-specific pause and animation contract."""
import argparse
import json
from itertools import groupby
from pathlib import Path
from hashlib import sha256
from PIL import Image

def verify(condition, message):
    if not condition:
        raise ValueError(message)

def check(run, size, scenario='pause.json'):
    def read(name):
        return json.loads((run/name).read_text(encoding='utf8'))
    request, result = read('request.json'), read('result.json')
    spec = json.loads(Path(__file__).with_name(scenario).read_text(encoding='utf8'))
    verify(all(request[k]==v for k,v in spec.items()), 'different test')
    verify(result['status']=='PASS' and '--fixed-fps' in result['command'], 'run failed or not fixed')
    steps = result['native_report']['steps']
    if scenario=='safe_pause.json':
        verify(result['native_report']['window_size']==size, 'OS window dimensions')
        verify(Path(result['native_report']['user_dir'])==Path(result['verified_user_dir']), 'profile mismatch')
        # 480x270 canvas_items, integer scaling with aspect keep.
        scale = min(size[0]//480,size[1]//270)
        size = [480*scale,270*scale]
    verify(len(steps)==len(spec['steps']), 'incomplete')
    traces = {}
    for action, step in zip(spec['steps'], steps):
        if action['type']!='trace':
            continue
        samples = step['samples']
        verify(len(samples)==action['frames'], 'sample count')
        for i,s in enumerate(samples):
            file = f"{action['name']}_{i:03}.png"
            verify(s['file']==file and s['size']==size, 'unexpected file/window')
            with Image.open(run/file) as im:
                verify(list(im.size)==size, 'PNG dimensions')
                im.verify()
            for key in ('draw','physics'):
                verify(s[key]==samples[0][key]+i, 'skipped '+key)
        traces[action['name']] = samples
    moving, frozen = traces['stride'], traces['frozen']
    sequence = [frame for frame,_ in groupby(s['frame'] for s in moving)]
    verify(sequence==[0,1,2,3,4,5,0], 'run did not loop')
    for i,s in enumerate(moving):
        verify(not s['paused'] and s['animation']=='run', 'wrong state')
        verify(abs(s['position'][0]-moving[0]['position'][0]-2.5*i)<0.01, 'movement discontinuity')
    for s in frozen:
        verify(s['paused'] and s['position']==moving[-1]['position'], 'pause drift')
        verify(s['animation']=='idle' and s['frame']==frozen[0]['frame'], 'animation advanced')
    hashes={sha256((run/s['file']).read_bytes()).hexdigest() for s in frozen}
    verify(len(hashes)==1,'paused pixels changed')
    print('PASS',size,'stride',sequence,'frozen',len(frozen),'identical frames',frozen[0]['position'])

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('run',type=Path)
    parser.add_argument('size')
    parser.add_argument('--scenario',choices=['pause.json','safe_pause.json'],default='pause.json')
    args=parser.parse_args()
    check(args.run,list(map(int,args.size.split('x'))),args.scenario)
