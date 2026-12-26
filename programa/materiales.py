"""(24 dic) Materiales de verdad: con los trozos de suelo o de encimera que se ven en las fotos se teje una textura grande con el mismo grano
(moqueta, vinilo moteado, terrazo, encimera jaspeada…) que casa por los cuatro lados. Método: «image quilting» (Efros y Freeman, 2001).
Solo sirve para materiales sin dibujo ordenado; las tablas y las baldosas tienen su propio camino (biblioteca y baldosas.py)."""
import numpy as np
from PIL import Image
from scipy import ndimage


def _luz(c): return c @ np.array([0.3, 0.59, 0.11], np.float32)


def sin_luz(z, px, s=0.09):
    """quita sombras y brillos: cada trozo queda con la misma claridad y el mismo tono en toda su superficie (se conserva el grano fino)"""
    a = np.asarray(z).astype(np.float32); f = np.stack([ndimage.gaussian_filter(a[..., k], s * px, mode="nearest") for k in range(3)], -1)
    return a / np.maximum(f, 12) * np.median(f.reshape(-1, 3), 0)


def grano(z, px):
    """cuánto grano tiene (desviación de la claridad, sin sombras) y cómo de igual es en todas las direcciones (1 = nada ordenado)"""
    a = _luz(sin_luz(z, px)); a = a - a.mean(); g = np.abs(np.fft.fftshift(np.fft.fft2(a * np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))))) ** 2; n = min(a.shape); cy, cx = a.shape[0] // 2, a.shape[1] // 2
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]; r, t = np.hypot(yy - cy, xx - cx), np.arctan2(yy - cy, xx - cx) % np.pi; m = (r > 0.04 * n) & (r < 0.4 * n); e = np.array([g[m & (np.abs((t - k + np.pi / 2) % np.pi - np.pi / 2) < np.pi / 24)].sum() for k in np.arange(12) * np.pi / 12])
    return float(a.std()), float(np.median(e) / max(1e-6, e.max()))


def parejo(z, px, c=0.05):
    """0 = el mismo material en todo el trozo; más de 0,1 = hay una pata, un cable, el borde de una alfombra… (cuadros de 5 cm, sin sombras suaves)"""
    a = sin_luz(z, px, 0.25); n = max(3, int(c * px)); h, w = a.shape[0] // n * n, a.shape[1] // n * n; m = np.median(a[:h, :w].reshape(h // n, n, w // n, n, 3).transpose(0, 2, 1, 3, 4).reshape(-1, n * n, 3), 1); t = np.median(m, 0)
    return float(np.percentile(np.abs(m - t).max(1), 93) / max(20.0, t.mean()))


def nitidez(z): a = _luz(np.asarray(z).astype(np.float32)); return float(np.abs(a - ndimage.gaussian_filter(a, 1.5)).mean() / max(20.0, a.mean()))


