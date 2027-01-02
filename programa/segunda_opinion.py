"""(25 dic) El segundo detector (menudo.py), como segunda opinión de lo que ya hay: qué aparato es el blanco de la cocina (una nevera baja con imanes salía de lavadora, con un voto de 0,35), y los inodoros que el primero no ve."""
import math
import numpy as np
import menudo
from comun import CFG

APARATO = {"Refrigerator": "nevera", "Washing Machine/Drying Machine": "lavadora", "Oven": "horno", "Gas stove": "cocina", "Induction Cooker": "cocina", "Dishwasher": "lavavajillas"}


def aparatos(t, objs, cams, D=None):
    """→ a cuántos les cambia lo que son"""
    D = D or menudo.mirar(t, cams); n = 0
    for o in objs:
        if o["tipo"] != "electrodomestico": continue
        V, m = menudo.que_ve(cams, D, o["caja"], minimo=0.38)
        if m < 3: continue
        P = {}
        for k, x in V.items():
            if k in APARATO: P[APARATO[k]] = P.get(APARATO[k], 0.0) + x / m
        if not P: continue
        k = max(P, key=P.get); a = o.get("estilo"); otro = P.get(a, 0.0)
        if k == a or P[k] < 0.16 or otro > 0.45 * P[k]: continue
        if k == "nevera" and o["caja"]["z1"] < 1.3 and a in ("horno", "cocina"): continue      # un horno negro de lejos también le parece una nevera
        o["estilo"] = k; n += 1; o.pop("foto_aparato", None) if a in ("lavadora", "lavavajillas") and k == "nevera" and not o.get("_foto_buena") else None
        t.log(f"{o.get('nombre')}: parecía {a or 'sin saber'}, pero en {m} fotos se ve {k} ({', '.join(f'{q} {x:.2f}' for q, x in sorted(P.items(), key=lambda z: -z[1]))})")
    return n


QUE_WC = {"inodoro": ["a toilet", "a white toilet bowl with a lid"], "banera": ["a bathtub", "a freestanding bath"], "otro": ["a washbasin", "a bathroom floor", "a cabinet"]}


def es_la_banera(b, cams, t, notas=None):
    """(31 dic) la punta de una bañera exenta, vista de lejos y con otro mueble delante, pasaba por un inodoro (0,87 en 8 fotos). En siete inodoros: 0,86 de bañera el falso; los demás, 0,31 como mucho → cuánto, o 0"""
    if notas is None:
        import plantas, verificador
        F = [f[0] for f in verificador.recortes(cams, dict(caja=b), np.load(t.ruta("nube.npz"))["xyz"].astype(float), n=5)]; notas = plantas._notas(verificador._siglip(), F, QUE_WC) if F else None
    return float(notas["banera"]) if notas and notas["banera"] >= 0.6 and notas["inodoro"] <= 0.2 else 0.0


