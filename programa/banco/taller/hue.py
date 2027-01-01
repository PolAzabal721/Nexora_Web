import sys,glob,json,re,os,numpy as np; sys.path[:0]=["/home/claude/polazabal721/sv/programa"]
import huecos as q
V={}
for f in sorted(glob.glob("dib_r*/*/escena.json"),key=lambda f:int(re.findall(r"_r(\d+)",f)[0])): V[f.split("/")[1]]=os.path.dirname(f)
n=0
for h,d in V.items():
    if not os.path.exists(d+"/nube.npz"): continue
    Z=np.load(d+"/nube.npz"); X,N=Z["xyz"].astype(float),Z["n"].astype(float); E=json.load(open(d+"/escena.json")); H=E["medidas"]["alto"]; mu=E["medidas"]["caja"].get("muros") or [(*w["a"],*w["b"]) for w in E["paredes"]]; n+=1
    T=q.techo(X,N,H,mu) if not E.get("techo_inclinado") else []; S=q.suelo(X,N,mu)
    if T or S: print(h,d.split("/")[0],"TECHO",T,"SUELO",S,flush=True)
print(n,"casas")
