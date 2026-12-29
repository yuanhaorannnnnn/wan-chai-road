"""Stationary curbside delivery vehicles, metre scale. Local X points forward.
Procedural bodies, load boxes, hardware, tires and paper. No part of the
authored scene is an image of a real vehicle. Parked props are not traffic.
"""
import numpy as np
from PIL import Image,ImageDraw
from math import pi,cos,sin
from .mesh import G,rigid,matz,maty,matx,tint,mix,rect,norm
from .signs import typeset
from .base import STUDY,write
from tools.hk_pilot.alignment import height,position,frame

DARK="232426"
TRIM="3a3937"
TIRE="27272a"
CHROME="c2c3bb"
SILVER="9c9d99"
GLASS="374249"
RED="b91613"
IND="df6f15"
TAN="bbae91"
AXES=[(1,0,0),(0,1,0),(0,0,1)]
class Decor:
    def __init__(self,zh,en,metal,ink,accent,plate):
        self.zh,self.en,self.metal,self.ink,self.accent,self.plate=zh,en,metal,ink,accent,plate

CARGO=[
Decor('港島鮮果','KONG ISLAND   •   FRESH PRODUCE','e3e5e1','155344','d86326','LT  5127'),
Decor('聯興凍房','LUEN HING COLD STORAGE','467e9a','184171','8ccdd0','JK  9013'),
Decor('灣仔水電','WANCHAI  ENGINEERING','bdbeb8','213e59','dd5c25','RW  3521'),
Decor('榮盛花藝','WING SHING FLORIST','282e39','621832','cfabb6','MS  3816'),
Decor('華明工程','WAH MING WORKS','c1c1b3','84271b','b7a375','HS  7816'),
Decor('金華物流','KAM WAH TRANSPORT','d6d2c8','11405d','b39453','GK  7735'),
]

def stripe(g,p,q,r,c,m='Rubber',n=6):
    g.tube(p,q,r,m,c,n,True)

def badge(g,side,p,w,h,im,material="Decal",back=False):
    axis=(0,side,0) if back else (-side,0,0)
    g.picture(rect(p,w,h,axis=axis),im,material)

def placard(a,wide=True):
    im=Image.new('RGB',(1500,400),'#e9e7df')
    d=ImageDraw.Draw(im)
    d.polygon([(35,320),(144,32),(394,32),(281,320)],fill='#'+a.ink)
    d.polygon([(164,369),(311,31),(403,31),(264,369)],fill='#'+a.accent)
    if a==CARGO[0]:
        d.rectangle((0,0,433,399),fill='#e9e7df')
        d.ellipse((70,91,323,346),fill='#d06424')
        d.ellipse((168,88,347,305),fill='#efa333')
        d.polygon([(179,97),(124,80),(78,12),(173,33),(223,86)],fill='#17513b')
        d.polygon([(177,111),(220,40),(310,19),(282,69)],fill='#577b36')
        d.arc((93,120,309,319),112,216,fill='#ffda99',width=9)
    typeset(im,(447,24,925,242),a.zh,a.ink,'kai' if a==CARGO[0] else 'sans')
    d.line((459,290,1360,290),fill='#'+a.accent,width=7)
    typeset(im,(451,317,919,50),a.en,a.ink,'en')
    return im

def plate(g,side,x,y,z,string,w=.466):
    im=Image.new('RGB',(456,107),'#edece6'if side>0 else '#efb421')
    ImageDraw.Draw(im).rectangle((5,5,450,101),outline='#343433',width=2)
    typeset(im,(26,11,402,85),string,'171819','cond')
    g.box((x,y,z),(.029,w+.022,.133),'Rubber',DARK,.013)
    badge(g,side,(x+side*.016,y,z),w,.111,im,'Decal',True)
    for k in (-1,1):
        stripe(g,(x,y+k*w*.38,z+.024),(x+.022*side,y+k*w*.38,z+.024),.004,'53524f','Alloy')

def band(g,profiles,material,colour,steps=44,side=1):
    """Concentric XZ arcs in (profile) plane. The contact patch flattens against z=0."""
    a=np.linspace(0,2*pi,steps+1)
    g.sheet(np.stack([np.c_[x+r*np.cos(a),np.full_like(a,y),np.maximum(.00055,z+r*np.sin(a))]for x,y,z,r in profiles])[::side],material,colour)

def wheel(g,x,y,z,r,b,visible=True,side=1,twin=False):
    # tread width 2b. Profiles run inboard to outboard.
    def spin(m,c,profile,n=48):
        band(g,[(x,y+side*t*b,z,r*h)for t,h in profile],m,c,n,-side)
    spin('Tyre',TIRE,[(-.9,.566),(-1,.71),(-.99,.874),(-.925,.948),(-.74,.994),(-.46,1),(.52,1),(.78,.992),(.939,.936),(1,.841),(1,.711),(.94,.598),(.834,.547)])
    g.tube((x,y-b*.96,z),(x,y+b*.97,z),r*.606,'Iron',TRIM,32,True)
    if not visible:return
    for t in (-.56,-.19,.19,.56):
        spin('Rubber','17191a',[(t-.045,1.002),(t+.045,1.002)])
    for p in [.67,.762,.835,.89]:
        spin('Rubber','303031',[(.977,p-.01),(1.013,p),(1.005,p+.01)])
    for a in np.linspace(0,2*pi,53)[:-1]:
        h0=z+r*.956*sin(a)
        if h0<.029:continue
        for k in (1,-1):
            p=np.array([x+.952*r*cos(a),y+k*.862*b,h0])
            g.box(p,(.013,b*.305,.016),'Tyre','212120',R=maty(90-np.rad2deg(a))@matz(k*19))
    # rolled rim shoulder, vent holes, hex lugs and grease cap
    spin('Steel','acaeab',[(1,.599),(1.10,.597),(1.165,.565),(1.117,.541),(.971,.52),(.961,.477),(1.068,.347),(1.121,.262)])
    spin('Chrome',CHROME,[(1.139,.557),(1.169,.569),(1.168,.585)])
    dy=y+side*b
    inner=1.18 if not twin else 1.36
    g.tube((x,y,z),(x,y+side*b*inner,z),r*.281,'Alloy','777876',20,True)
    for j in range(8):
        a=j*pi*.25
        for radius,rr,depth,mat,c in ((.446,.067,1.032,'Iron','28292a'),(.21,.035,inner+.085,'Chrome',CHROME)):
            u=x+r*radius*cos(a)
            v=z+r*radius*sin(a)
            g.tube((u,y+.946*b*side,v),(u,y+depth*b*side,v),r*rr,mat,c,9 if radius>.4 else 6,True)
    g.tube((x,dy,z),(x,y+(inner+.065)*b*side,z),r*.148,'Steel','76746f',12,True)

