"""(30 dic) El color del asiento, por los puntos que miran hacia arriba a su altura. El de la silla entera mezcla patas, sombra y suelo: un taburete blanco de patas verdes salía negro."""
import math
import numpy as np


def _croma(c): c = np.asarray(c, float); return c / max(1.0, c.sum())


def medir(o, X, N, C, minimo=150):
    """→ (color, altura, cuántos puntos) o None"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; m = (np.abs(d @ [c, s]) < 0.36 * b["sx"]) & (np.abs(d @ [-s, c]) < 0.36 * b["sy"]) & (N[:, 2] > 0.8) & (X[:, 2] > 0.30) & (X[:, 2] < 0.62)
    if m.sum() < minimo: return None
    h, e = np.histogram(X[m][:, 2], np.arange(0.30, 0.66, 0.03)); k = e[h.argmax()]; q = m & (X[:, 2] > k - 0.03) & (X[:, 2] < k + 0.06)
    if q.sum() < minimo or q.sum() < 0.6 * m.sum(): return None
    P = C[q].astype(float); l = P.sum(1); P = P[l >= np.percentile(l, 40)]
    return ([int(v) for v in np.median(P, 0)], float(k + 0.015), int(q.sum())) if P.std(0).max() < 42 else None      # muchos colores juntos: hay algo encima


def poner(t, objs, X, N, C):
    """→ cuántas cambia"""
    n = 0; X, N = X.astype(float), N.astype(float)
    for o in objs:
        es = o.get("estilo")
        if o["tipo"] != "silla" or es not in ("taburete", "madera") or o.get("tela") or o.get("material") == "piel" or es == "madera" and (o.get("color_asiento") or o.get("tapizada")): continue
        r = medir(o, X, N, C, 150 if es == "taburete" else 600)
        if not r or es == "taburete" and abs(r[1] - o["caja"]["z1"]) > 0.12: continue
        a, b = np.array(o["color"][:3], float), np.array(r[0], float)
        if abs(a.sum() - b.sum()) < 90 and np.abs(_croma(a) - _croma(b)).max() < 0.05: continue      # el mismo, con otra luz
        if es == "taburete": o["color_patas"] = list(o.get("color_patas") or o["color"]); o["color"] = r[0]
        else: o["color_asiento"] = r[0]; o["asiento_que"] = "madera" if r[0][0] - r[0][2] > 0.35 * max(r[0]) else "tela"
        n += 1; t.log(f"{o.get('nombre')}: el asiento se ve {r[0]} desde arriba ({r[2]} puntos), y el resto {[int(v) for v in a]}")
    return n
