import sys,time,json,math
sys.path.insert(0,'.')
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from finals_core.schema import load_instance,ratio_key,make_placement,rotate_instance
from finals_core.nesting import NestRequest,nest_marker,NestError
from finals_core.nesting.spyrrow_engine import continuable
K={"poly_simpl_tolerance":1e-4}
def evolve(I,ratio,mode,alive,T,t,seed,hist,slots=2,w=2,warm=None,wsep=.036):
    end=time.time()+T;n=0
    def job(i):
        nonlocal n
        while (left:=end-time.time())>2:
            n+=1;s=seed+n;tt=min(t,int(left));par=None
            c=[a for a in alive if continuable(a[0])]
            if c and (n>4 or warm): par=min(c,key=lambda a:a[0].length*(1+.002*a[1]));par[1]+=1
            q=NestRequest(ratio,mode,tt,seed=s,workers=w,sep_mm=.04,spyrrow_kwargs=K,continue_from=par[0] if par else None)
            if not par and warm: q=replace(q,warm_start=warm,sep_mm=wsep)
            try: r=nest_marker(I,q)
            except NestError as e: bad.append(str(e)[60:230]); alive[:]=[a for a in alive if a is not par]; continue
            if q.warm_start and r.meta.get('warm_start')!='used': print('  warm:',r.meta.get('warm_start'))
            if par and r.length<par[0].length-1e-3: par[1]-=1
            alive.append([r,0]);alive.sort(key=lambda a:a[0].length);del alive[3:]
            hist.append((round(time.time()-t0),round(100*alive[0][0].efficiency,2)))
    with ThreadPoolExecutor(slots) as x: list(x.map(job,range(slots)))
def join(I,r,flip):
    L=r.length;n=sum(r.ratio.values());out=list(r.placements)
    for p in r.placements:
        pc=I.piece(p.size,p.piece_id)
        if flip: q=make_placement(pc,(p.angle+180)%360,2*L+.05-p.tx,I.W-p.ty,set_id=p.set_id+n)
        else: q=make_placement(pc,p.angle,p.tx+L+.05,p.ty,set_id=p.set_id+n)
        out.append(q)
    return out
case,mode,theta,sets,T1,T2=sys.argv[1],sys.argv[2],float(sys.argv[3]),json.loads(sys.argv[4]),int(sys.argv[5]),int(sys.argv[6])
bad=[];I=rotate_instance(load_instance(f'finals_data/{case}.json'),theta);t0=time.time();A=[];h=[]
evolve(I,sets,mode,A,T1,12,100,h);base=A[0][0];print(case,mode,'single',round(100*base.efficiency,2),flush=True)
B=[list(a) for a in A];h1=[];evolve(I,sets,mode,B,T2,12,200,h1);print('  keep single +T2 :',round(100*B[0][0].efficiency,2),flush=True)
two={k:2*v for k,v in sets.items()}
for flip in ([False,True] if mode!='one_way' else [False]):
    C=[];h2=[];evolve(I,two,mode,C,T2,12,300,h2,warm=join(I,base,flip),wsep=base.meta['sep_used']-.004);print('  joined flip',flip,':',round(100*C[0][0].efficiency,2) if C else None,h2[::5][-6:],'fails',len(bad),bad[-1:],flush=True)
D=[];h3=[];evolve(I,two,mode,D,T1+T2,20,400,h3);print('  double from scratch T1+T2:',round(100*D[0][0].efficiency,2),'fails',len(bad),flush=True)