def fender(g,x,h,k,r,y,thickness,c,tone=None):
    a=np.linspace(-.1,pi+.1,38)
    p=lambda v,t:np.stack([x+t*np.cos(a),np.full_like(a,k*v),h+t*np.sin(a)],1)
    g.sheet([p(y,r),p(y,r+thickness),p(y-.024,r+thickness+.012)],'Powder',c)
    g.sheet([p(y-.275,r),p(y,r)],'Rubber','1e1e21')
    if tone:
        g.sheet([p(y+.001,r+.006),p(y+.002,r+.023)],'Rubber',tone)

def cabin(g,sx,lo,hi,width,top,coat,van=False):
    # centre of driver's compartment. Steering and mirrors on the right.
    for k in (-1,1):
        y=k*width*.527
        g.box((sx,y,lo+.146),(.451,.447,.208),'Vinyl','474e50',.085)
        g.box((sx-.234,y,lo+.44),(.137,.43,.617),'Vinyl','444442',.052,R=maty(-11))
        g.box((sx-.287,y,lo+.818),(.116,.313,.194),'Vinyl','39393b',.054)
        for t in (-1,1):
            stripe(g,(sx-.28,y+t*.093,lo+.65),(sx-.28,y+t*.093,lo+.792),.014,SILVER,'Alloy')
    g.box((sx+.422,0,hi-.084),(.481,2*width-.13,.223),'Vinyl',TRIM,.051)
    g.box((sx+.319,-.422,hi+.041),(.243,.348,.152),'PVC',DARK,.074)
    g.box((sx+.409,.357,hi+.047),(.213,.337,.023),'Paper','c5bc96',.009,R=matz(16))
    g.box((sx+.381,.357,hi+.07),(.192,.269,.027),'Paper','d7d4c4',.005,R=matz(10))
    t=np.linspace(0,2*pi,29)
    x=sx+.27
    p=np.c_[x+.148*np.cos(t),-.45+.182*np.sin(t),hi+.077+.11*np.cos(t)]
    g.pipe(p,.021,'Rubber',DARK,7)
    for a in (0,9,18):
        stripe(g,(x,-.45,hi+.075),p[a],.019,TRIM,'Vinyl')
    stripe(g,(x+.218,-.45,hi-.195),(x,-.45,hi+.075),.043,TRIM,'PVC')
    for k in (-1,1):
        g.box((sx+.18,k*.402,top-.097),(.061,.417,.121),'Vinyl','aaa99f',.019,R=maty(19))

def mirror(g,x,w,h,k,commercial=False):
    d=.229 if commercial else .152
    t=k*(w+d)
    c=[x,t,h]
    if commercial:
        g.pipe([(x-.134,k*(w-.021),h+.159),(x+.062,k*(w+.026),h+.109),(x+.067,t,h+.119),(x+.067,t,h-.181),(x+.052,k*w,h-.33)],.015,'Rubber',DARK,7)
    else:
        g.tube((x-.013,k*w,h-.058),(x,t,h-.043),.032,'Rubber',DARK,9)
    u,v=(.19,.31) if commercial else (.175,.136)
    g.box(c,(.129,u,v),'Rubber','303131',.043,R=matz(13*k))
    g.box((x-.057,t,h),(.022,u*.856,v*.899),'Mirror','858a93',.026,R=matz(13*k))
    if commercial:
        g.box((x,t,h-.235),(.113,u*.947,.125),'Rubber','282930',.035)
        g.box((x-.056,t,h-.235),(.018,u*.81,.093),'Mirror','999fa4',.018)
    g.box((x,k*w,h-.162),(.162,.076,.124),'Rubber','232520',.016)

def wiper(g,x,y,z,len0,dy=.0):
    stripe(g,(x,y,z),(x+.022,y-.293,z+.128),.01,'292a2b')
    stripe(g,(x+.03,y-.293,z+.129),(x-.018,y-.331,z+.157),.013,'292a2b')
    for i in (-1,1):
        stripe(g,(x-.018,y-.331,z+.157),(x-.023,y-.331+i*len0*.5,z+.157+i*.033),.012,'1d2021')
    g.tube((x-.028,y,z),(x+.023,y,z),.024,'Rubber',DARK,10,True)


