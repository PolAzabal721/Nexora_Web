# planta de cada sofá corto: nube de .2 a .95 con su color, caja nuestra (roja), vecinos (azul)
import json,glob,re,os,sys,math,numpy as np; sys.path[:0]=["/home/claude/polazabal721/sv/programa"]
import enteros as en
from PIL import Image,ImageDraw
CA=[x.split(":") for x in sys.argv[2:]]; G=[]
V={}
for f in sorted(glob.glob("dib_r*/*/informe.json"),key=lambda f:int(re.findall(r"_r(\d+)",f)[0])): V[f.split("/")[1]]=os.path.dirname(f)
for h,n,ap in CA:
    d=V[h]; L=json.load(open(d+"/objetos.json")); o=[q for q in L if q["nombre"]==n.replace("_"," ")][0]; b=o["caja"]; c,a,f,W,F=en._ejes(b); Z=np.load(d+"/nube.npz"); X=Z["xyz"]; C=Z["rgb"]
    q=X[:,:2]-c; u,v=q@a,q@f; m=(X[:,2]>.15)&(X[:,2]<.95)&(np.abs(u)<2.6)&(np.abs(v)<1.5); i=np.where(m)[0]; i=i[np.argsort(X[i,2])]
    S=100; I=np.full((3*S,int(5.2*S),3),255,np.uint8); x=((u[i]+2.6)*S).astype(int).clip(0,519); y=((1.5-v[i])*S).astype(int).clip(0,299); I[y,x]=C[i]; I=Image.fromarray(I); D=ImageDraw.Draw(I)
    for p in L:
        e=p["caja"]; pc,pa,pf,pW,pF=en._ejes(e); K=[np.array(pc)+s*pW*pa+t*pF*pf-c for s,t in((1,1),(1,-1),(-1,-1),(-1,1))]; K=[((k@a+2.6)*S,(1.5-k@f)*S) for k in K]
        D.line(K+[K[0]],fill=(230,0,0) if p is o else (0,80,255),width=3 if p is o else 1); 
        if p is not o and abs(K[0][0]-260)<300 and abs(K[0][1]-150)<200: D.text((sum(k[0] for k in K)/4-20,sum(k[1] for k in K)/4),p["nombre"],fill=(0,0,200))
    D.rectangle((0,0,519,13),fill=(0,0,0)); D.text((2,1),f"{h} {n} mide {2*W:.2f}x{2*F:.2f} Apple {ap}",fill=(255,255,0)); G.append(I)
k=3; S=Image.new("RGB",(530*k,310*math.ceil(len(G)/k)),"grey"); [S.paste(g,(530*(j%k),310*(j//k))) for j,g in enumerate(G)]; S.save(sys.argv[1])
