import sys,json,glob,re,os,numpy as np,types; P="/home/claude/polazabal721/sv/programa"; sys.path[:0]=[P]
import habitacion as hb, geometria as g, diagonales
from comun import Trabajo
import etapa_escena as ee
from PIL import Image,ImageDraw
def datos(h):
    t=Trabajo("arkit-"+h); C=g.camaras(t); z=np.load(t.ruta("nube.npz")); m=t.leer("medidas.json"); O=t.leer("objetos_det.json") or t.leer("objetos.json"); return t,C,z["xyz"].astype(float),z["n"].astype(float),z["rgb"],m,O
def pinta(X,K,lines,nom,M=None,S=95,z0=1.0):
    k=(X[:,2]>z0)&(X[:,2]<2.2); lo=np.percentile(X[k][:,:2],.2,0)-.2; hi=np.percentile(X[k][:,:2],99.8,0)+.2; W,H=((hi-lo)*S).astype(int); J=np.full((H,W,3),255,np.uint8); q=((X[k][:,:2]-lo)*S).astype(int); o=(q>=0).all(1)&(q[:,0]<W)&(q[:,1]<H); J[H-1-q[o][:,1],q[o][:,0]]=(K[k][o]*.7).astype(np.uint8); J=Image.fromarray(J); d=ImageDraw.Draw(J); f=lambda p:((p[0]-lo[0])*S,H-1-(p[1]-lo[1])*S)
    for Q,c in lines: d.line([f(p) for p in Q]+[f(Q[0])],fill=c,width=3)
    J.save(nom); return J.size
if __name__=="__main__":
    h=sys.argv[1]; t,C,X,N,K,m,O=datos(h); mu=[o["caja"] for o in O if o["tipo"] not in ee.SIN_MURO]; B=m["caja"]; H=m["alto"]; CC=np.array([c.C for c in C])
    G=None; L=[]
    for r in (.1,.16,.25,.4,.6,.9,1.4):
        Q=hb._planta(X,N,C,B,H,r=r,G_=G)
        if Q is None: print(r,"nada"); continue
        G=Q["G_"]; q=hb.calidad(Q,CC); print(r,{k:round(float(v),2) for k,v in q.items()},[(round(x,2),round(y,2)) for x,y in hb.contorno(Q)[0]]); 
    V=[q for q in (Q,) if q]; print("Lx",[round(x,2) for x in Q["Lx"]]); print("Ly",[round(x,2) for x in Q["Ly"]])
    P0=hb.planta(X,N,C,B,H,mu); print("final",[(round(x,2),round(y,2)) for x,y in hb.contorno(P0)[0]]); P1=hb.planta(X,N,C,B,H,[]); print("sin muebles",[(round(x,2),round(y,2)) for x,y in hb.contorno(P1)[0]])
    print(pinta(X,K,[(hb.contorno(P0)[0],"red"),(hb.contorno(P1)[0],"blue")],f"pl_{h}.jpg"))
