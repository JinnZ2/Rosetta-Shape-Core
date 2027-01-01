"""How often is an uncoupled system called synchronized, and what does drift_ratio change?

Backs the two cutoffs in src/rosetta_shape_core/diagnostic.py. Needs numpy only, no scipy,
and takes about 15 minutes. It does not call the module: it copies its draws, its window and
its rules, so a difference between the two is a finding.

    python examples/sync_label_study.py | diff - examples/sync_label_study_printed.txt

Part 1: zero coupling, closed form (free rotation), many seeds and sizes, the module's window and a long one.
Part 2: every pair coupled, RK4, the old rule against the new one, truth from a long run.
Part 3: other values for the two cutoffs, on part 2's systems of sizes 2, 4 and 8 with K 0.1 to 0.75.
Only the rule on R and drift_ratio is copied. The module also asks that a nudge doesn't grow before it says
"incoherent"; that is left out here.
"""
import numpy as np
SP=0.3; T=20.0; NT=80
def label(R): return np.where(R>0.6,"sync",np.where(R>0.3,"edge","low"))
def R_free(om,th,t): return np.abs(np.exp(1j*(th[...,None]+om[...,None]*t)).mean(axis=-2)).mean(axis=-1)
def draw(n,seed):
    r=np.random.default_rng(seed); om=r.normal(0,SP,n); return om, r.uniform(0,2*np.pi,n)
print("PART 1  zero coupling. Share of seeds called synchronized (R > 0.6) / edge (0.3 < R <= 0.6)")
print(" n   20000 seeds, t 10-20     mean R   worst conf   2000 seeds, t 10-20000: sync  edge  mean R   seed 42: R, label")
S=20000
for n in (2,3,4,5,6,8,10,12,16,20,30,40,80):
    p=[draw(n,s) for s in range(S)]; om=np.array([a for a,_ in p]); th=np.array([b for _,b in p])
    t=np.linspace(T/2,T,NT); R=np.concatenate([R_free(om[i:i+1000],th[i:i+1000],t) for i in range(0,S,1000)])
    tl=np.linspace(10,20000,4001); m=2000 if n<=20 else 400
    RL=np.concatenate([R_free(om[i:i+50],th[i:i+50],tl) for i in range(0,m,50)])
    o,h=draw(n,42); r42=float(R_free(o,h,t))
    print(f"{n:3d}   {np.mean(R>.6):6.1%} / {np.mean((R>.3)&(R<=.6)):6.1%}    {R.mean():.3f}     {R.max():.2f}          {np.mean(RL>.6):6.1%} {np.mean((RL>.3)&(RL<=.6)):6.1%}  {RL.mean():.3f}     {r42:.3f} {label(r42)}")

def run(om,th,k,t_end,dt=0.05,mark=()):
    """batch of systems (b,n), all-to-all weight k summed over j, as in the module; returns states at marks + R samples"""
    def f(x):
        z=np.exp(1j*x).sum(axis=1,keepdims=True)
        return om+k*np.imag(z*np.exp(-1j*x))
    out={}; x=th.copy(); steps=int(round(t_end/dt)); marks={int(round(m/dt)):m for m in mark}; Rs=[]
    for s in range(steps+1):
        if s in marks: out[marks[s]]=x.copy()
        if T/2<=s*dt<=T and s%2==0: Rs.append(np.abs(np.exp(1j*x).mean(axis=1)))
        if s==steps: break
        a=f(x); b=f(x+dt/2*a); c=f(x+dt/2*b); d=f(x+dt*c); x=x+dt/6*(a+2*b+2*c+d)
    return out,np.mean(Rs,axis=0)
def proposed(R,q):
    # q = spread of the rotation rates measured over the window / spread of the rates the oscillators were given
    return np.where(q>=0.9,"low",np.where((R>.6)&(q<=0.5),"sync",np.where(R>.3,"edge","low")))
print("\nPART 2  every pair coupled. K = n x weight. 300 seeds each. Truth: all rates equal (spread < 1% of given) over t 1500-2000")
print(" n     K    truly locked | old: sync when locked, sync when not locked | new: sync when locked, sync when not locked | old/new edge when nothing locks")
D={}
for n in (2,3,4,8,20):
    for K in (0,.02,.1,.3,.5,.75,1,2,4):
        p=[draw(n,s) for s in range(300)]; om=np.array([a for a,_ in p]); th=np.array([b for _,b in p])
        o,R=run(om,th,K/n,2000,mark=(10,20,1500,2000)); g=om.std(axis=1)
        q=((o[20]-o[10])/10).std(axis=1)/g; qt=((o[2000]-o[1500])/500).std(axis=1)/g
        L=qt<.01; D[n,K]=(R,q,L); old=label(R); new=proposed(R,q)
        pc=lambda a,m: f"{np.mean(a[m]):4.0%} of {m.sum():3d}" if m.any() else "  -       "
        print(f"{n:3d}  {K:5.2f}   {L.mean():5.0%}   | {pc(old=='sync',L)}   {pc(old=='sync',~L)} | {pc(new=='sync',L)}   {pc(new=='sync',~L)} | {pc(old=='edge',~L)}  {pc(new=='edge',~L)}   q uncoupled range {q.min():.3f}-{q.max():.3f}" if K==0 else
              f"{n:3d}  {K:5.2f}   {L.mean():5.0%}   | {pc(old=='sync',L)}   {pc(old=='sync',~L)} | {pc(new=='sync',L)}   {pc(new=='sync',~L)} | {pc(old=='edge',~L)}  {pc(new=='edge',~L)}")
KEYS=[(n,K) for n in (2,4,8) for K in (.1,.3,.5,.75)]
R,q,L=[np.concatenate([D[k][i] for k in KEYS]) for i in range(3)]
print(f"\nPART 3  {L.sum()} systems lock, {(~L).sum()} don't")
print("DRIFT_LOCKING | called synchronized: of those that lock, of those that don't   (9 = the old rule)")
for c in (.1,.2,.3,.4,.5,.6,.7,.8,.9,9): print(f"  {c:4.1f}   {np.mean((R[L]>.6)&(q[L]<=c)):6.1%}  {np.mean((R[~L]>.6)&(q[~L]<=c)):6.1%}")
print("DRIFT_UNCHANGED | called incoherent: of those that lock, of those that don't | all, by K")
for c in (.8,.85,.9,.95,.99):
    print(f"  {c:4.2f}   {np.mean(q[L]>=c):6.1%}  {np.mean(q[~L]>=c):6.1%} | "+"  ".join(f"K {K}: {np.mean(np.concatenate([D[n,K][1] for n in (2,4,8)])>=c):5.1%}" for K in (.1,.3,.5,.75)))
