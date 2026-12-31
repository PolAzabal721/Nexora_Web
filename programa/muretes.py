"""(24 dic) El murete de debajo de una ventana. En muchas casas la ventana está metida hacia dentro del muro y debajo queda un poyete hondo con su repisa (y el radiador delante). La pared se dibujaba en el plano de la
ventana: el radiador quedaba en el aire y se perdía la repisa. Se ve en la nube: puntos horizontales a la altura del alféizar y, debajo, una pared más adelantada."""
import math
import numpy as np

NO = ("armario", "mueble_bajo", "sofa", "sillon", "cama", "mesa", "mesita", "electrodomestico", "estanteria", "silla", "tele")


def _marco(w): a, b = np.array(w["a"], float), np.array(w["b"], float); L = float(np.hypot(*(b - a))); e = (b - a) / max(L, 1e-6); return a, e, np.array([e[1], -e[0]]), L


def _celdas(u, v, m, u0, u1, v0, v1, c=0.1):
    """qué parte de las casillas de 10 cm de [u0, u1] × [v0, v1] tiene algún punto"""
    k = m & (u > u0) & (u < u1) & (v > v0) & (v < v1); n = max(1, round((u1 - u0) / c)) * max(1, round((v1 - v0) / c)); return len(np.unique(np.floor(np.c_[u[k] - u0, v[k] - v0] / c).astype(int), axis=0)) / n


def medir(w, v, X, N, objs=()):
    """w: pared; v: ventana → dict(u0, u1, fondo, alto) o None"""
    a, e, n, L = _marco(w); q = X[:, :2] - a; u, d, z = q @ e, q @ n, X[:, 2]; u0, u1, zv = max(0.0, v["u0"]), min(L, v["u1"]), v["z0"]
    if not 0.35 < zv < 1.45 or u1 - u0 < 0.45: return None
    k = (u > -0.05) & (u < L + 0.05) & (d > -0.10) & (d < 0.95) & (z < zv + 0.25); u, d, z, M, P = u[k], d[k], z[k], N[k], X[k]; libre = np.ones(len(u), bool)
    for o in objs:
        if o["tipo"] not in NO: continue
        b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); r = P[:, :2] - [b["cx"], b["cy"]]; libre &= ~((np.abs(r @ [c, s]) < b["sx"] / 2 + 0.05) & (np.abs(r @ [-s, c]) < b["sy"] / 2 + 0.05) & (z < b["z1"] + 0.03))
    ho, ve = libre & (np.abs(M[:, 2]) > 0.8), libre & (np.abs(M[:, :2] @ n) > 0.75); en = ho & (u > u0) & (u < u1) & (z > max(0.3, zv - 0.45)) & (z < zv + 0.12) & (d > 0.03)
    if en.sum() < 60: return None
    h, b = np.histogram(z[en], bins=np.arange(0.2, 1.7, 0.02)); h = np.convolve(h, [1, 1, 1], "same"); zs = float(b[int(h.argmax())] + 0.01); re = ho & (np.abs(z - zs) < 0.04); D = d[re & (u > u0) & (u < u1) & (d > 0.03)]
    if len(D) < 60: return None
    g_ = np.arange(0.0, 0.95, 0.05); H = np.array([_celdas(u, d, re, u0, u1, x, x + 0.05, 0.05) for x in g_]); fondo = 0.0      # la repisa, por tiras de 5 cm: hasta dónde llega sin cortarse
    for x, f in zip(g_, H):
        if f < 0.22 and x > 0.10: break
        fondo = x + 0.05
    if not 0.14 <= fondo <= 0.65 or _celdas(u, d, re, u0, u1, 0.04, fondo) < 0.35: return None
    me = max(((_celdas(u, z, ve & (np.abs(d - x) < 0.035), u0, u1, 0.12, zs - 0.05), x) for x in np.arange(fondo - 0.08, fondo + 0.061, 0.02)), default=(0, fondo)); atras = _celdas(u, z, ve & (np.abs(d) < 0.06), u0, u1, 0.12, zs - 0.05)
    if me[0] < 0.18 or me[0] < 1.5 * atras: return None
    F = float(np.median(d[ve & (np.abs(d - me[1]) < 0.035) & (u > u0) & (u < u1) & (z > 0.12) & (z < zs - 0.05)])); hay = lambda x0, x1: max(_celdas(u, z, ve & (np.abs(d - F) < 0.05), x0, x1, 0.12, zs - 0.05), _celdas(u, d, re, x0, x1, 0.04, max(0.14, F)))
    while u0 > 0.05 and hay(max(0.0, u0 - 0.15), u0) > 0.25: u0 = max(0.0, u0 - 0.15)
    while u1 < L - 0.05 and hay(u1, min(L, u1 + 0.15)) > 0.25: u1 = min(L, u1 + 0.15)
    u0, u1 = 0.0 if u0 < 0.3 else u0, L if u1 > L - 0.3 else u1; return dict(u0=round(u0, 3), u1=round(u1, 3), fondo=round(F, 3), alto=round(zs, 3))


