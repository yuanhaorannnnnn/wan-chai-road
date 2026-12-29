"""Fresh goods and pavement stalls. Local coordinates in the shop frontage."""
import numpy as np
from math import pi,sin,cos
from PIL import Image,ImageDraw
from .mesh import norm,matz,matx,maty,tint,rect
from .signs import typeset

KINDS=[('香梨','b9bb35',1.35,12),('蘋果','b33321',.955,15),('金橙','ef8c13',1.01,8),('西柚','dfb538',.937,10),('青蘋果','79952b',.94,9),('雪梨','d2b55d',1.08,16),('柿子','df4a16',.832,18)]
BLOOM=[('小菊','eed494'),('玫瑰','9b2539'),('康乃馨','e6a599'),('雛菊','fffdee'),('向日葵','e5a927'),('桔梗','b493c5')]
LEAF=['517832','345321','334526','6b8139','4e7228']
BRASS='b2a697'

def tag(name,price,code):
    tone=['f6d64a','f3e8be','eca6a2','f1eed3','deebac'][code%5]
    im=Image.new('RGB',(330,211),'#'+tone)
    d=ImageDraw.Draw(im)
    d.line((12,181,312,173),fill='#bc2317',width=6)
    typeset(im,(12,29,131,47),name,'372722','kai')
    typeset(im,(42,86,75,28),'鮮選' if code%2 else '時令','a41213','ming')
    typeset(im,(115,117,32,42),'$','4b2816','en')
    typeset(im,(151,17,139,144),str(price),'b91d12','italic')
    return im

def peg(g,rng,x,y,z,im):
    h=rng.uniform(.178,.272)
    r=matz(rng.uniform(-7,7))@maty(rng.uniform(-6,6))@matx(-7)
    p=np.array((x,y,z+h))
    g.tube((x,y+.045,z-.055),p+[0,.01,0],.006,'Iron','363530',7,True)
    g.box(p,(.168,.006,.11),'Card','c3b190',.002,r)
    g.picture(rect(p-r[:,1]*.004,.168,.109,axis=r[:,0],up=r[:,2]),im,'Poster')
    g.box(p+r[:,2]*.048,(.023,.017,.014),'PVC','232326',.003,r)
    for k in [-1,1]:
        g.tube(p+r@[.008*k,0,.054],p+r@[.004*k,0,.071],.0014,'Chrome',BRASS,5)

def fruit(g,p,r,i,rng,lod):
    name,c,h,_=KINDS[i]
    n=16 if lod else 10
    m=11 if lod else 7
    t=np.linspace(.048,pi-.04,m)
    a=np.linspace(0,2*pi,n+1)
    z,u=np.meshgrid(t,a,indexing='ij')
    e=rng.uniform(0,pi)
    d=np.sin(z)*(1+(.036 if i==1 else .01)*np.cos(5*u+e))
    d*=1-.224*np.cos(z) if i==0 else 1+.058*np.cos(z)
    v=np.cos(z)-(.238 if i in (1,4)else .059)*np.exp(-9*z*z)
    if i in (1,4):v+=.079*np.exp(-9*(pi-z)**2)
    R=matz(rng.uniform(-183,185))@matx(rng.uniform(-26,21))
    q=p+(r*np.stack([d*np.cos(u),d*np.sin(u),v*h],2))@R.T
    g.sheet(q[::-1],'Fruit',tint(c,rng.uniform(.841,1.17)))
    if lod:
        top=p+R[:,2]*(.89*h*r)
        g.tube(top-.005*R[:,2],top+.012*R[:,2],.0021,'TimberHK','643d24',5,True)
        if rng.random()<.247:
            nodes=np.array([[[t*1.2,(k-1)*.24*sin(t*pi),.2+.075*(k%2)-t**2*.38]for k in range(3)]for t in np.linspace(.01,.99,6)])
            g.sheet(top+r*nodes@R.T,'Leaf',rng.choice(LEAF))
        if i in (0,1,4) and rng.random()<.091:
            a=np.linspace(0,pi*2,10)
            edge=p+np.c_[.008*np.cos(a),np.full_like(a,-.993*r),.005*np.sin(a)]@R.T
            g.sheet([edge,edge.mean(0)*.999+edge*.001-R[:,1]*.0005],'Paper',rng.choice(['d0c491','26396c','b12f20']))

