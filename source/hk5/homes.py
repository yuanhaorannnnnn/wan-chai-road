"""灣仔道 / inhabited elevations. Metres in the unrolled façade, y toward the rooms.
Secondary construction follows the individual bay and existing opening lines.
"""
from collections import Counter
from math import sin,cos,pi
import numpy as np
from PIL import Image, ImageDraw
from .mesh import rect, tint, mix, matx
from .signs import typeset
from .base import write,STUDY

METAL=['78948b','7f9390','988769','88969c','d2caba','66645b','d7d2c7']
SHADE=['d9d3be','a3b6b6','86a194','a59783','42685c','53667b','a8573c','e0d4ba']
LINEN=['e9e4d7','dbe0e3','dbe0dc','bad4dc','f2eee3','597b99','c5b08b','6f879d','38475c','854848','4d544f','d5846d','648783']
TRADES=[
('梁氏牙科','LEUNG DENTAL','286458'), ('明德琴室','PIANO STUDIO','843724'), ('江記錶行','KONG WATCH CO.','36405d'),
('山城推拿','SHAN SHING','355570'),('永安製衣','WING ON TAILOR','723525'),('榮興印刷','WING HING PRINT','753331'),
('東方理髮','BARBER SHOP','334776'),('明月茶座','MOON TEA HOUSE','566448'),('南華中醫','NAM WAH CLINIC','962e2b'),
('海城洋服','HOI SHING','744530'),('合記水電','HOP KEE ELECTRIC','1c525c'),('永昌工程','WING CHEONG','893a34'),
('德信會計','TAK SHUN','234555'),('天星畫室','ART STUDIO','794533'),('麗都髮型','LAI TO SALON','663747'),
('光華書社','KWONG WAH BOOKS','395039'),('長青藥行','CHEUNG CHING','9b2c23')]
stats={}
def save():
    write(STUDY/'upper-floors.json',stats)

def flags(x,y,z,w,g,rng):
    """Windless cotton over a rod. Two curved sides, return around bar, stitched hem."""
    count=int(rng.integers(2,5))
    pad=min(w/count,.55)
    for j in range(count):
        u=x+(j-.5*(count-1))*pad+rng.uniform(-.018,.018)
        size=pad*rng.uniform(.72,.95)
        drop=rng.uniform(.35,.83)
        tone=rng.choice(LINEN)
        offset=rng.uniform(-.025,.025)
        q=np.linspace(-.5,.5,13)
        for a in [-1,1]:
            strips=[]
            for v in (0,.06,.35,.73,.955,1):
                pleat=.021*np.cos(q*16+u+.8*v)+.011*np.sin(22*q-2*v)
                strips.append(np.c_[u+q*size*(1+.09*v)+v*offset,
                 y+a*(.023+v*.044)+pleat*v,z-.007-v*drop*(.89 if a==1 else 1)+.018*np.sin(8*q+v)*v])
            g.sheet(strips,'Cloth',tone)
            if a==-1:
                g.sheet([strips[4]-[0,.001,0],strips[5]-[0,.001,0]],'Cloth',tint(tone,.81))
                if rng.random()<.41:
                    g.sheet([strips[1]-[0,.002,0],.85*strips[1]+.15*strips[2]-[0,.002,0]],'Cloth','ede1c7')
        g.box((u,y,z),(size,.049,.027),'Cloth',tone,.009)
        for s in [-1,1]:
            g.box((u+s*size*.34,y-.021,z+.017),(.027,.041,.072),'PVC',rng.choice(['abc8c3','c8876a','cab965','dedbd1']),.005)

