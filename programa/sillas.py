"""(24 dic) Qué silla es: de madera, de palillos, tapizada, de respaldo alto, de patín (el pie cromado que hace de muelle), de concha, de tela con patas finas, de chapa, de oficina, butaca o taburete.
Mira hasta cuatro fotos de cada una con SigLIP y junta a las que rodean la misma mesa: suelen ser iguales, y lo que en una sola foto son dudas, entre cuatro queda claro.
Antes cada silla iba por su cuenta con CLIP y en la misma mesa salían una de oficina, otra de madera y otra tapizada."""
import math, os
import numpy as np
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
    if z < 0.70: d["alta"] = d["alta"] * 0.2; d["patin"] = d["patin"] * 0.4
    if z < 0.84: d["clasica"] = d.get("clasica", 0) * 0.3
    for k, v in RARAS.items(): d[k] = d.get(k, 0) * v
    s = sum(d.values()) or 1; return {k: v / s for k, v in d.items()}


def grupos(objs):
    """las sillas de cada mesa: [[silla…]…]; las sueltas, cada una en su grupo"""
    S = [o for o in objs if o["tipo"] == "silla" and not o.get("_baja")]; M = [o for o in objs if o["tipo"] == "mesa" and o["caja"]["z1"] > 0.6 or o["tipo"] in ("armario", "mueble_bajo") and 0.8 < o["caja"]["z1"] < 1.25 and o["caja"]["z0"] < 0.4]; G = {}      # también las de una isla o una barra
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
            if r < 0.5: d["oficina"] *= 0.1 if r < 0.25 else 0.4; s_ = sum(d.values()); d.update({k: v / s_ for k, v in d.items()})
    return out


BAJAS = {"reposapies": ["an upholstered footstool with wooden legs", "a low padded ottoman without a backrest"], "taburete": ["a small backless wooden stool", "a step stool"], "nino": ["a small children's chair with a backrest", "a toddler's chair with a back"],
         "arcon": ["a carved wooden chest", "an old wooden trunk", "a wooden storage chest with a lid"]}
ANCHAS = {"butaca": ["an armchair", "a lounge chair with armrests", "a comfortable reading chair"], "silla": ["a dining chair", "a desk chair", "a folding chair"]}


def que_es_baja(z, n):
    """una «silla» de menos de 62 cm de alto: un reposapiés, un taburete o la silla de un niño (n: {clase: probabilidad}) → la clase, o None si no se sabe"""
    if z >= 0.62 or not n: return None
    k = max(n, key=n.get); return k if n[k] > 0.45 and k != "nino" else None


def es_butaca(b, n):
    """una «silla» que mide 60 cm o más por los dos lados y en las fotos parece una butaca"""
    return min(b["sx"], b["sy"]) >= 0.60 and b["z1"] > 0.65 and max(b["sx"], b["sy"]) < 1.25 and n.get("butaca", 0) > 0.6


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
            elif k: o["estilo"] = k; o["_baja"] = True; o["caja"].update(sx=b["sx"], sy=b["sy"], z0=0.0, z1=b["z1"]); n += 1; t.log(f"{o.get('nombre')}: sin respaldo, {k} ({', '.join(f'{a} {v:.2f}' for a, v in q.items())})")
        elif es_butaca(b, q):
            o["tipo"] = "sillon"; o["respaldo"] = 1; o["respaldo_por"] = "silla"; o["caja"].update(sx=b["sx"], sy=b["sy"], z0=0.0, z1=b["z1"]); o.pop("estilo", None); n += 1; t.log(f"{o.get('nombre')}: mide {b['sx']:.2f} × {b['sy']:.2f} m y es una butaca ({q['butaca']:.2f})")
    return n


def poner(t, objs, cams, X):
    """pone o["estilo"] a cada silla (y o["tapizada"] a las de concha)"""
    try: bajas_y_anchas(t, objs, cams, X)
    except Exception as e: t.log(f"reposapiés y butacas: {e}")
    S = [o for o in objs if o["tipo"] == "silla" and not o.get("_baja")]
    if not S: return
    R = mirar(t, S, cams, X); FO = {}
    for G in grupos(objs):
        g = [o for o in G if o["id"] in R]
        if not g: continue
        D = {o["id"]: por_medidas(o, R[o["id"]][0]) for o in g}; J = juntar([D[o["id"]] for o in g]); k = max(J, key=J.get)
        if J[k] < 0.36: k = "madera" if J["madera"] + J["palillos"] > 0.36 else "tapizada"      # sin nada claro, la de siempre
        for o in G:
            d = D.get(o["id"]); e = k
            if d and len(g) > 1:                                              # una distinta de las demás solo si se ve clarísimo
                q = max(d, key=d.get)
                if q != k and d[q] > 0.80 and d[k] < 0.05: e = q
            if e in ("barra", "barra_patas"): o["barra"] = "patas" if e == "barra_patas" else "columna"; o["caja"]["z1"] = float(max(o["caja"]["z1"], 0.92)); e = "barra"
            o["estilo"] = IGUAL.get(e, e); o["_silla"] = True; o["_juego"] = G[0]["id"] if e == k and len(G) > 1 else None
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
