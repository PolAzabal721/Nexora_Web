"""(2 ene 2027) SOLO VÍDEO: de los fotogramas a una carpeta igual que la de Apple, pero con el recorrido y las distancias sacados del propio vídeo. Así el resto del programa no se entera.
Lo de Apple solo se usa para girar y llevar la casa a sus mismos ejes (el programa vuelve a buscar por su cuenta la vertical, las paredes y el tamaño) y para decir cuánto se falla.
  preparar(H, sal) → carpeta"""
import sys, os, glob, json, time, types, shutil
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, os.path.dirname(AQUI), os.path.dirname(os.path.dirname(AQUI))]
import posiciones as P
MODELO = "depth-anything/DA3-BASE"; AN, AL = 256, 192
V, PASO = 16, 12                                                              # fotos que mira a la vez, y cada cuántas avanza


def a_eje(R):
    """giro → eje por ángulo, como lo escribe Apple"""
    c = np.clip((np.trace(R) - 1) / 2, -1, 1); a = float(np.arccos(c)); e = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if a < 1e-7: return np.zeros(3)
    if np.pi - a < 1e-4: w, U = np.linalg.eigh((R + R.T) / 2); return U[:, -1] * a
    return e / (2 * np.sin(a)) * a


def ajustar(D, u, v, z):
    """lleva las distancias de una foto a las de los puntos que ya midió el recorrido. u, v de 0 a 1. Una corrección suave (un tanto por uno que cambia poco a poco a lo ancho y a lo alto), sin que manden los puntos locos → (D, error antes, después, con cuántos)"""
    h, w = D.shape; d = D[np.clip((v * h).astype(int), 0, h - 1), np.clip((u * w).astype(int), 0, w - 1)]; ok = (d > 0) & (z > 0)
    if ok.sum() < 12: return D, None, None, int(ok.sum())
    u, v, y = u[ok], v[ok], np.log(z[ok] / d[ok]); m = np.median(y); antes = float(np.median(np.abs(y))); n = len(y); G = np.stack([np.ones(n), u - .5, v - .5], 1); q = np.abs(y - m) < max(.04, 3 * np.median(np.abs(y - m))); c = np.array([m, 0, 0])
    if q.sum() >= 40:
        for _ in range(5):
            A = G[q]; c = np.linalg.solve(A.T @ A + np.diag([1e-6, 4, 4]), A.T @ (y[q] - m)) + [m, 0, 0]; e = np.abs(y - G @ c); q = e < max(.03, 3 * np.median(e))
    vv, uu = np.mgrid[0:h, 0:w]; F = np.exp(c[0] + c[1] * ((uu + .5) / w - .5) + c[2] * ((vv + .5) / h - .5)); return D * F.astype(D.dtype), antes, float(np.median(np.abs(y - G @ c))), n


def bordes(D, k=0.06):
    """en el canto de un mueble el modelo pone puntos a medio camino entre el mueble y la pared: fuera"""
    L = np.log(np.maximum(D, 1e-3)); g = np.zeros_like(L); a = np.abs(np.diff(L, axis=0)); b = np.abs(np.diff(L, axis=1)); g[:-1] = np.maximum(g[:-1], a); g[1:] = np.maximum(g[1:], a); g[:, :-1] = np.maximum(g[:, :-1], b); g[:, 1:] = np.maximum(g[:, 1:], b); return g > k


def recorrido_del_video(F, D, sal, fijos):
    """→ (modelo con más fotos, qué fotogramas se miraron)"""
    import pycolmap as pc
    N = [P.nitidez(Image.open(f).convert("L").resize((320, 240))) for f in F]; I = sorted(set(P.escoger(N, 3)) | set(fijos)); os.makedirs(D, exist_ok=True)
    for i in I: Image.open(F[i]).convert("RGB").save(os.path.join(D, f"f{i:05d}_{P.ts(F[i]):.3f}.jpg"), quality=95)
    e, m = P.rasgos(pc, "sift"); db = os.path.join(sal, "puntos.db"); pc.extract_features(db, D, camera_mode=pc.CameraMode.SINGLE, extraction_options=e, device=pc.Device.cpu); p = pc.SequentialPairingOptions(); p.overlap = 12; p.quadratic_overlap = True; pc.match_sequential(db, matching_options=m, pairing_options=p, device=pc.Device.cpu)
    d = os.path.join(sal, "modelo"); os.makedirs(d, exist_ok=True); R = pc.incremental_mapping(db, D, d, options=P.por_pasos(pc)); M = sorted(R.values(), key=lambda r: -r.num_reg_images()); print("SOLO VIDEO trozos", [r.num_reg_images() for r in M], "de", len(I), flush=True); return M[0], I


