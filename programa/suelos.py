"""(24 dic) Qué suelo es y con qué se dibuja. El tipo se decide mirando las fotos enteras donde más suelo se ve (62 casas etiquetadas a mano: 87 % de acierto;
mirando solo el trozo de suelo, como antes, 21 %). La baldosa se mide por sus juntas, la tabla por su dirección, y la textura sale del catálogo libre, teñida con el color real."""
import math, os, numpy as np
from PIL import Image
from scipy import ndimage
import geometria as g
from comun import CFG

TIPOS = {"tarima": ["a wooden plank floor", "a laminate wood floor"], "espiga": ["a herringbone parquet floor"], "baldosa": ["a ceramic tile floor with grout lines", "large floor tiles", "a stone tile floor"], "moqueta": ["a carpeted floor", "a wall-to-wall carpet"],
         "vinilo": ["a speckled vinyl floor", "a linoleum floor"], "marmol": ["a polished marble floor"], "terrazo": ["a terrazzo floor"], "cemento": ["a smooth concrete floor"]}
PESO = {"moqueta": 0.12, "vinilo": 0.3, "baldosa": 1.5, "cemento": 0.4, "marmol": 0.7, "terrazo": 0.7}                      # el modelo dice «moqueta» de más en cuanto la foto está movida


def fotos_de_suelo(cams, X, B, n=6, dentro=None):
    """las fotos donde más suelo de ESTA habitación se ve → [(cámara, recorte (x0, y0, x1, y1))]"""
    en = (X[:, 0] > B["x0"] + .1) & (X[:, 0] < B["x1"] - .1) & (X[:, 1] > B["y0"] + .1) & (X[:, 1] < B["y1"] - .1) & (np.abs(X[:, 2]) < 0.13); F = X[en]
    if len(F) < 200: return []
    h, b = np.histogram(F[:, 2], bins=np.arange(-0.13, 0.131, 0.01)); h = np.convolve(h, [1, 1, 1], "same") * np.exp(-0.5 * ((b[:-1] + 0.005) / 0.07) ** 2); z0 = float(b[int(h.argmax())] + 0.005); z0 = 0.0 if abs(z0) < 0.02 else z0      # (24 dic) en una casa con moqueta gorda o la nube algo torcida el suelo queda unos centímetros más arriba o más abajo: no se encontraba y salía tarima por defecto
    F = F[np.abs(F[:, 2] - z0) < 0.03]
    if len(F) < 200: return []
    F = F[np.random.default_rng(0).choice(len(F), min(1500, len(F)), replace=False)].astype(float)
    if dentro is not None: F = F[[dentro(p) for p in F]]
    if len(F) < 60: return []
    L = []
    for i, c in enumerate(cams[:: max(1, len(cams) // 90)]):
        ok, u, v, z = g.visibles(c, F); c._prof = None
        if ok.sum() < 30: continue
        L.append((len(np.unique((np.c_[u[ok] / c.w, v[ok] / c.h] * 12).astype(int), axis=0)), i, c, (int(np.percentile(u[ok], 4)), int(np.percentile(v[ok], 4)), int(np.percentile(u[ok], 96)), int(np.percentile(v[ok], 96)))))
    L.sort(key=lambda q: -q[0]); E = []
    for q in L:
        if all(abs(q[1] - e[1]) > 2 for e in E): E.append(q)
        if len(E) == n: break
    return [(q[2], q[3]) for q in E]


def tipo_de_suelo(fotos, trozos=(), px=300):
    """→ {tipo: probabilidad} con SigLIP2 sobre la foto entera y sobre la zona de suelo; y la veta: la madera la tiene en una dirección, la moqueta y el vinilo moteado no (62 casas: 87 % → 92 %)"""
    import torch, os, verificador
    M = verificador._siglip(); L = [(k, x) for k, v in TIPOS.items() for x in v]
    if "stx_suelo" not in M: M["stx_suelo"] = M["sp"](text=[f"This is a photo of {x}." for _, x in L], return_tensors="pt", padding="max_length", max_length=64)["input_ids"].to(M["sdev"])
    P = np.zeros(len(TIPOS))
    for c, r in fotos:
        im = Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB"); I = [im] + ([im.crop(r)] if r[2] - r[0] > 40 and r[3] - r[1] > 40 else [])
        with torch.no_grad(): z = M["sm"](input_ids=M["stx_suelo"], **M["sp"](images=I, return_tensors="pt").to(M["sdev"])).logits_per_image.cpu().numpy().astype(float)
        z = z + np.log([PESO.get(k, 1.0) for k, _ in L]); q = np.exp(z - z.max(1, keepdims=True)); q /= q.sum(1, keepdims=True); P += np.array([q[:, [i for i, (k2, _) in enumerate(L) if k2 == k]].sum(1).mean() for k in TIPOS])
    if len(trozos):
        import materiales as ma
        cl = float(np.median([direccion(np.clip(ma.sin_luz(z, px), 0, 255), np.ones(z.shape[:2], bool), px)[1] for z in trozos])); ig = float(np.median([ma.grano(z, px)[1] for z in trozos]))
        P = P * np.array([0.25 if k in ("tarima", "espiga") and cl < 2 and ig > 0.3 else 0.35 if k in ("moqueta", "vinilo", "cemento") and cl > 6 and ig < 0.2 else 1.0 for k in TIPOS])
    return {k: float(v) for k, v in zip(TIPOS, P / max(1e-9, P.sum()))}


def direccion(im, libre, px):
    """hacia dónde van las tablas (grados, 0 = a lo largo de x) y cómo de claro está; con todas las juntas y vetas a la vista"""
    a = im.astype(np.float32).mean(2); a = ndimage.gaussian_filter(a, max(1.0, 0.004 * px)); gx, gy = ndimage.sobel(a, 1), ndimage.sobel(a, 0); m = ndimage.binary_erosion(libre, iterations=3); f = np.hypot(gx, gy); m &= f > np.percentile(f[m], 60) if m.sum() > 500 else False
    if m.sum() < 500: return 0.0, 0.0
    t = (np.degrees(np.arctan2(gy[m], gx[m])) + 90) % 180; w = np.minimum(f[m], np.percentile(f[m], 95)); h = np.bincount((t / 3).astype(int) % 60, weights=w, minlength=60); h = (h + np.roll(h, 1) + np.roll(h, -1)) / 3; k = int(h.argmax()); return float((180 - (k * 3 + 1.5)) % 180), float(h[k] / max(1e-6, np.median(h)))


def pintar_baldosa(an, al, color, junta, dibujo=None, px=420, nx=3, ny=3, semilla=0, fuerza=1.0):
    """nx × ny baldosas con su junta, cada una de un tono un pelo distinto, y si hay dibujo (mármol, piedra) un trozo distinto en cada una"""
    r = np.random.default_rng(semilla); w, h = int(an * px), int(al * px); T = np.zeros((h * ny, w * nx, 3), np.float32); e = max(1, int(round(0.0022 * px)))
    for j in range(ny):
        for i in range(nx):
            z = np.zeros((h, w, 3), np.float32) + color
            if dibujo is not None:
                q = dibujo; y, x = r.integers(max(1, q.shape[0] - h + 1)), r.integers(max(1, q.shape[1] - w + 1)); q = q[y:y + h, x:x + w].astype(np.float32); q = q if q.shape[:2] == (h, w) else np.asarray(Image.fromarray(dibujo).resize((w, h))).astype(np.float32); z *= (np.maximum(q, 2) / np.maximum(8, q.reshape(-1, 3).mean(0))) ** fuerza      # (24 dic) fuerza: cuánto se nota el dibujo (una caliza apenas jaspeada quedaba como plástico, sin nada)
            z *= 1 + r.normal(0, 0.012); z[:e] = z[-e:] = junta; z[:, :e] = z[:, -e:] = junta; T[j * h:(j + 1) * h, i * w:(i + 1) * w] = z
    return np.clip(T, 0, 255).astype(np.uint8), w * nx / px, h * ny / px


def _lab(c):
    """rgb 0-255 → Lab (para medir diferencias de color como las ve el ojo)"""
    c = np.asarray(c, float) / 255; c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92) @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]]) / [0.9505, 1.0, 1.089]; f = np.where(c > 0.008856, np.cbrt(c), 7.787 * c + 16 / 116); return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def partir(im, li, px, celda=0.10, minimo=0.6):
    """(24 dic) ¿hay dos suelos distintos (la cocina con baldosa y el salón con tarima)? Se separan los trozos libres por colores y se busca la línea recta (o la esquina) que los parte limpiamente
    → dict(rect=(x0, x1, y0, y1) en metros desde abajo a la izquierda, con None donde llega a la pared; acierto; salto; trozos) o None. El rectángulo es el suelo más pequeño de los dos.
    Con dos colores no siempre basta: la tarima junto a la ventana sale tan gris como la baldosa. Entonces se prueba con tres y con cuatro, a ver si uno de ellos llena él solo un lado"""
    r = _partir(im, li, px, celda, minimo, 2)
    for n in (3, 4):
        if r is None: r = _partir(im, li, px, celda, minimo, n)
    return r


