"""Four-stroke step-through runabouts. All dimensions in metres in a local, upright frame."""
import numpy as np
from math import pi, sin,cos
from PIL import Image,ImageDraw
from .mesh import maty,matx,matz,rect, tint
from .signs import typeset

TRIM='272a2a'
CHROME='c3c6c2'
SILVER='969999'
BLACK='181b1e'
PAINT=('a72a24','d9d8d0','203f5b','bdbeb5','ee9f35','313234')
LETTER=('KE 3817','HD 6066','SY 2138','MY 5968','BJ 7913','KC 3982')
RACK=('b4211a',None,'e2e4dc','2b343d',None,'e8e9df')

def shell(g,sec,mat,tone,R=None,p=(0,0,0),n=32,shape=.673):
    # variable super-ellipse swept in X. Edge loops keep the seam and silhouette.
    a=np.linspace(0,2*pi,n+1)
    cc,ss=[np.sign(v)*np.power(abs(v),shape)for v in (np.cos(a),np.sin(a))]
    w=np.array([np.stack((np.full_like(cc,x),h*cc,t+r*ss),1) for x,t,h,r in sec])
    if R is not None:w=w@R.T
    g.sheet(w+np.array(p),mat,tone)
    for i,k in [(0,-1),(-1,1)]:
        end=w[i]+np.array(p)
        g.sheet(np.stack([end,end.mean(0)+.0001*(end-end.mean(0))])[::k],mat,tone)

def oval(g,p,w,h,d,mat,c,R=None,n=24,shape=.772):
    b=np.linspace(-pi*.5+.008,pi*.5-.008,12)
    shell(g,[(w*sin(a),0,h*cos(a),d*cos(a))for a in b],mat,c,R,p,n,shape)

def wheels(g,x,k,coat):
    z=.244
    def spin(seq,mat,C,M=44):
        a=np.linspace(0,2*pi,M+1)
        g.sheet(np.stack([np.c_[x+r*np.cos(a),np.full_like(a,y),np.maximum(.0004,z+r*np.sin(a))] for y,r in seq])[::-1],mat,C)
    spin([(-.035,.132),(-.052,.149),(-.059,.192),(-.051,.224),(-.026,.242),(0,.246),(.026,.242),(.051,.224),(.059,.192),(.052,.149),(.035,.132)],'Tyre','202224')
    for j in [-1,1]:
        for u in [.015,.032]:
            spin([(j*(u-.002),.245-(u-.002)*.18),(j*u,.246-u*.18),(j*(u+.002),.245-(u+.002)*.18)],'Tyre','121213')
    for a in np.linspace(0,2*pi,55)[:-1]:
        if z+.227*sin(a)<.025:continue
        for j in (-1,1):
            p=(x+.226*cos(a),.046*j,z+.226*sin(a))
            g.box(p,(.009,.020,.012),'Rubber','171819',R=maty(90-np.rad2deg(a))@matz(j*35))
    spin([(-.04,.148),(-.047,.142),(-.046,.129),(-.028,.12),(.028,.12),(.046,.129),(.047,.142),(.04,.148)],'Alloy',SILVER)
    spin([(-.045,.146),(.045,.146)],'Steel',SILVER)
    for i in range(5):
        a=i*2*pi/5
        g.tube((x,0,z),(x+.13*cos(a),0,z+.13*sin(a)),.015,'Powder',SILVER,8)
        for b in [-.39,.39]:
            g.tube((x+.05*cos(a),0,z+.05*sin(a)),(x+.128*cos(a+b),0,z+.128*sin(a+b)),.009,'Alloy',SILVER,6)
    g.tube((x,-.065,z),(x,.065,z),.041,'Steel',SILVER,24,True)
    if k>0:
        g.tube((x,-.044,z),(x,-.048,z),.096,'Steel','81848a',32,True)
        g.tube((x,-.049,z),(x,-.053,z),.064,'Iron',TRIM,24,True)
        for j in range(24):
            a=j*2*pi/24
            v=(x+.087*cos(a),-.048,z+.087*sin(a))
            g.tube(v,np.array(v)-[0,.002,0],.0047,'Iron',BLACK,6,True)
        g.box((x-.064,-.069,z+.061),(.064,.053,.061),'Alloy','766854',.015)
    for j in (-1,1):
        g.tube((x,.091*j,z),(x,.107*j,z),.014,'Chrome',CHROME,6,True)
    # rolled mudguard
    a=np.linspace(.58 if k>0 else .36,2.95 if k>0 else 3.43,28)
    g.sheet(np.stack([np.c_[x+r*np.cos(a),np.full_like(a,y),z+r*np.sin(a)]for y,r in
        [(-.072,.256),(-.083,.263),(-.071,.284),(-.036,.299),(0,.301),(.036,.299),(.071,.284),(.083,.263),(.072,.256)]])[::-1],'Taxi' if k>0 else 'Vinyl',coat if k>0 else TRIM)