def lorry(g,sign):
    c=sign.metal
    for k in (-1,1):
        g.box((-.49,k*.419,.511),(4.96,.145,.183),'Iron','373839',.016)
        for axle in [-1.55,1.55]:
            outer=axle<0
            wheel(g,axle,k*(.844 if outer else .785),.354,.358,.105,True,k,outer)
            if outer:wheel(g,axle,k*.596,.354,.358,.106,False,k)
            g.tube((axle,-.823,.356),(axle,.823,.356),.096,'Iron','353535',12,True)
            fender(g,axle,.354,k,.392,.97 if outer else .926,.056,'5b5854' if outer else c,'28282a')
            g.box((axle-.422,k*.79,.265),(.029,.334,.309),'Rubber',DARK,.008,R=maty(-7))
            g.box((axle-.441,k*.79,.15),(.004,.285,.018),'Paper','95938c')
        g.box((-.08,k*.762,.511),(1.10,.366,.491),'Alloy','706c63',.071)
        for s in [-1,1]:
            g.box((-.08+.354*s,k*.762,.511),(.054,.372,.505),'Steel',TRIM,.015)
        for z in (.306,.558):
            g.box((-.02,k*.975,z),(1.74,.055,.096),'Alloy','aca79c',.023)
            g.box((-.02,k*1.006,z+.02),(1.669,.008,.014),'Iron','57504c')
            for x in (-.751,.647):
                g.box((x,k*.922,z+.103),(.054,.082,.309),'Iron','494847')
    g.box((1.724,0,.915),(1.593,1.828,.258),'Iron',TRIM,.10)
    # Cab front and rear, cut wheel clearance beneath doors
    g.box((1.726,0,1.091),(1.632,1.879,.572),'Taxi',c,.094)
    g.box((1.003,0,1.385),(.15,1.849,1.52),'Taxi',c,.06)
    g.box((1.643,0,2.152),(1.318,1.859,.149),'Taxi',c,.069,R=maty(1.9))
    for k in (-1,1):
        g.box((1.013,k*.775,.659),(.186,.286,.46),'Taxi',c,.04)
        g.box((2.242,k*.727,.63),(.573,.365,.478),'Taxi',c,.062)
        g.box((2.217,k*.893,.58),(.444,.076,.252),'Vinyl','4f5151',.029)
        g.box((2.208,k*.901,.478),(.36,.17,.039),'Alloy','696a68',.012)
        for a in range(8):
            g.box((2.053+a*.043,k*.956,.502),(.019,.05,.016),'Rubber',DARK)
        # Pillar and recessed window seal, quarter-light
        side=k*.915
        g.pipe([(1.071,side,2.121),(2.255,side*.96,2.121),(2.48,side,1.305),(2.183,side,1.235),(1.083,side,1.411),(1.071,side,2.121)],.037,'Rubber',DARK,9,True)
        g.quad([(1.122,side,1.391),(2.41,side,1.25),(2.256,side*.96,2.1),(1.116,side,2.1)][::-k],'Glass','546973')
        stripe(g,(2.226,side,1.265),(2.112,side*.974,2.12),.021,DARK)
        g.box((1.086,k*.925,1.708),(.101,.065,.767),'Taxi',c,.018)
        stripe(g,(2.254,k*.878,2.124),(2.471,k*.92,1.296),.055,c,'Taxi',9)
        g.pipe([(1.09,k*.941,1.37),(1.09,k*.941,.854),(1.95,k*.941,.854),(2.37,k*.938,.834),(2.419,k*.935,1.262)],.006,'Rubber',TRIM,5)
        g.box((1.248,k*.954,1.248),(.182,.043,.069),'Vinyl',DARK,.014)
        stripe(g,(1.181,k*.983,1.258),(1.326,k*.983,1.258),.012,'818077','Alloy')
        g.box((1.779,k*.944,.907),(1.222,.018,.067),'Taxi',sign.ink,.008)
        g.box((1.603,k*.945,.858),(.827,.014,.014),'Powder',sign.accent)
        badge(g,k,(1.753,k*.951,1.15),.724,.195,placard(sign))
        mirror(g,2.27,.927,1.691,k,True)
    cabin(g,1.665,.897,1.346,.904,2.14,c)
    # Curved windshield in a rubber channel with printed inspection slips
    w=np.linspace(-1,1,23)
    levels=[(1.334,2.552,.918),(1.367,2.559,.922),(1.85,2.417,.901),(2.064,2.321,.881),(2.096,2.294,.869)]
    win=np.stack([np.c_[X-.074*w**4,w*W,Z+.013*w*w] for Z,X,W in levels])
    g.sheet(win,'Glass','53656c')
    for row in [win[0],win[-1]]:g.pipe(row,.033,'Rubber','222321',10)
    for j in [-1,0]:g.pipe(win[:,j],.028,'Rubber',DARK,9)
    g.sheet([win[-2],win[-1]],'Frit','233232')
    for y in (-.217,.532):wiper(g,2.594,y,1.345,.624)
    for i in range(3):g.box((2.388,.65+.066*i,1.51),(.009,.058,.085),'Card',['acba91','c4d1cc','a59571'][i],R=maty(-13.4))
    # grille / front bumper
    g.box((2.505,0,.475),(.234,1.85,.223),'Taxi',c,.056)
    g.box((2.623,0,.501),(.027,1.24,.105),'Rubber',DARK,.014)
    g.box((2.521,0,.875),(.094,1.151,.408),'Rubber','1c1c1e',.027)
    for v in range(13):
        g.box((2.572,(v-6)*.078,.865),(.014,.014,.36),'Iron','4c4944')
    for v in range(5):
        g.box((2.579,0,.711+.075*v),(.042,1.063,.043),'Alloy','76777b' if v<4 else 'c8c8cb',.007)
    g.box((2.573,0,1.066),(.058,1.226,.047),'Chrome',CHROME,.007)
    g.box((2.556,0,1.174),(.029,.267,.067),'Chrome','979693',.015)
    for k in (-1,1):g.box((2.619,k*.763,.467),(.017,.167,.066),'Lens','c4c2ac',.014)
    plate(g,1,2.637,0,.496,sign.plate)
    # Formed roof fairing atop the cab, folded top lips and corner lights
    ts=np.linspace(-1,1,21)
    lid=np.stack([np.c_[xx-.031*ts*ts,width*ts,zz-.074*ts**6]for xx,width,zz in ((2.115,.763,2.204),(2.064,.773,2.329),(1.905,.806,2.514),(1.723,.854,2.686),(1.44,.906,2.871),(1.124,.939,2.995),(.971,.952,3.017))])
    g.sheet(lid,'Taxi',c)
    for k in [-1,0]:
        a=lid[:,k];b=a.copy();b[:,2]=2.138
        g.sheet([b,a],'Taxi',c)
    # Insulated cargo body. Corrosion at hinges, extruded metal edge and buckles.
    g.box((-1.068,0,1.986),(3.797,1.984,2.26),'Powder','d6d5c9',.042)
    for k in [-1,1]:
        for z in [.853,3.111]:
            g.box((-1.068,k*.979,z),(3.856,.085,.084),'Alloy','abada8',.015)
            g.box((-1.068,k*1.022,z), (3.822,.009,.018),'Steel','626456')
            for j in range(21):
                stripe(g,(-2.918+j*.185,k*1.016,z+.024),(-2.918+j*.185,k*1.032,z+.024),.006,SILVER,'Steel',5)
        for x in (-2.931,.791):
            g.box((x,k*.978,1.981),(.081,.086,2.262),'Alloy',SILVER,.013)
            for z in (3.018,.961):g.box((x,k*1.031,z),(.091,.017,.051),'Reflector',IND,.005)
        for z0,tone in ((1.093,sign.ink),(1.238,sign.accent)):
            g.box((-1.046,k*.994,z0),(3.664,.01,.119 if z0<1.15 else .044),'Powder',tone)
        badge(g,k,(-1.042,k*.999,2.217),3.15,.84,placard(sign))
        for x in (-2.41,-1.11,.425):
            g.box((x,k*.93,.76),(.178,.104,.087),'Rubber',TRIM,.009)
            g.box((x,k*.988,.76),(.143,.021,.054),'Reflector',IND,.009)
        if k==1:
            # Roller side-access door
            for x in [-.791,.668]:
                g.box((x,k*1.014,1.955),(.036,.037,2.12),'Alloy',SILVER,.006)
                for z in [1.421,2.39]:g.box((x,k*1.052,z),(.102,.048,.071),'Steel',CHROME,.007)
            g.box((-.06,k*1.018,1.009),(1.45,.043,.049),'Steel','80817a')
            g.box((-.61,k*1.062,1.558),(.107,.041,.234),'Iron',TRIM,.011)
        # Rear doors, perimeter seals, locking rods, hinges, dirty lift frame
        g.box((-2.977,k*.484,1.984),(.056,.917,2.126),'Powder','c6c7bb',.016)
        for j in (0,1):
            g.box((-3.014,k*(.019+.92*j),1.979),(.032,.024,2.159),'Rubber','464843')
        y=k*.212
        stripe(g,(-3.056,y,.912),(-3.056,y,3.082),.023,'88897d','Alloy',10)
        for z in [1.008,1.427,2.397,2.959]:
            g.box((-3.044,y,z),(.079,.104,.066),'Steel',SILVER,.009)
            g.box((-3.016,k*.836,z),(.041,.255,.077),'Alloy','aba599',.008)
            stripe(g,(-3.034,k*.941,z-.067),(-3.034,k*.941,z+.067),.023,SILVER,'Steel')
        stripe(g,(-3.102,y,1.478),(-3.102,y+k*.285,1.481),.024,'5e605b','Iron')
        g.box((-2.969,k*.698,.704),(.132,.489,.179),'Rubber','444342',.019)
        for i in range(3):g.box((-3.052,k*(.542+i*.151),.699),(.038,.141,.125),'Reflector',[RED,'b3b0a0',IND][i],.011)
        g.box((-2.895,k*.492,.48),(.12,.19,.317),'Iron','545048')
        g.box((-3.042,k*.472,.407),(.136,.949,.139),'Alloy','b5b4a3',.019)
        for i in range(3):g.box((-3.116,k*(.092+i*.298),.409),(.011,.147,.077),'Reflector','ad3017')
        g.box((-2.45,k*.908,.42),(.087,.273,.47),'Iron','5b574c',.022)
    truck_details(g,sign)


