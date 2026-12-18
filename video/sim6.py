"""Open-world square - simulation. The hero explores, estimates fights, flees, rests, remembers and returns on its own.
World layout + random seed are the only inputs; no encounter, loot, level choice or result is scripted."""
import math, random, pickle
WW,WH=5200,3000; FPS=60; VW,VH=1280,720
WHITE=(.95,.97,1.); CORAL=(1.,.35,.37); ORANGE=(1.,.60,.18); BLUE=(.30,.66,1.); PURPLE=(.69,.38,1.); MAG=(.93,.25,.80); LIME=(.62,.92,.30); TEAL=(.22,.88,.78); GOLD=(1.,.82,.25)
ATTR={'STR':CORAL,'AGI':(.36,.90,.45),'INT':BLUE,'PER':GOLD}
BOSSD=72; GROW=150.; PLAN={29:[(38701,9)]}; RAGE=(13,1.,1.); DODGE=6.
KIND={'tri':dict(r=21,hp=40,dmg=5.6,aps=.64,sp=85,arm=0,xp=25,ag=140,leash=300,col=CORAL),
      'circ':dict(r=18,hp=34,dmg=6,aps=.6,sp=100,arm=0,xp=35,ag=115,leash=280,col=ORANGE),
      'swarm':dict(r=13,hp=20,dmg=3,aps=.5,sp=104,arm=0,xp=16,ag=190,leash=360,col=LIME),
      'hex':dict(r=30,hp=90,dmg=12,aps=.45,sp=52,arm=3,xp=70,ag=150,leash=300,col=BLUE),
      'spit':dict(r=24,hp=62,dmg=6,aps=.4,sp=70,arm=1,xp=62,ag=270,leash=340,col=(.78,.45,.95)),
      'elite':dict(r=44,hp=360,dmg=15,aps=.58,sp=95,arm=1.5,xp=230,ag=270,leash=700,col=PURPLE),
      'stalker':dict(r=46,hp=950,dmg=24,aps=.6,sp=112,arm=3,xp=520,ag=280,leash=650,col=(.25,.85,.62)),
      'guard':dict(r=64,hp=1250,dmg=27,aps=.42,sp=44,arm=5,xp=650,ag=250,leash=380,col=(.30,.80,.55)),
      'boss':dict(r=125,hp=5800,dmg=BOSSD,aps=.40,sp=66,arm=6,xp=3000,ag=330,leash=560,col=MAG)}
# how each kind attacks: (type, range beyond the bodies, wind-up, speed, duration / radius)
ATK={'tri':('lunge',80,.40,430,.26),'circ':('lunge',125,.34,520,.42),'swarm':('lunge',45,.22,330,.2),'hex':('slam',40,.75,0,98),'spit':('shoot',260,.5,0,0),'elite':('lunge',130,.5,640,.34),'stalker':('lunge',160,.45,760,.36),'guard':('slam',90,.95,0,165),'boss':('charge',360,.85,820,.62)}
BIG=('elite','stalker','guard','boss')
BNAME={'elite':'SCARRED TRIANGLE','stalker':'FOREST STALKER','guard':'THORN GUARDIAN','boss':'THE GIANT'}
NEED=[100,125,150,200,250,325,400,500,650,800,1000,1200,1500,1800]; MAXLV=14
GRN=(.45,.95,.5); SKY=(.4,.75,1.); EPIC=(.80,.52,1.); LEG=(1.,.62,.2)
COMMON=[('weapon','RUSTY SWORD','+3 DAMAGE',dict(dmg=3),WHITE,0),('armor','LEATHER VEST','+1.5 ARMOR',dict(arm=1.5),WHITE,0),('boots','OLD BOOTS','+12% SPEED',dict(sp=.12),WHITE,0),('ring','COPPER RING','+20 HP',dict(hp=20),WHITE,0)]
UNC=[('weapon','IRON SWORD','+6 DAMAGE',dict(dmg=6),GRN,1),('armor','CHAIN MAIL','+3 ARMOR',dict(arm=3),GRN,1),('boots','SWIFT BOOTS','+20% SPEED',dict(sp=.2),GRN,1),('ring','HEART RING','+45 HP',dict(hp=45),GRN,1)]
RARE=[('weapon','CRYSTAL BLADE','+13 DAMAGE',dict(dmg=13),SKY,2),('armor','KNIGHT PLATE','+6 ARMOR',dict(arm=6),SKY,2),('boots','WIND BOOTS','+30% SPEED',dict(sp=.3),SKY,2),('ring','SOUL RING','+100 HP',dict(hp=100),SKY,2)]
FANG=('weapon','SCARRED FANG','+10 DAMAGE',dict(dmg=10),EPIC,1.5); VENOM=('weapon','VENOM FANG','+16 DAMAGE',dict(dmg=16),EPIC,2.5); THORN=('armor','THORN HEART','+9 ARMOR  +90 HP',dict(arm=9,hp=90),LEG,3)
CLASS=dict(STR='WARRIOR',AGI='BLADE DANCER',INT='MAGE',PER='HUNTER')
SKILL={'POWER STRIKE':(15,6,'250% DAMAGE'),'WHIRLWIND':(20,7,'HITS ALL AROUND'),'HEAL':(20,14,'RESTORES 30% HP'),'FIREBALL':(18,5,'EXPLODES ON IMPACT')}
def clamp(v,a,b): return a if v<a else b if v>b else v
def region(x,y):
    if x>3150+170*math.sin(y/330)+90*math.sin(y/140+1): return 1
    if y<760+110*math.sin(x/410+2)+60*math.sin(x/170): return 2
    return 0
RNAME=('GREEN PLAINS','ANCIENT FOREST','ROCKY MOUNTAINS')
def decor(seed=7):
    r=random.Random(seed); o=[]
    for _ in range(520):
        x,y=r.uniform(40,WW-40),r.uniform(40,WH-40); g=region(x,y); o.append((('tuft','tree','rock')[g] if r.random()<(.8 if g else 1) else 'tuft',x,y,r.uniform(.7,1.4),r.random()))
    for _ in range(38):
        x,y=r.uniform(150,3000),r.uniform(850,WH-120)
        if region(x,y)==0: o.append(('rock' if r.random()<.6 else 'tree',x,y,r.uniform(.8,1.3),r.random()))
    return o
