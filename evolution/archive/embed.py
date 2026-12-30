"""Vectors of headline and first words, by a free service. Usage: python evolution/archive/embed.py /folder"""
import sys,json,time,urllib.request as u,numpy as np,os
from concurrent.futures import ThreadPoolExecutor
sys.path[:0]=[str(__import__("pathlib").Path(__file__).resolve().parent.parent/"topics")]
import choose as C
d=C.load(sys.argv[1]); print(d.source_id.value_counts().to_dict(),flush=True)
d=d.sort_values("source_id",ascending=False,kind="stable")
X=[f"{t} | {l}" for t,l in zip(d.title,d.lead)]; ids=d.id.values; O=sys.argv[1]+"/emb"; os.makedirs(O,exist_ok=True); np.save(O+"/ids.npy",np.array(ids.tolist(),dtype="U40"))
B=2048
def call(x):
    for w in(3,10,30,90,None):
        try:
            r=json.load(u.urlopen(u.Request("https://llm.lab.sspcloud.fr/api/embeddings",json.dumps(dict(model="qwen3-embedding-8b",input=x)).encode(),{"Content-Type":"application/json","Authorization":"Bearer x"}),timeout=120))
            v=np.array([e["embedding"][:1024] for e in sorted(r["data"],key=lambda e:e["index"])],np.float32); assert len(v)==len(x); return (v/np.linalg.norm(v,axis=1,keepdims=True)).astype(np.float16)
        except Exception as e:
            if w is None: raise
            time.sleep(w)
with ThreadPoolExecutor(3) as ex:
    for k in range(0,len(X),B):
        f=f"{O}/{k}.npy"
        if os.path.exists(f): continue
        x=X[k:k+B]; np.save(f,np.vstack(list(ex.map(call,[x[i:i+64] for i in range(0,len(x),64)])))); print(k,time.strftime("%X"),flush=True)
print("done")