def placement(s,y,delta,tyres,ground):
    """Use a rigid frame fitted at the axles, not a warp over the road curve."""
    _,d,_=frame(s)
    yaw=np.arctan2(d[1],d[0])+(pi if y<0 else 0)+np.radians(delta)
    z0=position(s,y)
    xy=np.asarray(tyres)
    axes=matz(np.degrees(yaw))
    sample=z0+xy@axes[:2,:2].T
    measured=ground.heights(sample)[0]
    if not np.isfinite(measured).all():raise ValueError((s,y,measured))
    fx,fy,h=np.linalg.lstsq(np.c_[xy,np.ones(len(xy))],measured,rcond=None)[0]
    z=norm(np.array([-fx,-fy,1]))
    xx=norm(np.array([1.,0,fx]))
    xf=axes@np.stack([xx,np.cross(z,xx),z],1)
    c=np.r_[z0,h+.0016]
    points=c+np.c_[xy,np.zeros(len(xy))]@xf.T
    new=ground.heights(points[:,:2])[0]
    return c,xf,yaw,(points[:,2]-new)*1000

def plan():
    from roadworld.scene import RoadSurface
    from .base import A
    ground=RoadSurface(A/'world/coverage.npz')
    definitions=[
        ('box-truck',56,4.064,-.42,0,lorry,[(u,v) for u in [-1.55,1.55] for v in ([-.844,-.596,.596,.844] if u<0 else [-.785,.785])]),
        ('box-truck',211,-4.033,.14,1,lorry,[(u,v) for u in [-1.55,1.55] for v in ([-.844,-.596,.596,.844] if u<0 else [-.785,.785])]),
    ]
    for nom,y,k,angle in [(119,-4.163,2,-.586),(238.421,4.143,3,-.81),(276,-4.011,4,.664)]:
        definitions.append(("van",nom,y,angle,k,van,[(u,v)for u in (-1.36,1.36)for v in (-.735,.735)]))
    from .scooters import scooter
    for k,(nom,y,angle) in enumerate([(29.686,-4.392,24),(32.112,-4.375,32),(186.784,-4.373,21),(189.253,-4.382,29),(277.75,4.369,27),(280.25,4.336,25)]):
        definitions.append(('scooter',nom,y,angle,k,scooter,[(-.65,0),(.65,0)]))
    rec=[]
    extra=[]
    for i,(kind,nom,y,deg,k,make,tyres) in enumerate(definitions):
        def choose(ds):
            a=placement(nom+ds,y,deg,tyres,ground)
            return np.max(abs(a[-1] - 1.6))+.37*abs(ds),ds,a
        value,ds,(c,xf,yaw,err)=min([choose(ds)for ds in np.arange(-2.5,2.51,.125)],key=lambda x:x[0])
        s=nom+ds
        key=f'occupation/{kind}-{i:02d}'
        g=G(rigid(c,xf))
        make(g,k if kind=="scooter" else CARGO[k])
        parts=list(g.meshes())
        # The loaded tire profile is flattened and symmetric, not a perfect mathematical cylinder.
        # Seat its measured lowest points against the collision support with one rigid Z adjustment.
        tread=np.vstack([p.xyz for p in parts if p.label=='Tyre'])
        local=(tread-c)@xf
        close=local[:,2]<.022
        low=tread[close]
        tire_id=np.linalg.norm(local[close,None,:2]-np.asarray(tyres),axis=2).argmin(axis=1)
        residual=low[:,2]-ground.heights(low[:,:2])[0]
        minima=[np.min(residual[tire_id==j])for j in range(len(tyres))]
        shift=.00005-.5*(np.min(minima)+np.max(minima))
        for p in parts:p.xyz[:,2]+=shift
        c[2]+=shift
        err+=shift*1000
        rotation=matz(np.degrees(yaw))
        points=(np.vstack([p.xyz for p in parts])-c)@rotation
        lo,hi=points.min(0),points.max(0)
        extra.append(dict(kind=kind,id=key+'.glb',s_m=float(s),lateral_m=y,
                     center_m=(rotation@((hi+lo)*.5)+c).tolist(),size_m=(hi-lo).tolist(),yaw_rad=float(yaw)))
        rec.append(dict(id=key+'.glb',origin=c.tolist(),rotation=xf.tolist(),nominal_s=nom,offset_m=float(ds),
                   tire_fit_adjustment_m=shift,source="synthetic stationary service vehicle",tire_xy=tyres,contact_residual_mm=err.tolist()))
        print(key,round(s,2),y,np.round(hi-lo,3),np.round(err,3),flush=True)
        yield 'buildings',key,parts
    write(STUDY/'service-vehicles.json',rec)
    write(STUDY/'vehicle-fixtures.json',extra)

