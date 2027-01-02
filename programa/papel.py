"""(25 dic) El papel pintado de verdad. Una pared con papel de pájaros salía pintada de crema: se miraba la pared entera, con los muebles delante, y parecía «lisa con cosas». Ahora se miran solo los trozos libres; si es papel, se busca cada cuánto se repite el dibujo (de lado a lado y de arriba abajo),
se juntan todas las repeticiones de todas las paredes que lo llevan (lo que en una tapa un cuadro se ve en otra) y sale la pieza entera, sin la luz de las lámparas. Cada pared, con el dibujo en su sitio y desde la altura a la que empieza."""
import math, os
import numpy as np
from PIL import Image
from comun import CFG

QUE = {"papel": ["a wall with patterned wallpaper", "floral wallpaper", "wallpaper with birds and branches", "wallpaper with a geometric pattern"], "liso": ["a plain painted wall", "a smooth plaster wall with a shadow", "a blank wall"], "azulejo": ["a tiled wall"],
       "ladrillo": ["an exposed brick wall", "a natural stone wall"], "madera": ["wood panelling on a wall"], "cosas": ["shelves with objects", "a curtain", "a blurry photo of a room", "furniture against a wall", "a window"]}


def sin_luz(im, m, px, s=0.40):
    """en logaritmos y sin lo que cambia despacio (la lámpara, la sombra del techo, el tono de la foto): queda el dibujo"""
    from scipy import ndimage
    A = np.log(im.astype(np.float32) + 8); w = m.astype(np.float32); g = lambda q: ndimage.gaussian_filter(q, s * px); d = np.maximum(g(w), 1e-3); return np.stack([np.where(m, A[..., k] - g(A[..., k] * w) / d, 0) for k in range(3)], -1)