DECOR=decor(); SHEL=[(d[1],d[2],d[3]) for d in DECOR if d[0]=='rock']
class Sim:
    def __init__(s,seed):
        s.r=random.Random(seed); s.fx=random.Random(seed+9); s.V=0.; s.f=0; s.t=0.; s.ev=[]; s.sp=1.; s.slow=0.; s.slowk=1.
        s.x,s.y=1250.,1780.; s.vx=s.vy=0.; s.lv=1; s.xp=0; s.at=dict(STR=1,AGI=1,INT=1,PER=1); s.ch=dict(STR=0,AGI=0,INT=0,PER=0); s.eq={}; s.skills=[]; s.scd={}; s.form=None; s.kx=s.ky=0.; s.giantV=None; s.cheer=-9; s.ages=0; s.growV=None; s.dcd=0.; s.dcm=DODGE; s.died=None; s.grave=[]; s.bv=0.; s.lvL=2.1; s.pickT=1.05; s.before=None; s.hop=0.; s.orb=1; s.pr=[]; s.pois=0.; s.poi=0.; s.zones=[]; s.suck=[]; s.horn=0.; s.plan=PLAN.get(seed,[]); s.near=[]; s.nt=-9.; s.b1=None; s.final=0; s.bestb=1.
        s.stats(); s.hp=s.mhp; s.mp=s.mmp; s.st='birth'; s.stt=0.; s.tg=None; s.wp=None; s.mem={}; s.fought={}; s.acd=0.; s.an=0.; s.ad=(1,0); s.combat=9.; s.regacc=0.
        s.look=(1,0); s.flash=0.; s.bub=None; s.bt=0.; s.mode=None; s.mt=0.; s.endV=None; s.dead=False; s.kills=0; s.deaths=0; s.fights=0; s.flees=0; s.gotitem=0
        s.nums=[]; s.sh=[]; s.rings=[]; s.orbs=[]; s.trail=[]; s.lights=[]; s.zz=0.; s.shake=0.; s.spin=0.; s.minhp=1.
        s.gw,s.gh=WW//200,WH//200; s.seen=[[0]*s.gw for _ in range(s.gh)]; s.item=None; s.marks={}
        s.cx,s.cy,s.cz=s.x,s.y,2.3; s.cvx=s.cvy=s.cvz=0.; s.reg=-1; s.regt=-9; s.en=[]; s.loot=[]
        R=s.r
        def add(k,x,y,lv): K=KIND[k]; q=1.17**(lv-1) if k not in BIG else 1; s.en.append(dict(k=k,x=x,y=y,hx=x,hy=y,hp=K['hp']*q,m=K['hp']*q,dmg=K['dmg']*1.16**(lv-1) if k not in BIG else K['dmg'],lv=lv,r=K['r']*(1+.05*(lv-1)) if k not in BIG else K['r'],a=R.uniform(0,6.28),st='wander',acd=0.,an=0.,ad=(1,0),wx=x,wy=y,wt=0.,fl=0.,at=None,kx=0.,ky=0.,id=len(s.en),rot=R.uniform(0,6),chs=0,vis=0.))
        def place(k,n,g,lvf,md=300):
            c=0
            while c<n:
                x,y=R.uniform(80,WW-80),R.uniform(80,WH-80)
                if region(x,y)==g and math.hypot(x-s.x,y-s.y)>md and all(math.hypot(x-e['x'],y-e['y'])>(150 if g else 215) for e in s.en): add(k,x,y,lvf(x,y)); c+=1
        add('elite',2060+R.uniform(-200,200),1560+R.uniform(-250,250),5); s.boss=len(s.en); add('boss',2380,2480,12); add('guard',4250+R.uniform(-150,150),1500+R.uniform(-300,300),8); add('stalker',3950+R.uniform(-150,150),2350+R.uniform(-150,150),10)
        a=R.uniform(0,6.28); add('tri',s.x+330*math.cos(a),s.y+330*math.sin(a),1)
        far=lambda x,y:1+(R.random()<.25+min(.6,math.hypot(x-1250,y-1780)/2600))+(R.random()<.2 and math.hypot(x-1250,y-1780)>900)
        place('tri',34,0,lambda x,y:int(far(x,y)) if math.hypot(x-1250,y-1780)>600 else 1); place('circ',12,0,lambda x,y:2+(R.random()<.3),620); place('hex',15,2,lambda x,y:5+R.randrange(3)); place('spit',17,1,lambda x,y:8+R.randrange(5))
        for _ in range(11):
            while 1:
                x,y=R.uniform(3300,WW-100),R.uniform(100,WH-100)
                if region(x,y)==1: break
            lv=8+R.randrange(4)
            for i in range(5): add('swarm',x+R.uniform(-70,70),y+R.uniform(-70,70),lv)
        s.chest=[]
        while len(s.chest)<6:
            x,y=R.uniform(200,3000),R.uniform(900,WH-200)
            if region(x,y)==0 and 450<math.hypot(x-s.x,y-s.y) : s.chest.append(dict(x=x,y=y,open=0,vis=0,tier=1))
        while len(s.chest)<13:
            x,y=R.uniform(3400,WW-150),R.uniform(150,WH-150)
            if region(x,y)==1 and all(math.hypot(x-c['x'],y-c['y'])>350 for c in s.chest): s.chest.append(dict(x=x,y=y,open=0,vis=0,tier=2))
    def e(s,k,a=0): s.ev.append((s.V,k,a))
    def stats(s):
        A=s.at; q=lambda n:sum(i[3].get(n,0) for i in s.eq.values())
        s.mhp=50+10*(A['STR']-1)+q('hp'); s.reg_=1+.2*(A['STR']-1); s.dmg=5+(A['STR']-1)+q('dmg'); s.aps=.8*(1+.05*(A['AGI']-1)); s.arm=.25*A['AGI']+q('arm'); s.msp=100*(1+.01*(A['AGI']-1)+q('sp')); s.mmp=20+10*(A['INT']-1); s.mreg=.5+.3*(A['INT']-1); s.sp_=1+.03*(A['INT']-1)
        s.crit=min(.6,.02*A['PER']); s.eva=0.; s.cdm=1/(1+.045*(A['INT']-1)); s.det=340*(1+.03*(A['PER']-1)); s.size=34+min(13,.8*(A['STR']-1))
        if s.form: s.mhp*=1.35; s.dmg*=1.3; s.aps*=1.1; s.size+=7
    def trydodge(s,e):                                          # the dodge skill: one sidestep, then a cooldown
        if s.dcd>0 or s.hop>0 or e['dmg']*s.ar()<.035*s.mhp and s.hp>s.mhp*.3: return False
        s.dcd=s.dcm=DODGE*s.cdm; s.dlog=getattr(s,'dlog',[]); len(s.dlog)<2 and s.dlog.append(s.V); return True
    def bubble(s,k,d=1.4): s.bub=k; s.bt=d
    # ---------- judgement
    def ratio(s,e,known=True):
        n=[o for o in (s.near or s.en) if o['hp']>0 and o['k'] not in('boss','guard') and math.hypot(o['x']-e['x'],o['y']-e['y'])<150] if e['k'] not in('boss','guard') else [e]
        n=n or [e]
        hp=sum(o['hp'] for o in n); dps=sum(max(1,o['dmg']*s.ar())*KIND[o['k']]['aps']*(1-s.eva)*.8 for o in n)*(.75 if len(n)>1 else 1); mine=max(1,s.dmg-KIND[e['k']]['arm'])*s.aps*(1+s.crit)*(1+.22*len(s.skills))
        m=s.mem.setdefault(e['id'],{}); 
        if m.get('lv')!=s.lv: m['lv']=s.lv; m['n']=math.exp(s.r.gauss(0,.18))          # imperfect judgement, re-rolled after each level
        opt=(10. if e['k']=='boss' else 2.) if s.fought.get(e['k'],0)==0 and (e['lv']<s.lv+3 or e['k']=='boss' and s.lv>=8) else 1.12               # never met this kind: optimistic
        return (s.hp/dps)/(hp/mine)*m['n']*opt
    def state(s,k): 
        if s.st!=k: s.st=k; s.stt=0.
    def pickwp(s):
        best=None; bs=-1e9
        for j in range(s.gh):
            for i in range(s.gw):
                if s.seen[j][i]: continue
                x,y=i*200+100,j*200+100; g=region(x,y); d=math.hypot(x-s.x,y-s.y)
                sc=-d-(0 if g==0 else 1100 if s.lv<5 else -500 if g==1 and s.lv>=5 else 250)+s.r.uniform(0,260)
                if g==0: sc-=sum(380 for e in s.en if e['hp']>0 and e['vis'] and e['k']!='boss' and math.hypot(e['x']-x,e['y']-y)<190 and s.ratio(e)<.8)
                for mx,my,mk in s.marks.values():
                    if math.hypot(mx-x,my-y)<(560 if mk!='boss' else 640): sc-=1500
                if sc>bs: bs,best=sc,(x,y)
        s.wp=best or (s.r.uniform(300,2900),s.r.uniform(900,2800))
    def step(s,dt):
        if s.ages<3 and s.t>(s.ages+1)*GROW and s.st!='fight' and not s.final:
            s.ages+=1; s.growV=s.V; s.e('grow')
            for e in s.en:
                if e['hp']>0 and e['k'] not in BIG: a=1.17; b=1.; c=1.16; e['lv']+=1; e['m']*=a/b; e['hp']*=a/b; e['dmg']*=c
        s.t+=dt; s.stt+=dt; s.combat+=dt; s.acd-=dt; s.scd={k:max(0,v-dt) for k,v in s.scd.items()}; s.hop=max(0,s.hop-dt); s.dcd=max(0,s.dcd-dt); s.an=max(0,s.an-dt/.26); s.mp=min(s.mmp,s.mp+s.mreg*dt); s.spin+=dt
        # fog of war
        ci,cj=int(s.x//200),int(s.y//200)
        for j in range(cj-2,cj+3):
            for i in range(ci-2,ci+3):
                if 0<=i<s.gw and 0<=j<s.gh and math.hypot(i*200+100-s.x,j*200+100-s.y)<s.det*1.05: s.seen[j][i]=1
        g=region(s.x,s.y)
        if g!=s.reg: s.reg=g; s.regt=s.V
        if s.combat>3 and s.hp<s.mhp:
            q=s.reg_*dt*(2.2 if s.st=='rest' else 1); s.hp=min(s.mhp,s.hp+q); s.regacc+=q
            if s.regacc>=(2 if s.mhp<90 else 5): v=int(s.regacc); s.regacc=0; s.num(s.x,s.y-s.size*.6,'+%d'%v,3); s.e('regen')
        det=[]
        if s.t-s.nt>.5: s.nt=s.t; s.near=[e for e in s.en if e['hp']>0 and abs(e['x']-s.x)<1300 and abs(e['y']-s.y)<1000]
        for e in s.near:
            if e['hp']<=0: continue
            d=math.hypot(e['x']-s.x,e['y']-s.y); e['d']=d
            s.foe(e,dt)
            if s.dead or s.mode=='death': return
            if e['d']<s.det+e['r']: e['vis']=1; det.append(e)
        det=[e for e in det if e['hp']>0]; s.think(det,dt); s.shots(dt)
        if s.dead or s.mode=='death': return
        s.x=clamp(s.x+(s.vx+s.kx)*dt,40,WW-40); s.y=clamp(s.y+(s.vy+s.ky)*dt,40,WH-40); k=math.exp(-6.5*dt); s.kx*=k; s.ky*=k
        for l in s.loot:
            l['t']+=dt
            if l['t']>.5 and math.hypot(l['x']-s.x,l['y']-s.y)<s.size+14: l['t']=-1; s.take(l['i'])
        s.loot=[l for l in s.loot if l['t']>=0]
        for c in s.chest:
            d=math.hypot(c['x']-s.x,c['y']-s.y)
            if d<s.det*1.1: c['vis']=1
            if not c['open'] and d<s.size+26:
                c['open']=1; s.e('chest'); s.bubble('!',1.2); s.cheer=s.V; s.lights.append([c['x'],c['y'],GOLD,0.]); T=UNC if c['tier']==1 else RARE; pool=[i for i in T if not(i[0] in s.eq and s.eq[i[0]][5]>=i[5])] or T; s.loot.append(dict(x=c['x'],y=c['y']+46,t=0.,i=s.r.choice(pool)))
    def go(s,tx,ty,v,dt,k=8):
        dx,dy=tx-s.x,ty-s.y; d=math.hypot(dx,dy)+.1; v=min(v,d*6); q=1-math.exp(-k*dt); s.vx+=(dx/d*v-s.vx)*q; s.vy+=(dy/d*v-s.vy)*q; return d
    def face(s,tx,ty,dt): d=math.hypot(tx-s.x,ty-s.y)+.1; q=min(1,6*dt); s.look=(s.look[0]+((tx-s.x)/d-s.look[0])*q,s.look[1]+((ty-s.y)/d-s.look[1])*q)
    def think(s,det,dt):
        chasers=[e for e in det if e['st']=='chase']
        for e in det:
            if e['k'] in BIG and not(s.tg is e) and s.ratio(e)<1.05:
                new=e['id'] not in s.marks; s.marks[e['id']]=(e['x'],e['y'],e['k'])
                if new: s.e('danger'); s.bubble('skull',2.2)
                if new and e['k']=='boss' and not s.giantV: s.giantV=s.V
        if s.st=='birth':
            s.vx=s.vy=0
            if s.stt>2.6: s.state('explore'); s.bubble('?' if not s.died else 'rage',2)
            return
        # danger check, in every state
        big=[e for e in det if (e['k'] in BIG and e is not s.tg and s.ratio(e)<1.05 and e['d']<KIND[e['k']]['ag']+90)]
        if s.final: big=[]
        if s.st!='flee' and not s.final:
            lose=False
            if chasers and s.st in('fight','rest','explore','loot'):
                hp=sum(e['hp'] for e in chasers); dps=sum(max(1,e['dmg']*s.ar())*KIND[e['k']]['aps']*.9 for e in chasers); ttd=s.hp/dps; ttk=hp/(max(1,s.dmg-KIND[chasers[0]['k']]['arm'])*s.aps)
                lim=.36 if any(e['k']=='boss' for e in chasers) else .3
                lose=(s.hp/s.mhp<lim and ttk>ttd*(.8 if not any(e['k']=='boss' for e in chasers) else 0)) or (len(chasers)>1 and ttk>ttd*1.7 and not(s.tg and s.tg['k'] in BIG)) or (s.st!='fight' and ttk>ttd*2.)
            if big or lose:
                s.state('flee'); s.flees+=1
                for e in chasers:
                    if s.hp>s.mhp*.6: s.mem.setdefault(e['id'],{})['av']=s.t+15
                s.bubble('skull' if big else 'sweat',1.6); s.e('flee')
                for e in chasers: s.fought[e['k']]=s.fought.get(e['k'],0)+1; s.mem.setdefault(e['id'],{}).update(hx=e['x'],hy=e['y'],lost=1 if e['k']!='boss' else 0)
                if s.tg is s.en[s.boss] and s.b1 is None: s.b1=s.V; s.e('bossfail'); s.marks[s.boss]=(s.en[s.boss]['x'],s.en[s.boss]['y'],'boss')
                s.tg=None
        if s.st=='flee':
            T=[e for e in det if e['st']=='chase' or e in big] or [e for e in det if e['d']<KIND[e['k']]['ag']+40]
            if not T and s.stt>1.6:
                s.wp=None
                if s.hp>s.mhp*.8: s.state('explore'); s.stt=-2.5; s.pickwp(); s.calm=s.t+6
                else: s.state('rest'); s.findrest()
                return
            ax=ay=0.
            for e in det: w=(1.6 if e in T else .7)*200/(e['d']+20); ax+=(s.x-e['x'])/e['d']*w if e['d'] else 1; ay+=(s.y-e['y'])/(e['d']+.1)*w
            for q,lo,hi in (('x',260,WW-260),('y',260,WH-260)):
                v=getattr(s,q); p=2.2*((lo-v)/260 if v<lo else (hi-v)/260 if v>hi else 0)
                if q=='x': ax+=p
                else: ay+=p
            L=math.hypot(ax,ay)+1e-3; s.go(s.x+ax/L*300,s.y+ay/L*300,s.msp,dt); 
            s.msp*=1; s.vx*=1+(.16*dt*8 if s.stt<1.2 else 0); s.vy*=1+(.16*dt*8 if s.stt<1.2 else 0)
            if T: s.face(s.x+s.vx,s.y+s.vy,dt)
            return
        if s.st=='rest':
            d=s.go(*s.wp,s.msp,dt) if s.wp else 0
            if d<12: s.vx*=.8; s.vy*=.8; s.zz=1
            if s.bt<=0 and s.stt>1: s.bubble('heart',3)
            near=[e for e in det if e['st']!='chase' and e['d']<KIND[e['k']]['ag']+20]
            if near and d<12: s.findrest()
            if s.hp>s.mhp*.93 or s.stt>90: s.zz=0; s.state('explore'); s.wp=None; s.bubble('sword' if any(m.get('lost') for m in s.mem.values()) else '?')
            return
        if chasers and s.st!='fight': s.tg=min(chasers,key=lambda e:e['d']); s.begin()
        if s.st=='fight':
            e=s.tg
            if e is None or e['hp']<=0 or e['d']>s.det*1.5:
                s.tg=min(chasers,key=lambda e:e['d'],default=None)
                if s.tg is None: s.state('loot' if s.loot else 'explore' if s.hp>s.mhp*.62 else 'rest'); s.wp=None; s.st=='rest' and s.findrest(); return
                e=s.tg
            if e['k']=='boss':
                ad=[o for o in chasers if o['k']!='boss' and o['d']<170]
                if ad: e=min(ad,key=lambda o:o['d'])
            s.face(e['x'],e['y'],dt); reach=s.size*.5+e['r']+16; d=e['d']; ox,oy=(s.x-e['x'])/(d+.1),(s.y-e['y'])/(d+.1); s.useskill(e,d,chasers)
            if s.hop>0: return
            big=next((o for o in chasers if o['at'] and o['at']['ph']=='wind' and (o['k'] in BIG or o['k']=='hex')),None)
            if big and s.dcd>0 and s.hp<s.mhp*.55:
                A=big['at']; bx,by=(s.x-big['x'])/(big['d']+.1),(s.y-big['y'])/(big['d']+.1)
                if A['ty']=='slam' and big['d']<A['du']+40: s.go(s.x+bx*200,s.y+by*200,s.msp*1.15,dt,12); return
                if A['ty'] in('lunge','charge'): s.go(s.x-A['uy']*200*s.orb,s.y+A['ux']*200*s.orb,s.msp*1.15,dt,12); return
            if s.acd<=.22:
                s.go(e['x'],e['y'],s.msp*(1.5 if d<reach+120 else 1),dt,12)
                if d<=reach and s.acd<=0: s.strike(e); s.vx,s.vy=ox*120,oy*120
            else:
                far=reach+(34 if e['r']<60 else 46); u=clamp((far-d)/22,-1,1); w=.75*s.orb; s.go(s.x+(ox*u-oy*w)*90,s.y+(oy*u+ox*w)*90,s.msp*.95,dt,7)
            return
        if s.st=='loot':
            s.loot=[l for l in s.loot if not(s.eq.get(l['i'][0]) and s.eq[l['i'][0]][5]>=l['i'][5])]
            if not s.loot or s.stt>14: s.loot=[]; s.state('explore'); return
            l=s.loot[0]; s.go(l['x'],l['y'],s.msp,dt); s.face(l['x'],l['y'],dt); return
        # explore: judge what is in sight, remember old enemies, otherwise walk into the unknown
        if s.hp<s.mhp*.55 and s.combat>1: s.state('rest'); s.findrest(); return
        b=s.en[s.boss]
        if b['hp']>0 and s.boss in s.marks and s.hp>s.mhp*.92:
            R=s.ratio(b); first=s.b1 is None and not s.form and s.lv>=8 and R>.75; last=s.form and s.lv>=s.form[1]+1
            if first or last:
                if s.bt<=0 and s.r.random()<.006: s.bubble('rage')
                d=s.go(b['x'],b['y'],s.msp,dt); s.face(b['x'],b['y'],dt); block=[e for e in det if e['st']=='chase']
                if b['d']<b['r']+300 if 'd' in b else 0: s.tg=b; b['st']='chase'; s.final=1 if last else 0; (last and b['lv']<RAGE[0]) and b.update(lv=RAGE[0],m=b['m']*RAGE[1],hp=b['m']*RAGE[1],dmg=b['dmg']*RAGE[2]); s.e('bossgo',s.final); s.bubble('rage',2.2); s.begin()
                return
        c=min((c for c in s.chest if c['vis'] and not c['open']),key=lambda c:math.hypot(c['x']-s.x,c['y']-s.y),default=None)
        good=[(s.ratio(e),e) for e in det if s.mem.get(e['id'],{}).get('av',0)<s.t and e['lv']>s.lv-4 and e['k']!='boss' and (e['k'] not in BIG or s.hp>s.mhp*.85)]; good=[(r,e) for r,e in good if r>(.7 if e['k'] not in BIG else 1.05) and not(e['k']=='circ' and r<1.05)]
        if good and s.stt>.4:
            r,e=max(good,key=lambda q:min(q[0],2.2)-q[1]['d']/500+(1 if s.mem.get(q[1]['id'],{}).get('lost') else 0)); s.tg=e; s.bubble('rage' if s.mem.get(e['id'],{}).get('lost') else '!'); s.e('spot'); s.begin(); return
        for e in (det if s.t>getattr(s,'calm',0) else []):          # keep clear of fights it does not want
            ag=KIND[e['k']]['ag']+45
            if e['d']<ag and e['lv']>s.lv-4: s.go(s.x+(s.x-e['x']),s.y+(s.y-e['y']),s.msp,dt); s.face(e['x'],e['y'],dt); s.wp=None if s.stt>1 else s.wp; return
        if c: s.go(c['x'],c['y'],s.msp,dt); s.face(c['x'],c['y'],dt); return
        lost=[(m,i) for i,m in s.mem.items() if m.get('lost') and s.en[i]['hp']>0]
        for m,i in lost:
            e=s.en[i]
            if s.ratio(e)>(.85 if e['k']!='elite' else 1.05) and s.hp>s.mhp*.85 and (e['k']!='elite' or s.lv>=5):
                if math.hypot(m['hx']-s.x,m['hy']-s.y)<60: m['hx'],m['hy']=e['hx'],e['hy']; m['tr']=m.get('tr',0)+1
                if m.get('tr',0)<4: s.go(m['hx'],m['hy'],s.msp,dt); s.face(m['hx'],m['hy'],dt); return
        if s.lv>=5 and s.hp>s.mhp*.9:
            for i,(mx,my,k) in s.marks.items():
                e=s.en[i]
                if k in('elite','stalker','guard') and e['hp']>0 and s.ratio(e)>1.05:
                    if s.bt<=0 and s.r.random()<.01: s.bubble('rage')
                    if math.hypot(mx-s.x,my-s.y)<60: s.marks[i]=(e['x'],e['y'],k)
                    s.go(mx,my,s.msp,dt); s.face(mx,my,dt); return
        if s.wp is None or math.hypot(s.wp[0]-s.x,s.wp[1]-s.y)<120 or s.seen[int(s.wp[1]//200)][int(s.wp[0]//200)]: s.pickwp()
        s.go(*s.wp,s.msp*.92,dt,4); s.face(*s.wp,dt)
    def begin(s): s.state('fight'); s.fights+=1; s.tg['st']='chase' if s.tg['d']<KIND[s.tg['k']]['ag'] else s.tg['st']
    def findrest(s):
        L=sorted(SHEL,key=lambda q:math.hypot(q[0]-s.x,q[1]-s.y))[:14]
        for q in L:
            if all(math.hypot(e['x']-q[0],e['y']-q[1])>KIND[e['k']]['ag']+70 for e in s.en if e['hp']>0 and e['vis']): s.wp=(q[0]+46*q[2],q[1]+12); return
        s.wp=(s.x,s.y)
    def num(s,x,y,v,c): s.nums.append(dict(x=x+s.fx.uniform(-10,10),y=y,v=v,c=c,t=0.)); s.nums=s.nums[-30:]
    def strike(s,e):
        s.acd=1/s.aps; s.an=1.; d=e['d']+.1; s.ad=((e['x']-s.x)/d,(e['y']-s.y)/d); s.combat=0; mul=1
        if 'POWER STRIKE' in s.skills and s.ready('POWER STRIKE'): s.cast('POWER STRIKE'); mul=2.5*s.sp_; s.shake=9; s.rings.append([e['x'],e['y'],90,0.,.35,GOLD])
        s.hit(e,s.dmg*mul,kb=1.8 if mul>1 else 1.)
    def ready(s,k): return s.scd.get(k,0)<=0 and s.mp>=SKILL[k][0]
    def cast(s,k): s.mp-=SKILL[k][0]; s.scd[k]=SKILL[k][1]*s.cdm; s.e('skill',k)
    def useskill(s,e,d,ch):
        for k in s.skills:
            if not s.ready(k): continue
            if k=='HEAL' and s.hp<s.mhp*.5: s.cast(k); v=.3*s.mhp*(1+(s.sp_-1)*.5); s.hp=min(s.mhp,s.hp+v); s.num(s.x,s.y-s.size,'+%d'%v,3); s.rings.append([s.x,s.y,80,0.,.6,(.4,1,.5)])
            elif k=='WHIRLWIND' and d<120+e['r']:
                s.cast(k); s.rings.append([s.x,s.y,140,0.,.4,WHITE]); s.shake=7; s.whirl=1.
                for o in s.near:
                    if o['hp']>0 and math.hypot(o['x']-s.x,o['y']-s.y)<140+o['r']: q=o['d']+.1; s.ad=((o['x']-s.x)/q,(o['y']-s.y)/q); s.hit(o,s.dmg*1.5*s.sp_,kb=1.5)
            elif k=='FIREBALL' and 90<d<430: s.cast(k); s.pr.append(dict(x=s.x,y=s.y,vx=(e['x']-s.x)/d*430,vy=(e['y']-s.y)/d*430,own=1,t=0.,dmg=s.dmg*1.9*s.sp_))
    def shots(s,dt):
        for p in s.pr:
            p['t']+=dt; p['x']+=p['vx']*dt; p['y']+=p['vy']*dt
            if p['own']:
                h=next((e for e in s.near if e['hp']>0 and math.hypot(e['x']-p['x'],e['y']-p['y'])<e['r']+12),None)
                if h:
                    p['t']=99; s.rings.append([p['x'],p['y'],95,0.,.4,LEG]); s.lights.append([p['x'],p['y'],LEG,0.]); s.shake=max(s.shake,6); s.e('burst')
                    for o in s.near:
                        q=math.hypot(o['x']-p['x'],o['y']-p['y'])+.1
                        if o['hp']>0 and q<95+o['r']: s.ad=((o['x']-s.x)/(o['d']+.1),(o['y']-s.y)/(o['d']+.1)); s.hit(o,p['dmg'],kb=1.3)
            elif math.hypot(p['x']-s.x,p['y']-s.y)<s.size*.5+9:
                p['t']=99; v=260; s.hurt(dict(dmg=p['dmg'],k='spit'),p['vx']/v,p['vy']/v,.5); s.pois=3.5
        s.pr=[p for p in s.pr if p['t']<2.6]
        if s.pois>0 and s.hp>0:
            s.pois-=dt; s.poi-=dt; s.combat=min(s.combat,1)
            if s.poi<=0: s.poi=.7; v=max(1,round(s.mhp*.016)); s.hp=max(1,s.hp-v); s.num(s.x,s.y-s.size*.7,'-%d'%v,6); s.e('poison')
        for z in s.zones:
            z['t']+=dt
            if z['t']>=z['w'] and not z['done']:
                z['done']=1; s.e('slam',z['R']); s.shake=max(s.shake,5); s.rings.append([z['x'],z['y'],z['R']*1.1,0.,.4,(.3,.8,.55)])
                if math.hypot(z['x']-s.x,z['y']-s.y)<z['R']+s.size*.4: s.hurt(dict(dmg=z['dmg'],k='guard'),0,0,0)
        s.zones=[z for z in s.zones if z['t']<z['w']+.25]
    def hop_(s,ux,uy,far=1.):                                    # sidestep out of an attack that it saw coming
        nx,ny=-uy*s.orb,ux*s.orb; s.kx,s.ky=nx*430*far,ny*430*far; s.hop=.25; s.vx=s.vy=0; s.num(s.x,s.y-s.size*.8,'DODGE',5); s.e('miss')
        if s.r.random()<.5: s.orb=-s.orb
    def hit(s,e,dm,kb=1.):
        cr=s.r.random()<s.crit; v=max(1,dm*(2 if cr else 1)*s.r.uniform(.85,1.15)-KIND[e['k']]['arm']); e['hp']-=v; e['fl']=.12; e['st']='chase'; e['chs']=0; K=KIND[e['k']]; ux,uy=s.ad
        s.num(e['x'],e['y']-e['r']-4,str(max(1,round(v))),1 if cr else 0); s.e('hit',(e['r'],cr)); q=(290 if e['r']<35 else 110 if e['r']<60 else 25)*kb; e['kx']+=ux*q; e['ky']+=uy*q
        if e['at'] and e['at']['ph']=='wind' and e['r']<35 and s.r.random()<.3: e['at']=None; e['acd']=.5    # staggered
        if e['k']=='boss': s.bossphase(e)
        if e['r']>=40 or cr: s.slow=max(s.slow,.05); s.slowk=.1 if s.slow<=.06 else s.slowk
        for _ in range(3 if e['hp']>0 else 0): s.spark(e['x']-ux*e['r']*.6,e['y']-uy*e['r']*.6,math.atan2(-uy,-ux)+s.fx.uniform(-1,1),s.fx.uniform(80,260),K['col'])
        if e['hp']<=0: s.kill(e,ux,uy)
    def spark(s,x,y,a,v,col,q=None,life=1.5): q=q or s.fx.uniform(3,6.5); s.sh.append(dict(x=x,y=y,p=[(q,0),(-q*.6,q*.7),(-q*.5,-q*.8)],a=a,w=s.fx.uniform(-12,12),vx=math.cos(a)*v,vy=math.sin(a)*v,t=0.,life=life*s.fx.uniform(.7,1.2),col=col,sh=s.fx.uniform(.8,1.1)))
    def kill(s,e,ux,uy):
        K=KIND[e['k']]; e['hp']=0; s.kills+=1; s.fought[e['k']]=s.fought.get(e['k'],0)+1; s.mem.setdefault(e['id'],{})['lost']=0; s.marks.pop(e['id'],None); s.e('kill',(e['r'],0)); s.shake=max(s.shake,4 if e['r']<35 else 14); s.lights.append([e['x'],e['y'],K['col'],0.])
        for i in range(10 if e['r']<35 else 44 if e['k']!='boss' else 90): a=s.fx.uniform(0,6.28); s.spark(e['x']+math.cos(a)*e['r']*.4,e['y']+math.sin(a)*e['r']*.4,a,s.fx.uniform(70,300)*(1 if e['r']<35 else 1.7),K['col'],s.fx.uniform(.22,.5)*e['r'],2.6)
        x=max(2,round(K['xp']*(1+.25*(e['lv']-1) if e['k'] not in BIG else 1)*max(.25,1-.12*max(0,s.lv-e['lv'])))); s.xp+=x; s.num(e['x'],e['y']-e['r']-26,'+%d XP'%x,4)
        for i in range(min(12,3+x//12)): a=s.fx.uniform(0,6.28); s.orbs.append(dict(x=e['x'],y=e['y'],vx=math.cos(a)*170,vy=math.sin(a)*170,t=-.02*i))
        if e['k']!='boss' and (s.kills==1 or s.hp<s.mhp*.22 or e['k'] in BIG): s.slow=.7 if e['k'] not in BIG else 1.2; s.slowk=.3
        if e['k']=='elite': s.loot.append(dict(x=e['x'],y=e['y'],t=0.,i=FANG))
        if s.kills==1: s.bubble('heart',1.6); s.cheer=s.V
        if e['k']=='stalker': s.loot.append(dict(x=e['x'],y=e['y'],t=0.,i=VENOM))
        if e['k']=='guard': s.loot.append(dict(x=e['x'],y=e['y'],t=0.,i=THORN))
        if e['k'] not in BIG and s.r.random()<.13:
            pool=[i for i in COMMON if i[0] not in s.eq]
            if pool: s.loot.append(dict(x=e['x'],y=e['y'],t=0.,i=s.r.choice(pool)))
        if e['k']=='boss':
            s.endV=s.V; s.slow=1.6; s.slowk=.2; s.hpend=s.hp/s.mhp; s.e('bossdead'); s.pr=[]; s.zones=[]; s.pois=0
            for i in range(30): a=i*math.tau/30; s.suck.append(dict(x=e['x']+math.cos(a)*90,y=e['y']+math.sin(a)*90,vx=math.cos(a)*300,vy=math.sin(a)*300,t=-1.9-.02*i,r=11))
    def take(s,i):
        old=s.eq.get(i[0]); s.gotitem+=1
        if old and old[5]>=i[5]: return
        h=s.hp/s.mhp; s.eq[i[0]]=i; s.stats(); s.hp=s.mhp*h; s.item=i; s.mode='item'; s.mt=0.; s.e('item')
    def foe(s,e,dt):
        K=KIND[e['k']]; e['acd']-=dt; e['an']=max(0,e['an']-dt/.26); e['fl']=max(0,e['fl']-dt); d=e['d']; st=e['st']; big=e['k'] in BIG; vx=vy=0.; hd=math.hypot(e['x']-e['hx'],e['y']-e['hy'])
        if st=='wander':
            e['hp']=min(e['m'],e['hp']+dt*(.3 if not big else e['m']*.012)); e['wt']-=dt
            if e['wt']<0: a=s.r.uniform(0,6.28); R=s.r.uniform(20,100 if e['k']!='elite' else 420); e['wx'],e['wy']=e['hx']+math.cos(a)*R,e['hy']+math.sin(a)*R; e['wt']=s.r.uniform(2,5)*(1 if e['k']!='elite' else 1.6)
            dx,dy=e['wx']-e['x'],e['wy']-e['y']; q=math.hypot(dx,dy)
            if q>6: vx,vy=dx/q*K['sp']*.42,dy/q*K['sp']*.42
            if not big and s.lv>=e['lv']+4 and s.st!='birth':
                if d<250: vx,vy=(e['x']-s.x)/(d+.1)*K['sp']*1.05,(e['y']-s.y)/(d+.1)*K['sp']*1.05; e['fear']=1
                else: e['fear']=0
            elif d<K['ag']+s.size*.5+(0 if not big else e['r']*.3) and s.st!='birth': e['st']='chase'; e['chs']=0; s.e('aggro',e['r']); s.pack(e)
        elif st=='chase':
            e['chs']+=dt; dx,dy=(s.x-e['x'])/(d+.1),(s.y-e['y'])/(d+.1); ty,rg,wd,sp,du=ATK[e['k']]; gap=d-e['r']-s.size*.5; A=e['at']; rage=e['k']=='boss' and e['hp']<e['m']*.36; q=.74 if rage else 1.
            if A is None:
                if e['acd']<=0 and gap<rg:
                    if e['k']=='boss' and gap<150 and s.r.random()<.55: ty='slam'; wd=.9; du=245
                    if e['k']=='guard' and s.r.random()<.45:
                        for i in range(3): s.zones.append(dict(x=s.x+s.vx*.4*i+s.r.uniform(-60,60)*i,y=s.y+s.vy*.4*i+s.r.uniform(-60,60)*i,R=62,t=0.,w=.85+.22*i,dmg=e['dmg']*.6,done=0))
                        e['acd']=1/K['aps']; s.e('wind',e['r'])
                    else: e['at']=dict(ty=ty,ph='wind',t=0.,w=wd*q,sp=sp,du=du,ux=dx,uy=dy,hit=0,miss=0); big and s.e('wind',e['r'])
                elif e['k']=='spit': k=1 if gap>190 else -1 if gap<120 else 0; vx,vy=(dx*k-dy*.5)*K['sp'],(dy*k+dx*.5)*K['sp']
                elif gap>rg*.55 or (e['k'] in('hex','guard') and gap>14): vx,vy=dx*K['sp']*(1.3 if rage else 1),dy*K['sp']*(1.3 if rage else 1)
                else: vx,vy=-dy*K['sp']*.35,dx*K['sp']*.35
            elif A['ph']=='wind':
                A['t']+=dt
                if A['t']<A['w']*.75: A['ux'],A['uy']=dx,dy
                if A['ty'] in('lunge','charge'): vx,vy=-A['ux']*38,-A['uy']*38
                if A['t']>=A['w']:
                    A['ph']='go'; A['t']=0.; e['ad']=(A['ux'],A['uy'])
                    if A['ty']=='slam':
                        s.rings.append([e['x'],e['y'],A['du']*1.05,0.,.45,K['col']]); s.shake=max(s.shake,5 if not big else 12); s.e('slam',A['du']); s.lights.append([e['x'],e['y'],K['col'],0.])
                        if d<A['du']+s.size*.4:
                            if s.trydodge(e): s.num(s.x,s.y-s.size*.8,'DODGE',5); s.kx,s.ky=dx*560*min(1.6,A['du']/150),dy*560*min(1.6,A['du']/150); s.hop=.3; s.e('miss')
                            else: s.hurt(e,dx,dy,2. if big else 1.5)
                        A['du']=.15
                    elif A['ty']=='shoot':
                        lead=d/260*.5; tx,ty2=s.x+s.vx*lead-e['x'],s.y+s.vy*lead-e['y']; q2=math.hypot(tx,ty2)+.1; s.pr.append(dict(x=e['x'],y=e['y'],vx=tx/q2*260,vy=ty2/q2*260,own=0,t=0.,dmg=e['dmg'])); s.e('shoot'); A['du']=.15
                        if d<300 and s.trydodge(e): s.hop_(dx,dy,.8)
                    else:
                        if gap<A['sp']*A['du']+20 and s.trydodge(e): A['miss']=1; s.hop_(A['ux'],A['uy'],1. if not big else 1.25 if e['k']=='elite' else 1.75)
                        s.e('lunge',e['r'])
            else:
                A['t']+=dt
                if A['ty'] in('lunge','charge'):
                    vx,vy=A['ux']*A['sp'],A['uy']*A['sp']
                    if not A['hit'] and not A['miss'] and d<e['r']+s.size*.5+7: A['hit']=1; s.hurt(e,A['ux'],A['uy'],1. if not big else 2.); A['t']=max(A['t'],A['du']-.1) if e['k']!='circ' else A['t']
                if A['t']>=A['du']:
                    e['at']=None; e['acd']=max(.2,(1/K['aps']-A['w']-.25)*q*s.r.uniform(.85,1.15))
                    if e['k'] in('elite','boss') and (rage or e['k']=='elite') and s.r.random()<.4: e['acd']=.12
            if e['at'] is None and (hd>K['leash'] or d>K['ag']*2.3) and not(e['k']=='boss' and s.final): e['st']='home'
        else:
            dx,dy=e['hx']-e['x'],e['hy']-e['y']; q=math.hypot(dx,dy)+.1; vx,vy=dx/q*K['sp'],dy/q*K['sp']; e['hp']=min(e['m'],e['hp']+dt*(.3 if not big else e['m']*.012))
            if q<30: e['st']='wander'
            elif d<K['ag']*.55 and hd<K['leash']*.7: e['st']='chase'
        if e['r']<35 or e['k']=='elite':
            for o in s.near:
                if o is not e and o['hp']>0 and abs(o['x']-e['x'])<60 and abs(o['y']-e['y'])<60:
                    q=math.hypot(o['x']-e['x'],o['y']-e['y'])+.1; m=o['r']+e['r']+4
                    if q<m: vx+=(e['x']-o['x'])/q*(m-q)*8; vy+=(e['y']-o['y'])/q*(m-q)*8
        k=math.exp(-7*dt); e['x']=clamp(e['x']+(vx+e['kx'])*dt,30,WW-30); e['y']=clamp(e['y']+(vy+e['ky'])*dt,30,WH-30); e['kx']*=k; e['ky']*=k
        if d<e['r']+s.size*.42 and not(e['at'] and e['at']['ph']=='go'): q=(e['r']+s.size*.42-d)/(d+.1); s.x+=(s.x-e['x'])*q*.5; s.y+=(s.y-e['y'])*q*.5; e['rot']+=(vx*dt/e['r'] if e['k']=='circ' else .4*dt)
        ta=math.atan2(e['at']['uy'],e['at']['ux']) if e['at'] else math.atan2(s.y-e['y'],s.x-e['x']) if st=='chase' else math.atan2(vy,vx) if vx or vy else e['a']; e['a']+=clamp((ta-e['a']+math.pi)%math.tau-math.pi,-7*dt,7*dt)
    def bossphase(s,e):                                        # at 66% and 36% it roars, throws the hero back and calls small ones
        f=e['hp']/e['m']; s.bestb=min(s.bestb,f); n=e.get('phs',0)
        if f>0 and s.final and ((n==0 and f<.66) or (n==1 and f<.36)):
            e['phs']=n+1; e['at']=None; e['acd']=1.1; s.e('roar'); s.shake=16; s.rings.append([e['x'],e['y'],420,0.,.9,MAG]); d=e['d']+.1; s.kx,s.ky=(s.x-e['x'])/d*900,(s.y-e['y'])/d*900; s.slow=.5; s.slowk=.4
            for i in range(3+n):
                a=i*math.tau/(3+n)+.5; x,y=clamp(e['x']+math.cos(a)*210,60,WW-60),clamp(e['y']+math.sin(a)*210,60,WH-60); lv=6+n; q=1+.22*(lv-1)
                o=dict(e); o.update(k='tri',x=x,y=y,hx=x,hy=y,hp=40*q,m=40*q,dmg=7*(1+.2*(lv-1)),lv=lv,r=25,st='chase',acd=.6+.3*i,an=0.,at=None,kx=math.cos(a)*300,ky=math.sin(a)*300,id=len(s.en),vis=1,fl=0.); o.pop('phs',None); s.en.append(o); s.near.append(o)
    def hurt(s,e,ux,uy,kb=1.):
        if s.endV or s.dead: return
        s.combat=0; s.zz=0
        v=max(1,round(e['dmg']*s.r.uniform(.85,1.15)*s.ar())); s.hp-=v; s.flash=1; s.shake=max(s.shake,3+min(9,v*.25)); s.num(s.x,s.y-s.size*.7,'-%d'%v,2); s.e('hurt',v); s.kx+=ux*230*kb; s.ky+=uy*230*kb; s.minhp=min(s.minhp,s.hp/s.mhp)
        for _ in range(3): s.spark(s.x,s.y,math.atan2(uy,ux)+s.fx.uniform(-.9,.9),s.fx.uniform(80,240),WHITE)
        if 0<s.hp<s.mhp*.2 and s.slow<=0 and s.stt>.5 and not getattr(s,'sl',0): s.slow=.8; s.slowk=.35; s.sl=1
        if s.hp>s.mhp*.6: s.sl=0
        if s.hp<=0:
            s.hp=0
            if e.get('k')=='boss' and s.st=='flee' and s.b1 and not s.died:
                s.died=s.V; s.mode='death'; s.mt=0.; s.e('death'); s.shake=12; s.pr=[]; s.zones=[]; s.pois=0
                for i in range(34): a=s.fx.uniform(0,6.28); s.spark(s.x+math.cos(a)*9,s.y+math.sin(a)*9,a,s.fx.uniform(60,330),WHITE,s.fx.uniform(6,12),5.)
                for i,it in enumerate(s.eq.values()): a=.6+i*1.57; s.grave.append(dict(x=s.x,y=s.y,tx=s.x+62*math.cos(a),ty=s.y+62*math.sin(a),i=it))
            else: s.dead=True
    def ar(s): return 22/(22+s.arm)                           # armor reduces damage by a share, never to nothing
    def snap(s): return dict(hp=s.mhp,dmg=s.dmg,aps=s.aps,arm=s.arm,mmp=s.mmp,cd=DODGE*s.cdm,crit=s.crit*100,det=s.det)
    def levelup(s):
        s.xp-=NEED[s.lv-1]; s.lv+=1; s.mode='level'; s.mt=0.; s.e('level'); W=dict(STR=1.,AGI=1.,INT=.75,PER=.75)
        if s.minhp<.3: W['STR']+=.7                                # nearly died: wants to be tougher
        if s.flees>2: W['AGI']+=.5                                 # ran a lot: wants to be faster
        for k in W: W[k]+=.5*s.ch[k]
        k=list(W); u=s.r.random()*sum(W.values())
        for q in k:
            u-=W[q]
            if u<=0: break
        s.pick=q; s.pickT=1.05 if s.lv>2 else 13.; s.lvL=s.pickT+(1.05 if s.ch[q] else 3.1); s.newstat=not s.ch[q]; s.before=s.snap(); s.minhp=1.; s.flees=0
    def frame(s):                                                  # one video frame = several sim steps
        rt=1/FPS; s.V+=rt; s.f+=1
        if s.giantV and getattr(s,'titleV',None) is None and not s.mode and s.V-s.giantV>1.6: s.titleV=s.V
        for f,q in s.plan:
            if f==s.f: s.r.seed(q)
        s.bt-=rt; s.flash=max(0,s.flash-rt*4); s.shake*=.87
        if s.mode:
            s.mt+=rt; L=dict(level=2.1,item=1.7,skill=2.4,evolve=5.6,death=4.6)[s.mode]
            if s.mode=='level': L=s.lvL
            if s.mode=='death' and s.mt-rt<3.5<=s.mt: s.reborn()
            if s.mode=='level' and s.mt-rt<s.pickT<=s.mt: 
                h=s.hp/s.mhp
                for k in s.at: s.at[k]+=1
                s.at[s.pick]+=3; s.ch[s.pick]+=1; s.stats(); s.hp=s.mhp*min(1,h+.35); s.mp=s.mmp; s.e('pick'); s.rings.append([s.x,s.y,150,0.,.6,ATTR[s.pick]])
            if s.mode=='skill' and s.mt-rt<.9<=s.mt: k=s.r.choice([k for k in SKILL if k not in s.skills]); s.skills.append(k); s.scd[k]=0.; s.e('pick')
            if s.mode=='evolve' and s.mt-rt<3.1<=s.mt:
                k=max(s.ch,key=lambda q:(s.ch[q],s.at[q])); s.form=(k,s.lv); s.stats(); s.hp=s.mhp; s.mp=s.mmp; s.shake=15; s.e('boom')
                for R_,q in ((190,.6),(330,.85)): s.rings.append([s.x,s.y,R_,0.,q,ATTR[k]])
            if s.mt>L:
                was=s.mode; s.mode=None
                if was=='level' and s.lv==5 or was=='evolve': s.mode='skill'; s.mt=0.; s.e('level')
                elif was=='level' and s.lv==10: s.mode='evolve'; s.mt=0.; s.e('evolve')
        want=1.1
        if s.st=='fight' and s.tg:
            e=s.tg; hard=s.fights<=4 or e['k'] in BIG or s.hp<s.mhp*.45; want=1.
        elif s.st=='rest': want=10 if s.stt>2.2 else 1.6
        elif s.st=='explore': want=1.2 if s.V<10 else 2.6 if s.lv<6 else 3.
        elif s.st=='flee': want=1.15 if s.hp<s.mhp*.5 else 1.5
        if s.st in('explore','rest') and any(e['hp']>0 and e.get('d',9e9)<330 and e['k'] in BIG for e in s.en): want=min(want,1.6)
        if s.endV: want=1.
        if s.slow>0: s.slow-=rt; want=s.slowk; s.sp+=(want-s.sp)*.4
        s.sp+=(want-s.sp)*(.06 if want>s.sp else .16)
        if not s.mode and not s.dead:
            n=max(1,math.ceil(s.sp/2.)); dt=rt*s.sp/n
            for _ in range(n):
                if s.endV: s.after(dt)
                else: s.step(dt)
                if s.dead or s.mode or s.endV: break
            if s.st not in('fight','flee') and not s.endV and s.lv<MAXLV and s.xp>=NEED[s.lv-1] and not s.orbs: s.levelup()
        # fx run in video time
        fx=rt*(1 if not s.mode else .3)*(1 if s.slow<=0 else .45)
        for q in s.grave: q['x']+=(q['tx']-q['x'])*min(1,rt*5); q['y']+=(q['ty']-q['y'])*min(1,rt*5)
        for p in s.sh: p['t']+=fx; p['x']+=p['vx']*fx; p['y']+=p['vy']*fx; p['a']+=p['w']*fx; k=math.exp(-3.4*fx); p['vx']*=k; p['vy']*=k; p['w']*=k
        s.sh=[p for p in s.sh if p['t']<p['life']][-300:]
        for p in s.nums: p['t']+=rt
        s.nums=[p for p in s.nums if p['t']<(.75 if p['c']!=4 else 1.2)]
        for r in s.rings: r[3]+=rt
        s.rings=[r for r in s.rings if r[3]<r[4]]
        for l in s.lights: l[3]+=rt
        s.lights=[l for l in s.lights if l[3]<1.6]
        for o in s.orbs:
            o['t']+=rt
            if o['t']<.28: o['x']+=o['vx']*rt; o['y']+=o['vy']*rt; o['vx']*=.92; o['vy']*=.92
            else:
                d=math.hypot(s.x-o['x'],s.y-o['y'])+.1; v=min(d,(300+1900*(o['t']-.28))*rt); o['x']+=(s.x-o['x'])/d*v; o['y']+=(s.y-o['y'])/d*v
                if d<s.size*.6: o['t']=99; s.e('orb')
        s.orbs=[o for o in s.orbs if o['t']<90]; s.whirl=max(0,getattr(s,'whirl',0)-rt*2.5)
        for q in s.suck:
            q['t']+=rt
            if q['t']<0: q['x']+=q['vx']*rt; q['y']+=q['vy']*rt; q['vx']*=.95; q['vy']*=.95; continue
            d=math.hypot(s.x-q['x'],s.y-q['y'])+.1; v=min(d,(120+2100*q['t'])*rt); q['x']+=(s.x-q['x'])/d*v; q['y']+=(s.y-q['y'])/d*v
            if d<s.size*.5: q['t']=99; s.e('orb')
        n=len(s.suck); s.suck=[q for q in s.suck if q['t']<90]
        if n and not s.suck: s.horn=.01; s.shake=12; s.e('absorb'); s.rings.append([s.x,s.y,260,0.,.8,MAG])
        if s.horn: s.horn=min(1,s.horn+rt*3)
        s.trail.append((s.x,s.y)); s.trail=s.trail[-14:]
        # camera
        tx,ty,tz=s.x+s.vx*.5,s.y+s.vy*.5,1.3
        if s.st=='fight' and s.tg: e=s.tg; tx,ty=(s.x*1.2+e['x'])/2.2,(s.y*1.2+e['y'])/2.2; tz=1.7 if e['r']<40 else 1.42 if e['r']<80 else 1.02
        elif s.st=='birth': tz=2.3 if s.stt<1 else 1.7
        elif s.st=='rest': tz=1.6
        elif s.st=='flee': tz=1.3
        if s.bub=='skull' and s.bt>0: tz=1.05
        if s.mode=='death' and s.mt<3.5: tz=1.35
        elif s.mode: tz=max(min(tz,1.8),1.8); tx,ty=s.x,s.y
        if s.endV:
            q=s.V-s.endV; tx,ty=s.x,s.y; tz=1.05 if q<1.5 else 1.75
        om=3.2 if not s.endV else 2.4
        for p,v,t in (('cx','cvx',tx),('cy','cvy',ty),('cz','cvz',tz)):
            w=om*(1 if p!='cz' else .7)*(1+.12*max(0,s.sp-2) if p!='cz' else 1); P,Q=getattr(s,p),getattr(s,v); Q+=(w*w*(t-P)-2*w*Q)*rt; setattr(s,v,Q); setattr(s,p,P+Q*rt)
        hw,hh=VW/2/s.cz,VH/2/s.cz; s.vw=clamp(s.cx,hw-60,WW-hw+60),clamp(s.cy,hh-60,WH-hh+60)
        if s.endV and s.V-s.endV>REVEAL:                          # the great pull-back, exponential zoom
            if not getattr(s,'z0',0): s.z0=s.cz; s.c0=s.vw
            u=clamp((s.V-s.endV-REVEAL)/9.,0,1); u=u*u*(3-2*u); s.cz=math.exp(math.log(s.z0)+(math.log(.058)-math.log(s.z0))*u); k=(1/s.cz-1/s.z0)/(1/.058-1/s.z0); s.vw=(s.c0[0]+(9300-s.c0[0])*k,s.c0[1]+(1900-s.c0[1])*k)
    def pack(s,e):                                             # its neighbours join in
        for o in s.near:
            if o is not e and o['lv']>=3 and o['st']=='wander' and o['hp']>0 and o['k'] not in BIG and not o.get('fear') and math.hypot(o['x']-e['x'],o['y']-e['y'])<230: o['st']='chase'; o['chs']=0
    def reborn(s):
        s.x,s.y=1250.,1780.; s.vx=s.vy=s.kx=s.ky=0.; s.eq={}; s.stats(); s.hp=s.mhp; s.mp=s.mmp; s.tg=None; s.wp=None; s.loot=[]; s.scd={}; s.dcd=0.; s.flash=0; s.sh=[]; s.nums=[]; s.trail=[]; s.orbs=[]; s.look=(0,1)
        s.st='birth'; s.stt=-.6; s.bv=s.V+.3; s.near=[]; s.nt=-9.; s.cx,s.cy,s.cz=s.x,s.y,2.1; s.cvx=s.cvy=s.cvz=0.; s.e('reborn'); s.calm=s.t+5; s.combat=9
        for e in s.en:
            e['at']=None; e['acd']=0.
            if e['st']=='chase': e['st']='home'
            if e['k']=='boss': e['hp']=e['m']; e['x'],e['y']=e['hx'],e['hy']; e['st']='wander'; e.pop('phs',None)
    def after(s,dt):
        s.vx*=.9; s.vy*=.9; s.x+=s.vx*dt; s.y+=s.vy*dt; q=s.V-s.endV; s.st='win'; s.face(s.x+(300 if q>REVEAL-1 else 0),s.y+(0 if q>REVEAL-1 else 200),dt)
        for e in s.near:
            if e['hp']>0: e['d']=9999; e['at']=None; e['st']='wander' if q>1.5 else 'home'; s.foe(e,dt)
        for k,z in (('rumble',REVEAL+6.3),('eyes',REVEAL+8.4)):
            if q>z and not getattr(s,'_'+k,0): setattr(s,'_'+k,1); s.e(k)
REVEAL=6.6; END=21.5