def inodoros(t, esc, cams, D=None):
    """los inodoros que se ven y no están: pegados a la pared que tienen detrás, con su tamaño de siempre → cuántos"""
    import paredes_vistas as pv
    objs = esc["objetos"]; n = 0
    if CFG.get("inodoro_en_su_bano", True) and any(o["tipo"] in ("cama", "sofa", "sillon") for o in objs) and not any(o["tipo"] in ("lavabo", "banera") for o in objs):      # (29 dic) en un dormitorio o un salón sin lavabo ni bañera, lo blanco y redondo es una papelera, un jarrón o una lámpara: cuatro inventados en dos casas (los dos de verdad vistos hasta ahora tienen los dos)
        return 0
    D = D or menudo.mirar(t, cams)
    for G in menudo.agrupar(cams, D, clases={"Toilet"}):
        if G["veces"] < 3 and not (G["veces"] >= 2 and G["voto"] > 0.75) or G["voto"] < 0.5: continue
        X = G["X"]
        if any(o["tipo"] == "inodoro" and math.hypot(o["caja"]["cx"] - X[0], o["caja"]["cy"] - X[1]) < 0.75 for o in objs) or not 0.15 < X[2] < 0.95: continue
        me = None
        for w in esc["paredes"]:
            a, e, nor, L = pv.marco(w); u, d = float((X[:2] - a) @ e), float((X[:2] - a) @ nor)
            if 0.1 < u < L - 0.1 and -0.25 < d < 0.85 and (me is None or abs(d - 0.36) < me[0]): me = (abs(d - 0.36), w, u, a, e, nor, L)
        if me is None: continue
        _, w, u, a, e, nor, L = me; u = float(np.clip(u, 0.21, L - 0.21)); c = a + e * u + nor * 0.345; b = dict(cx=float(c[0]), cy=float(c[1]), sx=0.38, sy=0.68, yaw=float(math.atan2(e[1], e[0])), z0=0.0, z1=0.80)
        def pisa(q): k, s = math.cos(q["yaw"]), math.sin(q["yaw"]); dx, dy = c[0] - q["cx"], c[1] - q["cy"]; return abs(dx * k + dy * s) < q["sx"] / 2 - 0.05 and abs(-dx * s + dy * k) < q["sy"] / 2 - 0.05
        for o in [o for o in objs if o["tipo"] in ("silla", "mesita", "mueble_bajo", "armario", "otro", "puf", "papelera") and pisa(o["caja"]) and o["caja"]["z1"] < 1.1 and max(o["caja"]["sx"], o["caja"]["sy"]) < 0.95]: objs.remove(o); t.log(f"{o.get('nombre', o['tipo'])}: era el inodoro")
        if any(o["tipo"] in ("banera", "lavabo", "electrodomestico") and pisa(o["caja"]) for o in objs): continue
        if CFG.get("inodoro_o_banera", True) and any(o["tipo"] == "banera" and math.hypot(o["caja"]["cx"] - b["cx"], o["caja"]["cy"] - b["cy"]) < 1.3 for o in objs):
            v = es_la_banera(b, cams, t)
            if v: t.log(f"inodoro en {w['nombre']}: es la punta de la bañera ({v:.2f})"); continue
        objs.append(dict(id=max([o["id"] for o in objs] + [-1]) + 1, tipo="inodoro", nombre="inodoro", confianza=round(float(G["voto"]), 2), detecciones=int(G["veces"]), puntos=0, sin_puntos=True, desde_fotos=True, color=[238, 238, 236], texturas={}, frente="y0", caja=b)); n += 1; t.log(f"inodoro visto foto a foto en {w['nombre']}, a {u:.2f} m ({G['veces']} fotos, {G['voto']:.2f})")
    return n


ASIENTO, ARMARIO = {"Chair", "Stool", "Couch", "Bench"}, {"Cabinet/shelf", "Refrigerator", "Mirror", "Oven", "Microwave"}


def inventados(t, objs, cams, D=None):
    """(25 dic) las sillas y los armarios que el otro detector no ve nunca como tales, foto tras foto: un abrigo sobre una caja, el canto de una pared → los que hay que quitar.
    En 23 casas, las 38 sillas de verdad que se ven en tres fotos o más sacan de 0,23 para arriba y los 28 armarios, de 0,31; de las 15 sillas inventadas, cinco se quedan por debajo de 0,17, y de los 9 armarios, cuatro por debajo de 0,29"""
    D = D or menudo.mirar(t, cams); F = []
    for o in objs:
        S, tope = (ASIENTO, 0.18) if o["tipo"] == "silla" else (ARMARIO, 0.27) if o["tipo"] == "armario" and not o.get("bajo_encimera") else (None, 0)
        if S is None: continue
        V, n = menudo.que_ve(cams, D, o["caja"], minimo=0.35, entero=0.4)
        if n < 4: continue
        p = sum(x for k, x in V.items() if k in S) / n
        if p < tope: F.append(o); k = max(V, key=V.get, default=None); t.log(f"{o.get('nombre', o['tipo'])}: en {n} fotos, el otro detector no lo ve ({p:.2f}" + (f"; parece «{k}», {V[k] / n:.2f}" if k else "") + "): fuera")
    return F


COSA_EN = {"lavadora": "washing machine", "nevera": "refrigerator", "horno": "oven", "cocina": "cooker", "lavavajillas": "dishwasher", "microondas": "microwave", "caldera": "boiler", "campana": "kitchen extractor hood"}
ACABADO = {"blanco": ["a white {}", "a white enamel {} in a kitchen"], "acero": ["a stainless steel {}", "a silver metallic {}"], "negro": ["a black {}", "a {} with a black glass front"], "color": ["a red {}", "a cream coloured retro {}", "a {} hidden behind a wooden cabinet door"]}
TONO = {"blanco": [236, 236, 234], "acero": [176, 177, 178], "negro": [32, 32, 34]}


def sin_bombilla(p, c):
    """(2 ene) dos neveras blancas de 45662816 salían de acero: medían amarillento por la bombilla, y eso contaba como «de color». Si lo medido es un gris templado por una bombilla (del rojo al azul bajando, y poco), no es un aparato de color → las notas sin esa opción"""
    c = [float(v) for v in c[:3]]
    if not c[0] >= c[1] >= c[2] or c[0] - c[2] > 0.42 * c[0] or c[0] < 90 or p.get("acero", 0) >= 0.12: return p, False
    q = {k: v for k, v in p.items() if k != "color"}; z = sum(q.values()); return {k: v / max(z, 1e-6) for k, v in q.items()}, True


