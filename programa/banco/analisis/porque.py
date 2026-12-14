import json,math,collections,sys
C=json.load(open("resultados_mesas_4.json"))["casas"].values()
def pts(c,n=12):
    co,si=math.cos(c["yaw"]),math.sin(c["yaw"])
    for i in range(n):
        for j in range(n):
            a=((i+.5)/n-.5)*c["sx"]; d=((j+.5)/n-.5)*c["sy"]
            yield c["cx"]+a*co-d*si, c["cy"]+a*si+d*co
def dentro(p,c):
    co,si=math.cos(c["yaw"]),math.sin(c["yaw"]); x,y=p[0]-c["cx"],p[1]-c["cy"]
    return abs(x*co+y*si)<=c["sx"]/2+.05 and abs(-x*si+y*co)<=c["sy"]/2+.05
R=collections.Counter(); T=collections.defaultdict(collections.Counter)
for h in C:
    if not h.get("notas") or None in h["notas"]: continue
    d=h["detalle"][0]; B=d.get("habitacion") or {}
    for g in d["cajas_apple"]:
        if g["encontrado"]: continue
        if B and (g["cx"]<B["x0"]-.1 or g["cx"]>B["x1"]+.1 or g["cy"]<B["y0"]-.1 or g["cy"]>B["y1"]+.1): k="fuera de la habitacion medida"
        else:
            P=list(pts(g)); cub=max([sum(dentro(p,o) for p in P)/len(P) for o in d["cajas_programa"]] or [0])
            k="tapado por otro mueble nuestro (juntados o mal tipo)" if cub>=.5 else ("tocando otro mueble (mal medido o colocado)" if cub>0.1 else "no hay nada en ese sitio")
        R[k]+=1; T[k][g["tipo"]]+=1
for k,v in R.most_common(): print(v,k,T[k].most_common(4))
