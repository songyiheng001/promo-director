"""短样的本地物件拟音。每个接触独立激发，不循环音频。"""
import numpy as np
import scipy.signal as sp
SR=48000
pi=np.pi
def axis(d):return np.arange(round(d*SR))/SR
def norm(x):return x/(np.max(abs(x))+1e-10)
def window(t,d,a=.01,b=.04):
    return np.sin(.5*pi*np.clip(t/a,0,1))**2*np.sin(.5*pi*np.clip((d-t)/b,0,1))**2
def noise(r,t,l,h):
    return norm(sp.sosfilt(sp.butter(2,[l,h],fs=SR,btype='bandpass',output='sos'),r.standard_normal(len(t))))
def add(x,offset,y,g=1):
    k=round(SR*offset); n=min(len(y),len(x)-k)
    if n>0:x[k:k+n]+=y[:n]*g
def modal(r,freqs,tau=.08,spread=.02):
    t=axis(tau*5)
    y=0
    for i,f in enumerate(freqs):
        f*=r.uniform(1-spread,1+spread)
        y+=np.sin(2*pi*f*t)*np.exp(-t*(1+.32*i)/tau)/(1+.52*i)
    return norm(y)*np.minimum(t/.0009,1)
def tick(r,f,tail,bright=1):
    t=axis(tail*5)
    a=noise(r,t,300,bright*8700)*np.exp(-t*3/tail)
    return norm(modal(r,[f,f*1.74,f*2.88],tail)+a*.83)
def granules(r,n,density,base,decay):
    y=np.zeros(round(n*SR))
    for at in r.uniform(0,n,int(n*density)):
        tau=r.uniform(.25,1.4)*decay
        t=axis(5*tau);f=r.uniform(.55,1.7)*base
        a=(np.sin(2*pi*f*t)+.72*r.normal(size=len(t)))*np.exp(-t/tau)
        add(y,at,a,r.uniform(.05,1)**2)
    return norm(y)
def friction(r,d,kind):
    t=axis(d)
    lo,hi,hz,den,crack={'silk':(380,4350,16,235,.23),'brush':(980,8300,32,540,.24),
        'paper':(560,6400,48,210,.65),'lettuce':(670,9100,34,280,1.15),
        'pen':(1200,5900,23,310,.55),'slice':(320,5200,66,360,.72)}[kind]
    pulses=np.interp(t,np.linspace(0,d,max(5,round(d*hz))),r.uniform(.12,1,max(5,round(d*hz))))
    x=noise(r,t,lo,hi)*(.26+pulses)+crack*granules(r,d,den,hi*.5,.002)
    return norm(x*(.34+pulses)*window(t,d,d*.21,d*.39))
