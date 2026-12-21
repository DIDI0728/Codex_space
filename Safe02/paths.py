from pathlib import Path
import sys
sys.path.insert(0,'Alpha3Demo/tools/ai_godot')
import safe_files as fs
import harness as h
root=Path('Safe02/boundary').absolute()
src=Path('Safe02/verify/fixture').absolute()
(root/'nonempty'/'keep.txt').write_text('preserve')
assert (root/'alias').is_junction()
records=[]
for name,dest in [('same',src),('nested',src/'invalid'),('nonempty',root/'nonempty'),
                  ('traversal',root/'../outside'),('junction',root/'alias'/'trial')]:
    try:
        fs.claim(src,dest,'conflict')
    except h.Failure as exc:
        records.append(dict(case=name,target=str(dest),state='REJECTED',reason=str(exc)))
    else:
        raise AssertionError(dest)
assert not list((root/'outside').iterdir())
assert (root/'nonempty'/'keep.txt').read_text()=='preserve'
h.write_json(root/'results.json',dict(time=h.stamp(),junction=True,attributes=(root/'alias').lstat().st_file_attributes,
             kept=True,outside_empty=True,cases=records))
print(records)
