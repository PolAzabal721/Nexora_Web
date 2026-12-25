"""(25 dic) Techos que no son planos: buhardillas, a dos aguas o con un agua sola. Se dibujaban todos planos y a la altura que más se repetía: un dormitorio de ático con el techo a 40° sobre las camas salía como una caja,
y un salón con el techo hasta 3,8 m, a 2,7. En la nube se ve sin dudar: los puntos que miran hacia abajo caen en planos grandes. Se buscan esos planos, se reparte la planta entre ellos y se guarda el techo hecho una malla
(esc["techo_inclinado"]); lo usa constructor_blender.py, que sube las paredes hasta lo más alto y deja que el techo las tape."""
import math
import numpy as np
from scipy import ndimage

CELDA = 0.05


def _dentro(P, Q):
    """¿qué puntos P (n,2) caen dentro del polígono Q?"""
    x, y = P[:, 0], P[:, 1]; d = np.zeros(len(P), bool); n = len(Q)
    for i in range(n):
        (x0, y0), (x1, y1) = Q[i], Q[(i + 1) % n]
        if y0 == y1: continue
        d ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return d


def planta(paredes):
    """las esquinas de la habitación, en orden, siguiendo las paredes de una a otra"""
    Q = []
    for w in paredes:
        for p in (w["a"], w["b"]):
            if not Q or math.hypot(Q[-1][0] - p[0], Q[-1][1] - p[1]) > 0.02: Q.append((float(p[0]), float(p[1])))
    if len(Q) > 2 and math.hypot(Q[0][0] - Q[-1][0], Q[0][1] - Q[-1][1]) < 0.02: Q.pop()
    return Q


