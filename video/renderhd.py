"""High-detail look: painted world without a grid, river, paths, ruins, canopies, soft shadows, light and particles."""
import sys,math,random,os
import numpy as np, cv2, cairocffi as C
import rhd_base as R
from rhd_base import *
WSH=2.5
def noise(w,h,cells,seed,oct=4):
    g=np.random.default_rng(seed); out=np.zeros((h,w),np.float32); a=1.; tot=0
    for o in range(oct):
        n=g.random((max(2,int(h/cells*2**o)),max(2,int(w/cells*2**o)))).astype(np.float32); out+=a*cv2.resize(n,(w,h),interpolation=cv2.INTER_CUBIC); tot+=a; a*=.5
    out/=tot; return (out-out.min())/(out.max()-out.min())
def crom(P,n=14):                                   # smooth curve through points
    P=[P[0]]+P+[P[-1]]; o=[]
    for i in range(1,len(P)-2):
        p0,p1,p2,p3=P[i-1],P[i],P[i+1],P[i+2]
        for k in range(n):
            u=k/n; u2=u*u; u3=u2*u; o.append(tuple(.5*((2*p1[j])+(-p0[j]+p2[j])*u+(2*p0[j]-5*p1[j]+4*p2[j]-p3[j])*u2+(-p0[j]+3*p1[j]-3*p2[j]+p3[j])*u3) for j in (0,1)))
    o.append(P[-2]); return o
