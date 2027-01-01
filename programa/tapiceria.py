"""(31 dic, Pol: «que reconozca qué bordado se ha de aplicar y qué textura tiene cada cosa, y que lo aplique solo») De qué va forrado cada asiento y qué costuras lleva, mirando sus fotos → o["tapiceria"], que dibuja modelos_tapiceria.py.
Medido en 186 asientos de unas 80 casas: el cuero se reconoce casi siempre; terciopelo, con más de 0,6. Los botones se preguntan de dos maneras y tienen que coincidir: una bolsa de lunares encima de una silla daba 0,88 en la primera y 0,40 entre las dos de la segunda."""
from comun import CFG

TELA = {"terciopelo": ["a velvet {}", "a shiny velvet {} with a soft sheen"], "pana": ["a corduroy {} with thin ribs"], "lisa": ["a {} upholstered in plain smooth fabric", "a grey cotton {}", "a linen {}"], "gruesa": ["a {} upholstered in coarse woven fabric", "a {} in a chunky tweed weave"],
        "dibujo": ["a {} with patterned fabric", "a striped {}", "a floral {}"], "borrego": ["a fluffy boucle {}"]}
CUERO = {"cuero_gastado": ["a worn distressed leather {} with creases", "an old cracked leather {}"], "cuero": ["a smooth leather {}", "a new shiny leather {}"]}
NO_TELA = {"malla": ["a mesh office {}"], "plastico": ["a hard plastic {}"], "madera": ["a bare wooden {}"], "forrado": ["an upholstered fabric {}", "a leather {}", "a {} with a padded cushion"]}
BOTONES = {"botones": ["a button tufted {}", "a {} with buttons on the backrest"], "sin": ["a {} with plain cushions", "a {} with smooth upholstery without buttons"]}
CANALES = {"canales": ["a {} with parallel vertical stitched channels"], "sin": ["a {} with plain cushions", "a {} with smooth upholstery"]}
RAYAS_COSIDAS = {"canales": ["a {} upholstered with parallel horizontal stitched lines", "a ribbed leather {}", "a {} with channel quilted upholstery"], "sin": ["a {} with plain smooth upholstery", "a {} with button tufting", "a {} with a striped fabric pattern", "a {} made of wood"]}      # (1 ene) con las dos preguntas salen las seis que los llevan; con una sola, media docena de sofás de cuero lisos
PESPUNTE = {"pespunte": ["a leather {} with visible stitched seams dividing the panels", "a {} with contrast stitching"], "sin": ["a {} without visible seams", "a {} with smooth upholstery"]}
COSIDO = {"liso": ["a {} with smooth plain upholstery and no buttons"], "botones": ["a {} with buttons on the cushions", "a button tufted {}"], "rombos": ["a chesterfield {} with deep diamond tufting", "a {} with diamond quilted stitching"], "canales": ["a {} with vertical channel stitching", "a {} with parallel stitched ribs"],
          "pespunte": ["a {} with visible contrast stitching along the seams"], "ribete": ["a {} with piping along the edges of the cushions"]}
DONDE = {"respaldo": ["buttons on the backrest of the {}", "a tufted back {}"], "asiento": ["buttons on the seat cushion of the {}", "a {} with tufted seat cushions"]}      # en doce con botones: los dos que los llevan en el asiento, 0,66 y 0,77; los demás, 0,52 como mucho
SENTIDO = {"tumbados": ["a {} with horizontal stitched ribs across the back and seat"], "de_pie": ["a {} with vertical stitched channels on the backrest"]}
FORRADAS = ("butaca", "tapizada", "oficina", "alta", "patin", "moderna", "barra")


def decidir(piel, n, silla=True):
    """n(preguntas) → notas de sus fotos. → dict(que, botones, rombos, canales, pespunte) o None si no va forrado"""
    if not piel:
        f = n(NO_TELA) if silla else {"forrado": 1.0}                         # un sofá siempre va forrado; con mantas o a cuadros se dudaba
        if f["forrado"] < 0.4 and max(f, key=f.get) != "forrado": return None
        t = n(TELA); k = max(t, key=t.get); r = dict(que=k if k not in ("lisa", "dibujo") and (t[k] > 0.6 or k == "terciopelo" and t[k] > 0.5 and t[k] > 2 * t["lisa"]) else "lisa")      # (1 ene) con varias fotos la nota se reparte: dos sofás de terciopelo daban 0,58 y 0,54
    else: r = dict(que="cuero_gastado" if n(CUERO)["cuero_gastado"] > 0.6 else "cuero")
    c = n(COSIDO)
    if n(BOTONES)["botones"] > 0.75 and c["botones"] + c["rombos"] > 0.42: r["botones"] = "asiento" if n(DONDE)["asiento"] > 0.6 else "respaldo"; r["rombos"] = c["rombos"] > 0.35
    elif n(RAYAS_COSIDAS)["canales"] > 0.7 and n(CANALES)["canales"] > 0.4: r["canales"] = "tumbados" if n(SENTIDO)["tumbados"] > 0.5 else "de_pie"
    elif piel and n(PESPUNTE)["pespunte"] > 0.55: r["pespunte"] = True
    return r


def poner(t, objs, cams, X, recortes=None, notas=None):
    """a sofás, sillones y sillas forradas. Las sillas iguales se miran juntas: llevan la misma tapicería → cuántos"""
    if recortes is None:
        import verificador as ve
        recortes = lambda o: [f[0].convert("RGB") for f in ve.recortes(cams, dict(o, caja=o.get("caja_vista") or o["caja"]) if o["tipo"] == "silla" else o, X, n=3)]
    if notas is None:
        import plantas, verificador as ve
        notas = lambda F, Q: plantas._notas(ve._siglip(), F, Q)
    G = {}; k = 0
    for o in objs:
        if o["tipo"] in ("sofa", "sillon"): G[("s", o["id"])] = [o]
        elif o["tipo"] == "silla" and o.get("estilo") in FORRADAS: G.setdefault((o["estilo"], o.get("material") == "piel"), []).append(o)
    for L in G.values():
        F = [f for o in L[:4] for f in recortes(o)][:8]
        if not F: continue
        n_ = {"sofa": "sofa", "sillon": "armchair"}.get(L[0]["tipo"], "chair"); r = decidir(L[0].get("material") == "piel", lambda Q: notas(F, {a: [x.format(n_) for x in v] for a, v in Q.items()}), n_ == "chair")
        if r is None: t.log(f"{L[0].get('nombre')}: no va forrada"); continue
        for o in L:
            a = 0.35 if o["tipo"] == "silla" and r["que"].startswith("cuero") else 0.2 if o["tipo"] == "silla" else min(0.9, max(0.15, float(o.get("blandura", 0.35)))); o["tapiceria"] = dict(r, arrugas=round(a * (0.5 if o.get("sofa_foto") else 1.0), 2)); k += 1
        t.log(f"{', '.join(str(o.get('nombre')) for o in L)}: tapicería {r}")
    return k
