"""(29 dic) La barra de un bar y la isla alta: una mesa de más de 92 cm con algún lado cerrado hasta el suelo. Salía como una mesa de cuatro patas (o dos, una por cada punta), y se veía a través de ella. La tapa se mide en los puntos que miran hacia arriba a su altura,
y cada lado, por los puntos de pie que tiene debajo del borde: cerrado si se ven de arriba abajo, abierto (con sus baldas) si no."""
import math
import numpy as np
from scipy import ndimage


def _marco(X, b): c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; return d @ [c, s], d @ [-s, c]


def tapa(X, N, b, margen=1.1, paso=0.05):
    """→ (la caja ajustada a la tapa que de verdad se ve, su altura, qué parte se ve) o None"""
    u, v = _marco(X, b); up = (N[:, 2] > 0.8) & (np.abs(u) < b["sx"] / 2 + margen) & (np.abs(v) < b["sy"] / 2 + margen); q = up & (np.abs(X[:, 2] - b["z1"]) < 0.16) & (np.abs(u) < b["sx"] / 2) & (np.abs(v) < b["sy"] / 2)
    if q.sum() < 150: return None
    h, e = np.histogram(X[q][:, 2], bins=np.arange(b["z1"] - 0.18, b["z1"] + 0.18, 0.02)); z = float(e[h.argmax()] + 0.01); m = up & (np.abs(X[:, 2] - z) < 0.045); U, V = u[m], v[m]
    if m.sum() < 150: return None
    lo = np.array([U.min(), V.min()]) - paso; i, j = ((U - lo[0]) / paso).astype(int), ((V - lo[1]) / paso).astype(int); G = np.zeros((i.max() + 3, j.max() + 3), int); np.add.at(G, (i, j), 1); L, n = ndimage.label(ndimage.binary_closing(np.pad(G >= 2, 4), iterations=3)[4:-4, 4:-4]); de = L[i, j]
    dentro = (np.abs(U) < b["sx"] / 2) & (np.abs(V) < b["sy"] / 2) & (de > 0)
    if not dentro.any(): return None
    k = np.bincount(de[dentro]).argmax(); s = de == k; A = np.stack([U[s], V[s]], 1); c0 = A.mean(0)
    w, W = np.linalg.eigh(np.cov((A - c0).T)); g = math.atan2(W[1, 1], W[0, 1]); g = math.remainder(g, math.pi / 2) if w[1] > 1.6 * w[0] else 0.0; g = g if abs(g) < 0.30 else 0.0; c, si = math.cos(g), math.sin(g); P = A @ np.array([[c, -si], [si, c]]); a, b_ = np.percentile(P, 1, 0) - 0.01, np.percentile(P, 99, 0) + 0.01; m_ = (a + b_) / 2; x, y = m_[0] * c - m_[1] * si, m_[0] * si + m_[1] * c; cs, sn = math.cos(b["yaw"]), math.sin(b["yaw"])
    r = dict(b, cx=float(b["cx"] + x * cs - y * sn), cy=float(b["cy"] + x * sn + y * cs), sx=float(b_[0] - a[0]), sy=float(b_[1] - a[1]), yaw=float(b["yaw"] + g), z1=z); K = np.floor((P - a) / 0.10).astype(int); K = K[(K >= 0).all(1)]; return r, z, float(len(np.unique(K, axis=0)) / max(1, math.ceil(r["sx"] / 0.1) * math.ceil(r["sy"] / 0.1)))


def lados(X, N, C, b, vuelo=0.32):
    """→ {"x0"|"x1"|"y0"|"y1": dict(cubre, mete (cuánto se mete respecto al borde de la tapa), color)}"""
    u, v = _marco(X, b); n0, n1 = _marco(np.c_[N[:, :2] + [b["cx"], b["cy"]]], b); z0, z1 = 0.12, b["z1"] - 0.14; pie = (np.abs(N[:, 2]) < 0.35) & (X[:, 2] > z0) & (X[:, 2] < z1); S = {}
    for k, t, o, nn, lt, lo in (("x0", -u, v, n0, b["sx"], b["sy"]), ("x1", u, v, n0, b["sx"], b["sy"]), ("y0", -v, u, n1, b["sy"], b["sx"]), ("y1", v, u, n1, b["sy"], b["sx"])):
        m = pie & (np.abs(nn) > 0.75) & (np.abs(o) < lo / 2) & (t < lt / 2 + 0.05) & (t > lt / 2 - min(vuelo, 0.45 * lt))
        if m.sum() < 80: S[k] = dict(cubre=0.0, mete=0.0, color=None); continue
        h, e = np.histogram(t[m], bins=np.arange(lt / 2 - vuelo - 0.03, lt / 2 + 0.09, 0.03)); j = int(np.convolve(h, [1, 1, 1], "same").argmax()); m &= np.abs(t - (e[j] + 0.015)) < 0.05; G = np.unique(np.stack([((o[m] + lo / 2) / 0.10).astype(int), ((X[m][:, 2] - z0) / 0.10).astype(int)], 1), axis=0); S[k] = dict(cubre=round(float(len(G) / (math.ceil(lo / 0.10) * math.ceil((z1 - z0) / 0.10))), 2), mete=round(float(max(0.0, lt / 2 - np.median(t[m]))), 3) if m.any() else 0.0, color=[int(x) for x in np.median(C[m], 0)] if m.any() else None)
    return S


