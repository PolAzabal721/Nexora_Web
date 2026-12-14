import json,sys,collections
for f in ("resultados_mesas_4.json","resultados_perfecto_1.json"):
    C=json.load(open(f))["casas"].values()
    C=[c for c in C if c.get("notas") and None not in c["notas"]]
    tot=0; F=collections.Counter(); S=collections.Counter(); M=collections.Counter(); fu=0; notas=[]
    for c in C:
        d=c["detalle"][0]; F.update(d["faltan"]); S.update(d["sobran"]); M.update((a,b) for a,b in d["mal"]); fu+=len(d["fuera"]); notas.append(c["notas"][0])
        tot+=len(d.get("cajas_apple") or [])
    n=len(C); mean=sum(notas)/n
    print("==",f,"casas",n,"media",round(mean,2),"muebles Apple",tot)
    print(" faltan",sum(F.values()),F.most_common(6)); print(" tipo mal",sum(M.values()),M.most_common(8)); print(" sobran",sum(S.values()),S.most_common(6)); print(" fuera hab",fu)
    print(" casas >=80:",sum(x>=80 for x in notas),"| <40:",sum(x<40 for x in notas))