EFFECTS='silk brush shutter heel clasp paper pen key glass fork bowl lettuce slice chop mouse tag scan confirm bird pour fizz leaves motor latch pulse'.split()
def sound(r,kind,d):
    if kind=='silk':
        t=axis(d)
        return norm((.6*friction(r,d,'silk')+.7*noise(r,t,170,1500)*window(t,d,d*.5,d*.5))*(.77+.23*np.cos(2*pi*(20*t+55*t*t))))
    if kind=='brush':
        t=axis(d)
        return norm((.43*friction(r,d,'brush')+.53*granules(r,d,1050,1890,.001))*window(t,d,d*.38,d*.43))
    if kind=='pen':
        t=axis(d);pen=friction(r,d,'pen')
        f0=r.uniform(1450,2200)
        grain=sp.lfilter([1],[1,-1.92*np.cos(2*pi*f0/SR),.96**2],pen)
        return norm((pen*.42+norm(grain)*.78)*(.09+.91*np.sin(pi*t*r.uniform(8,12))**4))
    if kind=='lettuce':
        t=axis(d);x=.105*friction(r,d,'lettuce')
        for i in range(int(10+d*36)):
            k=r.uniform(0,.84*d)
            tau=r.uniform(.005,.049)
            # 叶片折裂的脆响，若干团错开的窄带爆裂和轻微汁水声
            z=axis(tau)
            f0=r.uniform(490,3400)
            gain=r.uniform(.12,1)**1.6
            a=np.sin(2*pi*f0*(z+z*z*17))*np.exp(-z*6/tau)
            add(x,k,noise(r,z,600,10300)*np.exp(-z*3/tau)+a*.30,gain)
        return norm(x*window(t,d,.015,d*.18))
    x=np.zeros(round(SR*d))
    def lay(t,y,v=1):add(x,t,y,v)
    if kind=='shutter':
        for at,f,v,dt in [(0,1240,.6,.008),(.012,275,.94,.017),(.027,2160,.65,.009),(.081,650,.49,.01),(.106,472,.7,.018),(.125,3100,.32,.006)]:
            lay(at,tick(r,f,dt*.50),v*.71)
            lay(at,noise(r,axis(.026),1800,11700)*np.exp(-axis(.026)*165),v)
        lay(.026,granules(r,.12,1200,2600,.0016),.67)
    elif kind=='heel':
        lay(0,tick(r,465,.025,.66))
        lay(.006,modal(r,[118,189,302],.058),.69)
        lay(.067,tick(r,253,.019,.49),.46)
    elif kind in ('clasp','key','mouse'):
        f={'clasp':2750,'key':780,'mouse':1470}[kind]*r.uniform(.88,1.08)
        lay(0,tick(r,f,.0027),.68)
        lay(.001,noise(r,axis(.014),1600,9800)*np.exp(-axis(.014)*320),.62)
        lay(.003,tick(r,425,.008,.55),.46)
        lay(r.uniform(.046,.082),tick(r,f*1.35,.0024),.47)
        if kind=='clasp':lay(.015,modal(r,[3560,5715,7910],.052),.21)
    elif kind=='paper':
        lay(0,friction(r,d,'paper'),.29)
        for k in sorted(r.uniform(.035,.53,11)):
            lay(d*k,granules(r,.043,670,1760,.0017),r.uniform(.12,.38))
        z=axis(d*.47)
        lay(.09*d,noise(r,z,210,690)*window(z,d*.47,d*.19,d*.17),.22)
        lay(.18*d,friction(r,d*.41,'silk'),.51)
        lay(.67*d,tick(r,267,.014,.36),.21)
        lay(.5*d,friction(r,.37*d,'paper'),.29)
    elif kind in ('glass','fork','bowl'):
        f={'glass':[1251,2630,4310,6611],'fork':[1866,3142,5711,8388],'bowl':[711,1495,2417,3333]}[kind]
        lay(0,tick(r,561,.009),.94)
        lay(.001,modal(r,f,.32 if kind=='glass' else .046,.009),.29)
        if kind=='fork':
            lay(.046,friction(r,.174,'pen'),.26)
            lay(.213,modal(r,f,.053),.21)
    elif kind in ('slice','chop'):
        lay(.001,tick(r,r.uniform(174,251),.022,.48),1)
        lay(.002,modal(r,[135,408,860],.037),.69)
        lay(.0003,tick(r,1880,.008),.5)
        lay(.003,sound(r,'lettuce',min(.175,d*.64)),.56)
        if kind=='slice':
            lay(.075,granules(r,.132,270,1100,.0028),.41)
    elif kind=='pour':
        t=axis(d)
        x=noise(r,t,260,5000)*.24
        for off in r.uniform(0,d,int(420*d)):
            f=r.uniform(450,2450);z=axis(.038)
            y=np.sin(2*pi*f*z*(1+z*r.uniform(1,6)))*np.exp(-z*r.uniform(105,265))
            lay(off,y,r.uniform(.04,.36))
        x*=window(t,d,d*.12,d*.25)
    elif kind in ('leaves','fizz'):
        t=axis(d)
        x=(.22*noise(r,t,180 if kind=='leaves' else 1800,10500)+granules(r,d,570,2400 if kind=='leaves' else 4600,.002))*window(t,d,d*.23,d*.45)
    elif kind=='motor':
        t=axis(d);v=t/d
        phi=2*pi*np.cumsum(72+108*v*v*(3-2*v))/SR
        x=(.42*noise(r,t,63,1300)+.65*np.sin(phi)+.3*np.sin(2*phi)+.18*np.sin(4*phi))*window(t,d,d*.31,d*.27)
    elif kind=='latch':
        lay(0,tick(r,430,.018),.83);lay(.041,tick(r,948,.012),.53);lay(.052,modal(r,[201,366,1270],.043),.45)
    elif kind=='pulse':
        t=axis(d)
        x=(np.sin(2*pi*(60*t+1.6*(1-np.exp(-t*50))))+.24*noise(r,t,78,540))*np.exp(-5*t/d)
    elif kind=='bird':
        # 远处单次自然环境声
        z=axis(.18);f=r.uniform(2510,2840)
        y=np.sin(2*pi*(z*f-4200*z*z+12000*z**3))*window(z,.18,.038,.138)
        lay(.01,y,.7);lay(.196,y[::-1],.18)
    elif kind=='tag':
        lay(0,modal(r,[870,1390],.033),.68)
        lay(.003,tick(r,1850,.005),.27)
    elif kind=='scan':
        lay(0,friction(r,d*.83,'pen'),.13)
        for j in range(3):lay(j*d*.27,tick(r,920+j*570,.008),.62-.11*j)
    elif kind=='confirm':
        lay(0,modal(r,[1108,2215,3902],.165,0),.65)
        lay(.002,modal(r,[554,1662],.112,0),.48)
    else:raise ValueError('未定义拟音 '+kind)
    return norm(x)*window(axis(d),d,.00045,.025)
