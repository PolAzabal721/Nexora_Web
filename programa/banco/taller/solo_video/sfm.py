import sys,os,glob,time,shutil; sys.path[:0]=["dep"]
import pycolmap as pc, numpy as np
h=sys.argv[1]; paso=int(sys.argv[2]); D=f"sfm_{h}"; shutil.rmtree(D,ignore_errors=True); os.makedirs(D+"/im"); F=sorted(glob.glob(f"../trabajos/arkit-{h}/fotos/v00/*.jpg"))[::paso]
for f in F: os.symlink(os.path.abspath(f),f"{D}/im/{os.path.basename(f)}")
t=time.time(); db=D+"/db.db"; eo=pc.FeatureExtractionOptions(); eo.num_threads=2; eo.use_gpu=False; eo.sift.max_num_features=8000; eo.sift.peak_threshold=0.0025; eo.sift.edge_threshold=16
pc.extract_features(db,D+"/im",camera_mode=pc.CameraMode.SINGLE,extraction_options=eo,device=pc.Device.cpu); print("puntos",round(time.time()-t),flush=True)
p=pc.SequentialPairingOptions(); p.overlap=20; p.quadratic_overlap=True
mo=pc.FeatureMatchingOptions(); mo.num_threads=2; mo.use_gpu=False
pc.match_sequential(db,matching_options=mo,pairing_options=p,device=pc.Device.cpu); print("parejas",round(time.time()-t),flush=True)
o=pc.IncrementalPipelineOptions(); o.num_threads=2; o.min_model_size=10; o.mapper.init_min_num_inliers=40; o.mapper.abs_pose_min_num_inliers=15; o.mapper.abs_pose_min_inlier_ratio=.15; o.mapper.init_min_tri_angle=6
R=pc.incremental_mapping(db,D+"/im",D,options=o); print("modelos",{k:(r.num_reg_images(),r.num_points3D()) for k,r in R.items()},"de",len(F),round(time.time()-t),"s")
