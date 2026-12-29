"""Individual street events observed from the carriageway. All are synthetic exterior details."""
from math import sin, cos, pi
import numpy as np
from PIL import Image, ImageDraw
from .signs import typeset
from .mesh import rigid,matz, matx, maty, norm, rect, G, tint
from .blocks import LOTS

BRASS='d9aa63'
RED='a11817'
DARK='392d24'

def lantern(g,x,y,z,r,variant):
    # Tilt the centre of the sphere away from vertical by the small weight of the cord.
    # z is the top point of the wire eye. c is the centroid of the pleated paper.
    drop=.39 + (.035 if variant%2==1 else 0.0)
    c=np.array([x+.014*sin(variant),y+.003,z-drop])
    g.tube((x,y,z),c,.005,'Rubber',DARK,8)
    g.pipe([(x-.022,y,z-.012),(x-.026,y,z+.047),(x+.033,y,z+.044),(x+.035,y,z-.006)],.006,'Steel','6d6861',6)
    a=np.linspace(0,2*pi,49)
    def ring(h,amp):
        # a dozen meridians under real horizontal bamboo strips
        d=r*amp*(.99-.013*np.cos(12*a))
        return c+np.stack([np.cos(a)*d,np.sin(a)*d,np.full_like(a,h)],1)
    v=np.linspace(-1.118,1.118,63)
    q=[ring(r*.91*sin(t),cos(t)*(.988 if i%2 else 1.012))for i,t in enumerate(v)]
    g.sheet(q,'Lamplit','c2301e' if variant%3 else 'b91e17')
    for j in range(0,48,4):
        g.pipe(np.array(q)[::3,j],.0017,'Cloth','901508',4)
    for m in (1,-1):
        p=c+[0,0,m*.836*r]
        g.tube(p,p+[0,0,m*.046],r*.428,'Enamel','511d16',24,True)
        for k in (0,.011,.042):
            g.tube(p+[0,0,m*k],p+[0,0,m*(k+.004)],r*.434,'Enamel',BRASS,24)
        for k in (.65,.722,.74):
            g.pipe(ring(m*r*k,np.sqrt(1-(k/.914)**2)*1.009),.002,'Cloth',BRASS,5)
    tassel=c-[0,0,.83*r+.047]
    g.tube(tassel,tassel-[0,0,.059],.008,'Cloth','6f170c',8)
    g.tube(tassel-[0,0,.043],tassel-[0,0,.061],.02,'Enamel',BRASS,10)
    for j in range(12):
        a=2*pi*j/12
        g.tube(tassel+[.011*sin(a),.011*cos(a),-.062],tassel+[.026*sin(a)+.018,.025*cos(a),-.168-.006*sin(3*a)],.0045,'Cloth','ba2a16' if j%4 else 'dda350',5)

