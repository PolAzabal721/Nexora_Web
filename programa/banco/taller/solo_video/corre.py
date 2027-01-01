import sys,os,time,json,glob,types; sys.path[:0]=["src","dep"]
for m in("open3d","gsplat","pycolmap","moviepy","moviepy.editor","xformers","pillow_heif","evo"): 
    try: __import__(m)
    except Exception: sys.modules[m]=types.ModuleType(m)
import numpy as np,torch; torch.jit.script=getattr(torch.jit,"script",lambda f,*a,**k:f); torch.set_num_threads(2)
from depth_anything_3.api import DepthAnything3
h,N=sys.argv[1],int(sys.argv[2]); F=sorted(glob.glob(f"../trabajos/arkit-{h}/fotos/v00/*.jpg")); F=[F[int(i)] for i in np.linspace(0,len(F)-1,N)]
m=DepthAnything3.from_pretrained("depth-anything/DA3-BASE").eval(); t=time.time()
with torch.no_grad(): p=m.inference(F,process_res=int(sys.argv[3]) if len(sys.argv)>3 else 392)
print("segundos",round(time.time()-t)); print({k:getattr(p,k).shape for k in("depth","conf","extrinsics","intrinsics") if getattr(p,k,None) is not None})
np.savez_compressed(f"{h}_{N}.npz",depth=p.depth,conf=p.conf,E=p.extrinsics,K=p.intrinsics,F=F)
