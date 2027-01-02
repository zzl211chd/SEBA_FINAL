import numpy as np,json,sys
from pathlib import Path as P
from scipy.sparse import coo_matrix
root=P(sys.argv[1]);wide=root
def read(p):return json.loads(p.read_text())
def pairs(x):return list(map(tuple,x))
g=read(root/'geo.json');w=read(wide/'geo.json')
assert g['old']==w['old'] and g['stamps']==w['stamps']
z=np.load(root/'labels53.npz');lab=z['lab'].astype(int);conf=z['conf'].astype(float)
assert np.array_equal(z['tstamp'],g['stamps'])
conf[conf<.35]=0
n,h,b=lab.shape
yy,xx=np.mgrid[1:h:4,1:b:4]
cell=((yy*4//h)*4+xx*4//b).ravel()
src=lab[:,1::4,1::4].reshape(n,-1);sc=conf[:,1::4,1::4].reshape(n,-1)
feat=np.arange(n)[:,None]*2400+cell*150+src
den=np.bincount(feat.ravel(),weights=sc.ravel(),minlength=n*2400)
geo=read(root/'geometry.json');budget=geo['budget']

def build(path,obj):
 edges=pairs(obj['edges']);idx={e:i for i,e in enumerate(edges)}
 e=np.array(edges);i,j=np.stack((e,e[:,::-1]),axis=1).reshape(-1,2).T
 q=np.load(path/'target.npy').astype(int);ok=np.load(path/'valid.npy').astype(bool)
 vis=np.load(wide/'vis.npy')
 if path!=wide:
  ix={e:k for k,e in enumerate(pairs(w['edges']))}
  vis=vis.reshape(-1,2,len(cell))[[ix[a] for a in edges]].reshape(ok.shape)
 p=src[i];r=lab[j[:,None],q//b,q%b];weight=sc[i]*conf[j[:,None],q//b,q%b]
 hit=(p==r)*weight
 rate=((hit*ok).sum(1)/((weight*ok).sum(1)+1e-12)).reshape(-1,2).min(1)
 # Native regions use soft match confidence before the hard consistency mask.
 native=set(pairs(obj['old']))
 old=np.array([e in native for e in edges])
 soft=vis*np.nan_to_num(np.load(path/'match.npy').mean(-1),nan=0.).clip(0,1)
 support=hit*np.where(np.repeat(old,2)[:,None],soft,ok)
 ids=feat[i];v=support/np.maximum(den[ids],1e-9)
 co=coo_matrix((v.ravel(),(np.repeat(np.arange(len(e)),2*len(cell)),ids.ravel())),shape=(len(e),n*2400)).tocsr()
 co.eliminate_zeros()
 return idx,rate,co,old
idx,rate,co,old=build(root,g)
zero=pairs(geo['zero'])
donors=np.array([idx[e] for e in zero],dtype=int);base=np.asarray(co[old].sum(0)).ravel()
print('zero donors with pre-mask semantic evidence',sum(co[donors].getnnz(1)>0),len(zero))
def delta(mat,s,sign):
 a=mat.copy();a.data=np.log1p(sign*a.data/(1+s[a.indices]))
 return np.asarray(a.sum(1)).ravel()
def change(s,k,sign):
 row=co[k];s[row.indices]+=sign*row.data
past=root
for mode,key in [('SGER3C','C')]:
 oldplan=read(past/(key+'.json'))
 fixed=pairs(oldplan['add'])[:len(zero)];budget=len(fixed)
 s=base.copy();minus=co[donors];free=np.ones(len(zero),bool)
 rm=[];hist=[];ties=[]
 for p in fixed:
  gain=delta(co[[idx[p]]],s,1)[0]
  change(s,idx[p],1)
  loss=-delta(minus,s,-1)
  j=int(np.argmin(np.where(free,loss,np.inf)))
  ties.append(int(np.sum(free&(loss==loss[j]))))
  free[j]=False;r=zero[j]
  cost=-delta(co[[idx[r]]],s,-1)[0];change(s,idx[r],-1)
  rm.append(r);hist.append(float(gain-cost))
 assert len(set(fixed))==len(set(rm))==budget
 plan=dict(cands=oldplan['cands'],requested=len(oldplan['add']),add=fixed,remove=rm,semantic_net=hist,ties=ties,reference=key,changed=len(set(rm)-set(pairs(oldplan['remove']))))
 (root/(mode+'.json')).write_text(json.dumps(plan))
 print(mode,budget,plan['changed'],flush=True)