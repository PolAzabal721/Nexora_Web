"""(24 dic) Cada recuadro del detector, levantado a su caja 3D. BoxerNet (Meta, ECCV 2026) mira una foto, la distancia a la que está cada cosa y un recuadro, y dice dónde está el mueble, cuánto mide y cómo está girado.
Una sola foto ya suele bastar: en la primera casa de prueba, los módulos de cocina que aquí se pisaban 0,1-0,6 con los de Apple, así se pisan 0,8-0,9.
Licencia: la del modelo y su código es la BOXER License (desde el 17 de noviembre de 2026 deja usarlo también en trabajos que se cobran; antes no) y la de sus ojos, la DINOv3 License (también lo deja). Nada de ello se copia
en este repositorio: se baja la primera vez que hace falta, siempre la misma versión."""
import io, math, os, sys, zipfile
import numpy as np
from comun import CFG, acelera

CODIGO = ("facebookresearch/boxer", "3fd6a70594a923dbf72d6b7585a0c05ac34b7019"); PESOS = ("facebook/boxer", "boxernet_hw960in4x6d768-wssxpf9p.ckpt", "dinov3_vits16plus_pretrain_lvd1689m-4057cbaa.pth")
LADO = 960; _B = {}


def traer():
    """baja el código (de GitHub) y los pesos (de Hugging Face) si no están → carpeta del código"""
    import urllib.request
    from huggingface_hub import hf_hub_download
    D = CFG.get("boxer_carpeta") or os.path.join(os.path.expanduser(os.environ.get("HF_HOME", "~/.cache/huggingface")), "boxer_" + CODIGO[1][:8])
    if not os.path.exists(os.path.join(D, "boxernet", "boxernet.py")):
        z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(f"https://codeload.github.com/{CODIGO[0]}/zip/{CODIGO[1]}", timeout=120).read()))
        for n in z.namelist():
            r = n.split("/", 1)[-1]
            if n.endswith("/") or not (r.startswith(("boxernet/", "utils/")) and r.endswith(".py") or r in ("LICENSE", "NOTICE")): continue
            f = os.path.join(D, r); os.makedirs(os.path.dirname(f), exist_ok=True); open(f, "wb").write(z.read(n))
    c = os.path.join(D, "ckpts"); os.makedirs(c, exist_ok=True)
    for n in PESOS[1:]:
        if not os.path.exists(os.path.join(c, n)): os.symlink(hf_hub_download(PESOS[0], n), os.path.join(c, n))
    return D


def red():
    if not _B:
        import torch
        D = traer()
        if not hasattr(torch.jit, "script"): torch.jit.script = lambda f, *a, **k: f      # las versiones nuevas de torch ya no lo traen
        if D not in sys.path: sys.path.append(D)
        from boxernet.boxernet import BoxerNet
        from utils.tw.camera import CameraTW
        from utils.tw.pose import PoseTW
        dev = "cuda" if torch.cuda.is_available() else "cpu"; m = BoxerNet.load_from_checkpoint(os.path.join(D, "ckpts", PESOS[1]), device=dev)
        for q in (m.dino, m.self_attn, m.cross_attn): acelera(q)              # sin gráfica: lo gordo, en media precisión si el procesador lo permite
        _B.update(m=m, cam=CameraTW, pose=PoseTW, dev=dev)
    return _B


def derecha(im, R, f, c, k):
    """la foto y su cámara, girada k cuartos (como np.rot90)"""
    for _ in range(k): W = im.shape[1]; im = np.rot90(im); f = (f[1], f[0]); c = (c[1], W - 1 - c[0]); R = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1.0]]) @ R
    return np.ascontiguousarray(im), R, f, c


