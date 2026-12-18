import sim6, pickle, sys, collections
from sim6 import *; from multiprocessing import Pool
def upto(sd):
    s=Sim(sd); snaps=[]; mis=hit=0; fr=[]
    while not s.dead and not s.endV:
        if s.f%60==0: snaps.append((s.f,pickle.dumps(s))); snaps=snaps[-3:]
        s.frame(); 
        for e in s.ev: mis+=e[1]=='miss'; hit+=e[1]=='hurt'
        s.ev=[]
        if s.final: break
    return sd,snaps[-2],(mis,hit),s.V,dict(s.at),s.lv
def fin(a):
    blob,f,q,rg=a; sim6.RAGE=rg; s=pickle.loads(blob); s.plan=[(f+1,q)]; lo=1
    while not s.dead and not s.endV and s.V<1200: s.frame(); s.ev=[]; lo=min(lo,s.hp/s.mhp) if s.final else lo
    b=s.en[s.boss]; return q,bool(s.endV),round(s.V),round(100*s.hp/s.mhp),round(lo*100),f,round(100*b['hp']/b['m'])
if __name__=='__main__':
    with Pool(2) as P:
        for sd,(f,b),mh,V,at,lv in P.map(upto,[int(a) for a in sys.argv[1:]]):
            print(sd,'final at %.0f'%V,'frame',f,'dodged/hit',mh,at)
            for rg in ((13,.9,.9),(13,1.,1.),(13,1.1,1.05)):
                R=P.map(fin,[(b,f,q,rg) for q in range(1,41)]); w=[r for r in R if r[1]]
                print('  ',rg,'win %d/40'%len(w),'close:',sorted([(r[3],r[4],r[2],r[0]) for r in w])[:6],'boss left',sorted(r[6] for r in R)[:8])
