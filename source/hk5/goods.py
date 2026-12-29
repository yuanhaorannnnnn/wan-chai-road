"""Hand-drawn packaging and trade-specific street displays. All art is bound
to modeled objects. No in-camera decals or projected street photography."""
from functools import lru_cache
from collections import Counter
from math import pi,cos,sin
from PIL import Image,ImageDraw
import numpy as np
from .signs import typeset,chinese
from .mesh import rect,matx,matz,tint,mix
from .base import write,STUDY

PRODUCTS={
'rx':'陳皮 花旗參 杞子 石斛 瑤柱 冬菇 菊花 川貝 雪耳 羅漢果 靈芝 紅棗 人參 燕窩 海參 黨參'.split(),
'tea':'普洱 鐵觀音 龍井 水仙 壽眉 白牡丹 烏龍 茉莉 香片 碧螺春 正山小種'.split(),
'store':'薑汁 花生 紅茶 奶茶 豆漿 菠蘿 橙汁 咖啡 烏龍 蜂蜜 凍檸茶'.split(),
'hard':'電線 水喉 燈膽 燈管 電池 插蘇 水掣 銅管 鋼絲'.split(),
'food':'鮮奶 豆漿 茶葉 蜂蜜 香片 鴛鴦'.split(),
'laundry':'洗衣液 天然皂 竹炭 洗衣粉'.split(),
'flower':'花種 園藝 有機土 球根 草籽'.split(),
'fruit':'鮮果 果汁 蜜糖 芒果乾 冬蜜 杏脯 合桃 芝麻 果仁'.split(),
'office':'相紙 鏡頭 清潔劑 底片 錄像帶'.split(),
'optic':'鏡布 鏡套 眼鏡 鏡片'.split(),
}
INKS=[('941e20','efe2ad','191c18'),('f7e6be','7c2715','201611'),('095551','f5dfb1','eee599'),
('a54519','fed74d','fcde9a'),('e7dfcf','162952','9a1916'),('702e38','ead49c','fdeddb'),
('295782','e7dc9c','f0f6f2'),('ebac34','7d2415','371812'),('faf1d7','086445','981822')]
STATS=Counter()
def save():
    write(STUDY/'stocked.json',STATS)
@lru_cache(None)
def wrap(kind,i):
    bg,fg,line=INKS[i%len(INKS)]
    word=PRODUCTS[kind][i%len(PRODUCTS[kind])]
    im=Image.new('RGB',(116,154),'#'+bg)
    d=ImageDraw.Draw(im)
    d.rectangle((3,3,112,150),outline='#'+fg,width=2)
    d.rectangle((9,9,106,143),outline='#'+fg,width=1)
    d.polygon([(12,13),(36,13),(12,37)],fill='#'+fg)
    d.polygon([(103,139),(78,139),(103,114)],fill='#'+fg)
    d.ellipse((36,13,80,55),fill='#'+fg)
    typeset(im,(44,20,27,26),'港',bg,'ming')
    typeset(im,(12,60,91,39),word,fg,'ming' if i%2 else 'kai')
    typeset(im,(21,111,73,13),'H.K.   No. %02d'%(i%97+1),line,'en')
    return im

@lru_cache(None)
def sales(kind,i):
    items=PRODUCTS.get(kind,PRODUCTS["food"])
    im=Image.new('RGB',(158,74),'#f9edbd' if i%4!=1 else '#eebe32')
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,157,5),fill='#913c18')
    typeset(im,(7,14,61,38),items[i%len(items)],'211c14','kai')
    typeset(im,(72,12,78,54),'$%d'%((i*23)%84+6),'b01811','italic')
    return im

