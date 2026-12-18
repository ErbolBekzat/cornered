"""Look from film.py: dark teal ground, faint grid, faceted pines/rocks/crystals, glowing faceted shapes, edged dark HUD."""
import sys,math,random,os
import numpy as np, cv2, cairocffi as C
import rfx_base as R
from rfx_base import *
import renderhd as HD
def hx(h): h=h.lstrip('#'); v=[int(h[i:i+2],16)/255 for i in range(0,len(h),2)]; return tuple(v) if len(v)==4 else (*v,1.)
def P(c,col): c.set_source_rgba(*hx(col)) if isinstance(col,str) else c.set_source_rgba(*col)
def pt(x,y,r,a): return x+r*math.cos(a),y+r*math.sin(a)
def ring(x,y,r,n=4,a=0): return [pt(x,y,r,a+i*math.tau/n) for i in range(n)]
def fpoly(c,q,col): poly(c,q); P(c,col); c.fill()
def fline(c,q,col,w=1): c.move_to(*q[0]); [c.line_to(*p) for p in q[1:]]; P(c,col); c.set_line_width(w); c.stroke()
def glow(c,x,y,r,col,k=.5):
    co=hx(col)[:3]; g=C.RadialGradient(x,y,0,x,y,r); g.add_color_stop_rgba(0,*co,k); g.add_color_stop_rgba(.5,*co,k*.25); g.add_color_stop_rgba(1,*co,0); c.set_source(g); c.arc(x,y,r,0,7); c.fill()
def rock(c,x,y,r,rg):
    q=[pt(x,y,r*rg.uniform(.73,1.2),i*math.tau/7) for i in range(7)]; fpoly(c,[(a+6,b+10) for a,b in q],'#03102199')
    for i,col in enumerate(['#2b4350','#233747','#354c55','#52686a','#72908b','#536f72','#425563']): fpoly(c,[q[i-1],q[i],(x-4,y-r*.44)],col)
def pine(c,x,y,r):
    c.arc(x+10,y+5,r*.72,0,7); P(c,'#01111c87'); c.fill()
    for i in range(3):
        a=y-i*r*.48; w=r*(1-i*.18); t=(x,a-w*1.5)
        fpoly(c,[(x-w,a),t,(x+w,a),(x,a+w*.32)],['#083738','#095044','#106451'][i]); fpoly(c,[(x-w,a),t,(x,a+w*.32)],['#0d5145','#18715a','#24906b'][i]); fline(c,[(x-w,a),t],'#64ce9770',1.5)
def crystal(c,x,y,r):
    glow(c,x,y-r,r*2.2,'#7734fb',.38)
    for j in (-1,1,0):
        h=r*(1.9 if not j else 1.1); a=x+j*r*.87; q=[(a,y-h),(a+r*.36,y-h*.7),(x+j*r*.7+r*.3,y),(x+j*r*.7,y+r*.18),(x+j*r*.7-r*.33,y),(a-r*.33,y-h*.73)]
        fpoly(c,q,'#5533a1'); fpoly(c,[q[0],q[5],q[4],q[3]],'#9764ea'); fpoly(c,[q[0],q[5],(a,y-h*.55),q[1]],'#ceadff'); fline(c,q[:3],'#edaaff',2)
def edge_fade(im,n=420,col=(20,12,5)):                   # the map's border melts into the night instead of a hard edge
    h,w=im.shape[:2]; c=np.array(col,np.float32)
    def band(sl,t):
        a=im[sl].astype(np.float32); t=(t*t*(3-2*t)).astype(np.float32); im[sl]=(a*t+c*(1-t)).astype(np.uint8)
    r=np.minimum(np.arange(h),np.arange(h)[::-1]); q=np.minimum(np.arange(w),np.arange(w)[::-1])
    ty=np.clip(r/n,0,1)[:,None]; tx=np.clip(q/n,0,1)[None,:]
    for y0 in range(0,h,256):                                 # in strips, so a 290 MB world never goes float at once
        y1=min(h,y0+256); t=np.minimum(ty[y0:y1],tx)
        if t.min()<1: band(np.s_[y0:y1],t[...,None])
    return im