def una(c, L, k=1.0):
    """c: cámara; L: [(clase, nota, recuadro)]; k: por cuánto hay que multiplicar las medidas del programa para que sean las de verdad → [dict(l, s, b, p, caja)]"""
    import torch, verificador as ve
    from PIL import Image
    B = red(); im = np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")); H, W = im.shape[:2]; D = c.profundidad()
    if D is None or not L: return []
    R = np.asarray(c.R, float); R = R / np.cbrt(np.linalg.det(R)); C = np.asarray(c.C, float) * k; h, w = D.shape; vv, uu = np.mgrid[0:h, 0:w]; m = D > 0; z = D[m] * float(c.d.get("escala", 1.0)) * k
    P = np.c_[((uu[m] + 0.5) * W / w - 0.5 - c.cx) / c.fx * z, ((vv[m] + 0.5) * H / h - 0.5 - c.cy) / c.fy * z, z] @ R + C; q = ve.giro(c); I, R2, f, cc = derecha(im, R, (c.fx, c.fy), (c.cx, c.cy), q); h2, w2 = I.shape[:2]; b = np.array([ve.girar_caja(tuple(x[2]), W, H, q) for x in L], float); N = LADO; t = lambda x: torch.tensor(np.asarray(x), dtype=torch.float32)
    cam = B["cam"].from_surreal(width=w2, height=h2, type_str="pinhole", params=t([f[0], f[1], cc[0], cc[1]])).float().scale((N / w2, N / h2)).float(); T = B["pose"].from_Rt(t(R2.T), t(C)); d = dict(img0=t(np.asarray(Image.fromarray(I).resize((N, N), Image.BILINEAR)).copy()).permute(2, 0, 1)[None] / 255, cam0=cam, T_world_rig0=T @ cam.T_camera_rig.float(), sdp_w=t(P), bb2d=t(np.c_[b[:, 0] * N / w2, b[:, 2] * N / w2, b[:, 1] * N / h2, b[:, 3] * N / h2]))
    if B["dev"] == "cuda":
        with torch.autocast("cuda", dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16): o = B["m"](d)["obbs_pr_w"][0].cpu().float()
    else: o = B["m"](d)["obbs_pr_w"][0]
    X, Q, E, p = o.T_world_object.t.numpy() / k, o.T_world_object.R.numpy(), o.bb3_object.numpy() / k, o.prob.numpy().reshape(-1); S = []
    for j, (l, s, r) in enumerate(L): e = E[j]; S.append(dict(l=int(l), s=float(s), b=[round(float(v), 1) for v in r], p=round(float(p[j]), 3), caja=tuple(round(float(v), 4) for v in (X[j, 0], X[j, 1], e[1] - e[0], e[3] - e[2], math.atan2(Q[j, 1, 0], Q[j, 0, 0]), X[j, 2] - (e[5] - e[4]) / 2, X[j, 2] + (e[5] - e[4]) / 2))))
    return S


def fotos_de(rec, n, fotos, minimo=0.35):
    """qué fotos se miran: repartidas por el vídeo, entre las que tienen algún mueble claro"""
    F = sorted({f for f, l, s, b in rec if s >= minimo}); return F if len(F) <= fotos else [F[i] for i in sorted(set(np.linspace(0, len(F) - 1, fotos).round().astype(int).tolist()))]


def levantar(cams, rec, k=1.0, fotos=60, minimo=0.2, clases=None):
    """rec: [(nº de foto, clase, nota, recuadro)] → las cajas levantadas, cada una con su foto (f), y las fotos miradas"""
    F = fotos_de(rec, len(cams), fotos); S = []
    for f in F: S += [dict(q, f=f) for q in una(cams[f], [(l, s, b) for g, l, s, b in rec if g == f and s >= minimo and (clases is None or l in clases)], k)]; cams[f].libre()
    return S, F


def guardadas(t, cams, rec, k, fotos=60):
    """lo mismo que levantar, pero lo ya mirado se guarda (mirar las fotos es lo caro)"""
    import pickle
    f = t.ruta("levantadas.pkl"); fi = f"{PESOS[1]}|{len(cams)}|{cams[0].nombre}|{cams[-1].nombre}|{len(rec)}|{fotos}|{k:.2f}"; D = pickle.load(open(f, "rb")) if os.path.exists(f) else {}
    if D.get("firma") != fi: D = dict(firma=fi, S=levantar(cams, rec, k, fotos)[0]); pickle.dump(D, open(f, "wb"))
    return D["S"]