def sill_green(g,x,y,z,w,rng):
    for j in range(int(rng.integers(2,4))):
        a=x-w*.35+j*min(.32,w*.31)
        r=rng.uniform(.072,.135)
        terra=rng.choice(['b8683f','bf9170','b8b49a','a34932','68776e'])
        g.tube((a,y,z),(a,y,z+1.63*r),(r*.67,r),'Stone',terra,11,True)
        g.tube((a,y,z+1.40*r),(a,y,z+1.68*r),1.07*r,'Stone',tint(terra,1.08),11,True)
        g.tube((a,y,z+1.68*r),(a,y,z+1.70*r),r*.94,'Grime','352e1e',10,True)
        for n in range(13):
            theta=n*2.399+j
            m=np.array([cos(theta),sin(theta),0])
            off=np.array([m[1],-m[0],0])*r*rng.uniform(.11,.35)
            p=np.array([a,y,z+r*1.69])+m*.29*r
            high=r*rng.uniform(.71,3.92)
            mid=p+m*r*.54+[0,0,high*.71]
            tip=p+m*r*rng.uniform(.84,1.84)+[0,0,high]
            c=rng.choice(['6d803d','8b9546','365939','375432','465d26','5f7738'])
            g.quad([p,mid+off,tip,mid-off],'Leaf',c)

def window_trade(g,x,y,z,w,h,idx):
    text,en,color=TRADES[idx%len(TRADES)]
    canvas=Image.new('RGB',(720,226),'#ede3c7')
    d=ImageDraw.Draw(canvas)
    d.rectangle((6,5,713,220),outline='#'+color,width=3)
    d.rectangle((8,166,711,218),fill='#'+color)
    typeset(canvas,(26,12,664,140),text,color,'ming' if idx%2 else 'kai')
    typeset(canvas,(94,174,529,36),en,'f2e9d3','en')
    g.picture(rect((x,y,z),w,h),canvas,'Poster')

def shadehood(g,x,y,z,w,colour,roll):
    # thin corrugated hood, front lip, wall flashing, cantilevered angles and tie rods
    slope=.28
    d=.53 if roll else .385
    g.box((x,y-.032,z+.055),(w,.056,.14),'Alloy',tint(colour,.76),.008)
    xx=np.linspace(-w/2,w/2,int(4*w/.093)+1)
    corr=.009*np.cos((xx+w/2)*2*pi/.092)
    g.sheet([np.c_[xx+x, np.full_like(xx,y-q), z-slope*q+corr]for q in (0,d/2,d)],'Powder',colour)
    g.box((x,y-d,z-d*slope-.028),(w+.012,.025,.071),'Alloy',tint(colour,.85),.006)
    for sign in (-1,1):
        a=x+sign*(w/2-.105)
        g.tube((a,y+.07,z-.365),(a,y-d+.038,z-.166),.018,'Iron','695847',6)
        g.box((a,y-.5*d,z-.5*slope*d-.031),(.036,d*1.053,.046),'Iron','656059',R=matx(15.64))
    if roll:
        g.tube((x-w*.5,y-d,z-.19),(x+w*.5,y-d,z-.19),.052,'Cloth',colour,12,True)

def sunblind(g,x,y,z,w,h,shade,rng):
    t=np.linspace(-.5,.5,29)
    a=rng.uniform(-.063,.063)
    grids=[]
    for v in np.linspace(0,1,7):
        grids.append(np.c_[x+w*t, y-(.035*v+.032*np.sin(pi*v))+.012*np.sin(t*55+v)*v,z-v*h+a*v*t-.032*np.cos(t*5.84)*v])
    g.sheet(grids,'Canvas',shade)
    for j in [0,5]:
        q=grids[j].copy()
        g.sheet([q-[0,.002,0], q-[0,.002,.032]],'Canvas',tint(shade,.7))
    for sign in (-1,1):
        u=x+w*.48*sign
        g.tube((u,y,z+.09),(u,y-.035,z-h-.24),.004,'Cloth','bba068',4)
    g.tube(grids[-1][0],grids[-1][-1],.014,'Alloy','baa473',6,True)

