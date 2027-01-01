# el programa de verdad hasta que los muebles están colocados, desde lo que salió del detector en GitHub; en una carpeta aparte
import sys,json,os,shutil,glob,re,copy,time; P="/home/claude/polazabal721/sv/programa"; sys.path[:0]=[P]
from comun import Trabajo; import etapa_escena as ee
class Alto(Exception): pass
V={}
for f in sorted(glob.glob("dib_r*/*/objetos_det.json"),key=lambda f:int(re.findall(r"_r(\d+)",f)[0])): V[f.split("/")[1]]=os.path.dirname(f)
for h in sys.argv[1:]:
    d=V[h]; T=f"trabajos/arkit-{h}t"; S=f"trabajos/arkit-{h}"; shutil.rmtree(T,ignore_errors=True); os.makedirs(T)
    for f in os.listdir(S):
        if f in("fotos","colmap","fotos_luz"): os.symlink(os.path.abspath(f"{S}/{f}"),f"{T}/{f}")
        elif os.path.isfile(f"{S}/{f}") and f!="proceso.log": shutil.copy(f"{S}/{f}",f"{T}/{f}")
    shutil.copy(d+"/objetos_det.json",T+"/objetos.json"); [shutil.copy(f"{d}/{f}",f"{T}/{f}") for f in("nube.npz","medidas.json","objetos_idx.npz","estorbos.json") if os.path.exists(f"{d}/{f}")]; os.makedirs(T+"/texturas",exist_ok=True)
    i=json.load(open(d+"/informe.json")); F={q["id"]:q for q in (i.get("repaso") or {}).get("fichas",[]) if q.get("mide")}; viejo=ee.con_lo_medido; t0=time.time()
    def corta(t,objs):
        A={o["id"]:(o["nombre"],o["tipo"],max(o["caja"]["sx"],o["caja"]["sy"])) for o in objs}; json.dump(objs,open(f"medio/{h}.json","w"),default=lambda o:o.tolist() if hasattr(o,"tolist") else str(o)); N=viejo(t,objs)
        q={o["id"] for o in N}
        for k,(n,ti,l) in A.items():
            if k not in q: print(h,"FUERA",n,"(Apple la tiene)" if k in F else "(Apple no la tiene)")
        for o in N:
            l=max(o["caja"]["sx"],o["caja"]["sy"]); 
            if o.get("alargado") and abs(l-A[o["id"]][2])>.03: a=F.get(o["id"]); ap=max(a["apple"][:2]) if a else None; print(h,o["nombre"],round(A[o["id"]][2],2),"→",round(l,2),"Apple",ap and round(ap,2),"" if not ap else "mejor" if abs(l/ap-1)<abs(A[o["id"]][2]/ap-1) else "PEOR")
        raise Alto
    ee.con_lo_medido=corta; os.makedirs("medio",exist_ok=True)
    try: ee.ejecutar(Trabajo(f"arkit-{h}t"))
    except Alto: pass
    except Exception as e: print(h,"ERROR",type(e).__name__,e)
    ee.con_lo_medido=viejo; print(h,"hecha",round(time.time()-t0),"s",flush=True); shutil.rmtree(T,ignore_errors=True)