def acabados(t, objs, cams, X, notas=None):
    """(25 dic) un aparato blanco a la sombra mide (162, 157, 149) y se dibujaba de acero. De qué es se ve en las fotos: blanco, acero o negro → a cuántos les cambia el color"""
    n = 0
    for o in objs:
        if o["tipo"] != "electrodomestico": continue
        if notas is None:
            import plantas, verificador as ve
            F = [f[0] for f in ve.recortes(cams, o, X, n=4)]
            if not F: continue
            k = COSA_EN.get(o.get("estilo"), "home appliance"); p = plantas._notas(ve._siglip(), F, {a: [q.format(k) for q in L] for a, L in ACABADO.items()})
        else: p = notas(o)
        c = o.get("color") or [150, 150, 150]; p, _ = sin_bombilla(p, c); a = max(p, key=p.get); l = sum(c[:3]) / 3; o["acabado_ve"] = {k_: round(float(v), 2) for k_, v in p.items()}
        sombra = a == "blanco" and p[a] > 0.38 and p["acero"] < 0.12 and max(c[:3]) - min(c[:3]) < 25      # (25 dic) gris sin una pizca de acero: blanco a la sombra (la lavadora de carga por arriba de 47331696)
        if a == "color" or p[a] < (0.50 if a == "blanco" else 0.60) and not sombra: continue      # en 17 aparatos de ocho casas, los once que pasan de aquí están bien
        if a == "blanco" and l < 212 or a == "acero" and (l > 205 or l < 120) or a == "negro" and l > 85: o["color"] = list(TONO[a]); n += 1; t.log(f"{o.get('nombre')}: {a} ({p[a]:.2f}); medía {[int(v) for v in c[:3]]}")
        o["acabado"] = {"blanco": "brillo", "acero": "acero", "negro": "brillo"}[a] if not o.get("acabado") else o["acabado"]
    return n


CARGA = {"superior": ["a top loading washing machine", "a narrow washing machine with a lid on top and a plain flat front"], "frontal": ["a front loading washing machine with a round glass door"], "otra": ["a dishwasher", "a cabinet", "a tumble dryer with a door"]}


def carga(t, objs, cams, X, notas=None):
    """(25 dic) las lavadoras estrechas (40 o 45 cm) que se cargan por arriba: no llevan ojo de buey → cuántas"""
    n = 0
    for o in objs:
        b = o["caja"]
        if o["tipo"] != "electrodomestico" or o.get("estilo") != "lavadora" or min(b["sx"], b["sy"]) > 0.52 or max(b["sx"], b["sy"]) < 0.52 or b["z1"] > 1.0: continue
        if notas is None:
            import plantas, verificador as ve
            F = [f[0] for f in ve.recortes(cams, o, X, n=4)]
            if not F: continue
            p = plantas._notas(ve._siglip(), F, CARGA)
        else: p = notas(o)
        t.log(f"{o.get('nombre')}: lavadora estrecha; " + ", ".join(f"{k} {v:.2f}" for k, v in p.items()))
        if p["superior"] > max(0.45, p["frontal"]): o["carga"] = "superior"; o.pop("foto_aparato", None); n += 1
    return n


SUBE = {"escalera": ["an indoor staircase with steps", "a flight of stairs with a banister", "carpeted stairs going up"], "gato": ["a cat tree with scratching posts and platforms", "a cat scratching post tower"], "paso": ["an open doorway to another room", "an empty floor and a skirting board", "a door and a hallway"],
        "fuego": ["a wood burning stove on a hearth", "a fireplace"], "mano": ["a step ladder", "a folding ladder"], "otro": ["a shelf unit", "a wardrobe", "a chair", "a sofa", "a pile of boxes", "a table"]}


