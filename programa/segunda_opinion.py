"""(25 dic) El segundo detector (menudo.py), como segunda opinión de lo que ya hay: qué aparato es el blanco de la cocina (una nevera baja con imanes salía de lavadora, con un voto de 0,35), y los inodoros que el primero no ve."""
import math
import numpy as np
import menudo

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


def inodoros(t, esc, cams, D=None):
    """los inodoros que se ven y no están: pegados a la pared que tienen detrás, con su tamaño de siempre → cuántos"""
    import paredes_vistas as pv
    D = D or menudo.mirar(t, cams); objs = esc["objetos"]; n = 0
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
        a = max(p, key=p.get); c = o.get("color") or [150, 150, 150]; l = sum(c[:3]) / 3; o["acabado_ve"] = {k_: round(float(v), 2) for k_, v in p.items()}
        if a == "color" or p[a] < (0.50 if a == "blanco" else 0.60): continue      # en 17 aparatos de ocho casas, los once que pasan de aquí están bien
        if a == "blanco" and l < 212 or a == "acero" and (l > 205 or l < 120) or a == "negro" and l > 85: o["color"] = list(TONO[a]); n += 1; t.log(f"{o.get('nombre')}: {a} ({p[a]:.2f}); medía {[int(v) for v in c[:3]]}")
        o["acabado"] = {"blanco": "brillo", "acero": "acero", "negro": "brillo"}[a] if not o.get("acabado") else o["acabado"]
    return n