def line(c,P): c.move_to(*P[0]); [c.line_to(*p) for p in P[1:]]
RIVER=crom([(-40,1120),(430,1430),(560,1920),(420,2380),(600,3060)])
PATHS=[crom([(150,2120),(700,1960),(1250,1790),(1720,1930),(2150,2230),(2380,2330)]),crom([(1250,1790),(1560,1420),(2300,1150),(3050,1330),(3600,1760),(4300,2050)]),crom([(1560,1420),(1200,1000),(1400,650),(1750,380)])]
LAIR=(2380,2480)
def world_hd():
    if os.path.exists('world_hd.npy'): return np.load('world_hd.npy')
    S=WSH; w,h=int(WW*S),int(WH*S); rg=random.Random(21)
    # --- ground colour: biome weights blurred into each other, three noise octaves
    cw,ch=WW//10,WH//10; reg=np.zeros((ch,cw,3),np.float32)
    for j in range(ch):
        for i in range(cw): reg[j,i,region(i*10+5,j*10+5)]=1
    reg=cv2.GaussianBlur(reg,(0,0),6); n1=noise(cw,ch,60,1); n2=noise(cw,ch,14,2); n3=noise(cw,ch,5,3)
    P=[[(.16,.36,.22),(.31,.55,.29),(.42,.56,.26)],[(.07,.19,.17),(.12,.30,.23),(.20,.33,.20)],[(.24,.22,.32),(.36,.33,.44),(.46,.42,.52)]]
    col=np.zeros((ch,cw,3),np.float32)
    for g in range(3):
        a,b,cc=[np.array(q,np.float32) for q in P[g]]; m=(a+(b-a)*n1[...,None]*1.15).clip(0,1); m=m+(cc-m)*np.clip((n2[...,None]-.62)*3,0,1)*.7; m*=(.9+.2*n3[...,None]); col+=m*reg[...,g:g+1]
    # scorched ground around the giant's lair, darker water edge
    yy,xx=np.mgrid[0:ch,0:cw]*10.; d=np.hypot(xx-LAIR[0],yy-LAIR[1]); k=np.clip(1-(d-180)/260,0,1)[...,None]*.75; col=col*(1-k)+np.array((.24,.18,.15),np.float32)*k
    base=cv2.resize((col[...,::-1]*255).clip(0,255).astype(np.uint8),(w,h),interpolation=cv2.INTER_CUBIC)
    gn=(noise(w//6,h//6,3,9,2)*28-14).astype(np.int16); gn=cv2.resize(gn.astype(np.float32),(w,h),interpolation=cv2.INTER_LINEAR)
    for y0 in range(0,h,800): sl=base[y0:y0+800].astype(np.int16)+gn[y0:y0+800,:,None].astype(np.int16); base[y0:y0+800]=sl.clip(0,255).astype(np.uint8)
    del gn
    # --- objects
    trees=[(x,y,z,q) for k,x,y,z,q in DECOR if k=='tree']; rocks=[(x,y,z,q) for k,x,y,z,q in DECOR if k=='rock']
    for _ in range(520):
        x,y=rg.uniform(3150,WW),rg.uniform(0,WH)
        if region(x,y)==1: trees.append((x,y,rg.uniform(.8,1.5),rg.random()))
    for _ in range(70):
        x,y=rg.uniform(0,3000),rg.uniform(800,WH)
        if region(x,y)==0 and math.hypot(x-LAIR[0],y-LAIR[1])>520 and min(math.hypot(x-p[0],y-p[1]) for p in RIVER)>90: trees.append((x,y,rg.uniform(.9,1.3),rg.random()))
    for _ in range(160):
        x,y=rg.uniform(0,WW),rg.uniform(0,900)
        if region(x,y)==2: rocks.append((x,y,rg.uniform(1.2,2.4),rg.random()))
    bush=[]
    for _ in range(260):
        x,y=rg.uniform(0,3100),rg.uniform(800,WH)
        if region(x,y)==0 and min(math.hypot(x-p[0],y-p[1]) for p in RIVER[::3])>70: bush.append((x,y,rg.uniform(.7,1.3),rg.random()))
    ruins=[]
    for i in range(14): a=i*math.tau/14+.1; ruins.append(('pillar',LAIR[0]+430*math.cos(a),LAIR[1]+430*math.sin(a)*.85,1.+.3*rg.random(),rg.random()))
    for _ in range(9): a=rg.uniform(0,6.28); d_=rg.uniform(470,620); ruins.append(('wall',LAIR[0]+d_*math.cos(a),LAIR[1]+d_*math.sin(a),rg.uniform(.8,1.3),a))
    for p in ((1900,1250),(820,2480),(2750,1700),(1500,2700)):
        for _ in range(3): ruins.append(('pillar' if rg.random()<.6 else 'wall',p[0]+rg.uniform(-120,120),p[1]+rg.uniform(-90,90),rg.uniform(.8,1.1),rg.random()*6))
    # --- soft shadow mask at quarter size
    q=.25; sm=np.zeros((int(h*q),int(w*q),4),np.uint8); ss=C.ImageSurface.create_for_data(sm,C.FORMAT_ARGB32,sm.shape[1],sm.shape[0]); sc=C.Context(ss); sc.scale(S*q,S*q); sc.set_source_rgba(0,0,0,1)
    for x,y,z,_ in trees: sc.arc(x+16*z,y+22*z,62*z,0,7); sc.fill()
    for x,y,z,_ in rocks: sc.arc(x+10*z,y+14*z,34*z,0,7); sc.fill()
    for x,y,z,_ in bush: sc.arc(x+6,y+10,24*z,0,7); sc.fill()
    for k,x,y,z,_ in ruins: sc.arc(x+12,y+18,(26 if k=='pillar' else 46)*z,0,7); sc.fill()
    sc.set_line_width(46); line(sc,RIVER); sc.stroke()
    ss.flush(); a=cv2.GaussianBlur(sm[:,:,3],(0,0),9); a=cv2.resize(a,(w,h),interpolation=cv2.INTER_LINEAR)
    for y0 in range(0,h,800): sl=base[y0:y0+800].astype(np.float32)*(1-.5*a[y0:y0+800,:,None]/255.); base[y0:y0+800]=sl.astype(np.uint8)
    del a,sm
    im=np.zeros((h,w,4),np.uint8); im[:,:,:3]=base; im[:,:,3]=255; del base
    s=C.ImageSurface.create_for_data(im,C.FORMAT_ARGB32,w,h); c=C.Context(s); c.scale(S,S); c.set_line_cap(C.LINE_CAP_ROUND); c.set_line_join(C.LINE_JOIN_ROUND)
    # paths
    for P in PATHS:
        for lw,co in ((44,(.30,.25,.17,.55)),(34,(.55,.45,.30,.9)),(20,(.62,.52,.35,.7))): c.set_line_width(lw); line(c,P); c.set_source_rgba(*co); c.stroke()
        for p in P[::2]:
            for _ in range(2): c.arc(p[0]+rg.uniform(-13,13),p[1]+rg.uniform(-13,13),rg.uniform(1.5,3.5),0,7); c.set_source_rgba(.42,.36,.27,.9); c.fill()
    # river
    for lw,co in ((86,(.22,.20,.13,.85)),(70,(.23,.43,.42,1)),(56,(.16,.36,.50,1)),(34,(.18,.43,.60,1)),(12,(.26,.55,.70,1))): c.set_line_width(lw); line(c,RIVER); c.set_source_rgba(*co); c.stroke()
    for i in range(0,len(RIVER)-2,1):
        p,n_=RIVER[i],RIVER[i+1]; dx,dy=n_[0]-p[0],n_[1]-p[1]; L=math.hypot(dx,dy)+1e-3
        for _ in range(2):
            o=rg.uniform(-22,22); x,y=p[0]-dy/L*o,p[1]+dx/L*o; l=rg.uniform(8,22); c.move_to(x,y); c.line_to(x+dx/L*l,y+dy/L*l); c.set_source_rgba(.75,.92,1,rg.uniform(.15,.45)); c.set_line_width(2.2); c.stroke()
    for p in RIVER[::5]:
        for _ in range(2): o=rg.choice((-1,1))*rg.uniform(36,46); c.arc(p[0]+o*.7,p[1]+rg.uniform(-10,10),rg.uniform(4,8),0,7); c.set_source_rgb(.38,.36,.42); c.fill()
    # bridge where the west path crosses
    bi=min(range(len(PATHS[0])),key=lambda i:min(math.hypot(PATHS[0][i][0]-p[0],PATHS[0][i][1]-p[1]) for p in RIVER)); bx,by=PATHS[0][bi]; a=math.atan2(PATHS[0][bi+1][1]-PATHS[0][bi-1][1],PATHS[0][bi+1][0]-PATHS[0][bi-1][0])
    c.save(); c.translate(bx,by); c.rotate(a); rr(c,-74,-26,148,52,6); c.set_source_rgba(0,0,0,.35); c.fill()
    for k in range(-6,7): rr(c,k*11-5,-24,10,48,2); c.set_source_rgb(*(.55,.38,.22) if k%2 else (.62,.44,.26)); c.fill()
    for sg in (-1,1): rr(c,-76,sg*26-4,152,8,3); c.set_source_rgb(.36,.24,.14); c.fill()
    c.restore()
    # grass blades and flowers
    for _ in range(46000):
        x,y=rg.uniform(0,WW),rg.uniform(0,WH); g=region(x,y)
        if g==2 and rg.random()<.75: continue
        if min(abs(x-p[0])+abs(y-p[1]) for p in RIVER[::6])<70: continue
        base_=((.20,.42,.24),(.30,.56,.30),(.40,.62,.30))[rg.randrange(3)] if g==0 else ((.10,.26,.20),(.16,.36,.25),(.24,.40,.22))[rg.randrange(3)] if g==1 else ((.36,.33,.42),(.44,.40,.50),(.30,.30,.36))[rg.randrange(3)]
        z=rg.uniform(.7,1.3); c.set_line_width(2.2*z)
        for k in range(rg.choice((2,3,4))): a=rg.uniform(-.6,.6); c.move_to(x+k*3-4,y); c.curve_to(x+k*3-4,y-6*z,x+k*3-4+a*8,y-10*z,x+k*3-4+a*12*z,y-14*z)
        c.set_source_rgb(*base_); c.stroke()
    for _ in range(650):
        x,y=rg.uniform(0,3100),rg.uniform(800,WH)
        if region(x,y)!=0 or math.hypot(x-LAIR[0],y-LAIR[1])<600: continue
        co=rg.choice(((1,.78,.85),(1,.92,.5),(.78,.85,1),(1,1,1),(.95,.6,.95)))
        for _ in range(rg.randrange(2,6)): fx,fy=x+rg.uniform(-16,16),y+rg.uniform(-12,12); [c.arc(fx+3.2*math.cos(k*1.257),fy+3.2*math.sin(k*1.257),2.6,0,7) for k in range(5)]; c.set_source_rgb(*co); c.fill(); c.arc(fx,fy,1.8,0,7); c.set_source_rgb(1,.85,.35); c.fill()
    # ruins
    for k,x,y,z,qq in sorted(ruins,key=lambda o:o[2]):
        c.save(); c.translate(x,y); c.scale(z,z)
        if k=='pillar':
            O=lambda R_,dx=0,dy=0:poly(c,[(dx+R_*math.cos(i*.785+.39),dy+R_*math.sin(i*.785+.39)) for i in range(8)])
            O(25,0,5); c.set_source_rgb(.30,.28,.33); c.fill(); O(23); c.set_source_rgb(.56,.54,.58); c.fill(); O(17,-2,-2); c.set_source_rgb(.68,.66,.69); c.fill(); O(10,-3,-3); c.set_source_rgb(.60,.58,.62); c.fill()
            poly(c,[(6,-22),(16,-14),(9,-8)]); c.set_source_rgb(.30,.28,.33); c.fill()
            for i in range(3): c.arc(-26+i*9,26+(i%2)*4,4,0,7); c.set_source_rgb(.55,.53,.56); c.fill()
        else:
            c.rotate(qq)
            for i in range(-2,3): h_=rg.uniform(.6,1.); rr(c,i*20-9,-10,18,20,3); c.set_source_rgb(*(.58,.56,.58) if i%2 else (.66,.64,.66)); c.fill(); rr(c,i*20-9,-10,18,6,2); c.set_source_rgba(1,1,1,.18); c.fill()
        c.restore()
    for _ in range(22): a=rg.uniform(0,6.28); d_=rg.uniform(120,360); x,y=LAIR[0]+d_*math.cos(a),LAIR[1]+d_*math.sin(a); c.save(); c.translate(x,y); c.rotate(rg.uniform(0,6)); rr(c,-14,-2.5,28,5,2.5); c.set_source_rgb(.86,.82,.74); c.fill(); [c.arc(sg*14,0,4,0,7) for sg in (-1,1)]; c.fill(); c.restore()
    # rocks (same places the square rests behind)
    for x,y,z,qq in sorted(rocks,key=lambda o:o[1]):
        r_=random.Random(qq); c.save(); c.translate(x,y); c.scale(z,z); Pp=[(30*math.cos(i*.9+qq*3)*r_.uniform(.8,1.15),24*math.sin(i*.9+qq*3)*r_.uniform(.75,1.)) for i in range(7)]
        poly(c,Pp); c.set_source_rgb(.30,.27,.38); c.fill(); poly(c,[(a*.92-3,b*.85-6) for a,b in Pp]); c.set_source_rgb(.50,.46,.62); c.fill(); poly(c,[(a*.55-8,b*.5-10) for a,b in Pp]); c.set_source_rgb(.62,.58,.74); c.fill()
        c.move_to(-4,-8); c.line_to(6,4); c.set_source_rgba(.25,.22,.32,.7); c.set_line_width(2); c.stroke(); c.restore()
    # bushes
    for x,y,z,qq in sorted(bush,key=lambda o:o[1]):
        r_=random.Random(qq); B=[(r_.uniform(-14,14)*z,r_.uniform(-8,8)*z,r_.uniform(11,16)*z) for _ in range(4)]
        for dx,dy,rr_ in B: c.arc(x+dx,y+dy+3,rr_,0,7); c.set_source_rgb(.12,.30,.18); c.fill()
        for dx,dy,rr_ in B: c.arc(x+dx-2,y+dy-1,rr_*.86,0,7); c.set_source_rgb(.20,.46,.26); c.fill()
        for dx,dy,rr_ in B: c.arc(x+dx-4,y+dy-4,rr_*.45,0,7); c.set_source_rgb(.30,.58,.32); c.fill()
        if r_.random()<.35:
            for _ in range(3): c.arc(x+r_.uniform(-14,14)*z,y+r_.uniform(-8,6)*z,2.6,0,7); c.set_source_rgb(.95,.3,.35); c.fill()
    # tree canopies
    for x,y,z,qq in sorted(trees,key=lambda o:o[1]):
        r_=random.Random(qq); g=region(x,y); B=[(0,0,40)]+[(r_.uniform(-26,26),r_.uniform(-22,18),r_.uniform(20,30)) for _ in range(5)]
        pal=((.08,.24,.18),(.13,.36,.24),(.22,.48,.30),(.36,.60,.34)) if g!=1 else ((.04,.15,.13),(.07,.24,.19),(.12,.34,.24),(.22,.46,.28))
        c.arc(x,y+30*z,7*z,0,7); c.set_source_rgb(.25,.17,.11); c.fill()
        for i,(co,k,o) in enumerate(((pal[0],1.,0),(pal[1],.86,-4),(pal[2],.6,-10),(pal[3],.28,-15))):
            for dx,dy,rr_ in B: c.arc(x+dx*z+o*.4*z,y+dy*z+o*z,rr_*k*z,0,7)
            c.set_source_rgb(*co); c.fill()
        if g==1 and r_.random()<.25:
            for _ in range(4): c.arc(x+r_.uniform(-30,30)*z,y+r_.uniform(-26,20)*z,3,0,7); c.set_source_rgb(.85,.95,.55); c.fill()
    s.flush(); out=im[:,:,:3].copy(); np.save('world_hd.npy',out); return out
R.world=world_hd
VIG=None
def post(d,out):
    global VIG
    s=d.s; h,w=out.shape[:2]; T=s.V; z=s.cz; vx,vy=s.vw
    if VIG is None: yy,xx=np.mgrid[0:h,0:w]; r=np.hypot((xx-w/2)/(w/2),(yy-h/2)/(h/2)); VIG=np.clip(1.08-.42*r**2.2,0,1).astype(np.float32)[...,None]
    g=region(vx,vy); boss=s.tg and s.tg['k']=='boss' and s.st=='fight'
    ov=np.zeros((h,w,4),np.uint8); sf=C.ImageSurface.create_for_data(ov,C.FORMAT_ARGB32,w,h); c=C.Context(sf); sc=w/1280; rg=random.Random(7)
    def W2S(x,y): return ((x-vx)*z+640)*sc,((y-vy)*z+360)*sc
    if g==1:                                             # light shafts and fireflies in the forest
        for i in range(5):
            x0=((i*331+T*8)%1700-200)*sc; c.save(); c.translate(x0,-40*sc); c.rotate(.42); gr=C.LinearGradient(0,0,0,900*sc); gr.add_color_stop_rgba(0,1,.95,.7,.16); gr.add_color_stop_rgba(1,1,.95,.7,0); c.rectangle(-30*sc-i*6*sc,0,(60+i*12)*sc,900*sc); c.set_source(gr); c.fill(); c.restore()
        for i in range(70):
            px,py=rg.uniform(vx-900,vx+900),rg.uniform(vy-560,vy+560); px+=math.sin(T*.7+i)*30; py+=math.cos(T*.5+i*1.3)*20; X,Y=W2S(px,py); a=.5+.5*math.sin(T*3+i*2.1)
            gr=C.RadialGradient(X,Y,0,X,Y,14*sc); gr.add_color_stop_rgba(0,1,1,.6,.9*a); gr.add_color_stop_rgba(1,.8,1,.3,0); c.set_source(gr); c.arc(X,Y,14*sc,0,7); c.fill()
    elif boss:                                            # embers and a red pulse around the giant
        for i in range(90):
            px=rg.uniform(vx-900,vx+900)+math.sin(T+i)*20; py=(rg.uniform(vy-600,vy+600)-T*40*rg.uniform(.6,1.4))%1200+vy-600; X,Y=W2S(px,py); a=rg.uniform(.4,1)
            c.arc(X,Y,rg.uniform(1.5,3.5)*sc,0,7); c.set_source_rgba(1,rg.uniform(.35,.6),.2,a); c.fill()
    else:                                                # drifting pollen and petals
        for i in range(55):
            px=(rg.uniform(vx-900,vx+900)+T*25)%1800+vx-900; py=rg.uniform(vy-560,vy+560)+math.sin(T*1.3+i)*14; X,Y=W2S(px,py)
            if i%3: c.arc(X,Y,2.2*sc,0,7); c.set_source_rgba(1,1,.85,.55); c.fill()
            else: c.save(); c.translate(X,Y); c.rotate(T*2+i); c.scale(1,.55); c.arc(0,0,5*sc,0,7); c.set_source_rgba(1,.8,.88,.8); c.fill(); c.restore()
    sf.flush(); a=ov[:,:,3:4].astype(np.float32)/255.; out=(out.astype(np.float32)*(1-a)+ov[:,:,:3].astype(np.float32)).clip(0,255)
    if g==1: out*=np.array((1.0,1.02,.96),np.float32)
    if boss: out=out*(1-.10*(1-VIG))+np.array((10,8,40),np.float32)*(1-VIG)*.6
    out=out*VIG; out=((out-128)*1.06+128).clip(0,255).astype(np.uint8)
    hs=cv2.cvtColor(out,cv2.COLOR_BGR2HSV); hs[...,1]=cv2.add(hs[...,1],10); return cv2.cvtColor(hs,cv2.COLOR_HSV2BGR)
R.post=post
if __name__=='__main__':
    seed=29; ts=[float(v) for v in sys.argv[1].split(',')]; s=Sim(seed); old=None
    import rhd_base
    d=Draw(s); F=[]; want={int(t*FPS) for t in ts}
    while s.f<max(want)+1:
        s.frame(); d.tick(); s.ev=[]
        if s.f in want: cv2.imwrite(f'hd_{s.f}.png',d.frame()); print('saved',s.f,flush=True)
