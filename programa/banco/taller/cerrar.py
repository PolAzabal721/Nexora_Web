import json,re,os,glob,sys
B="banco/"; W="/home/claude/w/"; NR=json.load(open(B+"notas_rondas.json")); N=NR["casas"]; R=json.load(open(B+"reparto.json")); FF=json.load(open(B+"fotos_fijas.json")); KF=FF.get("casas",FF)
def find(o):
    if isinstance(o,list) and o and isinstance(o[0],dict) and "ronda" in o[0]: return o
    for v in (o.values() if isinstance(o,dict) else []):
        r=find(v)
        if r: return r
L=find(R)
def tot():
    U={k:[] for k in("nota","parecido","color")}; P={k:[] for k in U}
    for h,v in N.items():
        rs=sorted((int(x.split()[1]),y) for x,y in v.items())
        for k in U:
            z=[y[k] for _,y in rs if y.get(k) is not None]
            if z: U[k].append(z[-1])
            if len(z)>1: P[k].append((z[0],z[-1]))
    return {k:(round(sum(v)/len(v),1),len(v)) for k,v in U.items()},{k:(round(sum(a for a,_ in v)/len(v),1),round(sum(b for _,b in v)/len(v),1),len(v),sum(b>a for a,b in v),sum(b<a for a,b in v)) for k,v in P.items()}
print("antes",tot()); r=L[-1]; n=r["ronda"]; rep=[]; M={k:[] for k in("nota","parecido","color")}
for h in r["casas"]+r["repetidas"]:
    i=json.load(open(f"{W}dib_r{n}/{h}/informe.json")); d={k:i[k] for k in("nota","parecido","color") if i.get(k) is not None and i[k]==i[k]}
    if h in r["casas"]:
        [M[k].append(v) for k,v in d.items()]; f=sorted(glob.glob(f"{W}dib_r{n}/{h}/dibujo_v00_*.jpg")); KF.update({h:["v00/"+os.path.basename(x).replace("dibujo_","") for x in f]} if 3<=len(f)<=5 else {})
    else: q=sorted((int(x.split()[1]),y) for x,y in N[h].items() if x!=f"ronda {n}"); rep.append(f"{h} {q[-1][1].get('parecido','—')} → {d.get('parecido','—')}")
    N.setdefault(h,{})[f"ronda {n}"]=d
r.update(estado="cerrada",acierto=round(sum(M["nota"])/len(M["nota"]),1),parecido=round(sum(M["parecido"])/len(M["parecido"]),1),color=round(sum(M["color"])/len(M["color"]),1),repetidas_parecido="; ".join(rep)); r["fallos"]=json.loads(sys.argv[1]); print(r)
lista=json.load(open(B+"lista_dibujo.json")); lista=lista if isinstance(lista,list) else lista.get("casas") or next(v for v in lista.values() if isinstance(v,list)); lista=[str(x if not isinstance(x,dict) else x["video_id"]) for x in lista]; k=sum(len(q["casas"]) for q in L); print("indice",k,len(lista),lista[k-10:k]==r["casas"])
nue=lista[k:k+10]; assert not set(nue)&{c for q in L for c in q["casas"]}; L.append(dict(ronda=n+1,fecha="2027-01-01",casas=nue,repetidas=sys.argv[2].split(),estado="lanzada",fallos=[])); print("despues",tot()); print("LANZAR"," ".join(nue+sys.argv[2].split()))
if "si" in sys.argv[3:]:
    for f,o,s in (("notas_rondas",NR,1),("reparto",R,2),("fotos_fijas",FF,0)): open(B+f+".json","w").write(json.dumps(o,ensure_ascii=False,indent=s)+"\n")
