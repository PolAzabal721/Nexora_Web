"""(24 dic) La planta de verdad de la habitación. El rectángulo de etapa_medidas es a propósito generoso (para no dejar muebles fuera al detectar) y se cuela por
puertas y ventanas: un baño de 2 × 1,5 m se dibujaba de 4,7 × 5,6 m. Aquí se busca el contorno de lados rectos que mejor se apoya en paredes que se ven:
  · la planta se parte en rectángulos con las líneas donde hay pared vista;
  · cada rectángulo gana por lo que la cámara ha visto dentro (espacio recorrido por muchas fotos) y pierde si nadie lo ha visto;
  · cerrar por donde hay pared es gratis, cerrar por donde no la hay cuesta por metro (una puerta cuesta poco; partir la habitación por la mitad, mucho);
  · corte mínimo de grafo = la mejor combinación de todas las posibles."""
import math, numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import maximum_flow, breadth_first_order

D = 0.05                                                                     # rejilla de 5 cm


def _zbuffer(c, X, w=44, h=33):
    """puntos que de verdad se ven desde la foto: nada delante ni en su casilla ni en las vecinas (una pared lisa tiene pocos puntos y se «veía» a través)"""
    u, v, z = c.proyectar(X); ok = (z > 0) & (u >= 0) & (v >= 0) & (u < c.w) & (v < c.h); I = np.where(ok)[0]
    if c.h > c.w: w, h = h, w
    y, x = (v[I] / c.h * h).astype(int), (u[I] / c.w * w).astype(int); m = np.full((h, w), np.inf); np.minimum.at(m, (y, x), z[I]); m = ndimage.minimum_filter(m, 3, mode="nearest"); return I[z[I] < m[y, x] * 1.12 + 0.05 / c.d.get("escala", 1)]