@lru_cache(None)
def specials(brand,kind,i):
    text={'rx':['花旗參','燕窩','冬蟲夏草','正宗陳皮','蔘茸海味','南北乾貨'],
        'store':['冰凍飲品','本月推介','散賣批發','山貨雜糧'],
        'hard':['水電工程','開鎖配匙','五金工具','裝修材料'],
        'tea':['上等香片','潮州工夫茶','陳年普洱','茗茶禮盒'],
        'food':['即叫即蒸','點心小菜','港式奶茶','早市茗茶','新鮮出爐'],
        'office':['環球機票','自由行','暑期優惠'],'flower':['鮮花花束','開張花籃','盆栽'],
        'fruit':['新鮮到港','時令水果','是日精選'],'laundry':['乾洗','皮衣護理','磅洗']}.get(kind,['歡迎光臨','今日特價'])
    bg,fg,_=[('a22116','ffdf75',''),('e8b532','a72815',''),('f8ead0','971e12',''),('8b2020','f6dda0','')][i%4]
    im=Image.new('RGB',(142,512),'#'+bg)
    d=ImageDraw.Draw(im)
    d.rectangle((4,4,137,507),outline='#'+fg,width=3)
    typeset(im,(10,15,121,24),brand,fg,'sans')
    d.line((9,49,132,49),fill='#'+fg,width=2)
    chinese(im,(19,63,104,422),text[i%len(text)],fg,'kai',vertical=True)
    return im

@lru_cache(None)
def menu(brand,num):
    im=Image.new('RGB',(535,710),'#f7ebc5')
    d=ImageDraw.Draw(im)
    d.rectangle((9,9,524,700),outline='#325946',width=5)
    d.rectangle((20,21,514,120),fill='#236151')
    typeset(im,(44,31,448,74),brand,'fff1c5','ming')
    typeset(im,(36,142,332,39),'是 日 精 選','ae2e17','kai')
    typeset(im,(364,146,128,31),'特價餐','ae2e17','sans')
    dishes=['叉燒煎蛋飯','沙嗲牛肉麵','鮮牛油多士','香滑奶茶','乾炒牛河','鮮蝦雲吞麵','凍檸檬茶','菠蘿油','公司三文治','鮮肉燒賣','流沙奶黃包','蝦餃皇','豉汁蒸排骨','咖啡鴛鴦']
    for j in range(7):
        y=203+63*j
        typeset(im,(38,y,285,42),dishes[(j+num)%len(dishes)],'292d23','regular',stretch=False)
        d.line((337,y+32,382,y+32),fill='#9f876b',width=2)
        typeset(im,(392,y,90,39),'$'+str(19+(num*7+j*5)%37),'852014','en')
        d.line((32,y+51,494,y+51),fill='#bfa673',width=1)
    typeset(im,(84,649,372,30),'供應時間   07:00 – 15:00','1f4834','sans')
    return im

def radial(g,x,y,z,r,h,tone,kind,n=12):
    g.tube((x,y,z),(x,y,z+h),r,kind,tone,n,True)

def bottle(g,x,y,z,r,h,kind,n,close=True):
    # profile of a small amber apothecary jar, tea tin or crown-cap soda
    STATS[kind+'-vessel']+=1
    tin=kind=='tea' or (kind=='store' and n%3==2)
    short=kind=='rx'
    col=INKS[n%9]
    base=['753c1f','a86229','b8853a','4f3223','b9905a','77532f'][n%6] if short else (col[0] if tin else ['2d592e','c97616','5f2f20','872914','c6963c','46332a'][n%6])
    m=12 if close else 7
    top=.91 if tin else .768 if short else .64
    radial(g,x,y,z,r,h*top,base,'Enamel' if tin else 'Bottle',m)
    neck=r*(1.0 if tin else .78 if short else .32)
    if not tin:
        radial(g,x,y,z+top*h,(r,neck),h*.094,base,'Bottle',m)
        radial(g,x,y,z+h*(top+.094),neck,h*(.96-top-.094),base,'Bottle',m)
    radial(g,x,y,z+h*(.9 if tin or short else .94),neck*1.13,h*(.1 if tin or short else .06),
           ['b39a5b','d4b562','a33219','ede0be','923422'][n%5],'Alloy' if n%2 else 'Enamel',m)
    if close:
        radial(g,x,y,z+.012,r*1.016,.005,tint(base,.84),'Glaze',m)
        if short or tin:radial(g,x,y,z+.895*h,neck*1.147,.007,'dda83f','Copper',m)
        hh=min(h*.495,r*1.85)
        mid=z+h*(.418 if tin or short else .36)
        g.tube((x,y,mid-hh*.50),(x,y,mid+hh*.50),r*1.024,'Paper',col[0],m)
        # A small printed field tangent to the front of the curved label.
        g.picture(rect((x,y-r*1.034,mid),1.17*r,hh*.94),wrap(kind,n%72),'Paper')
    else:
        g.tube((x,y,z+.19*h),(x,y,z+.51*h),r*1.024,'Paper',col[0],m)
        g.front(x,y-r*1.04,z+.362*h,r*1.06,h*.16,'Card',col[1])