def world_fx():
    if os.path.exists('world_fx.npy'): return np.load('world_fx.npy')
    S=2.5; w,h=int(WW*S),int(WH*S); rg=random.Random(5)
    cw,ch=WW//10,WH//10; reg=np.zeros((ch,cw,3),np.float32)
    for j in range(ch):
        for i in range(cw): reg[j,i,region(i*10+5,j*10+5)]=1
    reg=cv2.GaussianBlur(reg,(0,0),5); n=np.random.default_rng(3); v=np.ones((ch,cw),np.float32)
    for a in (6,15,40,100): v+=cv2.resize(n.normal(0,.09,(max(2,a*ch//300),max(2,a*2*cw//520))).astype(np.float32),(cw,ch),interpolation=cv2.INTER_CUBIC)
    base_c=[np.array(q,np.float32) for q in ([16,74,64],[9,50,58],[36,27,77])]
    col=sum(v[...,None]*base_c[g]*reg[...,g:g+1] for g in range(3))+np.array([4,9,19],np.float32)
    yy,xx=np.mgrid[0:ch,0:cw]*10.; d=np.hypot(xx-HD.LAIR[0],yy-HD.LAIR[1]); k=np.clip(1-(d-150)/300,0,1)[...,None]; col=col*(1-k*.5)+np.array([40,22,70],np.float32)*k*.5
    base=cv2.resize(col[...,::-1].clip(0,255).astype(np.uint8),(w,h),interpolation=cv2.INTER_CUBIC)
    gn=cv2.resize(n.normal(0,4,(h//4,w//4)).astype(np.float32),(w,h)); 
    for y0 in range(0,h,800): base[y0:y0+800]=(base[y0:y0+800].astype(np.float32)+gn[y0:y0+800,:,None]).clip(0,255).astype(np.uint8)
    del gn
    im=np.zeros((h,w,4),np.uint8); im[:,:,:3]=base; im[:,:,3]=255; del base
    s=C.ImageSurface.create_for_data(im,C.FORMAT_ARGB32,w,h); c=C.Context(s); c.scale(S,S); c.set_line_cap(C.LINE_CAP_ROUND); c.set_line_join(C.LINE_JOIN_ROUND)
    for i in range(0,WW,56): fline(c,[(i,0),(i,WH)],'#b0fff911',1)
    for i in range(0,WH,56): fline(c,[(0,i),(WW,i)],'#b0fff911',1)
    RV=HD.RIVER
    for lw,co in ((104,'#477567'),(86,'#73b89e'),(78,'#146169'),(60,'#10465d'),(26,'#113650')): c.set_line_width(lw); HD.line(c,RV); P(c,co); c.stroke()
    for _ in range(700): p=rg.choice(RV); a=p[0]+rg.uniform(-26,22); b=p[1]+rg.uniform(-30,30); fline(c,[(a,b),(a+rg.uniform(3,29),b)],'#6ffaff42',1.5)
    bi=min(range(len(HD.PATHS[0])),key=lambda i:min(math.hypot(HD.PATHS[0][i][0]-p[0],HD.PATHS[0][i][1]-p[1]) for p in RV)); bx,by=HD.PATHS[0][bi]
    c.save(); c.translate(bx,by); c.rotate(-.25)
    for k in range(-6,7): rr(c,k*11-5,-24,10,48,2); P(c,'#5a6f78' if k%2 else '#6c838b'); c.fill()
    for sg in (-1,1): rr(c,-76,sg*26-4,152,8,3); P(c,'#2b4350'); c.fill()
    c.restore()
    for _ in range(70000):
        a,b=rg.uniform(0,WW),rg.uniform(0,WH); g=region(a,b)
        if min(abs(a-p[0])+abs(b-p[1]) for p in RV[::8])<75: continue
        if g==2: fline(c,[(a,b),(a+rg.uniform(2,13),b-3)],'#b18efe37',1.5)
        else:
            co=rg.choice(['#81dc803d','#00152666']); c.set_line_width(1.5)
            for j in (-1,0,1): c.move_to(a+j*2,b); c.line_to(a+j*5,b-rg.uniform(2,9))
            P(c,co); c.stroke()
    objs=[]
    for k_,x,y,z,q in DECOR:
        if k_=='rock': objs.append(('rock',x,y,30*z))
        elif k_=='tree': objs.append(('pine',x,y,rg.uniform(24,52)))
    def cluster(n,cx,cy,sx,sy,kind):
        for _ in range(n):
            x,y=cx+rg.gauss(0,sx),cy+rg.gauss(0,sy)
            if 0<x<WW and 0<y<WH and math.hypot(x-HD.LAIR[0],y-HD.LAIR[1])>470 and min(math.hypot(x-p[0],y-p[1]) for p in RV[::4])>80: objs.append((kind if rg.random()>.25 else 'rock',x,y,rg.uniform(15,58)))
    for _ in range(60):
        x,y=rg.uniform(3150,WW),rg.uniform(0,WH)
        if region(x,y)==1: cluster(14,x,y,90,60,'pine')
    for _ in range(26):
        x,y=rg.uniform(0,3100),rg.uniform(850,WH)
        if region(x,y)==0: cluster(9,x,y,80,53,'pine')
    for _ in range(40):
        x,y=rg.uniform(0,WW),rg.uniform(0,850)
        if region(x,y)==2: cluster(7,x,y,80,40,'crystal')
    for k_ in range(10): a=k_*math.tau/10; objs.append(('crystal',HD.LAIR[0]+440*math.cos(a),HD.LAIR[1]+380*math.sin(a),rg.uniform(26,44)))
    s.flush(); np.save('world_fx_bare.npy',edge_fade(im[:,:,:3].copy()))
    for k_,x,y,r in sorted(objs,key=lambda o:o[2]):
        if k_=='rock': rock(c,x,y,r,rg)
        elif k_=='pine': pine(c,x,y,r)
        else: crystal(c,x,y,r)
    for _ in range(1800):
        a,b=rg.uniform(0,WW),rg.uniform(0,WH); co='#eb98ff' if region(a,b)==2 else '#f5f68c'; glow(c,a,b,18,co,.32); c.arc(a,b,rg.uniform(.6,2),0,7); P(c,co); c.fill()
    s.flush(); out=edge_fade(im[:,:,:3].copy()); np.save('world_fx.npy',out); return out
R.world=world_fx
SH={'tri':3,'elite':3,'stalker':3,'boss':3,'circ':24,'swarm':5,'spit':5,'hex':6,'guard':8}
def mixc(a,b,t): return tuple(x+(y-x)*t for x,y in zip(a,b))
def enemy(c,s,e,shadow=False):
    if shadow: return
    K=KIND[e['k']]; k=e['k']; r=e['r']; n=SH[k]; aim=n==3; col=K['col']; A=e['at']; wk=A['t']/A['w'] if A and A['ph']=='wind' else 0
    a=e['a'] if aim else e['rot']; x,y=e['x']+math.sin(s.V*90)*wk*3,e['y']; rr_=r*(1.15 if aim else 1)
    if k=='boss': glow(c,x,y,r*2.5,'#e434ff',.32)
    else: glow(c,x,y,r*2.6,'#%02x%02x%02x'%tuple(int(v*255) for v in col),.32)
    fl=e['fl']>.03 or (wk>.55 and int(s.V*16)%2)
    for kk,cc in ((1,col),(.81,mixc(col,(.2,0,.15),.55)),(.62,mixc(col,(1,1,1),.08)),(.27,mixc(col,(1,.95,.85),.6))):
        fpoly(c,ring(x,y,rr_*kk,n,a),(1,1,1,1) if fl and kk==1 else (*cc,1))
    q=ring(x,y,rr_,n,a); fline(c,q[:2],(*mixc(col,(1,1,1),.7),1),2 if r<60 else 4)
    if k=='boss' and e['hp']<e['m']*.97:
        g=random.Random(4); L=[]
        for i in range(int((1-e['hp']/e['m'])*15)+1):
            ang=g.uniform(0,6.28); px,py=x,y; q=[(px,py)]
            for j in range(4): ang+=g.uniform(-.7,.7); px+=math.cos(ang)*r*.22; py+=math.sin(ang)*r*.22; q.append((px,py))
            L.append(q)
        for w_,co in ((9,(.25,.02,.3,.75)),(3.5,(1,.8,1,.95))):
            for q in L: fline(c,q,co,w_)
    if e['vis'] and e['hp']<e['m']-.5 and k not in BIG:
        w=52*r/30; bx,by=x-w/2,y-rr_-15; rr(c,bx-2,by-2,w+4,9,3); P(c,'#050d18'); c.fill(); rr(c,bx,by,w,5,2); P(c,'#273446'); c.fill(); rr(c,bx,by,max(3,w*e['hp']/e['m']),5,2); P(c,'#ff5060'); c.fill()
R.enemy=enemy
_t0=R.text
def text(c,s_,x,y,sz,col=(1,1,1),al=1,anchor=.5,out=0):
    c.select_font_face('DejaVu Sans',C.FONT_SLANT_NORMAL,C.FONT_WEIGHT_BOLD); c.set_font_size(sz*.92); w=c.text_extents(s_)[4]; c.move_to(x-w*anchor,y); c.text_path(s_)
    c.set_line_join(C.LINE_JOIN_ROUND); c.set_source_rgba(.027,.07,.12,.82*al); c.set_line_width(max(3,sz*.16)); c.stroke_preserve(); c.set_source_rgba(*col[:3],al); c.fill()
R.text=text; R.label=R.label
WHT=hx('#f4ffff'); MINT=hx('#66ffbb'); RED=hx('#ff5060'); GLD=hx('#ffda72'); CY=hx('#58eaff')
def bar(c,x,y,w,h,v,col): rr(c,x-2,y-2,w+4,h+4,3); P(c,'#050d18'); c.fill(); rr(c,x,y,w,h,2); P(c,'#273446'); c.fill(); v>0 and (rr(c,x,y,max(h,w*min(1,v)),h,2),P(c,col),c.fill())
def pan(c,x,y,w,h,r=15): rr(c,x,y,w,h,r); P(c,'#06101ee8'); c.fill_preserve(); P(c,'#567885'); c.set_line_width(1.2); c.stroke()
def hud(d,c,im):
    s=d.s; sc=1280/1600; c.save(); c.scale(sc,sc); Wf,Hf=1600,900
    pan(c,30,28,346,111); pan(c,49,48,66,66,11); c.save(); c.translate(82,81); R.hero(c,s,False,0,0,34/s.size) if s.hp>0 else None; c.restore()
    text(c,s.form and CLASS[s.form[0]].title() or 'Square',133,58,21,WHT,anchor=0); text(c,'LV  %d'%s.lv,355,58,17,GLD,anchor=1)
    lo=s.hp/s.mhp<.25
    for j,(v,m,col) in enumerate(((s.hp,s.mhp,RED if lo else MINT),(s.mp,s.mmp,hx('#52b5ff')))): bar(c,134,76+j*26,130,11,max(0,v)/m,col); text(c,'%d / %d'%(max(0,math.ceil(v)),m),356,87+j*26,15,WHT,anchor=1)
    nm=' '.join(RNAME[max(0,s.reg)]); text(c,nm,800,60,19,WHT)
    for sg in (-1,1): c.save(); w_=len(nm)*7.6; fpoly(c,ring(800+sg*(w_+22),53,5),GLD); c.restore()
    e=s.tg if s.st=='fight' else None
    if e and e['k'] in BIG and e['hp']>0: text(c,'%s    ·    Lv %d'%(BNAME[e['k']].title(),e['lv']),800,102,22,WHT); bar(c,580,120,440,11,e['hp']/e['m'],KIND[e['k']]['col'])
    pan(c,30,791,418,55,12)
    for j,(nm,col) in enumerate(zip(['STR','AGI','INT','PER'],[RED,MINT,CY,GLD])): x=52+j*103; fpoly(c,ring(x,819,7),col); text(c,nm,x+15,825,15,col,anchor=0); text(c,str(s.at[nm]),x+65,826,19,WHT,anchor=.5)
    nd=NEED[min(s.lv,MAXLV)-1]; text(c,'%d / %d XP'%(min(s.xp,nd),nd),1558,828,18,GLD,anchor=1); bar(c,38,860,1524,9,min(1,s.xp/nd),GLD)
    sk=[('DODGE',s.dcd,s.dcm)]+[(k,s.scd.get(k,0),SKILL[k][1]*s.cdm) for k in s.skills]; n=len(sk)
    for j,(k,cd,cm) in enumerate(sk):
        x=800-n*32+j*64; ready=cd<=0; pan(c,x,783,54,54,10); rr(c,x,783,54,54,10); P(c,CY if ready else hx('#567885')); c.set_line_width(2); c.stroke()
        sym={'DODGE':'»','POWER STRIKE':'✦','WHIRLWIND':'@','HEAL':'✚','FIREBALL':'●'}[k]; text(c,sym if ready else '%ds'%math.ceil(cd),x+27,820,27 if ready else 22,CY if ready else WHT)
    for j,k in enumerate(('weapon','armor','boots','ring')):
        x=1176+j*64; it=s.eq.get(k); pan(c,x,783,54,54,10)
        if it: c.save(); c.translate(x+27,810); itemicon(c,k,16,it[4]); c.restore()
    x,y=1483,116; c.arc(x,y,85,0,7); P(c,'#06101ee8'); c.fill_preserve(); P(c,'#567885'); c.set_line_width(2); c.stroke()
    for a in range(-70,71,6):
        for b in range(-70,71,6):
            if math.hypot(a,b)<74:
                wx,wy=s.x+a*9,s.y+b*9
                if not(0<wx<WW and 0<wy<WH): continue
                if not s.seen[int(wy//200)][int(wx//200)]: continue
                g=region(wx,wy); rr(c,x+a,y+b,6,6,1); P(c,['#205449','#165076','#443273'][g]); c.fill()
    for i,(mx,my,k) in s.marks.items():
        a,b=(mx-s.x)/9,(my-s.y)/9
        if math.hypot(a,b)<72: fpoly(c,ring(x+a,y+b,6,3,-math.pi/2),RED)
    c.arc(x,y,6,0,7); P(c,WHT); c.fill(); text(c,'N',x,y-68,12,WHT)
    text(c,'%d KILLS'%s.kills+('   ✝ 1' if s.died else ''),1483,228,15,WHT)
    for v0 in getattr(s,'dlog',[]):                       # first two dodges: point at the slot
        q=s.V-v0; x=800-n*32+27
        if 0<q<3.4:
            a_=clamp(q*5,0,1)*clamp((3.4-q)*3,0,1); c.new_sub_path(); c.arc(x,810,40*(1+.1*math.sin(q*12)),0,6.2832); c.set_source_rgba(*CY[:3],a_); c.set_line_width(4); c.stroke()
            rr(c,x-150,672,300,74,14); c.set_source_rgba(.024,.063,.118,.92*a_); c.fill_preserve(); c.set_source_rgba(*CY[:3],a_); c.set_line_width(1.5); c.stroke()
            text(c,'DODGE USED!',x,704,26,CY,a_); text(c,'RECHARGING  %.0f s'%s.dcm,x,732,17,WHT,a_); fpoly(c,[(x-12,746),(x+12,746),(x,762)],(*CY[:3],a_))
    c.restore(); R.overlay(d,c)
import textwrap
_src=open(R.__file__).read(); _a=_src.index("        k=d.ds if not s.mode and s.slow<=0"); _b=_src.index("    def q(d,t,L)")
exec("def overlay(d,c):\n    s=d.s\n"+textwrap.indent(textwrap.dedent(_src[_a:_b]),'    '),R.__dict__)
R.Draw.hud=hud
def post(d,out):
    s=d.s; h,w=out.shape[:2]; T=s.V
    if not hasattr(R,'VG'): yy,xx=np.mgrid[0:h,0:w]; R.VG=np.clip(1.05-.48*(((xx-w/2)/(w/2))**2+((yy-h/2)/(h/2))**2)*.9,0,1).astype(np.float32)[...,None]
    ov=np.zeros((h,w,4),np.uint8); sf=C.ImageSurface.create_for_data(ov,C.FORMAT_ARGB32,w,h); c=C.Context(sf); k=w/1600
    for j in range(52): c.arc(((j*317+18*math.sin(T+j))%1600)*k,((j*173-13*T)%900)*k,1.6*k,0,7); c.set_source_rgba(1,.97,.6,.66); c.fill()
    sf.flush(); a=ov[:,:,3:4].astype(np.float32)/255.; o=(out.astype(np.float32)*(1-a)+ov[:,:,:3]).clip(0,255)*R.VG; return o.clip(0,255).astype(np.uint8)
R.post=post
if __name__=='__main__':
    ts=[float(v) for v in sys.argv[1].split(',')]; s=Sim(29); d=R.Draw(s); want={int(t*FPS) for t in ts}
    while s.f<max(want)+1:
        s.frame(); d.tick(); s.ev=[]
        if s.f in want: cv2.imwrite(f'fx_{s.f}.png',d.frame()); print('saved',s.f,flush=True)
def macro_fx():
    if os.path.exists('macro_fx.npy'): return np.load('macro_fx.npy')
    MS,MX,MY,MW,MH=R.MS,R.MX,R.MY,R.MW,R.MH; w,h=int(MW*MS),int(MH*MS); rg=random.Random(11)
    L=[(-5200,1200,(.62,.52,.22)),(-3000,-3600,(.30,.62,.78)),(2600,-3200,(.58,.36,.80)),(1800,5900,(.85,.30,.25)),(-4600,5800,(.22,.70,.55)),(7600,-3400,(.35,.75,.90)),(7900,1500,(.82,.28,.48)),(7300,6200,(.85,.66,.22)),(12500,-4500,(.40,.18,.55)),(12300,2500,(.30,.14,.45)),(12600,8000,(.40,.16,.30))]
    cw,ch=MW//125,MH//125; col=np.zeros((ch,cw,3),np.float32); yy,xx=np.mgrid[0:ch,0:cw]; X=MX+xx*125.+62; Y=MY+yy*125.+62
    d=np.stack([np.hypot(px-X+500*np.sin(Y/900),py-Y+500*np.sin(X/1100)) for px,py,_ in L]); k=d.argmin(0)
    for i,(_,_,c) in enumerate(L): col[k==i]=np.array(c,np.float32)
    col=cv2.GaussianBlur(col,(0,0),2.5); f=np.clip(1.15-np.maximum(0,X-5000)/8600,0,1)*np.clip(1.25-np.hypot(np.minimum(0,X),np.maximum(0,np.abs(Y-1500)-1500))/7500,.25,1)
    dm=np.hypot(np.maximum(0,np.maximum(-X,X-R.WW)),np.maximum(0,np.maximum(-Y,Y-R.WH))); f=f*np.clip((dm-200)/1600,0,1)**.8
    base=np.array((5,12,20),np.float32)/255; col=base+(col*.24)*f[...,None]
    img=cv2.resize((col[...,::-1]*255).clip(0,255).astype(np.uint8),(w,h),interpolation=cv2.INTER_CUBIC)
    n=np.random.default_rng(4).normal(0,4,(h,w,1)); img=(img+n).clip(0,255).astype(np.uint8)
    im=np.zeros((h,w,4),np.uint8); im[:,:,:3]=img; im[:,:,3]=255; s=C.ImageSurface.create_for_data(im,C.FORMAT_ARGB32,w,h); c=C.Context(s); c.scale(MS,MS); c.translate(-MX,-MY)
    for i in range(MX,MX+MW,250): fline(c,[(i,MY),(i,MY+MH)],(.69,1,.98,.05),6)
    for j in range(MY,MY+MH,250): fline(c,[(MX,j),(MX+MW,j)],(.69,1,.98,.05),6)
    def onmap(x,y,m=300): return -m<x<R.WW+m and -m<y<R.WH+m
    for px,py,co in L[:8]:
        for _ in range(90):                               # small glowing shapes of every land
            a,dd=rg.uniform(0,6.28),rg.uniform(300,2100); x,y=px+dd*math.cos(a),py+dd*math.sin(a)
            if onmap(x,y): continue
            r=rg.uniform(45,95); hc='#%02x%02x%02x'%tuple(int(v*255) for v in co); glow(c,x,y,r*2.4,hc,.35); n_=rg.choice((3,5,6)); aa=rg.uniform(0,6.28)
            for kk,cc in ((1,co),(.81,mixc(co,(.1,0,.1),.55)),(.62,mixc(co,(1,1,1),.1)),(.27,mixc(co,(1,1,1),.6))): fpoly(c,ring(x,y,r*kk,n_,aa),(*cc,1))
        if onmap(px,py,400): continue
        r=rg.uniform(380,500); n_=rg.choice((5,6,7,8)); aa=rg.random(); hc='#%02x%02x%02x'%tuple(int(v*255) for v in co); glow(c,px,py,r*2.6,hc,.5)
        for kk,cc in ((1,co),(.81,mixc(co,(.1,0,.1),.55)),(.62,mixc(co,(1,1,1),.1)),(.27,mixc(co,(1,1,1),.6))): fpoly(c,ring(px,py,r*kk,n_,aa),(*cc,1))
        fline(c,ring(px,py,r,n_,aa)[:2],(*mixc(co,(1,1,1),.7),1),40)
        for sg in (-1,1): rr(c,px+sg*r*.3-r*.11,py-r*.05,r*.22,r*.09,r*.03); c.set_source_rgba(.03,.03,.08,1); c.fill()
    for _ in range(2600):
        x,y=rg.uniform(MX,MX+MW),rg.uniform(MY,MY+MH)
        if onmap(x,y,0): continue
        glow(c,x,y,90,'#f5f68c',.22); c.arc(x,y,14,0,7); c.set_source_rgba(1,.97,.6,.7); c.fill()
    s.flush(); out=im[:,:,:3].copy(); np.save('macro_fx.npy',out); return out
R.macro=macro_fx