def visto(X, cams, lo, forma, H, n_cams=70, rayos=900, semilla=0):
    """cuántas fotos han mirado A TRAVÉS de cada casilla (espacio libre comprobado) → rejilla de cuentas y número de fotos usadas"""
    r = np.random.default_rng(semilla); Q = X[r.choice(len(X), min(len(X), 160000), replace=False)].astype(np.float64); G, Gb = np.zeros(forma, np.int32), np.zeros(forma, np.int32); sel = cams[:: max(1, len(cams) // n_cams)]
    for c in sel:
        I = _zbuffer(c, Q)
        if len(I) < 40: continue
        P = Q[r.choice(I, min(rayos, len(I)), replace=False)]; O = np.asarray(c.C, float); d = P - O; L = np.hypot(d[:, 0], d[:, 1]); n = int(min(8.0, L.max()) / (0.8 * D)) + 2; t = np.arange(n)[None] * 0.8 * D / np.maximum(L[:, None], 1e-6); ok = t < 1 - 0.06 / np.maximum(L[:, None], 0.06)
        z = O[2] + d[:, 2:3] * t; ok &= (z > 0.12) & (z < H - 0.08); zb = z[ok]; x, y = O[0] + d[:, 0:1] * t, O[1] + d[:, 1:2] * t; i, j = ((x[ok] - lo[0]) / D).astype(int), ((y[ok] - lo[1]) / D).astype(int); m = (i >= 0) & (j >= 0) & (i < forma[0]) & (j < forma[1]) & (x[ok] >= lo[0]) & (y[ok] >= lo[1]); f = np.zeros(forma, bool); f[i[m], j[m]] = True; G += f; m &= zb < 0.85; f = np.zeros(forma, bool); f[i[m], j[m]] = True; Gb += f
    return G, len(sel), Gb


def pared_vista(X, N, eje, lo, forma, H, dz=0.1):
    """para paredes perpendiculares a «eje»: fracción de la altura con puntos de pared en cada casilla, y la posición exacta de esos puntos"""
    m = (np.abs(N[:, eje]) > 0.8) & (X[:, 2] > 0.1) & (X[:, 2] < H - 0.05); P = X[m]; i, j, k = ((P[:, 0] - lo[0]) / D).astype(int), ((P[:, 1] - lo[1]) / D).astype(int), (P[:, 2] / dz).astype(int); nz = int(H / dz) + 1; ok = (i >= 0) & (j >= 0) & (i < forma[0]) & (j < forma[1]); V = np.zeros((*forma, nz), bool); V[i[ok], j[ok], np.minimum(k[ok], nz - 1)] = True
    return V, P[ok]


def lineas(V, P, eje, lo, largo_min=0.35, juntar=True):
    """sitios donde hay pared: picos de «metros de pared alta» a lo largo del eje, afinados con los puntos"""
    U = V if eje == 0 else V.transpose(1, 0, 2); W = U | np.roll(U, 1, 0) | np.roll(U, -1, 0); alto = W.mean(2); arriba = W[:, :, int(W.shape[2] * 0.6):].any(2); m = (np.clip((alto - 0.12) / 0.4, 0, 1) * arriba).sum(1) * D; out = []
    v = m.copy()
    while True:
        i = int(v.argmax())
        if v[i] < largo_min: break
        q = P[np.abs(P[:, eje] - (lo[eje] + (i + 0.5) * D)) < 1.6 * D, eje]; h, e = np.histogram(q, bins=np.arange(lo[eje] + (i - 1.5) * D, lo[eje] + (i + 2.51) * D, 0.01)); h = np.convolve(h, np.ones(3), "same"); x = float(e[int(h.argmax())] + 0.005); out.append((x, float(m[i]), i)); v[max(0, i - 2):i + 3] = 0
    out.sort(); K = np.clip((alto - 0.12) / 0.4, 0, 1) * arriba; j = 1
    while juntar and j < len(out):                                           # (24 dic) una pared un poco torcida salía como dos líneas a 15 cm (una por cada punta): si no hay sitios con las dos a la vez, es la misma
        (x0, m0, i0), (x1, m1, i1) = out[j - 1], out[j]; A, B = K[i0], K[i1]
        if x1 - x0 < 0.115 or x1 - x0 < 0.21 and np.minimum(A, B).sum() < 0.35 * min(A.sum(), B.sum()): out[j - 1:j + 1] = [((x0 * m0 + x1 * m1) / (m0 + m1), m0 + m1, i0 if m0 > m1 else i1)]
        elif x1 - x0 < 0.21 and min(m0, m1) < 0.5 * max(m0, m1): out.pop(j if m0 > m1 else j - 1)   # el grueso de la misma pared (la nube la deja de 10-20 cm)
        else: j += 1
    return [(x, m) for x, m, _ in out]


def _solo_suya(e, V, L, b, l0):
    """(24 dic) dos líneas a 10-15 cm se repartían la misma pared vista y la planta se paraba en la primera: cada trozo de pared cuenta solo para la línea que tiene más cerca"""
    L = np.asarray(L, float); e = e.copy(); n = V.shape[0]
    for l, c in enumerate(b):
        k = [q for q in (c - 2, c - 1, c, c + 1) if 0 <= q < n and int(np.argmin(np.abs(L - (l0 + (q + 0.5) * D)))) == l]; f = min(int(c), n - 1); e[f] = np.clip((V[k].any(0).mean(1) - 0.06) / 0.34, 0, 1) if k else 0
    return e


ENCOGE = 0.07


def _planta(X, N, cams, caja, H, muebles=(), lam=1.0, r=0.16, fuera=0.10, pm=6.0, G_=None, solo_suya=True):
    """→ dict(rects=[(x0, x1, y0, y1)], poligono=[(x, y)…], area, apoyo) o None. muebles: cajas que tienen que quedar dentro si tocan la habitación"""
    mg = 0.35; lo = np.array([caja["x0"] - mg, caja["y0"] - mg]); hi = np.array([caja["x1"] + mg, caja["y1"] + mg]); forma = tuple(np.ceil((hi - lo) / D).astype(int)); C = np.array([c.C for c in cams])
    G, nc, Gb = G_ or visto(X, cams, lo, forma, H); ob = np.clip(G / np.clip(0.35 * np.percentile(G[G > 0], 90) if G.any() else 2, 2.0, 0.12 * nc), 0, 1); Vx, Px = pared_vista(X, N, 0, lo, forma, H); Vy, Py = pared_vista(X, N, 1, lo, forma, H)
    Lx, Ly = [q[0] for q in lineas(Vx, Px, 0, lo)], [q[0] for q in lineas(Vy, Py, 1, lo)]
    for k, L in ((0, Lx), (1, Ly)):                                          # y los bordes de lo visto, por si una pared no se ve
        s = (ob > 0.5).any(1 - k); w = np.where(s)[0]
        for x in ([lo[k] + w[0] * D, lo[k] + (w[-1] + 1) * D] if len(w) else []) + [float(lo[k]), float(hi[k])]:
            if all(abs(x - q) > 0.12 for q in L): L.append(float(x))
        for b in muebles:                                                    # y el borde de los muebles que tocan la pared (detrás de un armario la pared no se ve)
            c, s_ = abs(math.cos(b["yaw"])), abs(math.sin(b["yaw"])); e = (b["sx"] * (c if k == 0 else s_) + b["sy"] * (s_ if k == 0 else c)) / 2; m_ = b["cx"] if k == 0 else b["cy"]
            for x in (m_ - e - 0.01, m_ + e + 0.01):
                if all(abs(x - q) > 0.10 for q in L) and lo[k] < x < hi[k]: L.append(float(x))
        L.sort(); j = 1
        while j < len(L) - 1:                                                # líneas casi juntas (la misma pared con dos picos): una
            if L[j] - L[j - 1] < 0.06: L.pop(j)
            else: j += 1
    nx, ny = len(Lx) - 1, len(Ly) - 1; bx = np.clip(np.round((np.array(Lx) - lo[0]) / D).astype(int), 0, forma[0]); by = np.clip(np.round((np.array(Ly) - lo[1]) / D).astype(int), 0, forma[1])
    F = np.zeros(forma, np.float32)                                          # muebles: cuentan como vistos
    for b in muebles:
        c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); xx, yy = np.meshgrid(lo[0] + (np.arange(forma[0]) + .5) * D, lo[1] + (np.arange(forma[1]) + .5) * D, indexing="ij"); u, v = (xx - b["cx"]) * c + (yy - b["cy"]) * s, -(xx - b["cx"]) * s + (yy - b["cy"]) * c; F[(np.abs(u) < max(0.05, b["sx"] / 2 - ENCOGE)) & (np.abs(v) < max(0.05, b["sy"] / 2 - ENCOGE))] = 1      # (24 dic) sin su borde: un mueble medido 5 cm de más por detrás empujaba la pared (y se perdía la ventana)
    un = ob * r + F * pm - (np.maximum(ob, F) < 0.02) * r * fuera; S = np.pad(un.cumsum(0).cumsum(1), ((1, 0), (1, 0))) * D * D; val = S[bx[1:]][:, by[1:]] - S[bx[:-1]][:, by[1:]] - S[bx[1:]][:, by[:-1]] + S[bx[:-1]][:, by[:-1]]
    ex = np.clip((np.stack([np.roll(Vx, k, 0) for k in (-2, -1, 0, 1)]).any(0).mean(2) - 0.06) / 0.34, 0, 1); ey = np.clip((np.stack([np.roll(Vy, k, 1) for k in (-2, -1, 0, 1)]).any(0).mean(2) - 0.06) / 0.34, 0, 1)
    if solo_suya: ex, ey = _solo_suya(ex, Vx, Lx, bx, lo[0]), _solo_suya(ey.T, Vy.transpose(1, 0, 2), Ly, by, lo[1]).T
    idx = lambda i, j: 2 + i * ny + j; I, J, K = [], [], []; E = 1000.0; tot = 2 + nx * ny
    def arista(a, b, c): I.extend((a, b)); J.extend((b, a)); K.extend((c, c))
    cm = np.zeros((nx, ny)); ci, cj = np.searchsorted(Lx, C[:, 0]) - 1, np.searchsorted(Ly, C[:, 1]) - 1; ok = (ci >= 0) & (ci < nx) & (cj >= 0) & (cj < ny); np.add.at(cm, (ci[ok], cj[ok]), 1 / len(C))
    for i in range(nx):
        for j in range(ny):
            v = val[i, j] + 0.8 * cm[i, j]; I.append(0 if v > 0 else idx(i, j)); J.append(idx(i, j) if v > 0 else 1); K.append(int(min(abs(v), 1e4) * E))
            if i + 1 < nx: arista(idx(i, j), idx(i + 1, j), int(E * lam * D * (1 - ex[min(bx[i + 1], forma[0] - 1), by[j]:by[j + 1]]).sum()))
            if j + 1 < ny: arista(idx(i, j), idx(i, j + 1), int(E * lam * D * (1 - ey[bx[i]:bx[i + 1], min(by[j + 1], forma[1] - 1)]).sum()))
    for i in range(nx):                                                      # el borde del plano también se paga
        for j in (0, ny - 1): I.append(idx(i, j)); J.append(1); K.append(int(E * lam * (Lx[i + 1] - Lx[i])))
    for j in range(ny):
        for i in (0, nx - 1): I.append(idx(i, j)); J.append(1); K.append(int(E * lam * (Ly[j + 1] - Ly[j])))
    A = coo_matrix((np.array(K, np.int64), (I, J)), shape=(tot, tot)).tocsr(); A.data = np.minimum(A.data, 2 ** 30).astype(np.int32); f = maximum_flow(A, 0, 1); R = A - f.flow; R.data = np.maximum(R.data, 0); R.eliminate_zeros(); al = breadth_first_order(R, 0, return_predecessors=False); den = np.zeros(tot, bool); den[al] = True; M = den[2:].reshape(nx, ny)
    lab, n = ndimage.label(M)
    if n > 1: M = lab == 1 + int(np.argmax(ndimage.sum(np.maximum(val, 0) + 0.8 * cm, lab, range(1, n + 1))))
    M = ndimage.binary_fill_holes(M)
    if not M.any(): return None
    return dict(G_=(G, nc, Gb), Px=Px, Py=Py, Vx=Vx, Vy=Vy, Lx=Lx, Ly=Ly, M=M, rects=[(Lx[i], Lx[i + 1], Ly[j], Ly[j + 1]) for i in range(nx) for j in range(ny) if M[i, j]], ob=ob, ex=ex, ey=ey, lo=lo)


def _tramos(P):
    """lados del contorno: (eje, línea, desde, hasta, lado donde queda la habitación, metros de pared vista)"""
    M = np.pad(P["M"], 1); out = []
    for eje, L, L2, e in ((0, P["Lx"], P["Ly"], P["ex"]), (1, P["Ly"], P["Lx"], P["ey"].T)):
        Q = M if eje == 0 else M.T
        for i in range(len(L)):
            j = 0
            while j < len(L2) - 1:
                a, b = Q[i, j + 1], Q[i + 1, j + 1]
                if a == b: j += 1; continue
                k = j
                while k < len(L2) - 1 and Q[i, k + 1] == a and Q[i + 1, k + 1] == b: k += 1
                c = min(e.shape[0] - 1, max(0, int(round((L[i] - P["lo"][eje]) / D)))); w = slice(max(0, int(round((L2[j] - P["lo"][1 - eje]) / D))), int(round((L2[k] - P["lo"][1 - eje]) / D))); out.append((eje, i, j, k, 1 if b else -1, float(e[c, w].sum() * D))); j = k
    return out


def alisar(P, escalon=0.20, hueco=0.45):
    """quita los escalones pequeños (el rebaje de una ventana, el grueso de un marco): de dos líneas a menos de «escalon», manda la que tiene más pared vista"""
    for _ in range(60):
        T = _tramos(P); mejor = None
        for eje, i, j, k, lado, vista in T:
            L = P["Lx"] if eje == 0 else P["Ly"]; L2 = P["Ly"] if eje == 0 else P["Lx"]; M = P["M"] if eje == 0 else P["M"].T; largo = L2[k] - L2[j]
            for e2, i2, j2, k2, lado2, vista2 in T:                          # el tramo vecino, del mismo lado y casi en la misma línea
                if e2 != eje or lado2 != lado or i2 == i or (j2 != k and k2 != j): continue
                d = abs(L[i] - L[i2]); lim = max(escalon, 0.35 if min(largo, L2[k2] - L2[j2]) < hueco else 0)
                if d > lim or (vista, largo) > (vista2, L2[k2] - L2[j2]): continue
                q = (d * largo, eje, i, i2, j, k, lado)
                if mejor is None or q < mejor: mejor = q
        if mejor is None: break
        _, eje, i, i2, j, k, lado = mejor; M = P["M"].copy(); Q = M if eje == 0 else M.T; a, b = min(i, i2), max(i, i2); Q[a:b, j:k] = (i2 < i) if lado > 0 else (i2 > i)
        if not M.any() or ndimage.label(M)[1] != 1: break
        P = dict(P, M=M)
    Lx, Ly, M = P["Lx"], P["Ly"], P["M"]; return dict(P, rects=[(Lx[i], Lx[i + 1], Ly[j], Ly[j + 1]) for i in range(M.shape[0]) for j in range(M.shape[1]) if M[i, j]])


def dentro(P, x, y, m=0.0):
    """¿está (x, y) dentro de la planta, o a menos de m metros?"""
    return any(a - m <= x <= b + m and c - m <= y <= d + m for a, b, c, d in P["rects"])


def _toca(P, b, m):
    """cuánto de la planta del mueble cae en la habitación (o a menos de m)"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); q = np.linspace(-0.5, 0.5, 9); return float(np.mean([dentro(P, b["cx"] + c * u * b["sx"] - s * v * b["sy"], b["cy"] + s * u * b["sx"] + c * v * b["sy"], m) for u in q for v in q]))


def sin_colas(P, C, muebles=(), paso=1.05, largo=0.45):
    """lo que solo se une a la habitación por un paso estrecho (la puerta y el trozo de pasillo que se ve detrás) no es habitación"""
    M = P["M"]; ob = P["ob"]; x, y = P["lo"][0] + (np.arange(ob.shape[0]) + .5) * D, P["lo"][1] + (np.arange(ob.shape[1]) + .5) * D; i, j = np.searchsorted(P["Lx"], x) - 1, np.searchsorted(P["Ly"], y) - 1; oi, oj = (i >= 0) & (i < M.shape[0]), (j >= 0) & (j < M.shape[1]); d = np.zeros(ob.shape, bool); d[np.ix_(oi, oj)] = M[np.ix_(i[oi], j[oj])]
    n = int(paso / D); O = ndimage.binary_opening(np.pad(d, n), np.ones((n, n)))[n:-n, n:-n]
    if O.sum() < 0.55 * d.sum(): return P                                    # habitación estrecha de por sí (un pasillo, un aseo): se deja
    ci, cj = ((C[:, 0] - P["lo"][0]) / D).astype(int), ((C[:, 1] - P["lo"][1]) / D).astype(int); ok = (ci >= 0) & (cj >= 0) & (ci < ob.shape[0]) & (cj < ob.shape[1]); cam = np.zeros(ob.shape); np.add.at(cam, (ci[ok], cj[ok]), 1 / len(C)); mu = np.zeros(ob.shape, bool)
    for b in muebles: a, c = int((b["cx"] - P["lo"][0]) / D), int((b["cy"] - P["lo"][1]) / D); mu[max(0, a - 1):a + 2, max(0, c - 1):c + 2] = True
    lab, k = ndimage.label(O); quitar = np.zeros(ob.shape, bool)
    if k > 1:
        t = ndimage.sum(np.ones_like(cam) * D * D + 8 * cam, lab, range(1, k + 1)); p = int(np.argmax(t)) + 1
        for q in range(1, k + 1):
            z = lab == q
            if q != p and cam[z].sum() < 0.22 and mu[z].sum() < 1: quitar |= z
        O &= ~quitar
    lj = ndimage.distance_transform_edt(~O) * D; lr, kr = ndimage.label(d & ~O)
    for q in range(1, kr + 1):
        z = lr == q
        if lj[z].max() > largo and cam[z].sum() < 0.3 and mu[z].sum() < 1: quitar |= z & (lj > 0.06)
    if not quitar.any(): return P
    N_ = M.copy()
    for u in range(M.shape[0]):
        for w in range(M.shape[1]):
            if M[u, w]: z = np.ix_(oi & (i == u), oj & (j == w)); N_[u, w] = quitar[z].mean() < 0.5 if quitar[z].size else True
    if not N_.any(): return P
    lab, k = ndimage.label(N_); N_ = lab == 1 + int(np.argmax(ndimage.sum(np.outer(np.diff(P["Lx"]), np.diff(P["Ly"])), lab, range(1, k + 1)))); return dict(P, M=N_)


def calidad(P, C):
    """cómo de creíble es una planta: cuánto de lo grabado y de por donde pasó la cámara queda dentro, qué parte del contorno es pared vista y cuánto hay dentro que nadie ha visto"""
    M, ob = P["M"], P["ob"]; T = _tramos(P); per = sum((P["Ly"] if e == 0 else P["Lx"])[k] - (P["Ly"] if e == 0 else P["Lx"])[j] for e, _, j, k, _, _ in T); vista = sum(q[5] for q in T)
    i, j = np.indices(ob.shape); a = np.searchsorted(P["Lx"], P["lo"][0] + (i[:, 0] + .5) * D) - 1, np.searchsorted(P["Ly"], P["lo"][1] + (j[0] + .5) * D) - 1; ok = (a[0] >= 0) & (a[0] < M.shape[0]), (a[1] >= 0) & (a[1] < M.shape[1]); d = np.zeros(ob.shape, bool); d[np.ix_(ok[0], ok[1])] = M[np.ix_(a[0][ok[0]], a[1][ok[1]])]
    bx, by = [np.clip(np.round((np.array(L) - l) / D).astype(int), 0, n) for L, l, n in ((P["Lx"], P["lo"][0], ob.shape[0]), (P["Ly"], P["lo"][1], ob.shape[1]))]; en = 0.0   # metros de pared entera que quedan en medio: señal de que se han juntado dos habitaciones
    for u in range(M.shape[0]):
        for w in range(M.shape[1]):
            if not M[u, w]: continue
            if u + 1 < M.shape[0] and M[u + 1, w]: e = P["ex"][min(bx[u + 1], ob.shape[0] - 1), by[w]:by[w + 1]]; en += float(np.clip(e - 0.5, 0, 0.5).sum() * 2 * D)
            if w + 1 < M.shape[1] and M[u, w + 1]: e = P["ey"][bx[u]:bx[u + 1], min(by[w + 1], ob.shape[1] - 1)]; en += float(np.clip(e - 0.5, 0, 0.5).sum() * 2 * D)
    b = ob > 0.5; q = dict(medio=en / max(0.1, per), grabado=float((d & b).sum() / max(1, b.sum())), camara=float(np.mean([dentro(P, c[0], c[1]) for c in C])), apoyo=float(vista / max(0.1, per)), oscuro=float((d & (ob < 0.05)).sum() / max(1, d.sum())), area=float(d.sum() * D * D)); q["nota"] = q["grabado"] + q["camara"] + 0.9 * q["apoyo"] - 1.1 * q["oscuro"] - 0.9 * q["medio"] - (1.0 if q["area"] < 1.5 else 0.0); return q


def tras_la_pared(X, N, b, C, H=2.6, margen=0.12, lleno=0.6):
    """(24 dic) la caja de un mueble bajo que atraviesa la pared que se ve por encima de él (la chaise longue de 1,1 m medida de 2,1, un metro dentro de la pared: y la pared se apartaba) → la caja cortada por ahí, o None
    si no hace falta. La pared es un plano a lo largo de casi todo el mueble, a varias alturas, y que sigue igual a sus dos lados: si no, es el armario de encima, una balda o lo que haya apoyado. C: dónde estaban las cámaras"""
    if b["z1"] > 1.75 or N is None: return None
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); E = np.array([[c, s], [-s, c]]); ce = np.array([b["cx"], b["cy"]]); z0 = max(b["z1"] + 0.12, 0.7); me = [b["sx"] / 2, b["sy"] / 2]; q = np.abs(X[:, :2] - ce).max(1) < max(me) * 1.5 + 1.0; q &= (X[:, 2] > z0) & (X[:, 2] < H - 0.12); P = X[q]; n = np.asarray(N, float)[q]; n = n / np.maximum(1e-6, np.linalg.norm(n, axis=1, keepdims=True)); D = (P[:, :2] - ce) @ E.T; n = n[:, :2] @ E.T; G = (np.asarray(C, float)[:, :2] - ce) @ E.T; out = dict(b); toca = False
    if len(P) < 80: return None
    for i in (0, 1):
        k = 1 - i; pl = np.abs(n[:, i]) > 0.85; m = pl & (np.abs(D[:, i]) < me[i] + 0.02) & (np.abs(D[:, k]) < me[k])
        if m.sum() < 80: continue
        x, y, z = D[m, i], D[m, k], P[m, 2]; h, e = np.histogram(x, bins=np.arange(-me[i] - 0.04, me[i] + 0.09, 0.04)); h = np.convolve(h, [1, 1, 1], "same"); L = []
        for j in np.argsort(-h)[:6]:
            p = float(e[j] + 0.02); o = np.abs(x - p) < 0.05
            if o.sum() < 80: break
            p = float(np.median(x[o])); an = len(np.unique(np.floor(y[o] / 0.1))) / max(1.0, 2 * me[k] / 0.1); al = len(np.unique(np.floor(z[o] / 0.15))); r = pl & (np.abs(D[:, i] - p) < 0.05); lados = [len(np.unique(np.floor(D[r & (D[:, k] * l > me[k] + 0.05) & (D[:, k] * l < me[k] + 0.55), k] / 0.1))) for l in (-1, 1)]
            if an >= lleno and al >= 3 and min(lados) >= 3: L.append(p)
        for p in L:
            d = 1 if (G[:, i] > p).mean() > 0.5 else -1; fuera = (p + me[i]) if d > 0 else (me[i] - p); queda = 2 * me[i] - fuera
            if (np.sign(G[:, i] - p) == d).mean() < 0.85 or fuera < margen or queda < 0.3: continue      # con cámaras a los dos lados es un tabique, no el borde de la habitación
            a_, b_ = (p, me[i]) if d > 0 else (-me[i], p); v = E[i] * (a_ + b_) / 2; out["cx"], out["cy"] = out["cx"] + float(v[0]), out["cy"] + float(v[1]); out["sx" if i == 0 else "sy"] = float(b_ - a_); toca = True; break
    return out if toca else None


def planta(X, N, cams, caja, H, muebles=(), **kw):
    """primero la habitación sola; luego, otra vez con los muebles que la tocan (un armario hasta el techo parece la pared: tiene que quedar dentro)"""
    C = np.array([c.C for c in cams]); P = G_ = None; mejor = -9.0; rf = None
    for r in ([kw.pop("r")] if "r" in kw else (0.1, 0.16, 0.25, 0.4, 0.6, 0.9, 1.4)):   # un salón grande con huecos sin pared vista necesita más premio: se prueban varios y se queda la planta más creíble
        Q = _planta(X, N, cams, caja, H, r=r, G_=G_, **kw)
        if Q is None: continue
        G_ = Q["G_"]; q = calidad(Q, C)
        if q["nota"] > mejor + (0.04 if P is not None else 0): mejor, P, rf = q["nota"], dict(Q, calidad=q), r   # casi igual de creíbles: la más pequeña (lo que sobra suele ser el pasillo que se ve por la puerta)
    if P is None: return None
    M = [b for b in muebles if _toca(P, b, 0.12) > 0.12 and max(b["sx"], b["sy"]) < 4.5]
    if M: P = _planta(X, N, cams, caja, H, muebles=M, G_=G_, r=rf, **kw) or P
    P = alisar(sin_colas(P, C, M)); return dict(P, calidad=calidad(P, C))


def bloques(P, muebles=(), visto_=0.05, apoyo=0.65, minimo=0.20, dice=lambda m: None):
    """(1 ene, Pol: «detecta una nevera ahí») entre el salón y la cocina de 42444474 hay un bloque macizo de pared, de 1 × 0,75 m; la planta lo dejaba dentro de la habitación y solo se dibujaba suelta la puerta que lleva en un lado.
    Un trozo de la planta en el que nadie ha podido mirar, sin ningún mueble encima y con pared vista en los lados que dan a la habitación, es macizo: fuera"""
    M, ob, lo = P["M"], P["ob"], P["lo"]; n = [np.clip(np.round((np.array(L) - l) / D).astype(int), 0, k) for L, l, k in ((P["Lx"], lo[0], ob.shape[0]), (P["Ly"], lo[1], ob.shape[1]))]; bx, by = n; F = np.zeros(ob.shape, bool)
    xx, yy = np.meshgrid(lo[0] + (np.arange(ob.shape[0]) + .5) * D, lo[1] + (np.arange(ob.shape[1]) + .5) * D, indexing="ij")
    for b in muebles: c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); F |= (np.abs((xx - b["cx"]) * c + (yy - b["cy"]) * s) < b["sx"] / 2) & (np.abs(-(xx - b["cx"]) * s + (yy - b["cy"]) * c) < b["sy"] / 2)
    Lx, Ly = np.array(P["Lx"]), np.array(P["Ly"]); d = np.zeros(ob.shape, bool)
    for i, j in zip(*np.where(M)): d[bx[i]:bx[i + 1], by[j]:by[j + 1]] = True
    U, k = ndimage.label(ndimage.binary_opening(d & ~F & (ob < 2.4 * visto_), np.ones((4, 4)))); N_ = M.copy(); tot = float(np.outer(np.diff(Lx), np.diff(Ly))[M].sum())
    def raya(L, v, e, a, b):                                                  # la línea con más pared vista cerca de v, entre a y b
        c = [(float(np.minimum(1, 2 * e(q)[a:b]).sum()) - 6 * abs(x - v), q) for q, x in enumerate(L) if abs(x - v) < 0.22]; return max(c)[1] if c else None
    for q in range(1, k + 1):
        I, J = np.where(U == q)
        if len(I) * D * D < 0.7 * minimo: continue
        a0, a1, b0, b1 = I.min(), I.max() + 1, J.min(), J.max() + 1; ex_, ey_ = (lambda q: P["ex"][min(bx[q], ob.shape[0] - 1)]), (lambda q: P["ey"][:, min(by[q], ob.shape[1] - 1)])
        u0, u1, w0, w1 = raya(Lx, lo[0] + a0 * D, ex_, b0, b1), raya(Lx, lo[0] + a1 * D, ex_, b0, b1), raya(Ly, lo[1] + b0 * D, ey_, a0, a1), raya(Ly, lo[1] + b1 * D, ey_, a0, a1)
        if None in (u0, u1, w0, w1) or u1 <= u0 or w1 <= w0: continue
        c = np.s_[bx[u0]:bx[u1], by[w0]:by[w1]]; a = float((Lx[u1] - Lx[u0]) * (Ly[w1] - Ly[w0]))
        if a < minimo or a > 0.25 * tot or min(Lx[u1] - Lx[u0], Ly[w1] - Ly[w0]) < 0.2 or (ob[c] < 2.4 * visto_).mean() < 0.65 or F[c].mean() > 0.2: continue
        z = np.zeros(M.shape, bool); z[u0:u1, w0:w1] = True; z &= M
        to = si = 0.0
        for i, j in zip(*np.where(z)):                                        # los lados por los que toca lo que queda de habitación
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                u, w = i + di, j + dj
                if not (0 <= u < M.shape[0] and 0 <= w < M.shape[1]) or not M[u, w] or z[u, w]: continue
                e = P["ex"][min(bx[max(i, u)], ob.shape[0] - 1), by[j]:by[j + 1]] if di else P["ey"][bx[i]:bx[i + 1], min(by[max(j, w)], ob.shape[1] - 1)]; to += len(e) * D; si += float(np.minimum(1, 2 * e).sum()) * D
        ext = ~np.pad(N_, 1); zp = np.pad(z, 1)
        if not (ndimage.binary_dilation(zp) & ext).any():                     # en medio de la habitación no hay bloques sueltos: lo une a la pared un tabique, visto por sus dos caras
            T = []
            for eje, L, e in ((1, Ly, P["ey"]), (0, Lx, P["ex"].T)):
                Z = z if eje else z.T; Q = N_ if eje else N_.T; I, J = np.where(Z); b1_, b2_, L2 = (by, bx, Lx) if eje else (bx, by, Ly)
                for k0 in range(J.min(), J.max() + 1):
                    for k1 in range(k0 + 1, J.max() + 2):
                        if L[k1] - L[k0] > 0.32: break
                        for s_ in (-1, 1):
                            i = (I.min() if s_ < 0 else I.max()) + s_; C_ = []
                            while 0 <= i < Q.shape[0] and Q[i, k0:k1].all(): C_.append(i); i += s_
                            if not C_ or sum(L2[i + 1] - L2[i] for i in C_) > 1.2: continue
                            v = b2_[min(C_)], b2_[max(C_) + 1]; ap = min(float(np.minimum(1, 2 * e[v[0]:v[1], min(b1_[k], e.shape[1] - 1)]).mean()) for k in (k0, k1)) if v[1] > v[0] else 0.0
                            if ap > 0.55: W = np.zeros_like(Z); W[min(C_):max(C_) + 1, k0:k1] = True; T.append((ap, W if eje else W.T))
            if not T: continue
            z = z | max(T, key=lambda q: q[0])[1]
        R = N_ & ~z
        if to < 0.5 or si < apoyo * to or not R.any() or ndimage.label(R)[1] != 1: continue
        N_ = R; MZ = P.setdefault("macizos", []); x = [P["Lx"][v] for v in (np.where(z)[0].min(), np.where(z)[0].max() + 1)]; y = [P["Ly"][v] for v in (np.where(z)[1].min(), np.where(z)[1].max() + 1)]; dice(f"bloque de pared de {x[1] - x[0]:.2f} × {y[1] - y[0]:.2f} m en ({sum(x) / 2:.2f}, {sum(y) / 2:.2f}): nadie lo ha visto por dentro y tiene pared en el {si / to:.0%} de sus lados")
        MZ.append([float(v) for v in (*x, *y)])
    return P if (N_ == M).all() else dict(P, M=N_, rects=[(P["Lx"][i], P["Lx"][i + 1], P["Ly"][j], P["Ly"][j + 1]) for i, j in zip(*np.where(N_))])


def contorno(P):
    """de los rectángulos elegidos al polígono exterior (antihorario), sin vértices sobrantes"""
    Lx, Ly, M = P["Lx"], P["Ly"], np.pad(P["M"], 1); S = {}
    for i in range(1, M.shape[0] - 1):
        for j in range(1, M.shape[1] - 1):
            if not M[i, j]: continue
            x0, x1, y0, y1 = i - 1, i, j - 1, j
            if not M[i, j - 1]: S.setdefault((x0, y0), []).append((x1, y0))
            if not M[i + 1, j]: S.setdefault((x1, y0), []).append((x1, y1))
            if not M[i, j + 1]: S.setdefault((x1, y1), []).append((x0, y1))
            if not M[i - 1, j]: S.setdefault((x0, y1), []).append((x0, y0))
    mejor = []
    while S:
        a = next(iter(S)); R = [a]; p, ant = a, None
        while True:
            L = S[p]; q = L[0] if len(L) == 1 or ant is None else max(L, key=lambda z: (p[0] - ant[0]) * (z[1] - p[1]) - (p[1] - ant[1]) * (z[0] - p[0])); L.remove(q)
            if not L: del S[p]
            ant, p = p, q
            if p == a: break
            R.append(p)
        V = [v for k, v in enumerate(R) if (R[k - 1][0] - v[0]) * (R[(k + 1) % len(R)][1] - v[1]) != (R[k - 1][1] - v[1]) * (R[(k + 1) % len(R)][0] - v[0])]; Q = [(Lx[x], Ly[y]) for x, y in V]; ar = 0.5 * sum(Q[k - 1][0] * Q[k][1] - Q[k][0] * Q[k - 1][1] for k in range(len(Q)))
        if not mejor or ar > mejor[0]: mejor = (ar, Q)
    return [(float(x), float(y)) for x, y in mejor[1]], float(mejor[0])


# ------------------------------------------------------------------ uso en la escena
def _a_su_sitio(P, W, tope=0.12):
    """(24 dic) cada pared, donde de verdad están sus puntos (la línea es la misma para toda la casa; el tramo puede estar unos centímetros más allá)"""
    m_ = []
    for w in W:
        eje = 1 if w["o"] in "ns" else 0; x0 = w["a"][eje]; u0, u1 = sorted((w["a"][1 - eje], w["b"][1 - eje])); Q = P["Py"] if eje == 1 else P["Px"]; Q = Q[(np.abs(Q[:, eje] - x0) < tope + 0.05) & (Q[:, 1 - eje] > u0 + 0.05) & (Q[:, 1 - eje] < u1 - 0.05) & (Q[:, 2] > 0.8)]; m_.append(x0)
        if len(Q) < 40 or w["L"] < 0.3: continue
        k = np.unique(np.c_[((Q[:, eje] - x0) / 0.01).round().astype(int), (Q[:, 1 - eje] / 0.1).astype(int), (Q[:, 2] / 0.1).astype(int)], axis=0); h = np.bincount(k[:, 0] + 40, minlength=81).astype(float); h = np.convolve(h, np.ones(5), "same"); h[:40 - int(tope * 100)] = 0; h[41 + int(tope * 100):] = 0
        if h.max() < 12: continue
        j = int(h.argmax()); s = np.arange(j - 3, j + 4); m_[-1] = x0 + float((s * h[s]).sum() / h[s].sum() - 40) * 0.01
    n = len(W)
    for i, w in enumerate(W):                                                # cada esquina, donde se cruzan las dos paredes que la forman
        for q, j in (("a", (i - 1) % n), ("b", (i + 1) % n)):
            e = 1 if w["o"] in "ns" else 0; w[q][e] = m_[i]
            if (1 if W[j]["o"] in "ns" else 0) != e: w[q][1 - e] = m_[j]
        w["L"] = math.hypot(w["b"][0] - w["a"][0], w["b"][1] - w["a"][1])


def muros(P, ajustar=True):
    """paredes en sentido horario vistas desde arriba (a queda a la izquierda mirando desde dentro), con el nombre de su orientación"""
    Q = contorno(P)[0][::-1]; W = []
    for a, b in zip(Q, Q[1:] + Q[:1]):
        L = math.hypot(b[0] - a[0], b[1] - a[1]); e = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); W.append(dict(a=[a[0], a[1]], b=[b[0], b[1]], L=L, o="n" if e[0] > 0.5 else "s" if e[0] < -0.5 else "e" if e[1] < 0 else "o"))
    if ajustar and "Px" in P: _a_su_sitio(P, W)
    n = {}
    for w in sorted(W, key=lambda w: -w["L"]): n[w["o"]] = n.get(w["o"], 0) + 1; w["nombre"] = "pared_" + w["o"] + (str(n[w["o"]]) if n[w["o"]] > 1 else "")
    return W


def muros_de(Q):
    """los mismos datos que muros(), para una planta cualquiera (con chaflanes): Q, en sentido horario"""
    W, n = [], {}
    for a, b in zip(Q, Q[1:] + Q[:1]):
        L = math.hypot(b[0] - a[0], b[1] - a[1]); e = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); W.append(dict(a=[float(a[0]), float(a[1])], b=[float(b[0]), float(b[1])], L=L, o=("n" if e[0] > 0 else "s") if abs(e[0]) >= abs(e[1]) else "e" if e[1] < 0 else "o", torcida=min(abs(e[0]), abs(e[1])) > 0.05))
    for w in sorted(W, key=lambda w: -w["L"]): n[w["o"]] = n.get(w["o"], 0) + 1; w["nombre"] = "pared_" + w["o"] + (str(n[w["o"]]) if n[w["o"]] > 1 else "")
    return W


def distancia(p, M):
    """metros hasta la pared más cercana; negativo si está fuera de la habitación. M: [[ax, ay, bx, by], …]"""
    M = np.asarray(M, float); a, e = M[:, :2], M[:, 2:] - M[:, :2]; L2 = (e ** 2).sum(1); t = np.clip(((np.asarray(p[:2], float) - a) * e).sum(1) / np.maximum(L2, 1e-9), 0, 1); d = float(np.hypot(*(a + e * t[:, None] - np.asarray(p[:2], float)).T).min())
    x, y = float(p[0]), float(p[1]); c = ((M[:, 1] > y) != (M[:, 3] > y)); xi = M[:, 0] + (y - M[:, 1]) / np.where(np.abs(M[:, 3] - M[:, 1]) < 1e-12, 1e-12, M[:, 3] - M[:, 1]) * (M[:, 2] - M[:, 0]); return d if int((c & (x < xi)).sum()) % 2 else -d


def rayo(p, d, M):
    """metros desde p en la dirección d (unitaria) hasta la primera pared, o 99"""
    mejor = 99.0
    for ax, ay, bx, by in M:
        ex, ey = bx - ax, by - ay; den = d[0] * ey - d[1] * ex
        if abs(den) < 1e-9: continue
        t = ((ax - p[0]) * ey - (ay - p[1]) * ex) / den; u = ((ax - p[0]) * d[1] - (ay - p[1]) * d[0]) / den
        if t > 1e-6 and -1e-6 <= u <= 1 + 1e-6: mejor = min(mejor, t)
    return float(mejor)


def _planta_caja(b): c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); return np.array([[b["cx"] + c * x - s * y, b["cy"] + s * x + c * y] for x in (-b["sx"] / 2, b["sx"] / 2) for y in (-b["sy"] / 2, b["sy"] / 2)])


def meter(b, M, pegar=0.0, holgura=0.004, frente_fijo=False):
    """mueve la caja lo justo para que no se meta en ninguna pared; con «pegar», el mueble que se queda a menos de esa distancia se arrima. → metros movidos.
    frente_fijo (armarios y aparatos): el frente está bien medido y no se mueve; lo que se ajusta es el fondo"""
    total = 0.0
    for _ in range(3):
        mov = 0.0
        for ax, ay, bx, by in M:
            a = np.array([ax, ay]); L = math.hypot(bx - ax, by - ay); e = np.array([(bx - ax) / L, (by - ay) / L]); n = np.array([e[1], -e[0]]); E = _planta_caja(b); u, d = (E - a) @ e, (E - a) @ n; sol = min(L, u.max()) - max(0.0, u.min())
            if sol < max(0.05, 0.12 * (u.max() - u.min())): continue
            if d.min() < holgura - 1e-4 and d.max() > 0.02 and d.max() > -0.8 * d.min(): k = holgura - d.min()
            elif 0 < d.min() < pegar and sol > 0.5 * (u.max() - u.min()): k = holgura - d.min()
            else: continue
            if frente_fijo:
                c_, s_ = math.cos(b["yaw"]), math.sin(b["yaw"]); q = "sx" if abs(c_ * n[0] + s_ * n[1]) > 0.98 else "sy" if abs(-s_ * n[0] + c_ * n[1]) > 0.98 else None
                if q and b[q] - k > max(0.10, 0.55 * b[q]): b[q] = float(b[q] - k); b["cx"], b["cy"] = float(b["cx"] + n[0] * k / 2), float(b["cy"] + n[1] * k / 2); mov += abs(k); continue
            b["cx"], b["cy"] = float(b["cx"] + n[0] * k), float(b["cy"] + n[1] * k); mov += abs(k)
        total += mov; pegar = 0.0
        if mov < 0.003: break
    return total


def vanos(P, W, H):
    """huecos de paso abiertos: donde la cámara ve al otro lado también a la altura de las piernas (por una ventana no) y no hay pared. → {nombre: [dict(u0, u1, z1)]}"""
    G, nc, Gb = P["G_"]; out = {}; f = G.shape
    for w in W:
        a, L = np.array(w["a"]), w["L"]; e = (np.array(w["b"]) - a) / L; n = np.array([e[1], -e[0]]); eje = 1 if abs(e[0]) > 0.5 else 0; V = P["Vy"] if eje == 1 else P["Vx"]; us = np.arange(D / 2, L, D)
        if L < 0.6: continue
        def lee(A, d):
            p = a + np.outer(us, e) + n * d; i, j = ((p[:, 0] - P["lo"][0]) / D).astype(int), ((p[:, 1] - P["lo"][1]) / D).astype(int); ok = (i >= 0) & (j >= 0) & (i < f[0]) & (j < f[1]); q = np.zeros((len(us), *A.shape[2:]), A.dtype); q[ok] = A[i[ok], j[ok]]; return q
        fu, de = np.max([lee(Gb, -d) for d in (0.12, 0.2, 0.3)], 0), np.max([lee(Gb, d) for d in (0.12, 0.2, 0.3)], 0); ocu = np.any([lee(V, d) for d in (-0.08, -0.03, 0.02, 0.07)], 0); baja = ocu[:, 9:17].mean(1); m = (fu >= np.maximum(2, 0.18 * de)) & (baja < 0.25); m = ndimage.binary_opening(ndimage.binary_closing(np.pad(m, 4), np.ones(5)), np.ones(5))[4:-4]; lab, k = ndimage.label(m)
        for q in range(1, k + 1):
            I = np.where(lab == q)[0]; u0, u1 = float(us[I[0]] - D / 2), float(us[I[-1]] + D / 2)
            if not 0.55 <= u1 - u0 <= 4.0: continue
            nz = ocu.shape[1]; sin_dintel = nz <= 22 or float(ocu[I][:, 21:].mean()) < 0.25
            if sin_dintel and max(float(np.any([lee(V, -d + k) for k in (-0.04, 0.0, 0.04)], 0)[I][:, 3:20].mean()) for d in np.arange(0.15, 0.8, 0.05)) > 0.55: continue   # (24 dic) justo detrás hay pared lisa y no hay dintel: es un entrante (junto a una chimenea), no una puerta
            alto = [int(np.argmax(ocu[i, 17:])) + 17 for i in I if ocu[i, 17:].any()]; z1 = float(np.clip(np.median(alto) * 0.1, 1.95, H)) if len(alto) > 0.4 * len(I) else (H if u1 - u0 > 1.3 else 2.05)
            out.setdefault(w["nombre"], []).append(dict(u0=round(u0, 3), u1=round(u1, 3), z1=round(z1, 3)))
    return out


def por_donde_entra(VA, W, cams, H, ancho=0.82):
    """(24 dic) si quien graba atraviesa una pared, ahí hay una puerta, aunque la hoja abierta la tape en la nube. Añade a VA los pasos que falten → cuántos"""
    C = np.array([np.asarray(c.C, float)[:2] for c in cams]); n_ = 0
    for w in W:
        a, L = np.array(w["a"], float), w["L"]; e = (np.array(w["b"], float) - a) / L; d, u = (C - a) @ np.array([e[1], -e[0]]), (C - a) @ e; X = []
        if L < 0.6: continue
        for i in range(len(C) - 1):
            if (d[i] >= 0) == (d[i + 1] >= 0): continue
            k = d[i] / (d[i] - d[i + 1]); uc = float(u[i] + k * (u[i + 1] - u[i]))
            if not -0.05 < uc < L + 0.05 or np.hypot(*(C[i + 1] - C[i])) > 1.0: continue
            f = d[max(0, i - 14):i + 1] if d[i] < 0 else d[i + 1:i + 16]; de = d[i + 1:i + 16] if d[i] < 0 else d[max(0, i - 14):i + 1]
            if f.min() < -0.35 and de.max() > 0.35: X.append(uc)              # de verdad va al otro lado, no es que roce la pared
        if not X: continue
        uc = float(np.median(X))
        if any(q["u0"] - 0.15 < uc < q["u1"] + 0.15 for q in VA.get(w["nombre"], [])): continue
        an = min(ancho, L - 0.06); u0 = float(np.clip(uc - an / 2, 0.03, L - an - 0.03)); VA.setdefault(w["nombre"], []).append(dict(u0=round(u0, 3), u1=round(u0 + an, 3), z1=round(min(2.05, H - 0.1), 3), camara=True)); n_ += 1
    return n_