def bay(g,b,level,index,u,x,sill,head,w,curve,side):
    """Use a dedicated stream so unrelated buildings and original shop poses stay fixed."""
    stats.setdefault(b.id,Counter())
    cnt=stats[b.id]
    rng=np.random.default_rng([b.seed,level,index,u,1123])
    if curve or level>=10 or w<.49:return
    old=b.style in ('liner','grid','shops','arc','market','court')
    h=head-sill
    if not old:
        if b.style in ('glass','hotel','bank') and rng.random()<.19:
            # anodised sun fin, alternating blind and clerestory behind the projecting mullions
            ht=h*rng.uniform(.25,.92)
            col=rng.choice(['858a87','878c90','b6ae91','9fa69f','c4bdb1','b6b5ae'])
            for j in np.arange(0,ht,.105):
                g.box((x,.119,head-.042-j),(w*.957,.061,.071),'Roller',tint(col,rng.uniform(.85,1)),R=matx(26))
            cnt['venetian']+=1
        return
    is_court=b.style=='court' and not side and level%3!=2 and level<7
    r=rng.random()
    metal=rng.choice(METAL)
    if (level<2 and w>1.28 and r<.14 and b.id not in (0,3,36)):
        window_trade(g,x,-.023,sill+.51*h,min(2.36,w*.92),min(.65,w*.255),b.id+level*3+index)
        cnt['painted_glass_sign']+=1
    if is_court:
        if r<.5:
            sill_green(g,x,-.47,sill-.588,min(w,1.04),rng)
            cnt['potted']+=1
        return
    if r<.42 and level<7:
        shadehood(g,x,-.161,head-.057,w+.072,metal,r<.2)
        cnt['rain_hood']+=1
        if .16<r<.31:
            sunblind(g,x,-.593,head-.228,w*.951,h*rng.uniform(.32,.78),rng.choice(SHADE),rng)
            cnt['canvas']+=1
            return
    if w<1.25 or level>6:return
    purpose=rng.random()
    if purpose>.51:return
    # Retrofitted drying frames and planter shelves, tied to the two masonry returns.
    rack=purpose<.265
    ledge=sill+.078
    y=-.858 if rack else -.678
    width=w*.976
    bars=[-.31,-.56,y] if rack else [y]
    for sign in [-1,1]:
        u=x+sign*width/2
        g.box((u,-.072,ledge+.224),(.048,.448,.748),'Iron',tint(metal,.79))
        g.box((u,-.013,ledge-.131),(.126,.368,.094),"Steel","685c4f")
        g.box((u,(y+.04)*.5,ledge),(.038,.04-y,.05),'Iron',metal)
        g.tube((u,-.182,ledge+.542),(u,y+.01,ledge),.015,'Iron',metal,6)
    for v in bars:
        g.tube((x-width*.524,v,ledge+.047),(x+width*.524,v,ledge+.047),.021,'Steel',metal,8,True)
    if rack:
        cnt['drying_rack']+=1
        if rng.random()<.68:
            flags(x,y,ledge+.05,min(1.81,width*.905),g,rng)
            cnt['linen']+=1
    else:
        g.box((x,-.454,ledge+.031),(width,.466,.037),'Iron','777c78')
        for z0 in [.136,.261]:
            g.tube((x-width/2,y,ledge+z0),(x+width/2,y,ledge+z0),.011,'Alloy',metal,5)
        for t in np.arange(-width*.49,width*.49,.193):
            g.box((x+t,y,ledge+.161),(.012,.018,.263),'Iron',metal)
        sill_green(g,x,-.481,ledge+.05,min(width*.962,1.28),rng)
        cnt['potted']+=1


