"""(29 dic) Una esquina de la planta en mitad de la tele y de su mesa, o el respaldo de un sofá dos palmos dentro del muro. Si el mueble está bien visto y por encima de él no se ve esa pared, lo que está mal es la pared: se lleva detrás del mueble.
Mueble al bies delante de una esquina que entra: la esquina se corta por su espalda. Mueble a escuadra: ese tramo de pared se corre hacia fuera."""
import math
import numpy as np
import habitacion as hb


def _vista(X, N, a, e, n, u0, u1, z0, z1):
    """qué parte de ese trozo de pared tiene puntos de pared"""
    if z1 < z0 + 0.3: return 1.0
    P = X[:, :2] - a; m = (np.abs(P @ n) < 0.08) & (np.abs(N[:, :2] @ n) > 0.8) & (X[:, 2] > z0) & (X[:, 2] < z1); u = P[m] @ e; k = (u > u0) & (u < u1)
    return len(np.unique(np.c_[((u[k] - u0) / 0.1).astype(int), ((X[m][k, 2] - z0) / 0.1).astype(int)], axis=0)) / max(1.0, (u1 - u0) / 0.1 * (z1 - z0) / 0.1)


def cruza(Q, b, X, N, H):
    """los tramos de pared que atraviesan la caja → [(i, metros que sobresale, qué parte se ve por encima)]"""
    c_, s_ = math.cos(b["yaw"]), math.sin(b["yaw"]); g, k = (w.ravel() for w in np.meshgrid(np.linspace(-.5, .5, 41) * b["sx"], np.linspace(-.5, .5, 41) * b["sy"])); E = np.c_[b["cx"] + g * c_ - k * s_, b["cy"] + g * s_ + k * c_]; S = []
    for i in range(len(Q)):
        a, c = np.array(Q[i], float), np.array(Q[(i + 1) % len(Q)], float); L = float(np.linalg.norm(c - a))
        if L < 0.05: continue
        e = (c - a) / L; n = np.array([e[1], -e[0]]); u, d = (E - a) @ e, (E - a) @ n; k_ = (u > 0) & (u < L) & (d > -1.4)
        if not k_.any(): continue
        u, d = u[k_], d[k_]; u0, u1 = float(u.min()), float(u.max())
        if u1 - u0 < 0.08 or d.min() > -0.12 or d.max() < 0.02: continue
        S.append((i, float(-d.min()), _vista(X, N, a, e, n, u0, u1, b["z1"] + 0.10, min(H - 0.15, 2.2))))
    return S


def _corta(p, q, m, d):
    a, b = float(np.dot(p, m) - d), float(np.dot(q, m) - d)
    if (a < 0) == (b < 0): return None
    t = a / (a - b); return (float(p[0] + t * (q[0] - p[0])), float(p[1] + t * (q[1] - p[1])))


def planta(Q, objs, X, N, H, dice=lambda m: None):
    """Q en sentido horario → la planta nueva, o None"""
    Q = [tuple(map(float, p)) for p in Q]; cu = 0
    for o in sorted((o for o in objs if o["tipo"] in ("mesa", "mesita", "tele", "sillon", "sofa") and o["caja"]["z0"] < 0.9 and (o.get("detecciones") or 0) >= 3), key=lambda o: -o["caja"]["sx"] * o["caja"]["sy"]):
        b = o["caja"]; S = cruza(Q, b, X, N, H); C = np.array([b["cx"], b["cy"]])
        if not S or max(s[1] for s in S) < 0.30 or max(s[1] for s in S) > 1.3 or max(s[2] for s in S) > 0.35: continue
        gi = abs((math.degrees(b["yaw"]) + 45) % 90 - 45); n_ = len(Q); R = None
        if gi > 14 and len(S) == 2 and (S[1][0] - S[0][0]) % n_ in (1, n_ - 1):      # al bies: la esquina que entra, cortada por la espalda del mueble
            k = S[1][0] if (S[1][0] - S[0][0]) % n_ == 1 else S[0][0]; v, p, q = np.array(Q[k]), np.array(Q[k - 1]), np.array(Q[(k + 1) % n_]); cr = (v - p)[0] * (q - v)[1] - (v - p)[1] * (q - v)[0]
            if cr > 0:                                                        # en sentido horario, girar a la izquierda es una esquina que entra
                me = None
                for f, g in ((0, b["sx"]), (math.pi / 2, b["sy"])):
                    for s in (-1, 1):
                        m = np.array([math.cos(b["yaw"] + f), math.sin(b["yaw"] + f)]) * s; d = float(C @ m) + g / 2 + 0.02; i1, i2 = _corta(p, v, m, d), _corta(v, q, m, d)
                        if i1 and i2 and v @ m < d and (me is None or math.dist(i1, i2) < me[0]): me = (math.dist(i1, i2), i1, i2)
                if me: R = Q[:k] + [me[1], me[2]] + Q[k + 1:]
        elif gi <= 14 and len(S) == 1:                                        # a escuadra: el tramo entero, hacia fuera
            i, m, _ = S[0]; a, c = np.array(Q[i]), np.array(Q[(i + 1) % n_]); e = (c - a) / np.linalg.norm(c - a); n = np.array([e[1], -e[0]]); an, si = np.array(Q[i - 1]) - a, np.array(Q[(i + 2) % n_]) - c
            if np.linalg.norm(c - a) < 3.2 and all(abs(w @ e) < 0.05 * max(0.1, np.linalg.norm(w)) for w in (an, si)):
                R = list(Q); R[i] = tuple(map(float, a - n * (m + 0.02))); R[(i + 1) % n_] = tuple(map(float, c - n * (m + 0.02)))
        if R is None or any(math.dist(R[i], R[(i + 1) % len(R)]) < 0.03 for i in range(len(R))): continue
        T = cruza(R, b, X, N, H)
        if T and max(t[1] for t in T) > 0.15: continue
        dice(f"{o.get('nombre')}: una pared lo atravesaba {max(s[1] for s in S):.2f} m, y por encima de él esa pared se ve al {max(s[2] for s in S):.0%}: se lleva detrás del mueble"); Q = R; cu += 1
    return Q if cu else None
