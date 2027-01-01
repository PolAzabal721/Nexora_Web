"""(1 ene, Pol) Los muebles largos salían cortos: el de la tele, de 2,05 m, en tres trozos de 70 cm con un hueco en medio y la tele en el borde. El detector solo coge lo que entra en cada foto, pero la nube de puntos tiene la tapa entera.
Aquí cada mueble bajo se alarga por sus puntas mientras su tapa siga, a su misma altura y con su mismo fondo, hasta que deja de verse o llega a otro mueble; y si al alargarse se junta con otro trozo igual que él, son el mismo mueble.
En las cocinas no: la encimera sigue por encima de varios muebles que sí están separados."""
import math
import numpy as np

TIPOS = ("mueble_bajo", "armario", "estanteria")
NO_ESTORBAN = ("alfombra", "lampara_techo", "cuadro", "cortina", "tele", "lampara_pie", "planta", "radiador")
PASO = 0.05


def _ejes(b):
    """→ (centro, eje a lo largo, eje a lo hondo, medio largo, medio fondo)"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); x, y = np.array([c, s]), np.array([-s, c]); o = np.array([b["cx"], b["cy"]], float)
    return (o, x, y, b["sx"] / 2, b["sy"] / 2) if b["sx"] >= b["sy"] else (o, y, x, b["sy"] / 2, b["sx"] / 2)


def _tramo(b, q):
    """lo que la caja q ocupa visto desde b → (desde, hasta, cuánto comparten de fondo, cuánto de alto)"""
    o, a, f, _, F = _ejes(b); c, s = math.cos(q["yaw"]), math.sin(q["yaw"]); E = np.array([[q["cx"] + c * x - s * y, q["cy"] + s * x + c * y] for x in (-q["sx"] / 2, q["sx"] / 2) for y in (-q["sy"] / 2, q["sy"] / 2)]) - o; u, d = E @ a, E @ f
    return float(u.min()), float(u.max()), float(min(d.max(), F) - max(d.min(), -F)), float(min(b["z1"], q["z1"]) - max(b["z0"], q["z0"]))


def sigue(X, o, otros, C=None, lejos=1.6, parte=0.5, tono=22.0):
    """→ cuánto sigue la tapa de o por cada punta, en metros"""
    b = o["caja"]; c, a, f, W, F = _ejes(b); q = X[:, :2] - c; u, d = q @ a, q @ f; z = X[:, 2]; m = (np.abs(d) < F - 0.03) & (np.abs(u) < W + lejos); u, z = u[m], z[m]; B = np.arange(-W - lejos, W + lejos + PASO / 2, PASO); me = (B[:-1] + B[1:]) / 2
    tapa = np.histogram(u[np.abs(z - b["z1"]) < 0.045], B)[0].astype(float); suelo = np.histogram(u[z < 0.06], B)[0]; base = float(np.median(tapa[np.abs(me) < W])) if (np.abs(me) < W).any() else 0.0
    if base < 20: return [0.0, 0.0]                                           # su propia tapa casi no se ve: no se sabe
    hay = (tapa >= parte * base) & (suelo <= 0.5 * tapa); tope = [W + lejos, W + lejos]
    for p in otros:
        if p is o or p["tipo"] in NO_ESTORBAN: continue
        x0, x1, fo, al = _tramo(b, p["caja"])
        if fo >= 0.10 and al >= 0.15: k = int((x0 + x1) / 2 > 0); tope[k] = min(tope[k], x0 if k else -x1)
    r = []
    for k, s in enumerate((-1, 1)):
        x = W + PASO / 2; llega = W; faltan = 0
        while x < tope[k]:
            i = int((s * x - B[0]) / PASO)
            if 0 <= i < len(hay) and hay[i]: llega = min(x + PASO / 2, tope[k]); faltan = 0
            else:
                faltan += 1
                if faltan > 1: break
            x += PASO
        r.append(float(max(0.0, llega - W)))
    if C is not None:                                                         # del mismo color: el brazo del sofá de al lado, a la misma altura, no es la tapa
        from colores_vistos import lab
        en = np.abs(z - b["z1"]) < 0.045; c_ = np.asarray(C, np.float32)[m]; su = lab(np.median(c_[en & (np.abs(u) < W)], 0))
        for k, s in enumerate((-1, 1)):
            q = en & (s * u > W) & (s * u < W + r[k])
            if r[k] and np.linalg.norm((lab(np.median(c_[q], 0)) - su) * [0.5, 1, 1]) > tono: r[k] = 0.0
    return r


def iguales(a, b, alto=0.05, fondo=0.12):
    """¿son dos trozos del mismo mueble? misma altura, mismo fondo y en línea"""
    p, q = a["caja"], b["caja"]
    if a["tipo"] not in TIPOS or b["tipo"] not in TIPOS or abs(p["z1"] - q["z1"]) > alto or q["z0"] > 0.35: return False
    _, _, f, _, F = _ejes(p); c2, _, f2, _, F2 = _ejes(q); d = float((c2 - np.array([p["cx"], p["cy"]])) @ f); return abs(abs(float(f @ f2)) - 1) < 0.02 and abs(d + F2 - F) < fondo and abs(d - F2 + F) < fondo


def es_cocina(objs): return any(o["tipo"] == "electrodomestico" and o.get("estilo") != "caldera" or o["tipo"] == "lavabo" for o in objs)


def _alargar(b, menos, mas):
    c, a, _, _, _ = _ejes(b); c = c + a * (mas - menos) / 2; b["cx"], b["cy"] = float(c[0]), float(c[1]); k = "sx" if b["sx"] >= b["sy"] else "sy"; b[k] = float(b[k] + menos + mas)


def poner(t, objs, X, C=None, minimo=0.30):
    """→ los objetos, con los muebles cortados ya enteros"""
    if es_cocina(objs): return objs
    fuera = []
    for o in sorted((o for o in objs if o["tipo"] in TIPOS and 0.28 < o["caja"]["z1"] < 1.5 and o["caja"]["z0"] < 0.35), key=lambda o: -max(o["caja"]["sx"], o["caja"]["sy"])):
        if any(o is f for f in fuera): continue
        vivos = [q for q in objs if not any(q is f for f in fuera)]; r = sigue(X, o, vivos, C); b = o["caja"]; L = max(b["sx"], b["sy"])
        if sum(r) < minimo: continue
        trozos = []
        for q in vivos:                                                       # por esa punta se ha juntado con otro trozo igual
            if q is o or not iguales(o, q): continue
            x0, x1, _, _ = _tramo(b, q["caja"]); k = int((x0 + x1) / 2 > 0); hueco = (x0 if k else -x1) - L / 2
            if r[k] >= 0.10 and hueco - r[k] < 0.08: trozos.append((k, (x1 if k else -x0) - L / 2, q))
        for k, hasta, q in trozos: r[k] = max(r[k], hasta); fuera.append(q)
        _alargar(b, *r); o["alargado"] = round(sum(r), 2)
        t.log(f"{o.get('nombre')}: la nube enseña que sigue: {L:.2f} → {max(b['sx'], b['sy']):.2f} m" + (f", con {', '.join(str(q.get('nombre')) for _, _, q in trozos)} (era el mismo mueble)" if trozos else ""))
    return [o for o in objs if not any(o is f for f in fuera)]
