"""(26 dic) Cómo está repartida la hoja de una puerta: cuántas filas, de una, dos o tres columnas, y a qué altura. Antes se buscaban por separado las rayas tumbadas (plafones) y lo que no tiene el color de la hoja (cristales), y salían
listones por plafones, o tres cristales de cuatro. Aquí se prueban repartos enteros y se queda el que explica las rayas que se ven, de pie y tumbadas: un listón no tiene rayas a los lados, un plafón y un cristal sí."""
import numpy as np
from scipy import ndimage

CM = 0.01


def rayas(im, vista, px):
    """→ (de pie, tumbadas), a cuadros de un centímetro, la fila 0 abajo: de 0 (nada) a 1"""
    A = np.log(np.asarray(im).astype(np.float32) + 12); h, w = A.shape[:2]; k = CM * px; H, W = int(h / k), int(w / k); out = []
    for eje in (1, 0):
        s = (0.018 * px, 0.004 * px, 0) if eje else (0.004 * px, 0.018 * px, 0); D = np.abs(np.gradient(ndimage.gaussian_filter(A, s), axis=eje)).max(-1); D[~vista] = 0
        D = ndimage.maximum_filter1d(D, max(1, int(round(k))), axis=eje); y = np.clip(h - 1 - ((np.arange(H) + 0.5) * k).astype(int), 0, h - 1); x = np.clip(((np.arange(W) + 0.5) * k).astype(int), 0, w - 1); out.append(D[np.ix_(y, x)])
    ve = vista[np.ix_(np.clip(h - 1 - ((np.arange(H) + 0.5) * k).astype(int), 0, h - 1), np.clip(((np.arange(W) + 0.5) * k).astype(int), 0, w - 1))]
    n = max(0.0035, float(np.median(np.concatenate([z[ve] for z in out])))) if ve.any() else 1.0; return [np.clip(np.log1p(z / n) / np.log1p(7.0) - 0.40, 0, 0.75) / 0.75 for z in out] + [ve]


def _orillas(W, a, o, c, g):
    an = (W - 2 * a - g * (c - 1)) / c; return [(a + o + i * (an + g), a + o + i * (an + g) + an) for i in range(c)] if an >= (9 if c > 1 else 24) else None


def _sentido(im, vista, px, H):
    """con la luz de arriba, la moldura de debajo de un plafón brilla y la de encima queda en sombra → a cada altura, de −1 (oscura) a 1 (clara)"""
    A = np.log(np.asarray(im).astype(np.float32).mean(-1) + 12); h, w = A.shape; m = vista[:, int(.14 * w):int(.86 * w)].astype(np.float32); v = (A[:, int(.14 * w):int(.86 * w)] * m).sum(1) / np.maximum(m.sum(1), 1); r = ndimage.gaussian_filter1d(v - ndimage.median_filter(v, int(.12 * px) | 1), .7); r[m.mean(1) < .5] = 0
    k = CM * px; R = np.array([r[max(0, int(h - (i + 1.5) * k)):max(1, int(h - (i - .5) * k))] for i in range(H)], dtype=object); mx, mn = np.array([x.max() if len(x) else 0 for x in R], float), np.array([x.min() if len(x) else 0 for x in R], float); n = max(.004, 2.5 * float(np.median(np.abs(r)))); return np.clip((mx + mn) / (2 * n), -1, 1)