def planos(X, N, minimo=0.8, tope=10, semilla=0):
    """los planos grandes que miran hacia abajo → [dict(n (hacia abajo), d (n·x = d), grados (0: plano), area, pts)] de más grande a menos. X, N: puntos de la habitación por encima de un metro"""
    r = np.random.default_rng(semilla); m = (N[:, 2] < -0.25) & (X[:, 2] > 0.9) & ~((N[:, 2] < -0.94) & (X[:, 2] < 1.95)); i0 = np.flatnonzero(m); L = []      # (lo de debajo de una mesa o de un mueble colgado no es techo)
    if len(i0) > 90000: i0 = np.sort(r.choice(i0, 90000, replace=False))
    X, N = X[i0].astype(np.float64), N[i0].astype(np.float64); libre = np.ones(len(X), bool)
    while len(L) < tope and libre.sum() > 400:
        j = np.flatnonzero(libre); s = j if len(j) < 9000 else r.choice(j, 9000, replace=False); A, B = X[s], N[s]; mejor = (0, None)
        for k in r.choice(len(s), min(260, len(s)), replace=False):
            v = int(((B @ B[k] > 0.97) & (np.abs((A - A[k]) @ B[k]) < 0.05)).sum())
            if v > mejor[0]: mejor = (v, k)
        if mejor[1] is None or mejor[0] < 40: break
        n, d = B[mejor[1]], float(B[mejor[1]] @ A[mejor[1]])
        for tol in (0.07, 0.05, 0.04, 0.035):                                 # se ajusta a los suyos, cada vez más fino
            q = j[(np.abs(X[j] @ n - d) < tol) & (N[j] @ n > 0.94)]
            if len(q) < 60: break
            c = X[q].mean(0); _, _, V = np.linalg.svd((X[q] - c)[:: max(1, len(q) // 6000)], full_matrices=False); n = V[2] if V[2] @ n > 0 else -V[2]; d = float(n @ c)
        q = j[(np.abs(X[j] @ n - d) < 0.05) & (N[j] @ n > 0.90)]; cerca = j[(np.abs(X[j] @ n - d) < 0.08) & (N[j] @ n > 0.80)]; libre[cerca] = False; libre[q] = False
        if len(q) < 60: libre[s[mejor[1]]] = False; continue
        u = np.cross(n, [0, 0, 1.0]); u = np.array([1.0, 0, 0]) if np.linalg.norm(u) < 0.05 else u / np.linalg.norm(u); w = np.cross(n, u); C, k = np.unique(np.floor(np.c_[X[q] @ u, X[q] @ w] / 0.10).astype(int), axis=0, return_counts=True); area = 0.01 * float((k >= 2).sum())
        if area < minimo:
            if area < 0.3 * minimo: break
            continue
        L.append(dict(n=n, d=d, grados=float(np.degrees(np.arccos(np.clip(-n[2], -1, 1)))), area=area, pts=i0[q]))
    return sorted(L, key=lambda p: -p["area"])


def altura(p, x, y): return (p["d"] - p["n"][0] * x - p["n"][1] * y) / p["n"][2]


def sin_repetir(P, X, junto=0.22):
    """la nube sale a veces doble (el móvil se descoloca unos centímetros entre una pasada y otra): dos planos paralelos y pegados son el mismo techo; se queda el grande"""
    L = []
    for p in P:
        c = np.median(X[p["pts"]], 0); q = next((q for q in L if p["n"] @ q["n"] > 0.985 and abs(float(p["n"] @ c) - p["d"]) < 1 and abs(float(q["n"] @ c) - q["d"]) < junto), None)
        if q is None: L.append(p)
        elif p["area"] > 0.8 * q["area"]: k = q["area"] / (p["area"] + q["area"]); q["d"] = k * q["d"] + (1 - k) * (float(p["d"]) + float((q["n"] - p["n"]) @ c)); q["pts"] = np.r_[q["pts"], p["pts"]]      # casi iguales de grandes: por en medio
        else: q["pts"] = np.r_[q["pts"], p["pts"]]
    return L


def nada_encima(p, X, minimo=0.20):
    """un techo no tiene habitación por encima: si en su sitio hay muchos puntos más arriba, es otra cosa (la panza de una escalera, una estantería, un toldo)"""
    q = X[p["pts"]]; lo, hi = q[:, :2].min(0), q[:, :2].max(0); m = ((X[:, :2] > lo) & (X[:, :2] < hi)).all(1); Y = X[m]; T = np.unique(np.floor(q[:, :2] / 0.10).astype(int), axis=0); a = {tuple(v) for v in T}; c = np.floor(Y[:, :2] / 0.10).astype(int); en = np.fromiter((tuple(v) in a for v in c), bool, len(c)); Y = Y[en]
    if len(Y) < 50: return True
    h = altura(p, Y[:, 0], Y[:, 1]); mas = Y[:, 2] > h + 0.35; K = np.unique(c[en][mas], axis=0); return len(K) < minimo * len(T)


def repartir(P, X, Q, H, celda=CELDA):
    """de qué plano es el techo en cada casilla de la planta Q → (etiquetas (−1 fuera), x0, y0). Donde no se ve, el plano del vecino más cercano"""
    Q = np.array(Q); x0, y0 = Q.min(0); nx, ny = (np.ceil((Q.max(0) - Q.min(0)) / celda)).astype(int); gx, gy = x0 + (np.arange(nx) + 0.5) * celda, y0 + (np.arange(ny) + 0.5) * celda; GX, GY = np.meshgrid(gx, gy); den = _dentro(np.c_[GX.ravel(), GY.ravel()], [tuple(q) for q in Q]).reshape(ny, nx); K = []
    for p in P:
        q = X[p["pts"]]; i, j = ((q[:, 0] - x0) / celda).astype(int), ((q[:, 1] - y0) / celda).astype(int); k = (i >= 0) & (j >= 0) & (i < nx) & (j < ny); a = np.zeros((ny, nx), np.float32); np.add.at(a, (j[k], i[k]), 1.0); K.append(ndimage.uniform_filter(a, 5) * 25)
    K = np.array(K); et = np.where(K.max(0) >= 2.0, K.argmax(0), -1); et[~den] = -1
    if (et >= 0).sum() < 20: return None
    for k in range(len(P)):                                                   # motas sueltas de un plano dentro de otro: fuera
        l, n = ndimage.label(et == k)
        if n: t = ndimage.sum(et == k, l, range(1, n + 1)); et[np.isin(l, 1 + np.flatnonzero(t * celda ** 2 < 0.10))] = -1
    vis = et >= 0; i = ndimage.distance_transform_edt(~vis, return_distances=False, return_indices=True); et = np.where(den, et[i[0], i[1]], -1); Z = np.array([altura(p, GX, GY) for p in P])
    for _ in range(40):                                                       # la raya entre dos planos que se cortan: justo donde se cortan (el más bajo de los dos)
        c = et.copy()
        for ey, ex in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            v = np.roll(et, (ey, ex), (0, 1)); m = den & (v >= 0) & (v != et) & (et >= 0) & ~vis; zz = np.take_along_axis(Z, np.maximum(et, 0)[None], 0)[0]; zv = np.take_along_axis(Z, np.maximum(v, 0)[None], 0)[0]; m &= (zv < zz - 0.005) & (zz - zv < 0.45); c[m] = v[m]
        if (c == et).all(): break
        et = c
    return et, float(x0), float(y0)


def aristas(P, et, x0, y0, celda=CELDA, banda=0.14, lejos=0.27):
    """(25 dic) donde se juntan dos aguas, la raya va justo por donde se cortan los dos planos: con las casillas a ojo salía a dientes. → (etiquetas corregidas, {casilla (j, i): [(plano, trozo de la casilla)]} de las que cruza una raya, parejas que se juntan)"""
    et = et.copy(); ny, nx = et.shape; gx, gy = x0 + (np.arange(nx) + 0.5) * celda, y0 + (np.arange(ny) + 0.5) * celda; GX, GY = np.meshgrid(gx, gy); pares = set(); R = {}
    for A, B in ((et[:, :-1], et[:, 1:]), (et[:-1], et[1:])): m = (A >= 0) & (B >= 0) & (A != B); pares |= {tuple(sorted(q)) for q in zip(A[m].tolist(), B[m].tolist())}
    if not pares: return et, {}, R
    n = int(et.max()) + 1; E = np.array([et == k for k in range(n)]); C = np.array([ndimage.binary_dilation(e, iterations=9) if e.any() else e for e in E]); Z = np.array([altura(P[k], GX, GY) for k in range(n)])
    for a, b in sorted(pares):
        D = Z[a] - Z[b]; m = C[a] & C[b] & (E[a] | E[b]); toca = ndimage.binary_dilation(E[a]) & E[b] | ndimage.binary_dilation(E[b]) & E[a]
        if m.sum() < 12 or np.median(np.abs(D[toca])) > banda: continue        # no se cortan ahí: es un salto (un dintel, una claraboya)
        bajo = float(np.where(E[a][m], D[m] < 0, D[m] > 0).mean())
        if max(bajo, 1 - bajo) >= 0.72: R[(a, b)] = bajo >= 0.5                # ¿manda el más bajo (una cumbrera, un alero) o el más alto (una limahoya)?
    if not R: return et, {}, R
    def cual(S, x, y):
        """de los planos S que hay alrededor, cuál es el techo en ese punto: entre los que se juntan hacia dentro, el más alto; entre lo demás, el más bajo"""
        G_ = [];
        for k in S:
            g_ = next((q for q in G_ if any(R.get(tuple(sorted((k, z)))) is False for z in q)), None)
            g_.append(k) if g_ else G_.append([k])
        return min((max((float(altura(P[k], x, y)), k) for k in q) for q in G_))[1]
    cortes = {}; dentro_ = np.zeros((ny, nx), bool); nueva = et.copy(); SS = {}
    for j, i in zip(*np.nonzero((et >= 0) & (C.sum(0) > 1))):
        S = [k for k in range(n) if C[k, j, i]]; e = int(et[j, i]); S = [k for k in S if k == e or tuple(sorted((k, e))) in R]
        if len(S) < 2 or any((a, b) not in R for q, a in enumerate(S) for b in S[q + 1:]): continue
        k = cual(S, gx[i], gy[j]); SS[(j, i)] = S
        if k != e and abs(Z[k, j, i] - Z[e, j, i]) < lejos: nueva[j, i] = k
    for (j, i), S in SS.items():
        xa, xb, ya, yb = x0 + i * celda, x0 + (i + 1) * celda, y0 + j * celda, y0 + (j + 1) * celda; Q = [(xa, ya), (xa, yb), (xb, yb), (xb, ya)]; e = int(nueva[j, i]); L = {cual(S, *q) for q in Q} | {e}
        if len(L) < 2 or max(abs(float(altura(P[k], gx[i], gy[j])) - Z[e, j, i]) for k in L) > lejos: continue
        if len(L) == 2:
            a, b = sorted(L); sg = 1 if R[(a, b)] else -1; f = lambda p: float(altura(P[a], *p) - altura(P[b], *p)) * sg; T = [(a, _medio(Q, f)), (b, _medio(Q, lambda p: -f(p)))]
        else:                                                                 # tres aguas en la misma casilla: a trocitos de un centímetro
            h = celda / 5; T = [(cual(S, xa + (u + .5) * h, ya + (v + .5) * h), [(xa + u * h, ya + v * h), (xa + u * h, ya + (v + 1) * h), (xa + (u + 1) * h, ya + (v + 1) * h), (xa + (u + 1) * h, ya + v * h)]) for u in range(5) for v in range(5)]
        T = [(k, q) for k, q in T if len(q) >= 3 and abs(sum(u[0] * v[1] - v[0] * u[1] for u, v in zip(q, q[1:] + q[:1]))) > 1e-7]
        if len(T) > 1: cortes[(int(j), int(i))] = T
    return nueva, cortes, R


def _medio(Q, f):
    """el trozo del polígono Q donde f ≤ 0 (f, una recta)"""
    out = []
    for p, q in zip(Q, Q[1:] + Q[:1]):
        a, b = f(p), f(q)
        if a <= 0: out.append(p)
        if a * b < 0: k = a / (a - b); out.append((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
    return out


def malla(P, et, x0, y0, celda=CELDA, escalon=0.04):
    """el techo como malla: una tira por cada tramo de casillas del mismo plano en una fila, y un paño de pie donde un plano da un salto con el de al lado → (vértices, caras, plano de cada cara)"""
    V, F, M = [], [], []; et, cortes, juntas = aristas(P, et, x0, y0, celda); ny, nx = et.shape; z = lambda k, x, y: float(altura(P[k], x, y))
    def cara(q, k): i = len(V); V.extend([[round(float(v), 4) for v in p] for p in q]); F.append(list(range(i, i + len(q)))); M.append(int(k))
    for T in cortes.values():                                                 # las casillas que cruza una raya, partidas por ella
        for k, q in T: cara([(*p, z(k, *p)) for p in q], k)
    et = et.copy(); entera = et.copy()
    for (j, i) in cortes: et[j, i] = -2                                       # (ya puestas)
    filas = []
    for j in range(ny):                                                       # tramos de la fila, juntados con los de abajo si son iguales
        a = 0; T = []
        while a < nx:
            k = et[j, a]; b = a
            while b < nx and et[j, b] == k: b += 1
            if k >= 0: T.append((a, b, int(k)))
            a = b
        filas.append(T)
    abiertos = {}
    for j in range(ny + 1):
        T = set(filas[j]) if j < ny else set()
        for t in list(abiertos):
            if t not in T:
                a, b, k = t; j0 = abiertos.pop(t); xa, xb, ya, yb = x0 + a * celda, x0 + b * celda, y0 + j0 * celda, y0 + j * celda; cara([(xa, ya, z(k, xa, ya)), (xa, yb, z(k, xa, yb)), (xb, yb, z(k, xb, yb)), (xb, ya, z(k, xb, ya))], k)
        for t in T: abiertos.setdefault(t, j)
    et = entera
    for eje in (0, 1):                                                        # los saltos entre un plano y otro
        A, B = (et[:, :-1], et[:, 1:]) if eje == 0 else (et[:-1], et[1:]); D = (A >= 0) & (B >= 0) & (A != B)
        for j, i in zip(*np.nonzero(D)):
            ka, kb = int(A[j, i]), int(B[j, i])
            if tuple(sorted((ka, kb))) in juntas and ((j, i) in cortes or ((j, i + 1) if eje == 0 else (j + 1, i)) in cortes): continue      # ahí la raya ya va cortada
            if eje == 0: x = x0 + (i + 1) * celda; p, q = (x, y0 + j * celda), (x, y0 + (j + 1) * celda)
            else: y = y0 + (j + 1) * celda; p, q = (x0 + i * celda, y), (x0 + (i + 1) * celda, y)
            h = [z(k, *w) for k in (ka, kb) for w in (p, q)]
            if max(abs(h[0] - h[2]), abs(h[1] - h[3])) > escalon: alto = ka if h[0] + h[1] > h[2] + h[3] else kb; cara([(*p, h[0]), (*q, h[1]), (*q, h[3]), (*p, h[2])], alto)
    return V, F, M


def poner(t, esc, X, N, rgb=None):
    """busca el techo inclinado y lo deja en esc["techo_inclinado"] = dict(alto, planos, vs, fs, de, color) → True si lo hay"""
    H = float(esc["medidas"]["alto"]); Q = planta(esc["paredes"])
    if len(Q) < 3: return False
    q = np.array(Q); lo, hi = q.min(0) - 0.1, q.max(0) + 0.1; m = ((X[:, :2] > lo) & (X[:, :2] < hi)).all(1); m[m] = _dentro(X[m][:, :2], Q) if len(Q) < 5 else _dentro(X[m][:, :2], Q); X, N = X[m], N[m]; rgb = None if rgb is None else rgb[m]
    if len(X) < 2000: return False
    P = [p for p in sin_repetir(planos(X, N), X) if nada_encima(p, X)]; I = [p for p in P if 8 < p["grados"] < 75]; pl = [p for p in P if p["grados"] <= 8 and p["area"] > 0.8]
    if not I: return False
    P = I + pl; r = repartir(P, X, Q, H)
    if r is None: return False
    et, x0, y0 = r; en = et >= 0; inc = float((en & (et < len(I))).sum()) / max(1, en.sum())
    zz = np.concatenate([X[p["pts"]][:, 2] for p in I]); sube = float(np.percentile(zz, 97) - np.percentile(zz, 3))
    if inc < 0.12 or inc * en.sum() * CELDA ** 2 < 1.2 or sube < 0.25: t.log(f"techo inclinado: solo {100 * inc:.0f} % de la planta, sube {sube:.2f} m: se deja plano"); return False
    ve = sorted({int(k) for k in np.unique(et) if k >= 0}); P = [P[k] for k in ve]; mapa = {k: i for i, k in enumerate(ve)}; et = np.where(en, np.vectorize(lambda k: mapa.get(int(k), -1))(et), -1); V, F, M = malla(P, et, x0, y0); z = np.array(V)[:, 2]
    if z.max() > 7 or z.max() < 1.8: return False
    col = [None if rgb is None else [int(v) for v in np.median(rgb[p["pts"]], 0)] for p in P]
    esc["techo_inclinado"] = dict(alto=round(float(z.max()) + 0.02, 3), planos=[dict(n=[round(float(v), 4) for v in p["n"]], d=round(float(p["d"]), 4), grados=round(p["grados"], 1), area=round(p["area"], 1), color=c) for p, c in zip(P, col)], vs=V, fs=F, de=M)
    t.log(f"techo inclinado: {100 * inc:.0f} % de la planta; " + ", ".join(f"{p['grados']:.0f}° ({p['area']:.1f} m²)" for p in P) + f"; de {z.min():.2f} a {z.max():.2f} m (antes, plano a {H:.2f})"); return True


def alto_en(ti, x, y):
    """a qué altura está ese techo encima del punto (x, y), o None si cae fuera"""
    for f, k in zip(ti["fs"], ti["de"]):
        p = ti["planos"][k]; q = [ti["vs"][i] for i in f]
        if min(v[0] for v in q) - 1e-6 <= x <= max(v[0] for v in q) + 1e-6 and min(v[1] for v in q) - 1e-6 <= y <= max(v[1] for v in q) + 1e-6 and max(v[0] for v in q) - min(v[0] for v in q) > 1e-6 and max(v[1] for v in q) - min(v[1] for v in q) > 1e-6: return (p["d"] - p["n"][0] * x - p["n"][1] * y) / p["n"][2]
    return None
