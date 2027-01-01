"""(1 ene, Pol) Los muebles largos salían cortos: el de la tele, de 2,05 m, en tres trozos de 70 cm con un hueco en medio y la tele en el borde. El detector solo coge lo que entra en cada foto, pero la nube de puntos tiene la tapa entera.
Aquí cada mueble bajo se alarga por sus puntas mientras su tapa siga, a su misma altura y con su mismo fondo, hasta que deja de verse o llega a otro mueble; y si al alargarse se junta con otro trozo igual que él, son el mismo mueble.
En las cocinas no: la encimera sigue por encima de varios muebles que sí están separados."""
import math
import numpy as np

TIPOS = ("mueble_bajo", "armario")                                          # las estanterías no: de 4 alargadas, 3 empeoraban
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


def _topes(o, otros, W, lejos, roce=0.10):
    """hasta dónde puede crecer por cada punta sin meterse en otro mueble"""
    tope = [W + lejos, W + lejos]
    for p in otros:
        if p is o or p["tipo"] in NO_ESTORBAN: continue
        x0, x1, fo, al = _tramo(o["caja"], p["caja"])
        if fo >= roce and al >= 0.15: k = int((x0 + x1) / 2 > 0); tope[k] = min(tope[k], x0 if k else -x1)
    return tope


def _andar(hay, B, W, tope):
    """desde cada punta hacia fuera mientras haya mueble; se perdona un paso de 5 cm → metros por cada lado"""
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
    return r


def sigue_el_frente(X, N, C, o, otros, lejos=1.6, parte=0.55, tono=22.0):
    """lo mismo con un armario alto, al que no se le ve la tapa: mientras siga el plano de sus puertas, de arriba abajo y del mismo color"""
    from colores_vistos import lab
    b = o["caja"]; c, a, f, W, F = _ejes(b); q = X[:, :2] - c; u, d = q @ a, q @ f; z = X[:, 2]; z0, z1 = b["z0"] + 0.15, min(b["z1"], 2.1) - 0.1
    M = [(np.abs(d - s * F) < 0.05) & (np.abs(u) < W + lejos) & (z > z0) & (z < z1) & (np.abs(N[:, :2] @ f) > 0.75) for s in (-1, 1)]; m = max(M, key=lambda m: int((m & (np.abs(u) < W)).sum())); en = m & (np.abs(u) < W)
    if en.sum() < 300 or z1 - z0 < 0.12: return [0.0, 0.0]
    B = np.arange(-W - lejos, W + lejos + PASO / 2, PASO); cu = (np.histogram2d(u[m], z[m], [B, np.arange(z0, z1 + 0.05, 0.1)])[0] >= 2).mean(1); base = float(np.median(cu[np.abs((B[:-1] + B[1:]) / 2) < W]))
    if base < 0.60: return [0.0, 0.0]
    r = _andar(cu >= parte * base, B, W, _topes(o, otros, W, lejos)); su = lab(np.median(np.asarray(C)[en].astype(np.float32), 0))
    for k, s in enumerate((-1, 1)):
        t = m & (s * u > W) & (s * u < W + r[k])
        if r[k] and (not t.any() or np.linalg.norm((lab(np.median(np.asarray(C)[t].astype(np.float32), 0)) - su) * [0.5, 1, 1]) > tono): r[k] = 0.0
    return r


def sigue(X, o, otros, C=None, lejos=1.6, parte=0.35, tono=22.0):
    """→ cuánto sigue la tapa de o por cada punta, en metros"""
    b = o["caja"]; c, a, f, W, F = _ejes(b); q = X[:, :2] - c; u, d = q @ a, q @ f; z = X[:, 2]; m = (np.abs(d) < F - 0.03) & (np.abs(u) < W + lejos); u, z = u[m], z[m]; B = np.arange(-W - lejos, W + lejos + PASO / 2, PASO); me = (B[:-1] + B[1:]) / 2
    tapa = np.histogram(u[np.abs(z - b["z1"]) < 0.045], B)[0].astype(float); suelo = np.histogram(u[z < 0.06], B)[0]; base = float(np.median(tapa[np.abs(me) < W])) if (np.abs(me) < W).any() else 0.0
    if base < 20: return [0.0, 0.0]                                           # su propia tapa casi no se ve: no se sabe
    hay = (tapa >= parte * base) & (suelo <= 0.5 * tapa); r = _andar(hay, B, W, _topes(o, otros, W, lejos))
    if C is not None:                                                         # del mismo color: el brazo del sofá de al lado, a la misma altura, no es la tapa
        from colores_vistos import lab
        en = np.abs(z - b["z1"]) < 0.045; c_ = np.asarray(C, np.float32)[m]; su = lab(np.median(c_[en & (np.abs(u) < W)], 0))
        for k, s in enumerate((-1, 1)):
            q = en & (s * u > W) & (s * u < W + r[k])
            if r[k] and np.linalg.norm((lab(np.median(c_[q], 0)) - su) * [0.5, 1, 1]) > tono: r[k] = 0.0
    return r