# ------------------------------------------------------------------ de muchas fotos, una caja por mueble
def _planta(b): c, s = math.cos(b[4]), math.sin(b[4]); return np.array([[b[0] + c * x - s * y, b[1] + s * x + c * y] for x, y in ((-b[2] / 2, -b[3] / 2), (b[2] / 2, -b[3] / 2), (b[2] / 2, b[3] / 2), (-b[2] / 2, b[3] / 2))])


def pisan(a, b):
    """cuánto se pisan dos cajas (volumen común entre el de las dos), y qué parte de la pequeña cae dentro de la otra"""
    import revisor as rv
    if math.hypot(a[0] - b[0], a[1] - b[1]) > (math.hypot(a[2], a[3]) + math.hypot(b[2], b[3])) / 2: return 0.0, 0.0
    h = min(a[6], b[6]) - max(a[5], b[5])
    if h <= 0: return 0.0, 0.0
    i = rv._comun(_planta(a), _planta(b)) * h; A, B = a[2] * a[3] * (a[6] - a[5]), b[2] * b[3] * (b[6] - b[5]); return i / max(1e-9, A + B - i), i / max(1e-9, min(A, B))


def al_eje(b, yaw):
    """la misma caja, dicha con el giro más parecido a yaw (girarla 90° es cambiar largo por ancho)"""
    k = int(round((yaw - b[4]) / (math.pi / 2))); y = b[4] + k * math.pi / 2; return (b[0], b[1], *((b[3], b[2]) if k % 2 else (b[2], b[3])), y, b[5], b[6])


def media(L, W):
    """la caja del medio: la mediana (con pesos) de cada cara, que aguanta alguna mala"""
    W = np.asarray(W, float); y0 = L[int(W.argmax())][4]; A = np.array([al_eje(b, y0) for b in L]); d = np.angle(np.exp(1j * 4 * (A[:, 4] - y0))) / 4; yaw = y0 + float((d * W).sum() / W.sum()); c, s = math.cos(yaw), math.sin(yaw)
    x, y = A[:, 0] * c + A[:, 1] * s, -A[:, 0] * s + A[:, 1] * c

    def med(v): o = np.argsort(v); q = np.cumsum(W[o]) - W[o] / 2; return float(np.interp(W.sum() / 2, q, v[o]))
    x0, x1, y0_, y1 = med(x - A[:, 2] / 2), med(x + A[:, 2] / 2), med(y - A[:, 3] / 2), med(y + A[:, 3] / 2); z0, z1 = med(A[:, 5]), med(A[:, 6]); X, Y = (x0 + x1) / 2, (y0_ + y1) / 2
    return (c * X - s * Y, s * X + c * Y, max(0.05, x1 - x0), max(0.03, y1 - y0_), math.remainder(yaw, 2 * math.pi), z0, max(z0 + 0.05, z1))


def fundir(S, minimo=0.35, junta=0.30):
    """S: cajas levantadas (l, s, p, f, caja) → una por mueble: [dict(gr, b, n: fotos, peso, acuerdo, s, p, quien)]. Se empieza por la que más apoyos tiene; las que se pisan con ella más de un tercio son la misma vista desde otro sitio"""
    import revisor as rv
    T = []
    for gr in (*rv.CLS, "tv"):
        I = [i for i, q in enumerate(S) if rv.vale(gr, q["l"]) >= 1 and q["p"] >= minimo]
        if not I: continue
        B = [S[i]["caja"] for i in I]; w = np.array([S[i]["s"] * S[i]["p"] ** 2 for i in I]); U = np.array([[pisan(a, b)[0] if a is not b else 1.0 for b in B] for a in B]); libre = np.ones(len(I), bool)
        while libre.any():
            ap = ((U * np.where(U > junta, 1, 0) * w) @ libre) * libre; a = int(ap.argmax())
            if ap[a] <= 0: break
            q = np.where(libre & (U[a] > junta))[0]; m = media([B[j] for j in q], w[q] * U[a][q]); u = np.array([pisan(m, B[j])[0] for j in q]); otra = np.where(libre)[0]; u2 = np.array([pisan(m, B[j])[0] for j in otra]); q = otra[u2 > junta] if (u2 > junta).any() else q
            if len(q): m = media([B[j] for j in q], w[q]); u = np.array([pisan(m, B[j])[0] for j in q])
            q = np.union1d(q, [a]); u = np.array([pisan(m, B[j])[0] for j in q]); T.append(dict(gr=gr, b=m, n=len({S[I[j]]["f"] for j in q}), peso=float(w[q].sum()), acuerdo=float(np.average(u, weights=w[q])), s=float(max(S[I[j]]["s"] for j in q)), p=float(max(S[I[j]]["p"] for j in q)), quien=[I[j] for j in q])); libre[q] = False
    return sorted(T, key=lambda q: -q["peso"])