def _partir(im, li, px, celda, minimo, colores):
    from scipy.cluster.vq import kmeans2
    n = max(3, int(celda * px)); h, w = li.shape; H, W = h // n, w // n; v = li[h - H * n:, :W * n].reshape(H, n, W, n).mean((1, 3)) > 0.85; k = int(v.sum())
    if k * celda * celda < 2 * minimo: return None
    a = np.asarray(im)[h - H * n:, :W * n].reshape(H, n, W, n, 3).transpose(0, 2, 1, 3, 4).reshape(H, W, n * n, 3); C = np.zeros((H, W, 3)); C[v] = _lab(np.median(a[v], 1)); F = C[v] * [0.45, 1.0, 1.0]                                       # la claridad cuenta menos: cambia con la luz
    e = np.argsort(F @ np.linalg.svd(F - F.mean(0), full_matrices=False)[2][0]); M, l = kmeans2(F, F[e[[int(len(F) * (2 * i + 1) / (2 * colores)) if colores > 2 else (len(F) // 8, 7 * len(F) // 8)[i] for i in range(colores)]]], minit="matrix"); s_ = float(np.median(np.linalg.norm(F - M[l], axis=1))); vv = v[::-1]; N = np.pad(vv.astype(float).cumsum(0).cumsum(1), ((1, 0), (1, 0))); q = lambda Z, y0, y1, x0, x1: Z[y1, x1] - Z[y0, x1] - Z[y1, x0] + Z[y0, x0]; me = None
    for g_ in range(1 if colores == 2 else colores):                          # ese color a un lado, y los demás al otro
        d = float(np.linalg.norm(M[0] - M[1])) if colores == 2 else float(np.linalg.norm(M[g_] - F[l != g_].mean(0))) if (l != g_).any() else 0.0; nn_ = int((l == g_).sum())
        if d < 11 or d < 2.2 * s_ or min(nn_, k - nn_) * celda * celda < minimo: continue
        E = np.zeros((H, W)); E[v] = np.where(l == g_, 1.0, -1.0); S = np.pad(E[::-1].cumsum(0).cumsum(1), ((1, 0), (1, 0))); tot = S[H, W]
        def prueba(y0, y1, x0, x1, pena):
            nonlocal me
            nn = q(N, y0, y1, x0, x1)
            if nn * celda * celda < minimo or (k - nn) * celda * celda < minimo: return
            su = q(S, y0, y1, x0, x1); ac = (k + abs(su - (tot - su))) / (2 * k)      # dentro de un color y fuera del otro
            if me is None or ac - pena > me[0]: me = (ac - pena, ac, y0, y1, x0, x1, nn, d)
        for x in range(2, W - 1): prueba(0, H, 0, x, 0); prueba(0, H, x, W, 0)
        for y in range(2, H - 1): prueba(0, y, 0, W, 0); prueba(y, H, 0, W, 0)
        for x in range(3, W - 2):
            for y in range(3, H - 2): prueba(0, y, 0, x, 0.03); prueba(0, y, x, W, 0.03); prueba(y, H, 0, x, 0.03); prueba(y, H, x, W, 0.03)
    if me is None or me[1] < (0.90 if colores == 2 else 0.93): return None
    _, ac, y0, y1, x0, x1, nn, d = me; m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True; Cf = C[::-1]; r = max(2, int(round(0.4 / celda))); cerca = ndimage.binary_dilation(m, iterations=r) & ndimage.binary_dilation(~m, iterations=r) & vv; A, B = Cf[cerca & m], Cf[cerca & ~m]
    salto = float(np.linalg.norm((np.median(A, 0) - np.median(B, 0)) * [0.45, 1, 1])) if min(len(A), len(B)) >= 4 else None      # junto a la línea el cambio es de golpe; la luz de una ventana cambia poco a poco
    if salto is not None and salto < 0.55 * d or colores > 2 and (salto is None or salto < 0.7 * d): return None
    if nn > k / 2 and (y0 == 0 and y1 == H or x0 == 0 and x1 == W):           # siempre el más pequeño (si es media planta, el otro lado)
        if y0 == 0 and y1 == H: x0, x1 = (x1, W) if x0 == 0 else (0, x0)
        else: y0, y1 = (y1, H) if y0 == 0 else (0, y0)
    g_ = lambda v: round(float(v * celda), 2); return dict(rect=(g_(x0) if x0 else None, g_(x1) if x1 < W else None, g_(y0) if y0 else None, g_(y1) if y1 < H else None), acierto=round(float(ac), 3), salto=None if salto is None else round(salto, 1), distancia=round(d, 1), trozos=k)


DE_QUE = {"madera": ["a wooden plank floor", "a herringbone parquet floor", "a laminate wood floor"], "baldosa": ["a tiled floor with grout lines", "a dark slate tile floor", "a stone tile floor", "a black and white tiled floor"], "moqueta": ["a carpeted floor", "a rug on the floor"], "liso": ["a smooth concrete floor", "a speckled vinyl floor"],
          "otra": ["furniture legs", "a cabinet door", "a white wall", "a sofa", "a blurry photo"]}


def cortar(E, celda=0.4, minimo=1.0, pena=0.03):
    """E: por casilla (la primera fila, la de abajo), cuánto parece del suelo A (más de cero) o del B (menos de cero); cero, no se sabe. La línea recta o la esquina que mejor los separa → dict(rect, acierto, dentro: +1 si A está dentro) o None"""
    H, W = E.shape; S = np.pad(E.cumsum(0).cumsum(1), ((1, 0), (1, 0))); N = np.pad((E != 0).astype(float).cumsum(0).cumsum(1), ((1, 0), (1, 0))); K = float(np.abs(E).sum()); tot, n = S[H, W], N[H, W]; q = lambda Z, y0, y1, x0, x1: Z[y1, x1] - Z[y0, x1] - Z[y1, x0] + Z[y0, x0]; me = None
    if K <= 0: return None

    def prueba(y0, y1, x0, x1, p):
        nonlocal me
        d = q(N, y0, y1, x0, x1)
        if d * celda * celda < minimo or (n - d) * celda * celda < minimo: return
        s = q(S, y0, y1, x0, x1); ac = (K + abs(2 * s - tot)) / (2 * K)
        if me is None or ac - p > me[0]: me = (ac - p, ac, y0, y1, x0, x1, d, 1 if 2 * s - tot > 0 else -1)
    for x in range(1, W): prueba(0, H, 0, x, 0)
    for y in range(1, H): prueba(0, y, 0, W, 0)
    for x in range(1, W):
        for y in range(1, H): prueba(0, y, 0, x, pena); prueba(0, y, x, W, pena); prueba(y, H, 0, x, pena); prueba(y, H, x, W, pena)
    if me is None: return None
    _, ac, y0, y1, x0, x1, d, sg = me
    if d > n / 2 and (y0 == 0 and y1 == H or x0 == 0 and x1 == W):            # el más pequeño de los dos
        sg = -sg
        if y0 == 0 and y1 == H: x0, x1 = (x1, W) if x0 == 0 else (0, x0)
        else: y0, y1 = (y1, H) if y0 == 0 else (0, y0)
    f = lambda v: round(float(v * celda), 2); return dict(rect=(f(x0) if x0 else None, f(x1) if x1 < W else None, f(y0) if y0 else None, f(y1) if y1 < H else None), acierto=round(float(ac), 3), dentro=sg)


def de_que_es_cada_trozo(cams, B, li, px, celda=0.4, lado=0.9, fotos=2, notas=None):
    """(25 dic) de qué es el suelo en cada palmo, mirado en las fotos de cerca: (casillas de abajo arriba y de izquierda a derecha, clases de DE_QUE), nan donde no se ve. Por el color no se sabía: la pizarra bajo la bombilla sale tan parda como la tarima"""
    n = int(round(celda * px)); h, w = li.shape; H, W = max(1, h // n), max(1, w // n); v = li[h - H * n:, :W * n].reshape(H, n, W, n).mean((1, 3))[::-1]; C = [(j, i) for j in range(H) for i in range(W) if v[j, i] > 0.35]; R = np.full((H, W, len(DE_QUE)), np.nan)
    if len(C) < 6: return R
    P = np.array([[B["x0"] + (i + .5) * celda, B["y0"] + (j + .5) * celda, 0.0] for j, i in C]); q = lado / 2; M = [[] for _ in C]
    for k, c in enumerate(cams[:: max(1, len(cams) // 120)]):
        ok, u, w_, z = g.visibles(c, P); c._prof = None
        if not ok.any(): continue
        d = np.linalg.norm(P - c.C, axis=1); pic = (c.C[2] - P[:, 2]) / np.maximum(0.1, d)      # cómo de desde arriba se ve
        for a in np.where(ok)[0]:
            if pic[a] < 0.30 or d[a] > 4.5: continue
            E = P[a] + np.array([[-q, -q, 0], [q, -q, 0], [q, q, 0], [-q, q, 0]]); x, y, zz = c.proyectar(E)
            if (zz < 0.2).any(): continue
            x0, x1, y0, y1 = x.min(), x.max(), y.min(), y.max(); f = max(0, min(x1, c.w) - max(x0, 0)) * max(0, min(y1, c.h) - max(y0, 0)) / max(1.0, (x1 - x0) * (y1 - y0))
            if f < 0.6 or min(x1 - x0, y1 - y0) < 40: continue
            M[a].append((f * min(1.0, pic[a] / 0.55) * min(1.0, (x1 - x0) * (y1 - y0) / 160 ** 2) ** 0.5, k, c, (max(0, x0), max(0, y0), min(c.w, x1), min(c.h, y1))))
    I, D = [], []; ab = {}
    for a, L in enumerate(M):
        L.sort(key=lambda s: -s[0]); E = []
        for s in L:
            if all(abs(s[1] - e[1]) > 2 for e in E): E.append(s)
            if len(E) == fotos: break
        for s in E: ab.setdefault(s[1], (s[2], []))[1].append((a, s[0], s[3]))
    for c, L in ab.values():
        im = Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")
        for a, s, r in L: I.append(im.crop(tuple(int(t) for t in r)).resize((224, 224))); D.append((a, s))
    if not I: return R
    if notas is None:
        import plantas, verificador
        M_ = verificador._siglip(); notas = lambda L: plantas._por_foto(M_, L, DE_QUE)
    N = np.asarray(notas(I), float); S, T = np.zeros((len(C), len(DE_QUE))), np.zeros(len(C))
    for (a, s), p in zip(D, N): S[a] += s * p; T[a] += s
    for a, (j, i) in enumerate(C):
        if T[a] > 0: R[j, i] = S[a] / T[a]
    return R


def partir_por_material(R, celda=0.4, acierto=0.86):
    """de lo que es cada palmo, si hay dos suelos de distinto material y por dónde se parten → dict(rect, acierto, dentro, fuera (qué es cada uno)) o None"""
    K = ["madera", "duro", "moqueta"]; v = np.isfinite(R[..., 0]) & (np.nan_to_num(R[..., -1]) < 0.6); Z = np.nan_to_num(R[..., :-1]) / np.maximum(1e-6, 1 - np.nan_to_num(R[..., -1:])); Q = np.where(v[..., None], np.stack([Z[..., 0], Z[..., 1] + Z[..., 3], Z[..., 2]], -1), 0.0); me = None      # la pizarra y el cemento se confunden de cerca: los dos son «duro»
    if v.sum() * celda * celda < 2.0: return None
    for i, a in enumerate(K):
        for j in range(i + 1, len(K)):
            d = Q[..., i] - Q[..., j]; E = np.where(np.maximum(Q[..., i], Q[..., j]) > 0.4, d, 0.0); r = cortar(E, celda)
            if r is None or r["acierto"] < acierto: continue
            yy, xx = np.mgrid[0:R.shape[0], 0:R.shape[1]]; x, y = (xx + .5) * celda, (yy + .5) * celda; en = v.copy()
            for t, A, sg in ((r["rect"][0], x, 1), (r["rect"][1], x, -1), (r["rect"][2], y, 1), (r["rect"][3], y, -1)): en &= True if t is None else sg * (A - t) > 0
            fu = v & ~en
            if min(en.sum(), fu.sum()) * celda * celda < 1.0: continue
            A_, B_ = Q[en].mean(0), Q[fu].mean(0); ka, kb = int(A_.argmax()), int(B_.argmax())
            if {ka, kb} != {i, j} or A_[ka] < 0.45 or B_[kb] < 0.45 or A_[ka] - A_[kb] < 0.25 or B_[kb] - B_[ka] < 0.25: continue
            s = r["acierto"] + 0.2 * min(A_[ka] - A_[kb], B_[kb] - B_[ka])
            if me is None or s > me[0]: me = (s, dict(r, dentro=K[ka], fuera=K[kb], seguro=round(float(min(A_[ka], B_[kb])), 2), trozos=int(v.sum())))
    return me and me[1]


def afinar_linea(im, li, px, rect, margen=0.45, franja=0.28):
    """la línea entre dos suelos sale de casillas de 40 cm; aquí se lleva a donde de verdad cambia el color, si cambia de golpe cerca de ahí"""
    h, w = li.shape; r = list(rect); L = _lab(np.asarray(im)[::2, ::2].astype(float)); v = li[::2, ::2]; p = px / 2; hh, ww = v.shape; L = L * [0.45, 1.0, 1.0]
    for k in range(4):
        if r[k] is None: continue
        o = [None if (a is None or i // 2 == k // 2) else a for i, a in enumerate(r)]; x0, x1 = 0 if o[0] is None else int(o[0] * p), ww if o[1] is None else int(o[1] * p); y0, y1 = 0 if o[3] is None else hh - int(o[3] * p), hh if o[2] is None else hh - int(o[2] * p); A, m = L[max(0, y0):y1, max(0, x0):x1], v[max(0, y0):y1, max(0, x0):x1]
        if k >= 2: A, m = A[::-1].transpose(1, 0, 2), m[::-1].T                # siempre de izquierda a derecha
        n = m.sum(0); c = np.where(n[:, None] > 0, (A * m[..., None]).sum(0) / np.maximum(n, 1)[:, None], np.nan); f = max(2, int(franja * p)); X = np.arange(max(f, int((r[k] - margen) * p)), min(m.shape[1] - f, int((r[k] + margen) * p)) + 1); D = []
        for x in X:
            a, b = c[x - f:x], c[x:x + f]; na, nb = n[x - f:x].sum(), n[x:x + f].sum()
            D.append(float(np.linalg.norm(np.nanmedian(a, 0) - np.nanmedian(b, 0))) if na > 0.02 * p * p and nb > 0.02 * p * p and np.isfinite(a).any() and np.isfinite(b).any() else 0.0)
        if len(D) < 3 or max(D) < 6: continue
        i = int(np.argmax(D)); j = int(np.argmin(np.abs(X - r[k] * p)))
        if D[i] > 1.15 * D[j]: r[k] = round(float(X[i] / p), 2)
    return tuple(r)