def sigue_el_asiento(X, o, otros, C, lejos=1.6, parte=0.75, tono=18.0):
    """(1 ene) lo mismo con un sofá: mientras siga el asiento, en casi todo su fondo, del mismo color, sin suelo a la vista y sin pared encima"""
    from colores_vistos import lab
    b = o["caja"]; c, a, f, W, F = _ejes(b); q = X[:, :2] - c; u, d = q @ a, q @ f; m = (np.abs(d) < F - 0.05) & (np.abs(u) < W + lejos); u, d, z, K = u[m], d[m], X[m][:, 2], np.asarray(C)[m].astype(np.float32); B = np.arange(-W - lejos, W + lejos + PASO / 2, PASO); D = np.arange(-F + 0.05, F, 0.1); me = (B[:-1] + B[1:]) / 2; den = np.abs(me) < W
    if len(D) < 4 or not den.any(): return [0.0, 0.0]
    s = (z > 0.28) & (z < b["z1"] + 0.12); cu = lambda k: np.histogram2d(u[k], d[k], [B, D])[0]; G = cu(s); lleno = ((G >= 2) & (cu(z < 0.07) <= G)).mean(1); pared = (cu((z > b["z1"] + 0.25) & (z < 2.1)) >= 3).mean(1); base = float(np.median(lleno[den])); i = np.digitize(u, B) - 1
    if base < 0.40: return [0.0, 0.0]                                         # casi no se ve: no se sabe
    r = _andar((lleno >= parte * base) & (pared < 0.50), B, W, _topes(o, otros, W, lejos, max(0.10, 0.5 * F)))      # un puf que le roza por delante no lo corta
    col = lambda ks: np.array([np.median(K[s & (i == k)], 0) for k in ks if (s & (i == k)).sum() > 20])
    if not any(r): return r
    su = col(np.where(den)[0])
    for k, g in enumerate((-1, 1)):
        if r[k]:
            e = col(np.where((g * me > W) & (g * me < W + r[k]))[0])
            if not len(su) or not len(e) or np.linalg.norm((lab(np.median(e, 0)) - lab(np.median(su, 0))) * [0.5, 1, 1]) > tono: r[k] = 0.0
    return r


def iguales(a, b, alto=0.05, fondo=0.12):
    """¿son dos trozos del mismo mueble? misma altura, mismo fondo y en línea"""
    p, q = a["caja"], b["caja"]
    if a["tipo"] not in TIPOS or b["tipo"] not in TIPOS or abs(p["z1"] - q["z1"]) > alto or q["z0"] > 0.35: return False
    _, _, f, _, F = _ejes(p); c2, _, f2, _, F2 = _ejes(q); d = float((c2 - np.array([p["cx"], p["cy"]])) @ f); return abs(abs(float(f @ f2)) - 1) < 0.02 and abs(d + F2 - F) < fondo and abs(d - F2 + F) < fondo


def es_cocina(objs): return any(o["tipo"] == "electrodomestico" and o.get("estilo") != "caldera" or o["tipo"] == "lavabo" for o in objs)


def _alargar(b, menos, mas):
    c, a, _, _, _ = _ejes(b); c = c + a * (mas - menos) / 2; b["cx"], b["cy"] = float(c[0]), float(c[1]); k = "sx" if b["sx"] >= b["sy"] else "sy"; b[k] = float(b[k] + menos + mas)


def sofas(t, objs, X, C, minimo=0.40):
    """los sofás cortados por la mitad, enteros → cuántos. Los que llevan saliente ya guardan su largo en «partes»"""
    n = 0
    for o in objs:
        b = o["caja"]; L = max(b["sx"], b["sy"])
        if o["tipo"] not in ("sofa", "sillon") or L < 1.1 or len(o.get("partes") or []) > 1: continue
        r = sigue_el_asiento(X, o, objs, C)
        if sum(r) < minimo: continue
        _alargar(b, *r); o["alargado"] = round(sum(r), 2); n += 1; t.log(f"{o.get('nombre')}: el asiento sigue en la nube: {L:.2f} → {max(b['sx'], b['sy']):.2f} m")
    return n


