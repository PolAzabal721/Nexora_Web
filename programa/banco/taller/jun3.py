import json,glob,re,os,sys,types,numpy as np; sys.path[:0]=["/home/claude/polazabal721/sv/programa"]
import enteros as en,sofas
V={}
for f in sorted(glob.glob("dib_r*/*/informe.json"),key=lambda f:int(re.findall(r"_r(\d+)",f)[0])): V[f.split("/")[1]]=os.path.dirname(f)
n=0
for h,d in V.items():
    try: L=json.load(open(d+"/objetos_det.json"))
    except Exception: continue
    if not os.path.exists(d+"/nube.npz"): continue
    Z=np.load(d+"/nube.npz"); X=Z["xyz"].astype(float); n+=1; i=json.load(open(d+"/informe.json")); F=[[round(v,2) for v in q["apple"][:2]] for q in (i.get("repaso") or {}).get("fichas",[]) if q["tipo"]=="sofa"]; S=[]
    t=types.SimpleNamespace(log=S.append); L=en.asientos_en_linea(t,L,X,Z["rgb"]); L=sofas.salientes_pronto(t,L,X)
    for s in S: print(h,s,"Apple",F)
print(n)
