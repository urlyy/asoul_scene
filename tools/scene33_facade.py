"""Store returns, brushed metal and cherry trees in 33."""
from math import pi, sin, cos, exp
import numpy as np
from scene33_street_parts import g,b,r,post,trans,gradient,panel,field,trees,contact
import record_trees

class Orchard:
    def __init__(self):
        self.points,self.faces=[],[]
    def group(self,name):
        pass
    def face(self,idx,c,shade=False):
        self.faces.append((idx,c))
    def quad(self,pts,c):
        i=len(self.points)
        self.points.extend(pts)
        self.face((i,i+1,i+2,i+3),c)
    def finish(self,name):
        pts=np.asarray(self.points)
        pts[:,1]-=.91
        pts[:,0]+=np.where(pts[:,0]>0,.086,0.)
        colors=np.zeros_like(pts)
        indices=[]
        for f,c in self.faces:
            colors[list(f)]=g.rgb(c)
            for i in range(1,len(f)-1):
                indices.extend((f[0],f[i],f[i+1]))
        if name.startswith('西侧'):
            pts[:,0]+=.249
            pts[:,1]+=1.076
            pts[:,2]*=1.36
            if '树干' in name:
                pts[:,1]+=(pts[:,1]+1.214)*.29*np.clip((2.75-pts[:,2])/1.32,0,1)
        z=pts[:,2]
        if '枝簇' in name:
            # Five quads per blossom share their receptacle. Broaden the
            # outer petals around it without widening the silhouette of the bark.
            starts=np.array([f[0] for f,c in self.faces if len(f)==4 and f[2]==f[0]+1])
            idx=starts[:,None]+np.arange(1,11)
            pts[idx]=pts[starts,None]+1.31*(pts[idx]-pts[starts,None])
            # A petal cluster is shaded by the surrounding crown, with cooler
            # indigo shade near the trunk and scattered tips in direct light.
            cloud=np.sin(pts[:,0]*10+pts[:,1]*4)*np.sin(z*13-pts[:,1]*8)
            val=1+.124*np.tanh((z-2.55)*3)-.08*(pts[:,1]+2.29)+.096*cloud
            colors*=val[:,None]*[1.103,1.352,1.161]
        elif '树干' in name:
            value=.96+.06*np.sin(pts[:,0]*61+2*np.sin(z*4))+.052*np.cos(pts[:,1]*79)
            colors=(colors*[1.14,1.15,1.17]+[1,2,4])*value[:,None]
        else:
            colors*=[1.95,1.79,1.51]
        g.groups['33 '+name,'Paint']=(list(pts@g.frame[0].T+g.frame[1]),list(colors),[],indices)
        self.points,self.faces=[],[]

def joinery(x,y,z):
    for s in [-1,1]:
        a=x+.051*s
        for h in [-.074,.074]:
            r((a,y,z+h),(a,y-.052,z+h),.012,'7d8694')
        post(a,y-.052,z-.097,.194,.014,'a0a3b1',12)
        post(a-.006,y-.064,z-.078,.154,.003,'d7d6d7',6)