def asientos_en_linea(t, objs, X, C):
    """(1 ene, Pol: «es un sofá en forma de L») el sofá de 2,97 m de 42444474 salía como un sofá y un sillón pegados. Entre dos asientos distintos hay un brazo; si al pasar de uno a otro el asiento sigue a su altura, con la misma tela y el mismo fondo, es uno solo.
    De 11 parejas pegadas de las rondas, es la única a la que le pasa; las otras diez tienen un brazo en medio, otra tela, o son la esquina de un sofá que dobla → los objetos, con esas piezas unidas"""
    from colores_vistos import lab
    def tela(b):
        c, a, f, W, F = _ejes(b); q = X[:, :2] - c; m = (np.abs(q @ a) < W) & (np.abs(q @ f) < F) & (X[:, 2] > 0.28) & (X[:, 2] < b["z1"] + 0.1); return lab(np.median(np.asarray(C)[m].astype(np.float32), 0)) if m.sum() > 50 else None
    S = sorted([o for o in objs if o["tipo"] in ("sofa", "sillon") and len(o.get("partes") or []) < 2], key=lambda o: -max(o["caja"]["sx"], o["caja"]["sy"])); fuera = []
    for o in S:
        for q in S:
            if q is o or any(z is o or z is q for z in fuera): continue
            b = o["caja"]; c, a, f, W, F = _ejes(b); x0, x1, fo, _ = _tramo(b, q["caja"]); k = int((x0 + x1) / 2 > 0); hueco = (x0 if k else -x1) - W; sale = max(q["caja"]["sx"], q["caja"]["sy"]) if x1 - x0 < 0.8 * max(q["caja"]["sx"], q["caja"]["sy"]) else 0.0
            if abs((q["caja"]["yaw"] - b["yaw"] + math.pi / 4) % (math.pi / 2) - math.pi / 4) > math.radians(5): continue      # tres butacas en fila, cada una girada un poco (42446444)
            if not -0.25 < hueco < 0.12 or fo < 1.5 * F or sale > 2 * F + 0.20 or W < 0.6: continue
            d = X[:, :2] - c; u = d @ a * (1 if k else -1); m = (u > W - 0.15 + min(0.0, hueco)) & (u < W + 0.15 + max(0.0, hueco)) & (np.abs(d @ f) < F) & (X[:, 2] > 0.28) & (X[:, 2] < 0.95)
            if m.sum() < 60 or np.median(X[m, 2]) > 0.56: continue            # un brazo entre los dos, o no se ve
            p_, q_ = tela(b), tela(q["caja"])
            if p_ is None or q_ is None or np.linalg.norm((p_ - q_) * [0.5, 1, 1]) > 10: continue
            L = 2 * W; r = [0.0, 0.0]; r[k] = (x1 if k else -x0) - W; _alargar(b, *r); o["tipo"] = "sofa"; o["alargado"] = round(sum(r), 2); fuera.append(q); t.log(f"{o.get('nombre')} y {q.get('nombre')}: el asiento sigue de uno a otro, sin brazo en medio: un solo sofá de {L + sum(r):.2f} m")
    return [o for o in objs if not any(o is z for z in fuera)]


def poner(t, objs, X, C=None, N=None, minimo=0.45):
    """→ los objetos, con los muebles cortados ya enteros. (1 ene) Medido con las cajas que de verdad entran aquí, en 91 casas: con medio metro o más que añadir, 5 mejor y 0 peor; pidiendo solo 30 cm, 7 y 3"""
    if es_cocina(objs): return objs
    fuera = []
    for o in sorted((o for o in objs if o["tipo"] in TIPOS and 0.28 < o["caja"]["z1"] and (o["caja"]["z0"] < 0.35 or o["caja"]["z1"] >= 1.5)), key=lambda o: -max(o["caja"]["sx"], o["caja"]["sy"])):
        if any(o is f for f in fuera): continue
        vivos = [q for q in objs if not any(q is f for f in fuera)]; b = o["caja"]; r = sigue(X, o, vivos, C) if b["z1"] < 1.5 else sigue_el_frente(X, N, C, o, vivos) if N is not None and C is not None else [0.0, 0.0]; L = max(b["sx"], b["sy"])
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