QUE = {"radiador": ["a white radiator under a window", "a column radiator", "a panel radiator on the wall"], "murete": ["a low wall under a window with a window sill", "a painted wall below a window"],
       "mueble": ["a low cabinet under a window", "a sofa", "a chair", "a table with a tablecloth", "a radiator cover"], "cortina": ["a curtain"]}


def de_verdad(cams, w, q, notas=None):
    """(25 dic) un radiador, su cubierta o un mueble debajo de la ventana también son un plano adelantado con su repisa: se endereza ese frente y se mira qué es → probabilidad de que sea un murete, o None si no se ve"""
    import geometria as g
    a, e, n, L = _marco(w); la = q["u1"] - q["u0"]; k = max(1, round(la / 1.2)); F = []; o = a + e * q["u0"] + n * q["fondo"]
    for r in range(k):
        im, c = g.textura_nitida(cams, np.array([*(o + e * la / k * r), 0.0]), np.array([*e, 0.0]), np.array([0, 0, 1.0]), la / k, q["alto"] + 0.12, normal=np.array([*n, 0.0]), px_m=260, max_cams=6)
        if c > 0.4: F.append(im)
    if not F: return None
    if notas is None:
        import plantas, verificador
        from PIL import Image
        M = verificador._siglip(); notas = lambda L: plantas._notas(M, [Image.fromarray(np.ascontiguousarray(z)) for z in L], QUE)
    return float(notas(F)["murete"])


def con_banera(w, objs):
    """¿hay una bañera a lo largo de esa pared?"""
    a = np.asarray(w["a"], float); d = np.asarray(w["b"], float) - a; L = float(np.hypot(*d)); d = d / max(L, 1e-6)
    for o in objs:
        if o["tipo"] != "banera" or o.get("estilo") == "ducha": continue
        q = np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a; e = np.array([np.cos(o["caja"]["yaw"]), np.sin(o["caja"]["yaw"])])
        if 0 < q @ d < L and abs(q @ [-d[1], d[0]]) < min(o["caja"]["sx"], o["caja"]["sy"]) / 2 + 0.12 and abs(e @ d) > 0.9 and o["caja"]["sx"] >= o["caja"]["sy"]: return True
    return False


def poner(t, esc, X, N, cams=None):
    n = 0
    for w in esc["paredes"]:
        w.pop("muretes", None); R = []
        if any(q["pared"] == w["nombre"] and q["u1"] > v["u0"] and q["u0"] < v["u1"] for q in esc.get("encimeras") or [] for v in w.get("ventanas") or []): continue      # lo de debajo es la encimera de la cocina
        if con_banera(w, esc["objetos"]): continue                            # (31 dic) su borde a 65 cm, pegado a la ventana, parecía un murete
        for v in w.get("ventanas") or []:
            r = medir(w, v, X, N, esc["objetos"])
            if not r: continue
            p = de_verdad(cams, w, r) if cams else None
            if p is not None and p < 0.4: t.log(f"debajo de la ventana en {w['nombre']} no hay un murete, es otra cosa ({p:.2f}): {r['u1'] - r['u0']:.2f} × {r['alto']:.2f} m"); continue
            q = next((q for q in R if r["u0"] < q["u1"] + 0.3 and r["u1"] > q["u0"] - 0.3 and abs(q["fondo"] - r["fondo"]) < 0.12 and abs(q["alto"] - r["alto"]) < 0.12), None)
            if q: q.update(u0=min(q["u0"], r["u0"]), u1=max(q["u1"], r["u1"]))
            else: R.append(r)
        if R: w["muretes"] = R; n += len(R); t.log(f"murete debajo de la ventana en {w['nombre']}: " + ", ".join(f"{q['u1'] - q['u0']:.2f} m de largo, {q['fondo']:.2f} de hondo y {q['alto']:.2f} de alto" for q in R))
    return n


def delante(w, u, z=0.3):
    """cuánto sobresale la pared w a esa altura (0 si no hay murete)"""
    return max([q["fondo"] for q in w.get("muretes") or [] if q["u0"] - 0.02 < u < q["u1"] + 0.02 and z < q["alto"]] + [0.0])
