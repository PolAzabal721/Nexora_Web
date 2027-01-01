"""(29 dic) Paredes en diagonal. La planta se busca a cuadros, y una habitación con chaflanes salía con esquinas que no existen, muros en medio y pasos donde había pared: en 47334906, tres diagonales, solo el 60 % de lo que veía la cámara topaba donde debe.
Aquí se buscan en la nube los planos de pie que no van con los ejes, y si uno cierra una esquina de lado a lado, la planta se corta por él."""
import math
import numpy as np
from scipy import ndimage


def lineas(X, N, H, minimo=0.7):
    """los planos de pie torcidos → [dict(n (hacia un lado), d, a, b (extremos), largo, alto)]"""
    m = (np.abs(N[:, 2]) < 0.30) & (X[:, 2] > 0.3) & (X[:, 2] < H - 0.15); P, n = X[m], N[m][:, :2]; n = n / np.maximum(1e-6, np.linalg.norm(n, axis=1, keepdims=True)); an = np.degrees(np.arctan2(n[:, 1], n[:, 0])) % 180; tor = np.abs((an + 45) % 90 - 45) > 14; P, n, an = P[tor], n[tor], an[tor]
    if len(P) < 400: return []
    S = []; libre = np.ones(len(P), bool); tot = max(1, m.sum())
    for _ in range(8):
        h = np.bincount((an[libre] / 3).astype(int) % 60, minlength=60).astype(float); h = h + np.roll(h, 1) + np.roll(h, -1); k = int(h.argmax())
        if h[k] < 300: break
        a = math.radians(k * 3 + 1.5); s = libre & (np.abs((an - math.degrees(a) + 90) % 180 - 90) < 7); mejor = None
        for a_ in a + np.radians(np.arange(-5, 5.1, 1)):                      # el ángulo en que más puntos caen en una raya
            v = np.array([math.cos(a_), math.sin(a_)]); d = P[s][:, :2] @ v; hi, bo = np.histogram(d, bins=np.arange(d.min() - 0.03, d.max() + 0.06, 0.03)); q = np.convolve(hi, [1, 1], "same"); j = int(q.argmax())
            if mejor is None or q[j] > mejor[0]: mejor = (q[j], v, float(bo[j]))
        _, v, d0 = mejor; r = s & (np.abs(P[:, :2] @ v - d0) < 0.07)
        if r.sum() < 200: libre &= ~s; continue
        d0 = float(np.median(P[r][:, :2] @ v)); e = np.array([-v[1], v[0]]); u, z = P[r][:, :2] @ e, P[r][:, 2]; G = np.zeros((int((u.max() - u.min()) / 0.08) + 1, int(H / 0.15) + 1), bool); G[((u - u.min()) / 0.08).astype(int), (z / 0.15).astype(int)] = True
        co = G.sum(1) * 0.15 > 0.38 * (H - 0.4); co = ndimage.binary_closing(np.pad(co, 14), iterations=6)[14:-14]; L, k_ = ndimage.label(co); libre &= ~r      # columnas que se ven de arriba abajo; un hueco de un metro es una puerta o una ventana
        for i in range(1, k_ + 1):
            w = np.flatnonzero(L == i); la = len(w) * 0.08
            if la >= minimo and G[w].mean() > 0.22: S.append(dict(n=v, d=d0, a=v * d0 + e * (u.min() + w[0] * 0.08), b=v * d0 + e * (u.min() + (w[-1] + 1) * 0.08), largo=la))
    return S


def area(Q): Q = np.asarray(Q, float); return 0.5 * float(np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1]))


def cortar(Q, n, d):
    """el polígono Q, sin lo que cae al otro lado de la recta (se queda p·n < d)"""
    S = []
    for p, q in zip(Q, Q[1:] + Q[:1]):
        a, b = p[0] * n[0] + p[1] * n[1] - d, q[0] * n[0] + q[1] * n[1] - d
        if a <= 0: S.append(tuple(p))
        if (a < 0) != (b < 0) and abs(a - b) > 1e-9: t = a / (a - b); S.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    L = []
    for p in S:
        if not L or math.hypot(p[0] - L[-1][0], p[1] - L[-1][1]) > 0.06: L.append(p)
    if len(L) > 1 and math.hypot(L[0][0] - L[-1][0], L[0][1] - L[-1][1]) <= 0.06: L.pop()
    return L


