"""(29 dic) Un armario del que solo se midió la mitad de arriba: colgaba de la pared, y su mitad de abajo salía aparte, como otro mueble. Si en la nube su frente sigue hacia abajo, por el mismo plano y de lado a lado, es el mismo mueble y llega hasta donde llegue el frente."""
import math
import numpy as np


def filas(X, N, b, fr):
    """qué parte del ancho del frente se ve, cada 10 cm, de donde acaba el mueble hacia el suelo"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; u, v = d @ [c, s], d @ [-s, c]; g = -1 if fr[1] == "0" else 1
    l, t, n, L = (u, g * v - b["sy"] / 2, np.abs(N[:, :2] @ [-s, c]), b["sx"]) if fr[0] == "y" else (v, g * u - b["sx"] / 2, np.abs(N[:, :2] @ [c, s]), b["sy"])
    m = (np.abs(l) < L / 2 - 0.03) & (n > 0.75); k = m & (X[:, 2] > b["z0"]) & (X[:, 2] < b["z1"]) & (np.abs(t) < 0.15)
    if k.sum() < 60: return []
    h, e = np.histogram(t[k], np.arange(-0.15, 0.17, 0.02)); m &= np.abs(t - e[h.argmax()] - 0.01) < 0.05; nc = max(1, round(L / 0.1)); R = []
    for z in np.arange(b["z0"] - 0.1, 0.05, -0.1): q = m & (X[:, 2] >= z) & (X[:, 2] < z + 0.1); R.append(len(np.unique(((l[q] + L / 2) / L * nc).astype(int))) / nc)
    return R


def _pisa(a, b):
    c, s = math.cos(a["yaw"]), math.sin(a["yaw"]); g = np.stack(np.meshgrid(np.linspace(-.47, .47, 14) * a["sx"], np.linspace(-.47, .47, 14) * a["sy"]), -1).reshape(-1, 2); W = np.c_[a["cx"] + g[:, 0] * c - g[:, 1] * s, a["cy"] + g[:, 0] * s + g[:, 1] * c] - [b["cx"], b["cy"]]
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); return float(np.mean((np.abs(W @ [c, s]) < b["sx"] / 2) & (np.abs(W @ [-s, c]) < b["sy"] / 2)))


def bajar(t, objs, X, N, frente, tipos=("armario", "mueble_bajo", "estanteria")):
    """→ cuántos se alargan. frente(caja) → "x0"… la cara de delante"""
    X, N = X.astype(float), N.astype(float); n = 0
    for o in objs:
        b = o["caja"]
        if o["tipo"] not in tipos or b["z0"] < 0.35 or max(b["sx"], b["sy"]) < 0.3: continue
        R = filas(X, N, b, frente(b)); k = 0
        while k < len(R) and (R[k] >= 0.6 or (k + 1 < len(R) and R[k + 1] >= 0.6)): k += 1
        if k < 3 or np.mean(R[:k]) < 0.8: continue
        z = 0.0 if k >= len(R) - 1 else b["z0"] - 0.1 * k; deb = [q["caja"]["z1"] for q in objs if q is not o and q["tipo"] not in ("alfombra", "silla", "cortina", "cojin") and q["caja"]["z0"] < b["z0"] - 0.1 and _pisa(b, q["caja"]) > 0.3]
        if deb: z = max(z, min(b["z0"], max(deb)))
        if b["z0"] - z < 0.25: continue
        t.log(f"{o.get('nombre')}: su frente sigue hacia abajo ({np.mean(R[:k]):.0%} de lado a lado): llega a {z:.2f} m, no a {b['z0']:.2f}"); b["z0"] = float(z); o["bajado"] = True; n += 1
    return n
