"""(24 dic) Qué silla es: de madera, de palillos, tapizada, de respaldo alto, de patín (el pie cromado que hace de muelle), de concha, de tela con patas finas, de chapa, de oficina, butaca o taburete.
Mira hasta cuatro fotos de cada una con SigLIP y junta a las que rodean la misma mesa: suelen ser iguales, y lo que en una sola foto son dudas, entre cuatro queda claro.
Antes cada silla iba por su cuenta con CLIP y en la misma mesa salían una de oficina, otra de madera y otra tapizada."""
import math, os
import numpy as np
from comun import CFG
from PIL import Image

QUE = {
    "madera": ["a wooden dining chair with a slatted back", "a plain wooden chair"], "palillos": ["a Windsor chair with a spindle back", "a wooden chair with thin vertical spindles"],
    "clasica": ["an antique mahogany dining chair with a carved shield back", "a Chippendale dining chair with a pierced splat back", "a traditional dark wood dining chair with an openwork back and a padded seat"],
    "tapizada": ["a wooden dining chair with a padded seat and padded back", "a dining chair with a wooden frame and an upholstered seat"],
    "alta": ["a fully upholstered dining chair with a tall straight back and four square wooden legs", "a high-back parsons chair with wooden legs"],
    "patin": ["a cantilever dining chair with a chrome frame", "a leather dining chair on a bent chrome tube base", "a modern high back leather dining chair with a chrome metal foot"],
    "moderna": ["a modern fabric chair with a curved back and thin metal legs", "a velvet dining chair with black metal legs"], "concha": ["a molded plastic shell chair with wooden legs", "an Eames style plastic chair", "a molded plywood shell chair with thin metal legs", "a leather shell chair with black metal legs"],
    "tubo": ["a school chair with a metal tube frame and a plywood seat and back", "a stackable chair with metal legs and a wooden seat"],
    "chapa": ["an industrial metal chair", "a Tolix chair"], "oficina": ["an office swivel chair on wheels", "a desk chair with a five-star base and casters"],
    "butaca": ["an upholstered armchair", "a slipper chair or accent chair"], "taburete": ["a backless wooden stool", "a round stool without a backrest"],
    "barra": ["an upholstered bar stool with a backrest on a chrome pedestal", "a swivel bar stool with a round metal base"], "barra_patas": ["a tall bar chair with four legs and a backrest", "a high kitchen counter chair with a footrest"], "mimbre": ["a wicker or rattan chair"]}
ACOLCHADA = {"lisa": ["a chair with a smooth hard plastic shell"], "capitone": ["a chair with a tufted padded shell", "a chair with diamond quilted upholstery"]}
RUEDAS = {"ruedas": ["an office chair with a five-star base on wheels", "a swivel chair with a gas lift and casters"], "patas": ["a chair with four legs in front of a desk", "a folding chair next to a desk", "a dining chair standing at a desk"]}      # al lado de un escritorio cualquier silla parece de oficina: se mira el pie
ACOLCHADAS = ("butaca", "tapizada", "oficina", "alta", "patin", "moderna", "barra")      # las que van forradas: de piel o de tela
IGUAL = {"mimbre": "madera"}                                                   # las que no tienen modelo propio se dibujan con el más parecido
TUBO = {"negras": (["black"], [28, 28, 30]), "grises": (["dark grey", "grey"], [94, 97, 99]), "verdes": (["green"], [44, 92, 68]), "azules": (["blue"], [50, 78, 126]), "rojas": (["red"], [150, 42, 38]), "blancas": (["white"], [232, 231, 228]), "metal": (["chrome", "silver"], [205, 206, 208]), "marrones": (["brown"], [84, 62, 48])}      # el armazón de una silla de colegio
RARAS = {"chapa": 0.45, "mimbre": 0.7}                                        # hay pocas en las casas: hace falta verlas más claras


def por_medidas(o, d):
    """lo que no puede ser por tamaño"""
    b = o["caja"]; corto = min(b["sx"], b["sy"]); d = dict(d); z = b["z1"]
    if z > (0.92 if corto < 0.54 else 1.02) or corto < 0.40: d["butaca"] = d["butaca"] * 0.05
    if z > 0.80 and not (b["z0"] > 0.3): d["taburete"] = d["taburete"] * 0.1
    if z < 0.84:                                                              # un taburete de barra con respaldo pasa de 85 cm
        for k in ("barra", "barra_patas"): d[k] = d.get(k, 0) * 0.15
    if z > 0.97:
        for k in ("concha", "moderna", "chapa"): d[k] = d[k] * 0.3
    if 0.91 < z <= 0.97 and CFG.get("concha_baja", True): d["concha"] = d["concha"] * 0.35      # (31 dic) una carcasa de plástico no pasa de 85 cm: tres juegos de sillas de respaldo alto, borrosas, salían así
    if z < 0.70: d["alta"] = d["alta"] * 0.2; d["patin"] = d["patin"] * 0.4
    if z < 0.84: d["clasica"] = d.get("clasica", 0) * 0.3
    for k, v in RARAS.items(): d[k] = d.get(k, 0) * v
    s = sum(d.values()) or 1; return {k: v / s for k, v in d.items()}


ALTA_DE = {"madera": ["a wooden bar chair with an open back", "a white painted wooden high chair at a kitchen counter"], "forrada": ["a bar stool fully upholstered in fabric or leather", "a padded bar stool with an upholstered back"], "plastico": ["a plastic shell bar stool"], "metal": ["a metal bar stool"]}
ALTA_RESPALDO = {"aspa": ["a chair with a cross back, an X shaped backrest"], "tablas": ["a chair with horizontal slats in the backrest"], "barrotes": ["a chair with vertical spindles in the backrest"], "cerrado": ["a chair with a solid padded backrest"]}
ALTA_COJIN = {"cojin": ["a wooden chair with a loose cushion tied on the seat"], "sin": ["a bare wooden chair without cushion"]}


def alta_de_madera(t, g, cams, X, notas=None):
    """(30 dic) la silla alta de cocina, de madera pintada con su aspa, salía forrada entera. La de verdad da 0,95 de madera; una forrada de piel, 0,07 → o["alta_madera"] = "aspa" | "tablas" | "barrotes" y o["cojin_atado"]"""
    if notas is None:
        import plantas, verificador
        F = [f[0] for o in g[:3] for f in verificador.recortes(cams, dict(o, caja=o.get("caja_vista") or o["caja"]), X, n=4)]
        if not F: return None
        notas = lambda D: plantas._notas(verificador._siglip(), F, D)
    d = notas(ALTA_DE)
    if d["madera"] < 0.60: return None
    r = notas(ALTA_RESPALDO); r = max((k for k in r if k != "cerrado"), key=r.get); c = notas(ALTA_COJIN)["cojin"] > 0.6
    for o in g: o["alta_madera"] = r; o["cojin_atado"] = c
    t.log(f"sillas altas de madera ({d['madera']:.2f}), respaldo de {r}" + (", con cojín atado" if c else "")); return r


