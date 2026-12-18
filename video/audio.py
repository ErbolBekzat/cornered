"""python3 audio.py SEED silent.mp4 final.mp4 - synthesises every sound from sim events and muxes it onto the silent video"""
import sys,subprocess,numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
from sim6 import *
from rfx_base import length,tmap
SR=48000; rg=np.random.default_rng(3); SEED=int(sys.argv[1]); D0=length(SEED)/60; D=tmap(SEED,D0)
def t(d): return np.arange(int(d*SR))/SR
def bp(x,a,b): return sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x)
def nz(d): return rg.standard_normal(int(d*SR))
def tone(f,d,dec,f2=None):
    x=t(d); ph=2*np.pi*(f*x if f2 is None else np.cumsum(f2+(f-f2)*np.exp(-x*18))/SR); return np.sin(ph)*np.exp(-x*dec)*np.minimum(1,x/.003)
def mixs(*L):
    o=np.zeros(max(len(a) for a in L)); 
    for a in L: o[:len(a)]+=a
    return o
def at(a,d): return np.concatenate([np.zeros(int(d*SR)),a])
buf=np.zeros((int((D+3)*SR),2)); wet=buf.copy()
def put(T,s,x,g,w=.25):
    i=int(T*SR); p=clamp(x,0,1)*.7+.15; L,R=np.cos(p*np.pi/2)*1.3,np.sin(p*np.pi/2)*1.3; n=min(len(s),len(buf)-i)
    v=np.stack([s[:n]*L,s[:n]*R],1)*g; buf[i:i+n]+=v; wet[i:i+n]+=v*w

def shatter(r,n=0):
    f=1. if r<35 else .55; return mixs(tone(150*f,.25,20,66*f)*.9,bp(nz(.18),900,4200)*np.exp(-t(.18)*34)*.5,*[at(tone(rg.uniform(700,1500)*f,.16,30)*.17,rg.uniform(.01,.12)) for _ in range(6)])
