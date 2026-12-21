"""Draw original paper fox animation cells on a transparent, fixed-foot grid."""
from PIL import Image, ImageDraw
from pathlib import Path
atlas=Image.new('RGBA',(32*6,32*4))
ink='29182f'
white='fff5cb'
for row in range(4):
    for i in range(6):
        f=Image.new('RGBA',(32,32))
        d=ImageDraw.Draw(f)
        def box(x,y,w,h,c): d.rectangle((x,y,x+w-1,y+h-1),'#'+c)
        def p(c,*xy): d.polygon(xy,'#'+c)
        def line(c,*xy):d.line(xy,'#'+c)
        bob=[0,0,-1,-1,-1,0][i] if row==0 else [0,-1,0,0,-1,0][i]
        t=([0,-1,-2,-1,0,1][i] if row<2 else (3 if row==2 else -4))+bob
        # Brush tail and cream tip
        p(ink,15,25,10,28,5,26+t,2,22+t,1,16+t,7,19+t,10,19+t,16,23)
        p('ef5024',14,25,9,26,5,24+t,3,19+t,10,20+t,14,23)
        p(white,2,17+t,7,20+t,6,21+t,8,24+t,4,23+t)
        line('ffb039',8,20+t,12,22+t,14,24)
        stride=[-4,-2,1,4,2,-1][i] if row==1 else (2 if row==2 else -1 if row==3 else 0)
        for j in (-1,1):
            x=17+j*(3+stride)
            y=30-(3 if row>=2 and j==-1 else 1 if row>=2 or (row==1 and (i+3*j//2)%6<2) else 0)
            p(ink,15+j*2,23,19+j*2,23,x+1,y,x-2,y)
            box(x-2,y-1,5,2,ink)
            box(x,y-1,2,1,'c94d2b')
        b=bob
        p(ink,14,17+b,21,17+b,24,26+b,10,26+b)
        p('247a88',15,19+b,20,19+b,22,25+b,12,25+b)
        p('67e4ce',19,20+b,21,20+b,22,24+b,19,24+b)
        box(16,22+b,3,2,'134257')
        box(17,22+b,2,2,'ffbb38')
        n=[0,-2,-1,1,2,1][i]+b
        p('931c39',16,18+b,10,16+n,2,15+n,5,13+n,2,12+n,10,12+n,16,16+b)
        line('ff6532',3,12+n,9,12+n,15,16+b)
        box(13,17+b,11,4,'a3233a')
        box(13,18+b,11,2,'ff4925')
        box(21,19+b,2,1,'ffb445')
        head=['#...........#..','##.........##..','#W#.......#W#..','#WR##WWW##RW#..','#WRRWWWWWRRW#..','#WWWWWRWWWWW#..','#WWWWWRWWWWW#..','#WROWWWWWORW#..','#WW#WWWWW#WW#..','#WR#WWWWW#RW#..','#WRWWWWWWWRW##.','.#WWWWWWWWWWW##','..#WWWWWWWW###.','...#########...']
        for y,s in enumerate(head):
            for x,ch in enumerate(s):
                if ch!='.':box(12+x,5+y+b,1,1,{'#':ink,'W':white,'R':'ef402a','O':'ff942c'}[ch])
        if row==0 and i==5:
            for x in (15,21):
                box(x,13+b,1,1,white)
                box(x,14+b,2,1,ink)
        atlas.paste(f,(32*i,32*row))
with Path('art/fox.png').open('xb') as out:atlas.save(out,format='PNG')