def banquet(b):
    g=G(b.bend)
    rng=np.random.default_rng(734)
    a=b.xl+2.614
    d=b.radius-.035
    pitch=(d-a)/round((d-a)/.43)
    # Fold-down canopy following a curved wraparound shopfront
    path_a=np.linspace(a,d,round((d-a)/.079)+1)
    def trace(y,z,r,c,mat):
        g.pipe(np.c_[path_a,path_a*0+y,path_a*0+z],r,mat,c,8,True)
    trace(-1.021,3.221,.048,'6a6356','Alloy')
    trace(-1.703,2.923,.029,'63533f','Steel')
    trace(-.792,3.121,.017,'493124','Iron')
    gap=(d-a)/round((d-a)/1.522)
    for i,x in enumerate(np.arange(a,d-.05,gap)):
        for y in (-1.003,-.756):
            g.box((x,y,3.188),(.07,.061,.097),'Iron','625a48',.012)
        g.tube((x,-.247,2.475),(x,-1.71,2.946),.018,'Steel','8c8171',9)
        g.tube((x,-.249,2.124),(x,-.248,3.024),.018,'Steel','736456',9,True)
        g.tube((x,-.253,2.441),(x,-.573,2.922),.014,'Iron','77635a')
        g.tube((x,-.539,3.21),(x,-1.72,2.939),.023,'Steel','716555')
        for h in (2.417,2.846):
            g.box((x,-.204,h),(.099,.128,.122),'Powder','83675b',.011)
        s=x+gap*.524
        if s<d:
            lantern(g,s,-.792,3.118,rng.uniform(.175,.201),i)
    for j in range(round((d-a)/pitch)):
        u0=a+j*pitch
        u=np.linspace(u0,u0+pitch,9)
        v=np.linspace(0,1,7)
        xx,vv=np.meshgrid(u,v)
        y=-.54-1.178*vv
        arch=np.sin(pi*(xx-u0)/pitch)
        z=3.338-.373*vv-.027*arch-.046*np.sin(vv*pi)
        col=tint('9f1c18',rng.uniform(.912,1.06))
        g.sheet(np.stack([xx,y,z],2)[::-1],'Canvas',col)
        trim=np.sin((u-u0)/pitch*pi)
        hem=2.791-.093*trim
        v=z[-1]
        f=np.stack([np.c_[u,-1.718-.007*trim,r]for r in (hem,v)])
        g.sheet(f,'Canvas',col)
        for h in (hem+.017,hem+.034):
            g.pipe(np.c_[u,u*0-1.733,h],.004,'Cloth','dba358',6)
        g.pipe(np.c_[u+0.,u*0-1.723,v+.004],.0036,'Cloth','7f1316',6)
        g.pipe(np.stack((xx[:,0],y[:,0],z[:,0]),1),.004,'Cloth','7e2313',5)
    for i,x in enumerate((b.radius-2.311,b.xl+3.72,b.xl+8.684)):
        # individual menus clipped behind glazing mullions and piles of tin tea boxes
        im=Image.new('RGB',(396,595),'#eee1c2')
        dr=ImageDraw.Draw(im)
        for j in (8,15):dr.rectangle((j,j,395-j,594-j),outline='#a8361c',width=3)
        typeset(im,(29,46,339,88),'錦華酒樓','9d1d15','kai')
        typeset(im,(31,146,334,22),'KAM WAH RESTAURANT','83342b','en')
        dr.line([41,191,355,191],fill='#9a3724',width=3)
        for j,line in enumerate(('鮮蝦餃皇','叉燒包','鮮竹牛肉','瑤柱燒賣','陳皮排骨')):
            typeset(im,(47,219+65*j,172,39),line,'442415','ming')
            typeset(im,(241,221+65*j,104,34),'$'+str([38,26,28,35,32][j]),'96251b','cond')
        for k in (-1,1):
            g.tube((x+.148*k,-.211,2.047),(x+.148*k,-.202,2.634),.006,'Steel','555048',6)
            g.box((x+.148*k,-.223,2.047),(.052,.038,.034),'Chrome','b1a388',.004)
        g.box((x,-.214,1.743),(.419,.032,.621),'TimberHK','703327',.008)
        g.picture(rect((x,-.232,1.746),.392,.59),im,'Poster')
        for k in [-1,1]:
            g.tube((x+.19*k,-.114,1.927),(x+.19*k,-.219,1.927),.009,'Chrome','8e8781')
    return g

