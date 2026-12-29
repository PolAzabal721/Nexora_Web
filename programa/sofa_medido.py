"""(29 dic) El sofá, con sus medidas de verdad: a qué altura está el asiento, hasta dónde suben los brazos y cuánto ocupan. Salían de catálogo según la forma del brazo (mullido, de rollo…), y los brazos eran lo que más tapaba lo que en la foto se ve por encima."""
import math
import numpy as np


def _alturas(X, b, fr, paso=0.04):
    """mapa de lo más alto visto desde arriba, con u a lo largo del sofá y v del frente (0) al respaldo"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; p, q = d @ [c, s], d @ [-s, c]; g = 1 if fr[1] == "0" else -1
    u, v, L, F = (p, g * q + b["sy"] / 2, b["sx"], b["sy"]) if fr[0] == "y" else (q, g * p + b["sx"] / 2, b["sy"], b["sx"])
    u = u + L / 2; m = (u > 0) & (u < L) & (v > 0) & (v < F) & (X[:, 2] > b["z0"] + 0.12) & (X[:, 2] < b["z1"] + 0.12); nu, nv = max(1, int(L / paso)), max(1, int(F / paso)); G = np.full((nu, nv), np.nan)
    i, j, z = np.minimum(nu - 1, (u[m] / paso).astype(int)), np.minimum(nv - 1, (v[m] / paso).astype(int)), X[m][:, 2]; o = np.argsort(z); G[i[o], j[o]] = z[o]; return G, L, F


def medir(X, b, fr, paso=0.04):
    """→ dict(asiento, brazos={-1|1: (alto, ancho)}) con lo que se vea bien; o None"""
    G, L, F = _alturas(X, b, fr, paso); nv = G.shape[1]; a, z = int(0.14 * nv), max(int(0.14 * nv) + 3, int(0.55 * nv)); V = G[:, a:z]      # de donde empieza el asiento a la mitad: ni el faldón ni el respaldo
    nu = len(V); ce = V[int(0.28 * nu):max(int(0.28 * nu) + 1, int(0.72 * nu))]; ce = ce[np.isfinite(ce)]
    if len(ce) < 40: return None
    h, e_ = np.histogram(ce - b["z0"], np.arange(0.24, 0.70, 0.03)); w = h + np.r_[h[1:], 0] + np.r_[0, h[:-1]]; k = int(w.argmax()); R = {}
    if w[k] < 0.55 * len(ce): return None                                        # con cojines y mantas por encima no hay un llano: no se sabe
    ll = ce[np.abs(ce - b["z0"] - e_[k] - 0.015) < 0.046]; as_ = float(np.median(ll))
    if not 0.26 <= as_ - b["z0"] <= 0.62: return None
    P = np.array([np.nanpercentile(r, 60) if np.isfinite(r).sum() >= 0.35 * V.shape[1] else np.nan for r in V])
    for s in (-1, 1):
        q = P if s < 0 else P[::-1]; n = min(len(q) // 3, int(0.42 / paso)); q = q[:n]; ok = np.isfinite(q)
        if n < 4 or ok.sum() < 0.6 * n: continue
        al = float(np.nanmax(q[:max(3, int(0.24 / paso))])); 
        if al - as_ < 0.06: continue                                             # sin brazo, o no se ve
        me = as_ + 0.5 * (al - as_); k = 0; i = next(i for i in range(n) if ok[i] and q[i] >= al - 0.03)
        while i < n and (not ok[i] or q[i] > me): i += 1
        if i >= n: continue                                                      # un cojín apoyado en el brazo: no se sabe dónde acaba
        R[s] = (round(al, 3), round(i * paso, 3))
    return dict(asiento=round(as_, 3), brazos=R)


def poner(t, objs, X):
    """o["sofa"]["alto_asiento"] y ["alto_brazo"], en metros desde el pie del sofá → cuántos"""
    n = 0; X = X.astype(float)
    for o in objs:
        b = o["caja"]; fr = str(o.get("frente") or "")
        if o["tipo"] not in ("sofa", "sillon") or fr[:1] not in ("x", "y") or o.get("partes"): continue
        m = medir(X, b, fr)
        if not m: continue
        as_ = m["asiento"] - b["z0"]; al = [a - b["z0"] for a, _ in m["brazos"].values() if 0.06 <= a - m["asiento"] <= 0.32 and a <= b["z1"] - 0.03]
        if not 0.33 <= as_ <= 0.56 or b["z1"] - m["asiento"] < 0.20: continue
        d = o.setdefault("sofa", {}); d["alto_asiento"] = round(as_, 3)
        if al: d["alto_brazo"] = round(min(al) if max(al) - min(al) > 0.10 else sum(al) / len(al), 3)      # si uno sube mucho más, es que lleva algo encima
        n += 1; t.log(f"{o.get('nombre', o['tipo'])}: asiento a {as_:.2f} m" + (f" y brazos a {d['alto_brazo']:.2f}" if al else "") + ", medidos")
    return n