def build():
    yield from plan()


def optics(g,p,k,w,h,tall=False):
    """Dipped beam reflector cups, inner bulbs and moulded prismatic lens."""
    x,y,z=p
    g.box((x-.018,y,z),(.078,w+.043,h+.041),'Rubber','252628',.018)
    g.box((x+.023,y,z),(.028,w+.014,h+.014),'Chrome','c0c4bd',.012)
    g.box((x+.038,y,z),(.009,w,h),'Iron','535457',.004)
    n=2 if w>h*1.3 else 1
    for j in range(n):
        t=y+(.5+j-.5*n)*w/n
        r=min(w/n,h)*.454
        a=np.linspace(0,2*pi,33)
        q=[]
        for dx,frac in ((.044,.03),(.045,.4),(.051,.69),(.068,.94),(.071,1)):
            q.append(np.stack([x+dx+np.zeros_like(a),t+frac*r*np.cos(a),z+frac*r*np.sin(a)],axis=1))
        g.sheet(q,'Chrome','d1d4ca')
        g.tube((x+.041,t,z),(x+.068,t,z),.018,'Steel','636569',14,True)
        g.tube((x+.065,t,z),(x+.071,t,z),.012,'Lens','d5d7ce',12,True)
    for j in np.linspace(-.44,.44,16):
        g.box((x+.073,y+j*w,z),(.005,.0033,h*.92),'Reflector','a4a797')
    for j in (-.408,-.235,.312):
        g.box((x+.075,y,z+j*h),(.005,.969*w,.003),'Chrome','aaa89c')
    g.quad(rect([x+.08,y,z],w,h,axis=(0,1,0)),'Glass','b8c8cf')
    if tall:
        g.box((x+.039,y,z-h*.927),(.089,w+.041,h*.565),'Rubber','2b3032',.012)
        for i in range(18):
            g.box((x+.086,y+w*((i+.5)/18-.5),z-h*.927),(.018,w*.051,h*.419),
                  'Reflector',('e7993d' if i%2 else 'be6019') if i>11 else ('c3c8be' if i%2 else '9a9c95'),.006)