def escaleras_de_verdad(t, objs, cams, X, notas=None):
    """(29 dic) de seis «escaleras» de cinco casas, una lo era: las otras eran tres pasos de puerta, una estufa y un árbol para gatos. La de verdad da 0,95; las demás, 0,08 como mucho → cuántas quita o cambia"""
    import plantas, verificador
    n = 0
    for o in [o for o in objs if o["tipo"] == "escalera"]:
        F = [q[0] for q in verificador.recortes(cams, o, X, n=4)]
        if not F: continue
        r = dict(zip(SUBE, np.asarray((notas or (lambda I, D: plantas._por_foto(verificador._siglip(), I, D)))(F, SUBE)).mean(0))); k = max(r, key=r.get)
        if r["escalera"] > 0.4 or r[k] < 0.6: continue
        n += 1
        if k == "gato":
            o.update(tipo="estanteria", arbol_gato=True, paneles=[], textura=None, texturas={}); o["caja"]["z0"] = 0.0; o["caja"]["z1"] = max(o["caja"]["z1"], 0.8)
            for q in ("clase", "baranda", "barandilla", "peldanos", "sube"): o.pop(q, None)
            t.log(f"{o.get('nombre')}: es un árbol para gatos ({r[k]:.2f})")
        else: objs[:] = [q for q in objs if q is not o]; t.log(f"{o.get('nombre')}: no es una escalera, es {dict(paso='un paso o una puerta', fuego='una chimenea', mano='una escalera de mano', otro='otro mueble')[k]} ({r[k]:.2f}; escalera {r['escalera']:.2f}): fuera")
    return n


CRISTAL = {"tele": ["a flat screen television on a wall", "a television that is turned off", "a TV screen", "a computer monitor"], "cuadro": ["a framed poster on a wall", "a framed picture behind glass", "a movie poster", "a mirror on a wall"], "otro": ["a window", "a cabinet", "a speaker"]}


def poster_no_tele(t, objs, cams, X, notas=None):
    """(29 dic) un póster oscuro con su cristal, colgado, salía como una segunda tele. En 23 teles, él da 0,99 de cuadro y las de verdad, 0,28 como mucho. Se quita la tele, y el cuadro lo encuentra luego la pared → cuántas"""
    import plantas, verificador
    n = 0
    for o in [o for o in objs if o["tipo"] == "tele"]:
        F = [q[0] for q in verificador.recortes(cams, o, X, n=4)]
        if not F: continue
        p = float(np.asarray((notas or (lambda I, D: plantas._por_foto(verificador._siglip(), I, D)))(F, CRISTAL)).mean(0)[1])
        if p > 0.8: objs[:] = [q for q in objs if q is not o]; n += 1; t.log(f"{o.get('nombre')}: es un cuadro o un póster ({p:.2f}), no una tele")
    return n


PANTALLA = {"tele": ["a small television on a table", "a computer monitor", "a tablet or a digital photo frame"], "altavoz": ["a black wireless speaker on a table", "a loudspeaker with a fabric grille", "a hifi speaker"], "otro": ["a cardboard box", "a microwave oven", "a framed picture", "a radio alarm clock"]}


def altavoces(t, esc, cams, X, notas=None):
    """(25 dic) una «tele» de menos de medio metro encima de una mesilla: el altavoz negro, que los dos detectores toman por una pantalla → las que son altavoz, ya quitadas de los muebles"""
    import verificador as ve
    F = []
    for o in [o for o in esc["objetos"] if o["tipo"] == "tele" and max(o["caja"]["sx"], o["caja"]["sy"]) < 0.55 and o["caja"]["z1"] - o["caja"]["z0"] < 0.45]:
        if notas is None:
            import plantas
            f = [q[0] for q in ve.recortes(cams, o, X, n=4)]
            if not f: continue
            p = plantas._notas(ve._siglip(), f, PANTALLA)
        else: p = notas(o)
        t.log(f"{o.get('nombre')} de {max(o['caja']['sx'], o['caja']['sy']):.2f} m: " + ", ".join(f"{k} {v:.2f}" for k, v in sorted(p.items(), key=lambda z: -z[1])))
        if p["altavoz"] > 0.55: esc["objetos"].remove(o); F.append(o)
    return F


