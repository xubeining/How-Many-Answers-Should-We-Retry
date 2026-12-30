"""Pre-purchase features and the MMLU-Pro subject sampler."""
from collections import defaultdict
import numpy as np

SEED = 20261221


def strat(items,n):
    groups=defaultdict(list)
    for k,subject in items:groups[subject].append(k)
    size=sum(map(len,groups.values()))
    assert n<=size
    q={v:len(ix)*n//size for v,ix in groups.items()}
    for v in sorted(groups,key=lambda x:(-(len(groups[x])*n%size),x))[:n-sum(q.values())]:q[v]+=1
    rng=np.random.Generator(np.random.PCG64(SEED))
    sel=set()
    for v in sorted(groups):
        sel.update(int(x) for x in rng.choice(sorted(groups[v]),q[v],replace=False))
    assert len(sel)==n
    return sel


def summary(v,a,prefix):
    n=len(a)
    q=np.quantile(a,[.25,.5,.75,.90,.95])
    for key,val in zip(('avg','sum','std','max','first','last','head3','tail3','q25','q50','q75','q90','q95'),
                     [a.mean(),a.sum(),a.std(),a.max(),a[0],a[-1],a[:3].mean(),a[-3:].mean(),*q]):
        v[prefix+'_'+key]=float(val)


def token_features(probs):
    """Read the small model's chosen token and recorded alternatives."""
    if not probs:
        raise ValueError("Expected at least one token")
    v = {}
    arr=np.array([-float(p['logprob']) for p in probs])
    assert np.isfinite(arr).all()
    summary(v,arr,'nll')
    v['nll_no_eos']=float(arr[:-1].mean()) if len(arr)>1 and not probs[-1]['token'] else float(arr.mean())
    v['nll_maxpos']=float(arr.argmax()/len(arr))
    v['nll_largest3']=float(np.sort(arr)[-3:].mean())
    v['nll_second']=float(arr[min(1,len(arr)-1)])
    v['nll_after_prefix']=float(arr[min(3,len(arr)-1):].mean())
    for cutoff in (.01,.1,.5,1.,2.):
        v['fraction_nll_gt_'+str(cutoff)]=float((arr>cutoff).mean())
    lps=np.array([[float(x['logprob']) for x in p.get('top_logprobs',[])[:5]] for p in probs if len(p.get('top_logprobs',[]))>=5])
    if len(lps)==0:lps=np.array([[0.,-1.e2,-1.e2,-1.e2,-1.e2]])
    p5=np.exp(lps)
    # Shannon entropy of the recorded top 5 and their *aggregated* tail bin.
    # This is not full-vocabulary token entropy.
    tail=np.maximum(0.,1-p5.sum(axis=1))
    h=-(p5*lps).sum(axis=1)-tail*np.log(np.maximum(tail,1.e-300))
    summary(v,h,'top5_tail_entropy')
    summary(v,p5[:,1]-p5[:,0],'negative_gap')
    v['tail_mass_mean']=float(tail.mean())
    v['tail_mass_max']=float(tail.max())
    return v
