# (1 ene 2027) SOLO VÍDEO, primer paso: por dónde iba la cámara, sacado solo de los fotogramas (sin láser, sin posiciones de Apple y sin decirle la lente). Las posiciones de Apple se usan al final, para poner la nota.
#   python banco/solo_video/posiciones.py <video_id> <fold> <carpeta>
import sys, os, glob, json, time, zipfile, subprocess
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(AQUI), os.path.dirname(os.path.dirname(AQUI))]
ts = lambda f: float(os.path.basename(f).rsplit(".", 1)[0].split("_")[1])


def nitidez(a):
    """cuánto cambia de un punto al de al lado: en una foto movida, poco"""
    a = np.asarray(a, float); return float((4 * a[1:-1, 1:-1] - a[:-2, 1:-1] - a[2:, 1:-1] - a[1:-1, :-2] - a[1:-1, 2:]).var())


def escoger(N, paso):
    """de cada «paso» fotogramas seguidos, el menos movido → cuáles"""
    return [i + int(np.argmax(N[i:i + paso])) for i in range(0, len(N), paso)]


def recorrido(f):
    """posiciones de Apple: instante, giro y traslado del mundo a la cámara → (instantes, centros)"""
    L = np.array([[float(x) for x in l.split()] for l in open(f) if l.strip()]); C = []
    for r in L:
        a = float(np.linalg.norm(r[1:4])); k = r[1:4] / max(a, 1e-12); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); R = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K; C.append(-R.T @ r[4:7])
    return L[:, 0], np.array(C)


def _semejanza(B, A):
    mb, ma = B.mean(0), A.mean(0); U, S, V = np.linalg.svd((A - ma).T @ (B - mb)); D = np.diag([1, 1, np.sign(np.linalg.det(U @ V))]); s = float(np.trace(np.diag(S) @ D) / max(((B - mb) ** 2).sum(), 1e-12)); return s, U @ D @ V, mb, ma


def encajar(B, A, ternas=400, todo=False):
    """lleva B sobre A (giro, tamaño y sitio) sin que manden los puntos locos: se prueban muchos grupos de cuatro, gana el de menor error mediano y se afina con los que cuadran → (error de cada uno en metros, escala)"""
    az = np.random.default_rng(0); err = lambda q: np.linalg.norm(q[0] * (B - q[2]) @ q[1].T + q[3] - A, axis=1); mejor = _semejanza(B, A)
    for _ in range(ternas):
        k = az.choice(len(B), 4, replace=False); q = _semejanza(B[k], A[k])
        if np.median(err(q)) < np.median(err(mejor)): mejor = q
    for _ in range(8):
        e = err(mejor); ok = e < max(0.05, 3 * np.median(e))
        if ok.sum() < 4: break
        q = _semejanza(B[ok], A[ok])
        if np.median(err(q)) > np.median(e) + 1e-9: break
        mejor = q
    return (err(mejor), mejor[0], mejor[1:]) if todo else (err(mejor), mejor[0])


def nota(R, T, C, total):
    """de cada trozo: fotos puestas y error; la casa vale lo que valga su trozo más grande"""
    r = []
    for m in R:
        I = [(float(i.name[:-4].split("_")[1]), np.array(i.projection_center())) for i in m.images.values() if i.has_pose]
        if len(I) < 5: continue
        t = np.array([a for a, _ in I]); B = np.array([b for _, b in I]); A = np.stack([np.interp(t, T, C[:, k]) for k in range(3)], 1); e, s = encajar(B, A); cam = list(m.cameras.values())[0]
        r.append(dict(fotos=len(I), parte=round(len(I) / total, 2), error_cm=round(100 * float(np.median(e)), 1), p90_cm=round(100 * float(np.percentile(e, 90)), 1), focal=round(float(cam.params[0]) / cam.width, 3), puntos=m.num_points3D()))
    return sorted(r, key=lambda q: -q["fotos"])


def rasgos(pc, nombre):
    e = pc.FeatureExtractionOptions(); e.use_gpu = False; m = pc.FeatureMatchingOptions(); m.use_gpu = False
    if nombre == "sift": e.sift.max_num_features = 4000; e.sift.peak_threshold = 0.003; e.sift.edge_threshold = 14
    elif nombre == "sift_dsp": e.sift.max_num_features = 3000; e.sift.peak_threshold = 0.003; e.sift.estimate_affine_shape = True; e.sift.domain_size_pooling = True
    else: e.type = getattr(pc.FeatureExtractorType, nombre.split("+")[0]); m.type = getattr(pc.FeatureMatcherType, nombre.split("+")[1])
    return e, m