def _gorda(b, g): return (b[0], b[1], b[2] + (g if b[2] < b[3] else 0), b[3] + (g if b[3] <= b[2] else 0), b[4], b[5], b[6])


def teles(S, gordo=0.35, junta=0.30, minimo=0.35):
    """(24 dic) las teles son tan finas que, vistas un palmo más allá, ya no se pisan y la misma salía como cinco distintas: para saber si son la misma se engordan; la medida es la de la caja sin engordar. 23 teles de 35 casas
    contra Apple: a 6 cm de su sitio (antes 15), con su ancho y su alto a ±5 cm (antes hasta +55)"""
    import revisor as rv
    I = [i for i, q in enumerate(S) if q["l"] == rv.TV and q["p"] >= minimo]
    if not I: return []
    B = [S[i]["caja"] for i in I]; E = [_gorda(b, gordo) for b in B]; w = np.array([S[i]["s"] * S[i]["p"] ** 2 for i in I]); U = np.array([[pisan(a, b)[0] if a is not b else 1.0 for b in E] for a in E]); libre = np.ones(len(I), bool); T = []
    while libre.any():
        ap = ((U * np.where(U > junta, 1, 0) * w) @ libre) * libre; a = int(ap.argmax())
        if ap[a] <= 0: break
        q = np.where(libre & (U[a] > junta))[0]; m = media([B[j] for j in q], w[q] * U[a][q]); otra = np.where(libre)[0]; u2 = np.array([pisan(_gorda(m, gordo), E[j])[0] for j in otra]); q = np.union1d(otra[u2 > junta], [a]); m = media([B[j] for j in q], w[q])
        T.append(dict(b=m, n=len({S[I[j]]["f"] for j in q}), peso=float(w[q].sum()), acuerdo=float(np.average([pisan(_gorda(m, gordo), E[j])[0] for j in q], weights=w[q])), s=float(max(S[I[j]]["s"] for j in q)))); libre[q] = False
    return sorted(T, key=lambda q: -q["peso"])


def mas_fotos(S, F, rec, V, por_mueble=5, tope=40):
    """(24 dic) los muebles que salen en pocas de las fotos miradas (la lavadora del rincón, un alto de cocina): en qué otras fotos los ha visto el detector → esas fotos, las que más muebles flojos enseñan primero"""
    import revisor as rv
    F = set(F); G = {}
    for i, (f, l, s, b) in enumerate(rec):
        if f not in F and s >= 0.25: G.setdefault(f, []).append((l, s, np.asarray(b, float)))
    if not G: return []
    K = [q for q in fundir(S) if q["n"] < por_mueble and q["peso"] > 0.2]; fs = sorted(G); M = np.zeros((len(K), len(fs)))
    for a, q in enumerate(K):
        r, fr, ok = rv.recuadros(V, q["b"])
        for j, f in enumerate(fs):
            if ok[f] and fr[f] > 0.45: M[a, j] = max([s * float(rv.iou(r[f], b)) for l, s, b in G[f] if rv.vale(q["gr"], l) >= 1] + [0])
    M[M < 0.2] = 0; le = np.array([max(1, por_mueble - q["n"]) for q in K], float); out = []
    while len(out) < tope and len(K):
        g = (np.minimum(M, 1) * (le > 0)[:, None]).sum(0)
        for j in out: g[max(0, j - 1):j + 2] = 0                              # de seguido enseñan lo mismo
        j = int(g.argmax())
        if g[j] < 0.25: break
        out.append(j); le -= M[:, j] > 0
    return sorted(fs[j] for j in out)