def trays(g,x,y,z,w,mode,rng):
    # dim sum baskets and bamboo reinforcing hoops at differing heights
    n=max(1,round(w/.256))
    r=min(.109,.44*w/n)
    for j in range(n):
        p=x+(j-(n-1)/2)*w/n
        levels=int(rng.integers(1,5))
        for k in range(levels):
            col=rng.choice(['bd8342','c5945f','d6a775','c88c4a','c68b59'])
            t=z+k*.063
            radial(g,p,y,t,r,.062,col,'TimberHK',14)
            for v in [.005,.048]:
                radial(g,p,y,t+v,r*1.017,.008,tint(col,.81),'TimberHK',14)
            for v in (-.4,.36):
                g.box((p+v*r,y-.933*r,t+.032),(.008,.012,.03),'Card','eacc93')
        radial(g,p,y,t+.059,r*1.021,.014,'ddb374','TimberHK',14)
        g.pipe([(p-.018,y,t+.072),(p-.017,y,t+.096),(p+.017,y,t+.096),(p+.018,y,t+.072)],.006,'TimberHK','825731',5)
        STATS['bamboo']+=levels

def drawers(g,x,y,z,w,lots,idx):
    number=max(2,round(w/.185))
    step=(w-.014)/number
    g.box((x,y+.04,z+.16),(w,.15,.327),'TimberHK','422d1e')
    for k in range(3):
        for j in range(number):
            u=x+(j-.5*(number-1))*step
            t=z+.055+k*.106
            g.box((u,y-.045,t),(step-.006,.035,.098),'TimberHK',['845032','6f412c','764031'][(j+k+idx)%3],.004)
            g.box((u,y-.066,t-.012),(.027,.013,.022),'Copper','ccaa6d',.004)
            g.tube((u-.012,y-.076,t-.019),(u+.012,y-.076,t-.019),.004,'Alloy','cab27d',6)
            g.front(u,y-.064,t+.024,step*.53,.024,'Paper','ddcb9b')
            STATS['drawers']+=1

def boxes(g,x,y,z,w,h,kind,idx,rng,close):
    kind=kind if kind in PRODUCTS else 'store'
    count=max(2,round(w/rng.uniform(.103,.158)))
    d=w/count
    j=0
    while j<count:
        run=min(count-j,int(rng.integers(2,6)))
        code=int(rng.integers(72))
        high=h*rng.uniform(.51,.926)
        for k in range(run):
            t=x+(j+k-.5*(count-1))*d+rng.uniform(-.002,.002)
            if rng.random()<.096:continue
            center=y+rng.uniform(-.023,.044)
            tone=INKS[code%9]
            g.box([t,center,z+.5*high],[d*.939,.157,high],'Card',tone[0])
            if close:
                g.picture(rect((t,center-.080,z+.499*high),.917*d,.98*high),wrap(kind,code),'Paper')
                g.box([t,center,z+high],[d*.952,.167,.013],'Card',tint(tone[0],.8))
            else:
                g.picture(rect((t,center-.0795,z+.503*high),d*.781,.89*high),wrap(kind,code),'Paper')
                g.box((t,center-.0798,z+.931*high),(d*.838,.004,.006),'Card',tone[1])
            STATS['printed_boxes']+=1
        j+=run


