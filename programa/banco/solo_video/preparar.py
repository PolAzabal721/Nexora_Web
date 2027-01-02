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


def en_limpio(m):
    """un trozo del recorrido → {fotograma: giro y sitio (mundo → cámara), puntos en la foto y a qué distancia están}"""
    o = {}
    for i in m.images.values():
        if not i.has_pose: continue
        M = np.array(i.cam_from_world().matrix()); p = [(q.xy, q.point3D_id) for q in i.points2D if q.has_point3D()]; uv = np.array([x for x, _ in p]).reshape(-1, 2); Y = np.array([m.points3D[k].xyz for _, k in p]).reshape(-1, 3); o[int(i.name[1:6])] = dict(R=M[:3, :3], t=M[:3, 3], uv=uv, z=Y @ M[2, :3] + M[2, 3])
    return o


def saltos(X, lejos=4.0):
    """X: un trozo en limpio → los fotogramas que han salido disparados. Entre dos fotogramas seguidos una cámara de mano no se mueve ni media vez la distancia a la que están las cosas: donde pasa eso, se corta, y se queda el pedazo más grande y los que caen cerca de él (al rehacer el recorrido de 42444474, uno de cada diez cayó a 25 m)"""
    I = sorted(X)
    if len(I) < 8: return []
    C = {i: -X[i]["R"].T @ X[i]["t"] for i in I}; z = {i: float(np.median(X[i]["z"])) for i in I if len(X[i]["z"])}; f = float(np.median(list(z.values()) or [1.0])); G = [[I[0]]]
    for a, b in zip(I, I[1:]):
        if b - a <= 12 and np.linalg.norm(C[b] - C[a]) > (0.35 + 0.05 * (b - a)) * f: G.append([])
        G[-1].append(b)
    if len(G) == 1: return []
    G.sort(key=len, reverse=True); K = np.array([C[i] for i in G[0]]); fuera = []
    for g in G[1:]:
        d = np.median([np.linalg.norm(K - C[i], axis=1).min() for i in g]); k = float(np.median([z[i] for i in g if i in z] or [f])) / f
        if d > lejos * f or not 0.25 < k < 4: fuera += g
    return fuera


def mover(T, X):
    """lleva un trozo a los ejes de otro. T = (escala, giro, sitio): punto nuevo = escala · giro · punto + sitio"""
    s, Q, t = T; o = {}
    for i, x in X.items(): R = x["R"] @ Q.T; o[i] = dict(x, R=R, t=s * x["t"] - R @ t, z=x["z"] * s)
    return o


def _medio(L):
    U, _, V = np.linalg.svd(sum(L)); return U @ np.diag([1, 1, np.sign(np.linalg.det(U @ V))]) @ V


def al_trozo(X, J, E, Z, tam):
    """cómo se pasa de los ejes del modelo de distancias a los del trozo, con las fotos que están en los dos. El tamaño sale de las distancias y no de cuánto se movió la cámara, que entre pocas fotos es casi nada → (escala, giro, sitio), cuánto discrepan entre ellas"""
    w, h = tam; S = []
    for j, i in J:
        x = X[i]; d = Z[j]; H, W = d.shape
        if len(x["z"]) < 10: continue
        q = d[np.clip((x["uv"][:, 1] / h * H).astype(int), 0, H - 1), np.clip((x["uv"][:, 0] / w * W).astype(int), 0, W - 1)]; ok = (q > 0) & (x["z"] > 0)
        if ok.sum() >= 10: S.append(float(np.median(np.log(x["z"][ok] / q[ok]))))
    if len(S) < 2: return None
    s = float(np.exp(np.median(S))); Q = _medio([X[i]["R"].T @ E[j][:3, :3] for j, i in J]); D = np.array([-X[i]["R"].T @ X[i]["t"] + s * Q @ (E[j][:3, :3].T @ E[j][:3, 3]) for j, i in J]); t = np.median(D, 0); fondo = float(np.median([np.median(X[i]["z"]) for _, i in J if len(X[i]["z"])]))
    return (s, Q, t), float(np.median(np.linalg.norm(D - t, axis=1))) / max(fondo, 1e-6) + float(np.std(S))


def creible(T, A, B):
    """un trozo pegado a kilómetros (40958748) no es la misma casa: llevado a los ejes del otro, ni las cámaras ni lo que ven pueden caer a más de treinta veces la distancia a la que ese otro ve las cosas"""
    s, Q, t = T; C = lambda X: np.array([-x["R"].T @ x["t"] for x in X.values()]); f = lambda X: float(np.median([np.median(x["z"]) for x in X.values() if len(x["z"])] or [1.0])); a, b = C(A), s * C(B) @ Q.T + t; fa = max(f(A), 1e-9); return 1 / 6 < s * f(B) / fa < 6 and float(np.linalg.norm(np.median(b, 0) - np.median(a, 0))) < 30 * fa