def build():
    g.group('33 门廊与侧门')
    for x,w,h in ((4.913,2.548,4.204),(8.048,3.708,4.323),(-4.076,.943,4.231),(-5.062,1.293,4.315)):
        b(x,.512,h/2,w,1.061,h,'393d4c')
    # Rounded service column built from curved sheets with separated seams.
    for a,c,radius in ((.014,2.902,1.126),(2.903,3.153,1.092),(3.154,4.178,1.153)):
        for j in range(6):
            def p(t,h):
                angle=(j+t)/6*1.996-1.016
                return (-4.012+.631*radius*sin(angle),.799-.925*radius*cos(angle),h)
            for k in range(7):
                u,v=k/7,(k+1)/7
                def color(t):
                    x=(j+t)/6
                    return g.rgb('504f57')*(.62+.38*x+.37*exp(-((x-.78)/.16)**2))
                cu,cv=color(u),color(v)
                if k==0:cu*=.61
                if k==6:cv*=1.21
                g.face([p(u,a),p(v,a),p(v,c),p(u,c)],[cu*.72,cv*.72,cv,cu])
            for z in (a,c):
                g.face([p(0,z),p(1,z),(-4.012,.799,z)],'35343c')
    # Two panes, a black louvred jamb and the cyan fascia above the entrance.
    b(-5.135,-.088,1.201,1.254,.279,2.403,'242537')
    def smoked(x,h):
        light=exp(-((h-2.007)*4)**2-((x+4.84)/.129)**2)
        return g.rgb('242137')+np.array((19,25,36))*h/2.42+np.array((21,23,31))*light
    for i in range(2):
        x=-5.384+.553*i
        field(x,-.241,1.161,.531,2.292,smoked,12,23)
        b(x,-.267,.328,.532,.047,.622,'773642')
        gradient(x,-.292,.31,.528,.383,'4a2831','7c3b45')
        b(x,-.27,1.036,.537,.063,.106,'783740')
        gradient(x,-.303,1.051,.528,.078,'69323b','ac6868')
    for x in (-5.677,-5.108,-4.537):
        b(x,-.244,1.193,.064,.211,2.338,'171724')
        gradient(x,-.351,1.193,.056,2.313,'201e2c','2b2b38')
    for z in (.961,1.134):
        r((-5.176,-.252,z),(-5.176,-.382,z),.013,'191823')
        b(-5.176,-.396,z,.032,.046,.042,'e7dcae')
    post(-5.176,-.385,.954,.193,.016,'111221',12)
    for side,x in ((-1,-5.806),(1,-4.464)):
        b(x,-.144,2.073,.209,.361,4.161,'282736')
        for j in range(17):
            b(x,-.324,.069+j*.139,.2,.067,.131,'31303b')
            gradient(x,-.36,.07+j*.139,.183,.125,'2a2933','3c3a43')
        for j in range(30):
            b(x-side*.082,-.364,.11471+j*.07613,.028,.019,.022,'191a26')
    b(-5.13,-.168,2.527,1.513,.361,.407,'1a1b29')
    for j in range(6):
        b(-5.13,-.334,2.348+j*.054,1.241,.068,.037,'23212e')
    for y,z,w,t,h,c in ((-.301,2.663,1.619,.163,.088,'161722'),
                        (-.361,2.725,1.637,.241,.041,'60616d'),
                        (-.337,2.758,1.621,.217,.03,'292a38')):
        b(-5.147,y,z,w,t,h,c)
    gradient(-5.143,-.315,3.183,1.489,.839,'296292','428dc2')
    b(-5.143,-.128,3.177,1.52,.347,.886,'213f5a')
    b(-5.157,-.137,3.992,1.592,.338,.739,'3c3d4b')
    for j in range(8):
        b(-5.126,-.323,3.634+.089*j,1.374,.062,.059,'545263')
    # Two smoked glass leaves and satin aluminium pulls. No gold mullions.
    x=4.959
    for sign in (-1,1):
        u=x+sign*.531
        def glass(a,h):
            f=exp(-((a-x-.06)/.79)**2)
            sky=exp(-((h-1.879)/.231)**2-((a-x-.18)/.519)**2)
            stile=exp(-((abs(a-x)-.055)/.064)**2)
            edge=exp(-((abs(a-x)-1.023)/.061)**2)
            reflection=exp(-((a-x-.223*h+.215)/.191)**2-((h-1.56)/.486)**2)
            return (g.rgb('20212c')+np.array([5,5,6])*f+np.array([4,4,8])*h/2.1
                    +np.array([20,22,26])*sky+np.array([8,11,19])*reflection
                    +np.array([22,23,23])*stile+np.array([12,11,17])*edge)
        field(u,-.136,1.087,1.038,2.012,glass,25,32)
        b(x+sign*1.117,-.097,1.106,.142,.254,2.22,'515363')
        b(x+sign*.018,-.126,1.071,.034,.072,2.07,'404657')
        gradient(x+sign*.029,-.164,1.073,.008,2.057,'787b89','414860')
        gradient(x+sign*1.057,-.226,1.106,.012,2.203,'898696','555b71')
    b(x,-.154,.029,2.218,.322,.057,'808391')
    b(x,-.142,.079,2.153,.061,.018,'b1aab5')
    b(x,-.277,.061,2.204,.064,.011,'d1d0d6')
    joinery(x,-.161,1.021)
    panel(4.411,-.151,1.479,.74,1.016,'侧门图案')
    b(x,-.138,2.159,2.396,.294,.131,'363a48')
    for j in range(8):
        z=2.277+.137*j
        b(x,-.12,z,2.397,.321,.105,'474e60')
        gradient(x,-.291,z,2.383,.099,'36394a','636778')
    for j in range(10):
        b(x,-.075,3.353+.084*j,2.485,.24,.079,'6a3840')
    x=7.912
    b(x,-.098,1.378,3.602,.242,2.693,'232941')
    for j in range(6):
        a=x+(j-2.5)*.576
        gradient(a,-.237,1.285,.538,2.411,'151d32','2a3a59')
        b(a-.283,-.183,1.301,.049,.163,2.515,'40465e')
        if j in (1,2):
            panel(a,-.254,1.721,.442,.661,'沿街海报'+str(3-j),'5d7397')
    joinery(x,-.269,1.007)
    for i in range(13):
        a,c=i*pi/26,(i+1)*pi/26
        def q(t,s):return (x+s*1.835,-.114-.835*sin(t),2.327+.832*cos(t))
        g.face([q(a,-1),q(c,-1),q(c,1),q(a,1)],g.rgb('354461')*(1.19-.03*i))
        for s in (-1,1):g.face([q(a,s),q(c,s),(x+s*1.817,-.114,2.327)],'323a56')
    b(x,-.916,2.269,3.692,.114,.154,'23344c')
    gradient(x,-.976,2.313,3.688,.023,'8295a7','434e70')
    b(x,-.253,2.106,3.559,.157,.093,'2a3858')
    gradient(x,-.34,2.145,3.54,.014,'516779','8295a7')
    for x,d in ((2.806,-2.29),(-4.601,-1.214)):
        contact(x,d,.619,.483,depth=.67)
        trees.append((47.7+x,-28+d,.855))
        b(x,d,.002,.513,.529,.006,'24232d')
        for s in (-1,1):
            b(x+.267*s,d,.004,.028,.561,.009,'353748')
            b(x,d+.269*s,.004,.51,.027,.009,'343846')
    contact(5.372,-2.29,1.334,.494)
    b(5.372,-2.29,.017,1.74,.558,.043,'878694')
    b(5.372,-2.29,.04,1.686,.497,.018,'383534')
    record_trees.build(Orchard())
