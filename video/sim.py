"""Square Hero - simulation. Deterministic per seed; nothing about the outcome is scripted.
Only the enemy spawn schedule depends on time. The hero is a bot that picks its own dashes."""
import math, random
W,H=1280,720; FPS=60
X0,Y0,X1,Y1=24,84,W-24,H-24          # arena
NEED=[4,7,11,70,90]                   # xp for each level
CORAL=(1.0,.35,.37); ORANGE=(1.0,.60,.18); PURPLE=(.69,.38,1.0); GOLD=(1.0,.82,.25); TEAL=(.22,.88,.78)
KIND={'tri':dict(r=22,hp=1,sp=118,dmg=15,xp=1,col=CORAL),
      'dart':dict(r=18.5,hp=1,sp=130,dmg=21,xp=1,col=ORANGE),
      'heavy':dict(r=40,hp=3,sp=74,dmg=28,xp=3,col=PURPLE),
      'boss':dict(r=118,hp=46,sp=95,dmg=30,xp=30,col=(.83,.25,.85))}
UPS=['POWER','SPEED','REACH','SIZE','HEAL','SHOCK']
def clamp(v,a,b): return a if v<a else b if v>b else v

class Sim:
    def __init__(s,seed,evolve_lv=4):
        s.r=random.Random(seed); s.fx=random.Random(seed+999)
        s.T=0.; s.f=0; s.ts=1.; s.ev=[]; s.evolve_lv=evolve_lv
        s.x,s.y=W*.5,H*.55; s.vx=s.vy=0.; s.hp=s.maxhp=100.; s.size=52.; s.form=0
        s.dash=0.; s.dx,s.dy=1.,0.; s.cd=.9; s.cdmax=.62; s.reach=215.; s.walk=150.; s.dmg=1
        s.shock=False; s.inv=0.; s.lv=1; s.xp=0; s.ups=[]; s.regen=0.
        s.look=(1,0); s.sq=0.; s.spin=0.; s.flash=0.; s.trail=[]
        s.en=[]; s.gems=[]; s.sh=[]; s.rings=[]; s.lights=[]; s.warn=[]; s.pops=[]
        s.mode='play'; s.mt=0.; s.cards=None; s.evoT=None; s.shake=0.; s.hit=0.; s.dead=False
        s.spawnacc=0.; s.wave=0; s.boss=False; s.kills=0; s.minhp=100; s.hits=set(); s.lowflash=0
        s.combo=0; s.combot=0.
        for a in (.3,3.6): s.spawn('tri',s.x+380*math.cos(a),s.y+150*math.sin(a))
    def e(s,k,x=None,a=0): s.ev.append((s.T,k,s.x if x is None else x,a))
    def spawn(s,k,x=None,y=None):
        K=KIND[k]
        if x is None:
            for _ in range(20):
                side=s.r.choice('LRTB'); m=K['r']+6
                x=X0+m if side=='L' else X1-m if side=='R' else s.r.uniform(X0+m,X1-m)
                y=Y0+m if side=='T' else Y1-m if side=='B' else s.r.uniform(Y0+m,Y1-m)
                if math.hypot(x-s.x,y-s.y)>250: break
        s.en.append(dict(k=k,x=x,y=y,vx=0.,vy=0.,a=math.atan2(s.y-y,s.x-x),hp=K['hp'],r=K['r'],age=0.,
            fl=0.,id=s.r.random(),st=0.,kx=0.,ky=0.,wob=s.r.uniform(0,6.28)))
    def director(s,dt):
        t=s.T; n=len(s.en)
        if s.form==0:
            rate=1.3+t*.17; cap=4+t*1.35
            s.spawnacc+=rate*dt
            while s.spawnacc>1:
                s.spawnacc-=1
                if n<cap:
                    u=s.r.random()
                    s.spawn('heavy' if t>6 and u<.16 else 'dart' if t>3.5 and u<.45 else 'tri'); n+=1
        else:
            te=t-s.evoT; s.spawnacc+=(8.5 if te<5 else 3.5)*dt
            while s.spawnacc>1:
                s.spawnacc-=1
                if n<34:
                    u=s.r.random(); s.spawn('heavy' if u<.16 else 'dart' if u<.4 else 'tri'); n+=1
            if te>3.6 and not s.boss:
                s.boss=True; left=s.x>W/2
                s.spawn('boss',X0-130 if left else X1+130,(Y0+Y1)/2); s.e('boss',0 if left else W)
    # ---- effects
    def shatter(s,e,ux,uy,pw=1.):
        K=KIND[e['k']]; r=e['r']; a=e['a']
        P=[(r*1.15*math.cos(a),r*1.15*math.sin(a)),(r*math.cos(a+2.35),r*math.sin(a+2.35)),(r*math.cos(a-2.35),r*math.sin(a-2.35))]
        n=2 if r<30 else 3; R=s.fx; poly=[]
        c=(R.uniform(-.2,.2)*r,R.uniform(-.2,.2)*r)
        rim=[]
        for i in range(3):
            p,q=P[i],P[(i+1)%3]
            for j in range(n):
                u=j/n+(R.uniform(-.12,.12) if j else 0); rim.append((p[0]+(q[0]-p[0])*u,p[1]+(q[1]-p[1])*u))
        for i in range(len(rim)):
            t=[rim[i],rim[(i+1)%len(rim)],c]; mx=sum(p[0] for p in t)/3; my=sum(p[1] for p in t)/3
            L=math.hypot(mx,my)+1e-3; v=R.uniform(90,260)*pw
            s.sh.append(dict(x=e['x']+mx,y=e['y']+my,p=[(p[0]-mx,p[1]-my) for p in t],a=0.,w=R.uniform(-14,14),
                vx=mx/L*v+ux*R.uniform(120,420)*pw,vy=my/L*v+uy*R.uniform(120,420)*pw,t=0.,life=R.uniform(1.8,3.0),
                col=K['col'],sh=R.uniform(.78,1.12)))
        s.lights.append((e['x'],e['y'],K['col'],1.0 if r<30 else 1.6,r*2.6+30))
    def kill(s,e,ux,uy):
        e['hp']=-99; s.kills+=1; s.shatter(e,ux,uy)
        s.combo+=1; s.combot=.8
        s.e('kill',e['x'],(KIND[e['k']]['r'],s.combo)); s.hit=max(s.hit,.028 if e['r']<30 else .06)
        s.shake=max(s.shake,2. if e['r']<30 else 5.)
        for i in range(KIND[e['k']]['xp']):
            a=s.fx.uniform(0,6.28); v=s.fx.uniform(40,150)
            s.gems.append(dict(x=e['x'],y=e['y'],vx=math.cos(a)*v+ux*90,vy=math.sin(a)*v+uy*90,t=0.))
    def damage(s,e,d,ux,uy):
        e['hp']-=d; e['fl']=.12; big=e['k']=='boss'
        kb=40 if big else 330; e['kx']+=ux*kb; e['ky']+=uy*kb
        if e['hp']<=0: s.kill(e,ux,uy); return
        s.e('clank' if big else 'crack',e['x']); s.hit=max(s.hit,.05)
        for _ in range(7 if big else 3):
            a=math.atan2(-uy,-ux)+s.fx.uniform(-1,1); v=s.fx.uniform(150,480); q=s.fx.uniform(5,11)
            s.sh.append(dict(x=e['x']-ux*e['r']*.6,y=e['y']-uy*e['r']*.6,p=[(q,0),(-q*.6,q*.7),(-q*.5,-q*.8)],a=a,w=s.fx.uniform(-14,14),
              vx=math.cos(a)*v,vy=math.sin(a)*v,t=0.,life=1.6,col=KIND[e['k']]['col'],sh=1.))
    # ---- hero brain
    def choose(s):
        best=(-9,0,0,0)
        half=s.size*.62; R=s.reach
        for i in range(48):
            a=i*math.pi/24; ux,uy=math.cos(a),math.sin(a); lx,ly=s.x+ux*R,s.y+uy*R
            hits=0; sc=0.
            for e in s.en:
                if e['age']<.25: continue
                rx,ry=e['x']-s.x,e['y']-s.y; al=rx*ux+ry*uy; pe=abs(rx*uy-ry*ux)
                if 0<al<R+10 and pe<half+e['r']*.8: hits+=1; sc+=1 if e['hp']<=s.dmg else .55
                elif math.hypot(e['x']-lx,e['y']-ly)<85+e['r']: sc-=.0 if s.form else .5
            if not(X0+30<lx<X1-30 and Y0+30<ly<Y1-30): sc-=.45
            if sc>best[0]: best=(sc,hits,ux,uy)
        return best
    def step(s):
        rt=1/FPS; s.T+=rt; s.f+=1
        if s.mode=='roll': s.roll(rt); ts=.05
        elif s.mode=='evolve': ts=0.; s.evolve(rt)
        else: ts=1.
        if s.hit>0: s.hit-=rt; ts=min(ts,.12)
        s.ts+=(ts-s.ts)*(.5 if ts<s.ts else .25); dt=rt*(0 if s.mode=='evolve' else s.ts)
        s.shake*=.86; s.flash=max(0,s.flash-rt*5)
        sdt=dt if s.mode!='evolve' else rt*.12
        s.parts(sdt,rt)
        if dt>0 and not s.dead: s.world(dt)
    def parts(s,dt,rt):
        for p in s.sh:
            p['t']+=dt; p['x']+=p['vx']*dt; p['y']+=p['vy']*dt; p['a']+=p['w']*dt
            k=math.exp(-2.9*dt); p['vx']*=k; p['vy']*=k; p['w']*=k
            if p['x']<X0+5 or p['x']>X1-5: p['vx']*=-.6; p['x']=clamp(p['x'],X0+5,X1-5)
            if p['y']<Y0+5 or p['y']>Y1-5: p['vy']*=-.6; p['y']=clamp(p['y'],Y0+5,Y1-5)
            dx,dy=p['x']-s.x,p['y']-s.y; d=math.hypot(dx,dy); m=s.size*.6+6
            if d<m and s.mode!='evolve': v=180 if s.dash<=0 else 420; p['vx']+=dx/(d+.1)*v*.35; p['vy']+=dy/(d+.1)*v*.35; p['w']+=s.fx.uniform(-3,3)
        s.sh=[p for p in s.sh if p['t']<p['life']][-420:]
        for r in s.rings: r['t']+=rt
        s.rings=[r for r in s.rings if r['t']<r['d']]
        for p in s.pops: p['t']+=rt
        s.pops=[p for p in s.pops if p['t']<.7]
    def world(s,dt):
        s.director(dt)
        s.inv=max(0,s.inv-dt); s.cd-=dt; s.combot-=dt
        if s.combot<0: s.combo=0
        if s.regen>0: q=min(s.regen,30*dt); s.regen-=q; s.hp=min(s.maxhp,s.hp+q)
        s.spin+=dt*(2.2+(11 if s.dash>0 else 0))
        # movement
        if s.dash>0:
            sp=1500; st=sp*dt; s.dash-=st; s.x+=s.dx*st; s.y+=s.dy*st; s.vx,s.vy=s.dx*260,s.dy*260
            if s.x<X0+24 or s.x>X1-24 or s.y<Y0+24 or s.y>Y1-24: s.dash=0
            for e in s.en:
                if e['id'] in s.hits or e['age']<.1: continue
                if math.hypot(e['x']-s.x,e['y']-s.y)<s.size*.66+e['r']*.9+(8 if s.form else 0):
                    s.hits.add(e['id'])
                    if e['k']=='boss':
                        s.damage(e,s.dmg+1,s.dx,s.dy); s.dash=0; s.vx,s.vy=-s.dx*620,-s.dy*620; s.inv=.4; s.shake=9; break
                    s.damage(e,s.dmg,s.dx,s.dy)
            if s.dash<=0: s.land()
        else:
            ax=ay=0.; near=1e9
            for e in s.en:
                dx,dy=s.x-e['x'],s.y-e['y']; d=math.hypot(dx,dy)+.1; near=min(near,d-e['r'])
                rr=(150 if not s.form else 40)+e['r']*1.3
                if d<rr: f=(rr-d)/rr*3; ax+=dx/d*f; ay+=dy/d*f
            g=min(s.gems,key=lambda g:(g['x']-s.x)**2+(g['y']-s.y)**2,default=None)
            if g: d=math.hypot(g['x']-s.x,g['y']-s.y)+1; ax+=(g['x']-s.x)/d*.9; ay+=(g['y']-s.y)/d*.9
            ax+=(W/2-s.x)/900; ay+=((Y0+Y1)/2-s.y)/450
            L=math.hypot(ax,ay); 
            if L>1: ax/=L; ay/=L
            k=1-math.exp(-7*dt); s.vx+=(ax*s.walk-s.vx)*k; s.vy+=(ay*s.walk-s.vy)*k; s.x+=s.vx*dt; s.y+=s.vy*dt
            if s.cd<=0 and s.en:
                sc,h,ux,uy=s.choose()
                if h and (sc>=1.4 or (sc>=.5 and near<150) or s.cd<-.55 and sc>0):
                    s.dash=s.reach; s.dx,s.dy=ux,uy; s.hits=set(); s.e('dash'); s.cd=s.cdmax
            if s.en:
                e=min(s.en,key=lambda e:(e['x']-s.x)**2+(e['y']-s.y)**2); d=math.hypot(e['x']-s.x,e['y']-s.y)+.1
                s.look=(s.look[0]*.85+.15*(e['x']-s.x)/d,s.look[1]*.85+.15*(e['y']-s.y)/d)
        m=s.size*(.55 if not s.form else .92); s.x=clamp(s.x,X0+m,X1-m); s.y=clamp(s.y,Y0+m,Y1-m)
        s.trail.append((s.x,s.y,s.dash>0)); s.trail=s.trail[-12:]
        # enemies
        for i,e in enumerate(s.en):
            K=KIND[e['k']]; e['age']+=dt; e['fl']=max(0,e['fl']-dt); dx,dy=s.x-e['x'],s.y-e['y']; d=math.hypot(dx,dy)+.1
            ta=math.atan2(dy,dx)+(.35*math.sin(e['age']*2.2+e['wob']) if e['k']=='tri' else 0)
            da=(ta-e['a']+math.pi)%(2*math.pi)-math.pi; sp=K['sp']*min(1,e['age']*2)
            if e['k']=='dart':
                e['st']-=dt
                if e['st']<-1.3 and d<260 and e['age']>.8: e['st']=.75     # .75-.3 wind-up, then lunge
                if e['st']>.3: sp=-25
                elif e['st']>0: sp=560; da=0
            e['a']+=clamp(da,-5*dt,5*dt); vx,vy=math.cos(e['a'])*sp,math.sin(e['a'])*sp
            for o in s.en:
                if o is not e:
                    ox,oy=e['x']-o['x'],e['y']-o['y']; m=(e['r']+o['r'])*.95
                    if abs(ox)<m and abs(oy)<m:
                        q=math.hypot(ox,oy)+.1
                        if q<m and not(e['k']=='boss'): vx+=ox/q*(m-q)*9; vy+=oy/q*(m-q)*9
            e['x']+=(vx+e['kx'])*dt; e['y']+=(vy+e['ky'])*dt; k=math.exp(-6*dt); e['kx']*=k; e['ky']*=k
            if e['k']!='boss': e['x']=clamp(e['x'],X0+e['r']*.8,X1-e['r']*.8); e['y']=clamp(e['y'],Y0+e['r']*.8,Y1-e['r']*.8)
            if d<s.size*.5+e['r']*.75+(14 if s.form and e['k']!='boss' else 0) and s.dash<=0 and e['age']>.3 and e['hp']>0:
                if s.form and e['k']!='boss':
                    if e['fl']<=0: s.damage(e,s.dmg,-dx/d,-dy/d)
                elif s.inv<=0:
                    s.hp-=K['dmg']; s.inv=.55; s.flash=1; s.shake=8; s.vx+=dx/d*420; s.vy+=dy/d*420; s.e('hurt'); s.hit=.07
                    e['kx']-=dx/d*260; e['ky']-=dy/d*260; s.minhp=min(s.minhp,s.hp)
                    if s.hp<=0: s.hp=0; s.dead=True; s.e('die')
        s.en=[e for e in s.en if e['hp']>0]
        # gems
        for g in s.gems:
            g['t']+=dt; dx,dy=s.x-g['x'],s.y-g['y']; d=math.hypot(dx,dy)+.1; k=math.exp(-4*dt); g['vx']*=k; g['vy']*=k
            if g['t']>.35 and d<(250 if not s.form else 420): a=2600*(1.1-d/(260 if not s.form else 430))+300; g['vx']+=dx/d*a*dt; g['vy']+=dy/d*a*dt
            g['x']=clamp(g['x']+g['vx']*dt,X0+8,X1-8); g['y']=clamp(g['y']+g['vy']*dt,Y0+8,Y1-8)
            if d<s.size*.5+10 and g['t']>.2: g['t']=99; s.xp+=1; s.sq=1; s.e('gem',g['x'],s.xp/NEED[s.lv-1])
        s.gems=[g for g in s.gems if g['t']<90]; s.sq*=.85
        if s.xp>=NEED[s.lv-1] and s.dash<=0 and s.lv<len(NEED): s.levelup()
    def land(s):
        if s.shock or s.form:
            R=105 if not s.form else 120; s.rings.append(dict(x=s.x,y=s.y,R=R,t=0.,d=.35,col=GOLD)); s.e('shock')
            for e in s.en:
                dx,dy=e['x']-s.x,e['y']-s.y; d=math.hypot(dx,dy)+.1
                if d<R+e['r']*.5 and e['id'] not in s.hits and e['k']!='boss': s.damage(e,1,dx/d,dy/d)
        s.inv=max(s.inv,.16)
    def levelup(s):
        s.xp-=NEED[s.lv-1]; s.lv+=1
        if s.lv==s.evolve_lv: s.mode='evolve'; s.mt=0.; s.hpe=s.hp; s.e('evolve'); return
        s.mode='roll'; s.mt=0.; pool=[u for u in UPS if not(u=='SHOCK' and s.shock)]
        s.r.shuffle(pool); s.cards=pool[:3]; s.pick=s.r.randrange(3); n=6+s.pick+3*0
        s.n=n; s.cur=0; s.lt=0.; s.e('level')
        # tick times slow down towards the end
        g=[1.22**i for i in range(n)]; S=sum(g); acc=.12; s.ticks=[]
        for q in g: acc+=q/S*.62; s.ticks.append(acc)
    def roll(s,rt):
        s.mt+=rt
        while s.cur<s.n and s.mt>=s.ticks[s.cur]: s.cur+=1; s.e('tick',W/2,s.cur)
        if s.cur==s.n and s.lt==0: s.lt=s.mt; s.e('pick',W/2)
        if s.lt and s.mt-s.lt>.38: s.apply(s.cards[s.pick]); s.mode='play'
    def apply(s,u):
        s.ups.append(u)
        if u=='POWER': s.dmg+=1
        if u=='SPEED': s.cdmax*=.72; s.walk*=1.18
        if u=='REACH': s.reach*=1.28
        if u=='SIZE': s.size+=9; s.maxhp+=20; s.hp+=20
        if u=='HEAL': s.regen+=45
        if u=='SHOCK': s.shock=True
        s.inv=max(s.inv,.35); s.rings.append(dict(x=s.x,y=s.y,R=90,t=0.,d=.4,col=TEAL)); s.pops.append(dict(x=s.x,y=s.y,t=0.,s='+ '+u))
    def evolve(s,rt):
        s.mt+=rt
        # glide to the middle so the transformation is never cut off by a wall
        if s.mt<rt*1.5: s.ex,s.ey=s.x,s.y
        u=clamp((s.mt-.1)/.9,0,1); u=u*u*(3-2*u); s.x=s.ex+(W/2-s.ex)*u; s.y=s.ey+((Y0+Y1)/2-s.ey)*u; s.trail=[]
        if s.mt>=2.35:
            s.form=1; s.evoT=s.T; s.mode='play'; s.size=max(s.size,56)+6; s.hp=s.maxhp; s.dmg+=1; s.cdmax=min(s.cdmax,.5)*.8; s.reach*=1.15; s.inv=.6
            s.e('boom'); s.shake=13; s.flash=0
            for q,R in ((.6,300),(.75,460)): s.rings.append(dict(x=s.x,y=s.y,R=R,t=0.,d=q,col=GOLD))
            for e in s.en:
                dx,dy=e['x']-s.x,e['y']-s.y; d=math.hypot(dx,dy)+.1; f=max(0,1-d/520)*1500; e['kx']+=dx/d*f; e['ky']+=dy/d*f
                if d<170 and e['k']!='heavy': s.kill(e,dx/d,dy/d)
            s.en=[e for e in s.en if e['hp']>0]; s.spawnacc=0