def coser(M, tam, mirar, lado=7, hueco=45, seguros=None):
    """(2 ene) la casa salía partida donde el vídeo pasa por una pared lisa o va movido. En cada corte, el modelo mira las últimas fotos de un trozo y las primeras del siguiente y dice cómo encajan. Si dos trozos se tocan varias veces, manda el corte que más se parece a los demás.
    mirar(fotogramas) → (giro y sitio de cada uno, distancias de cada uno, derechas o no: como las fotos sin girar) → (un solo trozo, cuántos se han unido)"""
    if len(M) < 2: return M[0], 1
    de = {}
    for k in range(len(M) - 1, -1, -1): de.update({i: k for i in M[k]})
    I = sorted(de); L = {}
    for n in range(1, len(I)):
        a, b = de[I[n - 1]], de[I[n]]
        if a == b or I[n] - I[n - 1] > hueco: continue
        A = [i for i in I[max(0, n - 3 * lado):n] if de[i] == a][-lado:]; B = [i for i in I[n:n + 3 * lado] if de[i] == b][:lado]
        if len(A) < 3 or len(B) < 3: continue
        J = A + B; E, Z = mirar(J); p = al_trozo(M[a], [(k, i) for k, i in enumerate(J) if i in M[a]], E, Z, tam); q = al_trozo(M[b], [(k, i) for k, i in enumerate(J) if i in M[b]], E, Z, tam)
        if p is None or q is None: continue
        (sa, Qa, ta), ea = p; (sb, Qb, tb), eb = q; s = sa / sb; Q = Qa @ Qb.T; T = (s, Q, ta - s * Q @ tb); e = ea + eb
        if a > b: T = (1 / s, Q.T, -Q.T @ T[2] / s); a, b = b, a
        L.setdefault((a, b), []).append((e, T)); print(f"SOLO VIDEO corte en {I[n - 1]}-{I[n]}: trozos {a} y {b}, discrepan {e:.3f}", flush=True)
    def lejos(x, y): return float(np.linalg.norm(x[1] - y[1])) + abs(np.log(x[0] / y[0])) + float(np.linalg.norm(x[2] - y[2])) / (1 + float(np.linalg.norm(x[2])))
    U = {}
    for k, v in L.items():
        r = [e + (float(np.median([lejos(T, T2) for m, (_, T2) in enumerate(v) if m != n])) if len(v) > 1 else 0.2 + 5 * e) for n, (e, T) in enumerate(v)]; n = int(np.argmin(r)); U[k] = (r[n], v[n][1])
    for k, v in (seguros or {}).items(): U[k] = v                             # los puntos en común mandan sobre lo que diga el modelo
    X = dict(M[0]); puestos = {0: (1.0, np.eye(3), np.zeros(3))}
    while True:
        c = [(e, k, T) for k, (e, T) in U.items() if (k[0] in puestos) != (k[1] in puestos) and e < 0.3 and creible(T, M[k[0]], M[k[1]])]
        if not c: break
        e, (a, b), (s, Q, t) = min(c, key=lambda q: q[0])
        if a in puestos: nuevo, base = b, puestos[a]
        else: nuevo, base = a, puestos[b]; s, Q, t = 1 / s, Q.T, -Q.T @ t / s
        T = (base[0] * s, base[1] @ Q, base[0] * base[1] @ t + base[2]); puestos[nuevo] = T; [X.setdefault(i, x) for i, x in mover(T, M[nuevo]).items()]; print(f"SOLO VIDEO trozo {nuevo} ({len(M[nuevo])} fotos) unido, duda {e:.3f}", flush=True)
    return X, len(puestos)


def cortes(trozos, n, margen=18, hueco=9, tope=700):
    """trozos: los fotogramas de cada uno; n: cuántos tiene el vídeo → los que hay que mirar enteros: donde se pasa de un trozo a otro o faltan unos cuantos, y un poco a cada lado. Si son demasiados, primero los cortes más cortos, que son los que se pueden salvar"""
    de = {}
    for k in range(len(trozos) - 1, -1, -1): de.update({i: k for i in trozos[k]})
    I = sorted(de); T = [(b - a, a, b) for a, b in zip(I, I[1:]) if de[a] != de[b] or b - a > hueco]; S = set()
    if I and I[0] > hueco: T.append((I[0], 0, I[0]))
    if I and n - 1 - I[-1] > hueco: T.append((n - 1 - I[-1], I[-1], n - 1))
    for _, a, b in sorted(T):
        q = set(range(max(0, a - margen), min(n, b + margen + 1)))
        if len(S | q) > tope: continue
        S |= q
    return sorted(S)


