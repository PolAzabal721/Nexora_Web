import sys,os,glob,time,shutil,numpy as np; sys.path[:0]=["dep"]
import pycolmap as pc
from PIL import Image
h=sys.argv[1]; paso=int(sys.argv[2]); D=f"sfv_{h}"; shutil.rmtree(D,ignore_errors=True); os.makedirs(D+"/im"); H=f"../arkit/{h}"
ts=lambda f: float(os.path.basename(f).rsplit(".",1)[0].split("_")[1]); tr=np.array([float(l.split()[0]) for l in open(H+"/lowres_wide.traj")]); A=[f for f in sorted(glob.glob(H+"/vga_wide/*.png"),key=ts) if tr[0]<=ts(f)<=tr[-1]]; S=set(np.linspace(0,len(A)-1,180).round().astype(int).tolist()); k180={int(i):k for k,i in enumerate(np.linspace(0,len(A)-1,180).round().astype(int))}
a=Image.open(f"../trabajos/arkit-{h}/fotos/v00/v00_0000.jpg"); b=Image.open(A[0]); g=None
if a.size!=b.size: g=min((Image.ROTATE_90,Image.ROTATE_270),key=lambda r:np.abs(np.asarray(a.convert("L"),float)-np.asarray(b.transpose(r).convert("L"),float)).mean())
elif np.abs(np.asarray(a.convert("L"),float)-np.asarray(b.convert("L"),float)).mean()>np.abs(np.asarray(a.convert("L"),float)-np.asarray(b.transpose(Image.ROTATE_180).convert("L"),float)).mean(): g=Image.ROTATE_180
I=sorted(S|set(range(0,len(A),paso)))
for i in I: im=Image.open(A[i]).convert("RGB"); (im if g is None else im.transpose(g)).save(f"{D}/im/f{i:05d}"+(f"_v00_{k180[i]:04d}" if i in k180 else "")+".jpg",quality=93)
print("fotos",len(I),flush=True); t=time.time(); db=D+"/db.db"; eo=pc.FeatureExtractionOptions(); eo.num_threads=2; eo.use_gpu=False; eo.sift.max_num_features=4000; eo.sift.peak_threshold=0.003; eo.sift.edge_threshold=14
pc.extract_features(db,D+"/im",camera_mode=pc.CameraMode.SINGLE,extraction_options=eo,device=pc.Device.cpu); print("puntos",round(time.time()-t),flush=True)
p=pc.SequentialPairingOptions(); p.overlap=12; p.quadratic_overlap=True; mo=pc.FeatureMatchingOptions(); mo.num_threads=2; mo.use_gpu=False
pc.match_sequential(db,matching_options=mo,pairing_options=p,device=pc.Device.cpu); print("parejas",round(time.time()-t),flush=True)
o=pc.IncrementalPipelineOptions(); o.num_threads=2; o.min_model_size=15; o.mapper.abs_pose_min_num_inliers=18; o.mapper.init_min_tri_angle=8; o.ba_global_frames_ratio=1.3; o.ba_global_points_ratio=1.3
R=pc.incremental_mapping(db,D+"/im",D,options=o); print("modelos",{k:(r.num_reg_images(),r.num_points3D()) for k,r in R.items()},"de",len(I),round(time.time()-t),"s"); os.remove(db)