def crate(g,x,y,z,w,c,rng):
    frame=tint(c,1.081)
    g.box((x,y,z-.12),(w-.059,.341,.206),'PVC',tint(c,.597),.01)
    for side in [-1,1]:
        for j in (-.214,-.189,-.061,-.018,-.008):
            g.box((x,y+.184*side,z+j),(w,.027,.013),'PVC',frame,.003)
            g.box((x+(w-.024)*side/2,y,z+j),(.021,.393,.014),'PVC',c,.003)
        g.box((x+(w-.024)*side/2,y,z-.12),(.014,.38,.174),'PVC',c)
        g.box((x+(w-.024)*side/2,y-.178,z-.106),(.034,.036,.199),'PVC',frame,.002)
    for k in range(2):
        for a in np.arange(-.434,.47,.065):
            g.box((x+a*(w-.02),y-.183,z-.123),(.008,.014,.113),'PVC',frame,.0018,maty((2*k-1)*26))
    for j in range(4):
        g.box((x,y-.184,z-.084-.027*j),(w-.02,.012,.008),'PVC',c)
    for k in [-1,1]:
        g.box((x+k*w*.33,y-.186,z-.029),(w*.31,.021,.033),'PVC',c)
    g.box((x,y-.174,z-.033),(w*.306,.011,.029),'PVC','2c2d24',.005)
    if rng.random()<.31:
        g.box((x-.29*w,y-.206,z-.149),(.108,.003,.048),'Paper','cbbe9f')
        for j in range(6):
            g.box((x-.29*w-.037+j*.012,y-.209,z-.146),(.005,.002,.03),'Ink','654737')

def dial(g,u,v,h):
    g.box((u,v,h+.04),(.36,.292,.079),'Enamel','70886c',.025)
    g.tube((u,v,h+.061),(u,v,h+.393),(.128,.048),'Enamel','6f967d',24,True)
    g.tube((u,v+.079,h+.224),(u,v-.13,h+.224),.158,'Enamel','87a78c',36,True)
    g.tube((u,v-.119,h+.224),(u,v-.152,h+.224),.147,'Steel',BRASS,44,True)
    g.tube((u,v-.15,h+.224),(u,v-.16,h+.224),.135,'Enamel','ece4cf',40,True)
    for j in range(56):
        a=j*pi/28
        g.box((u+.114*sin(a),v-.163,h+.224+.114*cos(a)),(.0026,.002,.023 if j%7==0 else .011),'Ink','30271e',R=maty(np.rad2deg(a)))
    g.box((u+.005,v-.167,h+.273),(.005,.004,.117),'Enamel','b62f1b',R=maty(5))
    g.tube((u,v-.164,h+.224),(u,v-.177,h+.224),.012,'Chrome',BRASS,16,True)
    g.tube((u,v,h+.388),(u,v,h+.402),.159,'Alloy','959a90',32,True)
    g.tube((u,v,h+.401),(u,v,h+.473),(.157,.214),'Steel','aba995',42)
    g.tube((u,v,h+.462),(u,v,h+.474),.217,'Chrome','aeada7',48)

