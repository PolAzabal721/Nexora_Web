# montar.py casa carpeta_dib : deja trabajos/arkit-<casa> con lo que calculó GitHub (tras arkit bajado, desde_arkit y etapa_medidas)
import sys,json,shutil,numpy as np
v,d=sys.argv[1:3]; T=f"trabajos/arkit-{v}"; a=np.load(T+"/nube.npz")["xyz"]; b=np.load(f"{d}/{v}/nube.npz")["xyz"]; k=float((a*b).sum()/(a*a).sum()); print("k",k,"error",float(np.abs(a*k-b).max()))
C=json.load(open(T+"/camaras.json"))
for c in C: c["R"]=(np.array(c["R"])/k).tolist(); c["C"]=(np.array(c["C"])*k).tolist(); c["escala"]=float(c.get("escala",1.0)*k)
json.dump(C,open(T+"/camaras.json","w"))
for f in "nube.npz medidas.json objetos.json objetos_det.json objetos_idx.npz escena.json".split(): shutil.copy(f"{d}/{v}/{f}",f"{T}/{f}")