def repairs(b):
    """Hotel cornice maintenance bay. Suspended; no verticals planted across the pavement."""
    rng=np.random.default_rng(78215)
    g=G(rigid(b.origin+[0,0,1.163],b.rotation))
    poles=('a78952','957240','776342','b29063','c5a473','8d7747','d0b787')
    def pole(p,q,r=.032,c=None):
        p,q=np.array(p),np.array(q)
        if not c:c=rng.choice(poles)
        d=q-p
        length=np.linalg.norm(d)
        u=d/length
        g.tube(p,q,(r,r*.918),'TimberHK',c,9,True)
        for m in np.arange(.132,length-.1,rng.uniform(.348,.468)):
            g.tube(p+u*m,p+u*(m+.012),(r*1.11,r*1.057),'TimberHK',tint(c,.767),8)
        if length>5.6:
            g.tube(q,q+u*.003,r*.64,'TimberHK','493921',8,True)
    def tie(x,y,z,extra=True):
        for k in [-1,1]:
            g.tube((x-.054,y-.07,z-k*.059),(x+.057,y-.068,z+k*.057),.011,'Vinyl','2d2926',6,True)
            g.tube((x-.054,y-.069,z-k*.059),(x-.041,y+.045,z-k*.05),.009,'Vinyl','221c1b',6)
        if extra:
            g.tube((x-.044,y-.035,z+.007),(x+rng.uniform(-.156,-.073),y-.11,z-rng.uniform(.042,.213)),.006,'Vinyl','2c2421',4)
    xa,xb=9.862,17.801
    top=24.181
    poles_x=np.linspace(xa,xb,7)+rng.uniform(-.025,.035,7)
    courses=np.arange(5.051,top,.835)
    # Spandrel clips, anchor plates, cantilevered ledgers and folded flashing.
    for i,x in enumerate(poles_x):
        for h in (4.119,4.934,8.12,14.33,20.648):
            g.box((x,-.056,h),(.243,.25,.197),'Iron','5c5950',.007)
            for d in [-1,1]:g.tube((x+d*.084,-.18,h),(x+d*.084,-.21,h),.019,'Steel','796d5c',6,True)
            if h>5:
                pole((x,-.139,h),(x,-1.843,h+.029))
        for p,q in [
            ((x,-.136,4.117),(x,-1.953,4.931)),
            ((x,-.139,4.937),(x,-1.996,4.937))]:
            g.tube(p,q,.049,'Iron','59534a',6,True)
        pole((x,-.423,4.948),(x,-2.274,6.191),.043)
        pole((x,-1.636,4.91),(x,-2.25,6.193))
        for y in (-.718,-1.616):
            u=x+rng.uniform(-.054,.055)
            for h in (4.921,11.361,17.789):
                v=y+rng.uniform(-.024,.018)
                pole((u,v,h),(u+rng.uniform(-.064,.035),v+rng.uniform(-.037,.027),h+rng.uniform(6.589,7.439)),.041)
                tie(u,v,h+.115)
        for j,h in enumerate(courses):
            if j%2==0:
                pole((x,-.527,h-.028),(x,-1.916+rng.uniform(-.097,.067),h+.04))
            tie(x,-1.655,h,j%2)
    for j,h in enumerate(courses):
        ho=h+rng.uniform(-.02,.018)
        for y in (-1.696,-.657):
            if y>-.71 and j%2:continue
            pole((xa-rng.uniform(.08,.342),y,h),(xb+rng.uniform(.078,.489),y,ho))
        if j%2==0:
            for k in range(4):
                g.box(((xa+xb)/2,-.812-.226*k,h+.064),(xb-xa+.159,.209,.041),'TimberHK',rng.choice(poles),.003)
            if j%4==0:g.box(((xa+xb)/2,-1.657,h+.146),(xb-xa+.131,.029,.157),'TimberHK','9a764d')
    for j in range(3):
        for i in range(0,len(poles_x)-2,2):
            for k in (-1,1):
                u=poles_x[i+(1-k)]
                v=poles_x[i+(1+k)]
                pole((u,-1.722,5.015+j*6.448),(v,-1.733,11.779+j*6.448),.035)
    # Dust fan, sheeted debris net and hem. Panel edges are tied to the pole locations.
    pole((xa-.213,-2.249,6.197),(xb+.325,-2.247,6.19))
    g.box(((xa+xb)/2,-1.33,5.003),(xb-xa+.216,1.35,.041),'TimberHK','826440')
    for j in range(13):
        u=xa+(j+.5)*(xb-xa)/13
        g.box((u,-1.943,5.553),((xb-xa)/13+.012,.024,1.423),'Powder',rng.choice(('345e58','467674','335e5d')),.008,R=matx(26))
        g.box((u,-2.235,6.165),((xb-xa)/13,.032,.081),'Powder','d3c7a4' if j%2 else 'a7281a')
    for i,(l,r) in enumerate(zip(poles_x,poles_x[1:])):
        a=np.linspace(0,1,21)
        v=np.linspace(0,1,27)
        u,w=np.meshgrid(a,v)
        t=rng.uniform(0,2*pi)
        c=rng.choice(['437674','518e85','4e7f73','38827d','54867c'])
        for j in range(6):
            z0=5.21+j*3.107
            dz=np.sin(pi*u)
            x=l-.024+u*(r-l+.055)+.022*np.sin(12*w+t)*dz
            z=z0+3.157*w-.119*dz*np.power(np.cos(pi*w),4)-.039*np.sin(4.*u+w)*dz
            y=-1.823-.064*np.sin(x*14+np.sin(z*3.6)+t)*dz-.114*np.sin(3.142*w)*dz-.025*np.cos(37*x+z*.5+t)*dz
            if j==5:
                z+=.496*w+.126*dz*w
            verts=np.stack([x,y,z],2)
            g.sheet(verts,'MeshScreen',tint(c,rng.uniform(.949,1.11)))
            g.pipe(verts[:,0],.012,'Cloth','28574b',6)
            g.pipe(verts[-1],.008,'Cloth','396055',5)
            g.pipe(verts[:,10],.006,'Cloth','467267',4)
            for k in (0,8,17,26):
                v0=verts[k,0]
                g.tube(v0,v0+[0,.21,.033],.006,'Vinyl','24281f',5,True)
    for xx in (poles_x[0],poles_x[-1]):
        for z in courses[:-1:2]:
            pole((xx,-1.717,z),(xx,-.689,z+1.65))
        g.front(xx,-1.91,6.029,.078,.747,'Alloy','575e57')
        x=np.full((26,9),xx)+.022*rng.normal(size=(26,9))
        y,z=np.meshgrid(np.linspace(-1.791,-.571,9),np.linspace(5.184,24.23,26))
        g.sheet(np.stack([x,y,z],2),'MeshScreen','497b74')
    # The out-of-plane fabric sign is tied through corner eyelets.
    x=(xa+xb)/2
    for j,(u,h,w,name,sub) in enumerate([(x+.15,7.143,4.37,'外牆維修工程','FAÇADE REPAIRS IN PROGRESS'),(x-2.99,8.293,1.213,'注意安全','SAFETY FIRST')]):
        image=Image.new("RGB",(1536 if j==0 else 540,330),'#e6debc' if j==0 else '#dfae46')
        width=image.width
        d=ImageDraw.Draw(image)
        d.rectangle([8,8,width-8,321],outline='#8c2618' if j==0 else '#2e3528',width=9)
        typeset(image,(50,42,width-100,170),name,'91271b' if not j else '303238','sans')
        typeset(image,(70,242,width-140,40),sub,'282e33','en')
        r=.846 if not j else .619
        g.picture(rect((u,-2.237,h),w,r),image,'Poster')
        for k in (-1,1):
            pole((u-k*w*.52,-2.21,h-r*.54),(u-k*w*.52,-2.21,h+r*.54),.021)
            for t in (-1,1):
                g.tube((u-k*w*.52,-2.208,h+t*r*.49),(u-k*w*.52,-1.66,h+t*r*.65),.018,'Steel','555952',7)
                tie(u-k*w*.52,-2.168,h+t*r*.45,False)
    return g

def build():
    yield "buildings","blocks/banquet_23",banquet(LOTS[23])
    yield "buildings","blocks/cornice_32",repairs(LOTS[32])