def recorrido_del_video(F, D, sal, fijos, grandes_url=None):
    """→ (los trozos, del más grande al más pequeño; la cámara; qué fotogramas se miraron)"""
    import pycolmap as pc
    N = [P.nitidez(Image.open(f).convert("L").resize((320, 240))) for f in F]; I = sorted(set(P.escoger(N, 3)) | set(fijos)); os.makedirs(D, exist_ok=True)
    nom = lambda i: os.path.join(D, f"f{i:05d}_{P.ts(F[i]):.3f}.jpg"); hay = 0
    if grandes_url:
        try: import grandes; t0 = time.time(); hay = grandes.bajar(grandes_url, {P.ts(F[i]): nom(i) for i in I}); print(f"SOLO VIDEO fotos grandes: {hay} de {len(I)} en {time.time() - t0:.0f} s", flush=True)
        except Exception as x: print("SOLO VIDEO sin fotos grandes:", type(x).__name__, x, flush=True)
    if hay < 0.9 * len(I): [os.remove(f) for f in glob.glob(D + "/*.jpg")]; [Image.open(F[i]).convert("RGB").save(nom(i), quality=95) for i in I]
    import unir
    bien = lambda M: [x for x in M if x.num_reg_images() >= 12 or x is M[0]]
    def montar(nombre, fino, cuantos):
        e, m = P.rasgos(pc, "sift"); e.sift.max_num_features = cuantos; e.sift.peak_threshold = fino; db = os.path.join(sal, nombre + ".db"); pc.extract_features(db, D, camera_mode=pc.CameraMode.SINGLE, extraction_options=e, device=pc.Device.cpu); p = pc.SequentialPairingOptions(); p.overlap = 12; p.quadratic_overlap = True; pc.match_sequential(db, matching_options=m, pairing_options=p, device=pc.Device.cpu)
        d = os.path.join(sal, nombre); os.makedirs(d, exist_ok=True); R = pc.incremental_mapping(db, D, d, options=P.por_pasos(pc)); M = sorted(R.values(), key=lambda r: -r.num_reg_images()); print("SOLO VIDEO trozos", [r.num_reg_images() for r in M], "de", len(glob.glob(D + "/*.jpg")), flush=True); return db, m, M
    db, m, M = montar("modelo", 0.003, 8000 if hay >= 0.9 * len(I) else 4000); num = lambda r: [int(x.name[1:6]) for x in r.images.values() if x.has_pose]
    if len(bien(M)) > 1:                                                      # (2 ene) se parte donde la cámara gira deprisa o pasa por una pared lisa: en los cortes, todos los fotogramas, y puntos más flojos
        mas = cortes([num(r) for r in M], len(F)); mas = [i for i in mas if i not in set(I)]; cubre = lambda M: sum(len([1 for i in num(r) if i in set(fijos)]) ** 2 for r in M)
        if mas:
            for i in mas: Image.open(F[i]).convert("RGB").save(nom(i), quality=95)
            a = time.time(); db2, m2, M2 = montar("modelo_b", 0.002, 5000); mejor = (cubre(M2), sum(map(len, map(num, M2)))) > (cubre(M), sum(map(len, map(num, M)))); print(f"SOLO VIDEO con {len(mas)} fotogramas más en los cortes ({(time.time() - a) / 60:.0f} min): {'mejor' if mejor else 'no mejora'}", flush=True)
            if mejor: db, m, M = db2, m2, M2; I = sorted(set(I) | set(mas))
            else: [os.remove(nom(i)) for i in mas]
    M = bien(M); S, si, no = unir.por_puntos(pc, db, M, sal, m); M2 = bien(unir.de_una_vez(pc, db, D, sal, M, si, no, P.por_pasos(pc)))
    if M2 is not M and M2[0] is not M[0]:
        a, b = (sum(len(saltos(en_limpio(x))) for x in q) for q in (M, M2))
        if b > a + 0.02 * sum(x.num_reg_images() for x in M2): print(f"SOLO VIDEO de una vez salen disparadas {b} fotos (antes {a}): se queda como estaba", flush=True); M2 = M
    if M2 is not M and M2[0] is not M[0]: M = M2; S = unir.por_puntos(pc, db, M, sal, m, buscar=True)[0] if len(M) > 1 else {}
    L = []
    for x in M:
        x = en_limpio(x); q = saltos(x)
        if q: print(f"SOLO VIDEO fuera {len(q)} fotos disparadas de {len(x)}", flush=True)
        L.append({i: v for i, v in x.items() if i not in set(q)})
    return L, list(M[0].cameras.values())[0], I, S


