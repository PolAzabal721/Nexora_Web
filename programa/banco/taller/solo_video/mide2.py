import sys,os,glob,numpy as np; P="/home/claude/polazabal721/sv/programa"; sys.path[:0]=[P,"dep"]
import pycolmap as pc; from comun import Trabajo; import geometria as g
for h in sys.argv[1:]:
    os.chdir("/home/claude/w"); C={os.path.basename(c.nombre):np.asarray(c.C) for c in g.camaras(Trabajo("arkit-"+h))}; os.chdir("da3"); tot=len(glob.glob(f"sfm_{h}/im/*"))
    for d in sorted(glob.glob(f"sfm_{h}/[0-9]*")):
        R=pc.Reconstruction(d); I=[i for i in R.images.values() if i.has_pose and i.name in C]; 
        if len(I)<10: continue
        B=np.array([i.projection_center() for i in I]); A=np.array([C[i.name] for i in I]); ok=np.ones(len(I),bool)
        for _ in range(8):
            mb,ma=B[ok].mean(0),A[ok].mean(0); U,S,V=np.linalg.svd((A[ok]-ma).T@(B[ok]-mb)); dd=np.diag([1,1,np.sign(np.linalg.det(U@V))]); Q=U@dd@V; s=np.trace(np.diag(S)@dd)/((B[ok]-mb)**2).sum(); e=np.linalg.norm(s*(B-mb)@Q.T+ma-A,axis=1); ok=e<max(.05,3*np.median(e))
        print(h,"trozo de",len(I),"de",tot,"fotos: error medio",round(100*float(np.median(e)),1),"cm, p90",round(100*float(np.percentile(e,90)),1))
