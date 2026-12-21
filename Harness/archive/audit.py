"""Read-only cross-check of the local Alpha 2 snapshot. Run from workspace root."""
from pathlib import Path
from hashlib import sha256
import zipfile, json, csv, difflib
from PIL import Image

game = Path('CodexGame')
old = Path('Alpha2Evidence')
out = Path('Harness/archive')
def digest(p): return sha256(p.read_bytes()).hexdigest()
def load(p): return json.loads(p.read_text('utf-8-sig'))
def save(p,v): p.write_text(json.dumps(v,ensure_ascii=False,indent=2), encoding='utf8')
def check(ok, msg):
    if not ok: raise ValueError(msg)

def audit():
    report = {}
    delta = []
    for path in Path('Godot_Codex_Handoff/reference').glob('*.zip'):
        with zipfile.ZipFile(path) as z:
            items = {}
            for name in z.namelist():
                a,b = z.read(name), (game/name).read_bytes()
                items[name] = dict(original=sha256(a).hexdigest(),current=sha256(b).hexdigest(),
                                   snapshot=(old/name).is_file() and (old/name).read_bytes()==a)
                if a!=b and 'Alpha1' in path.name:
                    delta.extend(difflib.unified_diff(a.decode().splitlines(True),b.decode().splitlines(True),'alpha1/'+name,'alpha2/'+name))
            report[path.name] = items
            print(path.name,len(items),'changed',[k for k,v in items.items() if v['original']!=v['current']])
    (out/'alpha1-to-2.diff').write_text(''.join(delta), encoding='utf8')
    for filename in ('baseline.csv','final.csv'):
        changed = {}
        with (old/filename).open(encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                p = Path(row['Path']).relative_to(game.resolve())
                h = row['Hash'].lower()
                actual = digest(game/p) if (game/p).is_file() else None
                if h!=actual:
                    changed[str(p)] = dict(previous=h,now=actual,retained=(old/p).is_file() and digest(old/p)==h)
        report[filename]=changed
        print(filename,list(changed))
    assets=load(game/'docs/assets/asset_catalog.json')['assets']
    base=game/'Resource/FreeKnight_v1'
    disk={p.relative_to(base).as_posix():digest(p) for p in base.rglob('*') if p.is_file()}
    check(len(assets)==242 and disk=={a['path'].split('!/')[-1]:a['sha256'] for a in assets}, 'members')
    pairs=0
    for a in assets[:240]:
        if a['format']=='PNG':
            b,=[b for b in assets[:240] if b['format']=='GIF' and (a['style'],a['suggested_role'])==(b['style'],b['suggested_role'])]
            check(a['bounds']==b['bounds'] and len(a['order'])==b['frames'],'pair')
            pairs+=1
    check(pairs==120,'pair count')
    report.update(extracted=len(disk),pairs=pairs)
    art=load(game/'docs/assets/runtime.json')
    check(len(art['assets'])==9 and all(digest(game/a['path'][6:])==a['sha256'] for a in art['assets']),'runtime')
    check(len(art['cells'])==24 and all(not a['fully_transparent'] for a in art['cells']),'cells')
    prior=load(game/'docs/ai_harness/evidence.json')
    report['game_delta']=[p for p,h in prior['game'].items() if digest(game/p)!=h]
    runs={}
    for project in (game,Path('Alpha2Demo')):
        for d in sorted((project/'.ai_godot/runs').iterdir()):
            if not (d/'result.json').is_file(): continue
            result=load(d/'result.json')
            entry={k:result[k] for k in ['status','exit_code','error_markers','timeout']}
            runs[d.as_posix()]=entry
            if (d/'native.json').is_file():
                n=load(d/'native.json')
                check(n==result['native_report'],d)
                entry.update(assertions=n.get('assertions_executed'),nodes=len(n.get('nodes',[])),signals=n.get('connection_count'),regions=sum(a.get('regions_verified',0) for a in n.get('animations',[])))
            if d.name.endswith('play_test'):
                entry['screens']={p.name:digest(p) for p in d.glob('*.png')}
                if entry['status']=='FAIL': entry['failure']=n['steps'][-1]
    for c in prior['cases']+[dict(run=d.as_posix(),case=name) for name,d in zip(('route','edge'),sorted((game/'.ai_godot/runs').glob('179784218*')))]:
        d=game/c['run'] if 'screens' in c else Path(c['run'])
        r=runs[d.as_posix()]
        spec=load(game/'qa'/(c['case']+'.json'))
        req=load(d/'request.json')
        n=load(d/'native.json')
        check(r['status']=='PASS' and not any(r[k] for k in ['exit_code','error_markers','timeout']),d)
        check(all(req[k]==spec[k] for k in ('scene','steps')) and len(n['steps'])==len(req['steps']) and all(s['status']=='PASS' for s in n['steps']),d)
        if 'screens' in c: check(c['screens']==r['screens'] and c['checks']==r['assertions'],d)
        check(set(r['screens'])=={s['name']+'.png' for s in req['steps'] if s['type']=='screenshot'},d)
        for name in r['screens']:
            with Image.open(d/name) as im:
                r['size']=im.size
                im.verify()
    report['runs']=runs
    print(report['game_delta'],len(runs),'runs',[(k,v['failure']) for k,v in runs.items() if 'failure' in v])
    save(out/'audit.json',report)

if __name__=='__main__': audit()

