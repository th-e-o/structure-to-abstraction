import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np,pandas as pd,test as T
c=pd.read_csv(T.H/'out/counts.csv',parse_dates=['day']).day
from concurrent.futures import ProcessPoolExecutor
def go(a):
    s,plant=a; g=np.random.default_rng(s); n=len(c); v=np.zeros(n)
    for i in range(1,n): v[i]=.95*v[i-1]+.25*g.normal()
    R=pd.DataFrame(np.exp(v)[:,None]*g.normal(size=(n,6)),c,T.TH); R.index.name='day'
    if plant:
        p=f'/tmp/f{s}.csv';R.to_csv(p);X,P=T.load(p); z=X['oil'].shift(1).fillna(0); R.loc[z.index,'oil']+=plant*R['oil'].std()*z/z.std()
    p=f'/tmp/f{s}.csv';R.to_csv(p); f=T.run(p)[0]; return f['pass'].any(), f[(f.theme=='oil')&(f.measure=='direction')&(f.question=='before')]['pass'].iloc[0]
if __name__=='__main__':
    with ProcessPoolExecutor() as e:
        for pl in (0,.3): print(pl,np.mean(list(e.map(go,[(s+1000*int(pl*10),pl) for s in range(40)])),0))