chime=lambda F,g=.055,d=.6,dec=7:mixs(*[at(mixs(tone(f,d,dec),tone(2*f,d*.6,dec*1.6)*.22),i*g) for i,f in enumerate(F)])
s=Sim(SEED); last={}; gn=0; gt=-1; X=.5
while s.f<int(D0*60):
    s.frame(); X=clamp(.5+(s.x-s.vw[0])*s.cz/1280,0,1)
    for T,k,a in s.ev:
        T=tmap(SEED,T)
        if T-last.get(k,-9)<{'regen':.16,'orb':.04,'hit':.05,'aggro':.6,'miss':.1,'hurt':.08,'lunge':.12,'shoot':.1,'poison':.3}.get(k,0): continue
        last[k]=T
        if k=='hit': r,cr=a; put(T,mixs(tone(250 if r<35 else 190,.13,30,120),bp(nz(.07),900,3600)*np.exp(-t(.07)*55)*.6,tone(1250,.12,28)*.12 if 'weapon' in s.eq else tone(400,.05,60)*.1,tone(880,.3,14)*.4*cr),X,.40+.15*cr)
        elif k=='hurt': put(T,mixs(tone(165,.22,16,62),bp(nz(.1),200,1100)*np.exp(-t(.1)*32)*.6),X,.36+min(.4,a*.016))
        elif k=='miss': put(T,bp(nz(.16),700,2600)*np.sin(np.pi*t(.16)/.16)**2,X,.22)
        elif k=='kill': put(T,shatter(a[0]),X,.55 if a[0]<35 else 1.,.4)
        elif k=='orb':
            gn=gn+1 if T-gt<.4 else 0; gt=T; f=520*2**([0,2,4,7,9,12,14,16][min(gn,7)]/12); put(T,mixs(tone(f,.2,20),tone(2*f,.1,35)*.2),X,.13,.5)
        elif k=='regen': put(T,tone(660,.09,36),X,.045,.3)
        elif k=='spot': put(T,chime((440,587),.07,.2,16),X,.2)
        elif k=='aggro': put(T,tone(210,.2,14,150),X,.14)
        elif k=='flee': put(T,chime((494,392,311),.08,.25,13),X,.24,.4)
        elif k=='danger': put(T,mixs(tone(92,1.2,3,70),tone(138,1.2,3,104)*.6),X,.5,.5)
        elif k=='chest': put(T,mixs(tone(190,.12,26),at(chime((587,740,880,1175)),.1)),X,.26,.5)
        elif k=='item': put(T,chime((440,554,659,880),.07),.5,.24,.5)
        elif k=='level': put(T,mixs(chime((294,370,440,587,740),.07,1.,4),tone(110,.6,6,55)),.5,.34,.5); z=s.pickT-1.05 if s.lv>2 else 11.5; [put(T+z+.3+i*.072*(1 if s.lv>2 else 1.6),tone(620,.05,70),.5,.16) for i in range(7)] if s.mode=='level' else None; [put(T+.7+i*2.65,chime((440,587,740)[:2+(i>1)],.06,.4,9),.5,.22,.5) for i in range(4)] if s.mode=='level' and s.lv==2 else None; s.mode=='level' and s.newstat and put(T+s.pickT+1.1,chime((659,880),.1,.5,7),.5,.2,.5)
        elif k=='pick': put(T,mixs(tone(587,.8,5),tone(880,.8,5)*.7,tone(130,.5,8,52)*1.1),.5,.36,.5)
        elif k=='skill' and a=='HEAL': put(T,chime((523,659,784),.07,.5,7),X,.26,.5)
        elif k=='skill' and a=='FIREBALL': put(T,mixs(bp(nz(.45),250,1500)*np.exp(-t(.45)*7),tone(300,.3,9,120)*.5),X,.42)
        elif k=='burst': put(T,mixs(tone(120,.6,7,40)*1.1,bp(nz(.4),200,2400)*np.exp(-t(.4)*10)*.8),X,.55,.4)
        elif k=='lunge': put(T,bp(nz(.22),250,1500)*np.sin(np.pi*t(.22)/.22),X,.14 if a<35 else .45)
        elif k=='wind': q=t(.7); put(T,np.sin(2*np.pi*np.cumsum(58+70*(q/.7)**2)/SR)*(q/.7)*np.minimum(1,(.7-q)/.05),X,.34)
        elif k=='slam': put(T,mixs(tone(105,.6,7,36)*1.2,bp(nz(.3),140,1500)*np.exp(-t(.3)*14)*.6),X,.34 if a<120 else .62,.4)
        elif k=='shoot': put(T,tone(380,.18,18,190),X,.17)
        elif k=='poison': put(T,tone(250,.1,30,180),X,.1)
        elif k=='death':
            put(T,mixs(tone(140,2.2,2.2,30)*1.3,bp(nz(.8),200,2600)*np.exp(-t(.8)*7)*.7),X,.95,.6); [put(T+.05+rg.uniform(0,.5),shatter(22),X,.2) for i in range(6)]
            for i,f in enumerate((392,330,262,196)): put(T+1.+i*.42,tone(f,1.4,2.6),.5,.2,.6)
        elif k=='grow': put(T,mixs(tone(110,1.4,2.6,60),tone(165,1.4,2.6,90)*.6,bp(nz(1.),80,600)*np.exp(-t(1.)*3)*.5),.5,.45,.5)
        elif k=='reborn': put(T+.6,chime((294,370,440),.12,1.,4),.5,.26,.6)
        elif k=='bossgo': put(T,mixs(tone(98,1.1,3.2),tone(147,1.1,3.2)*.6,tone(49,1.1,2.5)),.5,.5,.5)
        elif k=='roar': q=t(1.5); put(T,mixs((np.sin(2*np.pi*np.cumsum(62+24*np.sin(q*2))/SR)+.6*np.sin(2*np.pi*np.cumsum(93+36*np.sin(q*2))/SR))*np.sin(np.pi*q/1.5)**.6,bp(nz(1.2),120,900)*np.exp(-t(1.2)*3)*.5),X,.8,.5)
        elif k=='evolve':
            x_=t(3.05); u=x_/3.05; put(T,(np.sin(2*np.pi*np.cumsum(65+330*u**2.2)/SR)*u*.3+bp(nz(3.05),300,2500)*u**2*.26)*np.minimum(1,(3.05-x_)/.04),.5,.75,.4)
            for i in range(25): put(T+.75+i*.03,tone(300+26*i,.07,60),.5,.17)
            for i in range(20): put(T+2.2+i*.04,tone(260*2**(i/12),.14,26),.5,.2,.5)
        elif k=='boom': put(T,mixs(tone(130,1.6,3,36)*1.3,bp(nz(.9),120,2200)*np.exp(-t(.9)*6)*.8,*[tone(f,1.6,3)*.16 for f in (392,588,784,988)]),.5,.9,.6)
        elif k=='bossdead':
            put(T,mixs(tone(110,2.6,1.9,28)*1.5,bp(nz(1.6),100,2600)*np.exp(-t(1.6)*3)*.9),.5,1.,.6)
            for i in range(22): put(T+.15+rg.uniform(0,1.8),shatter(22 if i%3 else 60),rg.uniform(.2,.8),.24)
        elif k=='absorb': put(T,mixs(chime((294,370,440,587,740,880),.09,1.8,2.4),tone(120,1.2,4,50)),.5,.5,.6)
        elif k=='rumble':
            q=t(6.); n=sosfilt(butter(2,[28,120],'band',fs=SR,output='sos'),rg.standard_normal(len(q))); n/=n.std(); put(T,(.35*n+.6*np.sin(2*np.pi*41*q)+.4*np.sin(2*np.pi*61.7*q))*np.sin(np.pi*q/6.)**.8,.6,.6,.5)
        elif k=='eyes': put(T,mixs(tone(82,3.5,1.1),tone(123.5,3.5,1.2)*.6,tone(41,3.5,.9),tone(174.6,3.,1.5)*.3),.68,.95,.6)
        elif k=='skill': put(T,mixs(tone(140,.5,8,40)*1.2,bp(nz(.35),300,2600)*np.exp(-t(.35)*11)*.7),X,.6,.4)
        elif k=='boss':
            q=t(3.2); put(T,(np.sin(2*np.pi*49*q)+.6*np.sin(2*np.pi*73.5*q)+.35*np.sin(2*np.pi*98.6*q))*np.sin(np.pi*q/3.2)**.7,.5,.75,.5)
            for i in range(4): put(T+.7+i*.75,tone(70,.4,9,34),.5,.7)
    s.ev=[]
