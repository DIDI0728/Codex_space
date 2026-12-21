#!/usr/bin/env python3
"""Local, explicit Godot automation. No downloads, network server or implicit edits."""
from __future__ import annotations
import zipfile, argparse, datetime as dt, hashlib, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

VERSION = '2.0.0-alpha.3-dev'
HERE = Path(__file__).resolve().parent
IMAGE_EXT = {'.png','.jpg','.jpeg','.webp','.bmp','.gif','.tga','.svg','.exr','.dds','.ktx','.hdr','.avif'}
SKIP = {'.git','.godot','.ai_godot','__pycache__','.venv','node_modules'}
ERROR_RE = re.compile(r'(?im)^\s*(?:SCRIPT ERROR:|ERROR:|Parse Error:|Failed to load script)')

class Failure(Exception): pass

def stamp(): return dt.datetime.now(dt.timezone.utc).isoformat()
def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    tmp.replace(path)
def read_json(path): return json.loads(path.read_text(encoding='utf-8-sig'))
def emit(value): print(json.dumps(value,ensure_ascii=False,indent=2))
def resolve_project(value):
    p=Path(value).expanduser().resolve()
    if not (p/'project.godot').is_file(): raise Failure(f'No project.godot in {p}')
    return p

def within(root, value):
    value=str(value)
    if value.startswith('res://'): value=value[6:]
    p=(root/value).resolve()
    if not p.is_relative_to(root): raise Failure(f'Path outside project: {value}')
    return p

def res(root,path): return 'res://'+path.relative_to(root).as_posix()
def outdir(root):
    p=within(root,'.ai_godot'); p.mkdir(exist_ok=True)
    (p/'.gdignore').touch(exist_ok=True)
    return p

def run_dir(root, name):
    p=outdir(root)/'runs'/f'{time.time_ns()}_{name}'
    p.mkdir(parents=True,exist_ok=False); return p

def iterfiles(root, start):
    for current, dirs, files in os.walk(start,followlinks=False):
        dirs[:]=sorted(d for d in dirs if d not in SKIP and not (Path(current)/d).is_symlink())
        for name in sorted(files):
            p=Path(current)/name
            if not p.is_symlink() and p.is_file() and p.resolve().is_relative_to(root): yield p

def engine_path(value=None):
    candidates=[value or os.environ.get('GODOT_BIN')]
    if not candidates[0]: candidates+=['godot4','godot','Godot_v4.exe','godot.exe']
    for c in candidates:
        if c:
            p=shutil.which(c) or (str(Path(c).expanduser().resolve()) if Path(c).expanduser().is_file() else None)
            if p: return p
    return None

def invoke(cmd, cwd, timeout, env=None):
    try:
        proc=subprocess.run(cmd,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout,check=False,env=env)
        return proc.returncode, proc.stdout.decode('utf-8',errors='replace'),False
    except subprocess.TimeoutExpired as exc:
        output=exc.stdout or b''
        return 124, output.decode('utf-8',errors='replace')+'\nTIMEOUT',True
    except OSError as exc: return 127,str(exc),False

def engine_version(binary,root):
    code,output,_=invoke([binary,'--version'],root,15)
    version=output.strip()
    if code!=0 or not re.match(r'^4\.',version): raise Failure(f'Expected Godot 4.x, got: {version}')
    return version

def require_engine(args,root):
    binary=engine_path(args.godot)
    if not binary: raise Failure('Godot unavailable; set --godot or GODOT_BIN. Engine operation NOT RUN.')
    return binary,engine_version(binary,root)

