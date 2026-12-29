"""(29 dic) El trozo de encimera que nadie dijo: una península, la vuelta de una cocina en ele. El detector pone muebles sueltos, y entre uno y otro quedaba el aire. La encimera se ve desde arriba y siempre a la misma altura: lo que en la nube mira hacia arriba a esa altura, pegado a lo que ya es cocina y sin mueble debajo, es más encimera."""
import math
import numpy as np
from scipy import ndimage

COSAS = ("mueble_bajo", "armario", "electrodomestico", "mesa", "mesita", "lavabo", "cama", "sofa", "sillon", "estanteria")


def _dentro(b, x, y, m=0.0):
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); dx, dy = x - b["cx"], y - b["cy"]; return (np.abs(dx * c + dy * s) < b["sx"] / 2 + m) & (np.abs(-dx * s + dy * c) < b["sy"] / 2 + m)


def _rect(M):
    """el rectángulo lleno más grande de una rejilla → (área, i0, i1, j0, j1)"""
    h = np.zeros(M.shape[1], int); best = (0, 0, 0, 0, 0)
    for i, f in enumerate(M):
        h = np.where(f, h + 1, 0); pila = []
        for j in range(len(h) + 1):
            v = h[j] if j < len(h) else 0; ini = j
            while pila and pila[-1][1] > v:
                ini, q = pila.pop(); a = q * (j - ini)
                if a > best[0]: best = (a, i - q + 1, i + 1, ini, j)
            pila.append((ini, v))
    return best


def buscar(objs, X, N, yaw=0.0, paso=0.05, area=0.16, ancho=0.33):
    """→ [caja] de cada trozo que falta"""
    K = [o for o in objs if o["tipo"] in ("mueble_bajo", "armario", "electrodomestico") and 0.78 <= o["caja"]["z1"] <= 1.0 and o["caja"]["z0"] < 0.35]
    if len(K) < 3: return []
    ps = sorted((o["caja"]["z1"], o["caja"]["sx"] * o["caja"]["sy"]) for o in K); h0 = float(np.median([p[0] for p in ps])); up = (N[:, 2] > 0.85) & (np.abs(X[:, 2] - h0) < 0.09); P = X[up]
    if len(P) < 400: return []
    hi, e = np.histogram(P[:, 2], np.arange(h0 - 0.09, h0 + 0.1, 0.01)); w = np.convolve(hi, [1, 1, 1], "same"); z = float(e[w.argmax()] + 0.005); P = P[np.abs(P[:, 2] - z) < 0.03]; c, s = math.cos(yaw), math.sin(yaw); U = np.c_[P[:, 0] * c + P[:, 1] * s, -P[:, 0] * s + P[:, 1] * c]
    lo = U.min(0) - 4 * paso; n = np.ceil((U.max(0) + 4 * paso - lo) / paso).astype(int); G = np.zeros(n, int); i = ((U - lo) / paso).astype(int); np.add.at(G, (i[:, 0], i[:, 1]), 1); M = ndimage.binary_opening(ndimage.binary_closing(G >= 1, iterations=2), iterations=1)
    a, b = np.meshgrid(lo[0] + (np.arange(n[0]) + .5) * paso, lo[1] + (np.arange(n[1]) + .5) * paso, indexing="ij"); x, y = a * c - b * s, a * s + b * c; oc = np.zeros(n, bool); co = np.zeros(n, bool)
    for o in objs:
        if o["tipo"] in COSAS and o["caja"]["z0"] < 0.6 and o["caja"]["z1"] > 0.35: oc |= _dentro(o["caja"], x, y, 0.0)
    for o in K: co |= _dentro(o["caja"], x, y, 0.15)
    S = []; L = M & ~oc
    for _ in range(4):
        q = _rect(L)
        if q[0] * paso * paso < area: break
        _, i0, i1, j0, j1 = q; L[i0:i1, j0:j1] = False; an, al = (i1 - i0) * paso, (j1 - j0) * paso
        if min(an, al) < ancho or min(an, al) > 1.3 or G[i0:i1, j0:j1].sum() < 180 * an * al or not co[i0:i1, j0:j1].any(): continue
        m = lo + np.array([i0 + i1, j0 + j1]) * paso / 2; S.append(dict(cx=float(m[0] * c - m[1] * s), cy=float(m[0] * s + m[1] * c), sx=float(an), sy=float(al), yaw=float(yaw), z0=0.0, z1=round(z, 3))); co[max(0, i0 - 3):i1 + 3, max(0, j0 - 3):j1 + 3] = True
    return S


def poner(t, objs, X, N, C, yaw=0.0):
    """→ cuántos muebles de cocina se añaden, para que la encimera siga"""
    S = buscar(objs, X.astype(float), N.astype(float), yaw); K = [o for o in objs if o["tipo"] == "mueble_bajo"] or objs
    for b in S:
        m = _dentro(b, X[:, 0], X[:, 1], 0.06) & (X[:, 2] > 0.18) & (X[:, 2] < b["z1"] - 0.10) & (np.abs(N[:, 2]) < 0.4); co = [int(v) for v in np.median(C[m], 0)] if m.sum() > 60 else list(min(K, key=lambda o: math.hypot(o["caja"]["cx"] - b["cx"], o["caja"]["cy"] - b["cy"]))["color"])
        i = max([o["id"] for o in objs], default=-1) + 1; objs.append(dict(id=i, tipo="mueble_bajo", nombre="mueble de la encimera", fuentes=["encimera"], confianza=0.6, detecciones=1, votos_tipo={}, puntos=int(m.sum()), color=co, n_vistas=1, vistas=[], altura_medida=1.0, caja=b)); t.log(f"encimera sin mueble: {b['sx']:.2f} × {b['sy']:.2f} m en ({b['cx']:.2f}, {b['cy']:.2f}), a {b['z1']:.2f} m: sigue la cocina")
    return len(S)
