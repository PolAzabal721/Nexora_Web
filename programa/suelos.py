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


HABITACION = {"moqueta": ["a room with fitted wall-to-wall carpet", "a plain carpeted floor"], "cemento": ["a room with a polished concrete floor"], "vinilo": ["a room with a vinyl or linoleum floor"], "madera": ["a room with a wooden floor"], "baldosa": ["a room with a tiled floor"]}


def con_la_habitacion(cams):
    """(29 dic) una moqueta lisa vista de cerca parece cemento (y salía de mármol). Con la habitación entera delante no hay duda: las doce moquetas dan 0,93 o más y los tres vinilos de cocina, 0,63 como mucho"""
    import plantas, verificador
    F = [Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB") for c in list(dict.fromkeys(cams))[:6]]; return plantas._notas(verificador._siglip(), F, HABITACION) if F else None


def es_moqueta_sin_juntas(P, q):
    """(31 dic) de 57 casas: las de madera dan 0,75 o menos con la habitación entera delante; las once moquetas, 0,90 o más; la 42446595, dibujada con tablas siendo moqueta beis, 0,87; y la 45663007 (1 ene), 0,84"""
    return bool(q) and q["moqueta"] >= 0.80 and P.get("moqueta", 0) >= 0.10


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


def pintar_baldosa(an, al, color, junta, dibujo=None, px=420, nx=3, ny=3, semilla=0, fuerza=1.0, grueso=0.0044, varia=0.012):
    """nx × ny baldosas con su junta, cada una de un tono un pelo distinto, y si hay dibujo (mármol, piedra) un trozo distinto en cada una"""
    nx, ny = max(nx, min(9, math.ceil(1.3 / an))), max(ny, min(9, math.ceil(1.3 / al))); r = np.random.default_rng(semilla); w, h = int(round(an * px)), int(round(al * px)); T = np.zeros((h * ny, w * nx, 3), np.float32); e = max(1, int(round(0.5 * grueso * px)))
    for j in range(ny):
        for i in range(nx):
            z = np.zeros((h, w, 3), np.float32) + color
            if dibujo is not None:
                q = dibujo; y, x = r.integers(max(1, q.shape[0] - h + 1)), r.integers(max(1, q.shape[1] - w + 1)); q = q[y:y + h, x:x + w].astype(np.float32); q = q if q.shape[:2] == (h, w) else np.asarray(Image.fromarray(dibujo).resize((w, h))).astype(np.float32); z *= (np.maximum(q, 2) / np.maximum(8, q.reshape(-1, 3).mean(0))) ** fuerza      # (24 dic) fuerza: cuánto se nota el dibujo (una caliza apenas jaspeada quedaba como plástico, sin nada)
            z *= 1 + np.clip(r.normal(0, varia), -2.2 * varia, 2.2 * varia) * np.array([1.0, 1.12, 1.25]) if varia > 0.02 else 1 + r.normal(0, 0.012); z[:e] = z[-e:] = junta; z[:, :e] = z[:, -e:] = junta; T[j * h:(j + 1) * h, i * w:(i + 1) * w] = z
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


def linea_gris_y_madera(X, N, C, B, tapado=(), celda=0.2, minimo=0.85):
    """(30 dic) sabiendo que un suelo es gris y el otro de madera, por dónde se parten, con los colores de la nube: cada punto junta muchas fotos y el reflejo de una ventana no engaña tanto como en la planta cosida.
    X, N, C: puntos, normales y colores; B: la caja; tapado: [(x0, x1, y0, y1)] de lo que no es suelo → (función que puntúa un rectángulo del mundo, rectángulo mejor o None, su acierto)"""
    m = (np.abs(X[:, 2]) < 0.05) & (N[:, 2] > 0.8) & (X[:, 0] > B["x0"]) & (X[:, 0] < B["x1"]) & (X[:, 1] > B["y0"]) & (X[:, 1] < B["y1"])
    for x0, x1, y0, y1 in tapado: m &= ~((X[:, 0] > x0) & (X[:, 0] < x1) & (X[:, 1] > y0) & (X[:, 1] < y1))
    H, W = max(1, math.ceil((B["y1"] - B["y0"]) / celda)), max(1, math.ceil((B["x1"] - B["x0"]) / celda)); E = np.zeros((H, W)); i, j = np.minimum(H - 1, ((X[m, 1] - B["y0"]) / celda).astype(int)), np.minimum(W - 1, ((X[m, 0] - B["x0"]) / celda).astype(int)); k = i * W + j; o = np.argsort(k, kind="stable"); k, c = k[o], C[m][o].astype(float)
    for q in np.split(np.arange(len(k)), np.flatnonzero(np.diff(k)) + 1):
        if len(q) < 12: continue
        l, a, b = _lab(np.median(c[q], 0)[None])[0]; E[k[q[0]] // W, k[q[0]] % W] = 1.0 if b > 22 and a > 5 else -1.0 if np.hypot(a, b) < 13 and b > -3 and l > 22 else 0.0
    yy, xx = np.mgrid[0:H, 0:W]; xx, yy = B["x0"] + (xx + 0.5) * celda, B["y0"] + (yy + 0.5) * celda; n = float((E != 0).sum())

    def acierto(z):
        en = np.ones(E.shape, bool)
        for v, A, sg in ((z[0], xx, 1), (z[1], xx, -1), (z[2], yy, 1), (z[3], yy, -1)): en &= True if v is None else sg * (A - v) > 0
        return (n + abs(E[en].sum() - E[~en].sum())) / (2 * n) if n else 0.0
    if min((E > 0).sum(), (E < 0).sum()) * celda ** 2 < 1.0: return acierto, None, 0.0
    r = cortar(E, celda)
    if r is None or r["acierto"] < minimo: return acierto, None, 0.0
    z = tuple(None if v is None else round(float(v + B[q]), 3) for v, q in zip(r["rect"], ("x0", "x0", "y0", "y0"))); return acierto, z, float(r["acierto"])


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


# ------------------------------------------------------------------ las juntas, a cualquier ángulo
def _lineas(im, px):
    """lo fino que se sale de lo de alrededor (juntas claras, +; oscuras, −)"""
    import cv2
    a = cv2.GaussianBlur(np.ascontiguousarray(im), (0, 0), max(0.8, 0.0022 * px)).astype(np.float32).mean(2); return a - cv2.medianBlur(np.clip(a, 0, 255).astype(np.uint8), int(0.034 * px) // 2 * 2 + 1).astype(np.float32)


def _parecido_consigo(f, li, px, lado=1.3, paso=0.45, minimo=0.45):
    """cuánto se parece el suelo a sí mismo corrido en cada dirección, por ventanas de 1,3 m: la foto del suelo está cosida de varias y a lo largo de cuatro metros las juntas se descuadran; en un metro, no → mapa con el cero en el centro, ventanas usadas"""
    import cv2
    n, s = int(lado * px), int(paso * px); H, W = li.shape; N = cv2.getOptimalDFTSize(2 * n); A, B, k = np.zeros((N, N)), np.zeros((N, N)), 0
    for y in range(0, max(1, H - n // 2), s):
        for x in range(0, max(1, W - n // 2), s):
            m = li[y:y + n, x:x + n].astype(np.float32); q = f[y:y + n, x:x + n]
            if m.sum() < minimo * n * n: continue
            q = np.clip(q / (np.percentile(np.abs(q[m > 0]), 97) + 1.5), -1, 1); q = (q - q[m > 0].mean()) * m; a = np.fft.irfft2(np.abs(np.fft.rfft2(q, (N, N))) ** 2, (N, N)); b = np.fft.irfft2(np.abs(np.fft.rfft2(m, (N, N))) ** 2, (N, N)); A += a / max(1e-6, a[0, 0] / max(1.0, b[0, 0])); B += b; k += 1
    return (np.fft.fftshift(np.where(B > 0.08 * B[0, 0], A / np.maximum(B, 1), 0)) if k else None), k


def _cresta(R, px, ang, dmax=0.95, s=0.30):
    """el parecido consigo mismo al correr el suelo en esa dirección, sumado a lo ancho: las juntas, que son rectas, hacen cresta"""
    c = R.shape[0] // 2; d = np.arange(0, int(dmax * px)); t = np.arange(-int(s * px), int(s * px) + 1, 2); a = math.radians(ang); q = ndimage.gaussian_filter1d(ndimage.map_coordinates(R, [c + d[None] * math.sin(a) + t[:, None] * math.cos(a), c + d[None] * math.cos(a) - t[:, None] * math.sin(a)], order=1).mean(0), 1.0); return q - ndimage.gaussian_filter1d(q, 0.035 * px)


def _paso(q, px, dmin, tope):
    """cada cuánto se repite: el primer pico que no se queda en menos de la mitad del mayor → (metros, altura) o None"""
    a = int(dmin * px); b = min(len(q) - 9, int(tope * px)); P = [i for i in range(a, b) if q[i] == q[max(0, i - 8):i + 9].max() and q[i] > 0]
    if not P: return None
    m = max(q[i] for i in P); i = next(i for i in P if q[i] > 0.5 * m); d = float(i)
    for k in (2, 3):                                                          # el múltiplo, que está más lejos, lo afina
        j = [p for p in range(a, len(q) - 9) if abs(p - k * d) < 0.10 * d and q[p] == q[max(0, p - 5):p + 6].max() and q[p] > 0.2 * m]
        if j: d = j[0] / k
    return d / px, float(q[i])


def _donde(f, li, px, ejes, lado, minimo):
    """en qué ventanas se ven de verdad esas juntas → máscara: un plato de ducha blanco o una moqueta al lado no son la tarima, y su color no cuenta. ejes: [(ángulo, cada cuánto)]"""
    import cv2
    n, s = int(lado * px), int(0.35 * lado * px); H, W = li.shape; N = cv2.getOptimalDFTSize(2 * n); L = []
    for y in range(0, max(1, H - n // 2), s):
        for x in range(0, max(1, W - n // 2), s):
            m = li[y:y + n, x:x + n].astype(np.float32); q = f[y:y + n, x:x + n]
            if m.sum() < minimo * n * n: continue
            q = np.clip(q / (np.percentile(np.abs(q[m > 0]), 97) + 1.5), -1, 1); q = (q - q[m > 0].mean()) * m; a = np.fft.irfft2(np.abs(np.fft.rfft2(q, (N, N))) ** 2, (N, N)); b = np.fft.irfft2(np.abs(np.fft.rfft2(m, (N, N))) ** 2, (N, N)); a /= max(1e-6, a[0, 0] / max(1.0, b[0, 0])); R = np.fft.fftshift(np.where(b > 0.08 * b[0, 0], a / np.maximum(b, 1), 0)); v = 0.0
            for g_, p in ejes: c = _cresta(R, px, g_, dmax=min(0.95, 1.15 * p + 0.05)); v += max(0.0, float(c[int(0.9 * p * px):int(1.1 * p * px) + 2].max())) + 0.15 * max(0.0, float(c[0]))
            L.append((v, y, x))
    M = np.zeros_like(li)
    if not L: return li
    u = 0.45 * np.percentile([q[0] for q in L], 85); k = int(0.12 * n)
    for v, y, x in L:
        if v >= u: M[y + (k if y else 0):y + n - k, x + (k if x else 0):x + n - k] = True
    M &= li; return M if M.sum() > 0.08 * li.sum() else li


def color_de(im, m, f, claro=238):
    """el color de la pieza en esos trozos, sin juntas, sombras ni reflejos"""
    I = im.astype(np.float32); l_ = I.mean(2); p = m & (np.abs(f) < 2.5) & (l_ < claro)
    if p.sum() < 400: return None
    q = I[p]; w = q.mean(1); q = q[(w > np.percentile(w, 25)) & (w < np.percentile(w, 85))]; return [int(v) for v in np.median(q, 0)]


def juntas_suelo(im, li, px, visto=None, dmin=0.09, tope=0.85, claro=0.036):
    """(25 dic) las juntas del suelo, a cualquier ángulo. Las de la baldosa solo se buscaban paralelas a las paredes: un suelo de barro puesto a rombo salía sin juntas, como cemento pintado; y las de la tarima ni se usaban para saber que es tarima.
    li: el suelo despejado (de ahí salen los colores); visto: todo el que se ve entre los muebles → dict(rejilla=dict(ancho, alto, giro, junta, color, …) o None, tablas=dict(ancho, giro, fuerza) o None, ventanas)"""
    f = _lineas(im, px); out = dict(rejilla=None, tablas=None, ventanas=0); m = None; S = {}
    for q, lado, mini in ((li, 1.3, 0.45), (visto, 1.3, 0.45), (li, 0.8, 0.40), (visto, 0.8, 0.40)):
        if q is None or q.mean() < 0.004: continue
        q = ndimage.binary_erosion(q, iterations=4); S = {}
        for sg in (1, -1):
            R, k = _parecido_consigo(np.clip(sg * f, 0, None), q, px, lado=lado, paso=0.35 * lado, minimo=mini)
            if R is not None: S[sg] = (R, k)
        if S and max(k for _, k in S.values()) >= (4 if lado > 1 else 2): m = q; break
    if m is None or not S: return out
    A = np.arange(0, 180, 1.0); mej = tab = None; dmax = min(0.95, 0.70 * lado); tope = min(tope, 0.62 * lado)
    for sg, (R, k) in S.items():
        out["ventanas"] = max(out["ventanas"], k); T = [_cresta(R, px, a, dmax=dmax) for a in A]; h = np.array([q[int(dmin * px):].max() for q in T]); s = h[:90] + h[90:]; ruido = float(np.median(s)); a = int(s.argmax()); e = [_paso(T[a], px, dmin, tope), _paso(T[a + 90], px, dmin, tope)]; c = float(s[a])
        if (e[0] or e[1]) and (mej is None or c > (1.35 if mej[3] > 0 else 1.0) * mej[0]): mej = (c, a, e, sg, ruido, k)      # la junta clara, vista con reflejos, parece oscura en media casa; al revés no pasa
        h5 = np.array([q[int(0.05 * px):].max() for q in T]); ce = np.array([q[0] for q in T]); a = int(np.argmax(h5 * np.minimum(1, ce / 0.05))); p = _paso(T[a], px, 0.05, min(0.32, tope))
        if p and k >= 3 and ce[a] > 0.07 and ce[a] > 4 * np.median(ce) and h5[a] > 0.012 and h5[(a + 90) % 180] < 0.40 * h5[a] and (tab is None or h5[a] * ce[a] > tab[0]): tab = (float(h5[a] * ce[a]), a, p[0], float(ce[a]), sg)
    if mej:
        c, a, e, sg, ruido, k = mej; h = [x[1] if x else 0.0 for x in e]; an, al = (x[0] if x else 0.0 for x in e)
        if c >= claro and c >= 5 * ruido and min(h) >= 0.20 * max(h) and max(an, al) < 4.2 * min(an, al):      # una tarima solo se repite en una dirección
            do = _donde(np.clip(sg * f, 0, None), m, px, [(a, an), (a + 90, al)], lado, mini); q = do & li if li.mean() > 0.01 and (do & li).sum() > 0.05 * px * px else do; out["rejilla"] = _como_es(im, q, do, f, px, an, al, a, sg, c, ruido, k)
    if tab and not out["rejilla"]:
        g_ = (-(tab[1] + 90)) % 180; do = _donde(np.clip(tab[4] * f, 0, None), m, px, [(tab[1], tab[2])], lado, mini); out["tablas"] = dict(ancho=round(tab[2], 3), giro=0.0 if min(g_, 180 - g_) < 3 else 90.0 if abs(g_ - 90) < 3 else float(g_), fuerza=round(tab[3], 3), color=color_de(im, do, f), parte=round(float(do.sum() / max(1, m.sum())), 2))
    return out


def es_baldosa_aunque_rayas(P):
    """(30 dic) la baldosa con brillo deja rayas en una sola dirección (la otra se pierde) y pasaba a tarima. Las dos veces que pasó (47333040 y 47430402), las fotos decían baldosa seis veces más que tarima; donde sí era tarima (48017950), casi lo mismo"""
    return P.get("baldosa", 0) > 0.40 and P["baldosa"] > 3 * P.get("tarima", 0)


def tablas_creibles(tb, P):
    """(25 dic) unas rayas flojas en una moqueta (las de la aspiradora, el borde de la alfombra) no son tablas. Las de verdad se marcan más (0,14 y 0,15, contra 0,10) y van con las paredes, y al que reconoce fotos el suelo le parece de madera. P: {tipo: probabilidad}"""
    ma, mo = P.get("tarima", 0) + P.get("espiga", 0) + 0.5 * P.get("vinilo", 0), P.get("moqueta", 0) + 0.5 * P.get("baldosa", 0); g_ = tb["giro"] % 45; torcidas = min(g_, 45 - g_) > 5
    return tb["fuerza"] >= 0.125 or ma > 0.45 and not torcidas or ma > 2 * mo and ma > 0.45 and (not torcidas or tb["fuerza"] >= 0.15 or ma > 0.8)      # (1 ene) 45663007: una moqueta con rayas flojas a 13° salía de tarima


def _como_es(im, li, m, f, px, an, al, a, sg, c, ruido, k):
    """el tamaño de la pieza, y el color y el grueso de la junta y de la pieza, sin sombras ni reflejos"""
    if abs(an - al) < 0.07 * max(an, al): an = al = (an + al) / 2
    I = im.astype(np.float32); l_ = I.mean(2); u = np.percentile((sg * f)[m], 97.5); z = m & (sg * f > max(3.0, u)); p = ndimage.binary_erosion(li, iterations=3) & (np.abs(f) < 2.5) & ~ndimage.binary_dilation(z, iterations=3) & (l_ < 238)
    if p.sum() < 500: p = m & (np.abs(f) < 2.5) & (l_ < 238)
    if p.sum() < 500: return None
    q = I[p]; w = q.mean(1); q = q[(w > np.percentile(w, 30)) & (w < np.percentile(w, 85))]; co = np.median(q, 0); y, x = np.where(z)
    if len(y) > 60: j = np.random.default_rng(0).choice(len(y), min(600, len(y)), replace=False); ce = np.array([np.median(I[max(0, b - 9):b + 10:3, max(0, d - 9):d + 10:3].reshape(-1, 3), 0) for b, d in zip(y[j], x[j])]); ju = np.clip(co * np.median((I[y[j], x[j]] + 4) / (ce + 4), 0), 0, 250)      # cuánto más clara o más oscura que la pieza de al lado: así da igual que esté al sol o a la sombra
    else: ju = np.clip(co + sg * 30, 0, 250)
    d_ = 2 / (1 / an + 1 / al); fr = float((m & (sg * f > 0.5 * u)).sum() / max(1, m.sum())); gr = float(np.clip(fr * d_ / 2, 0.002, 0.010))      # el grueso de la junta: la parte del suelo que ocupa
    b1, b2 = ndimage.gaussian_filter(np.where(p, l_, 0), 0.25 * d_ * px), ndimage.gaussian_filter(np.where(p, l_, 0), 1.2 * d_ * px); w1, w2 = ndimage.gaussian_filter(p.astype(np.float32), 0.25 * d_ * px), ndimage.gaussian_filter(p.astype(np.float32), 1.2 * d_ * px); q = p & (w1 > 0.5) & (w2 > 0.4); va = float(np.clip(np.percentile(np.abs(b1[q] / w1[q] / np.maximum(1, b2[q] / w2[q]) - 1), 60), 0.006, 0.09)) if q.sum() > 500 else 0.012      # cuánto cambia de una pieza a otra
    g_ = float(a) if a <= 45 else float(a - 90)
    if a > 45: an, al = al, an
    return dict(ancho=round(float(an), 3), alto=round(float(al), 3), giro=0.0 if abs(g_) < 2.5 else -g_, junta=[int(v) for v in ju], color=[int(v) for v in co], claridad=round(c, 3), sobre_ruido=round(c / max(1e-6, ruido), 1), ventanas=k, signo=sg, grueso=round(gr, 4), varia=round(va, 3))


def misma_pieza(a, b):
    """(30 dic) media cocina salía con el suelo de madera: a contraluz, las baldosas de 29 cm puestas en diagonal se leyeron como «tablas de 29 cm» en la misma diagonal. Si las tablas de una zona miden y van giradas como las baldosas de la otra, es el mismo suelo → el de las baldosas, o None"""
    for p, q in ((a, b), (b, a)):
        d, l = p.get("baldosa"), (q.get("tablas") or {}).get("ancho")
        if not d or not l or q.get("baldosa"): continue
        if min(abs(l - d["an"]), abs(l - d["al"])) > 0.08 * l: continue
        g_ = abs((float(d.get("giro") or p.get("giro") or 0) - float(q.get("giro") or 0) + 45) % 90 - 45)
        if g_ < 4: return p
    return None