RESPALDO_OFICINA = {"malla": ["an office chair with a black mesh back", "an ergonomic chair with a see-through net backrest"], "acolchada": ["an office chair with a padded fabric back", "a leather executive office chair", "a gaming chair"], "otra": ["a wooden chair", "a plastic chair"]}


def de_malla(t, objs, cams, X, notas=None):
    """(30 dic) la de oficina con el respaldo de malla salía gris y acolchada: por la malla se ve lo de detrás y ese era su color. En siete, las dos de malla dan 0,71 y 0,78; las otras, 0,31 o menos → cuántas"""
    n = 0
    for o in objs:
        if o["tipo"] != "silla" or o.get("estilo") != "oficina" or "respaldo_red" in o: continue
        if notas is None:
            import plantas, verificador
            F = [f[0] for f in verificador.recortes(cams, dict(o, caja=o.get("caja_vista") or o["caja"]), X, n=4)]
            if not F: continue
            p = plantas._notas(verificador._siglip(), F, RESPALDO_OFICINA)["malla"]
        else: p = notas(o)
        o["respaldo_red"] = bool(p > 0.55)
        if o["respaldo_red"]:
            n += 1
            if max(o["color"]) < 140 and max(o["color"]) - min(o["color"]) < 45: o["color"] = [34, 34, 36]
            t.log(f"{o.get('nombre')}: respaldo de malla ({p:.2f}), color {o['color']}")
    return n


def alrededor(m, objs, cerca=0.45):
    """las sillas de comedor (ni taburetes ni reposapiés) pegadas a una mesa"""
    b = m["caja"]; c, n = math.cos(b["yaw"]), math.sin(b["yaw"]); r = []
    for s in objs:
        q = s["caja"]
        if s["tipo"] != "silla" or s.get("_baja") or not 0.70 < q["z1"] < 1.15: continue
        dx, dy = q["cx"] - b["cx"], q["cy"] - b["cy"]
        if math.hypot(max(0, abs(dx * c + dy * n) - b["sx"] / 2), max(0, abs(-dx * n + dy * c) - b["sy"] / 2)) < cerca: r.append(s)
    return r


def mesas_de_comer(t, objs, alto=0.74):
    """(1 ene, Pol) una mesa con tres sillas o más alrededor no mide 42 cm: a la de cristal, la nube solo le veía las patas. Salía de centro, con seis sillas de comedor a su lado, y cada silla de un modelo → cuántas se suben"""
    n = 0
    for m in objs:
        b = m["caja"]
        if m["tipo"] != "mesa" or b["z1"] >= 0.62 or min(b["sx"], b["sy"]) < 0.45: continue
        k = len(alrededor(m, objs))
        if k >= 3: t.log(f"{m.get('nombre')}: con {k} sillas alrededor es de comer: de {b['z1']:.2f} a {alto:.2f} m de alto"); b["z1"] = float(b["z0"] * 0 + alto); n += 1
    return n


def grupos(objs):
    """las sillas de cada mesa: [[silla…]…]; las sueltas, cada una en su grupo"""
    S = [o for o in objs if o["tipo"] == "silla" and not o.get("_baja")]; M = [o for o in objs if o["tipo"] == "mesa" and (o["caja"]["z1"] > 0.6 or o["caja"]["z1"] > 0.38 and len(alrededor(o, objs)) >= 2) or o["tipo"] in ("armario", "mueble_bajo") and 0.8 < o["caja"]["z1"] < 1.25 and o["caja"]["z0"] < 0.4]; G = {}      # también las de una isla o una barra
    for s in S:
        me = None
        for m in M:
            b = m["caja"]; c, n = math.cos(b["yaw"]), math.sin(b["yaw"]); dx, dy = s["caja"]["cx"] - b["cx"], s["caja"]["cy"] - b["cy"]; d = math.hypot(max(0, abs(dx * c + dy * n) - b["sx"] / 2), max(0, abs(-dx * n + dy * c) - b["sy"] / 2))
            if d < 0.75 and (me is None or d < me[0]): me = (d, m["id"])
        G.setdefault(("m", me[1]) if me else ("s", s["id"]), []).append(s)
    return list(G.values())


def juntar(D, suelo=0.02):
    """D: [{clase: prob}] de sillas de la misma mesa → la probabilidad de que todas sean de cada clase (con un mínimo, para que una foto mala no mande)"""
    if len(D) == 1: return dict(D[0])
    K = list(D[0]); l = np.array([[math.log((1 - suelo * len(K)) * d[k] + suelo) for k in K] for d in D]).sum(0); p = np.exp(l - l.max()); p /= p.sum(); return dict(zip(K, map(float, p)))


def mirar(t, S, cams, X, vistas=4):
    """→ {id: ({clase: prob}, {lisa/capitone: prob}, fotos)}"""
    import plantas, verificador
    M = verificador._siglip(); out = {}
    for o in S:
        I_ = []
        v = dict(o, caja=o.get("caja_vista") or o["caja"])                    # donde se vio, no donde se ha colocado alrededor de la mesa
        try: I_ = [f[0] for f in verificador.recortes(cams, v, X, n=vistas)]
        except Exception as e: t.log(f"{o.get('nombre')}: fotos: {e}")
        r = t.ruta("recortes", "obj%02d.jpg" % o["id"])
        if not I_ and os.path.exists(r): I_ = [Image.open(r).convert("RGB")]
        if I_: out[o["id"]] = (plantas._notas(M, I_, QUE), plantas._notas(M, I_, ACOLCHADA), len(I_)); d = out[o["id"]][0]
        if max(d, key=d.get) == "oficina":
            r = plantas._notas(M, I_, RUEDAS)["ruedas"]; t.log(f"{o.get('nombre')}: ¿con ruedas? {r:.2f}")
            if r < 0.5 and not (CFG.get("oficina_alta", True) and v["caja"]["z1"] > 1.10 and d["oficina"] > 0.60):      # (30 dic) una de despacho de 1,16 m, con los pies detrás de la mesa, pasaba a silla de comedor; de esa altura casi no hay otras
                d["oficina"] *= 0.1 if r < 0.25 else 0.4; s_ = sum(d.values()); d.update({k: v / s_ for k, v in d.items()})
    return out


BAJAS = {"reposapies": ["an upholstered footstool with wooden legs", "a low padded ottoman without a backrest"], "taburete": ["a small backless wooden stool", "a step stool"], "nino": ["a small children's chair with a backrest", "a toddler's chair with a back"],
         "arcon": ["a carved wooden chest", "an old wooden trunk", "a wooden storage chest with a lid"]}
REDONDO = {"si": ["a round upholstered stool", "a round pouf with short legs", "a round seat cushion"], "no": ["a square upholstered footstool", "a rectangular ottoman", "a square stool"]}
ANCHAS = {"butaca": ["an armchair", "a lounge chair with armrests", "a comfortable reading chair"], "silla": ["a dining chair", "a desk chair", "a folding chair"]}


def que_es_baja(z, n):
    """una «silla» de menos de 62 cm de alto: un reposapiés, un taburete o la silla de un niño (n: {clase: probabilidad}) → la clase, o None si no se sabe"""
    if z >= 0.62 or not n: return None
    k = max(n, key=n.get); return k if n[k] > 0.45 and k != "nino" else None


