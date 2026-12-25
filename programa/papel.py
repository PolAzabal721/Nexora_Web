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
    return [(im[y:y + l, x:x + lw], x, x + lw) for y, x in out]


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


def buscar(W, notas=None, log=lambda m: None):
    """W: {pared: (imagen enderezada, dónde está libre, px)} → None, o dict(ancho, alto, parecido, paredes={pared: (y0, x0, ey, ex) en puntos de su imagen}, pieza y vista en casillas de 1 cm, fotos=[las que llevan papel pero sin pieza])"""
    if notas is None:
        import plantas, verificador
        M_ = verificador._siglip(); notas = lambda L: plantas._por_foto(M_, [Image.fromarray(np.ascontiguousarray(z)) for z in L], QUE)[:, 0]
    S, Z, VI, px = {}, {}, {}, 100
    from scipy import ndimage
    for n, (im, li, p) in W.items():
        if li.sum() < 0.12 * p * p: continue
        f = px / p; i2 = np.asarray(Image.fromarray(im).resize((max(4, round(im.shape[1] * f)), max(4, round(im.shape[0] * f))), Image.BOX)); l2 = ndimage.binary_erosion(np.asarray(Image.fromarray(li).resize((i2.shape[1], i2.shape[0]), Image.NEAREST)), iterations=2); T = trozos(i2, l2, px); v = np.asarray(notas([q[0] for q in T]), float) if T else np.zeros(1); S[n] = np.sort(v)[::-1]; VI[n] = [(q[1], q[2], float(p)) for q, p in zip(T, v)]; Z[n] = (i2, l2)
    C = [n for n in S if S[n][0] > 0.8]
    if not C: return None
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
    if me is None: log("papel pintado: no se ve cada cuánto se repite: se queda su foto"); return dict(fotos=[n for n in C if np.mean(S[n]) > 0.45])
    (c, an, al), n0, l0 = me; ey, ex = al * px, an * px; ny, nx = int(round(ey)), int(round(ex)); P = [(D[n0], l0, 0.0, 0.0, ey, ex, 1.0)]; T, V = juntar(P, ny, nx); Q = {n0: (0.0, 0.0, ey, ex)}; N_ = {n0: 1.0}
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
        T, V = juntar(P, ny, nx)
    log(f"papel pintado: la pieza mide {an:.2f} × {al:.2f} m ({c:.2f}) y va en " + ", ".join(f"{n} ({N_[n]:.2f})" for n in Q)); out = {}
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
    return dict(ancho=an, alto=al, parecido=c, paredes=out, pieza=T, vista=V, planos=D, fotos=[n for n in C if n not in out and np.mean(S[n]) > 0.45]) if out else None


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
    T, V = juntar(P, ny, nx) if P else (None, None)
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