def poner(t, objs, X, N, C, minimo=0.45):
    """marca o["mostrador"] y quita las mesas que eran otra punta de la misma → cuántas"""
    n = 0; X, N = X.astype(float), N.astype(float)
    for o in sorted([o for o in objs if o["tipo"] == "mesa" and 0.92 <= o["caja"]["z1"] <= 1.30], key=lambda o: -o["caja"]["sx"] * o["caja"]["sy"]):
        if not any(o is q for q in objs): continue
        r = tapa(X, N, o["caja"])
        if not r or r[2] < 0.25 or r[1] < 0.90 or min(r[0]["sx"], r[0]["sy"]) < 0.28 or max(r[0]["sx"], r[0]["sy"]) < 0.8 or max(r[0]["sx"], r[0]["sy"]) > 4.5: continue
        b, z, ve = r; S = lados(X, N, C, b); la = ("y0", "y1") if b["sx"] >= b["sy"] else ("x0", "x1")
        if max(S[k]["cubre"] for k in la) < 0.60: continue
        b.update(z0=0.0); o["caja"] = b; o["mostrador"] = {k: q for k, q in S.items() if q["cubre"] >= (0.60 if k in la else minimo)}; n += 1
        pr = max(la, key=lambda k: S[k]["cubre"]); q = S[pr]
        for k in o["mostrador"]:                                                # un costado más oscuro que el frente es la misma pintura en sombra
            if k != pr and sum(S[k]["color"]) < sum(q["color"]): S[k]["color"] = q["color"]
        t.log(f"{o.get('nombre')}: es una barra de {max(b['sx'], b['sy']):.2f} × {min(b['sx'], b['sy']):.2f} × {z:.2f} m, cerrada por " + ", ".join(f"{k} ({q['cubre']:.0%}, {q['color']})" for k, q in o["mostrador"].items()) + "; por los demás lados, abierta (" + ", ".join(f"{k} {q['cubre']:.0%}" for k, q in S.items() if k not in o["mostrador"]) + ")")
        for q in [q for q in objs if q is not o and q["tipo"] in ("mesa", "mueble_bajo") and q["caja"]["z1"] > 0.75]:
            k = q["caja"]; c, s = math.cos(k["yaw"]), math.sin(k["yaw"]); g = np.stack(np.meshgrid(np.linspace(-.48, .48, 12) * k["sx"], np.linspace(-.48, .48, 12) * k["sy"]), -1).reshape(-1, 2); W = np.c_[k["cx"] + g[:, 0] * c - g[:, 1] * s, k["cy"] + g[:, 0] * s + g[:, 1] * c]; u, v = _marco(W, b); pi = float(np.mean((np.abs(u) < b["sx"] / 2) & (np.abs(v) < b["sy"] / 2)))
            if pi > 0.25: objs[:] = [w for w in objs if w is not q]; t.log(f"{q.get('nombre')}: era la otra punta de la barra ({pi:.0%} dentro), fuera")
        for q in [q for q in objs if q["tipo"] == "silla"]:                      # una silla metida entera dentro de un mueble macizo no existe
            u, v = _marco(np.array([[q["caja"]["cx"], q["caja"]["cy"]]]), b)
            if abs(u[0]) < b["sx"] / 2 - 0.12 and abs(v[0]) < b["sy"] / 2 - 0.12: objs[:] = [w for w in objs if w is not q]; t.log(f"{q.get('nombre')}: estaba dentro de la barra, fuera")
    return n