def trozos(im, li, px, lado=0.55, n=4):
    """los trozos libres que pueden ser papel: con dibujo (ni lisos, ni tan movidos como un estante lleno) y mejor de medio cuerpo para arriba → [(imagen, desde, hasta)], en puntos de lado a lado"""
    from scipy import ndimage
    l = int(lado * px); h, w = li.shape; C = []
    if h < l or w < int(0.30 * px): return []
    lw = min(l, w); a = np.log(im.astype(np.float32) + 8).mean(-1); a = ndimage.gaussian_filter(a - ndimage.gaussian_filter(a, 0.18 * px), 0.012 * px); q = lambda v: np.pad(v.astype(np.float64).cumsum(0).cumsum(1), ((1, 0), (1, 0))); I, A, B = q(li), q(np.where(li, a, 0)), q(np.where(li, a * a, 0)); su = lambda Q, y, x: Q[y + l, x + lw] - Q[y, x + lw] - Q[y + l, x] + Q[y, x]
    for y in range(0, h - l + 1, max(1, l // 4)):
        for x in range(0, w - lw + 1, max(1, lw // 4)):
            k = su(I, y, x); f = k / (l * lw)
            if f < 0.85: continue
            e = math.sqrt(max(0.0, su(B, y, x) / k - (su(A, y, x) / k) ** 2))
            if e < 0.045: continue                                            # lisa: no hace falta ni mirarla
            C.append((f * float(np.interp(e, (0.045, 0.09, 0.24, 0.45), (0.4, 1.0, 1.0, 0.3))) * (1.0 if (h - y - l) / px > 0.85 else 0.6), y, x))
    out = []
    for s, y, x in sorted(C, reverse=True):
        if all(abs(y - b) > 0.6 * l or abs(x - a) > 0.6 * lw for b, a in out): out.append((y, x))
        if len(out) == max(n, min(8, round(w / l))): break
    return [(im[y:y + l, x:x + lw], x, x + lw, y) for y, x in out]


def doblar(Z, M, ny, nx, y0=0.0, x0=0.0, ey=None, ex=None):
    """la pared doblada sobre una sola pieza de ny × nx casillas → (suma, cuántas veces se ve) por casilla. ey, ex: lo que mide la pieza en puntos de la pared"""
    h, w = M.shape; ey, ex = ey or ny, ex or nx; yy = ((np.arange(h) - y0) % ey / ey * ny).astype(int).clip(0, ny - 1); xx = ((np.arange(w) - x0) % ex / ex * nx).astype(int).clip(0, nx - 1); k = (yy[:, None] * nx + xx[None]).ravel(); m = M.ravel(); N = np.bincount(k[m], minlength=ny * nx).reshape(ny, nx).astype(np.float32)
    return np.stack([np.bincount(k[m], Z[..., c].ravel()[m], ny * nx).reshape(ny, nx) for c in range(Z.shape[-1])], -1), N


def cada_cuanto(Z, M, px, dmin=0.18, dx=1.75, dy=1.45, minimo=0.30):
    """de lo que se parece la pared a sí misma corrida: el ancho y el alto de la pieza → (parecido, ancho, alto) en metros, o None"""
    from baldosas import periodo
    v = Z[M].std(0) + 1e-6; c = sum(periodo(Z[..., k] / v[k], M, dmin, dx) * v[k] for k in range(3)) / v.sum()

    def eje(f, a, b):
        P = [i for i in range(max(2, a), min(b, len(f) - 1)) if f[i] >= f[i - 1] and f[i] >= f[i + 1] and f[i] > minimo]
        if not P: return None
        t = max(f[i] for i in P); i = next(i for i in P if f[i] > 0.85 * t); return float(f[i]), i
    a, b = eje(c[0, :c.shape[1] // 2], int(dmin * px), int(dx * px)), eje(c[:c.shape[0] // 2, 0], int(dmin * px), int(dy * px))
    if a is None or b is None: return None
    z = c[b[1], a[1]] if b[1] < c.shape[0] // 2 and a[1] < c.shape[1] // 2 else -1.0      # y en diagonal también tiene que repetirse (si se llega a ver)
    if -0.9 < z < 0.5 * min(a[0], b[0]): return None
    return min(a[0], b[0]), a[1] / px, b[1] / px


def a_media_caida(Z, M, px, dmin=0.09, dx=0.62, dy=0.62, minimo=0.31):
    """(25 dic) muchos papeles (el damasco, los de medallones) van a media caída: cada columna de dibujo baja media pieza. En una pared con poco sitio libre las repeticiones rectas casi no se llegan a ver, y las de media pieza sí → (parecido, ancho, alto) de la pieza entera en metros, o None"""
    from baldosas import periodo
    from scipy import ndimage
    w_ = M.astype(np.float32); g_ = lambda q: ndimage.gaussian_filter(q, 0.11 * px); d_ = np.maximum(g_(w_), 1e-3); Z = np.stack([np.where(M, Z[..., k] - g_(Z[..., k] * w_) / d_, 0) for k in range(3)], -1)      # sin lo que quede de la luz, que de cerca siempre casa
    v = Z[M].std(0) + 1e-6; c = sum(periodo(Z[..., k] / v[k], M, dmin, dx) * v[k] for k in range(3)) / v.sum(); H, W = c.shape; L = lambda y, x: float(c[int(y) % H, int(x) % W]) if abs(y) < H // 2 and abs(x) < W // 2 else -1.0
    def alto_(y, x, r=1): return max(L(y + a, x + b) for a in range(-r, r + 1) for b in range(-r, r + 1))
    me = None
    for y in range(int(dmin * px), int(dy * px) + 1):
        for x in range(int(dmin * px), int(dx * px) + 1):
            p = L(y, x)
            if p < 0.24 or p < alto_(y, x) - 1e-9: continue                   # un pico de verdad
            if min(L(round(y * f), round(x * f)) for f in (0.4, 0.5, 0.6)) > 0.5 * p: continue      # entre un dibujo y el siguiente tiene que dejar de casar
            n = [p, alto_(-y, x), alto_(2 * y, 0, 2), alto_(0, 2 * x, 2)]; k = [q for q in n if q > -0.9]      # el otro lado, y la pieza entera de arriba abajo y de lado a lado
            if len(k) < 3 or min(k) < 0.16: continue
            m = float(np.mean(k)) - 0.05 * (len(k) < 4) - 0.02 * (y + x) / px
            if m > minimo and (me is None or m > me[0]): me = (m, 2 * x / px, 2 * y / px)
    return me


def sin_lo_que_se_sale(im, li, px):
    """de los trozos libres, fuera lo que no es de la pared: una nota pegada, el canto de un marco, un interruptor (se aparta mucho más que el dibujo) → máscara"""
    from scipy import ndimage
    li = li.copy()
    for _ in range(2):
        if li.sum() < 100: break
        q = sin_luz(im, li, px, 0.25).mean(-1); md = float(np.median(np.abs(q[li] - np.median(q[li])))); f = ndimage.binary_opening((np.abs(q) > max(0.30, 4.5 * md)) & li, iterations=1)
        if not f.any() or f.sum() > 0.25 * li.sum(): break
        li &= ~ndimage.binary_dilation(f, iterations=max(1, int(0.03 * px)))
    return li


def aristas(im, li, px, salta=0.14):
    """(26 dic) una raya de arriba abajo, más oscura o más clara que lo de sus dos lados, que sale una o dos veces: la esquina del cuerpo de la chimenea, un tubo. No es del papel (y como es lo que más se ve, las repeticiones se encajaban por ella) → máscara de lo que ocupa"""
    from scipy import ndimage
    h, w = li.shape; q = np.where(li, sin_luz(im, li, px, 0.25).mean(-1), 0); n = li.sum(0); k = max(1, int(0.01 * px)); s = lambda a: ndimage.uniform_filter1d(a.astype(np.float64), k); p = s(q.sum(0)) / np.maximum(s(n), 1); ok = n > 0.45 * px; p = np.where(ok, p, np.nan); R = np.zeros(w, bool); L = int(0.06 * px)
    for x in range(L, w - L):
        if not ok[x]: continue
        a, b = p[max(0, x - L):x - L // 3], p[x + L // 3 + 1:x + L + 1]
        if np.isfinite(a).sum() < 2 or np.isfinite(b).sum() < 2: continue
        a, b = np.nanmedian(a), np.nanmedian(b); R[x] = min(abs(p[x] - a), abs(p[x] - b)) > salta and (p[x] - a) * (p[x] - b) > 0
    la, c = ndimage.label(ndimage.binary_dilation(R, iterations=max(1, int(0.008 * px)))); return np.broadcast_to(ndimage.binary_dilation(la > 0, iterations=max(1, int(0.012 * px))), (h, w)) if 0 < c <= 2 else np.zeros((h, w), bool)


def crecer(im, li, pe, px):
    """(26 dic) lo libre (li) deja un palmo alrededor de cada cuadro y la caja entera de una lámpara de pie: en una pared con chimenea, espejo y estantería quedaban cuatro retales y el damasco no se encontraba. Desde ahí se crece por donde sigue siendo del color de esa pared, hasta el canto de las cosas.
    pe: por dónde se puede (lo que se ve, menos lo macizo) → máscara"""
    from scipy import ndimage
    if li.sum() < 0.12 * px * px: return li
    g_ = ndimage.gaussian_filter; f = np.log(np.stack([g_(im[..., k].astype(np.float32), 0.012 * px) for k in range(3)], -1) + 8); m = np.median(f[li], 0); b = np.abs(f - m).max(-1); se = li & (b < float(np.clip(3 * np.median(b[li]), 0.35, 0.70)))      # sin la moldura del techo ni las notas pegadas, que están dentro de lo libre
    if se.sum() < 0.5 * li.sum(): return li                                   # la pared es de dos colores: mejor no tocar nada
    for _ in range(2):
        w = g_(se.astype(np.float32), 0.30 * px); d = f - np.stack([g_(np.where(se, f[..., k], 0), 0.30 * px) for k in range(3)], -1) / np.maximum(w, 1e-4)[..., None]; t = d - d.mean(-1, keepdims=True); ok = pe & (w > 1e-3)
        for z in (d, t): a, m, b = np.percentile(z[se], (12, 50, 88), axis=0); ok &= ((z > a - (m - a) - 0.03) & (z < b + (b - m) + 0.03)).all(-1)
        se = se & ok
    r = max(1, int(0.02 * px)); ok = ndimage.binary_opening(ok, iterations=max(1, int(0.012 * px))); ok = ndimage.binary_closing(np.pad(ok, r + 2), iterations=r)[r + 2:-r - 2, r + 2:-r - 2] & pe; la, _ = ndimage.label(ok); q = np.unique(la[li & ok]); out = np.isin(la, q[q > 0]); out = out & ~aristas(im, out, px); return out if out.sum() > 0.8 * li.sum() else li


def fase(T, V, Z, M, ey, ex, fila=None):
    """dónde cae la pieza T (V: qué casillas se conocen) en otra pared → (parecido, y0, x0) en puntos de esa pared. fila: (y0 que se espera, holgura): el papel se cuelga en toda la habitación a la misma altura"""
    ny, nx = V.shape; S, N = doblar(Z, M, ny, nx, ey=ey, ex=ex); F = np.fft.rfft2; t = np.where(V[..., None], T, 0); v = V.astype(np.float32); co = lambda a, b: np.fft.irfft2(F(a).conj() * F(b), (ny, nx))      # co(a, b)[d] = suma de a(x) b(x + d)
    nu = sum(co(S[..., k], t[..., k]) for k in range(3)); q2, _ = doblar((Z ** 2).sum(-1, keepdims=True), M, ny, nx, ey=ey, ex=ex); zz, tt, n = co(q2[..., 0], v), co(N, (t ** 2).sum(-1)), co(N, v); c = nu / np.sqrt(np.maximum(zz * tt, 1e-9)); c[n < 0.4 * N.sum()] = -1
    if fila is not None: d = (-np.arange(ny) / ny * ey - fila[0]) % ey; c[np.minimum(d, ey - d) > fila[1]] = -1
    dy, dx = np.unravel_index(int(c.argmax()), c.shape)
    return float(c[dy, dx]), -dy / ny * ey, -dx / nx * ex                        # la casilla 0 de la pared es la casilla d de la pieza: la pieza empieza d antes


def juntar(P, ny, nx, tope=9):
    """la mediana de todas las veces que se ve cada casilla. P: [(Z, M, y0, x0, ey, ex, bueno)] → (pieza, qué casillas se conocen)"""
    from scipy import ndimage
    L = []
    for Z, M, y0, x0, ey, ex, _ in sorted(P, key=lambda q: -q[6]):
        h, w = M.shape
        for j in range(math.floor(-y0 / ey) - 1, math.ceil((h - y0) / ey) + 1):
            for i in range(math.floor(-x0 / ex) - 1, math.ceil((w - x0) / ex) + 1):
                Y, X = np.meshgrid(y0 + (j + (np.arange(ny) + .5) / ny) * ey, x0 + (i + (np.arange(nx) + .5) / nx) * ex, indexing="ij"); de = (Y > 1) & (X > 1) & (Y < h - 2) & (X < w - 2)
                if de.mean() < 0.02: continue
                m = ndimage.map_coordinates(M.astype(np.float32), [Y, X], order=1, cval=0) > 0.95
                if m.mean() < 0.02: continue
                q = np.stack([ndimage.map_coordinates(Z[..., k], [Y, X], order=1, cval=0) for k in range(3)], -1).astype(np.float32); q[~m] = np.nan; L.append(q)
    if not L: return None, None
    V = np.zeros((ny, nx), np.int16); U = []
    for q in L:                                                               # con nueve vistas de cada casilla sobra
        m = np.isfinite(q[..., 0]) & (V < tope)
        if m.mean() > 0.005: q[~m] = np.nan; V += m; U.append(q)
    import warnings
    with warnings.catch_warnings(): warnings.simplefilter("ignore"); T = np.nanmedian(np.stack(U), 0)
    return np.nan_to_num(T), V > 0


def juntar_encajando(P, ny, nx, corre=0.03, metros=1.0, vueltas=3, tope=14):
    """(25 dic) como juntar, pero encajando cada repetición antes de hacer la mediana: con la pared medida a un par de centímetros (o con un saliente en medio) el dibujo caía cada vez en un sitio y la pieza salía borrosa. Y por los bordes, donde una pieza toca a la siguiente, se funde. metros: el alto de la pieza"""
    from scipy import ndimage
    r = max(1, int(round(corre * ny / metros))); o = 2 * r; L = []
    for Z, M, y0, x0, ey, ex, _ in P:
        h, w = M.shape; Mf = M.astype(np.float32)
        for j in range(math.floor(-y0 / ey) - 1, math.ceil((h - y0) / ey) + 1):
            for i in range(math.floor(-x0 / ex) - 1, math.ceil((w - x0) / ex) + 1):
                Y, X = np.meshgrid(y0 + (j + (np.arange(-o, ny + o) + .5) / ny) * ey, x0 + (i + (np.arange(-o, nx + o) + .5) / nx) * ex, indexing="ij"); de = (Y > 1) & (X > 1) & (Y < h - 2) & (X < w - 2)
                if de.mean() < 0.06: continue
                m = ndimage.map_coordinates(Mf, [Y, X], order=1, cval=0) > 0.95
                if m.mean() < 0.06: continue
                q = np.stack([ndimage.map_coordinates(Z[..., k], [Y, X], order=1, cval=0) for k in range(3)], -1).astype(np.float32); q[~m] = 0; L.append((float(m[o:-o, o:-o].mean()), q, m))
    if not L: return None, None
    L.sort(key=lambda z: -z[0]); L = L[:60]; c_ = lambda a, d, e=0: a[o + d[0] - e:o + d[0] + ny + e, o + d[1] - e:o + d[1] + nx + e]; T, V = c_(L[0][1], (0, 0)).copy(), c_(L[0][2], (0, 0)).copy(); g = max(0.8, 0.006 * ny / metros); su = lambda a: np.stack([ndimage.gaussian_filter(a[..., k], g) for k in range(3)], -1); S = [su(q) for _, q, _m in L]; paso = max(1, r // 4); Q = []

    def corr(Ts, V, q, m, d):
        a, b = c_(q, d), c_(m, d) & V; n = b.sum()
        if n < 0.10 * ny * nx: return -1.0
        x, y = Ts[b], a[b]; x, y = x - x.mean(0), y - y.mean(0); return float((x * y).sum() / math.sqrt(max(1e-9, float((x * x).sum()) * float((y * y).sum())))) - 0.02 * (abs(d[0]) + abs(d[1])) / max(1, r)
    for v in range(vueltas):
        Ts = su(T); K = []
        for (f, q, m), qs in zip(L, S):
            D = {(a, b): corr(Ts, V, qs, m, (a, b)) for a in range(-r, r + 1, paso) for b in range(-r, r + 1, paso)}; d = max(D, key=D.get); p = paso
            while p > 1:
                p = max(1, p // 2); D = {(a, b): corr(Ts, V, qs, m, (a, b)) for a in range(max(-r, d[0] - p), min(r, d[0] + p) + 1, p) for b in range(max(-r, d[1] - p), min(r, d[1] + p) + 1, p)}; d = max(D, key=D.get)
            if D[d] > 0.18: K.append((D[d], q, m, d))
        if not K: break
        Q = sorted(K, key=lambda z: -z[0])[:tope]; Su, Pe = 0.0, 0.0; CA = []
        for k_, q, m, d in Q:                                                 # cada una con el mismo tono que las demás y desvaneciéndose hacia donde deja de verse: si no, queda la raya de donde acababa la foto
            a, b = c_(q, d, r), c_(m, d, r); b0 = c_(m, d) & V; e = (c_(q, d)[b0].mean(0) - T[b0].mean(0)) if b0.any() else 0.0; p = np.clip(ndimage.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1] / max(2.0, 0.04 * ny / metros), 0, 1); p = (c_(p, d, r) * max(0.05, k_) ** 2)[..., None]; Su = Su + np.where(b[..., None], a - e, 0) * p; Pe = Pe + p * b[..., None]; CA.append((np.where(b[..., None], a - e, 0), p * b[..., None]))
        E = np.where(Pe > 1e-6, Su / np.maximum(Pe, 1e-6), np.nan)
        if v and len(CA) > 4 and CFG.get("papel_sin_lo_suelto", True):        # (26 dic) la esquina del cuerpo de la chimenea o el canto de un marco salen en una repetición y no en las demás: manda la de en medio, y se hace la media solo con las que se le parecen
            Va, Pa = np.stack([a for a, _ in CA]), np.stack([p for _, p in CA])[..., 0]; o_ = np.argsort(np.where(Pa[..., None] > 0, Va, 9e9), 0); Vo = np.take_along_axis(Va, o_, 0); Po = np.cumsum(np.take_along_axis(np.repeat(Pa[..., None], 3, -1), o_, 0), 0); k_ = (Po >= 0.5 * Po[-1:]).argmax(0); me = np.take_along_axis(Vo, k_[None], 0)[0]
            de_ = np.stack([ndimage.gaussian_filter(np.abs(z - me).mean(-1) * (p_ > 0), g) for z, p_ in zip(Va, Pa)]); li_ = max(0.04, 1.6 * float(np.median(de_[Pa > 0]))); Pa = Pa * np.exp(-(de_ / li_) ** 2) + 1e-9 * (Pa > 0); E = np.where(Pa.sum(0)[..., None] > 0, (Va * Pa[..., None]).sum(0) / np.maximum(Pa.sum(0)[..., None], 1e-12), np.nan)
        for eje, n in ((0, ny), (1, nx)):                                     # el principio de la pieza es también lo que viene detrás del final: ahí se funden los dos
            A = np.moveaxis(E, eje, 0); w = ((np.arange(r) + 0.5) / r).reshape(-1, *([1] * (A.ndim - 1))); a, b = A[r:2 * r], A[r + n:2 * r + n]; f = np.where(np.isnan(a), b, np.where(np.isnan(b), a, w * np.nan_to_num(a) + (1 - w) * np.nan_to_num(b))); A = A.copy(); A[r:2 * r] = f; E = np.moveaxis(A, 0, eje)
        E = E[r:r + ny, r:r + nx]; V = np.isfinite(E[..., 0]); T = np.nan_to_num(E)
    return T, V


def tapar(T, V):
    """lo que no se ha visto en ninguna pared, con lo de alrededor (la pieza sigue por el otro lado)"""
    from scipy import ndimage
    if V.all(): return T
    ny, nx = V.shape; Q, W = np.tile(T, (3, 3, 1)), np.tile(V, (3, 3)); ij = ndimage.distance_transform_edt(~W, return_distances=False, return_indices=True); R = Q[tuple(ij)]; S = np.stack([ndimage.gaussian_filter(R[..., k], 3) for k in range(3)], -1); Q = np.where(W[..., None], Q, S); return Q[ny:2 * ny, nx:2 * nx]


def desde_donde(Z, M, T, y0, x0, ey, ex, px, banda=0.08):
    """a qué alturas la pared lleva de verdad ese papel: por franjas, cuánto se parece a la pieza → [(z, parecido)] de abajo arriba"""
    h, w = M.shape; ny, nx = T.shape[:2]; R = T[((np.arange(h) - y0) % ey / ey * ny).astype(int).clip(0, ny - 1)][:, ((np.arange(w) - x0) % ex / ex * nx).astype(int).clip(0, nx - 1)]; b = max(2, int(banda * px)); out = []
    for y in range(h, b - 1, -b):
        m = M[y - b:y]
        if m.mean() < 0.12: out.append(((h - y + b / 2) / px, None)); continue
        a, c = Z[y - b:y][m], R[y - b:y][m]; out.append(((h - y + b / 2) / px, float((a * c).sum() / math.sqrt(max(1e-9, (a * a).sum() * (c * c).sum())))))
    return out


def de_donde_a_donde(Z, M, T, y0, x0, ey, ex, px, z0=0.0, banda=0.10, vistos=()):
    """de lado a lado, qué trozo de la pared lo lleva: una pared puede ir empapelada solo a un lado de la chimenea. vistos: [(desde, hasta, cuánto parece papel)] de los trozos mirados → (desde, hasta) en metros"""
    h, w = M.shape; ny, nx = T.shape[:2]; R = T[((np.arange(h) - y0) % ey / ey * ny).astype(int).clip(0, ny - 1)][:, ((np.arange(w) - x0) % ex / ex * nx).astype(int).clip(0, nx - 1)]; b = max(2, int(banda * px)); n = max(1, math.ceil(w / b)); H = max(1, h - int(z0 * px)); v = np.zeros(n); visto = np.zeros(n, bool)
    for i in range(n):
        s = slice(i * b, min(w, (i + 1) * b)); m = M[:H, s]; f = m.mean()
        if f < 0.10: continue
        a, c = Z[:H, s][m], R[:H, s][m]; q = float((a * c).sum() / math.sqrt(max(1e-9, (a * a).sum() * (c * c).sum()))); e = float(np.sqrt((a * a).mean() / max(1e-9, (c * c).mean()))); p = max([k for u0, u1, k in vistos if u0 < (i + .5) * b < u1], default=None) if vistos else None
        k = q - 0.17 if q > 0.17 else -0.25 if e < 0.55 and q < 0.12 else -0.03      # casa: lo lleva; no casa y está liso: no lo lleva; no casa y hay otra cosa (una ventana, el dibujo movido): no se sabe
        if p is not None and p > 0.6: k = max(k, 0.13)
        elif p is not None and p < 0.2 and q < 0.12 and e < 0.8: k = min(k, -0.15)
        v[i] = k * min(1.0, f / 0.4); visto[i] = abs(k) > 0.05
    if not visto.any(): return 0.0, w / px
    if CFG.get("papel_mira"): print("    ", " ".join("  ··" if not visto[i] else f"{v[i]:+4.2f}" for i in range(n)))
    me = (-1e9, 0, n)                                                         # el tramo seguido que más gana: lo que se parece suma y lo que no, resta
    for i in range(n):
        s = 0.0
        for j in range(i, n):
            s += v[j]
            if s > me[0] + 1e-9: me = (s, i, j + 1)
    _, i, j = me; L = [k for k in range(i) if visto[k] and v[k] < 0]; D = [k for k in range(j, n) if visto[k] and v[k] < 0]      # lo que no se ve a los lados: suyo hasta donde se ve que ya no lo es
    i = 0 if len(L) < 2 else L[-1] + 1; j = n if len(D) < 2 else D[0]; return round(i * b / px, 2), round(min(w, j * b) / px, 2)


def empieza(F, banda=0.08):
    """de las franjas de desde_donde: a qué altura empieza el papel → (altura, si se ha visto que por debajo no lo hay) o None"""
    si = [i for i, (z, q) in enumerate(F) if q is not None and q > 0.22]
    if len(si) < 2: return None
    i = next((i for i in si if np.mean([q > 0.15 for z, q in F[i:] if q is not None]) > 0.75), si[0]); return max(0.0, F[i][0] - banda / 2), any(q is not None and q < 0.15 for z, q in F[max(0, i - 3):i])


def mejor_fase(T, V, Z, M, ey, ex, fila=None):
    """como fase(), dejando que la pared esté un poco estirada (se midió unos centímetros más cerca o más lejos) → (parecido, y0, x0, ey, ex)"""
    R = {}; me = lambda q: np.stack([np.asarray(Image.fromarray(q[..., k].astype(np.float32)).resize((max(2, q.shape[1] // 2), max(2, q.shape[0] // 2)), Image.BOX)) for k in range(3)], -1); mi = lambda m, q: np.asarray(Image.fromarray(m).resize((q.shape[1], q.shape[0]), Image.NEAREST)); T2, Z2 = me(T), me(Z); V2, M2 = mi(V, T2), mi(M, Z2)      # primero a la mitad de tamaño: cuatro veces más rápido

    def f(ky, kx, m=1):
        ky, kx = round(ky, 3), round(kx, 3)
        if (ky, kx, m) in R: return
        c, y, x = fase(T, V, Z, M, ey * ky, ex * kx, fila) if m == 1 else fase(T2, V2, Z2, M2, ey * ky / 2, ex * kx / 2, None if fila is None else (fila[0] / 2, fila[1] / 2)); R[ky, kx, m] = (c - 0.15 * (abs(ky - 1) + abs(kx - 1)), y * m, x * m, ey * ky, ex * kx)
    mejor = lambda m: max((k for k in R if k[2] == m), key=lambda k: R[k][0])
    [f(a, b, 2) for a in (0.95, 1.0, 1.05) for b in (0.92, 1.0, 1.08)]; ky, kx, _ = mejor(2); [f(ky + a, kx + b, 2) for a in (-0.025, 0, 0.025) for b in (-0.04, 0, 0.04)]; ky, kx, _ = mejor(2)
    [f(ky + a, kx + b) for a, b in ((0, 0), (-0.012, 0), (0.012, 0), (0, -0.02), (0, 0.02))]; return R[mejor(1)]


def _dos(P, media):
    """a media caída, cada casilla se ve también media pieza más abajo y más al lado"""
    return P + [(Z, M, y0 + ey / 2, x0 + ex / 2, ey, ex, b - 0.01) for Z, M, y0, x0, ey, ex, b in P] if media else P


def adivina(Z, M, ey, ex):
    """con la mitad de las repeticiones se hace la pieza y con ella se adivina la otra mitad → qué parte del dibujo se acierta (0-1)"""
    h, w = M.shape; ny, nx = int(round(ey)), int(round(ex)); yy, xx = np.arange(h), np.arange(w); pa = ((yy // ey).astype(int)[:, None] + (xx // ex).astype(int)[None]) % 2; r = []
    for p in (0, 1):
        A, B = M & (pa == p), M & (pa != p)
        if min(A.sum(), B.sum()) < 0.6 * ny * nx: return None
        S, N = doblar(Z, A, ny, nx, 0.0, 0.0, ey, ex); T = S / np.maximum(N, 1)[..., None]; q = (yy % ey / ey * ny).astype(int).clip(0, ny - 1)[:, None] * nx + (xx % ex / ex * nx).astype(int).clip(0, nx - 1)[None]; B = B & (N.reshape(-1)[q] > 0); b = Z[B]; t = T.reshape(-1, T.shape[-1])[q[B]]
        if len(b) < 0.4 * ny * nx: return None
        r.append(1.0 - float(((b - t) ** 2).sum()) / max(float((b ** 2).sum()), 1e-9))
    return float(np.mean(r))


def si_van_alternadas(Z, M, an, al, px, tope=1.75):
    """(2 ene) un papel de grecas salía a rayas (45261598): las columnas van alternadas, el dibujo casi casa a una columna y al juntarlas todas se borra. ¿La pieza son dos columnas, o dos filas? Lo es si adivina bastante mejor lo que no ha visto → (ancho, alto)"""
    b = adivina(Z, M, al * px, an * px)
    if b is None: print(f"PAPEL pieza {an:.2f} × {al:.2f}: se repite muy pocas veces para probar la doble", flush=True); return an, al
    C = [(v, a, h) for a, h in ((2 * an, al), (an, 2 * al), (2 * an, 2 * al)) if max(a, h) <= tope for v in [adivina(Z, M, h * px, a * px)] if v is not None]
    if not C: return an, al
    print(f"PAPEL pieza {an:.2f} × {al:.2f}: adivina {b:.3f}; dobles " + ", ".join(f"{a:.2f} × {h:.2f} {v:.3f}" for v, a, h in C), flush=True)
    v, a, h = max(C); return (a, h) if v > 0.08 and v > max(b, 0) * 1.3 + 0.03 else (an, al)


def buscar(W, notas=None, log=lambda m: None):
    """W: {pared: (imagen enderezada, dónde está libre, px)} → None, o dict(ancho, alto, parecido, paredes={pared: (y0, x0, ey, ex) en puntos de su imagen}, pieza y vista en casillas de 1 cm, fotos=[las que llevan papel pero sin pieza])"""
    if notas is None:
        import plantas, verificador
        M_ = verificador._siglip(); notas = lambda L: plantas._por_foto(M_, [Image.fromarray(np.ascontiguousarray(z)) for z in L], QUE)[:, 0]
    S, Z, VI, px = {}, {}, {}, 100
    from scipy import ndimage
    for n, (im, li, p) in W.items():
        if li.sum() < 0.12 * p * p: continue
        f = px / p; i2 = np.asarray(Image.fromarray(im).resize((max(4, round(im.shape[1] * f)), max(4, round(im.shape[0] * f))), Image.BOX)); l2 = ndimage.binary_erosion(np.asarray(Image.fromarray(li).resize((i2.shape[1], i2.shape[0]), Image.NEAREST)), iterations=2); l2 = sin_lo_que_se_sale(i2, l2, px) if CFG.get("papel_media_caida", True) else l2; T = trozos(i2, l2, px); v = np.asarray(notas([q[0] for q in T]), float) if T else np.zeros(1)
        for la_ in (0.42, 0.33) if CFG.get("papel_media_caida", True) else ():      # (25 dic) entre un espejo, una lámpara y la chimenea no queda medio metro libre
            if len(T) and v.max() > 0.6: break
            T_ = trozos(i2, l2, px, lado=la_)
            if T_: v_ = np.asarray(notas([q[0] for q in T_]), float); T, v = (T_, v_) if v_.max() > v.max() else (T, v)
        S[n] = np.sort(v)[::-1]; VI[n] = [(q[1], q[2], float(p)) for q, p in zip(T, v)]; Z[n] = (i2, l2)
    C = [n for n in S if S[n][0] > 0.8]; dudas = [n for n in S if n not in C and len(S[n]) > 1 and S[n][1] > 0.62] if CFG.get("papel_por_ventanas", True) and not C else []      # (26 dic) un damasco oscuro, visto a retales, se queda en 0,76: vale si además se encuentra cada cuánto se repite
    if not C and not dudas: return None
    C = C or dudas
    log("papel pintado: " + ", ".join(f"{n} {S[n][0]:.2f}" for n in S if S[n][0] > 0.4)); me = None; D = {n: sin_luz(*Z[n], px) for n in Z}
    def desde(n, z0):                                                         # la pared, solo de z0 para arriba (abajo puede ir pintada, con su raya)
        l = Z[n][1].copy()
        if z0: l[max(0, l.shape[0] - int(z0 * px)):] = False
        return l
    for n in sorted(C, key=lambda n: -Z[n][1].sum())[:5]:                      # cada cuánto se repite: en la pared donde mejor se ve, y desde la altura desde la que mejor se ve (abajo puede ir pintada)
        for z0 in (0.0, 0.95, 1.25):
            l = desde(n, z0)
            if l.sum() < 0.5 * px * px: continue
            r = cada_cuanto(D[n], l, px)
            if r and (me is None or r[0] > me[0][0]): me = (r, n, l)
            if CFG.get("papel_media_caida", True) and (not r or r[0] < 0.5):
                r2 = a_media_caida(D[n], l, px)
                if r2 and (me is None or r2[0] > me[0][0]): me = ((*r2, True), n, l)
    if CFG.get("papel_por_ventanas", True) and (me is None or me[0][0] < 0.40):      # (26 dic) el cuerpo de la chimenea sale de la pared y en él el dibujo cae en otro sitio: mirada entera no casa consigo misma; a trozos de menos de un metro, sí
        V_ = []
        for n in sorted(C, key=lambda n: -Z[n][1].sum())[:3]:
            for x0 in range(0, max(1, Z[n][1].shape[1] - 60), 12):
                for z0 in (0.95, 1.2):
                    l = desde(n, z0); l[:, :x0] = False; l[:, x0 + 80:] = False; l[:int(0.14 * px)] = False; l = sin_lo_que_se_sale(Z[n][0], l, px)      # sin la moldura del techo
                    if l.sum() < 0.35 * px * px: continue
                    r2 = a_media_caida(sin_luz(Z[n][0], l, px), l, px); r1 = cada_cuanto(sin_luz(Z[n][0], l, px), l, px); V_ += [((*r2, True), n, l)] if r2 else []; V_ += [(r1, n, l)] if r1 else []
        ig = lambda a, b: abs(a[1] - b[1]) < 0.05 * b[1] + 0.005 and abs(a[2] - b[2]) < 0.05 * b[2] + 0.005; V_ = [(q[0][0] + 0.02 * min(4, sum(ig(z[0], q[0]) for z in V_) - 1) + 0.06 * (len(q[0]) > 3), q) for q in V_ if sum(ig(z[0], q[0]) for z in V_) >= 3]      # tiene que salir la misma pieza en tres ventanas; si además casa a media caída, mejor así: hay el doble de repeticiones para quitar lo que no es pared
        if V_:
            q = max(V_, key=lambda q: q[0])[1]
            if q[0][0] > 0.38 and (me is None or q[0][0] > me[0][0]): me = q
    if dudas and (me is None or me[0][0] < 0.38): log("papel pintado: parecía, pero no se ve que nada se repita: no lo es"); return None
    if me is None: log("papel pintado: no se ve cada cuánto se repite: se queda su foto"); return dict(fotos=[n for n in C if np.mean(S[n]) > 0.45])
    media = len(me[0]) > 3; (c, an, al), n0, l0 = me[0][:3], me[1], me[2]; an, al = (an, al) if media else si_van_alternadas(D[n0], l0, *(float(q) for q in (an, al)), px); ey, ex = al * px, an * px; ny, nx = int(round(ey)), int(round(ex)); P = [(D[n0], l0, 0.0, 0.0, ey, ex, 1.0)]; une = (lambda P: juntar_encajando(_dos(P, media), ny, nx, metros=al)) if media else (lambda P: juntar(P, ny, nx)); T, V = une(P); Q = {n0: (0.0, 0.0, ey, ex)}; N_ = {n0: 1.0}
    for v in range(2):                                                        # las demás paredes: si llevan el mismo papel, el dibujo casa en algún sitio; con ellas la pieza sale mejor, y se repite
        P = [(D[n0], l0, 0.0, 0.0, ey, ex, 1.0)]
        for n in Z:
            if n == n0 or Z[n][1].sum() < 0.12 * px * px: continue
            w = Z[n][1].shape[1]; K = []; Q.pop(n, None); N_.pop(n, None)

            def prueba(l, menos):
                if l.sum() > (0.12 if menos < 0.05 else 0.35) * px * px: q = mejor_fase(T, V, D[n], l, ey, ex, (float(Z[n][1].shape[0] - Z[n0][1].shape[0]), 0.09 * px)); K.append((q[0] - menos, q, l))
            [prueba(desde(n, z), 0.03 * k) for k, z in enumerate((0.0, 0.95, 1.25)) if not z or z * px < 0.8 * Z[n][1].shape[0]]
            if w > 180 and (not K or max(q[0] for q in K) < 0.50):            # puede llevarlo solo en un trozo (a un lado de la chimenea)
                for a in range(0, w - 125, 65):
                    for z in (0.95, 1.25): l = desde(n, z).copy(); l[:, :a] = False; l[:, a + 130:] = False; prueba(l, 0.06)
            if not K: continue
            c_, m, l = max(K, key=lambda q: q[0])
            if c_ > (0.10 if S[n][0] > 0.8 else 0.24 if S[n][0] > 0.55 else 0.36 if S[n][0] > 0.35 else 0.46):
                Q[n] = m[1:]; N_[n] = m[0]
                if m[0] > 0.42: P.append((D[n], l, *m[1:], m[0]))             # a la pieza, solo las que casan bien: las movidas la emborronan
        T, V = une(P)
    log(f"papel pintado: la pieza mide {an:.2f} × {al:.2f} m ({c:.2f}{', a media caída' if media else ''}) y va en " + ", ".join(f"{n} ({N_[n]:.2f})" for n in Q)); out = {}
    A = {}
    for n, (y0, x0, a, b) in Q.items():                                       # de lado a lado, por lo que se ve de medio cuerpo para arriba; y luego, ahí, desde qué altura
        z_ = 1.1 if Z[n][1].shape[0] > 1.7 * px else 0.0; u0, u1 = de_donde_a_donde(D[n], Z[n][1], T, y0, x0, a, b, px, z_, vistos=VI[n])
        if u1 - u0 < 0.25: continue
        M_ = Z[n][1].copy(); M_[:, :int(u0 * px)] = False; M_[:, int(u1 * px):] = False; r = empieza(desde_donde(D[n], M_, T, y0, x0, a, b, px))
        if r and r[0] < 0.6 * Z[n][1].shape[0] / px: A[n] = r
        elif S[n][0] < 0.6 and N_[n] < 0.5: continue
        else: A[n] = (0.0, False)
        out[n] = dict(y0=y0 / px, x0=x0 / px, alto=a / px, ancho=b / px, parecido=N_[n], u0=u0, u1=u1)
    vi = sorted((z, N_[n]) for n, (z, seguro) in A.items() if seguro and z > 0.4); co = 0.0      # donde lo de abajo lo tapan los muebles, a la altura a la que empieza en las demás paredes: en una habitación empieza en todas igual
    if vi: co = sum(z * k for z, k in vi if abs(z - vi[len(vi) // 2][0]) < 0.25) / sum(k for z, k in vi if abs(z - vi[len(vi) // 2][0]) < 0.25)
    abajo = sum(1 for z, seguro in A.values() if z < 0.4 and seguro)
    for n, (z, seguro) in A.items(): out[n]["z0"] = 0.0 if not vi or abajo >= len(vi) else round(co - 0.03, 2)
    return dict(ancho=an, alto=al, parecido=c, media=media, paredes=out, pieza=T, vista=V, planos=D, fotos=[n for n in C if n not in out and np.mean(S[n]) > 0.45]) if out else None


def color_de(W, r):
    """el color de fondo de todas las paredes que lo llevan, para devolvérselo a la pieza (que se junta sin luz)"""
    L = []
    for n, q in r["paredes"].items():
        im, li, p = W[n]; m = li.copy(); m[max(0, m.shape[0] - int(q["z0"] * p)):] = False
        if m.sum() > 500: L.append(np.log(im[m][:: max(1, int(m.sum() // 20000))].astype(np.float32) + 8))
    return np.median(np.concatenate(L), 0)


def es_del_papel(r, n, u0, u1, z0, z1, px=100):
    """cuánto casa con el papel ese trozo de la pared: un pájaro del papel, tomado por un cuadro, casa; un cuadro de verdad, no"""
    q = r["paredes"][n]; Z, T = r["planos"][n], r["pieza"]; h, w = Z.shape[:2]; ny, nx = T.shape[:2]; y = np.arange(max(0, int(h - z1 * px)), min(h, int(h - z0 * px))); x = np.arange(max(0, int(u0 * px)), min(w, int(u1 * px)))
    if len(y) < 5 or len(x) < 5: return 0.0
    a = Z[y][:, x]; b = T[((y / px - q["y0"]) % q["alto"] / q["alto"] * ny).astype(int).clip(0, ny - 1)][:, ((x / px - q["x0"]) % q["ancho"] / q["ancho"] * nx).astype(int).clip(0, nx - 1)]; m = np.abs(a).sum(-1) > 0
    return float((a[m] * b[m]).sum() / math.sqrt(max(1e-9, (a[m] ** 2).sum() * (b[m] ** 2).sum()))) if m.sum() > 25 else 0.0


def poner(t, esc, W, cams, nitida=None, pintura=list, notas=None):
    """→ cuántas paredes van con papel. Pone w["papel"] = dict(img, ancho, alto, fu, fz, z0, z1, u0, u1, color)"""
    r = buscar(W, notas, t.log)
    if not r: return 0
    for w in esc["paredes"]:
        if w["nombre"] in r.get("fotos", []): w["papel_foto"] = True
    if not r.get("paredes"): return 0
    base = color_de(W, r); pf = 260; ny, nx = int(round(r["alto"] * pf)), int(round(r["ancho"] * pf)); P = []; H = esc["medidas"]["alto"]
    for n in sorted(r["paredes"], key=lambda n: -W[n][1].sum() * r["paredes"][n]["parecido"])[:4] if nitida else []:      # otra vez, de cerca, en las paredes donde mejor se ve
        q = r["paredes"][n]; i_, m_ = nitida(n, pf); li = np.asarray(Image.fromarray(W[n][1]).resize((i_.shape[1], i_.shape[0]), Image.NEAREST)) & m_; li[max(0, li.shape[0] - int(q["z0"] * pf)):] = False; P.append((sin_luz(i_, li, pf), li, q["y0"] * pf, q["x0"] * pf, q["alto"] * pf, q["ancho"] * pf, q["parecido"]))
    T, V = (juntar_encajando(_dos(P, True), ny, nx, metros=r["alto"]) if r.get("media") else juntar(P, ny, nx)) if P else (None, None)
    if T is None or V.mean() < 0.35: T, V = r["pieza"], r["vista"]
    elif not V.all():                                                         # lo que de cerca no se ve, de la pieza de lejos
        G = np.stack([np.asarray(Image.fromarray(r["pieza"][..., k].astype(np.float32)).resize((nx, ny), Image.BILINEAR)) for k in range(3)], -1); g = np.asarray(Image.fromarray(r["vista"]).resize((nx, ny), Image.NEAREST)); T = np.where(V[..., None], T, G); V = V | g
    # con el mismo arreglo de la luz que una pared pintada
    c0 = np.exp(base) - 8; k = np.array(pintura([int(v) for v in c0]), float) / np.maximum(1.0, c0); I = np.clip((np.exp(tapar(T, V) + base) - 8) * k, 0, 255).astype(np.uint8); f = "papel_pintado.png"
    Image.fromarray(I).save(t.ruta("texturas", f)); c = [int(v) for v in np.median(I.reshape(-1, 3), 0)]; n_ = 0
    for w in esc["paredes"]:
        q = r["paredes"].get(w["nombre"])
        if not q or w.get("alicatado"): continue
        L = math.dist(w["a"], w["b"]); h = W[w["nombre"]][0].shape[0] / W[w["nombre"]][2]; w["papel"] = dict(img=f, ancho=round(float(q["ancho"]), 4), alto=round(float(q["alto"]), 4), fu=round(float(q["x0"]), 4), fz=round(float(h - q["y0"] - q["alto"]), 4), z0=q["z0"], z1=float(H), u0=min(q["u0"], L) if q["u0"] > 0.12 else 0.0, u1=q["u1"] if q["u1"] < L - 0.15 else float(L), color=c); n_ += 1
        im, li, p = W[w["nombre"]]; lo = li.copy(); lo[:max(0, lo.shape[0] - int((q["z0"] - 0.06) * p))] = False
        if q["z0"] > 0.4 and lo.sum() > 0.15 * p * p: k = (im[lo] // 16).astype(int); k = k[:, 0] * 256 + k[:, 1] * 16 + k[:, 2]; b = np.bincount(k); u = [i for i in b.argsort()[::-1][:12] if b[i] > 0.25 * b.max()]; i = max(u, key=lambda i: (i // 256) + (i // 16 % 16) + i % 16); w["color_liso"] = pintura([int(v) for v in np.median(im[lo][k == i], 0)])      # debajo, pintada: el más claro de los colores que más se repiten
        elif q["z0"] <= 0.4 or not w.get("color_liso"): w["color_liso"] = list(c)
        fu = [c for c in w.get("cuadros") or [] if es_del_papel(r, w["nombre"], c["u0"], c["u1"], c["z0"], c["z1"]) > 0.35]
        if fu: w["cuadros"] = [c for c in w["cuadros"] if not any(c is k for k in fu)]; t.log(f"  {w['nombre']}: {len(fu)} cuadro(s) que eran dibujo del papel, fuera")
    t.log(f"papel pintado en {n_} paredes, pieza de {r['ancho']:.2f} × {r['alto']:.2f} m vista al {V.mean():.0%}, color {c}"); return n_


def _corte(E):
    """el camino de arriba abajo por el que dos trozos casan mejor → en cada fila, hasta qué columna es del de la izquierda"""
    C = E.copy()
    for y in range(1, len(C)): p = np.pad(C[y - 1], 1, constant_values=1e9); C[y] += np.minimum(np.minimum(p[:-2], p[1:-1]), p[2:])
    x = int(C[-1].argmin()); S = [x]
    for y in range(len(C) - 2, -1, -1): a = max(0, x - 1); x = a + int(C[y, a:x + 2].argmin()); S.append(x)
    return np.array(S[::-1])


def tejer(Z, li, h, w, px, lado=0.30, semilla=0, prueba=70):
    """un trozo de h × w con el mismo dibujo que se ve en Z donde está libre (li), hecho de sus propios retales, cosidos por donde casan → imagen, o None si no hay bastante a la vista"""
    r = np.random.default_rng(semilla); I = None
    for la in (lado, 0.24, 0.18, 0.14):
        b = max(12, int(la * px)); ii = np.pad(np.cumsum(np.cumsum(li.astype(np.int64), 0), 1), ((1, 0), (1, 0)))
        if Z.shape[0] <= b or Z.shape[1] <= b: continue
        s = ii[b:, b:] - ii[:-b, b:] - ii[b:, :-b] + ii[:-b, :-b]; I = np.argwhere(s > 0.985 * b * b)
        if len(I) > 0.12 * px * px: break
        I = None
    if I is None: return None
    o = max(3, b // 5); st = b - o; ny, nx = int(np.ceil((h - o) / st)), int(np.ceil((w - o) / st)); O = np.zeros((ny * st + o, nx * st + o, 3), np.float32); Z = Z.astype(np.float32)
    for i in range(ny):
        for j in range(nx):
            K = I[r.integers(0, len(I), prueba)]; y, x = i * st, j * st; me = None
            for a, c in K:
                q = Z[a:a + b, c:c + b]; e = 0.0
                if j: e += float(((q[:, :o] - O[y:y + b, x:x + o]) ** 2).mean())
                if i: e += float(((q[:o] - O[y:y + o, x:x + b]) ** 2).mean())
                if me is None or e < me[0]: me = (e, q)
                if not i and not j: break
            q = me[1]; M = np.ones((b, b), bool)
            if j: c = _corte(((q[:, :o] - O[y:y + b, x:x + o]) ** 2).sum(-1)); M[:, :o] &= np.arange(o)[None] >= c[:, None]
            if i: c = _corte(((q[:o] - O[y:y + o, x:x + b]) ** 2).sum(-1).T); M[:o] &= np.arange(o)[:, None] >= c[None]
            O[y:y + b, x:x + b][M] = q[M]
    return O[:h, :w]


def con_retales(t, esc, W, cams, nitida, pintura=list, notas=None, px=200):
    """(29 dic) una pared con dibujo a la que no se le encuentra la pieza se quedaba con su foto cosida de muchas, borrosa y a medias. Lo que se ve, de la foto más nítida; lo que tapan los muebles, tejido con sus propios retales → cuántas"""
    n_ = 0
    for w in esc["paredes"]:
        if w.get("papel") or w.get("color_liso") or w.get("alicatado") or w.get("piedra") or w.get("ladrillo") or w["nombre"] not in W: continue
        im, li, p = W[w["nombre"]]
        if li.sum() < 0.35 * p * p: continue
        i_, m_ = nitida(w["nombre"], px); h, a = i_.shape[:2]; l = np.asarray(Image.fromarray(li).resize((a, h), Image.NEAREST)) & m_
        if l.sum() < 0.30 * px * px: continue
        if notas is None:
            import plantas, verificador
            M_ = verificador._siglip(); notas = lambda L: plantas._por_foto(M_, [Image.fromarray(np.ascontiguousarray(z)) for z in L], QUE)[:, 0]
        la = 0.42; T = trozos(i_, l, px, lado=la, n=14)
        if not T: la = 0.30; T = trozos(i_, l, px, lado=la, n=14)
        q_ = np.asarray(notas([q[0] for q in T]), float) if T else np.zeros(0); v = float(np.mean(np.sort(q_)[-2:])) if T else 0.0; de = np.zeros(l.shape, bool)
        for q, k_ in zip(T, q_):                                              # los retales, solo de donde se ve que es papel (al lado puede haber un espejo, una lámpara o el friso)
            if k_ > max(0.35, 0.6 * v): de[q[3]:q[3] + q[0].shape[0], q[1]:q[2]] = True
        if v < 0.40: t.log(f"  {w['nombre']}: tiene dibujo, pero no parece papel pintado ({v:.2f}): se queda su foto"); continue
        D = sin_luz(i_, l, px); R = tejer(D, l & de, h, a, px)
        if R is None: t.log(f"  {w['nombre']}: papel pintado, pero no hay un retal limpio"); continue
        from scipy import ndimage
        al = np.clip(ndimage.distance_transform_edt(l) / (0.02 * px), 0, 1)[..., None]; k = ndimage.binary_opening(l, iterations=int(0.04 * px)); al = al * np.clip(ndimage.gaussian_filter(k.astype(np.float32), 0.02 * px), 0, 1)[..., None]; R = D * al + R * (1 - al)
        base = np.median(np.log(i_[l].astype(np.float32) + 8) - D[l], 0); c0 = np.exp(base) - 8; g_ = np.array(pintura([int(x) for x in np.clip(c0, 0, 255)]), float) / np.maximum(1.0, c0); I = np.clip((np.exp(R + base) - 8) * g_, 0, 255).astype(np.uint8); f = f"papel_{w['nombre']}.jpg"; Image.fromarray(I).save(t.ruta("texturas", f), quality=93)
        L = math.dist(w["a"], w["b"]); H = float(esc["medidas"]["alto"]); c = [int(x) for x in np.median(I.reshape(-1, 3), 0)]; w["papel"] = dict(img=f, ancho=float(L), alto=H, fu=0.0, fz=0.0, z0=0.0, z1=H, u0=0.0, u1=float(L), color=c); w["color_liso"] = list(c); w.pop("papel_foto", None); n_ += 1; t.log(f"papel pintado en {w['nombre']}, sin pieza que se repita ({v:.2f}): lo visto ({l.mean():.0%}) de la foto más nítida y lo tapado, de sus retales, color {c}")
    return n_
