"""Hand-authored curtain walls for the waterfront in scene 22.

The colour stops describe glass coatings, reflected light and lower-floor haze.
Each panel gets a UV island with a gutter. No video file is read at export.
"""
from pathlib import Path
import json
import numpy as np
import cv2


# Low frequency irradiance adjustments, in RGB code values. Each entry
# belongs to one elevation (coating, width, roof level). Knots are equally
# spaced on that elevation, independently of the viewing camera.
LIGHT = json.loads(Path(__file__).with_name('terrace_light.json').read_text())


def sky_light(azimuth, altitude):
    bank = np.asarray(LIGHT['sky'], dtype='f')
    u = (azimuth + .65) / 1.3
    v = (.43 - altitude) / .45
    x, y = np.broadcast_arrays(u * bank.shape[1] - .5, v * bank.shape[0] - .5)
    return cv2.remap(bank, x, y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)


def rgb(value):
    return np.frombuffer(bytes.fromhex(value), np.uint8).astype('f')


def mix(a, b, t):
    return a + (b-a) * np.clip(t, 0, 1)[..., None]


def ramp(t, stops):
    keys, colors = zip(*stops)
    channels = np.stack([rgb(c) for c in colors]).T
    return np.stack([np.interp(t, keys, ch) for ch in channels], -1).astype('f')


