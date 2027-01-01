import json,glob,re,os,sys,types,copy,numpy as np; sys.path[:0]=["/home/claude/polazabal721/sv/programa"]
import enteros
V={}
for f in sorted(glob.glob("dib_r*/*/informe.json"),key=lambda f:int(re.findall(r"_r(\d+)",f)[0])): V[f.split("/")[1]]=f
me=pe=0
for h,f in V.items():
    d=os.path.dirname(f)
    if not os.path.exists(d+"/nube.npz"): continue
    L=json.load(open(d+"/objetos.json"))
    if not isinstance(L,list): continue
    Z_=np.load(d+"/nube.npz"); X=Z_["xyz"]; A={o["id"]:copy.deepcopy(o["caja"]) for o in L}; S=[]; N=enteros.poner(types.SimpleNamespace(log=S.append),L,X.astype(float),Z_["rgb"],Z_["n"].astype(float))
    if not S: continue
    F={q["id"]:q for q in (json.load(open(f)).get("repaso") or {}).get("fichas",[]) if q.get("mide")}
    for s in S: print(h,s)
    for o in N:
        if o.get("alargado"):
            q=F.get(o["id"]); a=max(A[o["id"]]["sx"],A[o["id"]]["sy"]); b=max(o["caja"]["sx"],o["caja"]["sy"])
            if q: x=max(q["apple"][:2]); ok=abs(b/x-1)<abs(a/x-1); me+=ok; pe+=not ok; print("    Apple",x,q["tipo"],"ANTES",round(a,2),"AHORA",round(b,2),"mejor" if ok else "PEOR")
            else: print("    sin ficha de Apple")
print("mejoran",me,"empeoran",pe)
