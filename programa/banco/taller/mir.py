import sys,glob,os,math; from pl import *
import diagonales as di, miradores as mi
hs=sys.argv[1:] or [d.split("-")[-1] for d in sorted(glob.glob("trabajos/arkit-*")) if os.path.exists(d+"/nube.npz") and os.path.exists(d+"/medidas.json") and (os.path.exists(d+"/objetos_det.json") or os.path.exists(d+"/objetos.json"))]; n=0
for h in hs:
    try:
        t,C,X,N,K,m,O=datos(h); H=m["alto"]; B=[o["caja"] for o in O if o["tipo"] not in ee.SIN_MURO]; P=hb.planta(X,N,C,m["caja"],H,B)
        if P is None: continue
        P=hb.bloques(P,B); Q=[w["a"] for w in hb.muros(P)]; Q=di.planta(Q,X,N,H,np.array([c.C for c in C])) or Q; n+=1; R=mi.planta(Q,X,N,H,lambda s:print(h,s,flush=True))
        if R: pinta(X,K,[(Q,"blue"),(R,"red")],f"mir_{h}.jpg",S=95,z0=.1); print([(round(x,2),round(y,2)) for x,y in R])
    except Exception as e: print(h,type(e).__name__,e)
print(n,"casas")