def bloom(g,u,v,z,w,rng,index,back=False):
    # enamel pail, scuffed rim and bunches. Blades fold at the midrib.
    r=min(.191,.44*w)
    h=rng.uniform(.221,.36)
    coat=rng.choice(('254b41','515951','a1a79a','446561','a7a997'))
    g.tube((u,v,z),(u,v,z+h),(r*.748,r),'Powder',coat,18,True)
    for m in (0,.079,.944,1.0):
        g.tube((u,v,z+m*h),(u,v,z+m*h+.012),r*(.785+.249*m),'Steel',BRASS,18)
    a=np.linspace(0,2*pi,26)
    g.tube((u,v,z+h),(u,v,z+h+.002),r*.96,'PVC','262b22',18,True)
    for j in range(10):
        a=2*pi*j/10+rng.uniform(-.29,.29)
        scale=rng.uniform(.136,.334)
        R=matz(np.rad2deg(a))
        grid=np.array([[[t*scale,(k-1)*.041*sin(t*pi),.179*t-.112*t**3+.013*(k%2)*sin(pi*t)]
                       for k in range(3)]for t in np.linspace(.002,.998,6)])
        g.sheet(grid@R.T+[u+rng.uniform(-.032,.03),v,z+h-.012],'Leaf',rng.choice(LEAF))
    i=index%len(BLOOM)
    base=np.array([u,v,z+h-.051])
    for j in range(12):
        a=j*2.39996
        d=np.sqrt(j/12)
        R=matz(np.rad2deg(a))@maty(49*d+rng.uniform(-14,13))
        point=np.array([u+.203*d*cos(a),v+.191*d*sin(a),z+h+.319-.143*d+rng.uniform(-.041,.061)])
        g.tube(base,point,.0039,'Leaf','44642c',5,True)
        rad=rng.uniform(.048,.061)
        for layer in (range(1) if back else range(2)):
            pcount=8 if i!=4 else 11
            for k in range(pcount):
                ang=k*(360/pcount)+layer*23
                fold=.48 if layer==1 else .09
                grid=np.array([[[t,.316*(b-1)*sin(t*2.47),.109*(b%2)*sin(t*pi)+fold*t*t+.195*t]for b in range(3)]
                               for t in (.014,.465,.811,1.)])
                q=point+grid@(R@matz(ang)).T*rad*(.75 if layer else 1)
                g.sheet(q,'Fruit',tint(BLOOM[i][1],rng.uniform(.824,1.09)))
        a0=R[:,2]*rad
        g.tube(point+.083*a0,point+.436*a0,(rad*.414,rad*.246),'Fruit','724216' if i==4 else 'dfa636',9,True)

def market(g,x,y,z,w,sg):
    rng=np.random.default_rng([7592,sg.id])
    flower=sg.kind=='flower'
    n=max(2,round(w/(.479 if flower else .582)))
    width=(w-.026)/n
    for level in (0,1):
        h=z+.635+.199*level
        v=y+.416*level
        g.box((x,v,h-.047),(w,.4,.093),'TimberHK','674028',.009)
        for d in (-.458,.458,0):
            u=x+d*w
            g.box((u,v,h-.136),(.043,.391,.069),'Iron','54544a',.004)
            for k in (-1,1):
                g.box((u,v+.157*k,z+.5*(h-z-.091)),(.046,.037,h-z-.089),'Iron','645849',.006)
        for j in range(n):
            u=x+width*(j-.5*(n-1))
            code=sg.id+j+level*3
            col=rng.choice(['89512c','949040','784120','a76d37','38614a','a87b37','546362','425055'])
            if flower:
                bloom(g,u,v,h+.001,width,rng,code,level)
                if not level and j%3==1:peg(g,rng,u,v-.136,h+.117,tag(BLOOM[code%6][0],28+2*j,code))
            else:
                if level==0 and j==0 and n>=4:
                    dial(g,u,v,h)
                    continue
                crate(g,u,v,h+.216,width-.013,col,rng)
                item=code%7
                m=max(3,int(width/.109))
                space=(width-.049)/m
                rad=min(space*.5,.057)
                for lay in range(3):
                    for a in range(m-lay):
                        for b in range(3-lay):
                            if lay==2 and rng.random()<.51:continue
                            p=np.array([u+space*(a-.5*(m-lay-1))+rng.normal(0,.003),v+(b-.5*(2-lay))*.108+rng.normal(0,.003),
                                 h+.209+lay*rad*1.496+rng.uniform(-.005,.005)])
                            fruit(g,p,rad*rng.uniform(.948,1.055),item,rng,not level or lay)
                if not level:
                    peg(g,rng,u+width*.23,v-.17,h+.137,tag(KINDS[item][0],KINDS[item][3],code))
            if level==0 and j%3!=1:
                for k in range(2):
                    # Returnable cartons under the bench
                    g.box((u,v,z+.124+.24*k),(width-.097,.341,.232),'Card',tint('b78651',rng.uniform(.801,1.28)),.008)
                    g.box((u,v,z+.241+.24*k),(.041,.346,.005),'PVC','ae9164')
                    g.box((u,v-.175,z+.134+.24*k),(.041,.006,.212),'PVC','b79b6d')
                    g.box((u-.24*width,v-.175,z+.114+.24*k),(.093,.004,.04),'Paper','cbc1a5')
    return g