def plate_small(g,x,y,z,txt):
    im=Image.new("RGB",(240,72),"#303437")
    typeset(im,(14,9,213,54),txt,'ddd9ce','italic')
    g.box((x,y,z),(.01,.176,.052),'Chrome',CHROME,.004)
    badge(g,1,(x+.006,y,z),.167,.047,im,"Decal",True)

def truck_details(g,sign):
    # bumper joints, towing eye, windshield washer, side marker and shaped kickplate
    plate_small(g,2.574,0,1.18,'H  •  K')
    plate_small(g,2.534,.576,1.19,'2.8 D')
    for k in [-1,1]:
        optics(g,(2.523,k*.758,.872),k,.278,.157,True)
        g.box((2.524,k*.886,1.067),(.043,.11,.159),'Rubber','313538',.021)
        for j in range(9):
            g.box((2.551,k*.887,1.009+.014*j),(.029,.08,.014),'Reflector', 'c44b0b' if j%2 else 'dc720b',.005)
        g.box((2.52,k*.904,1.189),(.017,.029,.084),'Iron',DARK)
        g.box((2.522,k*.676,1.067),(.053,.276,.031),'Taxi',sign.metal,.012)
        g.box((2.542,k*.7,1.035),(.007,.159,.006),'Rubber','584d47')
        g.box((2.539,k*.625,1.241),(.025,.469,.008),'Iron','514a43')
        g.box((2.563,k*.423,1.279),(.037,.05,.029),'PVC','272923',.007)
        g.box((2.565,k*.506,.324),(.064,.239,.073),'Iron','504d49',.026)
        for zz in (.44,.504):
            g.box((2.633,k*.386,zz),(.008,.21,.015),'Steel','4e4c4a')
        # side window channel and door closure
        g.sheet([np.array([(1.061,k*.921,1.346),(2.47,k*.921,1.256)]),np.array([(1.061,k*.921,1.421),(2.47,k*.921,1.31)])],'Taxi',sign.metal)
        for u in (.986,1.14):
            g.box((u,k*.94,1.024),(.004,.014,.365),'Rubber','635953')
        for t in (1.287,1.606):
            g.box((1.028,k*.937,t),(.104,.012,.032),'Steel','72716d')
        for t in np.arange(.913,2.988,.268):
            for y in [.982,.017]:
                stripe(g,(-3.011,k*y,t),(-3.027,k*y,t),.009,'777877','Steel')
        g.box((-2.999,k*.462,2.912),(.04,.882,.082),'Reflector','a62312',.008)
        for u in (.079,.348,.626):
            g.box((-3.026,k*(u+.112),2.913),(.01,.183,.066),'Reflector','e7e4c8')
        g.box((-3.009,k*.835,2.28),(.009,.037,1.037),'Reflector','bc9c17')
    g.box((-3.026,0,.706),(.102,.509,.177),'Rubber','232320',.022)
    plate(g,-1,-3.092,0,.699,sign.plate)
    stripe(g,(-3.079,.31,.3),(-3.079,.31,.498),.044,TRIM,'Rubber')
    badge(g,-1,(-3.018,.496,2.168),.551,.147,placard(sign),'Decal',True)
    # red lateral certification label, side inspection badge, shallow reinforcing ribs
    decal=Image.new('RGB',(164,172),'#8e2213')
    typeset(decal,(10,11,146,57),'貨車','e6e0c5','sans')
    typeset(decal,(12,86,140,64),'5.5 t','f3e2bd','cond')
    for k in (-1,1):
        badge(g,k,(1.246,k*.951,1.095),.13,.14,decal)
        g.box((.899,k*.998,2.004),(.144,.026,2.109),'Alloy','8f8e87',.011)
        g.box((.837,k*.984,3.087),(.108,.069,.08),'Reflector',IND,.014)
    g.box((2.553,.045,1.294),(.023,.582,.012),'Rubber',DARK)