def shelf(g,x,y,z,w,h,kind,idx,rng,close,shallow=False):
    if kind=='flower' and idx%2==1:
        cnt=max(2,round(w/.215))
        for j in range(cnt):
            a=x+(j-.5*(cnt-1))*w/cnt
            r=min(.098,w/cnt*.48)
            col=rng.choice(['ad572e','6d4127','9c4521','747264','bbb6a4'])
            for d in range(1+int(rng.integers(2))):
                m=z+d*.056
                g.tube((a,y,m),(a,y,m+.14),(r*.59,r*.91),'Tile',col,15,True)
                g.tube((a,y,m+.127),(a,y,m+.149),r,'Tile',tint(col,.78),15)
                g.tube((a,y,m+.131),(a,y,m+.144),r*.821,'Grime','362921',15,True)
        return
    if kind=='food' and shallow and idx%3:
        trays(g,x,y,z,w,kind,rng)
        return
    if kind in ('hard','laundry') and idx%3==1:
        # cylindrical drums of cable/paper on spindles, with exposed ends
        cnt=max(2,round(w/.211))
        r=min(.091,w/cnt*.465)
        for j in range(cnt):
            a=x+(j-.5*(cnt-1))*w/cnt
            c=rng.choice(['a94a22','37504b','354553','b3852e','504531'])
            for k in range(2 if h>r*4.13 else 1):
                t=z+r+2*r*k
                g.tube((a,y-.071,t),(a,y+.071,t),r*.94,'PVC',c,14,True)
                for v in (-1,1):
                    g.tube((a,y+v*.071,t),(a,y+v*.08,t),r,'Card','cea968',14,True)
                g.tube((a,y-.081,t),(a,y-.086,t),r*.29,'Iron','4d3825',10,True)
                STATS['reels']+=1
        return
    if (kind not in ('rx','tea','food','store')) or (idx%3==0 and not shallow):
        boxes(g,x,y,z,w,h,kind,idx,rng,close)
        return
    d0=rng.uniform(.115,.183) if kind in ('rx','tea') else rng.uniform(.078,.122)
    cnt=max(1,round(w/d0))
    step=w/cnt
    h0=h*rng.uniform(.61,.93)
    for j in range(cnt):
        if j and rng.random()<.085: continue
        u=x+step*(j-.5*(cnt-1))
        v=y+rng.uniform(-.023,.025)
        code=(idx*5+int(10*x)+j//3)%72
        r=min(step*.427,.092)
        mx=h0*(1.0 if code%3 else .83)
        bottle(g,u,v,z,r,mx,kind,code,close)
        if close and not shallow and j%3==0:
            bottle(g,u,v+r*2.04,z,r*.97,mx*.985,kind,code,False)

def rack(g,x,y,z,w,rng,kind,dense=False):
    close=bool(dense)
    wood=kind in ('tea','rx','food')
    colour=rng.choice(['693a28','9b5b35','673e2b'] if wood else ['687674','63766a','e3d8b8','837861','9d9e97'])
    body='TimberHK' if wood else 'Powder'
    h=rng.uniform(1.51,1.79) if close else rng.uniform(1.77,2.06)
    levels=5 if dense else 4
    g.box((x,y+.216,z+.5*h),(w,.041,h),body,tint(colour,.736))
    for u in np.linspace(x-.5*w+.025,x+.5*w-.025,max(2,int(np.ceil(w/1.4))+1)):
        g.box((u,y,z+.5*h),(.039,.394,h+.09),body,colour,.004)
    for k in range(levels):
        step=(h-.087)/levels
        u=z+.061+k*step
        g.box((x,y,u),(w,.427,.037),body,colour,.003)
        g.box((x,y-.212,u+.022),(w,.013,.057),'Alloy' if not wood else 'Copper',tint(colour,1.105))
        if (kind=='rx' and not dense and k<=1):
            drawers(g,x,y-.114,u+.02,w-.066,levels,k)
            continue
        span=w-.114
        size=max(1,int(np.ceil(span/1.14)))
        for a in range(size):
            mid=x+(a-(size-1)*.5)*span/size
            shelf(g,mid,y-.061,u+.019,span/size-.023,step-.056,kind,k+3*a,rng,close)
            if close:
                g.picture(rect((mid+.15*span/size,y-.224,u+.025),.097,.044),sales(kind,k+3*a),'Paper')
        if close and k>0 and k%2:
            g.box((x,y-.178,u-.024),(w-.072,.016,.018),'Cabinet','ffe4a1')
    g.box((x,y,z+h),(w,.46,.064),body,colour,.008)

def storefront_corner(g,b,sg,x,w,idx,curved):
    """Shallow rounded corner display, from masonry plinth to lintel."""
    rng=np.random.default_rng([505, b.id, idx])
    kind=sg.kind
    wood=kind in ('food','rx','tea')
    plinth='64412d' if wood else '455453'
    w*=.958
    g.box((x,.284,1.871),(w,.027,1.84),'Cabinet' if wood else 'TimberHK',
          rng.choice(['e3c493','e2d4ad','e1cfa3']) if wood else '86857b')
    if kind in ('office','bank','hall','hotel','optic'):
        # recessed frames, laminated office privacy stripes and a backlit tenant panel
        for v in np.arange(1.108,2.74,.082):
            g.box((x,-.034,v),(w*.955,.048,.076),'Roller','b7b4a8',R=matx(32))
        g.box((x,-.07,1.408),(w,.049,.18),'Enamel',sg.bg)
        if idx%3==0:
            g.picture(rect((x,-.097,1.816),min(.563,w*.744),.73),specials(sg.name,kind,idx),'Face')
        return
    # millwork, metal light diffusers and shelf returns. Keep the cabinet backs clear.
    g.box((x,.244,1.872),(w,.032,1.859),'TimberHK',plinth)
    count=4 if kind in ('food','rx','tea') else 5
    step=1.59/count
    for k in range(count):
        z=.978+k*step
        g.box((x,.096,z),(w,.348,.029),'TimberHK' if wood else 'Steel',plinth,.003)
        g.box((x,-.082,z+.003),(w+.002,.017,.039),'Copper' if wood else 'Alloy','c8ad74' if wood else 'bcbdad',.002)
        g.box((x,-.051,z-.021),(w*.94,.017,.015),'Lit','ffe3ac')
        if k==0 and kind=='rx' and w>=.54:
            drawers(g,x,.045,z+.015,w*.973,4,idx)
        else:
            shelf(g,x,.067,z+.016,w*.944,step-.071,kind,k+idx,rng,True,True)
        if k==0 or (idx+k)%3==1:
            g.picture(rect((x+w*.098,-.096,z+.031),.101,.056),sales(kind,idx+k),'Paper')
    g.box((x,.084,2.684),(w,.273,.163),'Powder',plinth,.005)
    g.box((x,-.053,2.598),(w*.985,.036,.033),'Fluor','ffe4b1')
    if b.id==23:
        if idx%4==0 and not curved:
            g.picture(rect((x,-.173,1.81),.2,.79),specials(sg.name,kind,idx),'Poster')
        return
    if idx%3==1 or curved and idx%2==0:
        a=x+(.265 if idx%2==0 else -.265)*w
        g.picture(rect((a,-.198,1.954),min(.202,.355*w),.702),specials(sg.name,kind,idx),'Poster')
    if kind=='food' and (idx%6==3):
        g.picture(rect((x,-.202,1.971),min(w*.725,.458),.625),menu(sg.name,idx),'Poster')