if __name__=='__main__':
    import sys
    from multiprocessing import Pool
    def run(sd):
        s=Sim(sd); c=0
        while s.T<30:
            s.step()
            if s.mode=='evolve' and s.mt<.02: s.ds=[]
            c+=sum(1 for e in s.ev if e[1]=='clank'); s.ev=[]
            if s.mode=='evolve' and s.mt<.02: s.te=s.T
            if s.dead: return (sd,'dead',round(s.T,1),s.lv,s.kills,0,0,s.ups)
        te=getattr(s,'te',0); 
        return (sd,'ok',round(te,1),s.lv,s.kills,round(getattr(s,'hpe',0)),round(s.hp),s.ups,c)
    import collections
    with Pool(2) as p: R=p.map(run,range(int(sys.argv[1])))
    ok=[r for r in R if r[1]=='ok']; print('survived',len(ok),'of',len(R),' median dead t',sorted([r[2] for r in R if r[1]=='dead'])[len(R)//2-len(ok)//2-1:][:1])
    good=[r for r in ok if 14<r[2]<18.3 and r[5]<=34 and r[8]>=4 and len(set(r[7]))==2]; good.sort(key=lambda r:r[5])
    print('evo times',sorted(r[2] for r in ok)[::max(1,len(ok)//12)])
    for r in good[:25]: print(r)
