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
    with torch.no_grad(): p=MO.inference([f"{PRE}_{h}/im/{f}" for f in F],process_res=392)
    return {f:(E[:3,:3].T,-E[:3,:3].T@E[:3,3]) for f,E in zip(F,p.extrinsics)}
def nota(h,G):
    os.chdir("/home/claude/w"); C={os.path.basename(c.nombre):np.asarray(c.C) for c in g.camaras(Trabajo("arkit-"+h))}; os.chdir("da3"); I=[k for k in G if k in C]; B=np.array([G[k][1] for k in I]); A=np.array([C[k] for k in I]); ok=np.ones(len(I),bool)
    for _ in range(8):
        mb,ma=B[ok].mean(0),A[ok].mean(0); U,S,V=np.linalg.svd((A[ok]-ma).T@(B[ok]-mb)); dd=np.diag([1,1,np.sign(np.linalg.det(U@V))]); Q=U@dd@V; s=np.trace(np.diag(S)@dd)/((B[ok]-mb)**2).sum(); e=np.linalg.norm(s*(B-mb)@Q.T+ma-A,axis=1); ok=e<max(.1,3*np.median(e))
    return f"{len(I)} fotos, error medio {100*np.median(e):.1f} cm, p90 {100*np.percentile(e,90):.1f}"
PRE=sys.argv[1]
def une_trozo(h,G,t,F,ancho=20):
    """varios puntos de paso entre lo puesto y el trozo; gana el que mejor cuadra por los dos lados"""
    pos=[i for i,f in enumerate(F) if f in t]; me=[]; C=sorted({min(len(F)-ancho,max(0,c-ancho//2)) for i in pos for c in (i,) if any(0<=j<len(F) and F[j] in G and F[j] not in t for j in range(i-6,i+7))}); C=C[::max(1,len(C)//5)][:6]
    for a in C:
        W=F[a:a+ancho]; B=tramo(h,W); r1=une(G,B); 
        if not r1 or r1[5]<4: continue
        L=lleva(B,r1); r2=une(L,t)
        if not r2 or r2[5]<4: continue
        e=max(r1[3]/max(r1[6],1e-6),r2[3]/max(r2[6],1e-6))+max(r1[4],r2[4])/60; me.append((e,r2,a)); print("   paso",a,"error",round(e,3),"comunes",r1[5],r2[5],"giros",round(r1[4],1),round(r2[4],1),flush=True)
    return min(me,key=lambda q:q[0]) if me else None
for h in sys.argv[2:]:
    T=sorted((poses(d) for d in glob.glob(f"{PRE}_{h}/[0-9]*")),key=len,reverse=True); T=[t for t in T if len(t)>=8]; F=sorted(os.path.basename(f) for f in glob.glob(f"{PRE}_{h}/im/*")); G=T.pop(0); print(h,"trozos",[len(G)]+[len(t) for t in T],flush=True)
    for t in list(T):
        r=une(G,t); print("  comunes",r and (r[5],round(r[4],1),round(r[3]/max(r[6],1e-6),3)))
        if r and r[5]>=3 and r[4]<4 and r[3]<.08*max(r[6],1e-6): G={**lleva(t,r),**G}; T.remove(t)
    print("  solo comunes →",nota(h,G),"quedan",[len(t) for t in T],flush=True)
    for t in list(T):
        q=une_trozo(h,G,t,F)
        if q and q[0]<.25: G={**lleva(t,q[1]),**G}; print("  trozo de",len(t),"unido →",nota(h,G),flush=True)
    for v in range(20):                                                   # fotos sueltas
        fal=[i for i,f in enumerate(F) if f not in G]
        if not fal: break
        i=fal[0] if v%2==0 else fal[-1]; a=min(max(0,len(F)-16),max(0,i-8)); W=F[a:a+16]; B=tramo(h,W); r=une(G,B)
        if not r or r[5]<4: break
        G={**lleva(B,r),**G}
    print("  al final →",nota(h,G),flush=True); np.save(f"pos_{h}.npy",G,allow_pickle=True)
