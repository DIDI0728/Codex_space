import sys,os,subprocess,json
from pathlib import Path
sys.path.insert(0,'Alpha3Demo/tools/ai_godot')
import background
background.isolate()
if len(sys.argv)==1:
    desktop=background.verify()
    child=subprocess.run([sys.executable,'-B',__file__,'child'],capture_output=True)
    assert child.returncode==0 and child.stdout.decode().strip()==desktop
    Path('Safe02/desktop.json').write_text(json.dumps(dict(parent=desktop,child=child.stdout.decode().strip(),
                                                       input_desktop_distinct=True)))
else:
    print(background.verify())
