# con las posiciones ya puestas (pos_<h>.npy): distancias de cada foto con el modelo, sabiendo dónde está; nota contra el láser
import sys,os,glob,types,numpy as np,time; P="/home/claude/polazabal721/sv/programa"; sys.path[:0]=[P,"src","dep"]
import pycolmap as pc, torch; torch.jit.script=getattr(torch.jit,"script",lambda f,*a,**k:f); torch.set_num_threads(2)
for m in("open3d","gsplat","moviepy","moviepy.editor","xformers","pillow_heif","evo"):
    try: __import__(m)
    except Exception: sys.modules[m]=types.ModuleType(m)
from depth_anything_3.api import DepthAnything3
h=sys.argv[1]; S=sys.argv[2]; G=np.load(f"pos_{h}.npy",allow_pickle=True).item(); F=sorted(G); V=16; PASO=12
R=max((pc.Reconstruction(d) for d in glob.glob(f"{S}_{h}/[0-9]*")),key=lambda r:r.num_reg_images()); cam=list(R.cameras.values())[0]; K=cam.calibration_matrix(); print("cámara",cam.model,np.round(cam.params,3),cam.width,cam.height)
M=DepthAnything3.from_pretrained("depth-anything/DA3-BASE").eval(); D={}; t0=time.time()
for a in range(0,max(1,len(F)-V+PASO),PASO):
    W=F[a:a+V] if a+V<=len(F) else F[-V:]; E=np.stack([np.vstack([np.c_[G[f][0].T,-G[f][0].T@G[f][1]],[0,0,0,1]]) for f in W]).astype(np.float32); I=np.stack([K]*len(W)).astype(np.float32)
    with torch.no_grad(): p=M.inference([f"{S}_{h}/im/{f}" for f in W],extrinsics=E,intrinsics=I,process_res=392)
    for k,f in enumerate(W): D.setdefault(f,[]).append((p.depth[k].astype(np.float32),p.conf[k].astype(np.float32)))
print("segundos",round(time.time()-t0)); d=np.stack([D[f][0][0] for f in F]); c=np.stack([D[f][0][1] for f in F]); dos=[np.median(np.abs(D[f][0][0]/D[f][1][0]-1)) for f in F if len(D[f])>1]; print("dos tandas de la misma foto discrepan",np.round(100*np.median(dos),1),"%")
np.savez_compressed(f"densa_{h}.npz",F=F,d=d,c=c,K=K*np.array([[d.shape[2]/cam.width],[d.shape[1]/cam.height],[1]]))
