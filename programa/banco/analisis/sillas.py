import json,math,collections
exec(open('analisis/porque.py').read().split('R=collections')[0])
C=json.load(open("resultados_mesas_4.json"))["casas"].values()
T=collections.Counter(); D=[]
for h in C:
    if not h.get("notas") or None in h["notas"]: continue
    d=h["detalle"][0]
    sillas=[o for o in d["cajas_programa"] if o["tipo"]=="silla" and o["emparejado"]]
    for o in d["cajas_programa"]:
        if o["tipo"]!="silla" or o["emparejado"]: continue
        P=list(pts(o))
        best=max([(sum(dentro(p,g) for p in P)/len(P),g) for g in d["cajas_apple"]],key=lambda x:x[0],default=(0,None))
        if best[0]<.3: continue
        g=best[1]; T[(g["tipo"],"ya encontrado" if g["encontrado"] else "sin encontrar")]+=1
        if g["tipo"] in("chair","stool"): D.append(round(min((math.hypot(o["cx"]-s["cx"],o["cy"]-s["cy"]) for s in sillas),default=9),2))
print(T.most_common()); print("distancia a la silla buena más cercana:",sorted(D))
