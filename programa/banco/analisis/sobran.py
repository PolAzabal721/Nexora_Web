import json,math,collections
exec(open('analisis/porque.py').read().split('R=collections')[0])
C=json.load(open("resultados_mesas_4.json"))["casas"].values()
R=collections.defaultdict(collections.Counter)
for h in C:
    if not h.get("notas") or None in h["notas"]: continue
    d=h["detalle"][0]; B=d.get("habitacion") or {}
    for o in d["cajas_programa"]:
        t=o["tipo"]
        if o["emparejado"] or t not in ("armario","silla","mueble_bajo"): continue
        P=list(pts(o))
        cub=max([sum(dentro(p,g) for p in P)/len(P) for g in d["cajas_apple"]] or [0])
        pared=bool(B) and min(min(x-B["x0"],B["x1"]-x,y-B["y0"],B["y1"]-y) for x,y in P)<0.25
        k="encima de un mueble de Apple (repetido o mal tipo)" if cub>=.3 else ("sin mueble de Apple, pegado a la pared" if pared else "sin mueble de Apple, en medio")
        R[t][k]+=1
for t,v in R.items(): print(t,dict(v))

# ¿y los armarios BUENOS? cuántos quedarían fuera de la regla «pegado a la pared»
for lim in (0.3,0.5,0.8):
    bien=mal=0
    for h in C:
        if not h.get("notas") or None in h["notas"]: continue
        d=h["detalle"][0]; B=d.get("habitacion") or {}
        for o in d["cajas_programa"]:
            if o["tipo"]!="armario" or not B: continue
            if min(min(x-B["x0"],B["x1"]-x,y-B["y0"],B["y1"]-y) for x,y in pts(o))>lim:
                if o["emparejado"]: bien+=1
                else: mal+=1
    print("armarios a mas de",lim,"m de la pared: quitaria",mal,"de sobra y",bien,"buenos")