def result_run(root, name, cmd, timeout, expected_report=None, directory=None):
    directory=directory or run_dir(root,name)
    env=None
    profile_path=None
    if name in ('play_test','headless_smoke_only') and sys.platform=='win32':
        from safe_process import environment, PROBE, verify_profile
        import secrets
        env=environment(directory)
        token=secrets.token_hex(12)
        probe=directory/'probe.gd'
        probe.write_text(PROBE,encoding='utf8')
        rc,log,expired=invoke([cmd[0],'--headless','--path',str(root),'--script',str(probe)],
                              root,20,dict(env,SAFE_SENTINEL=token))
        (directory/'profile.log').write_text(log,encoding='utf8')
        if rc or expired or ERROR_RE.search(log):
            raise Failure('Isolated profile probe failed')
        profile_path=str(verify_profile(directory,token))
    if name in ('play_test','headless_smoke_only') and sys.platform.startswith('linux'):
        env=os.environ.copy(); profile=directory/'profile'; profile.mkdir()
        for key,child in [('XDG_DATA_HOME','data'),('XDG_CONFIG_HOME','config'),('XDG_CACHE_HOME','cache')]:
            folder=profile/child; folder.mkdir(); env[key]=str(folder)
    code,output,timed_out=invoke(cmd,root,timeout,env=env)
    (directory/'engine.log').write_text(output,encoding='utf-8')
    errors=ERROR_RE.findall(output)
    result={'operation':name,'timestamp':stamp(),'command':cmd,'exit_code':code,'timeout':timed_out,'error_markers':len(errors),'log':str(directory/'engine.log'),'status':'PASS' if code==0 and not errors and not timed_out else 'FAIL'}
    if profile_path:
        result['verified_user_dir']=profile_path
    if expected_report:
        if not expected_report.is_file(): result.update(status='FAIL',reason='Native report missing')
        else:
            try:
                report=read_json(expected_report); result['native_report']=report
                if report.get('status')!='PASS': result['status']='BLOCKED' if report.get('status')=='BLOCKED' and result['status']=='PASS' else 'FAIL'
            except (OSError,ValueError,AttributeError): result.update(status='FAIL',reason='Invalid native report')
    write_json(directory/'result.json',result); emit(result)
    return 0 if result['status']=='PASS' else 1

def native(args,root,op,request,graphical=False):
    binary,version=require_engine(args,root)
    directory=run_dir(root,op); request_path=directory/'request.json'; report=directory/'native.json'
    request.update(operation=op,report=str(report),artifact_dir=str(directory),engine_version=version)
    write_json(request_path,request)
    script=HERE/'native'/'bridge.gd'
    if not script.is_relative_to(root): raise Failure('Copy tools/ai_godot into project before running native commands.')
    cmd=[binary,'--path',str(root)]
    if not graphical: cmd+=['--headless']
    if op=='play_test' and args.fixed_fps: cmd+=['--fixed-fps','60']
    if op=='play_test' and args.resolution:
        cmd+=['--resolution',args.resolution]
    cmd+=['--script',res(root,script),'--',str(request_path)]
    return result_run(root,op,cmd,args.timeout,report,directory)

def doctor(args,root):
    caps={}; binary=engine_path(args.godot)
    caps['project_read']={'status':'VERIFIED','evidence':str(root/'project.godot')}
    try:
        d=run_dir(root,'doctor'); p=d/'probe.txt'; p.write_text('probe',encoding='utf-8'); assert p.read_text()=='probe'; p.unlink()
        caps['project_write']={'status':'VERIFIED','evidence':str(d)}
    except OSError as exc:
        caps['project_write']={'status':'UNAVAILABLE','evidence':str(exc)}; raise Failure(str(exc))
    caps['godot_cli']={'status':'UNAVAILABLE','evidence':'No binary found'}
    if binary:
        try: caps['godot_cli']={'status':'VERIFIED','version':engine_version(binary,root),'binary':binary}
        except Failure as exc: caps['godot_cli']={'status':'LIMITED','evidence':str(exc)}
    try:
        from PIL import Image
        a=Image.new('RGBA',(8,8),(1,2,3,255)); a.save(d/'probe.png')
        with Image.open(d/'probe.png') as image: assert image.getpixel((0,0))==(1,2,3,255)
        (d/'probe.png').unlink(); caps['image_decode']={'status':'VERIFIED','evidence':'Pillow write/read RGBA probe'}
    except (ImportError,OSError,AssertionError) as exc: caps['image_decode']={'status':'UNAVAILABLE','evidence':str(exc)}
    for key in ['editor_ui','native_scene_save','input_simulation','render_capture','visual_semantic_review','target_export']:
        caps[key]={'status':'UNVERIFIED','evidence':'Requires actual task-specific verification'}
    result={'version':VERSION,'timestamp':stamp(),'project':str(root),'capabilities':caps,'display_hint':{k:os.environ.get(k) for k in ('DISPLAY','WAYLAND_DISPLAY')},'note':'Display hint is not proof of rendering. No tools installed.'}
    write_json(d/'doctor.json',result); emit(result); return 0

