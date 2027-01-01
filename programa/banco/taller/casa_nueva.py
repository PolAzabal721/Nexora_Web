# casa_nueva.py bajar|hacer id... : trae una casa de Apple (solo aquí, para probar por dentro) y la pasa por el programa entero
import sys; P="/home/claude/polazabal721/sv/programa"; sys.path[:0]=[P,P+"/banco"]
import os,json,time,zipfile,traceback
from nube import bajar,URL
F={c["video_id"]:c["fold"] for f in ("lista.json","lista_val2.json","lista_val3.json","lista_dibujo.json") for c in json.load(open(P+"/banco/"+f))}
que,ids=sys.argv[1],sys.argv[2:]
for v in ids:
    H=f"/home/claude/w/arkit/{v}"; t0=time.time()
    try:
        if que=="bajar":
            for f in (f"{v}_3dod_annotation.json","lowres_wide.traj"): bajar(f"{URL}/{F[v]}/{v}/{f}",os.path.join(H,f))
            for z in ("vga_wide","vga_wide_intrinsics","lowres_depth","lowres_wide_intrinsics"):
                if os.path.isdir(os.path.join(H,z)): continue
                bajar(f"{URL}/{F[v]}/{v}/{z}.zip",os.path.join(H,z+".zip")); zipfile.ZipFile(os.path.join(H,z+".zip")).extractall(H); os.remove(os.path.join(H,z+".zip"))
        else:
            from comun import CFG,Trabajo; import desde_arkit,etapa_medidas,etapa_objetos,evaluar
            CFG.update(recortes=True,cache_por_habitacion=True,revisor=True); tid=f"arkit-{v}"; desde_arkit.main(H,tid); t=Trabajo(tid); etapa_medidas.ejecutar(t); print(v,"medidas",round(time.time()-t0),"s",flush=True); etapa_objetos.ejecutar(t); print(v,"muebles",round(time.time()-t0),"s",flush=True); i=evaluar.ejecutar(tid,H); print(v,"NOTA",i.get("nota"),"faltan",i.get("faltan"),"sobran",i.get("sobran"),flush=True)
    except Exception: traceback.print_exc()
    print(v,que,round(time.time()-t0),"s",flush=True)