def van(g,dec):
    c=dec.metal
    tintglass='384449'
    # a high-roof tradesman's panel van; cabin and rear doors share the sill line
    for axle in (-1.36,1.36):
        g.tube((axle,-.775,.309),(axle,.775,.309),.053,'Iron','313231',10,True)
        for k in (-1,1):
            wheel(g,axle,.735*k,.307,.311,.102,True,k)
            fender(g,axle,.307,k,.343,.862,.052,c,'434644')
    g.box((-.04,0,.521),(4.476,1.084,.441),'Iron','242321',.111)
    g.box((-.083,0,1.009),(4.574,1.745,.64),'Taxi',c,.077)
    for u,w in [(-2.022,.557),(0,1.915),(1.95,.384)]:
        g.box((u,0,.535),(w,1.706,.414),'Taxi',c,.049)
    # Lower wheel cutouts, filled from the curved return up to the belt seam
    for k in (-1,1):
        for xx in (-1.36,1.36):
            a=np.linspace(0,pi,31)
            lower=np.c_[xx+.388*np.cos(a),np.full_like(a,k*.843),.307+.388*np.sin(a)]
            upper=lower.copy();upper[:,2]=.818
            g.sheet([lower,upper],'Taxi',c)
            g.box((xx-.383,k*.711,.231),(.028,.266,.221),'Rubber','262625',.008)
        g.box((-.147,k*.849,.334),(1.677,.077,.096),'Taxi',c,.021)
        g.box((-.125,k*.895,.439),(1.688,.039,.041),'Rubber','4a4948',.012)
        g.box((-.065,k*.871,.808),(4.321,.037,.102),'Rubber','393a3a',.013)
        g.box((-.065,k*.892,.788),(4.309,.008,.015),'Alloy','787979')
        g.box((-.741,k*.871,1.12),(2.617,.024,.015),'Alloy',tint(c,.78))
        for u in (1.677,.466,-1.133,-2.149):
            g.box((u,.876*k,1.018),(.008,.007,.484),'Iron','3e3e3e')
        for x in (.298,.691):
            g.box((x,.881*k,1.198),(.189,.036,.056),'Rubber','262629',.019)
            g.box((x,.901*k,1.21),(.161,.021,.025),'Chrome','a9aaa7',.008)
    g.box((-2.238,0,1.392),(.261,1.641,1.307),'Taxi',c,.066)
    g.box((-.49,0,2.078),(3.619,1.658,.183),'Taxi',c,.092)
    g.box((-.52,0,2.144),(3.534,1.545,.114),'Taxi',tint(c,.975),.054)
    # Sliding side panels and quarter lights
    for k in (-1,1):
        for u in (-2.128,-1.105,.426):
            g.box((u,.824*k,1.65),(.122,.088,.807),'Taxi',c,.021,R=matx(k*4))
        for x,w in ((-1.622,.919),(-.321,1.402)):
            passenger=dec is CARGO[3] or (x>-.4 and dec is CARGO[4])
            g.box((x,.826*k,1.655),(w+.038,.092,.79),'Taxi',c,.039,R=matx(k*4))
            if passenger:
                g.box((x,.843*k,1.607),(w-.05,.095,.614),'Rubber',DARK,.042,R=matx(k*4))
                g.box((x,.854*k,1.607),(w-.084,.085,.562),'Glaze','213335',.041,R=matx(k*4))
                g.box((x,.899*k,1.617),(.035,.053,.556),'Rubber','262623',.008,R=matx(k*4))
            else:
                g.box((x,.879*k,1.604),(w-.081,.017,.584),'Taxi',tint(c,.94),.024,R=matx(k*4))
                if x>-.4:badge(g,k,(x,.921*k,1.608),1.112,.294,placard(dec))
        g.box((-.837,k*.893,2.024),(2.88,.039,.038),'Alloy',tint(c,.83))
        g.box((-1.39,k*.893,1.041),(1.35,.023,.032),'Iron','292a2c')
        g.box((.661,k*.837,1.633),(.061,.087,.826),'Rubber',DARK,R=matx(k*3))
        plane=np.array([(.483,.86*k,1.308),(1.817,.863*k,1.201),(1.243,.789*k,2.037),(.489,.79*k,2.026)])
        g.quad(plane[::-k],'Glass',tintglass)
        for a,b in zip(plane,np.roll(plane,1,axis=0)):stripe(g,a,b,.035,DARK)
        stripe(g,(1.843,k*.827,1.214),(1.24,k*.788,2.045),.049,c,'Taxi',9)
        stripe(g,(1.521,k*.867,1.275),(1.254,k*.818,1.771),.022,TRIM)
        mirror(g,1.664,.841,1.346,k)
        badge(g,k,(1.128,.876*k,1.069),.487,.128,placard(dec))
        # flank and tail
        g.box((-2.36,k*.698,1.087),(.087,.194,.568),'Rubber',DARK,.033)
        for j,t in enumerate([RED,'aa3326','ede1be',IND,RED]):
            g.box((-2.396,k*.699,.887+j*.102),(.044,.154,.098),'Reflector',t,.014)
        g.box((-2.377,k*.397,1.568),(.061,.768,.562),'Rubber',DARK,.049)
        g.box((-2.398,k*.401,1.57),(.039,.721,.503),'Glaze','243638',.044)
        g.box((-2.38,k*.051,.935),(.032,.017,.671),'Rubber',DARK)
        g.box((-2.381,k*.313,1.146),(.042,.219,.068),'Vinyl',TRIM,.013)
    cabin(g,.959,.78,1.265,.871,2.003,c,True)
    # Curved laminated front and stamped hood
    t=np.linspace(-1,1,25)
    q=np.stack([np.c_[x-.146*t**4,w*t,z+.023*t**2]for x,w,z in ((1.977,.829,1.285),(1.84,.838,1.484),(1.497,.82,1.917),(1.374,.773,2.039))])
    g.sheet(q,'Glass','3e5459')
    for u in [q[0],q[-1]]:g.pipe(u,.024,'Rubber','212422',8)
    g.box((1.923,0,1.284),(.51,1.602,.119),'Taxi',c,.038,R=maty(9))
    for y in (-.158,.547):wiper(g,1.956,y,1.294,.608)
    g.box((2.183,0,.567),(.185,1.747,.46),'Taxi',c,.078)
    g.box((2.222,0,.917),(.091,.897,.302),'Rubber',DARK,.033)
    for j in range(3):
        g.box((2.274,0,.822+.096*j),(.033,.889,.029),'Chrome',CHROME,.009)
    for k in (-1,1):
        optics(g,(2.182,k*.646,1.011),k,.354,.186)
        g.box((2.22,k*.808,.857),(.094,.104,.06),'Reflector','da6915',.011)
        g.box((2.275,k*.644,.449),(.03,.178,.052),'Lens','a6a695',.01)
    g.box((2.271,0,.507),(.029,1.023,.152),'Rubber',TRIM,.01)
    g.box((-2.286,0,.474),(.227,1.68,.241),'Vinyl','414342',.044)
    g.box((-2.153,0,.683),(.361,1.601,.259),'Taxi',c,.055)
    plate(g,1,2.285,0,.599,dec.plate)
    plate(g,-1,-2.392,-.3,.814,dec.plate)
    if dec is CARGO[2] or dec is CARGO[4]:
        for x in (-1.931,-.698,.728):
            g.box((x,0,2.282),(.052,1.702,.052),'Alloy','737776')
            for k in (-1,1):g.box((x,k*.71,2.204),(.069,.066,.198),'Iron',TRIM)
        for k in (-1,1):
            p=k*.311
            for z in [2.334,2.412]:
                g.box((-.374,p,z),(3.776,.041,.06),'Alloy','adaea8')
                g.box((-.374,p,z+.021),(3.792,.044,.009),'Steel','c08c45')
        for x in np.arange(-2.168,1.39,.326):
            g.box((x,0,2.325),(.047,.601,.032),'Alloy','aaaa9e')
        for x in (-1.93,.73):
            g.box((x,0,2.451),(.078,.696,.008),'Canvas','d96b20')
            for k in (-1,1):g.box((x,.346*k,2.363),(.077,.013,.181),'Canvas','d96b20')

    # Black bumper welt and pressed cooling mask, engine bay and glazing finish.
    def arc(h,width,tip,back,m,c,r):
        u=np.linspace(-1,1,26)
        g.pipe(np.stack((tip-back*u**6,width*u,h+u*u*.006),1),r,m,c,8,True)
    arc(1.192,.852,2.216,.066,'Rubber','313235',.008)
    arc(1.204,.845,2.213,.072,'Taxi',c,.015)
    arc(1.143,.846,2.225,.063,'Chrome',CHROME,.008)
    arc(.77,.843,2.257,.068,'Rubber','35373a',.013)
    arc(.724,.84,2.28,.058,'Alloy','7c8085',.009)
    arc(.355,.823,2.26,.059,'Rubber',TRIM,.017)
    g.box((2.19,0,1.163),(.058,1.559,.049),'Taxi',c,.019)
    g.box((2.237,0,1.073),(.116,.877,.053),'Chrome','a6a8a4',.019)
    for j in (-1,1):
        g.box((2.26,j*.445,.967),(.051,.044,.236),'Alloy','9d9f9c',.012)
        g.box((2.253,j*.657,.831),(.055,.404,.099),'Vinyl',TRIM,.02)
        for r in range(18):
            y=.488+.0198*r
            g.box((2.282,j*y,.84),(.015,.019,.062),'Reflector',('d36e1a' if r>11 else 'd0ccc4') if r%3 else ('cc580b' if r>11 else '929995'),.004)
        g.box((2.264,j*.642,.484),(.048,.272,.133),'Vinyl','2d3136',.021)
        for i in range(15):
            g.box((2.29,j*(.55+.013*i),.479),(.01,.012,.075),'Reflector','c9ccc1' if i%2==1 else '94998f',.002)
        g.box((2.285,j*.684,.628),(.037,.31,.067),'Rubber','28292b',.014)
        g.box((2.31,j*.687,.63),(.01,.228,.017),'Steel','626363',.004)
        g.box((2.212,j*.818,1.004),(.053,.089,.201),'Rubber',TRIM,.024)
        g.box((2.231,j*.82,1.005),(.053,.044,.178),'Reflector','bebaa8',.01)
        stripe(g,(2.19,j*.856,1.18),(1.802,j*.869,1.272),.006,'303033','Iron')
        g.box((2.073,j*.882,.957),(.139,.017,.054),'Rubber',TRIM,.008)
        g.box((2.083,j*.892,.963),(.122,.012,.036),'Reflector','e48328',.004)
        g.box((1.703,j*.887,.898),(.258,.008,.017),'Powder',dec.ink)
        g.box((-.831,j*.891,.895),(2.721,.008,.021),'Powder',dec.ink)
        # rear lamp optic ribs and weatherstripping
        for i in range(37):
            g.box((-2.419,j*.696,.848+i*.013),(.005,.132,.003),'Reflector',TAN)
        g.box((-2.379,j*.629,1.922),(.021,.088,.034),'Iron',SILVER,.004)
        g.box((-2.384,j*.629,1.929),(.024,.074,.021),'Reflector',RED)
        g.pipe([(-2.42,j*.621,1.293),(-2.441,j*.526,1.386),(-2.451,j*.308,1.379)],.007,'Vinyl',DARK,8)
        g.box((-2.452,j*.403,1.38),(.015,.433,.013),'Rubber',TRIM)
        g.box((-2.406,j*.245,.477),(.026,.29,.046),'Vinyl','292a2d',.011)
        g.box((-2.421,j*.646,.521),(.031,.114,.054),'Reflector',RED,.012)
    g.box((-2.373,0,1.58),(.026,.009,.817),'Rubber','313132')
    for i in range(23):
        g.box((2.27,-.391+i*.035,.939),(.013,.007,.22),'Iron','42454a')
        g.box((2.289,-.417+i*.038,.499),(.017,.013,.113),'Iron','454749')
    g.tube((2.267,0,.985),(2.314,0,.985),.069,'Chrome',CHROME,26,True)
    g.tube((2.311,0,.985),(2.316,0,.985),.059,'Iron',DARK,26,True)
    for s in (-1,1):
        g.box((2.319,s*.024,.983),(.006,.02,.074),'Chrome','d8d8d8',.002,R=matx(-18))
    g.box((2.319,0,.977),(.006,.06,.012),'Chrome','c5c6c5')
    # Road tax disc in the windscreen corner
    im=Image.new('RGB',(192,156),'#e5eadb')
    d=ImageDraw.Draw(im)
    d.rectangle((4,4,188,152),outline='#226458',width=6)
    typeset(im,(14,24,164,68),'06 • 27','20554a','cond')
    typeset(im,(24,107,143,25),dec.plate,'48473c','en')
    g.picture(rect((1.797,.627,1.456),.136,.084,axis=(0,1,0),up=(-.63,0,.778)),im,'Decal')