def poner_altavoces(t, esc, cams, F):
    """y se ponen en su mueble, mirando a la habitación"""
    import cosas
    n = 0; C = np.median([c.C[:2] for c in cams], 0) if cams else np.zeros(2)
    for o in F:
        b = o["caja"]; an, fo, yaw = (b["sx"], b["sy"], b["yaw"]) if b["sx"] >= b["sy"] else (b["sy"], b["sx"], b["yaw"] + math.pi / 2); p = np.array([b["cx"], b["cy"]]); S = [s for s in cosas.apoyos(esc) if abs(s["z"] - b["z0"]) < 0.12 and max(abs(cosas.local(s, p)[0]) - s["sx"] / 2, abs(cosas.local(s, p)[1]) - s["sy"] / 2) < 0.06]
        if not S: continue
        s = min(S, key=lambda s: abs(s["z"] - b["z0"])); v = np.array([math.sin(yaw), -math.cos(yaw)]); yaw += 0.0 if v @ (C - p) >= 0 else math.pi; L = esc.setdefault("cosas", [])
        L[:] = [q for q in L if not (abs(q["z"] - s["z"]) < 0.05 and math.hypot(q["x"] - p[0], q["y"] - p[1]) < 0.45 * an and q["tipo"] in ("altavoz", "monitor", "portatil", "caja", "telefono", "marco", "impresora", "microondas"))]
        L.append(dict(tipo="altavoz", x=float(p[0]), y=float(p[1]), z=float(s["z"]), an=round(float(an), 3), al=round(float(max(0.08, b["z1"] - s["z"])), 3), fo=round(float(max(fo, 0.45 * an, 0.08)), 3), yaw=float(yaw), color=list(o["color"]), de=s["de"], veces=int(o.get("detecciones", 3)), voto=0.8, que="altavoz", aparato="caja", acabado="negro" if max(o["color"]) < 90 else None)); n += 1; t.log(f"altavoz de {an:.2f} × {b['z1'] - s['z']:.2f} m donde salía una tele")
    return n


PIANO = {"piano": ["an upright piano", "a wooden upright piano against a wall", "a piano keyboard with its lid closed"], "otro": ["a sideboard", "a chest of drawers", "a desk", "a bookcase", "a wall cabinet", "a kitchen cabinet"]}


def piano_de_pared(t, objs, cams, X, notas=None):
    """(30 dic) un piano de pared mide siempre lo mismo (1,4-1,55 m de ancho, 1-1,35 de alto) y se decía que era un mueble; como solo se ve bien lo de arriba, un mueble colgado → cuántos"""
    n = 0
    for o in objs:
        b = o["caja"]; an, ho = max(b["sx"], b["sy"]), min(b["sx"], b["sy"])
        if o["tipo"] not in ("armario", "mueble_bajo", "mesa") or o.get("bajo_encimera") or o.get("de_cocina") or not 1.2 < an < 1.72 or ho > 0.80 or not 0.95 < b["z1"] < 1.42: continue
        if notas: q = notas(o)
        else:
            import plantas, verificador
            F = [f[0] for f in verificador.recortes(cams, dict(o, caja=dict(b, z0=0.0)), X, n=4)]; q = plantas._notas(verificador._siglip(), F, PIANO) if F else None
        if not q: continue
        if q["piano"] > 0.25: t.log(f"{o.get('nombre')}: ¿un piano de pared? {q['piano']:.2f}")
        if q["piano"] < 0.70: continue
        a = b["yaw"] + (math.pi / 2 if b["sx"] >= b["sy"] else 0.0); nv = np.array([math.cos(a), math.sin(a)]); c = np.array([b["cx"], b["cy"]]); ce = np.mean([np.asarray(q_.C)[:2] for q_ in cams], 0); nv = nv if (ce - c) @ nv > 0 else -nv; k = max(0.0, 0.60 - ho) / 2      # se midió hasta el mueble de arriba: el teclado sale por delante, hacia la sala
        b.update(cx=float(c[0] + nv[0] * k), cy=float(c[1] + nv[1] * k), sx=1.48, sy=float(max(0.60, min(ho, 0.68))), yaw=float(math.atan2(nv[0], -nv[1])))      # el modelo mira a -y
        b["z0"] = 0.0; o["tipo"] = "piano"; o["nombre"] = "piano"; [o.pop(k_, None) for k_ in ("paneles", "con_marco", "tirador", "texturas", "patas")]; n += 1
    return n


def del_bano(esc, est):
    """(1 ene) en un baño no hay lavavajillas ni horno: el aparato bajo es la lavadora (o la secadora). Solo si no es también cocina: ni encimera, ni nevera, ni fregadero → los que cambian"""
    O = esc["objetos"]
    if not any(o["tipo"] in ("inodoro", "banera") for o in O) or esc.get("encimeras") or any(o.get("estilo") in ("nevera", "fregadero") or o["tipo"] == "electrodomestico" and (o.get("campana") or o["caja"]["z1"] >= 1.4 and o.get("estilo") != "caldera") for o in O): return []
    r = []
    for o in O:
        if o["tipo"] != "electrodomestico" or o["caja"]["z1"] >= 1.1 or o["caja"]["z0"] > 0.3: continue
        d = est.get(o["id"]) or {}; a = o.get("estilo") or (max(d, key=d.get) if d else None)
        if a in ("lavavajillas", "horno", "cocina"): o["estilo"] = "lavadora"; r.append((o.get("nombre"), a))
    return r