def _dentro(Q, P):
    Q = np.asarray(Q, float); d = np.zeros(len(P), bool)
    for (x0, y0), (x1, y1) in zip(Q, np.roll(Q, -1, 0)):
        if y0 != y1: d ^= ((y0 > P[:, 1]) != (y1 > P[:, 1])) & (P[:, 0] < (x1 - x0) * (P[:, 1] - y0) / (y1 - y0) + x0)
    return d


def sin_entrante(Q, n, d, tramo=None):
    """las esquinas hacia dentro que quedan del lado bueno de la recta: la pared de verdad es la diagonal, no ese escalón → el polígono con el escalón relleno.
    (1 ene) Solo el que queda delante del tramo de diagonal que se ve (tramo: desde, hasta): en el mirador de 45261598 se rellenaba también el del otro lado, y salía plano"""
    Q = [tuple(p) for p in Q]; s = 1 if area(Q) > 0 else -1; i = 0
    while i < len(Q) and len(Q) > 4:
        p, r, q = np.array(Q[i - 1]), np.array(Q[i]), np.array(Q[(i + 1) % len(Q)]); c = (r - p)[0] * (q - r)[1] - (r - p)[1] * (q - r)[0]
        if c * s < 0 and r @ n < d - 0.05 and (tramo is None or tramo[0] - 0.3 < r[1] * n[0] - r[0] * n[1] < tramo[1] + 0.3) and abs((r - p) @ (q - r)) < 1e-3: Q[i] = tuple(p + q - r); Q = [z for k, z in enumerate(Q) if k == 0 or math.hypot(z[0] - Q[k - 1][0], z[1] - Q[k - 1][1]) > 1e-6]; Q = _rectos(Q); i = 0; continue
        i += 1
    return Q


def _rectos(Q):
    """sin los puntos que sobran en mitad de una recta (ni idas y vueltas)"""
    Q = list(Q); i = 0
    while i < len(Q) and len(Q) > 3:
        p, r, q = np.array(Q[i - 1]), np.array(Q[i]), np.array(Q[(i + 1) % len(Q)])
        if abs((r - p)[0] * (q - r)[1] - (r - p)[1] * (q - r)[0]) < 1e-4 * max(1e-6, np.hypot(*(r - p)) * np.hypot(*(q - r))) or np.hypot(*(r - p)) < 1e-6: Q.pop(i); i = 0; continue
        i += 1
    return Q


def _se_ven(R, Z, n, d, X, N, H):
    """qué parte de las paredes que se quitan se midió de verdad, como pared con sus ejes: si la esquina está ahí, lo torcido es un mueble, una puerta abierta o una cortina"""
    m = (np.abs(N[:, 2]) < 0.35) & (X[:, 2] > 0.4) & (X[:, 2] < H - 0.15); P = X[m]; no = N[m][:, :2]; si = to = 0.0
    for p, q in zip(R, R[1:] + R[:1]):
        p, q = np.array(p, float), np.array(q, float); L = float(np.hypot(*(q - p)))
        if L < 0.1: continue
        e = (q - p) / L; w = np.array([-e[1], e[0]]); u = np.arange(0.05, L, 0.10); fu = (p + e * u[:, None]) @ n > d + 0.12
        if not fu.any(): continue
        r = P[:, :2] - p; k = (np.abs(r @ w) < 0.14) & (np.abs(no @ w) > 0.85); G = np.zeros((int(L / 0.1) + 2, 20), bool); i, j = (r[k] @ e / 0.1).astype(int), (P[k][:, 2] / 0.15).astype(int); o = (i >= 0) & (i < len(G)) & (j < 20); G[i[o], j[o]] = True; ve = G.sum(1) >= 4; to += fu.sum(); si += ve[(u[fu] / 0.1).astype(int)].sum()
    return si / max(1.0, to)


