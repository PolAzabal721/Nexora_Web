"""(30 dic, Pol: «al lado de la nevera no se hace igual») La fila de muebles de una cocina. El detector da dos o tres trozos sueltos de una fila de seis, y entre medias quedaba un hueco y arriba faltaban casi todos. Los puntos lo dicen: a lo largo de la pared, el frente sigue a la misma distancia.
Se sigue ese frente a los dos lados de cada mueble y la fila entera pasa a ser uno, cortado donde hay un aparato"""
import math
import numpy as np

PASO = 0.08


def _marco(w):
    a = np.array(w["a"], float); e = np.array(w["b"], float) - a; L = float(np.hypot(*e)); e = e / max(L, 1e-6); return a, e, np.array([e[1], -e[0]]), L


def en_pared(o, w, tope=0.12):
    """→ (u0, u1, fondo del frente) si está pegado a esa pared y la mira de frente, o None"""
    a, e, n, L = _marco(w); b = o["caja"]; c, s = abs(math.cos(b["yaw"]) * e[0] + math.sin(b["yaw"]) * e[1]), 0; an, fo = (b["sx"], b["sy"]) if c > 0.9 else (b["sy"], b["sx"]) if c < 0.35 else (None, None)
    if an is None: return None
    p = np.array([b["cx"], b["cy"]]) - a; u, d = float(p @ e), float(p @ n)
    return (u - an / 2, u + an / 2, d + fo / 2) if -0.2 < u < L + 0.2 and 0 < d < 0.75 and d - fo / 2 < tope + 0.08 else None


def frente(X, w, u0, u1, z0, z1):
    """a qué distancia de la pared está el frente en ese tramo, a esa altura → metros o None"""
    a, e, n, _ = _marco(w); q = X[:, :2] - a; U, D = q @ e, q @ n; m = (U > u0) & (U < u1) & (X[:, 2] > z0) & (X[:, 2] < z1) & (D > 0.12) & (D < 0.95); return float(np.median(D[m])) if m.sum() >= 40 else None


def seguir(X, w, u0, u1, z0, z1, f, tolera=0.055, salto=1):
    """hasta dónde sigue el mismo frente a los dos lados → (u0, u1)"""
    a, e, n, L = _marco(w); q = X[:, :2] - a; U, D = q @ e, q @ n; m = (X[:, 2] > z0) & (X[:, 2] < z1) & (D > -0.1) & (D < 1.0); U, D = U[m], D[m]
    def vale(x): k = (U > x) & (U < x + PASO); return k.sum() >= 8 and abs(float(np.median(D[k])) - f) < tolera
    s, r = u1, 0
    while s < L - 0.02 and r <= salto:
        if vale(s): u1 = min(L, s + PASO); r = 0
        else: r += 1
        s += PASO
    s, r = u0 - PASO, 0
    while s > -PASO and r <= salto:
        if vale(s): u0 = max(0.0, s); r = 0
        else: r += 1
        s -= PASO
    return u0, u1


def altura(X, w, u0, u1, f, z0, z1, tolera=0.06):
    """de los de arriba: entre qué alturas se ve ese frente en casi toda la fila → (z0, z1), o las que había"""
    a, e, n, _ = _marco(w); q = X[:, :2] - a; U, D = q @ e, q @ n; m = (U > u0 + 0.03) & (U < u1 - 0.03) & (D > -0.1) & (D < 1.0); D, Z = D[m], X[m, 2]; V = []
    for z in np.arange(1.0, 2.6, 0.04): k = (Z > z) & (Z < z + 0.04); V.append(k.sum() >= 15 and float((np.abs(D[k] - f) < tolera).mean()) > 0.55)
    c = int(((z0 + z1) / 2 - 1.0) / 0.04)
    if not (0 <= c < len(V)) or not V[c]: return z0, z1
    i = j = c
    while i > 0 and (V[i - 1] or i > 1 and V[i - 2]): i -= 1
    while j < len(V) - 1 and (V[j + 1] or j < len(V) - 2 and V[j + 2]): j += 1
    a0, a1 = 1.0 + 0.04 * i, 1.0 + 0.04 * (j + 1); return (float(a0), float(a1)) if 0.35 < a1 - a0 < 1.15 else (z0, z1)


def restar(u0, u1, F, minimo=0.28):
    """el tramo sin los aparatos → [(u0, u1)]"""
    T = [(u0, u1)]
    for a, b in F: T = [q for x, y in T for q in ((x, min(y, a)), (max(x, b), y)) if q[1] - q[0] > 0.01] if b > a else T
    return [q for q in T if q[1] - q[0] >= minimo]