def hash_file(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

def pillow():
    try: from PIL import Image,ImageDraw,ImageOps; return Image,ImageDraw,ImageOps
    except ImportError: raise Failure('Image operations require Pillow; see requirements.txt and README. No package installed automatically.')

def scan(args,root):
    Image,Draw,Ops=pillow(); start=within(root,args.directory)
    if not start.is_dir(): raise Failure(f'Not a directory: {start}')
    directory=run_dir(root,'assets'); records=[]; thumbs=[]; hashes={}; pages=[]
    import io
    archives=[]
    def sources():
        for path in iterfiles(root,start):
            if path.suffix.lower() in IMAGE_EXT:
                yield res(root,path),path,path.stat().st_size,hash_file(path)
            elif path.suffix.lower()=='.zip':
                archives.append(res(root,path))
                if not args.zip: continue
                with zipfile.ZipFile(path) as z:
                    entries=z.infolist()
                    if len(entries)>5000 or sum(e.file_size for e in entries)>256*1024**2:
                        raise Failure('Archive exceeds scan budget')
                    for e in entries:
                        if e.is_dir() or Path(e.filename).suffix.lower() not in IMAGE_EXT: continue
                        if e.file_size>32*1024**2: raise Failure('Image exceeds ZIP member budget')
                        data=z.read(e)
                        yield res(root,path)+'!/'+e.filename,io.BytesIO(data),len(data),hashlib.sha256(data).hexdigest()
    def flush():
        if not thumbs: return
        page=Image.new('RGB',(960,((len(thumbs)+3)//4)*172),(28,31,38)); draw=Draw.Draw(page)
        for i,(thumb,record_id) in enumerate(thumbs):
            x=(i%4)*240; y=(i//4)*172
            page.paste(thumb,(x+(240-thumb.width)//2,y+(140-thumb.height)//2))
            draw.text((x+8,y+143),record_id,fill='white')
        path=directory/f'contact_{len(pages)+1:03d}.png'; page.save(path); pages.append(path.name); thumbs.clear()
    for path,p,size,digest in sources():
        rid=f'A{len(records)+1:05d}'
        item={'id':rid,'path':path,'sha256':digest,'bytes':size,'semantic_status':'UNREVIEWED','suggested_role':None,'confidence':None,'duplicate_of':hashes.get(digest)}; hashes.setdefault(digest,rid)
        try:
            with Image.open(p) as img:
                if img.width*img.height>24_000_000: raise ValueError('Image exceeds pixel budget')
                rgba=img.convert('RGBA'); alpha=rgba.getchannel('A')
                item.update(width=img.width,height=img.height,format=img.format,has_alpha_channel=('A' in img.getbands() or 'transparency' in img.info),has_transparency=alpha.getextrema()[0]<255,alpha_bbox=alpha.getbbox(),frames=getattr(img,'n_frames',1),decode_status='PASS')
                if item['frames']>1:
                    if img.width*img.height*item['frames']>60_000_000 or item['frames']>2000:
                        raise ValueError('Animation exceeds frame budget')
                    item['duration_ms']=[]
                    for i in range(item['frames']):
                        img.seek(i)
                        img.load()
                        item['duration_ms'].append(img.info.get('duration'))
                rgba.thumbnail((224,138)); tile=Image.new('RGB',rgba.size,(76,82,92)); tile.paste(rgba,mask=rgba.getchannel('A')); thumbs.append((tile,rid))
                if len(thumbs)==24: flush()
        except (OSError,ValueError,Image.DecompressionBombError) as exc: item.update(decode_status='BLOCKED',decode_error=str(exc))
        records.append(item)
    flush(); report={'timestamp':stamp(),'directory':res(root,start),'assets':records,'contact_sheets':pages,'note':'Open contact sheets and inspect individual images; semantic labels not inferred from filenames. Undecodable formats require engine/other viewer.'}
    report.update(archives=archives,zip_enabled=args.zip)
    write_json(directory/'asset_catalog.json',report); emit({'catalog':str(directory/'asset_catalog.json'),'archives':archives,'zip_enabled':args.zip,'images':len(records),'decoded':sum(x['decode_status']=='PASS' for x in records),'contact_sheets':[str(directory/x) for x in pages],'semantic_review':'NOT RUN'}); return 0

def checked_plan(root,plan):
    if not isinstance(plan,dict): raise Failure('Plan must be an object')
    Image,_,_=pillow(); image=within(root,plan['image']); dest=within(root,plan['output'])
    if dest.suffix.lower()!='.tres' or image==dest: raise Failure('Output must be a .tres in project')
    if dest.is_relative_to(outdir(root)): raise Failure('Resource must be outside .ai_godot (ignored by Godot)')
    rows,cols=plan['rows'],plan['cols']
    if type(rows)!=int or type(cols)!=int or not (1<=rows<=256 and 1<=cols<=256 and rows*cols<=4096): raise Failure('Invalid rows/cols')
    with Image.open(image) as img: w,h=img.size
    if w%cols or h%rows: raise Failure('Image dimensions not divisible by grid. Irregular spacing needs explicit analysis; do not guess.')
    if not plan.get('animations'): raise Failure('At least one animation required')
    names=set()
    for anim in plan['animations']:
        name=anim['name']; fps=anim['fps']; frames=anim['frames']
        if not isinstance(name,str) or not name or name in names or '/' in name or ':' in name: raise Failure('Invalid/duplicate animation name')
        names.add(name)
        if type(fps) not in (int,float) or not 0<fps<=240 or type(anim['loop'])!=bool: raise Failure('Invalid FPS/loop')
        if not isinstance(frames,list) or not frames or any(type(i)!=int or not 0<=i<rows*cols for i in frames): raise Failure('Invalid frame index')
    return dict(plan,image=res(root,image),output=res(root,dest),cell_width=w//cols,cell_height=h//rows,source_sha256=hash_file(image))

def sprite_plan(args,root):
    plan={'image':args.image,'output':args.output,'rows':args.rows,'cols':args.cols,'animations':[]}
    for value in args.animation:
        try:
            name,row,fps,loop=value.split(':'); row=int(row)
            if not 0<=row<args.rows or loop not in ('true','false'): raise ValueError()
            plan['animations'].append(dict(name=name,fps=float(fps),loop=loop=='true',frames=list(range(row*args.cols,(row+1)*args.cols))))
        except ValueError: raise Failure('Use --animation NAME:ZERO_BASED_ROW:FPS:true|false')
    plan=checked_plan(root,plan); d=run_dir(root,'sprite_plan'); Image,Draw,_=pillow(); entries=[]
    with Image.open(within(root,plan['image'])) as source:
        img=source.convert('RGBA'); cw,ch=plan['cell_width'],plan['cell_height']; width=min(args.cols,8)*144; height=((args.rows*args.cols+min(args.cols,8)-1)//min(args.cols,8))*162
        if height>20000 or width*height>30_000_000: raise Failure('Grid preview too large; split into smaller batches')
        sheet=Image.new('RGB',(width,height),(27,30,37)); draw=Draw.Draw(sheet)
        for i in range(args.rows*args.cols):
            x=(i%args.cols)*cw; y=(i//args.cols)*ch; frame=img.crop((x,y,x+cw,y+ch)); bbox=frame.getchannel('A').getbbox(); entries.append({'index':i,'region':[x,y,cw,ch],'alpha_bbox':bbox,'fully_transparent':bbox is None,'pixel_hash':hashlib.sha256(frame.tobytes()).hexdigest()}); scale=min(132//cw,132//ch); frame=frame.resize((cw*scale,ch*scale),Image.Resampling.NEAREST) if scale>1 else frame; frame.thumbnail((132,132),Image.Resampling.NEAREST); dx=i%min(args.cols,8)*144; dy=i//min(args.cols,8)*162; sheet.paste(frame,(dx+(144-frame.width)//2,dy+(140-frame.height)//2),frame); draw.text((dx+5,dy+142),str(i),fill='white')
        sheet.save(d/'frames.png')
    plan['review_status']='UNREVIEWED'; write_json(d/'plan.json',plan); write_json(d/'frame_metrics.json',entries)
    emit({'plan':str(d/'plan.json'),'preview':str(d/'frames.png'),'metrics':str(d/'frame_metrics.json'),'note':'Inspect all frames; edit plan order/FPS and set review_status=REVIEWED only after visual inspection. Source not modified.'}); return 0

def sprite_build(args,root):
    plan=checked_plan(root,read_json(within(root,args.plan)))
    original=read_json(within(root,args.plan))
    if original.get('source_sha256')!=plan['source_sha256']: raise Failure('Source changed after plan; replan/review')
    if plan.get('review_status')!='REVIEWED': raise Failure('Review numbered frame preview before setting review_status=REVIEWED')
    dest=within(root,plan['output'])
    if dest.exists() or dest.is_symlink(): raise Failure('Refusing to overwrite resource')
    require_engine(args,root); dest.parent.mkdir(parents=True,exist_ok=True)
    return native(args,root,'sprite_build',plan)

def import_project(args,root):
    binary,_=require_engine(args,root)
    return result_run(root,'import',[binary,'--headless','--path',str(root),'--import'],args.timeout)

def inspect_scene(args,root):
    p=within(root,args.scene)
    if p.suffix.lower() not in ('.tscn','.scn') or not p.is_file(): raise Failure('Scene file not found')
    return native(args,root,'inspect',{'scene':res(root,p)})

def play_test(args,root):
    if not args.test_data_safe: raise Failure('Use an isolated test save/profile and confirm --test-data-safe. Do not run against real saves.')
    spec=read_json(within(root,args.spec)); scene=within(root,spec['scene'])
    if not scene.is_file(): raise Failure('Test scene missing')
    if not isinstance(spec.get('steps'),list) or not spec['steps'] or len(spec['steps'])>200: raise Failure('Scenario requires 1–200 steps')
    if not any(s.get('type')=='assert' for s in spec['steps']): raise Failure('Scenario requires at least one assertion; screenshots alone are not a functional PASS')
    if not args.graphical and any(s.get('type') in ('screenshot','trace') for s in spec['steps']): raise Failure('Screenshot requires --graphical; headless visual test BLOCKED')
    if args.resolution:
        if not args.graphical or not re.fullmatch(r'[1-9]\d{2,3}x[1-9]\d{2,3}',args.resolution) or max(map(int,args.resolution.split('x')))>4096:
            raise Failure('Use --graphical and WIDTHxHEIGHT (100..4096)')
    trace_frames=0
    for s in spec['steps']:
        if s.get('type')!='trace': continue
        if not isinstance(s.get('node'),str) or not re.fullmatch(r'\w+(?:/\w+)*',s['node']) or not isinstance(s.get('name'),str) or not s['name'].isidentifier():
            raise Failure('Invalid trace node/name')
        if type(s.get('frames'))!=int or not 1<=s['frames']<=60:
            raise Failure('Trace requires 1..60 rendered frames')
        trace_frames+=s['frames']
    if trace_frames>120: raise Failure('Trace exceeds 120 frames per scenario')
    return native(args,root,'play_test',{'scene':res(root,scene),'steps':spec['steps'],'graphical':args.graphical},args.graphical)

def scene_build(args,root):
    spec=read_json(within(root,args.spec)); dest=within(root,spec['output'])
    if dest.suffix!='.tscn' or dest.exists() or dest.is_symlink() or dest.is_relative_to(outdir(root)): raise Failure('New .tscn output required, no overwrite')
    if not isinstance(spec.get('root'),dict): raise Failure('Missing root')
    require_engine(args,root); dest.parent.mkdir(parents=True,exist_ok=True)
    return native(args,root,'scene_build',{'output':res(root,dest),'root':spec['root']})

def check(args,root):
    # Deliberately conservative: literal res:// file references in changed/selected text files only.
    items=[]; missing=[]; unsupported=[]
    for value in args.files:
        p=within(root,value)
        if not p.is_file(): missing.append({'source':value,'target':value}); continue
        if p.suffix.lower() not in ('.tscn','.tres','.gd','.godot'): unsupported.append(res(root,p)); continue
        content=p.read_text(encoding='utf-8-sig',errors='replace')
        for m in re.finditer(r'"(res://[^"\r\n]+)"',content):
            target=m.group(1)
            if any(c in target for c in ['{','%','\\']) or target.endswith('/'): continue
            try: exists=within(root,target).exists()
            except Failure: exists=False
            if not exists: missing.append({'source':res(root,p),'line':content.count('\n',0,m.start())+1,'target':target,'classification':'CANDIDATE_REVIEW_REQUIRED'})
        items.append(res(root,p))
    d=run_dir(root,'check'); result={'status':'REVIEW_REQUIRED' if missing or unsupported else 'PASS','scope':items,'missing_candidates':missing,'unsupported':unsupported,'limitations':'Literal reference scan only; can include comments, dynamic paths and generated references. Not syntax, runtime or unused-resource proof.'}; write_json(d/'check.json',result); emit(result); return 0 if result['status']=='PASS' else 1

def smoke(args,root):
    if not args.test_data_safe: raise Failure('Use an isolated test save/profile and confirm --test-data-safe. Do not run against real saves.')
    binary,_=require_engine(args,root)
    if not 1<=args.frames<=10000: raise Failure('Invalid frames')
    cmd=[binary,'--path',str(root),'--headless','--quit-after',str(args.frames)]
    if args.scene:
        p=within(root,args.scene)
        if not p.is_file(): raise Failure('Scene missing')
        cmd+=[res(root,p)]
    return result_run(root,'headless_smoke_only',cmd,args.timeout)

def parse(argv=None):
    p=argparse.ArgumentParser(description=f'Godot AI Harness {VERSION}'); p.add_argument('--project',default='.',help='Project directory'); p.add_argument('--godot',help='Godot 4 executable'); p.add_argument('--timeout',type=int,default=120); sub=p.add_subparsers(dest='command',required=True)
    for name,func in [('doctor',doctor),('import',import_project)]: sub.add_parser(name).set_defaults(func=func)
    s=sub.add_parser('scan'); s.add_argument('--directory',default='assets'); s.add_argument('--zip',action='store_true',help='Read image members in memory without extracting'); s.set_defaults(func=scan)
    s=sub.add_parser('sprite-plan'); s.add_argument('image'); s.add_argument('output'); s.add_argument('--rows',type=int,required=True); s.add_argument('--cols',type=int,required=True); s.add_argument('--animation',action='append',required=True); s.set_defaults(func=sprite_plan)
    s=sub.add_parser('sprite-build'); s.add_argument('plan'); s.set_defaults(func=sprite_build)
    s=sub.add_parser('scene-build'); s.add_argument('spec'); s.set_defaults(func=scene_build)
    s=sub.add_parser('inspect'); s.add_argument('scene'); s.set_defaults(func=inspect_scene)
    s=sub.add_parser('play-test'); s.add_argument('spec'); s.add_argument('--graphical',action='store_true'); s.add_argument('--test-data-safe',action='store_true',help='Confirm a disposable profile/save environment'); s.add_argument('--fixed-fps',action='store_true',help='Run scenario at 60 simulation ticks per second, without real-time sync'); s.set_defaults(func=play_test)
    s.add_argument('--resolution',help='Graphical window size, e.g. 960x540')
    s=sub.add_parser('check'); s.add_argument('files',nargs='+'); s.set_defaults(func=check)
    s=sub.add_parser('smoke'); s.add_argument('--scene'); s.add_argument('--frames',type=int,default=120); s.add_argument('--test-data-safe',action='store_true'); s.set_defaults(func=smoke)
    return p.parse_args(argv)

def main(argv=None):
    try:
        args=parse(argv)
        if not 1<=args.timeout<=3600: raise Failure('Timeout must be 1–3600 seconds')
        return args.func(args,resolve_project(args.project))
    except (Failure,OSError,ValueError,KeyError,TypeError,zipfile.BadZipFile,RuntimeError) as exc:
        emit({'status':'BLOCKED','reason':str(exc)}); return 2

if __name__=='__main__':
    sys.modules.setdefault('harness',sys.modules[__name__])
    if sys.platform=='win32' and '--graphical' in sys.argv:
        import background
        background.isolate()
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())