def repartir(im, vista, px, fila=0.07, tumbada=0.26, umbral=0.16, cubre=0.5, sentido=0.05):
    """→ [(z0, z1, [(u0, u1)…])] de abajo arriba, en metros, y la nota; [] si es lisa o no se ve. Cada fila con sus columnas: arriba un plafón ancho y debajo dos de pie es lo más normal"""
    P, T, ve = rayas(im, vista, px); H, W = P.shape
    if H < 150 or W < 50 or ve.mean() < 0.35: return [], 0.0
    P1, T1 = ndimage.maximum_filter1d(P, 3, axis=1), ndimage.maximum_filter1d(T, 3, axis=0); me = (0.0, []); vz = ve.mean(1) > 0.5; se = _sentido(im, vista, px, H)
    for a in range(6, 21):
        for o in (-4, -2, 0, 2, 4):
            if a + o < 3 or a - o < 3: continue
            OP = [(c, g, C) for c, gs in ((1, (0,)), (2, range(4, 17, 2)), (3, range(4, 13, 2))) for g in gs if (C := _orillas(W, a, o, c, g))]
            if not OP: continue
            AC, CU, LI = [], [], []
            for c, g, C in OP:
                bo = [min(W - 1, max(0, int(round(x)))) for q in C for x in q]; de = np.concatenate([np.arange(int(x0) + 3, int(x1) - 2) for x0, x1 in C]); de = de[(de >= 0) & (de < W)]; fu = np.setdiff1d(np.arange(1, W - 1), np.concatenate([np.arange(int(x0) - 1, int(x1) + 2) for x0, x1 in C]))
                B = np.sort(P1[:, bo], 1); v = 0.4 * B.mean(1) + 0.6 * B[:, :max(1, len(bo) // 2)].mean(1) - 0.45 * P[:, de].mean(1); v = np.where(vz, v - umbral, 0.0); AC.append(np.r_[0, np.cumsum(v)] * CM); CU.append(np.r_[0, np.cumsum((v > -0.02) & vz)]); LI.append(T1[:, de].mean(1) - (0.6 * T1[:, fu].mean(1) if len(fu) else 0))      # la raya, a lo ancho de sus columnas y no de lado a lado
            AC, CU, LI = np.array(AC), np.array(CU), np.array(LI); li = LI.max(0); L = [k for k in range(6, H - 2) if li[k] >= li[max(0, k - 2):k + 3].max() and li[k] > 0.10]; L = np.array(sorted(sorted(L, key=lambda k: -li[k])[:26]))
            if len(L) < 2: continue
            i, j = np.triu_indices(len(L), 1); z0, z1 = L[i], L[j]; ok = (z1 - z0 >= 9) & (z1 - z0 <= 190) & (z0 >= 7); z0, z1, i, j = z0[ok], z1[ok], i[ok], j[ok]
            if not len(z0): continue
            S = AC[:, z1] - AC[:, z0] + tumbada * (LI[:, z0] + LI[:, z1] - 0.62) + sentido * (se[z0] - se[z1]) - fila; ce = int(W / 2 + o); mi = T1[:, max(0, ce - 3):ce + 3].mean(1); la = np.minimum(T1[:, a + o + 4:max(a + o + 5, ce - 8)].mean(1), T1[:, min(W - 2, ce + 8):max(ce + 9, W - a + o - 4)].mean(1)) if W > 2 * a + 26 else mi; ro = (la > 0.35) & (mi < 0.45 * la); S[0] -= 0.08 * (ro[z0].astype(float) + ro[z1])      # una raya partida por el medio es de dos columnas
            de_ = np.zeros(H + 1); de_[L + 1] = np.clip(li[L] - 0.35, 0, 0.65) / 0.65; de_ = np.cumsum(de_); S = S - 0.025 * np.maximum(0, de_[np.maximum(z0, z1 - 4)] - de_[np.minimum(H, z0 + 5)])[None]      # las rayas que se quedan sin explicar dentro de la fila
            S[(CU[:, z1] - CU[:, z0]) < cubre * (z1 - z0)] = -1; q = S.argmax(0); s_ = S.max(0); M = {}
            for k in np.argsort(z1, kind="stable"):
                if s_[k] <= 0: continue
                an = max((M[y] for y in L[:i[k]] if y in M and 3 <= z0[k] - y <= 34), key=lambda x: x[0], default=(0.0, []))
                if s_[k] + an[0] > M.get(z1[k], (0.0,))[0]: M[z1[k]] = (float(s_[k] + an[0]), an[1] + [(int(z0[k]), int(z1[k]), int(q[k]))])
            if not M: continue
            b = max(M.values(), key=lambda x: x[0])
            if b[0] > me[0]: me = (b[0], [(y0 * CM, y1 * CM, [(round(x0 * CM, 3), round(x1 * CM, 3)) for x0, x1 in OP[k][2]]) for y0, y1, k in b[1]])
    return me[1], round(me[0], 3)


def _dentro(A, vista, px, F):
    """cuánto cambia el color de cada fila respecto al de la hoja que tiene al lado: un plafón, casi nada (0,15 como mucho en veinticinco puertas); un cristal, 0,34 o más"""
    h, w = vista.shape; ce = np.zeros((h, w), bool); q = lambda v: int(round(v * px)); k = q(.02)
    for z0, z1, C in F:
        for u0, u1 in C: ce[max(0, h - q(z1) - k):max(0, h - q(z0) + k), max(0, q(u0) - k):q(u1) + k] = True
    ma = vista & ~ce; ma[:, :k] = False; ma[:, w - k:] = False; R = []
    for z0, z1, C in F:
        D = []
        for u0, u1 in C:
            y0, y1 = max(0, h - q(z1 - .025)), max(1, h - q(z0 + .025)); c = (slice(y0, y1), slice(max(0, q(u0 + .025)), max(1, q(u1 - .025)))); a, b = max(0, y0 - q(.10)), min(h, y1 + q(.10)); m = ma[a:b]
            if m.sum() < 60 or vista[c].size < 20 or vista[c].mean() < .35: continue
            D.append(float(np.abs(np.median(A[c][vista[c]], 0) - np.median(A[a:b][m], 0)).max()))
        R.append(float(np.median(D)) if D else 0.0)
    return R


def _iguales(F, otras=()):
    """los cristales de una sola serie son todos iguales y van a la misma distancia: el que salió cortado por un reflejo, como los demás; el que no salió, también; y si al lado había otra raya que casa con la serie, es de ella"""
    if len(F) < 3 or len({len(f[2]) for f in F}) > 1: return F
    F = sorted(F, key=lambda f: f[0]); c = [(a + b) / 2 for a, b, _ in F]; al = [b - a for a, b, _ in F]; T = list(F) + [f for f in otras if not any(f[0] == g[0] and f[1] == g[1] for g in F)]; me = None
    for i in range(len(F)):
        for j in range(i + 1, len(F)):
            if abs(al[i] - al[j]) > 0.15 * max(al[i], al[j]): continue
            h = max(al[i], al[j])
            for k in (1, 2, 3):
                p = (c[j] - c[i]) / k
                if not h + 0.03 < p < 0.62: continue
                pos = lambda f: round(((f[0] + f[1]) / 2 - c[i]) / p); cae = lambda f: min(f[1], c[i] + pos(f) * p + h / 2) - max(f[0], c[i] + pos(f) * p - h / 2) > 0.75 * min(h, f[1] - f[0]); N = sorted({pos(f) for f in T if cae(f)}); mal = sum(not cae(f) for f in F)
                a = b = 0                                                     # seguidos desde los dos de muestra, sin más de un hueco suelto
                while a - 1 in N or a - 2 in N and p * 2 < 1.0: a -= 1 if a - 1 in N else 2
                while b + 1 in N or b + 2 in N and p * 2 < 1.0 or b < k: b += 1 if b + 1 in N or b < k else 2
                n = b - a + 1; hu = sum(x not in N for x in range(a, b + 1)); s = n - 1.2 * hu - 1.0 * mal - 0.25 * k
                if hu <= 1 and mal == 0 and n >= 3 and (me is None or s > me[0]): me = (s, p, c[i], h, a, b, F[i][2] if al[i] >= al[j] else F[j][2])
    if me is None: return F
    _, p, o, h, a, b, C = me; return [(round(o + k * p - h / 2, 3), round(o + k * p + h / 2, 3), C) for k in range(a, b + 1)]


def _juntar(G, D, A, vista, px, marco):
    """dos cristales sin listón entre medias son uno (un dibujo al ácido, un reflejo): lo que hay entre los dos no se parece a la hoja más que ellos. D: cuánto se aparta cada uno del color de la hoja"""
    h = vista.shape[0]; R = []
    for f, d in sorted(zip(G, D), key=lambda q: q[0][0]):
        if R and f[0] - R[-1][0][1] < 0.10 and len(f[2]) == len(R[-1][0][2]):
            a = R[-1][0]; u0, u1 = f[2][0]; y = slice(max(0, int(h - (f[0] + .02) * px)), max(1, int(h - (a[1] - .02) * px))); x = slice(max(0, int((u0 + .03) * px)), int((u1 - .03) * px)); z = np.abs(np.median(A[y, x], 1) - marco).max(-1)
            if len(z) > 4 and vista[y, x].mean() > 0.5 and np.sort(ndimage.uniform_filter1d(z, 3))[: max(1, len(z) // 8)].mean() > 0.8 * min(d, R[-1][1]): R[-1] = ((a[0], f[1], f[2] if f[1] - f[0] > a[1] - a[0] else a[2]), max(d, R[-1][1])); continue
        R.append((f, d))
    return [f for f, _ in R], [d for _, d in R]


def _crecer(G, A, T, vista, px, marco, lu, H):
    """un cristal al que le falta un trozo: llega hasta otra raya que haya a menos de doce centímetros, si hasta allí nada tiene el color de la hoja"""
    h = vista.shape[0]; G = sorted(G, key=lambda f: f[0]); R = []; T1 = ndimage.maximum_filter1d(T, 3, axis=0)
    for i, (z0, z1, C) in enumerate(G):
        X = np.concatenate([np.arange(max(0, int((u0 + .03) * px)), int((u1 - .03) * px)) for u0, u1 in C]); X1 = np.unique((X / px / CM).astype(int)); X1 = X1[X1 < T1.shape[1]]
        def d(z): y = min(h - 1, max(0, int(h - z * px))); return float(np.abs(np.median(A[max(0, y - 1):y + 2][:, X], (0, 1)) - marco).max()) if vista[y, X].mean() > 0.5 else 0.0
        def sigue(z, sg, tope):
            me = z
            for k in range(1, 13):
                z_ = z + sg * k * CM
                if (tope - z_) * sg < 0 or k > 1 and d(z_ - sg * CM) < 0.5 * lu: break
                if k > 2 and 0 <= int(z_ / CM) < len(T1) and T1[int(z_ / CM), X1].mean() > 0.5: me = z_
            return me
        R.append((round(sigue(z0, -1, G[i - 1][1] + .04 if i else .08), 3), round(sigue(z1, 1, G[i + 1][0] - .04 if i + 1 < len(G) else H - .06), 3), C))
    return R


def hoja(im, vista, px, estilo):
    """→ (cristales, plafones), cada uno [[u0, u1, z0, z1]] en metros, o None si aquí no se ve un reparto claro (y vale el de antes)"""
    F, n = repartir(im, vista, px); H, W = vista.shape[0] / px, vista.shape[1] / px
    if not F or estilo == "lisa": return None
    A = np.log(np.asarray(im).astype(np.float32) + 12); D = _dentro(A, vista, px, F); luz = estilo in ("media", "cristalera"); V = [luz and d > 0.28 for d in D]; K = []
    for i, (f, d, v) in enumerate(zip(F, D, V)):
        if not v and f[1] - f[0] < 0.17 and d < 0.17 and any(V): continue     # el listón de entre dos cristales
        K.append((f, v))
    G, L = [f for f, v in K if v], [f for f, v in K if not v]
    if luz:
        if not G or n < 0.4: return None
        z = min(f[0] for f in G); G = [f for f, v in K if v or f[0] > z]; de = {id(f): d for f, d in zip(F, D)}; L = [f for f in L if f[1] < z]      # encima de un cristal no hay plafones: es más cristal, con un reflejo
        ce = np.zeros(vista.shape, bool); h_ = vista.shape[0]
        for z0, z1, C in F: ce[max(0, int(h_ - (z1 + .02) * px)):max(0, int(h_ - (z0 - .02) * px)), max(0, int((C[0][0] - .02) * px)):int((C[-1][1] + .02) * px)] = True
        ma = vista & ~ce
        if ma.sum() > 200: mc = np.median(A[ma], 0); G, dg = _juntar(G, [de[id(f)] for f in G], A, vista, px, mc); G = _crecer(G, A, rayas(im, vista, px)[1], vista, px, mc, max(dg), H)
        G = _iguales(G, [f for f in F if len(f[2]) == len(G[0][2])])
        if len(G) > 6: return None
        if sum((f[1] - f[0]) * sum(b - a for a, b in f[2]) for f in G) < 0.10 * W * H: return None
        z = min(f[0] for f in G); L = [f for f in L if f[1] < z + 0.02]
        if not L and z > 0.62: L = [(0.17, round(z - 0.13, 3), F[0][2] if len(F[0][2]) < 3 else G[0][2])]      # debajo de los cristales, un plafón
    else:
        if n < 0.3: return None
        ab, ar = min(f[0] for f in L), max(f[1] for f in L)
        if H - ar > 0.45:                                                     # por arriba no se vio: sigue como lo de debajo
            C = L[-1][2]; L = L + ([(round(ar + 0.14, 3), round(H - 0.12, 3), C)] if H - ar < 1.0 else [(round(ar + 0.14, 3), round(ar + 0.14 + 0.72 * (H - ar - 0.26), 3), C), (round(ar + 0.24 + 0.72 * (H - ar - 0.26), 3), round(H - 0.12, 3), C)])
        if ab > 0.62:
            C = L[0][2]; C = C if len(C) > 1 or ab < 1.0 else _dos(C); L = ([(0.18, round(ab - 0.14, 3), C)] if ab < 1.15 else [(0.18, round(0.18 + 0.42 * (ab - 0.44), 3), C), (round(0.30 + 0.42 * (ab - 0.44), 3), round(ab - 0.12, 3), C)]) + L
        if len(L) == 1 and L[0][1] - L[0][0] > 1.2 or len(L) > 4: return [], tipicos(W, H)
    f = lambda R: [[a, b, round(z0, 3), round(z1, 3)] for z0, z1, C in R for a, b in C]; return f(G), f(L)


def _dos(C): (a, b), m = C[0], (C[0][0] + C[0][1]) / 2; return [(a, round(m - 0.05, 3)), (round(m + 0.05, 3), b)]


def tipicos(W, H):
    """una puerta de plafones a la que no se le ven bien: dos cortos abajo y dos largos arriba, la más corriente"""
    a, g = 0.115 if W > 0.7 else 0.10, 0.05; return [[round(u0, 3), round(u1, 3), round(z0, 3), round(z1, 3)] for z0, z1 in ((0.20, 0.38 * H), (0.38 * H + 0.17, H - 0.12)) for u0, u1 in ((a, W / 2 - g), (W / 2 + g, W - a))]