def el_modelo():
    for x in ("open3d", "gsplat", "moviepy", "moviepy.editor", "xformers", "pillow_heif"):      # solo hacen falta para exportar vídeos y mallas
        try: __import__(x)
        except Exception: sys.modules[x] = types.ModuleType(x)
    from depth_anything_3.api import DepthAnything3
    return DepthAnything3.from_pretrained(MODELO).eval()


def probar_modelo():
    """tres fotos inventadas con su sitio: que arranque y devuelva distancias del tamaño que toca, antes de gastar una hora"""
    import tempfile
    d = tempfile.mkdtemp(); r = np.random.default_rng(0); F = []; E = []
    for k in range(3): F.append(os.path.join(d, f"{k}.jpg")); Image.fromarray(r.integers(0, 255, (480, 640, 3), np.uint8)).save(F[-1]); e = np.eye(4); e[:3, 3] = [.1 * k, .02 * k * k, 0]; E.append(e)
    Z = profundidad(F, E, np.array([[530, 0, 320], [0, 530, 240], [0, 0, 1.]])); print("modelo de distancias:", [z.shape for z, _ in Z], [round(float(np.median(z)), 3) for z, _ in Z], flush=True); assert len(Z) == 3 and np.isfinite(Z[0][0]).all()


def profundidad(rutas, E, K):
    """distancias de cada foto con el modelo, sabiendo dónde estaba cada una (por grupos que se pisan; en las repetidas, la media) → lista de (D, seguridad)"""
    import torch
    M = el_modelo(); S = [[] for _ in rutas]; n = len(rutas); t0 = time.time(); A = sorted({min(a, max(0, n - V)) for a in range(0, max(1, n - V + PASO), PASO)})
    for a in A:
        J = list(range(a, min(n, a + V)))
        with torch.no_grad(): p = M.inference([rutas[i] for i in J], extrinsics=np.stack([E[i] for i in J]).astype(np.float32), intrinsics=np.stack([K] * len(J)).astype(np.float32), process_res=504)
        for k, i in enumerate(J): S[i].append((np.asarray(p.depth[k], np.float32), np.asarray(p.conf[k], np.float32)))
    print(f"SOLO VIDEO distancias de {n} fotos en {(time.time() - t0) / 60:.1f} min", flush=True); return [(np.exp(np.mean([np.log(np.maximum(d, 1e-4)) for d, _ in s], 0)), np.mean([c for _, c in s], 0)) for s in S]


