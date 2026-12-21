"""Original pixel art for Ember Ferry. Run from project root into a fresh art directory."""
from PIL import Image,ImageDraw
import random,math
from pathlib import Path
rng=random.Random(27)
R=rng.randint
def canvas(w,h):
    global im,d
    im=Image.new("RGBA",(w,h))
    d=ImageDraw.Draw(im)
def save(name):
    with Path('art',name+'.png').open('xb') as out: im.save(out,format='PNG')
def box(x,y,w,h,c):
    d.rectangle((x,y,x+w-1,y+h-1),'#'+c)
def poly(c,*p): d.polygon(p,'#'+c)
def line(c,*p): d.line(p,'#'+c)
def disk(x,y,r,c):d.ellipse((x-r,y-r,x+r,y+r),'#'+c)
def mix(a,b,t):
    return ''.join('%02x'%round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t) for i in (0,2,4))
def ramp(y,h,a,b):
    for i in range(h):box(0,y+i,480,1,mix(a,b,i/h))
canvas(480,270)
ramp(0,80,'423862','ef7871')
ramp(80,68,'ef7871','ffcf82')
for i in range(110):
    x,y=R(0,479),R(0,70)
    box(x,y,1,1,rng.choice(['ffdaa0','ee9a88','bc7492']))
for r in range(90,25,-1):
    for j in range(-r,r+1):
        k=round((r*r-j*j)**.5)
        y=100+j
        if r<89 and y>10:
            c=mix('423862','ef7871',y/80) if y<80 else mix('ef7871','ffcf82',(y-80)/68)
            box(227-k,y,2*k+1,1,mix(c,'ffe28e',max(0,(89-r)/69)**2*.64))
disk(227,100,32,'ffdb86')
disk(227,100,30,'fff4be')
for x,y,w in [(27,57,115),(111,71,83),(242,87,87),(140,103,77),(300,49,153),(387,77,92),(-20,91,120),(253,113,132)]:
    col=mix('a35776','ffbc7b',y/132)
    for j in range(10):
        u=R(0,w-8)
        box(x+u,y-R(1,6),R(7,24),4,col)
    box(x,y,w,3,col)
    box(x-8,y+3,w+28,1,'ffb479')
    box(x+w-24,y+6,40,1,'ffc087')
for x,y,s in [(165,64,4),(176,69,3),(188,61,2),(279,82,3),(287,78,2)]:
    line('603955',(x-s,y-2),(x-1,y-1),(x,y+1),(x+2,y-1),(x+s,y-1))
