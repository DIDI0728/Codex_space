"""Only trusted local projects. Never follow links, mirror caches or reuse a workspace."""
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat

import harness as h
from live import require, scene_file, validate

EXCLUDED = {'.godot', '.ai_godot/runs'}
PLUGIN = Path(__file__).resolve().parents[2] / 'addons/ai_live'


def checked(path):
    path = Path(path)
    require('..' not in path.parts and not path.anchor.startswith('\\\\'), 'path traversal or network')
    path = path.absolute()
    for part in [*reversed(path.parents), path]:
        require(':' not in part.name and not part.name.endswith((' ', '.')), 'path alias')
        try:
            meta = part.lstat()
        except FileNotFoundError:
            continue
        require(not stat.S_ISLNK(meta.st_mode) and not getattr(meta, 'st_file_attributes', 0) &
                stat.FILE_ATTRIBUTE_REPARSE_POINT, 'link or reparse point')
    return path


def manifest(root):
    files = {}
    def walk(folder):
        for p in sorted(folder.iterdir()):
            checked(p)
            key = p.relative_to(root).as_posix()
            if key in EXCLUDED:
                require(p.is_dir(), 'reserved cache path')
                continue
            if p.is_dir():
                walk(p)
            else:
                require(p.is_file() and p.stat().st_nlink == 1, 'unsupported or hardlinked file')
                files[key] = dict(bytes=p.stat().st_size, sha256=h.hash_file(p))
    walk(checked(root))
    return files


def changes(before, after):
    delta = {}
    for key in sorted(before.keys() | after.keys()):
        if before.get(key) != after.get(key):
            kind = 'added' if key not in before else 'deleted' if key not in after else 'modified'
            delta[key] = dict(kind=kind, old=before.get(key), new=after.get(key))
    return delta


def copy_project(src, dst, files):
    dst.mkdir()
    for key in files:
        target = dst/key
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(checked(src/key), checked(target))
    require(manifest(dst) == files, 'copy mismatch')


def claim(source, folder, transaction):
    source, folder = checked(source), checked(folder)
    require(not folder.is_relative_to(source) and not source.is_relative_to(folder), 'nested work')
    require((source/'project.godot').is_file(), 'missing project')
    try:
        folder.mkdir()
    except FileExistsError:
        raise h.Failure('locked or previously used workspace')
    lock = folder/'owner.lock'
    with lock.open('x') as stream:
        json.dump(dict(transaction=transaction, pid=os.getpid(), time=h.stamp()), stream)
    return lock


def release(lock, transaction):
    owner = h.read_json(checked(lock))
    require(owner['transaction'] == transaction and owner['pid'] == os.getpid(), 'foreign lock')
    lock.rename(lock.with_suffix('.released'))


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def build_plan(source, spec, files):
    require('project.godot' in files and 'override.cfg' not in files, 'unsupported project')
    config = (source/'project.godot').read_text('utf8')
    sections = re.findall(r'(?ms)^\[editor_plugins\]\s*(.*?)(?=^\[|\Z)', config)
    require(len(sections) == 1 and sections[0].strip() ==
            'enabled=PackedStringArray("res://addons/ai_live/plugin.cfg")', 'plugin whitelist')
    require(config.count('[editor_plugins]') == 1 and 'editor_plugins/' not in config
            and 'override.cfg' not in config and 'config/project_settings_override' not in config,
            'ambiguous settings')
    for path in PLUGIN.iterdir():
        if path.is_file():
            require(files.get('addons/ai_live/'+path.name, {}).get('sha256') == h.hash_file(path),
                    'plugin mismatch')
    require(not any(k.endswith(('.gdextension','.gdnlib')) for k in files), 'native extensions')
    if 'instance' in spec:
        operation = validate(source, spec)
        kind = 'instance_label'
    else:
        require(set(spec) == {'scene','label','text','original'}, 'schema')
        require(all(isinstance(v,str) and 0 < len(v) <= 256 for v in spec.values()), 'value')
        require(re.fullmatch(r'\w+(?:/\w+)*',spec['label']) and spec['text'] != spec['original'], 'label')
        target = scene_file(source,spec['scene'])
        operation = dict(spec, before=h.hash_file(target))
        kind = 'label_text'
    target = spec['scene'][6:]
    require(target in files and files[target]['sha256'] == operation['before'], 'target changed')
    return dict(schema=2, transaction=secrets.token_hex(16), session=secrets.token_hex(16),
                project_id=source.name, baseline=digest(files), operation=kind, edit=operation,
                allowed=[target], approval='Only the target scene in a new disposable preview')


def verify_plan(source, plan, files, approved):
    require(digest(plan) == approved, 'approval digest')
    spec = {k:v for k,v in plan['edit'].items() if k not in ('before','source')}
    expected = build_plan(source, spec, files)
    for key in ('transaction','session'):
        require(re.fullmatch('[0-9a-f]{32}',plan[key]), 'bad id')
        expected[key] = plan[key]
    require(plan == expected, 'stale plan')


def audit_diff(source, project, before, after, folder):
    delta = changes(before,after)
    h.write_json(folder/'diff.json',delta)
    for key in delta:
        if key.endswith(('.tscn','.tres','.uid','.import','.godot','.gd')):
            def lines(root, index):
                return checked(root/key).read_bytes().decode('utf8',errors='replace').splitlines(True) if key in index else []
            patch = difflib.unified_diff(lines(source,before),lines(project,after),'before/'+key,'after/'+key)
            dest = folder/'patches'/(key+'.diff')
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(''.join(patch).encode())
    return delta