def flats(g,b,z,level):
    """External repairs, overflow pipe and interruptions to the vertical cadence."""
    rng=np.random.default_rng([5607,b.id,level])
    cnt=stats.setdefault(b.id,Counter())
    old=b.style in ('liner','shops','market','court','arc','grid')
    if not old:
        if b.style in ('rib','hotel') and (level in (0,3,7,13,18) or level==b.stories-1):
            # inter-storey aluminium sunshades, interrupted by maintenance louvers
            ledge='aa9386' if b.style=='hotel' else '99847b'
            b.strip(g,-.287,z+.046,.53,.081,'Alloy',ledge)
            b.strip(g,-.523,z+.115,.072,.105,'Powder',tint(ledge,.64))
            b.strip(g,-.461,z-.078,.09,.03,'Iron','453e39')
            cnt['belt']+=1
        return
    if level>=9:return
    for j,(a,d,curve,side) in enumerate(b.divisions()):
        if curve:continue
        if rng.random()<.41 and b.style not in ('arc','court'):
            # Replacement facing panels. Clip the patch to the spandrel.
            width=(d-a)*rng.uniform(.35,.92)
            start=rng.uniform(a,d-width)
            skin=mix(b.wall,rng.choice(['b3b2a6','e2dfdc','857d65','c6bfa0']),rng.uniform(.13,.55))
            y=-.119 if b.style in ('shops','market','liner') else -.058
            for k in range(3):
                g.box((start+(k+.5)*width/3,y,z+.466),(width/3-.008,.029,.38),'Tile',tint(skin,rng.uniform(.956,1.02)))
            cnt['patch']+=1
        if rng.random()<.18 and b.style!='court':
            p=a+.095
            g.tube((p,-.161,z+.57),(p,-.417,z+.489),.042,'PVC','8b816b',8)
            g.tube((p,-.419,z+.487),(p,-.421,z+.431),.04,'Iron','574934',9)
            g.tube((p,-.422,z+.43),(p,-.422,z+.436),.032,'Iron','251f1b',9,True)
            cnt['spout']+=1

def phone(g,b):
    # Lead-in cable, small junction boxes and wall clips. No wire ends hang in space.
    for n,z in enumerate([b.lobby+.247,b.lobby+2.596]):
        depth=-.54-.027*n
        xs=np.linspace(b.xl+.19,b.xr-.19,max(3,round((b.xr-b.xl)/3.8)+1))
        for j,t in enumerate(xs):
            g.box((t,(depth+.055)/2,z),(.04,.055-depth,.041),'Powder','716659')
            g.box((t,depth,z),(.065,.067,.092),'Iron','837661')
            if j==0 or j==len(xs)-1:
                g.box((t,depth+.053,z+.058),(.197,.279,.222),'Powder','817567',.019)
                continue
        for j,(a,d) in enumerate(zip(xs,xs[1:])):
            t=np.linspace(0,1,22)
            u=a+t*(d-a)
            sag=4*t*(1-t)
            for k in range(2 if n==0 else 1):
                g.pipe(np.c_[u,depth-sag*.028,z-(.079+.048*k+.022*sin(j))*sag],.009 if k else .014,'Rubber','292923',6)

def tower_screen(g,b,level,u,index,x,z,w,h):
    if b.style not in ('glass','rib','hotel','bank') or w<.62:return
    r=np.random.default_rng([b.seed,level,u,index,517])
    if ((index*3+u+b.id)%7==0 and b.style!='glass') or (b.style=='bank' and u==1 and index%3==0):
        ht=h*r.uniform(.35,.65)
        col='5b5a56' if b.style=='hotel' else '495451'
        g.box((x,-.026,z+.5*ht),(w,.039,ht),'Iron','282e30')
        for i in np.arange(.043,ht,.093):
            g.box((x,-.084,z+i),(w+.006,.119,.034),'Alloy',tint(col,r.uniform(.86,1.23)),R=matx(21))
        stats[b.id]['vents']+=1
    if b.style=='rib' and (index+u*2+b.id)%3==1:
        for f in (-.482,.482):
            g.box((x+w*f,-.087,z+.5*h),(.059,.447,h+.022),'Alloy','b3ae98')
        for f in (.14,.68):
            g.box((x,-.211,z+f*h),(w,.231,.057),'Alloy','bbb7ad')
    if level<6 and b.style=='hotel':
        g.box((x,-.177,z+.328),(w,.203,.059),'Iron','564d46')
        for v in np.arange(-w*.435,w*.46,.143):
            g.box((x+v,-.166,z+.158),(.021,.05,.352),'Alloy','8d765d')

