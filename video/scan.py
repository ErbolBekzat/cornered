import collections
import sim6; sim6.PLAN={}; sim6.RAGE=(13,.75,.75)   # scan without the hand-picked final branch
from sim6 import *; from multiprocessing import Pool; import pickle,sys
def go(sd):
    s=Sim(sd); g=[]; sh=0; p=None; tp=0; fk=None; lo=1.
    while s.V<1080 and not s.dead and not s.endV:
        s.frame()
        if (s.V>170 and s.lv<2) or (s.V>360 and s.lv<4) or (s.V>820 and s.lv<10 or s.form and not s.died) or sh>110: return None
        if s.st!=p: sh+=(s.V-tp<1); p=s.st; tp=s.V
        if s.final: lo=min(lo,s.hp/s.mhp)
        for e in s.ev:
            if e[1]=='kill' and fk is None: fk=round(e[0])
            if e[1] in('danger','bossgo','bossfail','evolve','bossdead','roar','chest','item','skill','flee','death') or e[1]=='level' and s.mode=='level': g.append((e[1],round(e[0]),s.lv,round(100*s.hp/s.mhp),(s.tg or {}).get('k')))
        s.ev=[]
    cur=None; L=collections.defaultdict(list)
    return dict(sd=sd,end='WIN' if s.endV else 'DEAD' if s.dead else 'long',V=round(s.V),lv=s.lv,k=s.kills,hp=round(100*s.hp/s.mhp),lo=round(lo*100),fk=fk,died=s.died and round(s.died),b1=s.b1 and round(s.b1),bestb=s.bestb,short=sh,ch=s.ch,form=s.form,sk=s.skills,eq=[i[1] for i in s.eq.values()],g=g)
if __name__=='__main__':
    R=[]; a,b=int(sys.argv[1]),int(sys.argv[2])
    with Pool(2) as P:
        for i,o in enumerate(P.imap_unordered(go,range(a,b))):
            R.append(o)
            if i%25==0: pickle.dump(R,open('r6.pkl','wb'))
    pickle.dump(R,open('r6.pkl','wb')); print('done')
