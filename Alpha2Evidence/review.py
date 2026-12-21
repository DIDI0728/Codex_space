from PIL import Image,ImageSequence,ImageDraw
import io,json,zipfile,pathlib
d=pathlib.Path('.ai_godot/runs/1797840984757039400_assets')
r=json.loads((d/'asset_catalog.json').read_text())['assets']
z=zipfile.ZipFile('Resource/FreeKnight_v1.zip')
def frames(a):
    im=Image.open(io.BytesIO(z.read(a['path'].split('!/')[-1])))
    if im.format=='GIF': return [f.convert("RGBA") for f in ImageSequence.Iterator(im)]
    if im.height!=80: return [im.convert('RGBA')]
    return [im.crop((x,0,x+120,80)).convert('RGBA') for x in range(0,im.width,120)]
for i in range(0,240,30):
    page=Image.new('RGB',(820,30*55),'#727d92')
    for j,a in enumerate(r[i:i+30]):
        ff=frames(a)
        ImageDraw.Draw(page).text((2,j*55+19),a['id'],'white')
        for k,f in enumerate(ff):
            x,y,w,h=f.getbbox()
            piece=f.crop((x,y,w,h))
            piece.thumbnail((85,54),Image.Resampling.NEAREST)
            page.paste(piece,(55+k*63+(63-piece.width)//2,j*55+54-piece.height),piece)
        a.update(order=list(range(len(ff))),bounds=[f.getbbox() for f in ff],evidence=f'review{i}.png')
    page.save(d/f'review{i}.png')
for a in r[240:]:
    ff=frames(a)
    page=Image.new('RGB',(ff[0].width*2,ff[0].height*((len(ff)+1)//2)),'#687589')
    for k,f in enumerate(ff):page.paste(f,(k%2*f.width,k//2*f.height),f)
    page.save(d/(a['id']+'.png'))
    a.update(evidence=a['id']+'.png')
(d/'visual.json').write_text(json.dumps(r))