def completar(t, objs, paredes, X):
    """→ cuántos muebles han crecido"""
    if not any(o["tipo"] == "electrodomestico" or o["tipo"] == "lavabo" and o.get("estilo") == "fregadero" for o in objs): return 0
    n_ = 0
    for w in paredes:
        a, e, n, L = _marco(w)
        if L < 0.8: continue
        P = [(o, en_pared(o, w)) for o in objs if "caja" in o and o["tipo"] in ("armario", "mueble_bajo", "electrodomestico")]; P = [(o, q) for o, q in P if q]; A = [(q[0] + 0.02, q[1] - 0.02, o) for o, q in P if o["tipo"] == "electrodomestico" or o["caja"]["z0"] < 0.4 and o["caja"]["z1"] > 1.5]
        for abajo in (True, False):
            M = [(o, q) for o, q in P if o["tipo"] != "electrodomestico" and ((o["caja"]["z0"] < 0.3 and 0.68 < o["caja"]["z1"] < 1.05) if abajo else (1.1 < o["caja"]["z0"] < 1.75 and o["caja"]["z1"] - o["caja"]["z0"] > 0.35))]; hechos = []
            for o, q in sorted(M, key=lambda x: x[1][0] - x[1][1]):
                if any(o is h for h in hechos) or any(min(q[1], r_[1]) - max(q[0], r_[0]) > 0.4 * (q[1] - q[0]) for r_ in (en_pared(h, w) for h in hechos if any(h is v for v in objs)) if r_): continue
                b = o["caja"]; z0, z1 = (0.25, 0.68) if abajo else (b["z0"] + 0.10, b["z1"] - 0.08); f = frente(X, w, q[0] + 0.03, q[1] - 0.03, z0, z1)
                if f is None or not ((0.40 if abajo else 0.22) < f < (0.75 if abajo else 0.48)): continue
                u0, u1 = seguir(X, w, q[0], q[1], z0, z1, f); ap = [(x, y) for x, y, p in A if p["caja"]["z0"] < z1 and p["caja"]["z1"] > z0]; T = [x for x in restar(u0, u1, ap) if x[1] > q[0] + 0.05 and x[0] < q[1] - 0.05]
                if not T: continue
                u0, u1 = max(T, key=lambda x: min(x[1], q[1]) - max(x[0], q[0]))
                for p, r_ in M:                                                # el vecino que solo asoma dentro se queda como está, y la fila acaba donde empieza él
                    pi = min(r_[1], u1) - max(r_[0], u0)
                    if p is o or pi <= 0 or pi > 0.6 * (r_[1] - r_[0]) and abs(r_[2] - q[2]) < 0.15: continue
                    if (r_[0] + r_[1]) / 2 > (q[0] + q[1]) / 2: u1 = max(q[1], min(u1, r_[0]))
                    else: u0 = min(q[0], max(u0, r_[1]))
                otros = [(p, r) for p, r in M if p is not o and min(r[1], u1) - max(r[0], u0) > 0.6 * (r[1] - r[0]) and abs(r[2] - q[2]) < 0.15]; ya = sum(min(r[1], u1) - max(r[0], u0) for _, r in otros + [(o, q)])
                if u1 - u0 < q[1] - q[0] + 0.25 or u1 - u0 > 4.6 or u1 - u0 - ya < 0.22: continue      # si los trozos ya la llenan, están bien así
                fo = f + 0.01; c = a + e * (u0 + u1) / 2 + n * fo / 2; z = [p["caja"] for p, _ in otros] + [b]; b.update(cx=float(c[0]), cy=float(c[1]), sx=float(u1 - u0), sy=float(fo), yaw=float(math.atan2(e[1], e[0])), z0=0.0 if abajo else float(np.median([v["z0"] for v in z])), z1=float(np.median([v["z1"] for v in z])))
                if not abajo: b["z0"], b["z1"] = altura(X, w, u0, u1, f, b["z0"], b["z1"])
                o["frente"] = "y0"; o["fila"] = True
                for p, _ in otros: hechos.append(p); objs[:] = [v for v in objs if v is not p]
                hechos.append(o); n_ += 1; t.log(f"{o.get('nombre')}: la fila de {'abajo' if abajo else 'arriba'} sigue en {w['nombre']} de {u0:.2f} a {u1:.2f} m (tenía {q[1] - q[0]:.2f}" + (f"; junta {len(otros)} trozo(s) más" if otros else "") + ")")
    return n_