# echo tail
for d,g in ((.13,.5),(.27,.33),(.43,.2),(.62,.12)):
    n=int(d*SR); w=sosfilt(butter(1,2600,'low',fs=SR,output='sos'),wet,axis=0)[:,::-1]; buf[n:]+=w[:-n]*g
buf=buf[:int(D*SR)]; 
# slow automatic gain: lifts the quiet opening, holds back the busy ending
k=int(2.5*SR); m=(buf**2).mean(1); cs=np.cumsum(np.pad(m,(k//2,k-k//2),mode='reflect')); e=np.sqrt((cs[k:]-cs[:-k])/k)[:len(buf)]+1e-4
buf*=((e/np.median(e))**-.65)[:,None]
buf*=10**(-21/20)/np.sqrt((buf**2).mean()); buf=np.tanh(buf*1.1)/1.1
buf[-int(.25*SR):]*=np.linspace(1,0,int(.25*SR))[:,None]
n=len(buf); air=sosfilt(butter(2,[180,900],'band',fs=SR,output='sos'),rg.standard_normal(n)); tt=np.arange(n)/SR; air*=.0045*(1+.5*np.sin(tt*.5)+.35*np.sin(tt*.23+1))/air.std(); buf+=air[:,None]*np.minimum(1,tt/2)[:,None]
buf[-int(.5*SR):]*=np.linspace(1,0,int(.5*SR))[:,None]
wavfile.write('a.wav',SR,(buf*32000).astype(np.int16)); print('peak',abs(buf).max(),[round(20*np.log10(np.sqrt((buf[i*SR*5:(i+1)*SR*5]**2).mean())),1) for i in range(int(D//5))])
subprocess.check_call(f'ffmpeg -y -loglevel error -i {sys.argv[2]} -i a.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -movflags +faststart {sys.argv[3]}',shell=True)