def por_pasos(pc):
    o = pc.IncrementalPipelineOptions(); o.min_model_size = 15; o.mapper.abs_pose_min_num_inliers = 18; o.mapper.init_min_tri_angle = 8; o.ba_global_frames_ratio = 1.3; o.ba_global_points_ratio = 1.3; o.max_runtime_seconds = 5400; o.min_focal_length_ratio = 0.4; o.max_focal_length_ratio = 1.25; return o      # (2 ene) lo que va del gran angular al objetivo normal de un móvil: en un trozo corto en que solo se gira salía una lente el doble de larga


def probar(pc, D, nombre, T, C, n, sal):
    db = os.path.join(sal, nombre.replace("+", "_") + ".db"); t0 = time.time(); e, m = rasgos(pc, nombre)
    pc.extract_features(db, D, camera_mode=pc.CameraMode.SINGLE, extraction_options=e, device=pc.Device.cpu); t1 = time.time()
    p = pc.SequentialPairingOptions(); p.overlap = 12; p.quadratic_overlap = True; pc.match_sequential(db, matching_options=m, pairing_options=p, device=pc.Device.cpu); t2 = time.time(); print(f"{nombre}: {n} fotos, rasgos {t1 - t0:.0f} s, parejas {t2 - t1:.0f} s", flush=True)
    for modo in ("pasos", "global"):
        t3 = time.time(); d = os.path.join(sal, f"{nombre}_{modo}".replace("+", "_")); os.makedirs(d, exist_ok=True)
        try:
            if modo == "global": R = pc.global_mapping(db, D, d)
            else: R = pc.incremental_mapping(db, D, d, options=por_pasos(pc))
            q = nota(list(R.values()), T, C, n); print("RESULTADO", nombre, modo, f"{(time.time() - t3) / 60:.1f} min", f"{len(q)} trozos", json.dumps(q[:4]), flush=True); yield nombre, modo, q
        except Exception as x: print("RESULTADO", nombre, modo, "con error", type(x).__name__, x, flush=True)


def main(vid, fold, sal, paso=3):
    from PIL import Image
    from nube import bajar, URL
    H = os.path.join(sal, "arkit", vid); D = os.path.join(sal, "im"); os.makedirs(D, exist_ok=True); bajar(f"{URL}/{fold}/{vid}/lowres_wide.traj", os.path.join(H, "lowres_wide.traj")); z = os.path.join(H, "vga_wide.zip"); bajar(f"{URL}/{fold}/{vid}/vga_wide.zip", z); zipfile.ZipFile(z).extractall(H); os.remove(z)
    T, C = recorrido(os.path.join(H, "lowres_wide.traj")); F = [f for f in sorted(glob.glob(H + "/vga_wide/*.png"), key=ts) if T[0] <= ts(f) <= T[-1]]; N = [nitidez(Image.open(f).convert("L").resize((320, 240))) for f in F]; I = escoger(N, paso)
    for i in I: Image.open(F[i]).convert("RGB").save(os.path.join(D, f"f{i:05d}_{ts(F[i]):.3f}.jpg"), quality=95)
    print(f"{vid}: {len(F)} fotogramas, {len(I)} elegidos, recorrido de {np.linalg.norm(np.diff(C[::5], axis=0), axis=1).sum():.0f} m", flush=True)
    for nombre in ("sift", "ALIKED_N16ROT+ALIKED_LIGHTGLUE", "sift_dsp"):      # cada uno en su proceso: uno se cerró de golpe y se llevaba a los demás
        r = subprocess.run([sys.executable, "-u", os.path.abspath(__file__), "uno", nombre, D, os.path.join(H, "lowres_wide.traj"), sal]).returncode
        if r: print("RESULTADO", nombre, "se cerró:", r, flush=True)


def uno(nombre, D, traj, sal):
    import pycolmap as pc
    T, C = recorrido(traj)
    for _ in probar(pc, D, nombre, T, C, len(os.listdir(D)), sal): pass


if __name__ == "__main__": uno(*sys.argv[2:6]) if sys.argv[1] == "uno" else main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 3)
