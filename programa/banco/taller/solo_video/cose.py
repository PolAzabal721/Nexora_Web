# une los trozos de COLMAP: primero por las fotos que comparten; lo que quede, con tramos cortos del modelo de profundidad que pasan de un trozo a otro
import sys,os,glob,types,numpy as np; P="/home/claude/polazabal721/sv/programa"; sys.path[:0]=[P,"src","dep"]
import pycolmap as pc, torch; torch.jit.script=getattr(torch.jit,"script",lambda f,*a,**k:f); torch.set_num_threads(2)
for m in("open3d","gsplat","moviepy","moviepy.editor","xformers","pillow_heif","evo"):
    try: __import__(m)
    except Exception: sys.modules[m]=types.ModuleType(m)
from comun import Trabajo; import geometria as g
def poses(d): R=pc.Reconstruction(d); return {i.name:(np.array(i.cam_from_world().matrix()[:3,:3]).T,np.array(i.projection_center())) for i in R.images.values() if i.has_pose}
def une(A,B):
    """de B a A por las fotos comunes: giro medio, escala y sitio → (s,Q,t,error) """
    K=[k for k in B if k in A]
    if len(K)<2: return None
    M=sum(A[k][0]@B[k][0].T for k in K); U,_,V=np.linalg.svd(M); Q=U@np.diag([1,1,np.linalg.det(U@V)])@V; a=np.array([A[k][1] for k in K]); b=np.array([B[k][1] for k in K])@Q.T; da,db=np.linalg.norm(a[:,None]-a[None],axis=2),np.linalg.norm(b[:,None]-b[None],axis=2); m=db>1e-6*db.max()
    if not m.any(): return None
    s=float(np.median(da[m]/db[m])); t=np.median(a-s*b,0); gi=max(np.degrees(np.arccos(np.clip((np.trace(A[k][0].T@Q@B[k][0])-1)/2,-1,1))) for k in K); return s,Q,t,float(np.median(np.linalg.norm(s*b+t-a,axis=1))),gi,len(K),float(da.max())
def lleva(B,T): s,Q,t=T[:3]; return {k:(Q@R,s*Q@C+t) for k,(R,C) in B.items()}
def tramo(h,F):
    from depth_anything_3.api import DepthAnything3
    global MO
    if "MO" not in globals(): MO=DepthAnything3.from_pretrained("depth-anything/DA3-BASE").eval()
    with torch.no_grad(): p=MO.inference([f"sfm_{h}/im/{f}" for f in F],process_res=392)
    return {f:(E[:3,:3].T,-E[:3,:3].T@E[:3,3]) for f,E in zip(F,p.extrinsics)}
def nota(h,G):
    os.chdir("/home/claude/w"); C={os.path.basename(c.nombre):np.asarray(c.C) for c in g.camaras(Trabajo("arkit-"+h))}; os.chdir("da3"); I=[k for k in G if k in C]; B=np.array([G[k][1] for k in I]); A=np.array([C[k] for k in I]); ok=np.ones(len(I),bool)
    for _ in range(8):
        mb,ma=B[ok].mean(0),A[ok].mean(0); U,S,V=np.linalg.svd((A[ok]-ma).T@(B[ok]-mb)); dd=np.diag([1,1,np.sign(np.linalg.det(U@V))]); Q=U@dd@V; s=np.trace(np.diag(S)@dd)/((B[ok]-mb)**2).sum(); e=np.linalg.norm(s*(B-mb)@Q.T+ma-A,axis=1); ok=e<max(.1,3*np.median(e))
    return f"{len(I)} fotos, error medio {100*np.median(e):.1f} cm, p90 {100*np.percentile(e,90):.1f}"
for h in sys.argv[1:]:
    T=sorted((poses(d) for d in glob.glob(f"sfm_{h}/[0-9]*")),key=len,reverse=True); T=[t for t in T if len(t)>=8]; F=sorted(os.path.basename(f) for f in glob.glob(f"sfm_{h}/im/*")); G=T.pop(0); print(h,"trozos",[len(G)]+[len(t) for t in T],flush=True)
    cambio=True
    while cambio:
        cambio=False
        for t in list(T):
            r=une(G,t)
            if r and r[5]>=3 and r[4]<4 and r[3]<.06*max(r[6],1e-6): L=lleva(t,r); G={**L,**G}; T.remove(t); cambio=True; print("  por fotos comunes:",r[5],"giro",round(r[4],1)); break
    print("  solo comunes →",nota(h,G),"quedan",[len(t) for t in T],flush=True)
    for v in range(14):                                                   # lo que falta, pegado por tramos de 16 fotos que empiezan dentro de lo ya puesto
        fal=[i for i,f in enumerate(F) if f not in G]
        if not fal: break
        bor=[i for i in fal if (i>0 and F[i-1] in G) or (i+1<len(F) and F[i+1] in G)]; i=bor[v%len(bor)]; izq=i>0 and F[i-1] in G; W=F[max(0,i-8):i+8] if izq else F[max(0,i-7):i+9]; B=tramo(h,W); r=une(G,B)
        if not r or r[5]<3: continue
        L=lleva(B,r); nu={k:x for k,x in L.items() if k not in G}; u=[t for t in T if sum(k in L for k in t)>=3]
        if u: q=une(L,u[0]); G={**lleva(u[0],q),**G}; T.remove(u[0])
        G={**nu,**G} if not u else {**{k:x for k,x in nu.items() if k not in G},**G}; print("  tramo en",i,"giro",round(r[4],1),"fotos",len(G),"con trozo" if u else "",flush=True)
    print("  con tramos →",nota(h,G),flush=True); np.save(f"pos_{h}.npy",G,allow_pickle=True)