def preparar(H, sal, max_fotos=180):
    os.makedirs(sal, exist_ok=True); T, C = P.recorrido(os.path.join(H, "lowres_wide.traj")); F = [f for f in sorted(glob.glob(H + "/vga_wide/*.png"), key=P.ts) if T[0] <= P.ts(f) <= T[-1]]
    fijos = list(range(len(F))) if len(F) <= max_fotos else np.linspace(0, len(F) - 1, max_fotos).round().astype(int).tolist()      # las mismas que coge desde_arkit
    D = os.path.join(sal, "im"); R, _ = recorrido_del_video(F, D, sal, fijos); cam = list(R.cameras.values())[0]; f0 = float(cam.params[0]); k0 = float(cam.params[3]) if len(cam.params) > 3 else 0.0
    X = {int(i.name[1:6]): i for i in R.images.values() if i.has_pose}; I = sorted(X); B = np.array([X[i].projection_center() for i in I]); t = np.array([P.ts(F[i]) for i in I]); A = np.stack([np.interp(t, T, C[:, k]) for k in range(3)], 1); err, s, (Q, mb, ma) = P.encajar(B, A, todo=True)
    inf = dict(fotos=len(I), posicion_cm=round(100 * float(np.median(err)), 1), p90_cm=round(100 * float(np.percentile(err, 90)), 1), focal=round(f0 / cam.width, 3), curva=round(k0, 4), fijas=sum(i in X for i in fijos)); print("SOLO VIDEO", json.dumps(inf), flush=True)
    a_mundo = lambda Y: s * (Y - mb) @ Q.T + ma; Rw = {}; tw = {}
    for i in I: M = np.array(X[i].cam_from_world().matrix()); Rw[i] = M[:3, :3] @ Q.T; tw[i] = -Rw[i] @ a_mundo(np.array([X[i].projection_center()]))[0]      # mundo de Apple → cámara, con el giro y el tamaño puestos
    # el modelo ve mejor las fotos derechas: se giran como haría el móvil
    G = {0: np.eye(3), 90: np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1.]]), 180: np.diag([-1, -1, 1.]), 270: np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.]])}; W = [i for i in fijos if i in X]; vo = [min(G, key=lambda g: (G[g] @ (Rw[i] @ [0, 0, 1.]))[1]) for i in W]; gi = max(set(vo), key=vo.count); k90 = gi // 90
    w0, h0 = cam.width, cam.height; cx, cy = float(cam.params[1]), float(cam.params[2]); K = {0: (f0, cx, cy), 90: (f0, cy, w0 - cx), 180: (f0, w0 - cx, h0 - cy), 270: (f0, h0 - cy, cx)}[gi]; K = np.array([[K[0], 0, K[1]], [0, K[0], K[2]], [0, 0, 1.]]); Dg = os.path.join(sal, "derechas"); os.makedirs(Dg, exist_ok=True); ru = []; E = []
    for i in W: f = os.path.join(Dg, f"{i:05d}.jpg"); Image.fromarray(np.ascontiguousarray(np.rot90(np.asarray(Image.open(F[i]).convert("RGB")), k90))).save(f, quality=95); ru.append(f); E.append(np.vstack([np.c_[G[gi] @ Rw[i], G[gi] @ tw[i]], [0, 0, 0, 1]]))
    Z = profundidad(ru, E, K); S = os.path.join(sal, "como_apple"); shutil.rmtree(S, ignore_errors=True)
    for z in ("vga_wide", "vga_wide_intrinsics", "lowres_depth", "lowres_wide_intrinsics"): os.makedirs(os.path.join(S, z))
    laser = {round(P.ts(f), 3): f for f in glob.glob(H + "/lowres_depth/*.png")}; tl = np.array(sorted(laser)); e0 = []; e1 = []; el = []; li = []; corte = np.percentile(np.concatenate([c[::4, ::4].ravel() for _, c in Z]), 12)
    for i, (d, c) in zip(W, Z):
        d = np.rot90(d, -k90); c = np.rot90(c, -k90); im = X[i]; pt = [(q.xy, q.point3D_id) for q in im.points2D if q.has_point3D()]
        if pt: uv = np.array([a for a, _ in pt]); Y = a_mundo(np.array([R.points3D[b].xyz for _, b in pt])); z = Y @ Rw[i][2] + tw[i][2]; d, a, b, n = ajustar(d.copy(), uv[:, 0] / w0, uv[:, 1] / h0, z); a is not None and (e0.append(a), e1.append(b))
        m = bordes(d) | (c < corte); d = np.where(m, 0, d); d = np.asarray(Image.fromarray(d.astype(np.float32)).resize((AN, AL) if w0 >= h0 else (AL, AN), Image.NEAREST)); b_ = os.path.basename(F[i]); base = b_.rsplit(".", 1)[0]
        Image.fromarray(np.clip(d * 1000, 0, 65535).astype(np.uint16)).save(os.path.join(S, "lowres_depth", b_)); shutil.copy(F[i], os.path.join(S, "vga_wide", b_))
        for z_, w, h in (("vga_wide_intrinsics", w0, h0), ("lowres_wide_intrinsics", d.shape[1], d.shape[0])): open(os.path.join(S, z_, base + ".pincam"), "w").write(f"{w} {h} {f0 * w / w0} {f0 * h / h0} {cx * w / w0} {cy * h / h0}")
        li.append(" ".join(repr(float(x)) for x in (P.ts(F[i]), *a_eje(Rw[i]), *tw[i])))
        if len(tl):
            j = tl[int(np.argmin(np.abs(tl - P.ts(F[i]))))]
            if abs(j - P.ts(F[i])) < .03:
                L = np.asarray(Image.open(laser[j])).astype(float) / 1000
                if L.shape == d.shape: q = (L > .2) & (L < 6) & (d > 0); q.sum() > 500 and el.append([float(np.median(np.abs(d[q] / L[q] - 1))), float(np.median(np.abs(d[q] - L[q]))), float((np.abs(d[q] - L[q]) < .1).mean()), float(np.median(d[q] / L[q]))])
    open(os.path.join(S, "lowres_wide.traj"), "w").write("\n".join(li) + "\n")
    if e0: inf.update(contra_puntos=[round(100 * float(np.median(e0)), 1), round(100 * float(np.median(e1)), 1)])
    if el: q = np.median(np.array(el), 0); inf.update(laser_pct=round(100 * q[0], 1), laser_cm=round(100 * q[1], 1), a_menos_de_10cm=round(float(q[2]), 2), sesgo=round(float(q[3]), 3))
    print("RESULTADO SOLO VIDEO", json.dumps(inf), flush=True); json.dump(inf, open(os.path.join(sal, "solo_video.json"), "w")); return S