def planta(Q, X, N, H, C, dice=lambda m: None):
    """Q: la planta a cuadros [(x, y), …]; C: por dónde fue la cámara (n, 2) → la planta con sus chaflanes, o None si no hay ninguno que valga"""
    Q0 = [tuple(map(float, p)) for p in Q]; Q = list(Q0); C = np.asarray(C, float)[:, :2]; den = _dentro(Q0, C); C = C[den] if den.sum() > 10 else C; su = X[(np.abs(X[:, 2]) < 0.08) & (np.abs(N[:, 2]) > 0.8)][:, :2]; cu = 0
    T = []
    for l in lineas(X, N, H):                                                 # n, hacia fuera
        n, d = l["n"], l["d"]; o = abs(math.degrees(math.atan2(n[1], n[0])) % 90 - 45)
        if o > 20: continue                                                   # a menos de 25° de los ejes suele ser una puerta entornada, una cortina o un mueble girado
        if np.mean(C @ n - d < 0) < 0.5: n, d = -n, -d
        T.append(dict(l, n=n, d=d))
    for l in T:                                                               # la misma pared, vista a trozos (una ventana en medio, un armario apoyado en ella)
        e = np.array([-l["n"][1], l["n"][0]]); l["I"] = [sorted((q["a"] @ e, q["b"] @ e)) for q in T if q["n"] @ l["n"] > 0.985 and -0.50 < (q["a"] + q["b"]) @ l["n"] / 2 - l["d"] < 0.10]; l["suma"] = sum(b - a for a, b in l["I"])
    for l in sorted(T, key=lambda q: -(q["suma"] + 0.8 * (q["d"]))):
        n, d = l["n"], l["d"]; s = C @ n - d
        if np.mean(s < -0.08) < 0.98: continue                                # la cámara pasó al otro lado: no es una pared de esta habitación
        mejor = None
        for R in (Q, sin_entrante(Q, n, d, (min(u for u, _ in l["I"]), max(v for _, v in l["I"])))):
            Z = _rectos(cortar(R, n, d))
            if len(Z) < 3: continue
            on = [p for p in Z if abs(p[0] * n[0] + p[1] * n[1] - d) < 0.02]
            if len(on) != 2: continue                                         # la corta una sola vez, de lado a lado
            cu_ = math.hypot(on[0][0] - on[1][0], on[0][1] - on[1][1]); e = np.array([-n[1], n[0]]); a, b = sorted((np.dot(on[0], e), np.dot(on[1], e))); w_ = np.arange(a, b, 0.05); vi = float(np.mean([any(u - 0.05 <= x <= v + 0.05 for u, v in l["I"]) for x in w_])) if len(w_) else 0.0; fu = abs(area(R)) - abs(area(Z)); mas = abs(area(R)) - abs(area(Q))
            if cu_ < 0.6 or vi < 0.70 or fu < 0.12 or fu > 0.45 * abs(area(R)) or np.mean(_dentro(Z, C)) < 0.97: continue
            if mas > 0.05:                                                    # lo que se añade al rellenar el escalón, que sea suelo que se vio
                g_ = np.stack(np.meshgrid(np.arange(min(p[0] for p in Z), max(p[0] for p in Z), 0.12), np.arange(min(p[1] for p in Z), max(p[1] for p in Z), 0.12)), -1).reshape(-1, 2); nu = g_[_dentro(Z, g_) & ~_dentro(Q, g_)]
                if len(nu) < 4 or not len(su): continue
                from scipy.spatial import cKDTree
                if np.mean(cKDTree(su).query(nu, distance_upper_bound=0.15)[0] < 0.15) < 0.35: continue
            if _se_ven(R, Z, n, d, X, N, H) > 0.30: continue
            p_ = vi * cu_ + 0.8 * mas
            if mejor is None or p_ > mejor[0]: mejor = (p_, Z, cu_, vi, fu)
        if mejor is None: continue
        Q = mejor[1]; cu += 1; dice(f"pared en diagonal de {mejor[2]:.2f} m, a {math.degrees(math.atan2(n[1], n[0])) % 180 - 90:+.0f}° (vista el {mejor[3]:.0%}): quita una esquina de {mejor[4]:.2f} m²")
        if cu == 4: break
    return Q if cu else None