def scooter(g,index):
    coat=PAINT[index]
    for k in [-1,1]:wheels(g,.65*k,k,coat)
    # cast cradle with a rubber inset, kick stand and transmission on the left
    for k in [-1,1]:
        g.pipe([(-.66,k*.079,.24),(-.284,k*.105,.47),(-.102,k*.11,.205),(.295,k*.1,.21),(.537,k*.04,.731)],.038,'Iron',TRIM,10)
        g.tube((-.109,k*.102,.202),(-.313,k*.177,.0125),.012,'Iron',TRIM,8)
        g.box((-.308,k*.177,.007),(.069,.044,.012),'Iron','34302b',.003)
        g.tube((-.639,k*.088,.241),(-.509,k*.12,.656),.022,'Chrome',CHROME,12,True)
        for t in range(13):
            v=.274+t*.015
            p=(-.639+(v-.241)*.313,k*(.088+(v-.241)*.078),v)
            g.tube(p,np.asarray(p)+[.0015,0,.007],.033,'Steel','302b27',8)
    oval(g,(-.441,.123,.24),.332,.058,.094,'Powder','47474a')
    g.tube((-.361,.149,.247),(-.361,.192,.247),.074,'Steel',SILVER,24,True)
    for j in range(7):
        g.box((-.48,.167,.201+j*.012),(.113,.02,.005),'Iron',TRIM,.001)
    g.pipe([(-.291,0,.236),(-.232,-.11,.143),(-.416,-.162,.13),(-.717,-.157,.224)],.018,'Steel','655143',8)
    g.tube((-.414,-.158,.16),(-.843,-.158,.291),.066,'Powder','393b3c',18,True)
    g.tube((-.846,-.158,.291),(-.878,-.158,.301),.026,'Iron','161616',12,True)
    g.box((-.603,-.216,.24),(.34,.022,.08),'Steel','abadab',.01,maty(16))
    g.box((.083,0,.199),(.621,.337,.082),'Taxi',coat,.032)
    g.box((.098,0,.244),(.526,.317,.019),'Rubber',BLACK,.008)
    for j in range(14):
        g.box((.139,(j-6.5)*.021,.255),(.313,.006,.008),'Rubber','3a3a38',.0018)
    # sculpted flanks and leather seats
    shell(g,[(-.953,.636,.052,.031),(-.87,.615,.151,.081),(-.65,.578,.212,.112),(-.46,.54,.23,.16),(-.252,.462,.202,.222),(-.108,.443,.151,.21),(-.031,.29,.134,.077)],'Taxi',coat)
    shell(g,[(-.89,.72,.053,.021),(-.795,.744,.155,.051),(-.58,.744,.222,.079),(-.41,.719,.208,.05),(-.272,.688,.18,.054),(-.09,.669,.139,.053),(-.043,.658,.096,.019)],'Vinyl','262629' if index!=4 else '553c31')
    for k in (-1,1):
        g.pipe([(-.84,.093*k,.703),(-.693,.194*k,.703),(-.494,.221*k,.681),(-.263,.183*k,.641),(-.079,.127*k,.638)],.0048,'Rubber','101216',6)
        g.pipe([(-.608,k*.159,.625),(-.757,k*.215,.761),(-.937,k*.154,.769),(-.963,0,.762)],.013,'Chrome',CHROME,8)
        for j in range(4):
            g.box((-.367+.032*j,k*(.219-.003*j),.438),(.019,.008,.092),'Vinyl',TRIM,.003,maty(20))
        g.pipe([(-.825,k*.13,.569),(-.659,k*.212,.563),(-.481,.23*k,.571),(-.361,.223*k,.578)],.008,'Chrome',CHROME,6)
        oval(g,(-.898,.113*k,.612),.048,.043,.043,'Reflector','fc8718')
    oval(g,(-.916,0,.65),.057,.153,.055,'Reflector','be141e')
    g.box((-.957,0,.477),(.021,.204,.138),'Vinyl',TRIM,.01)
    im=Image.new('RGB',(340,201),'#efbc2d')
    typeset(im,(32,16,276,75),LETTER[index][:2],'181918','cond')
    typeset(im,(17,106,306,85),LETTER[index][3:],'181918','cond')
    g.picture(rect((-.969,0,.477),.186,.116,axis=(0,-1,0)),im,'Decal')
    # Tail aperture, screw heads, ribbed lens, footrest bolts and checked saddle seam
    oval(g,(-.895,0,.642),.061,.178,.076,'Vinyl','26272a')
    for j in range(-12,13):
        d=.048*np.sqrt(max(.001,1-(j/13)**2))
        x=-.917-.053*np.sqrt(1-(j/13)**2)
        g.tube((x,j*.011,.652-.7*d),(x,j*.011,.652+.7*d),.002,'Reflector','df332b',5)
    for k in (-1,1):
        g.tube((-.964,k*.067,.511),(-.974,k*.067,.511),.004,'Alloy',SILVER,8,True)
        g.box((-.256,k*.198,.279),(.14,.021,.034),'Rubber','323336',.009)
        g.pipe([(-.807,k*.14,.78),(-.594,k*.203,.79),(-.409,k*.191,.744),(-.267,k*.178,.721),(-.089,.112*k,.694)],.002,'Cloth','67645e',5)
    # fork tubes and front cowl, slit trim and turn signals
    g.tube((.665,0,.253),(.414,0,.942),.056,'Iron',TRIM,16)
    for k in (-1,1):
        g.tube((.656,k*.088,.218),(.584,k*.088,.453),.028,'Alloy',SILVER,12,True)
        g.tube((.584,k*.088,.45),(.485,k*.077,.798),.021,'Chrome',CHROME,12)
    r=maty(67)
    shell(g,[(-.358,0,.16,.043),(-.268,0,.22,.073),(-.096,0,.244,.079),(.101,0,.211,.083),(.281,0,.145,.071),(.387,0,.123,.021)],'Taxi',coat,r,(.416,0,.574))
    for k in (-1,1):
        g.pipe([(.274,.151*k,.249),(.299,.215*k,.333),(.375,.244*k,.502),(.457,.211*k,.676),(.523,.143*k,.827)],.008,'Rubber',TRIM,6)
        oval(g,(.506,.18*k,.66),.022,.034,.092,'Reflector','e98f2c',maty(12))
    g.pipe([(.313,-.306,.97),(.422,-.17,1.014),(.419,0,.988),(.422,.17,1.014),(.313,.306,.97)],.019,'Chrome',CHROME,10)
    g.tube((.475,0,.752),(.408,0,.998),.052,'Iron',BLACK,16)
    oval(g,(.481,0,.868),.047,.126,.09,'Vinyl','353839',maty(17))
    oval(g,(.438,0,.981),.127,.261,.086,'Taxi',coat)
    oval(g,(.55,0,.985),.042,.131,.076,'Chrome',CHROME)
    oval(g,(.572,0,.985),.034,.118,.061,'Reflector','c9d0c7')
    oval(g,(.351,0,1.023),.045,.139,.046,'Vinyl',BLACK,maty(29))
    oval(g,(.335,0,1.044),.022,.102,.03,'Glass','829799',maty(29))
    for k in (-1,1):
        g.tube((.335,.288*k,.974),(.292,.407*k,.965),.023,'Rubber',TRIM,10,True)
        g.pipe([(.385,.256*k,.983),(.383,.29*k,1.112),(.399,.372*k,1.177)],.007,'Chrome',CHROME,8)
        oval(g,(.403,.384*k,1.189),.032,.082,.053,'Vinyl',BLACK,matz(k*-16))
        oval(g,(.381,.379*k,1.189),.021,.073,.046,'Mirror','c2cbca',matz(k*-16))
        g.pipe([(.367,.264*k,.976),(.407,.327*k,.947),(.372,.391*k,.924)],.006,'Steel',SILVER,6)
        oval(g,(.391,.218*k,.991),.061,.041,.032,'Vinyl',TRIM)
    if RACK[index]:
        tone=RACK[index]
        g.box((-.783,0,.82),(.356,.355,.031),'Iron',BLACK,.012)
        g.box((-.779,0,.968),(.451,.473,.286),'PVC',tone,.047)
        g.box((-.78,0,1.079),(.465,.49,.064),'PVC',tone,.027)
        g.box((-.78,0,1.05),(.461,.486,.019),'Rubber',TRIM,.007)
        g.box((-1.007,0,.943),(.014,.356,.052),'Reflector', 'be2024' if index else 'f2eae1',.006)
        g.box((-1.014,0,1.043),(.02,.064,.073),'Alloy',SILVER,.005)
        if index in (0,2,5):
            im=Image.new('RGB',(400,210),'#'+tone)
            txt=('港島快送','', '金華物流','','','華記餐室')[index]
            col=('ffeacc','1d3f51')[index!=0]
            typeset(im,(13,9,374,107),txt,col,'kai')
            typeset(im,(26,137,345,52),('EXPRESS' if index!=5 else 'WAH KEE'),col,'en')
            for k in (-1,1):
                g.picture(rect((-.779,.239*k,.946),.335,.145,axis=(-k,0,0)),im,'Decal')

