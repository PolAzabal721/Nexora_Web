"""(30 dic, Pol: «las sillas no se acaban de poner bien ajustadas a la mesa: o la atraviesan o se meten en la pared») Las sillas se ordenaban alrededor de la mesa y siempre 12 cm por debajo, se vieran como se vieran.
Contra las medidas reales de 75 sillas: donde las ve el detector, 6 cm de error; ordenadas, 25. Así que cada una va donde se vio, con dos topes: el respaldo, por fuera del tablero, y nada dentro de la pared."""
import math
import numpy as np

FUERA = 0.025                                                                 # lo que asoma, como poco, la cara del respaldo por fuera del canto


def _al_canto(m, P):
    """metros de cada punto al canto de la mesa m (negativo, encima del tablero)"""
    b = m["caja"]; d = np.atleast_2d(P) - [b["cx"], b["cy"]]
    if m.get("redonda") or m.get("forma") == "redonda" or m.get("estilo") == "redonda": return np.hypot(d[:, 0], d[:, 1]) - (b["sx"] + b["sy"]) / 4
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); q = np.abs(np.c_[d @ [c, s], d @ [-s, c]]) - [b["sx"] / 2, b["sy"] / 2]; return np.where((q > 0).all(1), np.hypot(q[:, 0], q[:, 1]), q.max(1))


def hacia_fuera(m, p):
    """dirección, recta con la mesa, por la que se sale antes desde p"""
    b = m["caja"]; d = np.array([p[0] - b["cx"], p[1] - b["cy"]])
    if m.get("redonda") or m.get("forma") == "redonda" or m.get("estilo") == "redonda": return d / max(1e-6, np.hypot(*d))
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); x, y = float(d @ [c, s]), float(d @ [-s, c]); return np.array([c, s]) * math.copysign(1, x) if abs(x) - b["sx"] / 2 > abs(y) - b["sy"] / 2 else np.array([-s, c]) * math.copysign(1, y)


def espalda(b):
    """hacia dónde queda su respaldo, y tres puntos de la cara de dentro"""
    n = np.array([-math.sin(b["yaw"]), math.cos(b["yaw"])]); l = np.array([n[1], -n[0]]); h, w = b["sy"] / 2, 0.40 * b["sx"]; p = np.array([b["cx"], b["cy"]]); return n, p + n * (h - 0.06) + np.outer([-w, 0, w], l)


def fuera_del_tablero(o, m):
    """la saca por detrás lo justo para que el respaldo no atraviese el tablero → metros"""
    b, q = o["caja"], m["caja"]
    if b["z1"] < q["z1"] - 0.04 or b["z0"] > q["z1"] or q["z0"] > b["z1"]: return 0.0      # un taburete cabe entero debajo
    n, R = espalda(b)
    if _al_canto(m, np.vstack([R, [[b["cx"], b["cy"]]]])).min() > 0.6 * max(b["sx"], b["sy"]): return 0.0
    if _al_canto(m, R).min() < FUERA and n @ hacia_fuera(m, (b["cx"], b["cy"])) < 0.5: n = hacia_fuera(m, (b["cx"], b["cy"])); b["yaw"] = float(math.atan2(-n[0], n[1])); R = espalda(b)[1]      # medio metida y con el respaldo hacia dentro: mira a la mesa
    k = 0.0
    while _al_canto(m, R + n * k).min() < FUERA and k < 1.2: k += 0.01
    b["cx"], b["cy"] = float(b["cx"] + n[0] * k), float(b["cy"] + n[1] * k); return k


def poner(t, objs, muros=None, cosas=()):
    """→ cuántas sillas cambian de sitio más de 3 cm"""
    import choques
    S = [o for o in objs if o["tipo"] == "silla" and o.get("caja_vista") and o.get("estilo") not in ("reposapies", "puf") and not o.get("clonada")]; M = [o for o in objs if o["tipo"] == "mesa" and o["caja"]["z1"] > 0.55]; n = 0; T = []
    if not S or not M: return 0
    for o in S:
        b, v = o["caja"], o["caja_vista"]; de = np.array([b["cx"], b["cy"]]); m = min(M, key=lambda q: float(_al_canto(q, [[v["cx"], v["cy"]]])[0])); mb, mv = m["caja"], m.get("caja_vista") or m["caja"]; mo = np.array([mb["cx"] - mv["cx"], mb["cy"] - mv["cy"]]); mo = mo if np.hypot(*mo) < 0.6 else 0 * mo
        if float(_al_canto(m, [[v["cx"], v["cy"]]])[0]) > 1.0: continue        # lejos de la mesa: ya va por su cuenta
        p = np.array([v["cx"], v["cy"]]) + mo; b["cx"], b["cy"] = float(p[0]), float(p[1])      # (si la mesa se ha movido, la silla con ella)
        for q in M: fuera_del_tablero(o, q)
        T.append((o, de))
    if muros:
        import habitacion as hb
        for o, _ in T:
            b = dict(o["caja"]); k = hb.meter(b, muros)
            if 0.01 < k < 0.6: o["caja"].update(b)
    for o, de in T:
        b = o["caja"]; v = np.array([b["cx"], b["cy"]]) - de; b["cx"], b["cy"] = float(de[0]), float(de[1]); choques._mover(o, v, cosas or []); n += float(np.hypot(*v)) > 0.03
    if n: t.log(f"sillas donde se vieron: {n} de {len(T)}, con el respaldo por fuera de la mesa")
    return n
