"""(1 ene, Pol: «la pared real así no es») Un mirador: la ventana que sale hacia fuera con el frente recto y los dos lados inclinados. La planta se busca a cuadros y lo dejaba en una caja.
Aquí, en cada trozo de planta que sale hacia fuera, se busca el frente y los dos lados que mejor pasan por las paredes medidas, de la caja al trapecio."""
import math
import numpy as np


TOPE = 40                                                                     # puntos en 6 cm de pared, de alto a bajo, para darla por bien vista


def _cubre(P, n, a, b, paso=0.06):
    """qué parte del segmento a-b tiene pared medida: puntos a menos de 6 cm, con la cara hacia donde mira el segmento"""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < 0.05: return 1.0, 0.0
    e = np.array([b[0] - a[0], b[1] - a[1]]) / L; w = np.array([-e[1], e[0]]); d = P - a; u = d @ e; k = (np.abs(d @ w) < 0.045) & (np.abs(n @ w) > 0.9) & (u > 0) & (u < L); m = max(1, int(round(L / paso))); h = np.bincount(np.minimum((u[k] / L * m).astype(int), m - 1), minlength=m); return float(np.minimum(h / TOPE, 1).mean()), L


def ajustar(a, b, c, d, P, n):
    """a, d: donde el saliente se une a la pared; b, c: sus esquinas de fuera → (b', c', lo que cubre, lo que cubría la caja) o None"""
    a, b, c, d = (np.asarray(v, float) for v in (a, b, c, d)); an = float(np.hypot(*(d - a))); e = (c - b) / np.hypot(*(c - b)); f = np.array([-e[1], e[0]]); f = f if (b - a) @ f > 0 else -f; fo = float(min((b - a) @ f, (c - d) @ f))
    def pol(F, s, r): return a + e * s + f * F, d - e * r + f * F
    def nota(F, s, r):
        p, q = pol(F, s, r); t = [_cubre(P, n, *l) for l in ((a, p), (p, q), (q, d))]; return sum(x * l for x, l in t) / sum(l for _, l in t), t
    caja = nota(fo, 0.0, 0.0)[0]; me = None
    for F in np.arange(max(0.25, fo - 0.20), fo + 0.45, 0.03):
        iz = [(_cubre(P, n, a, a + e * s + f * F), s) for s in np.arange(0.0, min(1.0, 0.42 * an), 0.06)]; de = [(_cubre(P, n, d - e * r + f * F, d), r) for r in np.arange(0.0, min(1.0, 0.42 * an), 0.06)]
        for (ci, li), s in sorted(iz, key=lambda q: -q[0][0])[:4]:
            for (cd, ld), r in sorted(de, key=lambda q: -q[0][0])[:4]:
                p, q = pol(F, s, r); cf, lf = _cubre(P, n, p, q); v = (ci * li + cd * ld + cf * lf) / (li + ld + lf)
                if me is None or v > me[0]: me = (v, F, s, r, ci, cf, cd)
    if me is None or min(me[2], me[3]) < 0.20 or abs(me[2] - me[3]) > 0.35 or me[0] < caja + 0.15 or min(me[4], me[6]) < 0.5: return None      # los dos lados, parecidos: un mirador es simétrico
    p, q = pol(*me[1:4]); return tuple(map(float, p)), tuple(map(float, q)), me[0], caja


def planta(Q, X, N, H, dice=lambda m: None):
    """Q: la planta [(x, y), …] → la planta con sus miradores, o None si no cambia nada"""
    Q = [tuple(map(float, p)) for p in Q]; m = (np.abs(N[:, 2]) < 0.35) & (X[:, 2] > 0.6) & (X[:, 2] < min(H - 0.2, 2.1)); P, n = X[m][:, :2], N[m][:, :2]; n = n / np.maximum(1e-6, np.linalg.norm(n, axis=1, keepdims=True)); L = len(Q); ar = 0.5 * sum(Q[i - 1][0] * Q[i][1] - Q[i][0] * Q[i - 1][1] for i in range(L)); sg = 1 if ar > 0 else -1; R = list(Q); hay = False
    giro = lambda i: sg * ((Q[i][0] - Q[i - 1][0]) * (Q[(i + 1) % L][1] - Q[i][1]) - (Q[i][1] - Q[i - 1][1]) * (Q[(i + 1) % L][0] - Q[i][0]))
    for i in range(L):
        a, b, c, d = (Q[(i + k) % L] for k in range(4)); l = [math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in ((a, b), (b, c), (c, d))]
        if not (giro(i) < 0 < giro((i + 1) % L) and giro((i + 2) % L) > 0 > giro((i + 3) % L)) or not (0.25 <= l[0] <= 1.3 and 0.25 <= l[2] <= 1.3 and 1.2 <= l[1] <= 4.5) or abs(l[0] - l[2]) > 0.25: continue
        ce = np.array([(a[0] + d[0]) / 2, (a[1] + d[1]) / 2]); k = np.hypot(*(P - ce).T) < l[1] / 2 + 1.6; r = ajustar(a, b, c, d, P[k], n[k])
        if r is None: continue
        R[(i + 1) % L], R[(i + 2) % L] = r[0], r[1]; hay = True; dice(f"mirador de {l[1]:.2f} m: frente recto y dos lados inclinados; pasa por el {r[2]:.0%} de lo medido (la caja, por el {r[3]:.0%})")
    return R if hay else None
