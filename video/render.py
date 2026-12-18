"""Square Hero - renderer. python3 render.py SEED out.mp4 [--stills 1,5,9]"""
import sys,math,subprocess,os
import numpy as np, cv2, cairocffi as C
from multiprocessing import Process
from sim import *
cv2.setNumThreads(1)
WHITE=(1,1,1); INK=(.075,.07,.17); DUR=30.; TS=40
def bg():
    im=np.zeros((H,W,4),np.uint8); im[:]=(44,24,20,255)
    s=C.ImageSurface.create_for_data(im,C.FORMAT_ARGB32,W,H); c=C.Context(s)
    rr(c,X0-6,Y0-6,X1-X0+12,Y1-Y0+12,18); c.set_source_rgb(.33,.27,.62); c.fill()
    rr(c,X0,Y0,X1-X0,Y1-Y0,13); c.set_source_rgb(.115,.115,.25); c.fill_preserve(); c.clip()
    for j in range(H//TS+1):
        for i in range(W//TS+1):
            x,y=X0+i*TS,Y0+j*TS
            v=.012*((i*7+j*13)%5); c.set_source_rgb(.135+v,.135+v,.295+v*1.6); rr(c,x+1.5,y+1.5,TS-3,TS-3,5); c.fill()
    s.flush(); return im
def rr(c,x,y,w,h,r):
    r=min(r,w/2,h/2); c.new_sub_path(); c.arc(x+w-r,y+r,r,-math.pi/2,0); c.arc(x+w-r,y+h-r,r,0,math.pi/2); c.arc(x+r,y+h-r,r,math.pi/2,math.pi); c.arc(x+r,y+r,r,math.pi,1.5*math.pi); c.close_path()
def poly(c,P):
    c.move_to(*P[0]); [c.line_to(*p) for p in P[1:]]; c.close_path()
def mul(k,f): return tuple(min(1,v*f) for v in k)
def mix(a,b,t): return tuple(x+(y-x)*t for x,y in zip(a,b))
def back(u): u=clamp(u,0,1)-1; return 1+2.7*u**3+1.7*u*u
def ease(u): u=clamp(u,0,1); return u*u*(3-2*u)
def text(c,s,x,y,sz,col=WHITE,al=1,anchor=.5,out=0):
    c.select_font_face('Poppins',C.FONT_SLANT_NORMAL,C.FONT_WEIGHT_BOLD); c.set_font_size(sz)
    w=c.text_extents(s)[4]; c.move_to(x-w*anchor,y); c.text_path(s)
    if out: c.set_line_join(C.LINE_JOIN_ROUND); c.set_source_rgba(*INK,al); c.set_line_width(out); c.stroke_preserve()
    c.set_source_rgba(*col,al); c.fill()
def tri(r): return [(r*1.15,0),(r*math.cos(2.35),r*math.sin(2.35)),(r*math.cos(2.35),-r*math.sin(2.35))]
def enemy(c,e,T,shadow=False):
    K=KIND[e['k']]; q=back(e['age']/.3); 
    if q<=.02: return
    c.save(); wind=e['k']=='dart' and e['st']>.3
    c.translate(e['x']+(5 if shadow else 0)+(math.sin(T*95)*2 if wind else 0),e['y']+(8 if shadow else 0)); c.rotate(e['a']); c.scale(q*(1.35 if e['k']=='dart' and 0<e['st']<=.3 else 1),q)
    r=e['r']; P=tri(r); c.set_line_join(C.LINE_JOIN_ROUND)
    if shadow: poly(c,P); c.set_source_rgba(.03,.02,.1,.45); c.set_line_width(5); c.stroke_preserve(); c.fill(); c.restore(); return
    col=WHITE if e['fl']>0.03 or (wind and int(T*14)%2) else K['col']
    poly(c,P); c.set_source_rgb(1,1,1); c.set_line_width(5 if r<60 else 8); c.stroke_preserve(); c.set_source_rgb(*col); c.fill()
    poly(c,[P[0],P[1],(-r*.71,0)]); c.set_source_rgba(0,0,.1,.16); c.fill()
    # eye
    if r>30:
        for sg in (-1,1):
            c.save(); c.translate(r*.18,sg*r*.2); c.rotate(sg*.45); c.rectangle(-r*.13,-r*.07,r*.26,r*.14); c.set_source_rgb(*INK); c.fill(); c.restore()
        f=1-e['hp']/K['hp']
        if f>0:    # cracks grow with damage
            rg=random.Random(int(e['id']*1e6)); c.set_source_rgba(*INK,.75); c.set_line_width(max(2,r*.035))
            for i in range(int(math.ceil(f*(9 if r>60 else 4)))):
                a=rg.uniform(0,6.28); x=y=0; c.move_to(-r*.1,0)
                for j in range(3): a+=rg.uniform(-.6,.6); x+=math.cos(a)*r*.2; y+=math.sin(a)*r*.2; c.line_to(x-r*.1,clamp(y,-r*.5,r*.5))
            c.stroke()
    else: c.arc(r*.22,0,r*.2,0,7); c.set_source_rgb(*INK); c.fill()
    c.restore()
def star(size,k,n=8):
    P=[]; a0=size*.5
    for i in range(n*2):
        a=i*math.pi/n; r=a0*.98 if i%2 else a0*(1.0+.85*k); P.append((r*math.cos(a),r*math.sin(a)))
    return P
def hero(c,s,x,y,al=1,shadow=False,white=0,spk=None,ghost=False):
    z=s.size*(1+.10*s.sq); body=GOLD if s.form==0 else (1,.72,.15)
    if 'POWER' in s.ups: body=mix(body,(1,.55,.1),.35)
    c.save(); c.translate(x+(6 if shadow else 0),y+(9 if shadow else 0)); c.set_line_join(C.LINE_JOIN_ROUND)
    spd=s.dash>0; sx,sy=1,1
    if spd: c.rotate(math.atan2(s.dy,s.dx)); c.scale(1.22,.84); c.rotate(-math.atan2(s.dy,s.dx))
    k=(1 if s.form else 0) if spk is None else spk
    def col(q): c.set_source_rgba(*((.03,.02,.1,.45) if shadow else (*mix(q,WHITE,white),al)))
    if k>0:
        c.save(); c.rotate(s.spin); poly(c,star(z,k)); 
        if not ghost: col(WHITE); c.set_line_width(5); c.stroke_preserve()
        col((1,.45,.12)); c.fill(); c.restore()
    c.rotate(clamp(s.vx/900,-.22,.22)); h=z/2*(.8 if k>.5 else 1)
    rr(c,-h,-h,2*h,2*h,6)
    if not ghost: col(WHITE); c.set_line_width(6); c.stroke_preserve()
    col(body); c.fill()
    if not shadow and not ghost and white<.6:
        rr(c,-h,h*.35,2*h,h*.65,6); c.set_source_rgba(.8,.35,0,.22); c.fill()
        ex,ey=s.look[0]*h*.22,s.look[1]*h*.2; bl=(s.T%2.7)<.1; ew,eh=h*.26,h*(.07 if bl else .46)
        for sg in (-1,1):
            c.rectangle(ex+sg*h*.38-ew/2,ey-eh/2-h*.05,ew,eh); c.set_source_rgb(*INK); c.fill()
            if spd or s.form: c.save(); c.translate(ex+sg*h*.38,ey-h*.34); c.rotate(sg*-.45); c.rectangle(-h*.28,-h*.1,h*.56,h*.16); c.set_source_rgb(*INK); c.fill(); c.restore()
        if s.flash>0: rr(c,-h,-h,2*h,2*h,6); c.set_source_rgba(1,.15,.25,.75*s.flash); c.fill()
    c.restore()
def icon(c,k,x,y,r):
    c.save(); c.translate(x,y); c.set_line_width(r*.24); c.set_line_cap(C.LINE_CAP_ROUND); c.set_line_join(C.LINE_JOIN_ROUND)
    if k=='POWER': poly(c,[(r*.25,-r),(-r*.6,r*.15),(0,r*.15),(-r*.25,r),(r*.6,-r*.15),(0,-r*.15)]); c.fill()
    elif k=='SPEED':
        for q in (-.55,.15): c.move_to(r*q-.1*r,-r*.65); c.line_to(r*(q+.55),0); c.line_to(r*q-.1*r,r*.65)
        c.stroke()
    elif k=='REACH': c.move_to(-r*.9,0); c.line_to(r*.8,0); c.move_to(r*.25,-r*.55); c.line_to(r*.85,0); c.line_to(r*.25,r*.55); c.stroke()
    elif k=='SIZE': rr(c,-r*.8,-r*.8,r*1.6,r*1.6,4); c.stroke(); rr(c,-r*.3,-r*.3,r*.6,r*.6,2); c.fill()
    elif k=='HEAL': c.rectangle(-r*.25,-r*.8,r*.5,r*1.6); c.rectangle(-r*.8,-r*.25,r*1.6,r*.5); c.fill()
    elif k=='SHOCK':
        c.arc(0,0,r*.22,0,7); c.fill()
        for q in (.55,.95): c.new_sub_path(); c.arc(0,0,r*q,0,6.2832); c.stroke()
    c.restore()
CC={'POWER':(1,.55,.2),'SPEED':(.3,.75,1),'REACH':(.75,.5,1),'SIZE':GOLD,'HEAL':(1,.42,.58),'SHOCK':TEAL}
class Draw:
    def __init__(d,s): d.s=s; d.bg=bg(); d.tl=np.zeros((H//TS+1,W//TS+1,3),np.float32); d.hp=1.; d.xp=0.; d.mask=None
    def lights(d):                       # runs every frame, also on skipped ones
        s=d.s
        for x,y,c,p,R in s.lights:
            for j in range(d.tl.shape[0]):
                for i in range(d.tl.shape[1]):
                    q=math.hypot(X0+i*TS+20-x,Y0+j*TS+20-y)
                    if q<R+18: d.tl[j,i]=np.maximum(d.tl[j,i],np.array(c[::-1],np.float32)*120*p*max(0,1-q/(R+18))**.7)
        s.lights=[]; d.tl*=.975
        d.hp+=(s.hp/s.maxhp-d.hp)*.15; d.xp+=(min(1,s.xp/NEED[s.lv-1])-d.xp)*.25
    def frame(d):
        s=d.s; im=d.bg.copy()
        if d.mask is None:
            m=np.zeros((H,W),np.uint8)
            for j in range(H//TS+1):
                for i in range(W//TS+1): cv2.rectangle(m,(X0+i*TS+2,Y0+j*TS+2),(min(X1,X0+i*TS+37),min(Y1,Y0+j*TS+37)),255,-1)
            d.mask=m
        big=cv2.resize(np.clip(d.tl,0,200).astype(np.uint8),None,fx=TS,fy=TS,interpolation=cv2.INTER_NEAREST)
        sub=np.zeros((H,W,3),np.uint8); h=min(H-Y0,big.shape[0]); w=min(W-X0,big.shape[1]); sub[Y0:Y0+h,X0:X0+w]=big[:h,:w]
        sub=cv2.bitwise_and(sub,sub,mask=d.mask); im[:,:,:3]=cv2.add(im[:,:,:3],sub)
        sf=C.ImageSurface.create_for_data(im,C.FORMAT_ARGB32,W,H); c=C.Context(sf)
        g=np.zeros((H//4,W//4,4),np.uint8); gs=C.ImageSurface.create_for_data(g,C.FORMAT_ARGB32,W//4,H//4); gc=C.Context(gs); gc.scale(.25,.25)
        ox,oy=math.sin(s.f*2.1)*s.shake,math.cos(s.f*2.7)*s.shake; c.save(); c.translate(ox,oy); gc.translate(ox,oy)
        c.save(); c.rectangle(X0,Y0,X1-X0,Y1-Y0); c.clip()
        for p in s.sh:
            k=min(1,(p['life']-p['t'])/.5); c.save(); c.translate(p['x'],p['y']); c.rotate(p['a']); c.scale(k,k); poly(c,p['p']); c.restore()
            c.set_source_rgb(*mul(p['col'],p['sh']*(1-.25*min(1,p['t'])))); c.fill()
        for q in s.gems:
            z=7+1.2*math.sin(s.T*9+q['x']); P=[(q['x'],q['y']-z*1.2),(q['x']+z,q['y']),(q['x'],q['y']+z*1.2),(q['x']-z,q['y'])]
            poly(c,P); c.set_source_rgb(1,1,1); c.set_line_width(3); c.stroke_preserve(); c.set_source_rgb(*TEAL); c.fill()
            gc.arc(q['x'],q['y'],11,0,7); gc.set_source_rgba(*TEAL,.6); gc.fill()
        for e in s.en: enemy(c,e,s.T,True)
        ev=s.mode=='evolve'
        if not ev: hero(c,s,s.x,s.y,shadow=True)
        for e in s.en:
            enemy(c,e,s.T); gc.arc(e['x'],e['y'],e['r']*1.1,0,7); gc.set_source_rgba(*KIND[e['k']]['col'],.28); gc.fill()
            if e['k']=='boss' and e['hp']<KIND['boss']['hp']:
                w=170; y=max(Y0+12,e['y']-e['r']-28); x=clamp(e['x']-w/2,X0+8,X1-w-8); rr(c,x-3,y-3,w+6,16,8); c.set_source_rgb(*INK); c.fill(); rr(c,x,y,max(8,w*e['hp']/46),10,5); c.set_source_rgb(*KIND['boss']['col']); c.fill()
        if ev: c.rectangle(0,0,W,H); c.set_source_rgba(.04,.03,.12,.66*ease(s.mt/.3)); c.fill()
        for r in s.rings:
            u=r['t']/r['d']; R=r['R']*(1-(1-u)**3)
            for cc,lw in ((c,9*(1-u)+1),(gc,26*(1-u))): cc.new_sub_path(); cc.arc(r['x'],r['y'],R,0,6.2832); cc.set_source_rgba(*(mix(r['col'],WHITE,.3)),1-u); cc.set_line_width(lw); cc.stroke()
        if ev: d.evolve(c,gc)
        else:
            n=len(s.trail)
            for i,(x,y,k) in enumerate(s.trail):
                if k: hero(c,s,x,y,al=.30*(i+1)/n,ghost=True); gc.arc(x,y,s.size*.5,0,7); gc.set_source_rgba(1,.7,.2,.12); gc.fill()
            gc.arc(s.x,s.y,s.size*(.8 if not s.form else 1.05),0,7); gc.set_source_rgba(1,.7,.15,.5); gc.fill()
            blink=0.45 if s.inv>.2 and s.flash<=0 and s.form==0 and int(s.T*16)%2 else 1
            hero(c,s,s.x,s.y,al=blink,white=.0)
        for p in s.pops:
            u=p['t']/.7; text(c,p['s'],clamp(p['x'],120,W-120),max(Y0+30,p['y']-s.size*.9-30*(1-(1-u)**3)),27,WHITE,min(1,(1-u)*3),out=6)
        c.restore(); c.restore()
        if s.evoT and s.T-s.evoT<1.5:
            t=s.T-s.evoT; y=Y0+96 if s.y>330 else H-90; c.save(); c.translate(W/2,y); q=back(t/.22); c.scale(q,q); text(c,'SPIKES!',0,0,82,GOLD,min(1,(1.5-t)*5),out=16); c.restore()
        if s.mode=='roll': d.cards(c)
        d.hud(c); gs.flush(); sf.flush()
        gl=cv2.GaussianBlur(g[:,:,:3],(0,0),5); gl=cv2.resize(gl,(W,H),interpolation=cv2.INTER_LINEAR); out=cv2.add(im[:,:,:3],cv2.convertScaleAbs(gl,alpha=.75))
        if s.flash>0: out=cv2.addWeighted(out,1,np.full_like(out,(50,20,200)),.22*s.flash,0)
        if s.evoT and s.T-s.evoT<.28: out=cv2.addWeighted(out,1,np.full_like(out,(150,220,255)),.75*(1-(s.T-s.evoT)/.28),0)
        return out
    def evolve(d,c,gc):
        s=d.s; t=s.mt; n=4; z=s.size; sh=ease(t/.5)*4 if t<.55 else 0; cx,cy=s.x+math.sin(t*90)*sh,s.y+math.cos(t*77)*sh
        glow=ease(t/2.3); gr=C.RadialGradient(cx,cy,0,cx,cy,110+170*glow); gr.add_color_stop_rgba(0,1,.75,.3,.3+.6*glow); gr.add_color_stop_rgba(1,1,.5,.1,0); gc.set_source(gr); gc.paint()
        if t<.55:
            hero(c,s,cx,cy,white=ease((t-.15)/.35))
            h=z/2; c.set_source_rgba(*INK,ease(t/.3)); c.set_line_width(2.5)
            for i in range(1,n):
                q=-h+i*z/n; u=ease((t-.1*i)/.2); c.move_to(cx+q,cy-h); c.line_to(cx+q,cy-h+z*u); c.move_to(cx-h,cy+q); c.line_to(cx-h+z*u,cy+q)
            c.stroke(); return
        out=ease((t-.55)/.55); inn=ease((t-1.45)/.6); k=out*(1-inn); rot=(t-.55)**2*3.1
        NR=135
        for i in range(16):
            ix,iy=i%4,i//4; hx,hy=(ix-1.5)*z/4,(iy-1.5)*z/4; a0=math.atan2(hy,hx)+(.2 if i%2 else 0)
            R=NR*(1+.28*(i%2)); a=i*math.pi/8+rot
            # end position: ring of the new spiked body
            fa=i*math.pi/8; er=(z*.28 if i%2 else z*.5); fx,fy=er*math.cos(fa+rot),er*math.sin(fa+rot)
            bx,by=(hx,hy) if t<1.45 else (fx,fy); x=cx+bx+(R*math.cos(a)-bx)*k; y=cy+by+(R*math.sin(a)-by)*k
            q=z/4*(1+.9*k+.5*inn); c.save(); c.translate(x,y); c.rotate(rot*1.7*(1 if k>0 else 0)+inn*fa); c.rectangle(-q/2,-q/2,q,q)
            c.set_source_rgb(*mix(GOLD,(1,.45,.12),inn if i%2==0 else inn*.3) if k<.97 else GOLD); c.fill_preserve(); c.set_source_rgb(1,1,1); c.set_line_width(2.5); c.stroke(); c.restore()
            gc.arc(x,y,14,0,7); gc.set_source_rgba(1,.75,.25,.6); gc.fill()
        u=ease((t-1.85)/.5)
        if u>0: hero(c,s,cx,cy,white=u*.95+.05,al=u,spk=back((t-2.0)/.3)*.9)
    def cards(d,c):
        s=d.s; w,h,gp=168,150,22; x0=W/2-1.5*w-gp; y0=H-h-58 if s.y<H*.55 else Y0+34
        for i,k in enumerate(s.cards):
            q=back((s.mt-i*.04)/.16); 
            if q<=0.02: continue
            on=(s.cur-1)%3==i and s.cur>0; fin=s.lt>0; al=1
            if fin and not on: al=.35
            x=x0+i*(w+gp)+w/2; y=y0+h/2; z=q*(1.14 if fin and on else 1.05 if on else 1)
            c.save(); c.translate(x,y); c.scale(z,z); rr(c,-w/2,-h/2,w,h,16); c.set_source_rgba(*(mul(CC[k],.55) if not on else CC[k]),al); c.fill_preserve(); c.set_source_rgba(1,1,1,al if on else .35*al); c.set_line_width(6 if on else 3); c.stroke()
            c.set_source_rgba(1,1,1,al); icon(c,k,0,-18,29); text(c,k,0,56,25,WHITE,al); c.restore()
    def hud(d,c):
        s=d.s; x,y,w=100,16,330
        rr(c,24,14,58,50,12); c.set_source_rgb(*GOLD); c.fill(); text(c,str(s.lv),53,51,34,INK)
        low=s.hp/s.maxhp<.3 and int(s.T*6)%2
        rr(c,x,y,w,24,12); c.set_source_rgb(.27,.12,.25); c.fill()
        if d.hp>.02: rr(c,x,y,max(20,w*d.hp),24,12); c.set_source_rgb(*((1,.75,.75) if low else (1,.31,.43))); c.fill()
        rr(c,x,y+31,w,14,7); c.set_source_rgb(.1,.23,.3); c.fill()
        if d.xp>.02 or s.mode!='play': rr(c,x,y+31,max(14,w*(1 if s.mode!='play' else d.xp)),14,7); c.set_source_rgb(*TEAL); c.fill()
        for i,u in enumerate(s.ups):
            X=466+i*60; rr(c,X,14,50,50,12); c.set_source_rgb(*mul(CC[u],.9)); c.fill(); c.set_source_rgb(1,1,1); icon(c,u,X+25,39,14)
        rr(c,W-82,14,58,50,12)
        if s.form==0: c.set_source_rgb(.2,.18,.42); c.fill(); text(c,'?',W-53,51,36,(.75,.68,1))
        else:
            c.set_source_rgb(.34,.2,.42); c.fill(); c.save(); c.translate(W-53,39); poly(c,star(26,1)); c.set_source_rgb(1,.45,.12); c.fill(); c.rectangle(-9,-9,18,18); c.set_source_rgb(*GOLD); c.fill(); c.restore()
        text(c,str(s.kills),W-146,51,34,WHITE,anchor=1); c.save(); c.translate(W-118,40); c.rotate(-math.pi/2); poly(c,tri(15)); c.set_source_rgb(*CORAL); c.fill(); c.restore()
def part(seed,a,b,out):
    s=Sim(seed); d=Draw(s)
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','18','-preset','medium','-threads','2','-pix_fmt','yuv420p',out+'.tmp.mp4'],stdin=subprocess.PIPE)
    for f in range(b):
        s.step(); d.lights()
        if f>=a: p.stdin.write(d.frame().tobytes())
    p.stdin.close(); assert p.wait()==0; os.replace(out+'.tmp.mp4',out)
if __name__=='__main__':
    seed=int(sys.argv[1]); N=int(DUR*FPS)
    if '--stills' in sys.argv:
        ts=[float(v) for v in sys.argv[-1].split(',')]; s=Sim(seed); d=Draw(s); F=[]
        for f in range(N):
            s.step(); d.lights()
            if any(abs(f-int(t*FPS))<1 for t in ts): F.append(d.frame())
        F=F[:len(F)//2*2]; cv2.imwrite('sheet.jpg',np.vstack([np.hstack(F[i:i+2]) for i in range(0,len(F),2)]))
    else:
        m=N//2; P=[Process(target=part,args=(seed,0,m,'a.mp4')),Process(target=part,args=(seed,m,N,'b.mp4'))]; [p.start() for p in P]; [p.join() for p in P]
        open('l.txt','w').write("file a.mp4\nfile b.mp4\n"); subprocess.check_call('ffmpeg -y -loglevel error -f concat -i l.txt -c copy '+sys.argv[2],shell=True)
