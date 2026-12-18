"""python3 render3.py SEED out.mp4 [--stills 1,5]   world is pre-drawn once, then filmed by a moving camera"""
import sys,math,random,subprocess,os
import numpy as np, cv2, cairocffi as C
from multiprocessing import Process
from render import rr,poly,mul,mix,back,ease,text,icon,INK
from sim6 import *
cv2.setNumThreads(1); W,H=VW,VH; SC=2; WS=2.5; TL=50; W1=(1,1,1)
REGC=[(.115,.245,.215),(.075,.165,.185),(.225,.175,.285)]
def ngon(n,r,a=0): return [(r*math.cos(a+i*math.tau/n),r*math.sin(a+i*math.tau/n)) for i in range(n)]
def starp(r,n=5,k=.5): return [(r*(1 if i%2==0 else k)*math.cos(i*math.pi/n-math.pi/2),r*(1 if i%2==0 else k)*math.sin(i*math.pi/n-math.pi/2)) for i in range(2*n)]
def world():
    if os.path.exists('world6_2k.npy'): return np.load('world6_2k.npy')
    w,h=int(WW*WS),int(WH*WS); im=np.zeros((h,w,4),np.uint8); s=C.ImageSurface.create_for_data(im,C.FORMAT_ARGB32,w,h); c=C.Context(s); c.scale(WS,WS); c.set_source_rgb(.07,.1,.14); c.paint(); R=random.Random(3)
    for j in range(WH//TL):
        for i in range(WW//TL):
            x,y=i*TL,j*TL; g=region(x+25,y+25); v=.014*((i*7+j*13)%5); co=REGC[g]; c.rectangle(x,y,TL,TL); c.set_source_rgb(*mul(co,.88)); c.fill(); c.set_source_rgb(co[0]+v*.8,co[1]+v*1.3,co[2]+v*1.2); rr(c,x+1.5,y+1.5,TL-3,TL-3,6); c.fill()
    for k,x,y,z,q in sorted(DECOR,key=lambda d:d[2]):
        c.save(); c.translate(x,y); c.scale(z,z); r=random.Random(q); c.set_line_join(C.LINE_JOIN_ROUND)
        if k=='tuft':
            if region(x,y)==0 and q<.22:
                fc=[(1,.75,.85),(1,.88,.5),(.75,.85,1)][int(q*1000)%3]
                for a in range(5): c.arc(16+4.2*math.cos(a*1.257),-4+4.2*math.sin(a*1.257),3.4,0,7); c.set_source_rgba(*fc,.8); c.fill()
                c.arc(16,-4,2.6,0,7); c.set_source_rgb(1,.95,.75); c.fill()
            for a in (-.5,0,.5): poly(c,[(a*14-3,0),(a*14+3,0),(a*24,-13-4*(a==0))]); c.set_source_rgb(*((.22,.46,.36) if region(x,y)==0 else (.14,.33,.32) if region(x,y)==1 else (.36,.29,.44))); c.fill()
        elif k=='tree':
            P=ngon(6,38,q*2); c.save(); c.translate(7,11); poly(c,P); c.set_source_rgba(.02,.04,.08,.45); c.fill(); c.restore()
            for rr_,co in ((38,(.10,.30,.27)),(28,(.14,.39,.33)),(16,(.20,.49,.39))): poly(c,ngon(6,rr_,q*2)); c.set_source_rgb(*co); c.fill()
        else:
            P=[(a*(1+.0*R.random()),b) for a,b in ngon(7,30,q*3)]; P=[(a*r.uniform(.8,1.15),b*r.uniform(.75,1.)) for a,b in P]; c.save(); c.translate(6,10); poly(c,P); c.set_source_rgba(.02,.03,.08,.45); c.fill(); c.restore()
            poly(c,P); c.set_source_rgb(.40,.36,.54); c.fill(); poly(c,[(a*.62-4,b*.6-6) for a,b in P]); c.set_source_rgb(.53,.48,.68); c.fill()
        c.restore()
    s.flush(); im=im[:,:,:3].copy(); np.save('world6_2k.npy',im); return im
MS,MX,MY,MW,MH=.12,-9000,-8000,36000,20500
def macro():
    if os.path.exists('macro.npy'): return np.load('macro.npy')
    w,h=int(MW*MS),int(MH*MS); im=np.zeros((h,w,4),np.uint8); s=C.ImageSurface.create_for_data(im,C.FORMAT_ARGB32,w,h); c=C.Context(s); c.scale(MS,MS); c.translate(-MX,-MY); c.set_source_rgb(.03,.03,.07); c.paint(); R=random.Random(11)
    P=[(-5200,1200,(.36,.30,.16)),(-3000,-3600,(.30,.44,.56)),(2600,-3200,(.34,.22,.46)),(1800,5900,(.46,.18,.13)),(-4600,5800,(.16,.34,.30)),(7600,-3400,(.26,.42,.52)),(7900,1500,(.40,.16,.24)),(7300,6200,(.42,.33,.15)),(12500,-4500,(.20,.10,.26)),(12300,2500,(.16,.08,.22)),(12600,8000,(.20,.09,.16))]
    S=250
    for j in range(MH//S):
        for i in range(MW//S):
            x,y=MX+i*S+S/2,MY+j*S+S/2; q=min(P,key=lambda p:math.hypot(p[0]-x+500*math.sin(y/900),p[1]-y+500*math.sin(x/1100))); f=clamp(1.15-max(0,x-5000)/8600,.0,1)*clamp(1.25-math.hypot(min(0,x),max(0,abs(y-1500)-1500))/7500,.25,1)*(.82+.07*((i*7+j*13)%5)); rr(c,x-S/2+14,y-S/2+14,S-28,S-28,34); c.set_source_rgb(*mul(q[2],f)); c.fill()
    for px,py,co in P[:8]:                                  # every land has its own sleeping giant
        for _ in range(60):
            a,d=R.uniform(0,6.28),R.uniform(300,2000); x,y=px+d*math.cos(a),py+d*math.sin(a)
            if -300<x<WW+300 and -300<y<WH+300: continue
            poly(c,[(x+u,y+v) for u,v in ngon(R.choice([3,5,6,7]),R.uniform(50,110),a)]); c.set_source_rgb(*mul(co,1.45)); c.fill()
        n=R.choice([5,6,7,8]); rr_=R.uniform(330,480); c.set_line_join(C.LINE_JOIN_ROUND)
        if not(-400<px<WW+400 and -400<py<WH+400):
            poly(c,[(px+u,py+v) for u,v in ngon(n,rr_,R.random())]); c.set_source_rgb(*mix(mul(co,2.2),W1,.5)); c.set_line_width(60); c.stroke_preserve(); c.set_source_rgb(*mul(co,2.1)); c.fill(); c.set_source_rgb(*INK)
            for sg in (-1,1): c.rectangle(px+sg*rr_*.3-rr_*.12,py-rr_*.06,rr_*.24,rr_*.09); c.fill()
    s.flush(); im=im[:,:,:3].copy(); np.save('macro.npy',im); return im
def shp(k,r):
    if k in('tri','elite','stalker','boss'): return [(r*1.15,0),(r*math.cos(2.35),r*math.sin(2.35)),(r*math.cos(2.35),-r*math.sin(2.35))]
    return ngon(6 if k=='hex' else 5 if k in('swarm','spit') else 8 if k=='guard' else 18,r)
def enemy(c,s,e,shadow=False):
    K=KIND[e['k']]; k=e['k']; r=e['r']; aim=k in('tri','elite','stalker','boss'); u=math.sin(math.pi*(1-e['an']))*10 if e['an']>0 else 0
    A=e['at']; wk=A['t']/A['w'] if A and A['ph']=='wind' else 0; go=A and A['ph']=='go' and A['ty'] in('lunge','charge'); big=k in BIG; rage=k=='boss' and e['hp']<e['m']*.36
    c.save(); c.translate(e['x']+(4+r*.05 if shadow else 0)+math.sin(s.V*90)*wk*(1.5+r*.02),e['y']+(6+r*.07 if shadow else 0)); c.set_line_join(C.LINE_JOIN_ROUND); c.save(); c.rotate(e['a'] if aim else e['rot'])
    if aim: c.scale(1.22 if go else 1-.14*wk,.86 if go else 1+.1*wk)
    elif A: c.scale(1+.16*wk,1+.16*wk)
    def body():
        if k=='circ': c.new_sub_path(); c.arc(0,0,r,0,6.2832)
        else: poly(c,shp(k,r))
    if shadow: body(); c.set_source_rgba(.02,.02,.08,.45); c.fill(); c.restore(); c.restore(); return
    if k=='guard':
        for i in range(8): a=i*math.pi/4+.39; poly(c,[(r*1.42*math.cos(a),r*1.42*math.sin(a)),(r*.9*math.cos(a-.2),r*.9*math.sin(a-.2)),(r*.9*math.cos(a+.2),r*.9*math.sin(a+.2))]); c.set_source_rgb(*W1); c.set_line_width(5); c.stroke_preserve(); c.set_source_rgb(.18,.50,.36); c.fill()
    if k=='spit':
        for i in range(5): a=i*math.tau/5+.63; c.arc(r*.95*math.cos(a),r*.95*math.sin(a),r*.36,0,7); c.set_source_rgb(*W1); c.set_line_width(4); c.stroke_preserve(); c.set_source_rgb(.52,.80,.36); c.fill()
    if k in('elite','stalker','boss'):
        for sg in (-1,1): poly(c,[(r*.1,sg*r*.45),(-r*.25,sg*r*.62),(r*.25,sg*r*1.15)]); c.set_source_rgb(*W1); c.set_line_width(r*.1); c.stroke_preserve(); c.set_source_rgb(*mul(K['col'],.75)); c.fill()
    body(); c.set_source_rgb(*W1); c.set_line_width(4.5 if r<40 else r*.13); c.stroke_preserve(); c.set_source_rgb(*(W1 if e['fl']>.03 or (wk>.55 and int(s.V*16)%2) else mix(K['col'],(1,.15,.2),.35+.25*math.sin(s.V*9)) if rage else K['col'])); c.fill()
    if k=='boss' and e['hp']<e['m']*.97:          # the body cracks as it loses health
        g=random.Random(4); c.save(); poly(c,shp(k,r)); c.clip(); c.set_source_rgba(*INK,.8); c.set_line_width(5)
        for i in range(int((1-e['hp']/e['m'])*15)+1):
            a=g.uniform(0,6.28); x,y=-r*.1+g.uniform(-.2,.2)*r,g.uniform(-.2,.2)*r; c.move_to(x,y)
            for j in range(4): a+=g.uniform(-.7,.7); x+=math.cos(a)*r*.24; y+=math.sin(a)*r*.24; c.line_to(x,y)
            c.stroke()
        c.restore()
    if aim: P=shp(k,r); poly(c,[P[0],P[1],(-r*.71,0)]); c.set_source_rgba(0,0,.1,.16); c.fill()
    if k in('hex','guard'): poly(c,shp(k,r*.62)); c.set_source_rgba(0,0,.15,.2); c.fill()
    c.set_source_rgb(*INK)
    if aim:
        if e.get('fear') and r<=35: c.arc(r*.2,0,r*.3,0,7); c.set_source_rgb(1,1,1); c.fill(); c.set_source_rgb(*INK); c.arc(r*.08,0,r*.12,0,7); c.fill()
        elif r>35:
            for sg in (-1,1): c.save(); c.translate(r*.2,sg*r*.2); c.rotate(sg*.45); c.rectangle(-r*.14,-r*.075,r*.28,r*.15); c.fill(); c.restore()
            if k=='elite': c.set_line_width(2.6); c.set_source_rgb(1,1,1); c.move_to(-r*.1,-r*.55); c.line_to(-r*.4,-r*.1); c.move_to(-r*.38,-r*.4); c.line_to(-r*.14,-r*.26); c.stroke()
        else: c.arc(r*.24,0,r*.2,0,7); c.fill()
        c.restore()
    else:
        c.restore(); c.set_source_rgb(*INK); a=e['a'] if e['st']!='chase' else math.atan2(s.y-e['y'],s.x-e['x']); ex,ey=math.cos(a)*r*.22,math.sin(a)*r*.18
        for sg in (-1,1):
            c.rectangle(ex+sg*r*.26-r*.09,ey-r*(.2 if k!='guard' else .1),r*.18,r*(.4 if k!='guard' else .2)); c.fill()
        if k=='spit': c.new_sub_path(); c.arc(ex,ey+r*.36,r*(.1+.16*wk),0,7); c.fill()
    c.restore()
def label(c,s,e,z):
    if not e['vis'] or s.V-(s.endV or 1e9)>REVEAL: return
    if e['k'] in BIG and s.tg is e and s.st=='fight': return
    r=e['r']; k=1/z*1.25; y=e['y']-r-20*k; d=e['lv']-s.lv; col=(1,.4,.45) if d>=3 else GOLD if d>=1 else (.86,.92,1)
    text(c,'Lv %d'%e['lv'],e['x'],y-(10*k if e['hp']<e['m']-.5 else 0),19*k*(1 if r<40 else 1.35 if r<100 else 1.7),col,1,out=4*k)
    if e['hp']<e['m']-.5: w=46*k*(1 if r<40 else 2); rr(c,e['x']-w/2-2,y-2,w+4,7*k+4,5); c.set_source_rgb(*INK); c.fill(); rr(c,e['x']-w/2,y,max(5,w*e['hp']/e['m']),7*k,3); c.set_source_rgb(*KIND[e['k']]['col']); c.fill()
def sword(c,z,col,a): # held at the side, swings on attack
    c.save(); c.rotate(a); c.translate(z*.5,0); poly(c,[(4,-4.5),(z*.82,-3.6),(z*.98,0),(z*.82,3.6),(4,4.5)]); c.set_source_rgb(*INK); c.set_line_width(4); c.stroke_preserve(); c.set_source_rgb(*col); c.fill(); c.rectangle(1,-9,5,18); c.set_source_rgb(*GOLD); c.fill(); c.restore()
def hero(c,s,shadow=False,x=0,y=0,scale=1.):
    z=s.size; h=z/2; u=math.sin(math.pi*(1-s.an))*13 if s.an>0 else 0; hp_=-abs(math.sin((s.V-s.cheer)*16))*15 if 0<s.V-s.cheer<.6 and not shadow else 0; c.save(); c.translate(x+s.ad[0]*u+(5 if shadow else 0),y+s.ad[1]*u+(8 if shadow else 0)+hp_); c.scale(scale,scale); c.set_line_join(C.LINE_JOIN_ROUND); birth=back(clamp((s.V-s.bv-.35)/.5,0,1)) if s.st=='birth' else 1
    if birth<=.02: c.restore(); return
    sq=.05*math.sin(s.V*3) if s.st=='rest' else .06*abs(math.sin(s.t*9))*min(1,math.hypot(s.vx,s.vy)/80); c.scale(birth*(1+sq),birth*(1-sq)); c.rotate(clamp(s.vx/900,-.13,.13)); ch=s.ch; F=s.form[0] if s.form else None
    if shadow: rr(c,-h,-h,z,z,6); c.set_source_rgba(.02,.02,.08,.45); c.fill(); c.restore(); return
    if F: ornament(c,s,F,z)
    if s.horn>0:                           # part of the giant
        for a,q in ((-.55,.8),(0,1.1),(.55,.8)): c.save(); c.rotate(a-math.pi/2); k=back(s.horn); poly(c,[(h*(.8+1.1*q*k),0),(h*.75,-h*.3),(h*.75,h*.3)]); c.set_source_rgb(1,1,1); c.set_line_width(5); c.stroke_preserve(); c.set_source_rgb(*MAG); c.fill(); c.restore()
    if ch['AGI']:                          # blades on the sides
        for sg in (-1,1):
            for i in range(min(3,ch['AGI'])): yy=-h*.55+i*h*.55; poly(c,[(sg*h*.9,yy-h*.2),(sg*h*1.5,yy-h*.32),(sg*h*.9,yy+h*.24)]); c.set_source_rgb(1,1,1); c.set_line_width(3); c.stroke_preserve(); c.set_source_rgb(*ATTR['AGI']); c.fill()
    w=s.eq.get('weapon')
    if w: sw=s.an; a=math.atan2(s.ad[1],s.ad[0]); sword(c,z*1.05,mix(w[4],W1,.35) if w[4]!=WHITE else (.82,.66,.55),(a-1.5+3.*(1-sw)) if sw>0 else (-.55 if s.look[0]>=0 else math.pi+.55))
    rr(c,-h,-h,z,z,6); c.set_source_rgb(*INK); c.set_line_width(7); c.stroke_preserve(); c.set_source_rgb(1,1,1); c.set_line_width(3); c.stroke_preserve(); c.set_source_rgb(*WHITE); c.fill()
    rr(c,-h,h*.35,z,h*.65,6); c.set_source_rgba(.35,.45,.8,.18); c.fill()
    if ch['STR'] or 'armor' in s.eq:       # corner plates
        n=min(4,max(ch['STR'],1 if 'armor' in s.eq else 0)+1); co=ATTR['STR'] if ch['STR'] else (.80,.58,.40); q=h*(.42+.05*ch['STR'])
        for i in range(4 if ch['STR'] else 2): sx,sy=((-1,1),(1,1),(-1,-1),(1,-1))[i]; poly(c,[(sx*h,sy*h),(sx*(h-q),sy*h),(sx*h,sy*(h-q))]); c.set_source_rgb(*co); c.fill()
    ex,ey=s.look[0]*h*.24,s.look[1]*h*.2; sleep=s.st=='rest' and s.zz; weak=s.hp<s.mhp*.32; bl=(s.V%2.9)<.1; eh=h*(.09 if bl or sleep else .3 if weak else .48)
    for sg in (-1,1):
        c.rectangle(ex+sg*h*.38-h*.13,ey-eh/2-h*.02,h*.26,eh); c.set_source_rgb(*INK); c.fill()
        if ch['PER'] and not sleep and not bl: c.rectangle(ex+sg*h*.38-h*.07,ey-eh*.28,h*.14,eh*.4); c.set_source_rgb(*GOLD); c.fill()
        if s.st=='fight' or s.mode=='evolve': c.save(); c.translate(ex+sg*h*.38,ey-h*.36); c.rotate(-sg*.4); c.rectangle(-h*.26,-h*.07,h*.52,h*.14); c.set_source_rgb(*INK); c.fill(); c.restore()
        if s.st=='flee': c.save(); c.translate(ex+sg*h*.38,ey-h*.4); c.rotate(sg*.4); c.rectangle(-h*.2,-h*.05,h*.4,h*.11); c.set_source_rgb(*INK); c.fill(); c.restore()
    if s.flash>0: rr(c,-h,-h,z,z,6); c.set_source_rgba(1,.15,.25,.7*s.flash); c.fill()
    if ch['INT']:
        for i in range(ch['INT']+1): a=s.V*1.7+i*math.tau/(ch['INT']+1); poly(c,[(math.cos(a)*z*1.0+q,math.sin(a)*z*1.0+p) for q,p in ((0,-7),(5,0),(0,7),(-5,0))]); c.set_source_rgb(1,1,1); c.set_line_width(2.5); c.stroke_preserve(); c.set_source_rgb(*BLUE); c.fill()
    if s.horn>0: poly(c,[(0,h*.42),(h*.2,h*.66),(0,h*.9),(-h*.2,h*.66)]); c.set_source_rgb(*MAG); c.fill()
    c.restore()
def ornament(c,s,F,z):
    col=ATTR[F]; h=z/2; T=s.V
    def pc(P,q,lw=4): poly(c,P); c.set_source_rgb(1,1,1); c.set_line_width(lw); c.stroke_preserve(); c.set_source_rgb(*q); c.fill()
    if F=='STR':                           # heavy armour frame
        c.save(); c.rotate(math.pi/4+math.sin(T*1.2)*.06); pc([(-h*1.12,-h*1.12),(h*1.12,-h*1.12),(h*1.12,h*1.12),(-h*1.12,h*1.12)],mul(col,.8),6); c.restore()
        for sg in (-1,1): pc([(sg*h*.8,-h*1.15),(sg*h*1.75,-h*.95),(sg*h*1.6,h*.1),(sg*h*.9,h*.2)],col); pc([(sg*h*1.2,-h*1.02),(sg*h*1.75,-h*1.55),(sg*h*1.6,-h*.85)],GOLD,3)
    elif F=='AGI':                         # ring of flying blades
        n=5
        for i in range(n): a=T*2.4+i*math.tau/n; c.save(); c.rotate(a); c.translate(z*1.02,0); c.rotate(math.pi/2+.35); pc([(-4,-h*.6),(4,-h*.6),(6,h*.45),(0,h*.85),(-6,h*.45)],col,3.5); c.restore()
        c.save(); c.rotate(math.pi/4); pc([(-h*.95,-h*.95),(h*.95,-h*.95),(h*.95,h*.95),(-h*.95,h*.95)],mul(col,.75)); c.restore()
    elif F=='INT':                         # rune circle
        c.new_sub_path(); c.arc(0,0,z*1.05,0,6.2832); c.set_source_rgb(1,1,1); c.set_line_width(6); c.stroke_preserve(); c.set_source_rgb(*col); c.set_line_width(3); c.stroke()
        for k in (0,1): c.save(); c.rotate(T*.6+k*math.pi/4); c.rectangle(-z*.74,-z*.74,z*1.48,z*1.48); c.set_source_rgba(*mix(col,W1,.3),.9); c.set_line_width(3); c.stroke(); c.restore()
        for i in range(6): a=-T*1.1+i*math.tau/6; x,y=math.cos(a)*z*1.05,math.sin(a)*z*1.05; pc([(x,y-9),(x+6,y),(x,y+9),(x-6,y)],col,3)
    else:                                  # golden hunter star
        c.save(); c.rotate(T*.4)
        for i in range(8): c.save(); c.rotate(i*math.pi/4); q=1.95 if i%2==0 else 1.5; pc([(h*q,0),(h*.8,-h*.3),(h*.8,h*.3)],col if i%2==0 else mul(col,.8)); c.restore()
        c.restore(); c.save(); c.rotate(-T*.8); c.set_source_rgb(1,1,1); c.set_line_width(3); [(c.new_sub_path(),c.arc(0,0,z*1.16,i*1.571,i*1.571+.9)) for i in range(4)]; c.stroke(); c.restore()
def skull(c,r,col=W1):
    c.new_sub_path(); c.arc(0,-r*.15,r*.75,0,6.2832); c.rectangle(-r*.42,r*.3,r*.84,r*.5); c.set_source_rgb(*col); c.fill(); c.set_source_rgb(*INK)
    for sg in (-1,1): c.new_sub_path(); c.arc(sg*r*.3,-r*.12,r*.2,0,7)
    c.fill(); c.rectangle(-r*.14,r*.42,r*.07,r*.36); c.rectangle(r*.08,r*.42,r*.07,r*.36); c.fill()
def bubble(c,s,z):
    if s.bt<=0 or s.mode: return
    k=1.25/z; a=min(1,s.bt*5); c.save(); c.translate(s.x+s.size*.5+20*k,s.y-s.size*.5-30*k); c.scale(k*a,k*a); poly(c,[(-22,14),(-28,30),(-6,20)]); c.set_source_rgb(1,1,1); c.fill(); rr(c,-25,-25,50,48,15); c.fill(); c.set_source_rgb(*INK); b=s.bub
    if b in('!','?'): text(c,b,0,13,37,(.95,.25,.35) if b=='!' else (.35,.4,.85))
    elif b=='skull': skull(c,18,(.6,.25,.75))
    elif b=='heart': c.set_source_rgb(.3,.82,.45); c.rectangle(-5,-15,10,28); c.rectangle(-14,-6,28,10); c.fill()
    elif b=='sweat':
        for x,y in ((-8,0),(8,-4)): c.move_to(x,y-14); c.curve_to(x+10,y+2,x+6,y+10,x,y+10); c.curve_to(x-6,y+10,x-10,y+2,x,y-14)
        c.set_source_rgb(.3,.6,1); c.fill()
    else:                                   # sword: going back for revenge
        for sg in ((-1,1) if b=='rage' else (1,)): c.save(); c.scale(sg,1); c.rotate(-math.pi/4); c.rectangle(-12,-2.8,30,5.6); c.rectangle(-9,-8,4,16); c.set_source_rgb(.85,.25,.35); c.fill(); c.restore()
    c.restore()
def itemicon(c,k,r,col):
    c.set_source_rgb(*col); c.set_line_join(C.LINE_JOIN_ROUND)
    if k=='weapon': c.save(); c.rotate(-math.pi/4); c.rectangle(-r*.5,-r*.12,r*1.5,r*.24); c.rectangle(-r*.45,-r*.42,r*.18,r*.84); c.rectangle(-r*.95,-r*.1,r*.5,r*.2); c.fill(); c.restore()
    elif k=='armor': poly(c,[(-r*.75,-r*.6),(-r*.3,-r*.8),(0,-r*.55),(r*.3,-r*.8),(r*.75,-r*.6),(r*.55,r*.75),(-r*.55,r*.75)]); c.fill()
    elif k=='boots': poly(c,[(-r*.45,-r*.8),(r*.1,-r*.8),(r*.1,r*.15),(r*.75,r*.35),(r*.75,r*.75),(-r*.45,r*.75)]); c.fill()
    else: c.new_sub_path(); c.arc(0,r*.2,r*.5,0,6.2832); c.set_line_width(r*.25); c.stroke(); poly(c,[(0,-r*.95),(r*.3,-r*.6),(0,-r*.2),(-r*.3,-r*.6)]); c.fill()
def attricon(c,k,r):
    c.set_source_rgb(1,1,1)
    if k=='STR': c.rectangle(-r*.55,-r*.14,r*1.1,r*.28); [c.rectangle(sg*r*.72-r*.16,-r*.6,r*.32,r*1.2) for sg in(-1,1)]; c.fill()
    elif k=='AGI': icon(c,'SPEED',0,0,r*.85)
    elif k=='INT': poly(c,[(0,-r),(r*.65,0),(0,r),(-r*.65,0)]); c.fill()
    else: c.move_to(-r,0); c.curve_to(-r*.4,-r*.85,r*.4,-r*.85,r,0); c.curve_to(r*.4,r*.85,-r*.4,r*.85,-r,0); c.fill(); c.set_source_rgb(*INK); c.new_sub_path(); c.arc(0,0,r*.32,0,7); c.fill()
def skicon(c,k,r):
    c.set_source_rgb(1,1,1); c.set_line_width(r*.22)
    if k=='POWER STRIKE': icon(c,'POWER',0,0,r)
    elif k=='HEAL': icon(c,'HEAL',0,0,r)
    elif k=='FIREBALL': c.new_sub_path(); c.arc(r*.15,r*.15,r*.55,0,6.2832); c.fill(); poly(c,[(-r*.95,-r*.95),(r*.1,-r*.4),(-r*.4,r*.1)]); c.fill()
    else:
        for i in range(3): c.new_sub_path(); c.arc(0,0,r*.75,i*2.09,i*2.09+1.4); c.stroke()
SKC={'POWER STRIKE':(.85,.5,.15),'WHIRLWIND':(.45,.32,.85),'HEAL':(.2,.62,.4),'FIREBALL':(.85,.28,.2)}
ANAME=dict(STR='STRENGTH',AGI='AGILITY',INT='INTELLECT',PER='PERCEPTION'); ASUB=dict(STR='MORE HP + DAMAGE',AGI='FASTER ATTACKS',INT='FASTER SKILLS',PER='MORE CRITS')
def panel(c,x,y,w,h,r=12,al=.72): rr(c,x,y,w,h,r); c.set_source_rgba(.07,.07,.17,al); c.fill()
class Draw:
    def __init__(d,s): d.s=s; d.w=world(); d.bw=np.load('world_fx_bare.npy',mmap_mode='r') if os.path.exists('world_fx_bare.npy') else None; d.w2=cv2.resize(d.w,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); d.w8=cv2.resize(d.w,None,fx=.125,fy=.125,interpolation=cv2.INTER_AREA); d.mac=None; d.hp=1.; d.mp=1.; d.xp=0.; d.mm=d.mini(); d.ds=0.
    def mini(d):
        m=np.zeros((WH//25,WW//25,3),np.uint8)
        for j in range(m.shape[0]):
            for i in range(m.shape[1]): m[j,i]=[int(255*min(1,v*1.75)) for v in REGC[region(i*25,j*25)][::-1]]
        return m
    def tick(d): s=d.s; d.hp+=(s.hp/s.mhp-d.hp)*.18; d.mp+=(s.mp/s.mmp-d.mp)*.18; d.xp+=(min(1,s.xp/NEED[min(s.lv,MAXLV)-1])-d.xp)*.12; d.ds+=(s.sp*getattr(d,'k',1)-d.ds)*.15
    def frame(d):
        s=d.s; z=s.cz; vx,vy=s.vw; sx,sy=math.sin(s.f*2.1)*s.shake,math.cos(s.f*2.7)*s.shake; src,ws=(d.w,WS) if z>.85 else (d.w2,WS/2) if z>.2 else (d.w8,WS/8); q=z/ws; tx,ty=W/2-vx*z+sx,H/2-vy*z+sy
        rq=s.V-s.endV-REVEAL if s.endV else -1
        if rq>0:
            if d.mac is None: d.mac=macro()
            p=z/MS; bgr=cv2.warpAffine(d.mac,np.float32([[p*SC,0,(tx+MX*z)*SC],[0,p*SC,(ty+MY*z)*SC]]),(W*SC,H*SC),flags=cv2.INTER_AREA); bgr=cv2.addWeighted(bgr,ease(rq/1.5),np.full_like(bgr,(20,12,5)),1-ease(rq/1.5),0); bgr=cv2.warpAffine(src,np.float32([[q*SC,0,tx*SC],[0,q*SC,ty*SC]]),(W*SC,H*SC),dst=bgr,flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_TRANSPARENT)
        else: bgr=cv2.warpAffine(src,np.float32([[q*SC,0,tx*SC],[0,q*SC,ty*SC]]),(W*SC,H*SC),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=(20,12,5))
        if rq<=0 and src is d.w and getattr(d,'bw',None) is not None:      # see-through trees: fade to the tree-less ground around characters
            mk=np.zeros((H*SC//4,W*SC//4),np.uint8); hw_,hh_=W/2/z+150,H/2/z+150
            for ox,oy,orr in [(s.x,s.y,s.size*.6)]+[(e['x'],e['y'],e['r']) for e in s.en if e['hp']>0 and abs(e['x']-vx)<hw_ and abs(e['y']-vy)<hh_]:
                cv2.circle(mk,(int((ox*z+tx)*SC/4),int((oy*z+ty)*SC/4)),int(max(20,orr*2.3)*z*SC/4),160,-1)
            if mk.any():
                M=np.float32([[q*SC,0,tx*SC],[0,q*SC,ty*SC]]); bb=cv2.warpAffine(d.bw,M,(W*SC,H*SC),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=(20,12,5))
                m=cv2.resize(cv2.GaussianBlur(mk,(0,0),7),(W*SC,H*SC))[...,None].astype(np.uint16); bgr=((bgr.astype(np.uint16)*(255-m)+bb.astype(np.uint16)*m)//255).astype(np.uint8)
        im=cv2.cvtColor(bgr,cv2.COLOR_BGR2BGRA)
        sf=C.ImageSurface.create_for_data(im,C.FORMAT_ARGB32,W*SC,H*SC); c=C.Context(sf); c.scale(SC,SC); g=np.zeros((H*SC//4,W*SC//4,4),np.uint8); gs=C.ImageSurface.create_for_data(g,C.FORMAT_ARGB32,W*SC//4,H*SC//4); gc=C.Context(gs); gc.scale(.25*SC,.25*SC)
        for cc in (c,gc): cc.translate(tx,ty); cc.scale(z,z)
        hw,hh=W/2/z+160,H/2/z+160; vis=lambda o,m=0: abs(o['x']-vx)<hw+m and abs(o['y']-vy)<hh+m
        for x,y,col,t in s.lights:                          # floor tiles light up where something happened
            a0=.55*(1-t/1.6)
            gr=C.RadialGradient(x,y,0,x,y,150); gr.add_color_stop_rgba(0,*col,a0*.8); gr.add_color_stop_rgba(1,*col,0); c.set_source(gr); c.arc(x,y,150,0,7); c.fill()
        for p in s.sh:
            k=min(1,(p['life']-p['t'])/.5); c.save(); c.translate(p['x'],p['y']); c.rotate(p['a']); c.scale(k,k); poly(c,p['p']); c.restore(); c.set_source_rgb(*mul(p['col'],p['sh'])); c.fill()
        for o in s.chest:
            if not vis(o): continue
            c.save(); c.translate(o['x'],o['y']); rr(c,-22,-12,50,36,6); c.set_source_rgba(.02,.02,.08,.45); c.fill(); rr(c,-25,-18,50,36,6); c.set_source_rgb(1,1,1); c.set_line_width(4); c.stroke_preserve(); c.set_source_rgb(.72,.42,.2); c.fill(); rr(c,-25,-18-(12 if o['open'] else 0),50,15,5); c.set_source_rgb(.9,.6,.28); c.fill(); c.rectangle(-5,-7,10,11); c.set_source_rgb(*GOLD); c.fill(); c.restore()
            if not o['open']: gc.arc(o['x'],o['y'],30+5*math.sin(s.V*4),0,7); gc.set_source_rgba(*GOLD,.45); gc.fill()
        for l in s.loot:
            if l['t']<0: continue
            b=-10*abs(math.sin(l['t']*4)); c.save(); c.translate(l['x'],l['y']+b); itemicon(c,l['i'][0],19,INK); c.scale(.82,.82); itemicon(c,l['i'][0],19,l['i'][4]); c.restore(); gc.arc(l['x'],l['y'],26,0,7); gc.set_source_rgba(*l['i'][4],.5); gc.fill()
        for q in s.grave:
            if vis(q) and s.V-(s.endV or 1e9)<REVEAL: c.save(); c.translate(q['x'],q['y']); itemicon(c,q['i'][0],18,INK); c.scale(.8,.8); itemicon(c,q['i'][0],18,mix(q['i'][4],(.25,.28,.4),.35)); c.restore()
        E=[e for e in s.en if e['hp']>0 and vis(e,100)]
        for e in E:                                            # danger areas of the big attacks
            A=e['at']
            if A and A['ph']=='wind' and (A['ty'] in('slam','charge') or e['k']=='elite'):
                u=A['t']/A['w']; co=(1,.25,.4)
                if A['ty']=='slam': c.new_sub_path(); c.arc(e['x'],e['y'],A['du'],0,6.2832); c.set_source_rgba(*co,.16); c.fill_preserve(); c.set_source_rgba(*co,.75); c.set_line_width(3); c.stroke(); c.new_sub_path(); c.arc(e['x'],e['y'],A['du']*u,0,6.2832); c.set_source_rgba(*co,.2); c.fill()
                else: L=A['sp']*A['du']+e['r']; w=e['r']*.8; c.save(); c.translate(e['x'],e['y']); c.rotate(math.atan2(A['uy'],A['ux'])); c.rectangle(0,-w,L,2*w); c.set_source_rgba(*co,.15); c.fill(); c.rectangle(0,-w,L*u,2*w); c.set_source_rgba(*co,.22); c.fill(); c.restore()
        for o in s.zones:
            u=min(1,o['t']/o['w']); c.new_sub_path(); c.arc(o['x'],o['y'],o['R'],0,6.2832); c.set_source_rgba(1,.25,.4,.14); c.fill_preserve(); c.set_source_rgba(1,.3,.45,.8); c.set_line_width(2.5); c.stroke(); c.new_sub_path(); c.arc(o['x'],o['y'],o['R']*u,0,6.2832); c.set_source_rgba(1,.25,.4,.2); c.fill()
            if o['done']:
                for i in range(6): a=i*1.047; k=1-abs(o['t']-o['w']-.1)/.15; x,y=o['x']+math.cos(a)*o['R']*.5,o['y']+math.sin(a)*o['R']*.5; poly(c,[(x-9,y+8),(x+9,y+8),(x+(x-o['x'])*.5,y-46*max(0,k))]); c.set_source_rgb(1,1,1); c.set_line_width(4); c.stroke_preserve(); c.set_source_rgb(.30,.80,.55); c.fill()
        if s.st=='fight' and s.tg and s.tg['hp']>0: e=s.tg; c.new_sub_path(); c.save(); c.translate(e['x'],e['y']); c.rotate(s.V); c.arc(0,0,e['r']+13,0,6.2832); c.restore(); c.set_source_rgba(1,.4,.45,.75); c.set_dash([9,7]); c.set_line_width(2.5); c.stroke(); c.set_dash([])
        for o in E+[s]:                                       # soft dark patch under every character so it reads on busy ground
            ox,oy,orr=(o['x'],o['y'],o['r']) if isinstance(o,dict) else (s.x,s.y,s.size*.6)
            gr=C.RadialGradient(ox,oy+orr*.2,orr*.4,ox,oy+orr*.2,orr*1.9); gr.add_color_stop_rgba(0,.02,.04,.04,.5); gr.add_color_stop_rgba(1,.02,.04,.04,0); c.set_source(gr); c.arc(ox,oy+orr*.2,orr*1.9,0,7); c.fill()
        for e in E: enemy(c,s,e,True)
        if not(s.mode=='death' and s.mt<3.5): hero(c,s,True,s.x,s.y)
        hid=s.st=='birth' and s.V-s.bv<.35
        for e in E: enemy(c,s,e); gc.arc(e['x'],e['y'],e['r']*2.0,0,7); gc.set_source_rgba(*KIND[e['k']]['col'],.5); gc.fill()
        v=math.hypot(s.vx+s.kx,s.vy+s.ky); mk=.10 if s.hop<=0 else .3
        if v>60:
            for i,(x,y) in enumerate(s.trail[:-2]): k=(i+1)/len(s.trail); h=s.size*.42*k; rr(c,x-h,y-h,2*h,2*h,5); c.set_source_rgba(.26,.94,1,mk*k*1.2); c.fill()
        if not hid and not(s.mode=='death' and s.mt<3.5): gc.arc(s.x,s.y,s.size*1.35,0,7); gc.set_source_rgba(.35,.92,1,.42); gc.fill()
        if s.whirl>0: c.save(); c.translate(s.x,s.y); c.rotate(s.V*25); [ (c.new_sub_path(),c.arc(0,0,105,i*2.09,i*2.09+1.3)) for i in range(3)]; c.restore(); c.set_source_rgba(1,1,1,s.whirl); c.set_line_width(9); c.stroke()
        if not(s.mode=='evolve' and .75<s.mt<3.1) and not(s.mode=='death' and s.mt<3.5): hero(c,s,False,s.x,s.y)
        if s.pois>0: gc.arc(s.x,s.y,s.size,0,7); gc.set_source_rgba(.55,.95,.2,.5); gc.fill()
        for p in s.pr:
            co=LEG if p['own'] else (.62,.92,.30); R=11 if p['own'] else 9
            for i in range(4): k=1-i*.22; c.arc(p['x']-p['vx']*.018*i,p['y']-p['vy']*.018*i,R*k,0,7); c.set_source_rgba(*co,.5*k if i else 1); c.fill()
            c.new_sub_path(); c.arc(p['x'],p['y'],R,0,6.2832); c.set_source_rgb(1,1,1); c.set_line_width(3); c.stroke(); gc.arc(p['x'],p['y'],R*2.2,0,7); gc.set_source_rgba(*co,.6); gc.fill()
        for o in s.suck: r=o['r']; c.save(); c.translate(o['x'],o['y']); c.rotate(o['t']*9+r); poly(c,[(r,0),(-r*.7,r*.8),(-r*.7,-r*.8)]); c.set_source_rgb(1,1,1); c.set_line_width(3); c.stroke_preserve(); c.set_source_rgb(*MAG); c.fill(); c.restore(); gc.arc(o['x'],o['y'],r*1.6,0,7); gc.set_source_rgba(*MAG,.5); gc.fill()
        if s.mode=='evolve': d.evolve(c,gc)
        for x,y,R0,t,dd,col in s.rings:
            u=t/dd; R=R0*(1-(1-u)**3)
            for cc,lw in ((c,8*(1-u)+1),(gc,24*(1-u))): cc.new_sub_path(); cc.arc(x,y,R,0,6.2832); cc.set_source_rgba(*mix(col,W1,.3),1-u); cc.set_line_width(lw); cc.stroke()
        if 0<s.V-s.bv<1.6: u=(s.V-s.bv)/1.6; gc.arc(s.x,s.y,30+90*u,0,7); gc.set_source_rgba(.7,.9,1,.8*(1-u)); gc.fill()
        for o in s.orbs: r=6; poly(c,[(o['x'],o['y']-r*1.3),(o['x']+r,o['y']),(o['x'],o['y']+r*1.3),(o['x']-r,o['y'])]); c.set_source_rgb(1,1,1); c.set_line_width(2.5); c.stroke_preserve(); c.set_source_rgb(*TEAL); c.fill(); gc.arc(o['x'],o['y'],10,0,7); gc.set_source_rgba(*TEAL,.5); gc.fill()
        if z>.7:
            for e in E: label(c,s,e,z)
        k0=1.25/max(z,.8)
        for p in s.nums:
            L=.75 if p['c']!=4 else 1.2; u=p['t']/L; col=[W1,GOLD,(1,.42,.48),(.45,1,.55),TEAL,(.75,.85,1),(.7,.95,.35)][p['c']]; sz=[27,42,33,23,31,24,23][p['c']]*k0*back(min(1,u*5))
            if sz>2: text(c,p['v']+('!' if p['c']==1 else ''),p['x'],p['y']-(16 if p['c']<3 else 0)*k0-28*k0*(1-(1-u)**3),sz,col,min(1,(1-u)*3),out=5*k0)
        bubble(c,s,max(z,.8))
        c.identity_matrix(); c.scale(SC,SC); gc.identity_matrix(); gc.scale(.25*SC,.25*SC)
        if rq>0: d.colossus(c,gc,rq,tx,ty,z)
        gs.flush(); sf.flush()
        gl=cv2.resize(cv2.GaussianBlur(g[:,:,:3],(0,0),5*SC),(W*SC,H*SC),interpolation=cv2.INTER_LINEAR); im[:,:,:3]=cv2.add(im[:,:,:3],cv2.convertScaleAbs(gl,alpha=.7)); sf.mark_dirty()
        if rq<1.2:
            if rq>0: c.push_group()
            d.hud(c,im)
            if rq>0: c.pop_group_to_source(); c.paint_with_alpha(1-rq/1.2)
        sf.flush(); out=im[:,:,:3].copy()
        lo=s.hp/s.mhp
        if (s.flash>0 or (lo<.3 and not s.endV and s.st!='birth')) and s.mode!='death': out=cv2.addWeighted(out,1,np.full_like(out,(45,15,190)),max(.09*s.flash,.035*(1+math.sin(s.V*7)) if lo<.3 else 0),0)
        if s.mode=='death':
            q=s.mt
            if q<3.5:
                k=ease((q-.5)/1.2); gy=cv2.cvtColor(cv2.cvtColor(out,cv2.COLOR_BGR2GRAY),cv2.COLOR_GRAY2BGR); out=cv2.addWeighted(out,1-.85*k,gy,.85*k,0); out=cv2.convertScaleAbs(out,alpha=1-ease((q-1.5)/1.3))
            else: out=cv2.convertScaleAbs(out,alpha=ease((q-3.6)/.9))
        if s.V<.5: out=cv2.convertScaleAbs(out,alpha=s.V/.5)
        if s.endV and s.V-s.endV>END-1.2: out=cv2.convertScaleAbs(out,alpha=max(0,(END-(s.V-s.endV))/1.2))
        return post(d,out) if 'post' in globals() else out
    def colossus(d,c,gc,q,tx,ty,z):
        s=d.s; hx,hy=s.x*z+tx,s.y*z+ty; a=ease((q-1.5)/1.5)                   # where our square is
        if a>0:
            c.rectangle(hx-4,hy-4,8,8); c.set_source_rgba(1,1,1,a); c.fill()
            for k in (0,.5): u=(s.V*.7+k)%1; c.new_sub_path(); c.arc(hx,hy,8+34*u,0,6.2832); c.set_source_rgba(1,1,1,a*(1-u)); c.set_line_width(2.5); c.stroke()
            gc.arc(hx,hy,26,0,7); gc.set_source_rgba(.8,.9,1,.7*a); gc.fill()
        b=ease((q-5.2)/2.6)                                                  # a colossal square in the dark
        if b<=0: return
        X,Y=16300*z+tx,1900*z+ty; R=3100*z; sh=math.sin(s.V*60)*2.2*max(0,1-abs(q-7.2)/1.4); c.save(); c.translate(X+sh,Y+(1-b)*60); c.rotate(-.05+.05*ease((q-6)/4)); rr(c,-R,-R,2*R,2*R,R*.16); c.set_source_rgba(.17,.15,.33,b*.55); c.set_line_width(7); c.stroke_preserve(); c.set_source_rgba(.045,.04,.10,b); c.fill(); rr(c,-R,R*.35,2*R,R*.65,R*.16); c.set_source_rgba(.02,.02,.06,b*.6); c.fill()
        e=clamp((q-8.4)/.28,0,1); bl=1 if not 10.6<q<10.75 else .12
        if e>0:
            for sg in (-1,1): w,h=R*.26,R*.5*back(e)*bl; c.rectangle(-R*.14+sg*R*.38-w/2,R*.02-h/2,w,h); c.set_source_rgb(1,.96,.9); c.fill(); gc.save(); gc.translate(X,Y); gc.arc(-R*.14+sg*R*.38,R*.02,R*.42,0,7); gc.set_source_rgba(1,.35,.45,.55*e*bl); gc.fill(); gc.restore()
        c.restore()
    def evolve(d,c,gc):
        s=d.s; t=s.mt; z=s.size; col=ATTR[max(s.ch,key=lambda q:(s.ch[q],s.at[q]))] if not s.form else ATTR[s.form[0]]; R=3000; al=ease(t/.5)*(1-ease((t-3.2)/.5))
        c.rectangle(s.x-R,s.y-R,2*R,2*R); c.set_source_rgba(.04,.03,.12,.72*al); c.fill()
        if t<3.1: g=ease(t/3.1); gr=C.RadialGradient(s.x,s.y,0,s.x,s.y,60+190*g); gr.add_color_stop_rgba(0,*mix(col,W1,.4),.2+.75*g); gr.add_color_stop_rgba(1,*col,0); gc.set_source(gr); gc.paint()
        if t<.75 or t>=3.1: hero(c,s,False,s.x+(math.sin(t*90)*3*ease(t/.7) if t<.75 else 0),s.y); return
        u=t-.75; k=ease(u/.6)*(1-ease((u-1.75)/.6)); rot=u*u*1.9
        for i in range(25):
            hx,hy=((i%5)-2)*z/5,((i//5)-2)*z/5; r0=82*(1+.3*(i%3)/2); a=i*math.tau/25+rot; x=s.x+hx+(r0*math.cos(a)-hx)*k; y=s.y+hy+(r0*math.sin(a)-hy)*k; q=z/5*(1+.75*k); co=mix(WHITE,col,(.15+.85*ease((u-.5)/1.3)) if i%2 else 0)
            c.save(); c.translate(x,y); c.rotate(rot*1.6*min(1,k*3)); c.rectangle(-q/2,-q/2,q,q); c.set_source_rgb(*co); c.fill_preserve(); c.set_source_rgb(1,1,1); c.set_line_width(1.8); c.stroke(); c.restore(); gc.arc(x,y,9,0,7); gc.set_source_rgba(*col,.5); gc.fill()
    def hud(d,c,im):
        s=d.s; al=clamp((s.V-1.6)/.5,0,1)
        if al<=0: return
        oy=-110*(1-ease(al)); c.save(); c.translate(0,oy); panel(c,14,14,312,104); rr(c,22,22,68,68,12); c.set_source_rgb(.2,.2,.44); c.fill(); sc=40/s.size; c.save(); rr(c,22,22,68,68,12); c.clip(); c.translate(56,58); keep=(s.vx,s.an,s.flash,s.st); s.vx=0; s.an=0; hero(c,s,False,0,0,sc*.82); s.vx,s.an,s.flash,s.st=keep; c.restore()
        rr(c,68,66,32,28,9); c.set_source_rgb(*GOLD); c.fill(); text(c,str(s.lv),84,88,22,INK)
        low=s.hp/s.mhp<.3 and int(s.V*6)%2
        rr(c,108,26,206,26,9); c.set_source_rgb(.27,.12,.25); c.fill()
        if d.hp>.01: rr(c,108,26,max(12,206*d.hp),26,9); c.set_source_rgb(*((1,.75,.75) if low else (1,.31,.43))); c.fill()
        text(c,'%d / %d'%(min(round(s.mhp),math.ceil(s.hp)),round(s.mhp)),211,46,18); rr(c,108,59,206,19,8); c.set_source_rgb(.1,.16,.34); c.fill(); rr(c,108,59,max(10,206*d.mp),19,8); c.set_source_rgb(*BLUE); c.fill(); text(c,'%d / %d'%(s.mp,s.mmp),211,74,14)
        full=s.mode=='level' and s.mt<s.pickT; xf=1 if full else d.xp; nd=NEED[min(s.lv,MAXLV)-1]
        rr(c,22,86,292,20,8); c.set_source_rgb(.08,.2,.24); c.fill(); rr(c,22,86,max(12,292*xf),20,8); c.set_source_rgb(*TEAL); c.fill()
        text(c,('%d / %d XP'%(min(s.xp,nd),nd)) if not full else 'LEVEL UP!',168,101,14,W1 if not full else INK)
        # minimap with fog of war
        mw,mh=WW//25,WH//25; m=d.mm.copy(); a=np.array(s.seen,np.uint8)*255; fog=cv2.GaussianBlur(cv2.resize(a,(mw,mh),interpolation=cv2.INTER_LINEAR),(0,0),2).astype(np.float32)[:,:,None]/255; m=(m*fog+np.array([46,26,24])*(1-fog)).astype(np.uint8); X,Y=W-mw-20,20; c.restore()
        a2=ease(al); panel(c,X-7,Y-7,mw+14,mh+14,10,.85*a2); m4=cv2.cvtColor(m,cv2.COLOR_BGR2BGRA); ms=C.ImageSurface.create_for_data(m4,C.FORMAT_ARGB32,mw,mh); c.set_source_surface(ms,X,Y); c.paint_with_alpha(a2)
        for o in s.chest:
            if o['vis'] and not o['open']: c.rectangle(X+o['x']/25-3,Y+o['y']/25-3,6,6); c.set_source_rgb(*GOLD); c.fill()
        for i,(x,y,k) in s.marks.items(): c.save(); c.translate(X+x/25,Y+y/25); skull(c,9 if k=='elite' else 12,(.85,.6,1) if k=='elite' else (1,.45,.85)); c.restore()
        vw,vh=W/s.cz/25,H/s.cz/25; c.rectangle(X+s.vw[0]/25-vw/2,Y+s.vw[1]/25-vh/2,vw,vh); c.set_source_rgba(1,1,1,.5*a2); c.set_line_width(1.2); c.stroke(); c.rectangle(X+s.x/25-4,Y+s.y/25-4,8,8); c.set_source_rgba(*INK,a2); c.set_line_width(3); c.stroke_preserve(); c.set_source_rgba(1,1,1,a2); c.fill()
        y0=Y+mh+12; nd_=1 if s.died else 0; pw=124+nd_*74; panel(c,W-20-pw,y0,pw,38,10,.8*a2); c.save(); c.translate(W-20-pw+22,y0+19); c.rotate(-math.pi/2); poly(c,shp('tri',11)); c.set_source_rgb(*CORAL); c.fill(); c.restore(); text(c,'%d KILLS'%s.kills,W-20-pw+40,y0+26,17,W1,a2,0)
        if nd_: c.save(); c.translate(W-20-62,y0+18); skull(c,10,(1,.5,.55)); c.restore(); text(c,'1',W-20-40,y0+26,18,(1,.55,.6),a2,0)
        # region / boss bar
        e=s.tg if s.st=='fight' else None
        if e and e['k'] in BIG and e['hp']>0: w=430 if e['k']!='boss' else 540; co=KIND[e['k']]['col']; panel(c,W/2-w/2-8,16,w+16,46); text(c,BNAME[e['k']]+'   Lv %d'%e['lv'],W/2,34,16,mix(co,W1,.55)); rr(c,W/2-w/2,41,w,13,6); c.set_source_rgb(.2,.13,.32); c.fill(); rr(c,W/2-w/2,41,max(12,w*e['hp']/e['m']),13,6); c.set_source_rgb(*co); c.fill()
        elif s.V-s.regt<3.4 and s.reg>=0: q=min(1,(s.V-s.regt-(1.4 if s.V<6 else 0))*3,(3.4-(s.V-s.regt))*3); q>0 and text(c,RNAME[s.reg],W/2,58,30,W1,q,out=8)
        # attributes
        b=ease(al); by=H-74+(1-b)*100; panel(c,14,by,312,50)
        for i,k in enumerate(ATTR): x=40+i*76; rr(c,x-17,by+9,32,32,8); c.set_source_rgb(*mul(ATTR[k],.8)); c.fill(); c.save(); c.translate(x-1,by+25); attricon(c,k,9); c.restore(); text(c,str(s.at[k]),x+20,by+34,25,W1,1,.0)
        # skill
        n=len(s.skills)
        for i,k in enumerate(s.skills):
            x,y=W/2-28+(i-(n-1)/2)*70,H-84; cd=SKILL[k][1]; rr(c,x-4,y-4,64,64,14); c.set_source_rgba(.07,.07,.17,.8); c.fill(); rr(c,x,y,56,56,11); c.set_source_rgb(*SKC[k]); c.fill(); c.save(); c.translate(x+28,y+28); skicon(c,k,17); c.restore(); f=clamp(s.scd.get(k,0)/cd,0,1)
            if f>0: c.save(); rr(c,x,y,56,56,11); c.clip(); c.rectangle(x,y,56,56*f); c.set_source_rgba(.04,.03,.12,.72); c.fill(); c.restore()
        # equipment
        ew=4*56+10; panel(c,W-ew-14,by-6,ew,60)
        for i,k in enumerate(('weapon','armor','boots','ring')):
            x=W-ew-4+i*56; it=s.eq.get(k); rr(c,x,by,48,48,9); c.set_source_rgba(.2,.2,.42,.9); c.fill_preserve(); c.set_source_rgb(*(it[4] if it else (.3,.3,.55))); c.set_line_width(2.5); c.stroke(); c.save(); c.translate(x+24,by+24); itemicon(c,k,15,it[4] if it else (.33,.33,.58)); c.restore()
        x,y=W-ew-14-72,by-6; rd=s.dcd<=0; f=clamp(s.dcd/max(.1,s.dcm),0,1); fr=s.V-getattr(d,'rdt',-9)
        if rd and not getattr(d,'rd',True): d.rdt=s.V; fr=0
        for k_,v0 in enumerate(getattr(s,'dlog',[])):
            q=s.V-v0
            if 0<q<3.4:
                a_=clamp(q*5,0,1)*clamp((3.4-q)*3,0,1); pu=1+.12*math.sin(q*12); c.new_sub_path(); c.arc(x+30,y+30,44*pu,0,6.2832); c.set_source_rgba(.4,1,.95,a_); c.set_line_width(5); c.stroke()
                bx,bw=x+30-150,300; panel(c,bx,y-118,bw,74,14,.92*a_); text(c,'DODGE USED!',x+30,y-86,26,(.5,1,.95),a_); text(c,'RECHARGING  %.0f s'%s.dcm,x+30,y-58,18,W1,a_)
                poly(c,[(x+18,y-46),(x+42,y-46),(x+30,y-28)]); c.set_source_rgba(.5,1,.95,a_); c.fill()
        d.rd=rd; rr(c,x-2,y-2,64,64,14); c.set_source_rgba(*((.07,.07,.17,.8) if fr>.35 else (1,1,1,.9*(1-fr/.35)))); c.fill(); rr(c,x+2,y+2,56,56,11); c.set_source_rgb(.10,.52,.58); c.fill(); c.save(); rr(c,x+2,y+2,56,56,11); c.clip(); c.translate(x+30,y+26)
        for i,al_ in ((-1,.35),(0,.6),(1,1.)): q=13; rr(c,i*10-q/2-1,-q/2-3,q,q,3); c.set_source_rgba(1,1,1,al_); c.fill()
        c.restore(); text(c,'DODGE',x+30,y+50,12)
        if f>0: c.save(); rr(c,x+2,y+2,56,56,11); c.clip(); c.move_to(x+30,y+30); c.arc_negative(x+30,y+30,50,-math.pi/2,-math.pi/2-math.tau*f); c.close_path(); c.set_source_rgba(.04,.03,.12,.78); c.fill(); c.restore(); text(c,str(math.ceil(s.dcd)),x+30,y+38,24,W1,.95,out=5)
        k=d.ds if not s.mode and s.slow<=0 and not s.endV else 1; want=1. if k>1.7 else 0.; d.sa=getattr(d,'sa',0.)+(want-getattr(d,'sa',0.))*.12
        if k>1.7: d.sv=k
        if d.sa>.02:
            v=getattr(d,'sv',2); lab='x%d'%(round(v) if v<5 else round(v/5)*5); c.save(); c.translate(W/2,H*.30); q=.85+.15*d.sa; c.scale(q,q); al_=.7*d.sa; c.set_line_join(C.LINE_JOIN_ROUND)
            for ox in (-150,-104): poly(c,[(ox,-66),(ox+52,-33),(ox,0)]); c.set_source_rgba(*INK,al_); c.set_line_width(14); c.stroke_preserve(); c.set_source_rgba(.85,1,.97,al_); c.fill()
            text(c,lab,-36,0,96,(.85,1,.97),al_,anchor=0,out=14); c.restore()
        if s.giantV:
            q=s.V-getattr(s,'titleV',None) if getattr(s,'titleV',None) else -1
            if 0<q<4.6: a_=clamp(q*4,0,1)*clamp((4.6-q)*3,0,1); c.save(); c.translate(W/2,H*.27); z_=back(min(1,q/.3)); c.scale(z_,z_); text(c,'CAN A SQUARE',0,-14,46,W1,a_,out=11); text(c,'BEAT THE GIANT?',0,48,62,(1,.5,.85),a_,out=13); c.restore()
        if s.growV and 0<s.V-s.growV<3.2 and not s.mode: q=s.V-s.growV; a_=clamp(q*4,0,1)*clamp((3.2-q)*3,0,1); text(c,'THE WORLD GROWS STRONGER',W/2,H-118,26,(1,.6,.65),a_,out=8); text(c,'EVERY ENEMY  +1 LEVEL',W/2,H-90,17,W1,a_,out=6)
        if s.mode=='level': d.level(c)
        elif s.mode=='item': t=s.mt; it=s.item; y=H*.72; d.card(c,W/2,y,430,96,t,1.7,it[4]); d.ci(c,W/2-160,y,t,1.7,lambda:itemicon(c,it[0],27,it[4])); d.ct(c,it[1],W/2+30,y-4,27,it[4],t,1.7); d.ct(c,it[2],W/2+30,y+27,21,W1,t,1.7)
        elif s.st=='birth' and s.died and s.V-s.died<9 and s.V-s.died>4.3: t=s.V-s.died-4.3; d.card(c,W/2,H*.72,430,92,t,2.6,(1,.45,.5)); d.ct(c,'ALL GEAR LOST',W/2,H*.72-5,28,(1,.5,.55),t,2.6); d.ct(c,'LEVEL %d KEPT'%s.lv,W/2,H*.72+27,20,W1,t,2.6)
        elif s.mode=='evolve' and s.mt>3.1: k=s.form[0]; t=s.mt-3.1; c.save(); c.translate(W/2,128); q=d.q(t,2.5); c.scale(q,q); text(c,CLASS[k],0,20,70,ATTR[k],out=16); c.restore()
        elif s.mode=='skill':
            t=s.mt; y=H*.73; k=s.skills[-1] if t>=.9 else list(SKILL)[int(t*14)%4]; d.card(c,W/2,y,460,104,t,2.4,(.65,.5,1)); d.ci(c,W/2-170,y,t,2.4,lambda:skicon(c,k,28)); d.ct(c,k if t>=.9 else 'NEW SKILL',W/2+35,y-4,29,W1,t,2.4); d.ct(c,SKILL[k][2] if t>=.9 else '...',W/2+35,y+28,19,(.8,.75,1),t,2.4)
    def q(d,t,L): return max(.01,back(t/.22)*clamp((L-t)/.15,0,1))
    def card(d,c,x,y,w,h,t,L,col): c.save(); c.translate(x,y); k=d.q(t,L); c.scale(k,k); rr(c,-w/2,-h/2,w,h,16); c.set_source_rgba(.09,.08,.22,.94); c.fill_preserve(); c.set_source_rgb(*col); c.set_line_width(4); c.stroke(); c.restore()
    def ci(d,c,x,y,t,L,f): c.save(); c.translate(W/2,y); k=d.q(t,L); c.scale(k,k); c.translate(x-W/2,0); f(); c.restore()
    def ct(d,c,tx,x,y,sz,col,t,L): c.save(); c.translate(W/2,H*.72); k=d.q(t,L); c.scale(k,k); text(c,tx,x-W/2,y-H*.72,sz,col); c.restore()
    def level(d,c):
        s=d.s; t=s.mt; L=s.lvL; P=s.pickT; first=s.lv==2; c.save(); c.translate(W/2,118); k=d.q(t,L if not(s.newstat) else P+1.1) if getattr(d,'ins',None) is None else 1; c.scale(k,k); text(c,'LEVEL %d'%s.lv,0,20,62,GOLD,out=14); c.restore(); ks=list(ATTR)
        t0=0 if not first else 11.5; w,h,gp=186,128,16; y=H*.735; fin=t>P; z0=t-t0
        if z0>0:
            hov=ks.index(s.pick) if t>P-.25 else int(clamp((z0-.3)/(P-.25-t0-.3),0,.999)*7)%4; out=clamp((P+1.05-t)/.15,0,1)
            for i,a in enumerate(ks):
                q=back((z0-.12-.05*i)/.18)*out
                if q<=.02: continue
                on=i==hov; x=W/2+(i-1.5)*(w+gp); c.save(); c.translate(x,y); z=q*(1.12 if fin and on else 1.04 if on else 1); c.scale(z,z); aa=.35 if fin and not on else 1; rr(c,-w/2,-h/2,w,h,16); c.set_source_rgba(*mul(ATTR[a],.85 if on else .42),aa); c.fill_preserve(); c.set_source_rgba(1,1,1,aa if on else .35*aa); c.set_line_width(5 if on else 3); c.stroke(); c.push_group(); c.save(); c.translate(0,-26); attricon(c,a,20); c.restore(); text(c,ANAME[a],0,22,22); text(c,ASUB[a],0,44,13,(.9,.93,1)); c.pop_group_to_source(); c.paint_with_alpha(aa); c.restore()
            if first and t<P+1.05: text(c,'EACH LEVEL:  +1 TO ALL   +3 TO THE CHOSEN ONE',W/2,y-92,21,W1,out*clamp(z0*3,0,1),out=7)
        if getattr(d,'ins',None) is not None: q=d.ins; d.page(c,s.pick,q,2.8) if q<2.8 else d.gain(c,q-2.8,2.3)
    def page(d,c,a,q,L,i=0):
        col=ATTR[a]; k=back(q/.22)*clamp((L-q)/.14,0,1)
        if k<=.02: return
        lines=dict(STR=['+10 MAX HEALTH','+1 DAMAGE','FASTER HEALING'],AGI=['+5% ATTACK SPEED','+0.25 ARMOR','+1% MOVE SPEED'],INT=['SHORTER COOLDOWNS','+10 MANA','+3% SKILL POWER'],PER=['+2% CRITICAL CHANCE','CRITICALS DEAL DOUBLE','SEES FARTHER'])[a]; w,h=760,214
        c.save(); c.translate(W/2,H*.70); c.scale(k,k); rr(c,-w/2,-h/2,w,h,22); c.set_source_rgba(.09,.08,.22,.95); c.fill_preserve(); c.set_source_rgb(*col); c.set_line_width(5); c.stroke(); rr(c,-w/2+24,-h/2+24,236,h-48,18); c.set_source_rgb(*mul(col,.75)); c.fill(); c.save(); c.translate(-w/2+142,-22); attricon(c,a,42+2*math.sin(q*5)); c.restore(); text(c,ANAME[a],-w/2+142,62,29)
        text(c,'NEW!  EACH POINT GIVES',-w/2+296,-64,16,(.72,.75,.95),1,0)
        for j,s_ in enumerate(lines):
            u=clamp((q-.25-.22*j)/.2,0,1)
            if u>0: y=-24+j*44; c.rectangle(-w/2+296,y-16,11,11); c.set_source_rgba(*col,u); c.fill(); text(c,s_,-w/2+322+14*(1-u),y,29,W1,u,0)
        c.restore()
    def gain(d,c,q,L):                                         # what the first pick of an attribute changed
        s=d.s; a=s.pick; col=ATTR[a]; b=s.before; n=s.snap(); f=lambda v,p:('%.*f'%(p,v))
        R=dict(STR=[('MAX HEALTH',f(b['hp'],0),f(n['hp'],0)),('DAMAGE',f(b['dmg'],0),f(n['dmg'],0))],AGI=[('ATTACKS PER SECOND',f(b['aps'],2),f(n['aps'],2)),('ARMOR',f(b['arm'],1),f(n['arm'],1))],INT=[('DODGE COOLDOWN',f(b['cd'],1)+' s',f(n['cd'],1)+' s'),('MANA',f(b['mmp'],0),f(n['mmp'],0))],PER=[('CRITICAL CHANCE',f(b['crit'],0)+'%',f(n['crit'],0)+'%'),('SIGHT RANGE',f(b['det'],0),f(n['det'],0))])[a]
        k=back(q/.2)*clamp((L-q)/.14,0,1)
        if k<=.02: return
        w,h=680,150; c.save(); c.translate(W/2,H*.73); c.scale(k,k); rr(c,-w/2,-h/2,w,h,20); c.set_source_rgba(.09,.08,.22,.95); c.fill_preserve(); c.set_source_rgb(*col); c.set_line_width(5); c.stroke(); rr(c,-w/2+18,-h/2+18,h-36,h-36,16); c.set_source_rgb(*mul(col,.75)); c.fill(); c.save(); c.translate(-w/2+h/2,0); attricon(c,a,33); c.restore()
        for j,(nm,o,v) in enumerate(R):
            y=-12+j*52; u=clamp((q-.3-.15*j)/.2,0,1); text(c,nm,-w/2+158,y,22,(.82,.85,1),1,0); text(c,o,w/2-182,y,26,(.7,.72,.88),1,1); c.move_to(w/2-166,y-9); c.line_to(w/2-138,y-9); c.move_to(w/2-146,y-16); c.line_to(w/2-138,y-9); c.line_to(w/2-146,y-2); c.set_source_rgb(1,1,1); c.set_line_width(3); c.stroke(); text(c,v,w/2-122,y,24+8*back(u) if u>0 else 1,mix(col,W1,.25),u,0)
        c.restore()
FAST={}   # walking only: shown faster, fights untouched
def rate(seed,V): return next((k for a,b,k in FAST.get(seed,[]) if a<=V<b),1)
def tmap(seed,T): return T-sum((min(T,b)-a)*(1-1/k) for a,b,k in FAST.get(seed,[]) if T>a)
INS=int(5.1*FPS)
_E={}
def edits(seed):
    if seed in _E: return _E[seed]
    p=f'edits_{seed}.pkl'
    if os.path.exists(p): _E[seed]=pickle.load(open(p,'rb')); return _E[seed]
    s=Sim(seed); cut=set(); ins={}
    while not(s.endV and s.V-s.endV>=END):
        s.frame(); s.ev=[]
        if s.mode=='level':
            if s.lv==2 and .9<s.mt<11.45: cut.add(s.f)
            if s.newstat and s.mt>=s.pickT+1.05:
                if s.f-1 not in cut: ins[s.f]=INS
                cut.add(s.f)
    E=(cut,ins,s.f); pickle.dump(E,open(p,'wb')); _E[seed]=E; return E
def tmap(seed,T):                                  # sim video time -> output time
    cut,ins,N=edits(seed); f=int(T*FPS); return (f-sum(1 for x in cut if x<f)+sum(v for k,v in ins.items() if k<=f))/FPS
def length(seed): return edits(seed)[2]
def part(seed,a,b,out,ck):
    s=pickle.load(open(ck,'rb')); d=Draw(s); cut,ins,N=edits(seed); n=s.f-sum(1 for x in cut if x<s.f)+sum(v for k,v in ins.items() if k<s.f)
    d.hp=s.hp/s.mhp; d.mp=s.mp/s.mmp; d.xp=s.xp/NEED[s.lv-1]; d.ds=s.sp
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W*SC}x{H*SC}','-r','30','-i','-','-c:v','libx264','-b:v','3700k','-maxrate','6500k','-bufsize','13000k','-preset','medium','-threads','2','-pix_fmt','yuv420p',out+'.tmp.mp4'],stdin=subprocess.PIPE)
    while s.f<b:
        s.frame(); d.tick()
        if s.f in ins:
            for i in range(ins[s.f]):
                if n%2==0: d.ins=i/FPS; p.stdin.write(d.frame().tobytes())
                n+=1
            d.ins=None
        if s.f in cut: continue
        if n%2==0: p.stdin.write(d.frame().tobytes())
        n+=1
    p.stdin.close(); assert p.wait()==0; os.replace(out+'.tmp.mp4',out); print(out,flush=True)
if __name__=='__main__':
    seed=int(sys.argv[1]); world(); macro(); CH=1800
    if '--stills' in sys.argv:
        ts=[float(v) for v in sys.argv[-1].split(',')]; s=Sim(seed); d=Draw(s); F=[]; want={int(t*FPS) for t in ts}
        for f in range(max(want)+1):
            s.frame(); d.tick(); s.ev=[]
            if f in want: F.append(d.frame())
        F=F[:len(F)//2*2]; cv2.imwrite('sheet6.jpg',np.vstack([np.hstack(F[i:i+2]) for i in range(0,len(F),2)]))
    else:                                   # checkpoints first, then 30 s files that can be resumed
        from multiprocessing import Pool
        s=Sim(seed); J=[]; os.makedirs('parts8',exist_ok=True)
        while not(s.endV and s.V-s.endV>=END):
            if s.f%CH==0: ck=f'parts8/{seed}_{s.f}.pkl'; s.ev=[]; pickle.dump(s,open(ck,'wb')); J.append([seed,s.f,s.f+CH,f'parts8/{seed}_{s.f:06d}.mp4',ck])
            s.frame()
        J[-1][2]=s.f; print(s.f/FPS,'s',len(J),'parts8',flush=True); todo=[j for j in J if not os.path.exists(j[3])]
        with Pool(2) as P: P.starmap(part,todo,chunksize=1)
        open('l8.txt','w').write(''.join(f"file {j[3]}\n" for j in J)); subprocess.check_call('ffmpeg -y -loglevel error -f concat -i l8.txt -c copy '+sys.argv[2],shell=True)
