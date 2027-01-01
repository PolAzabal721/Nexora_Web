import sys,numpy as np; P="/home/claude/polazabal721/sv/programa"; sys.path[:0]=[P]
from comun import Trabajo; import geometria as g, os
from PIL import Image
for h in sys.argv[2:]:
    z=np.load(f"{h}_{sys.argv[1]}.npz",allow_pickle=True); os.chdir("/home/claude/w"); t=Trabajo("arkit-"+h); C={os.path.basename(c.nombre):c for c in g.camaras(t)}; os.chdir("/home/claude/w/da3")
    I=[i for i,f in enumerate(z["F"]) if os.path.basename(str(f)) in C]; A=np.array([C[os.path.basename(str(z["F"][i]))].C for i in I]); E=z["E"][I]; R=E[:,:3,:3]; B=-np.einsum("nji,nj->ni",R,E[:,:3,3])
    def sim(B,A):
        mb,ma=B.mean(0),A.mean(0); U,S,V=np.linalg.svd((A-ma).T@(B-mb)); d=np.diag([1,1,np.sign(np.linalg.det(U@V))]); Q=U@d@V; s=np.trace(np.diag(S)@d)/((B-mb)**2).sum(); return s,Q,ma-s*Q@mb
    ok=np.ones(len(I),bool)
    for _ in range(6): s,Q,tr=sim(B[ok],A[ok]); e=np.linalg.norm(s*B@Q.T+tr-A,axis=1); ok=e<max(.15,2.5*np.median(e))
    an=[np.degrees(np.arccos(np.clip((np.trace((Q@R[k].T)@(C[os.path.basename(str(z["F"][i]))].R)) -1)/2,-1,1))) for k,i in enumerate(I)]
    print(h,"fotos",len(I),"posición: error medio",round(float(np.median(e)),3),"m, p90",round(float(np.percentile(e,90)),3),"giro medio",round(float(np.median(an)),1),"° escala",round(float(s),3))
    L=[];X=[];K=[]
    for k,i in enumerate(I):
        c=C[os.path.basename(str(z["F"][i]))]; D=z["depth"][i]; Da=np.asarray(c.profundidad() if callable(c.profundidad) else c.profundidad); H,W=D.shape; Da=Da if Da.ndim==2 else np.zeros((H,W)); a=np.asarray(Image.fromarray(Da.astype(np.float32)).resize((W,H),0)); m=(a>.2)&(a<6); L.append(np.median(np.abs(s*D[m]-a[m])/a[m])) if m.sum()>500 else None
        v,u=np.mgrid[0:H:3,0:W:3]; d=D[::3,::3]; cf=z["conf"][i][::3,::3]; q=cf>np.percentile(z["conf"],35); k_=z["K"][i]; p=np.stack([(u-k_[0,2])/k_[0,0]*d,(v-k_[1,2])/k_[1,1]*d,d],-1)[q]; p=(p-E[k][:,3])@R[k]; X.append(s*p@Q.T+tr); im=np.asarray(Image.open(str(z["F"][i])).convert("RGB").resize((W,H)))[::3,::3][q]; K.append(im)
    X=np.concatenate(X);K=np.concatenate(K); N=np.load(f"/home/claude/w/trabajos/arkit-{h}/nube.npz")["xyz"]; from scipy.spatial import cKDTree; r=np.random.default_rng(0); d1=cKDTree(N).query(X[r.choice(len(X),20000)])[0]; d2=cKDTree(X).query(N[r.choice(len(N),20000)])[0]
    print("   distancias: error medio",round(100*float(np.median(L)),1) if L else None,"% | nube: a",round(100*float(np.median(d1)),1),"cm de la del láser; cubre el",round(100*float((d2<.10).mean())),"% a menos de 10 cm"); np.savez_compressed(f"nube_{h}.npz",xyz=X.astype(np.float32),rgb=K)