def mejores_trozos(im, libre, px, lados=(0.5, 0.35, 0.25), n=6, tope=0.075, manda=False):
    """im: superficie enderezada; libre: donde se ve sin nada delante. → los n trozos más nítidos del material que más se repite, y cuántos había.
    manda: el material tiene que ser el que más sitio ocupa (si no, se admite más variación dentro del trozo: el parqué tiene tablas de varios tonos)"""
    h, w = libre.shape; S = np.pad(libre.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0))); T = []; gen = None
    if manda and libre.sum() > 400: q = np.asarray(im)[libre][:: max(1, int(libre.sum()) // 20000)].astype(float); gen = _comun(q)
    for tope_ in ((tope, 0.13, 0.2) if manda else (tope,)):
        T = []
        for lado in lados:
            k = int(lado * px)
            for y in range(0, h - k, max(1, k // 3)):
                for x in range(0, w - k, max(1, k // 3)):
                    if S[y + k, x + k] - S[y, x + k] - S[y + k, x] + S[y, x] > 0.985 * k * k: T.append((y, x, k))
            T = T[:: max(1, len(T) // 160)]; Q = [(im[y:y + k, x:x + k], y, x, k) for y, x, k in T]; Q = [q for q in Q if parejo(q[0], px) < tope_]
            if gen is not None: Q = [q for q in Q if _iguales(np.median(q[0].reshape(-1, 3), 0), gen)]
            if len(Q) >= 3: break
            T = [] if lado != lados[-1] else T
        if Q: break
    if not Q: return [], 0
    M = np.array([np.median(q[0].reshape(-1, 3), 0) for q in Q], float); F = np.c_[np.log(M.mean(1) + 8), 12 * M / np.maximum(M.sum(1, keepdims=True), 1)]; V = np.abs(F[:, None] - F[None]).max(2) < 0.38; k = int(V.sum(1).argmax()); I = sorted(np.where(V[k])[0], key=lambda i: -nitidez(Q[i][0])); E = []
    for i in I:                                                               # separados entre sí
        q = Q[i]
        if all(abs(q[1] - e[1]) >= 0.8 * q[3] or abs(q[2] - e[2]) >= 0.8 * q[3] for e in E): E.append(q)
        if len(E) == n: break
    return [q[0] for q in E], len(I)


def _rasgo(m): m = np.asarray(m, float); return np.r_[np.log(m.mean() + 8), 12 * m / max(1.0, m.sum())]


def _iguales(a, b): d = np.abs(_rasgo(a) - _rasgo(b)); return d[0] < 0.6 and d[1:].max() < 0.55


def _comun(P):
    """el color que más se repite (no la media): el punto con más vecinos parecidos"""
    F = np.c_[np.log(P.mean(1) + 8), 12 * P / np.maximum(P.sum(1, keepdims=True), 1)]; k = np.random.default_rng(0).choice(len(F), min(300, len(F)), replace=False); V = np.array([(np.abs(F - F[i]) < [0.45, 0.45, 0.45, 0.45]).all(1).sum() for i in k]); i = k[int(V.argmax())]; return np.median(P[(np.abs(F - F[i]) < [0.45, 0.45, 0.45, 0.45]).all(1)], 0)


def suelo_libre(X, B, vista, px, alto=1.2):
    """máscara de la planta enderezada (fila 0 = y1): se ve, la nube confirma que ahí hay suelo y no hay nada encima"""
    h, w = vista.shape; W, D = B["x1"] - B["x0"], B["y1"] - B["y0"]
    def rej(m, c):
        q = X[m]; nx, ny = int(W / c) + 1, int(D / c) + 1; i, j = ((q[:, 0] - B["x0"]) / c).astype(int), ((q[:, 1] - B["y0"]) / c).astype(int); ok = (i >= 0) & (i < nx) & (j >= 0) & (j < ny) & (q[:, 0] >= B["x0"]) & (q[:, 1] >= B["y0"]); G = np.zeros((ny, nx), int); np.add.at(G, (j[ok], i[ok]), 1); return G
    z = X[:, 2]; en = ndimage.binary_dilation(rej((z > 0.12) & (z < alto), 0.05) > 2, iterations=1); hay = ndimage.binary_closing(np.pad(rej(np.abs(z) < 0.04, 0.1) >= 2, 2), iterations=2)[2:-2, 2:-2]
    y, x = (h - 1 - np.arange(h)) / px, np.arange(w) / px; a = lambda G, c: G[np.clip((y / c).astype(int), 0, G.shape[0] - 1)][:, np.clip((x / c).astype(int), 0, G.shape[1] - 1)]
    return vista & a(hay, 0.1) & ~a(en, 0.05)


def al_sol(im, li, px, halo=0.12, paso=0.02):
    """(25 dic) lo que el sol de la ventana quema en el suelo, con su halo: una tarima marrón con un tercio al sol salía de color miel, porque el blanco del sol era «lo que más se repite». → máscara, o None si no hay sol, si es que el suelo entero es así de claro o si apenas queda nada a la sombra"""
    h, w = li.shape; k = max(1, int(paso * px)); f = lambda a: np.asarray(Image.fromarray(a).resize((max(1, w // k), max(1, h // k)), Image.BOX), np.float32); a = f(np.asarray(im, np.uint8)); m = f((li * 255).astype(np.uint8)) > 127
    s2 = np.sort(a, 2); q = ndimage.binary_opening((s2[..., 1] >= 236) & (s2[..., 2] >= 250), iterations=1); la, n = ndimage.label(q | (ndimage.binary_dilation(q, iterations=2) & (s2[..., 2] >= 250) & (s2[..., 1] >= 200)))
    if not n or not m.any(): return None
    ta = ndimage.sum(np.ones_like(la), la, np.arange(1, n + 1)); q = np.isin(la, 1 + np.where(ta * paso * paso > 0.02)[0]); s = ndimage.binary_dilation(q, iterations=max(1, int(round(halo / paso)))); re = m & ~s; L = a.mean(2)
    if (q & m).sum() < 0.02 * m.sum() or re.sum() * paso * paso < 0.15 or re.sum() < 0.12 * m.sum() or np.median(L[re]) > 0.80 * np.median(L[q]): return None
    return np.asarray(Image.fromarray((s * 255).astype(np.uint8)).resize((w, h), Image.NEAREST)) > 127


def como_la_nube(im, X, C, B, px, c=0.1):
    """(24 dic) donde la planta enderezada tiene el color que la nube da al suelo de ese sitio. Lo demás es el frente de un mueble que se coló en la foto aplastado contra el suelo"""
    h, w = im.shape[:2]; m = np.abs(X[:, 2]) < 0.03; q, k = X[m], C[m].astype(np.float32); W, D = B["x1"] - B["x0"], B["y1"] - B["y0"]; nx, ny = int(W / c) + 1, int(D / c) + 1; i, j = ((q[:, 0] - B["x0"]) / c).astype(int), ((q[:, 1] - B["y0"]) / c).astype(int); ok = (i >= 0) & (i < nx) & (j >= 0) & (j < ny); G = np.ones((ny, nx), bool)
    if ok.sum() < 50: return np.ones((h, w), bool)
    o = np.lexsort((j[ok] * nx + i[ok],)); cl = (j[ok] * nx + i[ok])[o]; K = k[ok][o]; u, ini = np.unique(cl, return_index=True); fin = np.r_[ini[1:], len(cl)]
    for a, s0, s1 in zip(u, ini, fin):
        if s1 - s0 < 3: continue
        y, x = divmod(int(a), nx); r0, r1, c0, c1 = max(0, int(h - (y + 1) * c * px)), max(0, int(h - y * c * px)), int(x * c * px), int((x + 1) * c * px); z = im[r0:r1, c0:c1]
        if z.size < 30: continue
        p, r = np.median(K[s0:s1], 0) + 4, np.median(z.reshape(-1, 3), 0) + 4; G[y, x] = np.abs(p / p.sum() - r / r.sum()).max() < 0.075 and 0.4 < r.sum() / p.sum() < 2.5
    y, x = np.clip(((h - 1 - np.arange(h)) / px / c).astype(int), 0, ny - 1), np.clip((np.arange(w) / px / c).astype(int), 0, nx - 1); return G[y][:, x]


def _corte(e):
    """camino de menos error de arriba abajo por la matriz e → columna del corte en cada fila"""
    c = e.copy()
    for y in range(1, len(c)):
        p = c[y - 1]; c[y] += np.minimum(np.minimum(np.r_[np.inf, p[:-1]], p), np.r_[p[1:], np.inf])
    x = np.zeros(len(c), int); x[-1] = int(np.argmin(c[-1]))
    for y in range(len(c) - 2, -1, -1):
        a = max(0, x[y + 1] - 1); x[y] = a + int(np.argmin(c[y][a:x[y + 1] + 2]))
    return x


def tejer(trozos, px, lado=1.2, bloque=0.11, solape=0.035, semilla=0, intentos=260):
    """trozos: recortes (h × w × 3) del material. → textura uint8 de lado × lado m, a px por metro, que se repite sin costura"""
    r = np.random.default_rng(semilla); b, ov = max(12, int(bloque * px)), max(4, int(solape * px)); n = int(lado * px); T = [t.astype(np.float32) for t in trozos if min(t.shape[:2]) > b + 4]
    if not T: return None
    k = max(2, int(np.ceil(n / (b - ov)))); pos = np.round(np.arange(k) * n / k).astype(int); O = np.zeros((n, n, 3), np.float32); H = np.zeros((n, n), bool); W = np.array([(t.shape[0] - b) * (t.shape[1] - b) for t in T], float); W /= W.sum(); q = max(1, b // 24)
    for i, y in enumerate(pos):
        for j, x in enumerate(pos):
            Y, X = (y + np.arange(b)) % n, (x + np.arange(b)) % n; ya = O[np.ix_(Y, X)]; h = H[np.ix_(Y, X)]; c = []
            for _ in range(intentos if h.any() else 1):
                t = T[r.choice(len(T), p=W)]; a, d = r.integers(t.shape[0] - b + 1), r.integers(t.shape[1] - b + 1); z = t[a:a + b, d:d + b]; hs = h[::q, ::q]; c.append((float(((z[::q, ::q] - ya[::q, ::q])[hs] ** 2).mean()) if h.any() else 0.0, len(c), z))
            c.sort(key=lambda v: v[:2]); z = c[int(r.integers(max(1, sum(v[0] <= 1.1 * c[0][0] + 1e-6 for v in c))))][2]
            if not h.any(): O[np.ix_(Y, X)] = z; H[np.ix_(Y, X)] = True; continue
            e = ((z - ya) ** 2).mean(2); m = np.ones((b, b), bool); fi, co = np.arange(b)[:, None], np.arange(b)[None]; o2 = min(b // 2, ov)
            izq, der, arr, aba = h[b // 2, :o2].mean() > 0.9, h[b // 2, -o2:].mean() > 0.9, h[:o2, b // 2].mean() > 0.9, h[-o2:, b // 2].mean() > 0.9
            if izq: m &= co >= _corte(e[:, :o2])[:, None]
            if der: m &= co <= (b - 1 - _corte(e[:, ::-1][:, :o2]))[:, None]
            if arr: m &= fi >= _corte(e[:o2].T)[None]
            if aba: m &= fi <= (b - 1 - _corte(e[::-1][:o2].T))[None]
            m = m | ~h; s = ndimage.gaussian_filter(m.astype(np.float32), 0.8)[..., None]; s = np.where(h[..., None], s, 1.0); O[np.ix_(Y, X)] = z * s + ya * (1 - s); H[np.ix_(Y, X)] = True
    return np.clip(O, 0, 255).astype(np.uint8)


def de_fotos(trozos, px, lado=1.2, minimo=0.07, luz=sin_luz, nitidos=0.6):
    """elige los trozos parecidos entre sí (fuera el que coge una pata o un cable), les quita la luz, los iguala y teje. → (textura, color) o (None, motivo)"""
    Z = [luz(t, px) for t in trozos if min(np.asarray(t).shape[:2]) >= 0.2 * px]
    if not Z: return None, "sin trozos"
    M = np.array([np.median(z.reshape(-1, 3), 0) for z in Z]); g = np.array([grano(z, px)[0] for z in Z]); med, mg = np.median(M, 0), np.median(g); ok = [i for i in range(len(Z)) if np.abs(M[i] - med).max() < 0.28 * med.max() and g[i] < 1.8 * mg + 1]
    if not ok or sum(Z[i].shape[0] * Z[i].shape[1] for i in ok) < minimo * px * px: return None, "poco a la vista"
    Z = [Z[i] * (med / np.maximum(M[i], 8)) * 1.0 for i in ok]; s = np.array([grano(z, px)[0] for z in Z]); t = np.percentile(s, 70)   # el trozo borroso se queda fuera si hay otro nítido
    Z = [z for z, v in zip(Z, s) if v > nitidos * t] or Z; T = tejer(Z, px, lado)
    return (T, [int(v) for v in med]) if T is not None else (None, "trozos pequeños")
