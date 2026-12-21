"""Index a reviewed local run set. This records hashes, never grants visual approval."""
from pathlib import Path
from hashlib import sha256
import json
import zipfile

root=Path(__file__).resolve().parent.parent

def digest(p):
    return sha256(p.read_bytes()).hexdigest()

def read(p):
    return json.loads(p.read_text('utf-8-sig'))

def index(project):
    base=root/project
    runs=base/'.ai_godot/runs'
    sources={p.relative_to(base).as_posix():digest(p) for p in sorted(base.rglob('*'))
             if p.is_file() and not {'.godot','.ai_godot','__pycache__','docs'} & set(p.relative_to(base).parts)}
    records={}
    for d in sorted(runs.iterdir()):
        if not d.is_dir():
            records[d.name]=digest(d)
            continue
        entry={'files':{p.name:digest(p) for p in sorted(d.iterdir()) if p.is_file()}}
        records[d.name]=entry
        if (d/'result.json').exists():
            r=read(d/'result.json')
            entry.update(status=r['status'],exit_code=r['exit_code'],errors=r['error_markers'],
                         assertions=r.get('native_report',{}).get('assertions_executed'))
        if (d/'audit.json').exists():
            r=read(d/'audit.json')
            entry.update(exit_code=r['exit_code'],ops=r['operations'])
    return dict(sources=sources,runs=records)

def build():
    data={p:index(p) for p in ['Alpha3Demo','Harness/transfer','Harness/archive/fixture']}
    a=data['Alpha3Demo']['sources']
    for k,v in a.items():
        if k.startswith(('addons/','tools/')) and not k.endswith('.uid'):
            if data['Harness/transfer']['sources'].get(k)!=v: raise ValueError('tool mismatch '+k)
        if k.startswith('art/') or k in ('game/fox.gd','game/main.gd','game/fox.tscn'):
            if k=='art/fox.tres':
                # Only the two reviewed Godot metadata additions are expected.
                original=(root/'CodexGame'/k).read_bytes()
                expected=original.replace(b'format=3]',b'format=3 uid="uid://dkca5tqtpynoi"]',1)
                uid=b'uid="uid://bjra3qgpmtto1"'
                if uid not in (root/'Alpha3Demo/art/fox.png.import').read_bytes():
                    raise ValueError('texture UID mismatch')
                expected=expected.replace(b'Texture2D" path=',b'Texture2D" '+uid+b' path=',1)
                if sha256(expected).hexdigest()!=v: raise ValueError('unreviewed animation change')
                data['reviewed_uid_delta']={'path':k,'original':sha256(original).hexdigest(),'current':v}
                continue
            if v!=digest(root/'CodexGame'/k): raise ValueError('baseline mismatch '+k)
    pack=root/'Harness/archive/Godot_AI_Harness_V2.0_Alpha2.zip'
    if digest(pack)!=pack.with_suffix('.zip.sha256').read_text().split()[0]: raise ValueError('zip hash')
    with zipfile.ZipFile(pack) as z:
        lines=z.read('SHA256SUMS').decode().splitlines()
        if len(lines)!=len(z.namelist())-1: raise ValueError('manifest count')
        for line in lines:
            expected,name=line.split('  ',1)
            if expected!=sha256(z.read(name)).hexdigest(): raise ValueError(name)
    data['archive_sha256']=digest(pack)
    print('Verified manifest, shared source and original art. Indexed',len(a),'Alpha3Demo source files.')
    return data

if __name__=='__main__':
    snapshot=build()
    with (root/'Harness/docs/evidence.json').open('x',encoding='utf8') as f:
        json.dump(snapshot,f,ensure_ascii=False,indent=2)