def es_butaca(b, n):
    """una «silla» que mide 60 cm o más por los dos lados y en las fotos parece una butaca"""
    return min(b["sx"], b["sy"]) >= 0.60 and b["z1"] > 0.65 and max(b["sx"], b["sy"]) < 1.25 and n.get("butaca", 0) > 0.6


MACIZO = {"si": ["an upholstered cube ottoman with fabric down to the floor and very short feet", "a square pouf covered in fabric on all sides"], "no": ["a footstool with a cushion on tall wooden legs", "a stool with legs and empty space underneath"]}


def hasta_abajo(b, X, sectores=24):
    """(25 dic) ¿la tela de un puf llega casi al suelo? Qué parte de su contorno tiene puntos por debajo de media altura (con patas, solo las cuatro esquinas) → de 0 a 1, o None si apenas se ve"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; u, v, z = (d[:, 0] * c + d[:, 1] * s) / (b["sx"] / 2), (-d[:, 0] * s + d[:, 1] * c) / (b["sy"] / 2), X[:, 2]; r = np.maximum(np.abs(u), np.abs(v)); q = (r > 0.80) & (r < 1.18); al = b["z1"]
    if (q & (z > 0.55 * al) & (z < al + 0.03)).sum() < 60: return None
    f = lambda m: len(np.unique(((np.arctan2(v[m], u[m]) + math.pi) / (2 * math.pi) * sectores).astype(int) % sectores)); a = f(q & (z > 0.55 * al) & (z < al + 0.03)); return f(q & (z > 0.05) & (z < 0.45 * al)) / max(1, a)


def pufs_dobles(t, objs):
    """(25 dic) el mismo puf, visto una vez como silla baja y otra como mesita: se queda el que mejor se vio → cuántos sobraban"""
    P = [o for o in objs if o["tipo"] == "silla" and o.get("estilo") in ("reposapies", "taburete") or o["tipo"] == "mesita" and o.get("estilo") == "puf"]; fu = []
    for i, a in enumerate(P):
        for b in P[i + 1:]:
            if any(q is a or q is b for q in fu): continue
            A, B = a["caja"], b["caja"]; d = math.hypot(A["cx"] - B["cx"], A["cy"] - B["cy"])
            if d < 0.5 * min(min(A["sx"], A["sy"]), min(B["sx"], B["sy"])) and abs(A["z1"] - B["z1"]) < 0.16: q = min((a, b), key=lambda o: (o["caja"]["z1"] - o["caja"]["z0"] > 0.1, o.get("detecciones", 0), o["caja"]["sx"] * o["caja"]["sy"])); fu.append(q); t.log(f"{q.get('nombre')}: es el mismo puf que {(b if q is a else a).get('nombre')}, sobra")
    if fu: objs[:] = [o for o in objs if not any(o is q for q in fu)]
    return len(fu)


ASIENTO_TABURETE = {"madera": ["a wooden stool with a solid wooden seat", "a plain wooden stool"], "enea": ["a stool with a woven rush seat", "a footstool with a woven cane or cord seat"], "acolchado": ["a stool with a padded upholstered seat", "a stool with a leather or vinyl cushion seat"]}


def como_su_hermano(t, objs):
    """(30 dic) tres taburetes iguales alrededor de una mesa de cocina, y uno salía como una silla granate con respaldo: si al lado hay otro taburete de la misma altura, es otro igual → cuántas"""
    n = 0; T = [o for o in objs if o["tipo"] == "silla" and o.get("_baja") and o.get("estilo") == "taburete"]
    for o in objs:
        if o["tipo"] != "silla" or o.get("_baja"): continue
        b = o.get("caja_vista") or o["caja"]; H = [h for h in T if abs(h["caja"]["z1"] - b["z1"]) < 0.06 and math.hypot(h["caja"]["cx"] - b["cx"], h["caja"]["cy"] - b["cy"]) < 2.2]
        if b["z1"] > 0.55 or not H: continue
        h = max(H, key=lambda q: q.get("detecciones") or 0); o["estilo"] = "taburete"; o["_baja"] = True; o["caja"].update(sx=h["caja"]["sx"], sy=h["caja"]["sy"], z0=0.0, z1=b["z1"]); n += 1
        for k in ("asiento", "patas_vistas", "redonda"):
            if h.get(k) is not None: o[k] = h[k]
        t.log(f"{o.get('nombre')}: otro taburete como {h.get('nombre')}")
    return n


def bajas_y_anchas(t, objs, cams, X):
    """(24 dic) el detector llama silla a todo lo que tiene asiento: el reposapiés se dibujaba con respaldo y la mecedora, como una silla de comedor. Con lo que mide y lo que se ve, cada uno lo suyo"""
    import plantas, verificador
    n = 0
    for o in objs:
        if o["tipo"] != "silla": continue
        b = o.get("caja_vista") or o["caja"]; baja, ancha = b["z1"] < 0.62, min(b["sx"], b["sy"]) >= 0.60 and b["z1"] > 0.65
        if not baja and not ancha: continue
        F = [f[0] for f in verificador.recortes(cams, dict(o, caja=b), X, n=3)]
        if not F: continue
        q = plantas._notas(verificador._siglip(), F, BAJAS if baja else ANCHAS)
        if baja:
            k = que_es_baja(b["z1"], q)
            if k == "arcon":                                                  # (25 dic) un arcón tallado se dibujaba como un taburete de piel: es un mueble, con su tapa
                o.update(tipo="mueble_bajo", estilo="arcon", paneles=[]); [o.pop(q_, None) for q_ in ("material", "brillo", "respaldo", "patas", "color_patas")]; o["caja"].update(cx=b["cx"], cy=b["cy"], sx=b["sx"], sy=b["sy"], z0=0.0, z1=b["z1"]); n += 1; t.log(f"{o.get('nombre')}: es un arcón ({q['arcon']:.2f})")
            elif k:
                if max(b["sx"], b["sy"]) < 1.25 * min(b["sx"], b["sy"]) and CFG.get("escabel_redondo", True):      # (25 dic) uno redondo salía cuadrado
                    r_ = plantas._notas(verificador._siglip(), F, REDONDO)["si"]
                    if r_ > 0.6: o["redonda"] = True
                    t.log(f"{o.get('nombre')}: {'redondo' if r_ > 0.6 else 'cuadrado'} ({r_:.2f})")
                if k == "reposapies" and CFG.get("puf_macizo", True):         # (25 dic) uno tapizado hasta abajo salía como un cojín sobre cuatro palos
                    m_, h_ = plantas._notas(verificador._siglip(), F, MACIZO)["si"], hasta_abajo(b, X)
                    if h_ is not None and h_ > 0.6 and m_ > 0.35 or m_ > 0.65 and (h_ is None or h_ > 0.35): o["macizo"] = True
                    t.log(f"{o.get('nombre')}: {'tapizado hasta abajo' if o.get('macizo') else 'con patas'} ({m_:.2f}; por abajo se le ve un {100 * (h_ or 0):.0f} % del contorno)")
                if k == "taburete" and CFG.get("asiento_de_taburete", True):      # (26 dic) uno de enea con las patas oscuras y otro tapizado salían como el mismo banquito redondo de madera clara
                    q_ = plantas._notas(verificador._siglip(), F, ASIENTO_TABURETE); o["asiento"] = max(q_, key=q_.get); import patas_cerca; pa_ = patas_cerca.mirar(dict(o, caja=b), X, cams)
                    if pa_: o["patas_vistas"] = pa_["pata"]
                    t.log(f"{o.get('nombre')}: asiento de {o['asiento']} ({q_[o['asiento']]:.2f})" + (f", patas {pa_['pata']}" if pa_ else ""))
                o["estilo"] = k; o["_baja"] = True; o["caja"].update(sx=b["sx"], sy=b["sy"], z0=0.0, z1=b["z1"]); n += 1; t.log(f"{o.get('nombre')}: sin respaldo, {k} ({', '.join(f'{a} {v:.2f}' for a, v in q.items())})")
        elif es_butaca(b, q):
            o["tipo"] = "sillon"; o["respaldo"] = 1; o["respaldo_por"] = "silla"; o["caja"].update(sx=b["sx"], sy=b["sy"], z0=0.0, z1=b["z1"]); o.pop("estilo", None); n += 1; t.log(f"{o.get('nombre')}: mide {b['sx']:.2f} × {b['sy']:.2f} m y es una butaca ({q['butaca']:.2f})")
    if CFG.get("como_su_hermano", True): n += como_su_hermano(t, objs)
    return n


PIE = {"columna": ["a round metal base of a bar stool on the floor", "a bar stool on a single central chrome pole", "a swivel stool with a disc shaped base"], "patas": ["the four legs of a bar stool", "a tall chair with four thin legs", "a stool with four straight legs"]}


def pie_del_taburete(objs, cams, X):
    """(26 dic) ¿sobre una columna con su base redonda o sobre cuatro patas? Entre las doce clases de silla ganaba la de cuatro patas (0,59 a 0,24) con la columna cromada a la vista; preguntando solo eso, y mirando también la mitad de abajo, 0,91-0,98 en los de columna y 0,00-0,02 en el de madera → "columna", "patas" o None, y cuánto"""
    import plantas, verificador
    N = []
    for o in objs:
        b = o["caja"]; I = [f[0] for q in (o, dict(o, caja=dict(b, z0=0.0, z1=0.55 * b["z1"], sx=max(0.5, b["sx"]), sy=max(0.5, b["sy"])))) for f in verificador.recortes(cams, q, X, n=4)]
        if I: N += list(plantas._por_foto(verificador._siglip(), I, PIE)[:, 0])
    if len(N) < 2: return None, 0.0
    m = float(np.mean(N)); return ("columna", m) if m > 0.65 else ("patas", 1 - m) if m < 0.35 else (None, m)


def poner(t, objs, cams, X):
    """pone o["estilo"] a cada silla (y o["tapizada"] a las de concha)"""
    try: bajas_y_anchas(t, objs, cams, X)
    except Exception as e: t.log(f"reposapiés y butacas: {e}")
    if CFG.get("cesto_ropa", True):
        try: cestos(t, [o for o in objs if o["tipo"] == "silla" and not o.get("_baja") and 0.35 < o["caja"]["z1"] < 1.0], cams, X)
        except Exception as e: t.log(f"cesto de la ropa: {type(e).__name__} {e}")
    S = [o for o in objs if o["tipo"] == "silla" and not o.get("_baja")]
    if not S: return
    R = mirar(t, S, cams, X); FO = {}
    for G in grupos(objs):
        g = [o for o in G if o["id"] in R]
        if not g: continue
        D = {o["id"]: por_medidas(o, R[o["id"]][0]) for o in g}; J = juntar([D[o["id"]] for o in g]); k = max(J, key=J.get)
        if J[k] < 0.36 and CFG.get("la_que_mas_parece", True) and J["madera"] + J["palillos"] <= 0.36 and J[k] >= (0.30 if k in RARAS else 0.20): t.log(f"  sin nada claro: la que más parece, {k} ({J[k]:.2f})")      # (1 ene) una sola y dudosa iba siempre de tapizada, aunque ni se pareciera
        elif J[k] < 0.36: k = "madera" if J["madera"] + J["palillos"] > 0.36 else k if CFG.get("duda_de_madera", True) and k in ("madera", "clasica", "tubo") and J[k] >= 0.20 else "tapizada"      # sin nada claro, la de siempre; (31 dic) si lo que más parece es de madera vista o de tubo, eso
        PI_ = (None, 0.0)
        if k in ("barra", "barra_patas") and CFG.get("pie_del_taburete", True):
            PI_ = pie_del_taburete(g, cams, X); t.log(f"taburetes de barra: {PI_[0] or 'sin saber el pie'} ({PI_[1]:.2f})")
        fl_ = max(float(np.mean([D[o["id"]][c] for o in g])) for c in J) < 0.30       # ninguna clase se ve de verdad en ninguna: la suma de seis dudas no es una certeza
        for o in G:
            d = D.get(o["id"]); e = k
            if fl_: o["_floja"] = True
            if d and len(g) > 1:                                              # una distinta de las demás solo si se ve clarísimo
                q = max(d, key=d.get)
                if q != k and d[q] > 0.80 and d[k] < 0.05: e = q
            if e in ("barra", "barra_patas"): o["barra"] = PI_[0] or ("patas" if e == "barra_patas" else "columna"); o["caja"]["z1"] = float(max(o["caja"]["z1"], 0.92)); e = "barra"
            if d: o["_palillos"] = float(d["palillos"])
            o["estilo"] = IGUAL.get(e, e); o["_silla"] = True; o["_juego"] = G[0]["id"] if e == k and len(G) > 1 else None
            if e == "barra" and o.get("barra") == "patas" and "_am" not in o and CFG.get("alta_de_madera", True):
                try: alta_de_madera(t, [p for p in G if p.get("barra") == "patas" or p is o], cams, X)
                except Exception as e_: t.log(f"silla alta: {type(e_).__name__} {e_}")
                for p in G: p["_am"] = True
            if e == "tubo": o["_tubo"] = True
            if e == "concha" and o["id"] in R: o["tapizada"] = bool(np.mean([R[p["id"]][1]["capitone"] for p in g]) > 0.6)
        t.log(f"sillas {', '.join(str(o.get('nombre', o['id'])) for o in G)}: {k} ({J[k]:.2f}; cada una: " + " | ".join(", ".join(f"{a} {b:.2f}" for a, b in sorted(D[o['id']].items(), key=lambda z: -z[1])[:3]) for o in g) + ")")


def color_del_tubo(t, objs, cams, X):
    """(25 dic) de qué color es el armazón de las de colegio: un tubo de dos centímetros casi no tiene puntos en la nube, y los que tiene cogen el color del suelo; SigLIP lo dice con una palabra"""
    import plantas, verificador
    for o in objs:
        if o["tipo"] != "silla" or not o.pop("_tubo", None) or o.get("estilo") != "tubo": continue
        try: F = [f[0] for f in verificador.recortes(cams, dict(o, caja=o.get("caja_vista") or o["caja"]), X, n=4)]
        except Exception: F = []
        if not F: continue
        d = plantas._notas(verificador._siglip(), F, {k: [f"a school chair with a {c} metal tube frame" for c in v[0]] for k, v in TUBO.items()}); k = max(d, key=d.get)
        if d[k] < 0.30: continue
        o["color_patas"] = list(TUBO[k][1]); o["patas_que"] = k if k in ("negras", "blancas", "metal") else None; t.log(f"{o.get('nombre')}: armazón de tubo, {k} ({d[k]:.2f})")


def a_juego(objs):
    """las del mismo juego, con el mismo color, la misma tapicería, las mismas patas y el mismo tamaño: a cada una le da una luz distinta y salían de tonos distintos. → cuántas se han igualado"""
    J, n = {}, 0
    for o in objs:
        if o["tipo"] == "silla" and o.get("_juego") is not None: J.setdefault(o["_juego"], []).append(o)
    for G in J.values():
        C = [o for o in G if o.get("color")]
        if len(C) < 2: continue
        T_ = [o for o in C if o.get("_tapiceria")]                            # (31 dic) a las que se les ha visto la tela mandan sobre las que llevan la mezcla con el marco
        if len(T_) >= 2 and len(T_) >= 0.3 * len(C):
            q_ = [int(v) for v in np.median([o["color"][:3] for o in T_], 0)]
            for o in C: o["color"] = list(q_)
        A = np.array([o["color"][:3] for o in C], float); m = np.median(A, 0); f = lambda c: c / max(1.0, c.sum()) * 3
        ok = [np.abs(f(c) - f(m)).max() < 0.30 and 0.45 < (c.sum() + 30) / (m.sum() + 30) < 2.2 for c in A]
        if sum(ok) < 2: continue
        L = [o for o, k in zip(C, ok) if k]; m = np.median([o["color"][:3] for o in L], 0)
        if len(L) >= 3 and len(L) >= 0.6 * len(C):                            # (25 dic) la única de la que no se vio el asiento salía con el color de su madera: naranja entre siete beis
            mad = lambda c: c[0] > c[1] > c[2] and c[0] - c[2] > 0.5 * c[0] and 0.2 < (c[1] - c[2]) / max(1.0, c[0] - c[2]) < 0.75
            if not mad(m): L += [o for o, k in zip(C, ok) if not k and mad(o["color"][:3])]
        for o in L: n += o["color"][:3] != [int(v) for v in m]; o["color"] = [int(v) for v in m]
        for c in ("material", "patas_que", "tapizada", "sin_brazos"):
            V = [o.get(c) for o in L]; v = max(set(V), key=lambda x: (V.count(x), x is not None))
            for o in L:
                if v is None: o.pop(c, None)
                else: o[c] = v
        P = [o["color_patas"][:3] for o in L if o.get("color_patas")]; B = [o["brillo"] for o in L if o.get("brillo") is not None]
        if P:
            q = [int(v) for v in np.median(P, 0)]
            for o in L: o["color_patas"] = list(q)
        if B and L[0].get("material") == "piel":
            for o in L: o["brillo"] = float(np.median(B))
        z = float(np.median([o["caja"]["z1"] for o in L]))
        for o in L:
            if abs(o["caja"]["z1"] - z) < 0.14: o["caja"]["z1"] = z
    return n


def en_redondo(t, objs):
    """(24 dic) alrededor de una mesa redonda las sillas van en círculo, cada una hacia donde se vio, y no en los cuatro lados de su caja. → cuántas ha recolocado"""
    n = 0; M = [o for o in objs if o["tipo"] == "mesa" and (o.get("redonda") or o.get("estilo") == "redonda") and o["caja"]["z1"] > 0.6]
    for m in M:
        b = m["caja"]; r = (b["sx"] + b["sy"]) / 4; c = np.array([b["cx"], b["cy"]]); v = m.get("caja_vista") or b; c0 = np.array([v["cx"], v["cy"]]); S = []
        for o in objs:
            if o["tipo"] != "silla": continue
            q = o["caja"]
            if math.hypot(q["cx"] - c[0], q["cy"] - c[1]) < r + 0.85: w = o.get("caja_vista") or q; d = np.array([w["cx"], w["cy"]]) - c0; d = d if np.hypot(*d) > 0.12 else np.array([q["cx"], q["cy"]]) - c; S.append([math.atan2(d[1], d[0]), o])
        if len(S) < 2: continue
        S.sort(key=lambda z: z[0]); k = len(S); A = np.array([z[0] for z in S]); p = 2 * math.pi / k; f = float(np.angle(np.mean(np.exp(1j * (A - np.arange(k) * p))))); R = np.arange(k) * p + f; e = np.abs(np.angle(np.exp(1j * (A - R)))); B = R if e.max() < math.radians(38) else A      # si casi están repartidas por igual, por igual
        if B is A:                                                            # si no, donde se vieron, pero sin pisarse
            for _ in range(30):
                for i in range(k):
                    j = (i + 1) % k; g_ = (B[j] - B[i]) % (2 * math.pi); mi = min(p, 2 * math.asin(min(1.0, 0.27 / (r + 0.12))))
                    if g_ < mi: B[i] -= (mi - g_) / 2; B[j] += (mi - g_) / 2
        for a, (_, o) in zip(B, S): f_ = max(o["caja"]["sx"], o["caja"]["sy"]) / 2; q = c + np.array([math.cos(a), math.sin(a)]) * (r + f_ - 0.13); o["caja"].update(cx=float(q[0]), cy=float(q[1]), yaw=float(a - math.pi / 2)); n += 1
    if n: t.log(f"sillas en círculo alrededor de la mesa redonda: {n}")
    return n


DE_PALO = ("madera", "palillos", "clasica", "cruz", "rejilla", "plegable")


def _junto_a_pared(P, paredes, d=0.045):
    """qué puntos son de la pared: entre los palillos de una silla arrimada se ve la pared, y es de su color"""
    m = np.zeros(len(P), bool)
    for w in paredes or []:
        a, b = np.array(w["a"], float), np.array(w["b"], float); L = float(np.hypot(*(b - a))); u = (b - a) / max(1e-6, L); q = P[:, :2] - a; x = q @ u; m |= (np.abs(q @ [u[1], -u[0]]) < d) & (x > -0.05) & (x < L + 0.05)
    return m


def color_a_la_luz(Q, c):
    """el color de la pintura donde le da la luz: los puntos más claros de todo el juego, sin los quemados. En los demás manda el reflejo de la mesa y de las paredes, y un verde menta sale gris (194, 194, 179); a la luz, (217, 228, 215)"""
    Q = [q for q in Q if q is not None and len(q)]
    if not Q: return list(c)
    A = np.concatenate(Q); l = A.mean(1); k = (l > np.percentile(l, 65)) & (A.max(1) < 246); return [int(v) for v in (np.median(A[k], 0) if k.sum() >= 40 else c)]


def pintura_con_luz(c, L):
    """(25 dic) el color de una silla pintada, sin el de la luz de la casa (L: lo que delata el techo, etapa_detalle.luz_del_techo): las verde menta, vistas con luz cálida, salían de un gris cualquiera. Se quita solo una parte: ya viene medido donde le da la luz (color_a_la_luz), que casi siempre es la de la ventana → color"""
    c = np.array(c, float); d = c / np.asarray(L, float) ** 0.15; d *= (c @ [0.3, 0.59, 0.11]) / (d @ [0.3, 0.59, 0.11]); d *= min(1.08, 246 / d.max())
    if (d.max() - d.min()) / d.max() < 0.035: d[:] = d.mean()
    return [int(v) for v in np.clip(d, 0, 248)]


PINTADA = {k: [f"a wooden chair painted {k}", f"a {k} painted chair"] for k in ("white", "cream", "light grey", "grey", "black", "navy blue", "red", "yellow", "pink", "mint green", "sage green", "pale blue", "duck egg blue", "olive green")}; PINTADA["madera"] = ["an unpainted wooden chair", "a natural oak chair"]
PASTEL = ("mint green", "sage green", "pale blue", "duck egg blue")


def pastel(objs, cams, X, notas=None, recortes=None):
    """(26 dic) unas sillas pintadas de verde menta salían blancas: la nube mezcla la pintura con la madera y el suelo de alrededor, y al aclararlas con la casa se les iba el poco color que les quedaba. Se pregunta por todas las del juego a la vez y el tono sale de los puntos de las fotos que son de ese color
    → {cuántas sillas llevan ese tono: …}; a cada una le pone o["_pastel"] = (a, b) de Lab"""
    from colores_vistos import lab, DE_MADERA
    J = {}
    for o in objs:
        if o["tipo"] == "silla" and o.get("_pin_crudo") and o.get("estilo") in DE_MADERA + ("tapizada",): J.setdefault(tuple(o["color_patas"]), []).append(o)
    if not J: return {}
    if recortes is None:
        import verificador
        recortes = lambda o: [r[0] for r in verificador.recortes(cams, dict(o, caja=o.get("caja_vista") or o["caja"]), X, n=3)]
    if notas is None:
        import plantas, verificador as ve
        M = ve._siglip(); notas = lambda F: plantas._notas(M, F, PINTADA)
    R = {}
    for c, L in J.items():
        F = [f for o in L[:6] for f in recortes(o)]
        if not F: continue
        d = notas(F); p, cl = sum(d.get(k, 0) for k in PASTEL), sum(d.get(k, 0) for k in ("white", "cream", "light grey")); Q = np.concatenate([np.asarray(f.convert("RGB").resize((96, 96), Image.BOX)).reshape(-1, 3) for f in F]).astype(np.float32); l = lab(Q); C, H = np.hypot(l[:, 1], l[:, 2]), np.degrees(np.arctan2(l[:, 2], l[:, 1])) % 360; m = (C > 4) & (C < 40) & (l[:, 0] > 50) & (H > 115) & (H < 285)
        if p < 0.40 or p < 1.5 * cl or m.mean() < 0.03: continue
        ab = np.median(l[m][:, 1:], 0); R[len(L)] = (round(p, 2), [int(v) for v in np.median(Q[m], 0)])
        for o in L: o["_pastel"] = (float(ab[0]), float(ab[1]))
    return R


def con_tono(c, ab):
    """el color c, igual de claro, con el tono ab de Lab"""
    import cv2
    from colores_vistos import lab
    L = float(lab(np.array(c, float))[0]); q = cv2.cvtColor(np.array([[[min(L, 93.0), ab[0], ab[1]]]], np.float32), cv2.COLOR_LAB2RGB)[0, 0]; return [int(v) for v in np.clip(q * 255, 0, 248)]


def asiento_aparte(objs, X, C):
    """(25 dic) El asiento de otro color que el armazón: el de pino de una silla pintada de verde, o el tapizado de una de roble. Solo se mira en las que no están metidas debajo de la mesa; las del mismo juego llevan el mismo
    → {silla del juego: (color, "madera" | "tela", puntos)}"""
    X, C = np.asarray(X), np.asarray(C); J = {}
    for o in objs:
        if o["tipo"] != "silla" or o.get("estilo") not in ("madera", "palillos", "cruz", "plegable") or o.get("tapizada") or o.get("tela"): continue
        b = o.get("caja_vista") or o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; lx, ly = d @ [c, s], d @ [-s, c]; m = (np.abs(lx) < 0.11) & (np.abs(ly) < 0.11) & (np.abs(X[:, 2] - b["z0"] - 0.45) < 0.05); J.setdefault(o.get("_juego") if o.get("_juego") is not None else o["id"], []).append((o, m, any(dentro_de(q["caja"], b["cx"], b["cy"], -0.04) for q in objs if q["tipo"] in ("mesa", "mesita") and 0.55 < q["caja"]["z1"] < 1.05)))
    R = {}
    for k, L in J.items():
        V = [C[m].astype(float) for o, m, bajo in L if not bajo and m.sum() >= (30 if o.get("_p_tela", 0) > 0.5 else 50)]
        if not V: continue
        V.sort(key=len, reverse=True); a = np.median(V[0], 0); o = L[0][0]; ar = np.array(o.get("_pin_crudo") or o.get("color_patas") or o["color"], float); sa = lambda q: float((q.max() - q.min()) / max(1.0, q.max())); r = np.log((a + 6) / (ar + 6)); tono = float(np.abs(r - r.mean()).max())
        if sa(a) > 0.28 and a[0] > a[1] > a[2] and o.get("lacada") and sa(ar) < 0.25 and tono > 0.09: R[k] = (a, "madera", len(V[0]))
        elif o.get("_p_tela", 0) > 0.5 and tono + abs(r.mean()) > 0.12: R[k] = (a, "tela", len(V[0]))
        else: continue
        for o, _, _ in L: o["color_asiento"] = [int(v) for v in a]; o["asiento_que"] = R[k][1]
    return R


def dentro_de(b, x, y, m=0.0):
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = (x - b["cx"], y - b["cy"]); return abs(d[0] * c + d[1] * s) < b["sx"] / 2 + m and abs(-d[0] * s + d[1] * c) < b["sy"] / 2 + m


TABLILLAS = {"pie": ["a wooden dining chair with vertical slats in its back", "a chair back made of upright wooden slats"], "tumbadas": ["a ladder back wooden chair with horizontal slats", "a chair back made of horizontal wooden rungs"], "entero": ["a wooden chair with a solid panel back"]}


ASIENTO = {"tela": ["a wooden chair with an upholstered fabric seat", "a wooden chair with a padded seat cushion"], "madera": ["a wooden chair with a plain wooden seat"], "enea": ["a wooden chair with a woven rush seat", "a chair with a straw woven seat"]}


CESTO = {"cesto": ["a folding laundry basket with a cloth bag on a wooden frame", "a laundry hamper"], "silla": ["a chair", "a wooden chair next to a table", "an office chair", "a stool", "a folding chair with a canvas seat"], "otro": ["a table", "a shelf", "a cushion on the floor"]}
RESPALDO = {"tumbadas": ["a ladder back chair with horizontal wooden slats", "a chair backrest made of two or three horizontal wooden rails"], "pie": ["a chair backrest made of upright vertical wooden slats", "a mission style chair back with vertical slats"],
            "palillos": ["a Windsor chair with thin round spindles", "a chair back with thin turned spindles under a curved top rail"], "pala": ["a chair with a carved central splat in the back", "an ornate pierced splat chair back"],
            "entero": ["a chair with a solid panel back", "an upholstered padded chair back"], "otro": ["a table top", "a blurry floor", "a stool without a back", "a laundry basket", "an office chair", "furniture behind a table"]}


def cestos(t, S, cams, X, notas=None):
    """(31 dic) el cesto de la ropa, una bolsa de tela en dos marcos de madera, pasaba por silla (43828463). En 60 casas da 1,00; la silla que más se le parece, 0,48 → cuántos"""
    import plantas, verificador
    n = 0
    for o in S:
        F = [f[0] for f in verificador.recortes(cams, dict(o, caja=o.get("caja_vista") or o["caja"]), X, n=3)] if notas is None else [o]
        p = (notas(o) if notas else plantas._notas(verificador._siglip(), F, CESTO)["cesto"]) if F else 0.0
        if p >= 0.80: o.update(cesto=True, estilo="puf", _baja=True, _juego=None); n += 1; t.log(f"{o.get('nombre')}: no es una silla, es el cesto de la ropa ({p:.2f})")
    return n


def respaldo(L, cams, X):
    """la mitad de arriba de las sillas de un juego → {clase: nota}; cuenta menos la foto donde casi no se ve el respaldo"""
    import plantas, verificador
    N = []
    for o in L[:4]:
        b = dict(o.get("caja_vista") or o["caja"]); b["z0"] = b["z0"] + 0.47
        if b["z1"] - b["z0"] > 0.15: N += [plantas._notas(verificador._siglip(), [f[0].convert("RGB")], RESPALDO) for f in verificador.recortes(cams, dict(o, caja=b), X, n=6)]
    return pesar(N)


def pesar(N):
    if not N: return {}
    w = np.array([(1 - n["otro"]) ** 2 + 1e-3 for n in N]); return {c: float(np.average([n[c] for n in N], weights=w)) for c in RESPALDO if c != "otro"}


def que_respaldo(q, p, de_palillos):
    """q: la nota de la mitad de arriba; p: la de la silla entera (TABLILLAS); de_palillos: lo que sacó de palillos al elegir el modelo → "pala", "palillos", "pie" o None (tumbadas)"""
    if q and q["pala"] >= 0.45 and q["pala"] > 2 * max(q["pie"], q["tumbadas"], q["palillos"]): return "pala"      # 42446595: 0,58; las que no la llevan, 0,22 como mucho
    if q and de_palillos >= 0.35 and q["palillos"] > max(q["pie"], q["tumbadas"], q["pala"]): return "palillos"
    d = p["pie"] - p["tumbadas"]
    if q and d + q["pie"] - q["tumbadas"] > 0.08 and q["pie"] > 0.20 and d > -0.10: return "pie"
    return "pie" if d > 0.08 and p["pie"] > 0.36 else None


def tablillas(t, objs, cams, X):
    """(25 dic) cómo es el respaldo de las sillas de madera (con las tablas de pie o tumbadas) y si el asiento va tapizado. Se decide por juegos → cuántas las llevan de pie"""
    import plantas, verificador
    J = {}; n = 0
    if CFG.get("respaldo_de_cerca", True):                                    # (31 dic) 47331904: seis sillas negras de tablas de pie, todas dudosas, salían como carcasas de plástico
        K = {}
        for o in objs:
            if o["tipo"] == "silla" and o.get("_floja") and o.get("estilo") in ("concha", "tapizada", "alta", "chapa", "moderna", "patin"): K.setdefault(o.get("_juego") if o.get("_juego") is not None else o["id"], []).append(o)
        for L in K.values():
            q = respaldo(L, cams, X)
            if q and q["pie"] >= 0.20 and q["pie"] == max(q.values()):
                for o in L: o["estilo"] = "madera"; o["tablillas"] = "pie"; o.pop("tapizada", None); n += 1
                t.log(f"{len(L)} silla(s) como {L[0].get('nombre')}: no se sabía qué eran, y de cerca llevan tablas de pie (" + ", ".join(f"{k} {v:.2f}" for k, v in sorted(q.items(), key=lambda z: -z[1])[:3]) + ")")
    for o in objs:
        if o["tipo"] == "silla" and o.get("estilo") == "madera" and not o.get("tapizada") and not o.get("tablillas"): J.setdefault(o.get("_juego") if o.get("_juego") is not None else o["id"], []).append(o)
    for L in J.values():
        N, A = [], []
        for o in L[:4]:
            F = [f[0] for f in verificador.recortes(cams, o, X, n=3)]
            if F: N.append(plantas._notas(verificador._siglip(), F, TABLILLAS)); A.append(plantas._notas(verificador._siglip(), F, ASIENTO)["tela"])
        if not N: continue
        for o in L: o["_p_tela"] = float(np.mean(A))
        p = {k: float(np.mean([q[k] for q in N])) for k in TABLILLAS}
        q = respaldo(L, cams, X) if CFG.get("respaldo_de_cerca", True) else {}; k_ = que_respaldo(q, p, float(np.mean([o.get("_palillos") or 0 for o in L])))
        if k_ == "pie":
            for o in L: o["tablillas"] = "pie"; n += 1
        elif k_:
            for o in L:
                o["estilo"] = {"pala": "clasica", "palillos": "palillos"}[k_]
                if k_ == "pala": o["color_patas"] = list(o["color"])
        if q: t.log(f"  el respaldo, de cerca: {k_ or 'tumbadas'} (" + ", ".join(f"{k} {v:.2f}" for k, v in sorted(q.items(), key=lambda z: -z[1])) + ")")
        t.log(f"respaldo de {len(L)} silla(s) como {L[0].get('nombre')}: tablas {'de pie' if L[0].get('tablillas') else 'tumbadas'} (" + ", ".join(f"{k} {v:.2f}" for k, v in p.items()) + f"); asiento tapizado {np.mean(A):.2f}")
    return n


def color_de_la_madera(t, objs, X, C, paredes=None):
    """(25 dic) De qué color es el armazón de las sillas de madera, por lo que asoma por encima de la mesa: ahí solo está el respaldo. Con todos los puntos de su caja, una silla verde menta metida en una mesa de pino salía de pino, y unas de caoba, naranjas por el asiento.
    Las del mismo juego se deciden juntas; si es claro y sin tono de madera, están pintadas → cuántas cambia"""
    X, C = np.asarray(X), np.asarray(C); J, n_ = {}, 0
    for o in objs:
        if o["tipo"] != "silla" or o.get("estilo") not in DE_PALO: continue
        b = o.get("caja_vista") or o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); zt = max([q["caja"]["z1"] for q in objs if q["tipo"] in ("mesa", "mesita") and math.hypot(q["caja"]["cx"] - b["cx"], q["caja"]["cy"] - b["cy"]) < 0.6 * max(q["caja"]["sx"], q["caja"]["sy"]) + 0.5 and 0.6 < q["caja"]["z1"] < 1.0] + [0.60]); d = X[:, :2] - [b["cx"], b["cy"]]; lx, ly = d @ [c, s], d @ [-s, c]
        m = (np.abs(lx) < b["sx"] / 2 + 0.01) & (np.abs(ly) < b["sy"] / 2 + 0.01) & (X[:, 2] > zt + 0.035) & (X[:, 2] < b["z1"] + 0.02)
        if m.any() and paredes: i_ = np.where(m)[0]; m[i_[_junto_a_pared(X[i_], paredes)]] = False
        if m.sum() >= 40: q = C[m].astype(float); o["_claros"] = q; J.setdefault(o.get("_juego") if o.get("_juego") is not None else (o["estilo"], round(zt, 2)), []).append((np.median(q, 0), min(1500, int(m.sum())), o))
        else: J.setdefault(o.get("_juego") if o.get("_juego") is not None else (o["estilo"], round(zt, 2)), []).append((None, 0, o))
    TO = {}
    for k_, L in J.items():                                                   # el tono de cada juego: si uno sale gris y oscuro (se ve la pared entre los palillos) y otro del mismo tipo, en la misma casa, de madera clara de ver, es la misma madera
        V = [q for q in L if q[0] is not None]
        if V: c_ = np.average([q[0] for q in V], axis=0, weights=[max(1, q[1]) for q in V]); TO[k_] = (L[0][2]["estilo"], c_, float((c_.max() - c_.min()) / max(1.0, c_.max())))
    for k_, L in J.items():
        V = [q for q in L if q[0] is not None]
        if k_ in TO and TO[k_][2] < 0.32 and 48 < TO[k_][1].mean() < 130:
            H = [x for j_, x in TO.items() if j_ != k_ and x[0] == TO[k_][0] and x[2] > 0.42 and abs(math.log(x[1].mean() / TO[k_][1].mean())) < 0.5]
            if H: V = [(np.median([x[1] for x in H], 0), 200, V[0][2])]
        if sum(q[1] for q in V) < 150: continue
        Q, w = np.array([q[0] for q in V]), np.sqrt([q[1] for q in V]); l = Q.sum(1); o_ = np.argsort(l); m_ = o_[int(np.searchsorted(np.cumsum(w[o_]) / w.sum(), 0.5))]; ce = np.abs(np.log((Q + 8) / (Q[m_] + 8))).max(1) < 0.5; c = np.average(Q[ce], axis=0, weights=w[ce]); sa = float((c.max() - c.min()) / max(1.0, c.max())); pin = c.mean() > 140 and sa < 0.27 or c.mean() < 48 and sa < 0.35; blancas = np.mean([q[2].get("patas_que") == "blancas" for q in L])
        if c.mean() > 120 and sa < 0.36 and blancas > 0.5: pin = True           # y las patas, blancas a la vista
        c = [int(v) for v in c]
        for _, _, o in L:
            a = o.get("color_patas") or o["color"]; todo = o["estilo"] in ("madera", "palillos", "plegable") and not o.get("tapizada") and not o.get("tela")
            if pin: k = [int(v) for v in np.clip(np.array(c, float) * (1.08 if np.mean(c) > 140 else 1.0) * 0.6 + np.mean(c) * (1.08 if np.mean(c) > 140 else 1.0) * 0.4 if np.mean(c) > 140 and c[0] > c[2] else np.array(c, float) * (1.08 if np.mean(c) > 140 else 1.0), 0, 248)]; o["lacada"] = True; o.pop("patas_que", None)      # pintura vista con luz de casa: el tostado es de la bombilla
            else: k = list(c); o.pop("lacada", None); o.pop("patas_que", None) if o.get("patas_que") == "blancas" else None
            o["color_patas"] = k
            if todo: o["color"] = list(k)
            if pin and np.mean(c) > 140: o["_pin_crudo"] = color_a_la_luz([q[2].get("_claros") for q in L], c)
            n_ += 1
        for _, _, o in L: o.pop("_claros", None)
        t.log(f"madera de {len(L)} silla(s) como {L[0][2].get('nombre')}, por lo que asoma sobre la mesa: {c}" + (f", pintada (tono {sa:.2f}, patas blancas {blancas:.1f})" if pin else f" (tono {sa:.2f})") + f"; antes {[int(v) for v in a]}")
    for o in objs: o.pop("_claros", None)
    return n_


def con_aire(t, objs, aire=0.06, minimo=0.39):
    """(29 dic) dos sillas de lado, a 43 cm una de otra, dibujadas de 47: se fundían en un banco. Se estrechan lo justo para que quede aire; y si ni así cabe, se separan un par de centímetros → cuántas parejas"""
    S = [o for o in objs if o["tipo"] == "silla" and o.get("estilo") not in ("puf", "reposapies", "arcon")]; n = 0
    for i, a in enumerate(S):
        for b in S[i + 1:]:
            A, B = a["caja"], b["caja"]; d = np.array([B["cx"] - A["cx"], B["cy"] - A["cy"]]); g_ = abs((A["yaw"] - B["yaw"] + math.pi / 4) % (math.pi / 2) - math.pi / 4); D = float(np.hypot(*d))
            if not 0.30 < D < 0.72 or g_ > 0.25: continue
            c, s = math.cos(A["yaw"]), math.sin(A["yaw"]); u = np.array([d @ [c, s], d @ [-s, c]]); k = int(np.argmax(np.abs(u))); q = "sx" if k == 0 else "sy"; de = abs(float(u[k]))
            if abs(u[1 - k]) > 0.25: continue
            giro = abs((A["yaw"] - B["yaw"] + math.pi / 2) % math.pi - math.pi / 2) > math.pi / 4; q2 = ({"sx": "sy", "sy": "sx"}[q]) if giro else q      # la misma dirección, vista desde la otra silla
            if (A[q] + B[q2]) / 2 + aire <= de + 1e-6: continue
            w = max(minimo, de - aire); A[q] = min(A[q], w); B[q2] = min(B[q2], w); fa = (A[q] + B[q2]) / 2 + aire - de; n += 1
            if fa > 0:
                e = d / D * min(0.05, fa) / 2; A["cx"] -= float(e[0]); A["cy"] -= float(e[1]); B["cx"] += float(e[0]); B["cy"] += float(e[1])
            t.log(f"{a.get('nombre')} y {b.get('nombre')}: de lado y a {de:.2f} m, se tocaban: de {w:.2f} m de ancho" + (f" y separadas {100 * min(0.05, fa):.0f} cm" if fa > 0 else ""))
    return n