def el_modelo():
    for x in ("open3d", "gsplat", "moviepy", "moviepy.editor", "xformers", "pillow_heif"):      # solo hacen falta para exportar vídeos y mallas
        try: __import__(x)
        except Exception: sys.modules[x] = types.ModuleType(x)
    import torch
    if not hasattr(torch.jit, "script"): torch.jit.script = lambda f, *a, **k: f      # el torch nuevo ya no lo trae, y solo era para ir más rápido
    from depth_anything_3.api import DepthAnything3
    return DepthAnything3.from_pretrained(MODELO).eval()


def probar_modelo():
    """tres fotos inventadas con su sitio: que arranque y devuelva distancias del tamaño que toca, antes de gastar una hora"""
    import tempfile
    d = tempfile.mkdtemp(); r = np.random.default_rng(0); F = []; E = []
    for k in range(3): F.append(os.path.join(d, f"{k}.jpg")); Image.fromarray(r.integers(0, 255, (480, 640, 3), np.uint8)).save(F[-1]); e = np.eye(4); e[:3, 3] = [.1 * k, .02 * k * k, 0]; E.append(e)
    Z = profundidad(F, E, np.array([[530, 0, 320], [0, 530, 240], [0, 0, 1.]])); print("modelo de distancias:", [z.shape for z, _ in Z], [round(float(np.median(z)), 3) for z, _ in Z], flush=True); assert len(Z) == 3 and np.isfinite(Z[0][0]).all()


def profundidad(rutas, E, K, M=None):
    """distancias de cada foto con el modelo, sabiendo dónde estaba cada una (por grupos que se pisan; en las repetidas, la media) → lista de (D, seguridad)"""
    import torch
    M = M or el_modelo(); S = [[] for _ in rutas]; n = len(rutas); t0 = time.time(); A = sorted({min(a, max(0, n - V)) for a in range(0, max(1, n - V + PASO), PASO)})
    for a in A:
        J = list(range(a, min(n, a + V)))
        with torch.no_grad(): p = M.inference([rutas[i] for i in J], extrinsics=np.stack([E[i] for i in J]).astype(np.float32), intrinsics=np.stack([K] * len(J)).astype(np.float32), process_res=504)
        for k, i in enumerate(J): S[i].append((np.asarray(p.depth[k], np.float32), np.asarray(p.conf[k], np.float32)))
    print(f"SOLO VIDEO distancias de {n} fotos en {(time.time() - t0) / 60:.1f} min", flush=True); return [(np.exp(np.mean([np.log(np.maximum(d, 1e-4)) for d, _ in s], 0)), np.mean([c for _, c in s], 0)) for s in S]


def sin_sitio(rutas, M):
    """unas pocas fotos sin decirle dónde están → (giro y sitio de cada una, distancias)"""
    import torch
    with torch.no_grad(): p = M.inference(rutas, process_res=504)
    return [np.asarray(e, float) for e in p.extrinsics], [np.asarray(z, np.float32) for z in p.depth]


def giros_de_apple(f):
    import desde_arkit as da
    return [da.rodrigues(np.array([float(x) for x in l.split()[1:4]])) for k, l in enumerate(open(f)) if l.strip() and k % 10 == 0]