# 连续空间底声与近景接触分离，宽度由左右独立的漫反射控制。
ROOMS={
 'car':(43,360,82,1.4),'studio':(82,1640,114,.39),'office':(115,1150,194,.32),
 'suite':(62,690,91,2.6),'kitchen':(71,1200,156,.55),'digital':(138,640,305,.27),
 'street':(61,1450,107,.19),'outside':(135,2900,408,.46),'room':(86,847,137,.33),
 'machine':(54,980,99,3.6),'coast':(94,2490,196,.18)}
def bed(r,kind,d):
    lo,hi,mid,rate=ROOMS[kind]
    t=axis(d);p=r.uniform(0,6)
    texture=.85+.09*np.sin(2*pi*rate*t+p)+.07*np.sin(t*2.8-.45)
    if kind=='coast':texture*=.58+.38*np.sin(2*pi*t*.153)
    if kind=='car':
        rev=mid+24*np.sin(t*1.13-.6)+8*t/max(1,d)
        phase=2*pi*np.cumsum(rev)/SR
        focus=.14*np.sin(phase)+.064*np.sin(2*phase)+.026*np.sin(phase*3)
    elif kind in ('suite','office','kitchen','digital','studio'):
        phase=2*pi*mid*t+p
        focus=(.054*np.sin(phase)+.028*np.sin(2*phase+.26)+.015*np.sin(3*phase))*texture
        if kind=='suite':focus+=.24*noise(r,t,54,245)*(.8+.2*np.sin(2*pi*3.1*t))
        if kind=='office':focus+=noise(r,t,214,552)*.38*np.sin(t*3+p)**2
    else:
        focus=noise(r,t,mid*.79,mid*1.19)*.38
    diffuse=noise(r,t,lo,hi)*.34
    x=np.array([(diffuse+focus+.24*noise(r,t,lo,hi)+.042*noise(r,t,hi,hi*2.4))*texture for j in range(2)]).T
    return x


