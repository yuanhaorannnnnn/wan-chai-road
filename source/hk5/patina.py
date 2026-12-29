"""Non-structural surface dressing, in metres. Kept independent of the driving support."""
import numpy as np
from .mesh import G,road,tint,matz,maty,matx
from tools.hk_pilot.street import mouth
from .ground import lane_uv,path,sections

def trenches(g):
    rng=np.random.default_rng(673243)
    # Remnants of short utility cuts at gutters, saw cuts, spray references and wash streaks.
    for side in [-1,1]:
        for i in range(13):
            s=rng.uniform(5,302)
            if mouth(s,side) or min(abs(s-m)for m in (76,167,306,17,262))<4.3: continue
            y1=rng.uniform(3.1,4.69)
            length=rng.uniform(.175,.607)
            a=rng.uniform(-.12,.12)
            u=np.linspace(5.261,y1,18)
            x=s+(u-5)*a+rng.normal(0,.008,len(u))
            left=np.stack((x,u*side,np.full(len(u),.0032)),axis=1)
            right=left+[length,0,0];right[:,0]+=rng.normal(0,.015,len(u))
            q=np.stack([left,right])[::side]
            g.sheet(q,"Repair",tint("565451",rng.uniform(.85,1.08)),lane_uv(q))
            path(g,(s,5.26*side),(x[-1],y1*side),.014,'353739',"Tar",.00361)
            path(g,(s+length,5.26*side),(right[-1,0],y1*side),.023,'333432',"Tar",.00351)
            if i%3:continue
            for k in (0,1):
                p=s+k*length+.027
                path(g,(p,4.506*side),(p+.01,4.68*side),.018,'ac7062','Powder',.0051)
                path(g,(p-.059,4.607*side),(p+.073,4.606*side),.015,'b67563','Powder',.0051)
    # Secondary branches linked to fatigued seams, fewer than a dozen per hundred metres.
    for i in range(55):
        p=np.array([rng.uniform(1,310),rng.uniform(-4,4)])
        def crack(u,d,n,w,level):
            for j in range(n):
                f=1-j/n
                d+=rng.normal(0,.39)
                v=u+np.array((np.cos(d),np.sin(d)))*rng.uniform(.046,.137)
                if abs(v[1])>5.253:break
                path(g,u,v,w*(.24+.72*f),rng.choice(('353230','42413b','3b3b39')),'Tar',level)
                if j>4 and w>.007 and rng.random()<.078:crack(v,d+rng.choice((-1,1))*.71,rng.integers(4,13),.0048,.00292)
                u=v
        crack(p.copy(),rng.uniform(-2.52,1.25),rng.integers(6,34),rng.uniform(.005,.011),.00283)

def loose():
    rng=np.random.default_rng(51191)
    g=G(road)
    # Most grains lie under the curb lip. A few clusters collect at the upstream edge of drain grilles.
    xy=[]
    for k in (-1,1):
        for a,b in sections(k):
            for i in range(int((b-a)*1.18)):
                x=rng.uniform(a+.21,b-.12)
                y=rng.uniform(4.416,5.304)
                if rng.random()<.74:y=rng.normal(5.213,.041)
                xy.append((x,y,k,int(rng.integers(3,22))))
            for x in np.arange(a+2.7,b-1,9.25):
                xy.append((x-.34,5.143,k,int(rng.integers(38,76))))
    pieces=[];sizes=[];mats=[];rot=[]
    for u,v,k,n in xy:
        for i in range(n):
            x=rng.normal(u,.141 if n<25 else .036)
            y=rng.normal(v,.067)
            r=rng.uniform(.002,.012)**1.058
            if y>5.274: continue
            z=r*rng.uniform(.2,.56)
            pieces.append((x,y*k,.0037+z*.51))
            sizes.append((2*r,r*rng.uniform(.61,1.43),z*1.59))
            mats.append(tint(rng.choice(('cebe97','8b826f','36352e','4f3921','bdb59d','a1864d')),rng.uniform(.54,1.17)))
            rot.append(matz(rng.uniform(0,180))@maty(rng.uniform(-12,12)))
    g.boxes(np.array(pieces),np.array(sizes),'Grit',np.array(mats),R=np.array(rot))
    for j in range(556):
        x=rng.uniform(0,312)
        k=rng.choice((-1,1))
        if mouth(x,k):continue
        y=k*rng.uniform(4.62 if j%7==0 else 5.056,5.255)
        a=rng.uniform(-np.pi,np.pi)
        u,v=np.cos(a),np.sin(a)
        length=rng.uniform(.023,.088)
        breadth=length*rng.uniform(.12,.37)
        d=np.linspace(-.5,.5,6)
        h=np.sin((d+.5)*np.pi)*breadth+.00034
        stem=np.c_[x+u*length*d,y+v*length*d,.006+.023*d*d]
        v1=np.stack([-h*v,h*u,h*.204],1)
        v2=np.stack([h*v,-h*u,h*.232],1)
        g.sheet([stem+v2,stem,stem+v1],'LeafDry',rng.choice(('8a6234','af792c','443822','605735','a29154')))
    # Small folded till receipts should be legible in macro as paper, never billboards.
    for i in range(34):
        x=rng.uniform(2,306)
        k=rng.choice((-1,1))
        if mouth(x,k):continue
        y=k*rng.uniform(4.94,5.182)
        a=matz(rng.uniform(0,360))
        s=rng.uniform(.6,1.2)
        mesh=np.array([[[u,-.029,z],[u,.029,z+.002]]for u,z in [(-.078,.009),(-.018,.002),(.019,.028),(.061,.003)]])
        g.sheet((mesh*s)@a.T+[x,y,.0042],"Card",rng.choice(('bdb294','bcb9a7','d9d5c4','aaa993')),smooth=False)
    return g