def pine(x,y,h,c):
    box(x,y-h,1,h,c)
    for i in range(2,9):
        w=max(1,h*i//45)
        t=y-h+h*i//10
        poly(c,(x,t-h//4),(x-w,t+1),(x+w,t))
        for j in range(3):box(x+R(-w,w),t,2,R(1,3),c)
def ridge(points,c,trees):
    poly(c,*points,(480,211),(0,211))
    for (x,y),(u,v) in zip(points,points[1:]):
        k=0
        for i in range(x,u):
            k=max(-3,min(3,k+R(-1,1)))
            j=int(y+(v-y)*(i-x)/(u-x))+k
            box(i,j,1,211-j,c)
            if trees and R(0,4)==0:pine(i,j+4,R(8,trees),c)
ridge([(0,96),(36,93),(76,121),(142,83),(161,96),(170,94),(212,131),(248,122),(294,94),(320,110),(392,69),(480,121)],'c06671',0)
ridge([(0,125),(51,101),(122,138),(174,129),(252,164),(313,124),(382,116),(440,83),(480,95)],'934e68',0)
def temple(x,y,c):
    box(x-1,y-27,2,30,c)
    for j in range(4):
        a=y+j*11
        w=12+j*3
        box(x-w+6,a,2*w-11,15,c)
        poly(c,(x-w-3,a-2),(x-w,a),(x-5,a-5),(x,a-11),(x+5,a-5),(x+w,a),(x+w+3,a-2),(x+w-1,a+3),(x-w+1,a+3))
        for i in range(-w+8,w-7,5):box(x+i,a+5,2,3,'ffad68')
    for i in range(3):disk(x,y-14-i*4,1,c)
temple(87,91,'673e60')
ridge([(0,98),(46,144),(90,130),(126,155),(173,167),(221,183),(275,171),(361,143),(480,117)],'663d60',19)
ridge([(0,116),(70,163),(106,167),(172,189),(248,197),(315,176),(398,160),(480,121)],'473254',29)
ridge([(0,148),(64,192),(153,201),(246,207),(335,192),(480,162)],'2e284d',34)
ramp(204,66,'d77979','32284e')
for i in range(650):
    x,y=R(0,479),R(205,269)
    u=(y-204)/66
    c=mix('ffb077','63506c',u) if R(0,1) else mix('97546c','30254d',u)
    if abs(x-224)<R(5,36):c=mix('fff0a5','da655c',u)
    box(x,y,R(1,16),1,c)
# Overhanging boughs
for mirror in (False,True):
    def X(x):return 479-x if mirror else x
    for i in range(8):
        line('241e3e',(X(0),130+i),(X(17),75+i),(X(67),36+i),(X(115),13+i))
    for j in range(65):
        x=R(0,155)
        y=int(64-x*.43)+R(-45,13)
        for k in range(8):
            a,b=X(x+R(-12,12)),y+R(-8,8)
            box(a,b,R(3,14),R(2,7),rng.choice(['662d50','8e3953','ae4250','c54b50']))
    for j in range(175):
        x=R(0,152)
        box(X(x),int(46-x*.34)+R(-51,8),R(5,17),R(3,12),rng.choice(['251f3e','352140','49213f']))
    for x,h in [(17,103),(48,77),(112,41)]:
        x=X(x)
        box(x,0,1,h,'311e38')
        disk(x,h,6,'882d38')
        box(x-4,h-6,9,13,'ff6c36')
        box(x-2,h-5,5,11,'ffb940')
        box(x-1,h-4,3,8,'fffbae')
        for a in [-7,6]:box(x-4,h+a,9,2,'361f37')
        box(x,h+8,1,5,'ec5137')
        box(x-1,h+13,3,5,'ff8634')
save('valley')
for w in [120,83,72,98]:
    canvas(w,80)
    for i in range(0,w,8):
        h=R(24,56)
        if w>=98:h=80
        box(i,12,8,h,'1c1c38')
        box(i,17,2,h-8,'2e2545')
        box(i+3,17,4,h-12,'29213c')
    for y in [14,23]:
        for i in range(0,w,15):
            x=i-(6 if y==23 else 0)
            box(x,y,14,8,rng.choice(['382b46','4a3248','372942']))
            box(x,y,14,1,'634056')
            box(x+2,y+4,5,1,'302641')
    for i in range(0,w,6):
        if R(0,2)==0:
            for j in range(R(10,35)):
                a=i+int(math.sin(j*.3)*2)
                box(a,19+j,1,2,'44243e')
                if j%3==0:box(a+R(-2,0),19+j,3,2,rng.choice(['8c3847','d75135','ef753a']))
    box(0,10,w,6,'752e42')
    for i in range(w):
        box(i,10,1,R(2,6),rng.choice(['d45036','a53632','ed6936']))
        box(i,10,1,R(1,2),'ffbf55')
        if R(0,2)==0:line('ef753a',(i,10),(i+R(-3,3),R(5,9)))
        if R(0,11)==0:box(i,5,2,2,'ffdc66')
    save('bank'+str(w))
canvas(64,80)
for x in [14,44]:
    box(x,16,7,64,'401d33')
    box(x+1,16,4,60,'ba3830')
    box(x+1,18,1,53,'fa743b')
    box(x-2,70,11,10,'271d34')
    box(x-2,69,11,2,'e18a4c')
box(6,26,52,5,'6c2633')
box(6,26,52,2,'dc4930')
box(27,14,10,16,'ffae50')
box(28,15,8,14,'47213a')
poly('b9362b',(3,8),(32,13),(60,8),(57,16),(32,19),(7,16))
poly('281d32',(0,2),(13,6),(32,7),(50,6),(63,2),(60,10),(32,13),(3,10))
line('ffae50',(0,2),(13,6),(32,7),(50,6),(63,2))
for i in range(23):
    y=33+int(6*math.sin(i/22*math.pi))
    box(21+i,y,1,2,'f8bf75')
    if i%5==1:box(21+i,y+2,2,5,'fff2bd')
save('gate')
canvas(24,24)
for r in range(11,3,-1):disk(12,12,r,'ffa320'+format(11*(12-r),'02x'))
poly('a83625',(12,2),(19,12),(12,22),(5,12))
poly('ffad24',(12,2),(18,12),(12,20),(6,12))
poly('fff9ad',(12,4),(16,12),(12,18),(8,12))
poly('ff781a',(12,9),(14,12),(12,15),(10,12))
save('spark')
canvas(48,48)
for r in range(23,2,-1):disk(24,24,r,'ffdc64'+format((24-r)*8,'02x'))
save('glow')