def preparar(H, sal, max_fotos=180, modelo=None, grandes_url=None):
    os.makedirs(sal, exist_ok=True); T, C = P.recorrido(os.path.join(H, "lowres_wide.traj")); F = [f for f in sorted(glob.glob(H + "/vga_wide/*.png"), key=P.ts) if T[0] <= P.ts(f) <= T[-1]]
    fijos = list(range(len(F))) if len(F) <= max_fotos else np.linspace(0, len(F) - 1, max_fotos).round().astype(int).tolist()      # las mismas que coge desde_arkit
    G = {0: np.eye(3), 90: np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1.]]), 180: np.diag([-1, -1, 1.]), 270: np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.]])}; vo = [min(G, key=lambda g: (G[g] @ (r @ [0, 0, 1.]))[1]) for r in giros_de_apple(os.path.join(H, "lowres_wide.traj"))]; gi = max(set(vo), key=vo.count); k90 = gi // 90      # cómo se llevaba el móvil: en una foto de cliente lo dicen sus metadatos
    D = os.path.join(sal, "im"); M, cam, _, seguros = recorrido_del_video(F, D, sal, fijos, grandes_url); w0, h0 = Image.open(F[0]).size; k_ = w0 / cam.width; f0 = float(cam.params[0]) * k_; k0 = float(cam.params[3]) if len(cam.params) > 3 else 0.0; cx, cy = float(cam.params[1]) * k_, float(cam.params[2]) * k_      # todo, en el tamaño de las fotos del programa
    for m in M:
        for x in m.values(): x["uv"] = x["uv"] * k_
    Dg = os.path.join(sal, "derechas"); os.makedirs(Dg, exist_ok=True)
    def derecha(i):
        f = os.path.join(Dg, f"{i:05d}.jpg")
        if not os.path.exists(f): Image.fromarray(np.ascontiguousarray(np.rot90(np.asarray(Image.open(F[i]).convert("RGB")), k90))).save(f, quality=95)
        return f
    red = el_modelo() if modelo is None else modelo
    def mirar(J):
        E, Z = sin_sitio([derecha(i) for i in J], red); return [np.vstack([np.c_[G[gi].T @ e[:3, :3], G[gi].T @ e[:3, 3]], [0, 0, 0, 1]]) for e in E], [np.rot90(z, -k90) for z in Z]
    solo = sum(i in M[0] for i in fijos); X, juntos = coser(M, (w0, h0), mirar, seguros=seguros)
    I = sorted(X); B = np.array([-X[i]["R"].T @ X[i]["t"] for i in I]); t = np.array([P.ts(F[i]) for i in I]); A = np.stack([np.interp(t, T, C[:, k]) for k in range(3)], 1); g_ = [k for k, i in enumerate(I) if i in M[0]]; _, s, (Q, mb, ma) = P.encajar(B[g_], A[g_], todo=True); err = np.linalg.norm(s * (B - mb) @ Q.T + ma - A, axis=1)      # los ejes, por el trozo más grande: uno mal pegado los torcía todos
    inf = dict(fotos=len(I), trozos=len(M), unidos=juntos, posicion_cm=round(100 * float(np.median(err)), 1), p90_cm=round(100 * float(np.percentile(err, 90)), 1), focal=round(f0 / w0, 3), curva=round(k0, 4), fijas=sum(i in X for i in fijos), fijas_sin_unir=solo); print("RESULTADO POSICIONES", json.dumps(inf), flush=True)
    if len(M) > 1:                                                            # cuánto falla cada trozo, con la casa puesta por el más grande: dice cuál se ha pegado mal
        g0 = [k for k, i in enumerate(I) if i in M[0]]; _, s_, (Q_, mb_, ma_) = P.encajar(B[g0], A[g0], todo=True); e_ = np.linalg.norm(s_ * (B - mb_) @ Q_.T + ma_ - A, axis=1); print("SOLO VIDEO error de cada trozo (cm):", {n: round(100 * float(np.median([e_[k] for k, i in enumerate(I) if i in m]))) for n, m in enumerate(M) if any(i in m for i in I)}, flush=True)
    X = mover((s, Q, ma - s * Q @ mb), X); Rw = {i: X[i]["R"] for i in I}; tw = {i: X[i]["t"] for i in I}; W = [i for i in fijos if i in X]
    K = {0: (f0, cx, cy), 90: (f0, cy, w0 - cx), 180: (f0, w0 - cx, h0 - cy), 270: (f0, h0 - cy, cx)}[gi]; K = np.array([[K[0], 0, K[1]], [0, K[0], K[2]], [0, 0, 1.]]); ru = [derecha(i) for i in W]; E = [np.vstack([np.c_[G[gi] @ Rw[i], G[gi] @ tw[i]], [0, 0, 0, 1]]) for i in W]
    Z = profundidad(ru, E, K, red); S = os.path.join(sal, "como_apple"); shutil.rmtree(S, ignore_errors=True)
    for z in ("vga_wide", "vga_wide_intrinsics", "lowres_depth", "lowres_wide_intrinsics"): os.makedirs(os.path.join(S, z))
    laser = {round(P.ts(f), 3): f for f in glob.glob(H + "/lowres_depth/*.png")}; tl = np.array(sorted(laser)); e0 = []; e1 = []; el = []; li = []; corte = np.percentile(np.concatenate([c[::4, ::4].ravel() for _, c in Z]), 12)
    for i, (d, c) in zip(W, Z):
        d = np.rot90(d, -k90); c = np.rot90(c, -k90); uv, z = X[i]["uv"], X[i]["z"]
        if len(z): d, a, b, n = ajustar(d.copy(), uv[:, 0] / w0, uv[:, 1] / h0, z); a is not None and (e0.append(a), e1.append(b))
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