class GlassAtlas:
    name = 'Waterfront glass'
    size = 4096
    pad = 10

    def __init__(self):
        self.pixels = np.full((self.size, self.size, 3), 127, 'uint8')
        self.heights = np.zeros(self.size, dtype=np.int32)
        self.rng = np.random.default_rng(1104)

    def place(self, panel):
        h,w = panel.shape[:2]
        pad = self.pad
        skyline=np.lib.stride_tricks.sliding_window_view(self.heights,w+2*pad)
        peaks=skyline.max(axis=1)
        i=int(peaks.argmin())
        x,y=i+pad,int(peaks[i])+pad
        if y+h+pad>self.size:
            raise ValueError('Terrace glass atlas is full')
        self.heights[i:i+w+pad*2]=y+h+pad
        tile = np.clip(panel, 0, 255).astype('uint8')
        self.pixels[y-pad:y+h+pad,x-pad:x+w+pad] = cv2.copyMakeBorder(
            tile,pad,pad,pad,pad,cv2.BORDER_REPLICATE)
        def uv(u,v):
            return ((x+.5+u*(w-1))/self.size, (y+.5+v*(h-1))/self.size)
        return uv

    def pane(self, width, top, foot, style, stops, pitch=12, detail=2.5):
        # Dimensions and level markers use the elevation drawing's scale.
        detail *= .82
        height=foot-top
        w,h=max(32,round(width*detail)),max(32,round(height*detail))
        u,v = np.meshgrid(np.linspace(0,1,w,dtype='f'),np.linspace(0,1,h,dtype='f'))
        x,y=u*width,top+height*v
        def noise(nx,ny):
            return cv2.resize(self.rng.normal(size=(ny,nx)).astype('f'),(w,h),
                              interpolation=cv2.INTER_CUBIC)
        def gauss(t):
            return np.exp(-t*t)
        def band(t,step,spread):
            return gauss(((t+step*.5)%step-step*.5)/spread)
        def area(test, color, strength=1):
            nonlocal img
            img=mix(img, rgb(color), test*strength)
        def shine(light, color='ffffff'):
            nonlocal img
            img+=np.asarray(light)[...,None]*rgb(color)
        img=ramp(y,stops)
        variation=noise(6,17)
        pane_noise=noise(max(4,int(width*.45)),int(height*.33))
        cloud=noise(5,9)
        edge=gauss((1-u)*width/.95)
        du,dv=(x+.4)%pitch,(y-top+.5)%pitch
        # A low-frequency colour change in one pane is distinct from the
        # much narrower specular response of the metal around the pane.
        if style in ('ribbon','blinds','office','night'):
            dark=style=='night'
            area(dv<pitch*.23,'664472',.23 if not dark else .11)
            shine(band(y-top,pitch,.85)*(.093 if style=='blinds' else .14),'ffdfec')
            shine(band(y-top+1,pitch,.48)*.1,'edd3f8')
            shine(-band(x,pitch*1.85,.52)*.051)
            if style in ('office','night'):
                shine(band(x,3.8,.34)*.062)
                shine((dv<1.06)*.145)
                shine(-band(y-top-2,pitch,.6)*.08)
                shine((pane_noise>.95)*.057,'ffc9ad')
            if style=='blinds':
                area((u>.18)&(u<.84)&(y<top+28)&(y>top+16),'6e386a',.21)
                shine(-.064*gauss((y-top-45)/51)*band(y-top,pitch,3.2)*variation)
                shine(.15*edge,'ffdfba')
                shine(gauss((u-.73)/.28)*gauss((v-.18)/.4)*.06,'ffb092')
            if style=='ribbon':
                shine(.036*gauss((u-.22)/.33),'977cff')
                shine(gauss((y-top-1.6)/1.2)*.15,'ffe3d7')
        elif style=='fins':
            area(du<pitch*.52,'443864',.59)
            shine(band(x,pitch,.57)*.13,'ffd4a8')
            shine(-band(y-top,44,1.1)*.075)
        elif style=='ribbed':
            shine(np.cos(x*1.14+y*.36)*.122,'fff6fb')
            shine(np.cos(y*.94-x*.33)*.069,'ffb0a2')
            shine(-band(x+y*.4,4,.53)*.042)
            area(x<width*.094,'473e72',.37)
            shine(.1*gauss((y-top)/12),'ffb48c')
        elif style in ('violet','goldwall','blue','lime','yellow','shadow'):
            if style=='goldwall':
                shine(-band(x,pitch,.82)*.39,'c8ffff')
                shine(band(x-1,pitch,.65)*.28,'ffe9a1')
                shine(-band(y+x*(.28-y*.00049),17,.91)*.26)
                shine(band(y+x*(.28-y*.00049)-1.2,17,.77)*.23,'fff3b0')
                shine(.148*gauss((y-462)/150)*gauss((u-.54)/.48),'ffdf8c')
                shine(gauss(x/3)*.22,'ffde72')
            elif style=='blue':
                area((band(x,pitch,1.15)+band(y,17.23,1.16)),'522f47',.92)
                shine(.14*band(x-1.8,pitch,.46),'ffe5b4')
                shine(.13*gauss((x-12)/38)*gauss((y-658)/79),'284f91')
            elif style=='yellow':
                shine(-band(x,pitch,.62)*.064)
                shine(-band(y-top,pitch*1.62,.63)*.062)
                shine((pane_noise>1.1)*.092,'ffffac')
                shine(gauss((x-19)/20)*gauss((y-top-30)/40)*.09,'ffffcc')
                if 63<width<67:
                    shine(-band(x+.24*(y-top),11.5,2.18)*.22,'564258')
                    shine(band(x+.24*(y-top)-3.2,11.5,1.07)*.16,'ffffbc')
            elif style=='violet':
                shine(-band(x,pitch,1.2)*.095)
                shine(-band(y-top-1,47,1.1)*.058)
                shine(band(x-1.8,pitch,.49)*.066,'ffd48c')
                shine(band(x-1,pitch,.37)*(variation>1.15)*(y>466)*.39,'fffca7')
                area((u>.13)&(u<.968)&(y<464),'ad7890',.98)
                area((y>464)&(y<490),'786494',.26)
                area((u<.4)&(y>480)&(band(y-4,26,1.2)>.35),'574e7e',.58)
            else:
                shine(-band(x,pitch,.65)*.052)
                shine(-band(y-top,pitch*1.72,.7)*.04)
                shine(.14*edge,'ffe193')
        elif style in ('prism','opal','indigo','crystal','lilac'):
            # The two mirror towers have different reflected roof lines.
            undulation=variation*1.1+pane_noise*.35
            if style=='prism':
                area(y<377-23*u,'fffcec',.94)
                shine(gauss((y-514)/23)*.043,'fffad2')
                shine(gauss((y-414)/16)*gauss((u-.93)/.18)*.13,'ffedcf')
            if style=='opal':
                k=495-8*np.floor(u*10)+undulation
                k=np.where(u>.78,414+undulation,k)
                area((y>k-4)&(u>.32),'f4acaf',.45)
                shine(-band(y-421,7,1.3)*(y>k)*(u>.76)*(y<466)*.19,'ffadb7')
                shine(-gauss((u-.8)/.02)*(y>415)*(y<472)*.08)
                area((y>579)&(u<.33)&(y<609+5*np.round(u*9)),'ffe58b',.69)
                area((y>k)&(u>.32),'cd9cbf',.71)
                area((y>k)&(u>.52)&(y<539),'f6bfc9',.46)
                area((y>610-38*u+2*variation),'705583',.47)
                shine(gauss((u-.09)/.22)*.105,'ffdd97')
                shine(-band(x,11.8,.78)*.094)
                shine(-band(y-463,114,1.12)*.20)
                shine(-band(y-463,26.5,.64)*.057)
            if style=='indigo':
                area((y>376+2*cloud)&(u>.42),'504078',.66)
                shine(band(x,11,.86)*.064)
                shine((y<382)*.16*gauss((u-.7)/.44),'ffada9')
                shine(-gauss((y-461)/2.4)*.058)
            if style=='crystal':
                shine(-band(y-464,115,1.3)*.12)
                shine(-band(y-464,23.3,.55)*.062)
                shine(-band(x,10.6,.63)*.109)
                shine(gauss((u-.93)/.21)*.18,'ffb5a2')
            if style=='lilac':
                area(y>559-43*u+undulation*2,'705a9c',.52)
                shine(-band(x,13.5,.58)*.066)
                shine((y<496)*gauss((x-6)/5)*.126,'ffc4ce')
            shine((cloud*.01+pane_noise*.006),'ffe8cb')
        elif style=='summit':
            # The cool triangular facets meet along the sloping mullion.
            area((u>.99-(y-138)*.0026),'8e83c8',.72)
            area((u>.99-(y-138)*.0013),'c1b0e5',.37)
            shine(gauss((1-u)/.44)*gauss((y-149)/86)*.30,'ffd4b1')
            shine(gauss((1-u)/.063)*gauss((y-130)/87)*.38,'ffe9b7')
            shine(-band(x,10,.64)*.024)
            shine(-gauss(x/1.65)*.13)
        elif style=='sun':
            shine(gauss((y-155)/83)*gauss((u-.4)/.71)*.41,'fffbef')
            shine(gauss((y-177)/91)*.20)
            shine(-band(x,6,.28)*.023)
        elif style=='sail':
            area(u<.144,'6c618c',.32)
            shine(-band(x,11,.61)*.056)
            area((u<.26)&(y>413),'775a8c',.31)
            shine(-band(y-432,137,1.3)*.13*(u<.26),'a2cfde')
            shine(gauss((u-.837)/.105)*.179,'ff973d')
            shine(gauss((u-.852)/.041)*.30,'ffe232')
            shine(gauss((u-.851)/.048)*gauss((y-468)/17)*.61,'fff89b')
            shine(gauss((u-.84)/.23)*gauss((y-468)/39)*.21,'fff193')
            shine(-gauss((u-.982)/.037)*.035)
            shine(gauss((u-.61)/.46)*.069,'ff7c18')
            shine(.16*gauss((u-.85)/.073)*gauss((y-527)/79),'ffdf36')
        elif style in ('east','west'):
            a=band(x,pitch,pitch*.115)+band(y-top,pitch,pitch*.103)
            area(a,'713e46' if style=='east' else 'eead55',.98)
            shine(.145*gauss((v-.43)/.4)*u,'ff9853')
            shine(-band(x,pitch,.58)*.14)
        else:
            shine(-band(x,pitch,.75)*.048)
            shine(-band(y-top,pitch*1.62,.68)*.04)
            shine(edge*.14,'ffe5a8')
        if style not in ('goldwall','blue','east','west'):
            # A second, offset reflection of stepped roofs within the window
            # grid. A shared floor level keeps highlights aligned across panes.
            deck=top+height*(.26+np.floor(u*7)*.022)
            shade=np.clip(1-abs(y-deck)/(.19*height),0,1)
            shine((pane_noise*.008+cloud*.018)*shade,'ffd6ce')
            shine((variation*.006+cloud*.008)*gauss((y-523)/178),'c4baff')
            shine((pane_noise>1.6)*(variation>.67)*band(y-top,8,1.4)*.061,'ffefc9')
            shine((pane_noise<-.85)*band(x,5.6,.62)*-.054,'d4c6ff')
        shine(variation*.002+pane_noise*.003+noise(w,h)*.004)
        shine(-gauss(x/.78)*.057)
        # Diffuse light scattered up from the harbour is strongest near the
        # waterline. The near, west-facing tower retains its deeper shadows.
        if style in ('sun','sail'):
            shine(.084*gauss((u-.22)/.27)*gauss((y-189)/95),'ffffff')
        elif style=='summit':
            shine(gauss((y-150)/173)*.041,'ffe6ff')
        elif style in ('blue','goldwall'):
            shine(.023,'ffa9cf')
            if style=='goldwall':
                shine(band(x,pitch,.91)*gauss((y-235)/325)*.105,'ffeab0')
                shine((pane_noise>.41)*band(x,pitch,.82)*.14,'ffdb77')
                shine(gauss((x-6)/3.4)*.25,'fdc04d')
                shine(-.054*gauss((y-316)/203),'ff8744')
                shine(.05*gauss((y-628)/125),'efeadd')
        elif style in ('east','west'):
            shine(u*.08,'ff8020')
            if style=='west':
                area((y>411)&(y<571),'af6d3c',.98)
                area(y>571,'bd845f',.85)
                shine(gauss((y-413)/3.2)*-.20,'ffe8c7')
            else:
                shine(.17*gauss((u-.91)/.7)*gauss((y-413)/152),'ff7140')
        else:
            scatter=np.clip((y-526)/171,0,1)
            shine(.03+scatter*.062,'abc1ff')
            shine(.016*gauss((y-609)/125),'ef9966')
            img += np.array([11,6,10],dtype='f') * np.clip((256-img)/116,.06,1.12)
            shine(.066*gauss((u-.97)/.039)*gauss(v/.46),'ffbf83')
            if style in ('blinds','ribbon','office'):
                shine((band(y-top,pitch,.72)-.05)*.102,'efdeff')
            if style in ('blinds','shadow','ribbed','lilac','yellow','ribbon','office'):
                shine(gauss((1-u)*width/1.37)*.22,'ffdfbd')
                shine(gauss((y-top)/1.42)*.083,'ffdbba')
                shine(gauss((u-.98)*width/3.56)*gauss((y-top-47)/52)*.125,'ffb35d')
                shine((pane_noise>1.75)*(variation>.4)*.038,'ffdb9c')
            if style=='blinds':
                shine(-band(y-top-2,pitch,1.48)*.105,'fdcfff')
            if style=='violet':
                shine(.065*u,'feb88b')
                shine(band(x-2,pitch,.41)*(variation>.72)*(y>465)*.14,'ffdc8d')
            if style in ('prism','opal','indigo','crystal'):
                shine(-gauss((y-468)/202)*.047,'9cc7fd')
                shine((variation>.47)*(pane_noise>.74)*.053*gauss((y-444)/34),'ffa989')
            if style=='opal':
                shine(-gauss((u-.22)/.044)*gauss((y-462)/51)*.132,'e7e4ff')
                shine(band(x+1,13,.55)*gauss((y-469)/58)*-.32,'efd9d4')
                shine(gauss((y-414)/16)*gauss((u-.93)/.18)*.13,'ffedcf')
        if style in ('sun','sail'):
            # Store HDR specular cores in a material with gain, not clipped
            # white texels. The clear parts of the glass stay unsaturated.
            if style=='sun':
                shine(gauss((y-152)/54)*.17,'ffffef')
                shine(-gauss((y-226)/69)*.054,'fff3d4')
            else:
                shine(gauss((u-.851)/.031)*gauss((y-470)/16)*.5,'ffefa3')
            img=(img+14.025)*((1/2.55)**(1/2.4))-14.025
        key = f'{style}-{width:.1f}-{top:.1f}'
        if key in LIGHT:
            knots = np.asarray(LIGHT[key], dtype='f')
            img += cv2.resize(knots, (w,h), interpolation=cv2.INTER_CUBIC)
        if style=='summit':
            shine(.105*gauss((u-.98)/.16)*gauss((y-149)/36),'ffdcc5')
        if style=='prism':
            # Occlusion in the first two lights of the curtain wall. The
            # reflected coping is broken by glints, not repeated floor rails.
            rim=15.35+.35*variation+.4*pane_noise-.6*gauss((y-515)/9)
            roofline=432+2*cloud+1.52*pane_noise
            mask=np.clip((rim-x)*1.26,0,1)*np.clip((y-roofline)/2,0,1)
            shadow=ramp(y,[(418,'df9f9d'),(434,'d393a0'),(447,'9271a0'),
                           (462,'8566a0'),(495,'8570aa'),(542,'8973ae'),(580,'75669f')])
            img=mix(img,shadow,mask*.98)
            shine(mask*(variation*.016+pane_noise*.014),'fbcdb8')
            shine(gauss((x-12.8)/1.26)*mask*.115,'ffdaaa')
            shine(gauss((y-roofline-2)/1.86)*(x<15)*.18,'ffda8f')
            area((pane_noise>.25)*(x>9)*(x<16.5)*(y>433)*(y<558),'f9c1bd',.35)
            # Fine vertical glazing bars disappear in the upper specular lobe.
            for k in range(5):
                mid=10.3+13.32*k+.16*np.sin(y*.086+k)
                opacity=(.12+.77*gauss((y-461)/52)+.27*gauss((y-541)/38))
                area(gauss((x-mid)/.87)*opacity,'624a74',.82)
                shine(gauss((x-mid-1.08)/.59)*.12,'ffc186')
            area(gauss((x-16.2)/1.04)*np.clip((y-444)/11,0,1),'5f496f',.84)
            # One continuous rail on top of both reflected light and glass.
            # Its world height is constant across the receding facade.
            beam=mix(rgb('745a94'),rgb('a17597'),u)
            img=mix(img,beam,np.clip((2.36-abs(y-460))/.71,0,1))
            shine(-gauss((y-458.08)/.49)*.053,'873570')
        if style=='opal':
            area((y>578)&(y<607+4*np.floor(u*6))&(u<.29),'ffedaf',.61)
            shine(gauss((u-.287)/.022)*gauss((y-596)/16)*.28,'ffe7a4')
        if style=='sail':
            # Golden edge with a short bright flare between two belt courses.
            shine(gauss((u-.854)/.057)*gauss((y-463)/57)*.088,'ffc200')
            shine(gauss((u-.857)/.058)*gauss((y-468)/20)*.12,'ffd74e')
            shine(-gauss((u-.87)/.152)*gauss((y-467)/39)*.11,'1515ff')
            shine(gauss((u-.98)/.035)*.082,'ffd67e')
        if style=='violet':
            shine(-band(y-489,26,.79)*.101*(u<.38)*(y>463))
            shine(-band(x-1.9,pitch,1.47)*.096*(u<.38)*(y>463))
            shine(band(x-3,pitch,.67)*.12*(u<.38)*(y>463),'ffbab3')
            shine(band(x-1,pitch,.8)*.24*(variation>.4)*(y>464),'efad82')
        if style=='shadow' and width>43 and top>410:
            shine(.076*gauss((y-667)/58),'b3c8ff')
            shine(.055*band(y-top,14,1.6)*gauss((y-513)/127)*np.clip(variation,0,1),'ffb487')
        if style=='ribbed':
            shine(-.082*band(x+.345*y,5.48,1.1),'903f7d')
            shine(gauss((y-top-23)/24)*.043,'ffb271')
        if style in ('ribbon','blinds','office'):
            shine(-.053*gauss((y-top-17)/64)*band(y-top-2,pitch,1.54),'edc4e2')
            shine(.114*gauss((y-677)/67)*gauss((u-.56)/.38),'99bbff')
            shine(.087*gauss((u-.54)/.021)*gauss((y-top-61)/39)*band(y-top,pitch,.82),'ffe3cf')
        if style=='goldwall':
            shine((pane_noise>.3)*band(x,pitch,1.3)*.23,'ffe178')
            shine(-.14*(pane_noise<.21)*band(x,pitch,.9),'765644')
            shine(.061*band(y+x*(.28-y*.00049)-1.2,17,.91),'ffe49c')
        if style=='shadow' and abs(width-72)<.1:
            shine(.092*gauss((y-633-23*u)/15),'76c3ff')
            shine(.142*gauss((u-.97)/.084),'ffe9b4')
        if style=='blinds' and abs(width-60)<.1:
            shine(-.088*gauss((y-top-21)/5)*(u<.76),'b998ba')
            shine(.063*gauss((u-.96)/.056),'ffdcaa')
        if style=='shadow' and abs(width-25)<.1:
            shine(.132*gauss((y-653)/88),'89beff')
        if style=='lilac' and top>420:
            shine(.085*gauss((y-655)/71),'a6baff')
        if style=='sail':
            shine(.094*gauss((u-.87)/.038)*gauss((y-614)/46),'ffdb77')
        if style=='fins' and abs(width-13)<.1:
            area(u<.28,'714765',.87)
            shine(.06*(u>.28),'fbdefb')
        if style=='ribbon' and top>550 and width>80:
            shine(.073*band(y-top,10.8,.74),'ffd7e7')
        # Soften just the texture at distance, while retaining a recognisable
        # grid at close range and proper geometric edges at all angles.
        sigma = {'blinds':1.05, 'ribbon':.72, 'shadow':.95, 'ribbed':.55,
                 'sun':.55, 'fins':.47, 'office':.27, 'goldwall':.24}.get(style,.38)
        return self.place(cv2.GaussianBlur(img,(0,0),sigma*detail))