# ------------------------------------------------------------------ qué dicen las cajas levantadas de cada candidata del revisor
RASGOS = ["lv_es", "lv_fotos", "lv_peso", "lv_u1", "lv_u3", "lv_um", "lv_frac", "lv_p", "lv_otro", "lv_trozos", "lv_es_trozo", "lv_largo", "lv_ancho", "lv_alto", "lv_suelo", "lv_giro", "lv_miradas"]


def rasgos(K, gr, S, F, VIS):
    """una fila por candidata: cuántas fotos la levantan igual, cuánto se pisan, si las que hay son trozos suyos o ella es un trozo de otra, y en qué se diferencia de la media de las que la apoyan"""
    import revisor as rv
    n = len(K); R = np.zeros((n, len(RASGOS))); S = S or []; F = list(F or [])
    if not len(S): R[:, 0] = [o["de"] == "B" for o in K]; R[:, 11:16] = -9; return R
    w = np.array([q["s"] * q["p"] ** 2 for q in S]); f = np.array([q["f"] for q in S]); l = np.array([q["l"] for q in S]); C = np.array([q["caja"] for q in S], float); xy = C[:, :2]; ra = np.hypot(C[:, 2], C[:, 3]) / 2; T = {g: np.array([rv.vale(g, int(x)) for x in l]) for g in set(gr)}
    for a, o in enumerate(K):
        b = rv.bx(o); ce = np.where(np.hypot(*(xy - [b[0], b[1]]).T) < ra + math.hypot(b[2], b[3]) / 2)[0]; u = np.zeros(len(S)); d = np.zeros(len(S)); va = b[2] * b[3] * (b[6] - b[5]); v = C[:, 2] * C[:, 3] * (C[:, 6] - C[:, 5])
        for i in ce: u[i], d[i] = pisan(b, tuple(C[i]))
        mi, ot = T[gr[a]] >= 1, T[gr[a]] < 0.3; por = lambda m, x: sum(x[(f == g) & m].max() for g in set(f[m])) if m.any() else 0.0; ap = mi & (u > 0.25); t3 = np.sort(u[mi])[::-1][:3] if mi.any() else np.zeros(1); vis = sum(VIS[a, g] > 0.4 for g in F) if len(F) else 0
        m = mi & (u > 0.1); z = [o["de"] == "B", len(set(f[ap])), por(ap, w * u), t3[0], t3.mean(), np.average(u[m], weights=w[m]) if m.any() and w[m].sum() > 0 else 0.0, len(set(f[ap])) / max(1, vis), max(S[i]["p"] for i in np.where(ap)[0]) if ap.any() else 0.0, por(ot & (u > 0.25), w * u), por(mi & (d > 0.7) & (u < 0.35) & (v < va), w), por(mi & (d > 0.7) & (u < 0.35) & (v > va), w)]
        if ap.any(): q = media([tuple(C[i]) for i in np.where(ap)[0]], w[ap] * u[ap]); q = al_eje(q, b[4]); z += [math.log(b[2] / q[2]), math.log(b[3] / q[3]), b[6] - q[6], b[5] - q[5], abs(math.remainder(q[4] - b[4], math.pi / 2))]
        else: z += [-9.0] * 5
        R[a] = z + [vis]
    return R


def afinada(b, gr, S, fotos=2, peso=0.8, acuerdo=0.5, minimo=0.35):
    """la medida de un mueble ya elegido, según todas las fotos que lo levantan: la caja del medio de las que lo apoyan → (caja, cuántas fotos, acuerdo) o None si son pocas o no se ponen de acuerdo"""
    import revisor as rv
    L = [(q, pisan(b, q["caja"])[0]) for q in S if rv.vale(gr, q["l"]) >= 1 and math.hypot(q["caja"][0] - b[0], q["caja"][1] - b[1]) < 0.6 * (b[2] + b[3])]; L = [(q, u) for q, u in L if u > minimo]
    if len({q["f"] for q, u in L}) < fotos: return None
    w = np.array([q["s"] * q["p"] ** 2 * u for q, u in L])
    if w.sum() < peso: return None
    m = media([q["caja"] for q, u in L], w); a = float(np.average([pisan(m, q["caja"])[0] for q, u in L], weights=w)); return (al_eje(m, b[4]), len({q["f"] for q, u in L}), a) if a >= acuerdo else None
