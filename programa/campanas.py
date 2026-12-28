"""(24 dic) La campana que hay encima de la placa y de qué clase es la placa. La campana casi nunca la dan los detectores (es metal, brilla y está alta) y sin ella la cocina no se parece.
Encima de cada placa se mira en las fotos: SigLIP dice si hay campana y de qué forma, y el detector, en la pared enderezada, a qué altura y con qué ancho."""
import math
import numpy as np
from PIL import Image
import geometria as g
from comun import CFG

CAMPANA = {"piramide": ["a stainless steel pyramid chimney cooker hood", "a metal range hood with a chimney above a stove"], "cristal": ["a cooker hood with a curved glass canopy and a steel chimney"], "inclinada": ["a black angled glass cooker hood on a wall"],
           "caja": ["a box shaped steel cooker hood with a chimney"], "visera": ["a slim extractor hood built under a kitchen wall cabinet", "a visor cooker hood under a cupboard"]}
NADA = {"muebles": ["kitchen wall cabinets", "a kitchen cupboard door"], "pared": ["a plain kitchen wall", "kitchen wall tiles"], "microondas": ["a microwave oven on a shelf"], "ventana": ["a window above a kitchen worktop"], "techo": ["a ceiling with a lamp"]}
PLACA = {"gas": ["a stainless steel gas hob with cast iron grates", "a gas cooktop with four burners"], "gas_negra": ["a black glass gas hob with cast iron grates"], "vitro": ["a flat black glass ceramic hob", "an induction cooktop"]}


ACABADO = {"acero": ["a stainless steel cooker hood", "a shiny brushed metal range hood"], "blanco": ["a white painted cooker hood", "a cream colored range hood"], "negro": ["a black painted cooker hood", "a black metal range hood"]}


def placa_del_revisor(t, esc):
    """(26 dic) el revisor da la placa de cocinar como un aparato más: encima de la encimera salía una caja de cristal negro que tapaba los fuegos de gas. La dibuja la encimera («en_encimera»); si en ese sitio no tenía placa, se le apunta"""
    P = {w["nombre"]: w for w in esc["paredes"]}; n_ = 0
    for o in esc["objetos"]:
        b = o["caja"]
        if o["tipo"] != "electrodomestico" or b["z1"] - b["z0"] > 0.28 or b["z0"] < 0.60 or o.get("estilo") not in ("cocina", "horno", None): continue
        for e in esc.get("encimeras") or []:
            if e["pared"] not in P: continue
            a, eu, n, _ = _marco(P[e["pared"]]); p = np.array([b["cx"], b["cy"]]) - a; u, d = float(p @ eu), float(p @ n); c, s = abs(math.cos(b["yaw"]) * eu[0] + math.sin(b["yaw"]) * eu[1]), abs(-math.sin(b["yaw"]) * eu[0] + math.cos(b["yaw"]) * eu[1]); h = (c * b["sx"] + s * b["sy"]) / 2
            if not (e["u0"] - 0.1 < u < e["u1"] + 0.1 and 0 < d < e["prof"] + 0.15 and abs(b["z1"] - e["z"]) < 0.22): continue
            if not any(min(q["u1"], u + h) - max(q["u0"], u - h) > 0.1 for q in e.get("placas") or []):
                h = float(np.clip(h, 0.28, 0.46)); m = float(np.clip(u, e["u0"] + h + 0.02, max(e["u0"] + h + 0.02, e["u1"] - h - 0.02))); e.setdefault("placas", []).append(dict(u0=m - h, u1=m + h, d0=e["prof"] / 2 - 0.25, d1=e["prof"] / 2 + 0.25)); t.log(f"placa en {e['pared']}, a {m:.2f} m: la que vio el revisor")
            o["en_encimera"] = True; n_ += 1; break
    return n_


def zonas(esc):
    """dónde hay que mirar: una caja encima de cada placa → [(encimera, placa, pared, u del centro)]"""
    P = {w["nombre"]: w for w in esc["paredes"]}; return [(e, q, P[e["pared"]], (q["u0"] + q["u1"]) / 2) for e in esc.get("encimeras") or [] for q in e.get("placas") or [] if e["pared"] in P]


def _marco(w): a, b = np.array(w["a"], float), np.array(w["b"], float); L = float(np.hypot(*(b - a))); e = (b - a) / L; return a, e, np.array([e[1], -e[0]]), L


def _caja(w, u, an, fo, z0, z1): a, e, n, _ = _marco(w); c = a + e * u + n * fo / 2; return dict(cx=float(c[0]), cy=float(c[1]), sx=float(an), sy=float(fo), yaw=float(math.atan2(e[1], e[0])), z0=float(z0), z1=float(z1))


def medir(cams, w, u, z, H, detectar, fo=0.30):
    """en la pared enderezada (a la altura del frente de la campana) → (u0, u1, z0, z1, voto) o None"""
    a, e, n, L = _marco(w); u0, u1 = max(0.0, u - 0.85), min(L, u + 0.85); zb = z + 0.35; im, c = g.textura_nitida(cams, np.array([*(a + e * u0 + n * fo), zb]), np.array([*e, 0.0]), np.array([0, 0, 1.0]), u1 - u0, H - zb, normal=np.array([*n, 0.0]), px_m=300, max_cams=8)
    if c < 0.2: return None
    D = [q for q in detectar(Image.fromarray(im), ("cooker hood. range hood. extractor hood.",)) if q[1] > 0.3]; me = None
    for et, s, a0, a1, v0, v1 in D:
        x0, x1, y0, y1 = u0 + a0 * (u1 - u0), u0 + a1 * (u1 - u0), zb + v0 * (H - zb), zb + v1 * (H - zb)
        if not 0.38 < x1 - x0 < 1.35 or abs((x0 + x1) / 2 - u) > 0.45 or y0 > z + 1.05 or y1 - y0 < 0.05: continue
        if me is None or s > me[4]: me = (x0, x1, y0, y1, s)
    return me


def poner(t, esc, cams, X, detectar):
    import plantas, verificador
    if CFG.get("placa_del_revisor", True): placa_del_revisor(t, esc)
    Z = zonas(esc); H = float(esc["medidas"]["alto"]); objs = esc["objetos"]
    if not Z: return
    M = verificador._siglip()
    for e, q, w, u in Z:                                                      # la placa: de gas o de cristal
        z = e["z"]; I_ = [f[0] for f in verificador.recortes(cams, dict(caja=dict(_caja(w, u, q["u1"] - q["u0"] + 0.1, e["prof"], z - 0.02, z + 0.08))), X, n=3)]
        if I_:
            import cocina
            R = plantas._por_foto(M, I_, PLACA); p = np.maximum(1e-3, plantas._por_foto(M, I_, cocina.ENCIMA)[:, list(cocina.ENCIMA).index("placa")]) * R.max(1) ** 2; d = dict(zip(PLACA, (R * p[:, None]).sum(0) / p.sum())); k = max(d, key=d.get); t.log(f"placa en {w['nombre']}: {k} ({d[k]:.2f}; cada foto: " + " | ".join(f"{list(PLACA)[int(r.argmax())]} {r.max():.2f}" for r in R) + ")")      # manda la foto en la que se ve claro
            if k != "vitro" and d["gas"] + d["gas_negra"] > 0.6: q["clase"] = k if d[k] > 0.5 else "gas"
            else: q["clase"] = "vitro"
    for e, q, w, u in Z:
        z = e["z"]; a, eu, n, L = _marco(w); ya = None
        def en(o): b = o["caja"]; p = np.array([b["cx"], b["cy"]]) - a; return abs(p @ eu - u), p @ n
        for o in objs:                                                        # ¿la dio ya el detector (como «armario») o está dentro de un mueble alto?
            if o["caja"]["z0"] < z + 0.3: continue
            du, dn = en(o)
            if o.get("estilo") == "campana" and du < 0.7 and -0.1 < dn < 0.7: ya = o; break
        I_ = [f[0] for f in verificador.recortes(cams, dict(caja=_caja(w, u, 0.9, 0.5, z + 0.48, min(H, z + 1.4))), X, n=4, sin_puntos=True)]
        if not I_: continue
        d = plantas._notas(M, I_, {**CAMPANA, **NADA}); si = sum(d[k] for k in CAMPANA); k = max(CAMPANA, key=d.get); me = medir(cams, w, u, z, H, detectar)
        t.log(f"campana en {w['nombre']}: {si:.2f} de que la haya, {k} ({d[k]:.2f})" + (f"; vista de {100 * (me[1] - me[0]):.0f} cm, desde {me[2]:.2f} m ({me[4]:.2f})" if me else "; sin medir"))
        if ya is None and not (si > 0.7 or si > 0.45 and me and me[4] > 0.4): continue
        tapa = [o for o in objs if o is not ya and o["tipo"] in ("armario", "estanteria", "mueble_bajo") and o["caja"]["z0"] > z + 0.3 and en(o)[0] < 0.30 + 0.45 * max(o["caja"]["sx"], o["caja"]["sy"]) - 0.12 and -0.1 < en(o)[1] < 0.6]
        if tapa and k != "visera":
            if ya is None and si < 0.85: continue                              # hay un armario justo ahí: la campana va dentro
        if tapa: k = "visera"
        an = float(np.clip(me[1] - me[0], 0.5, 1.2)) if me else max(0.6, q["u1"] - q["u0"]); an = min((0.6, 0.7, 0.9, 1.2), key=lambda x: abs(x - an)); uc = float(np.clip((me[0] + me[1]) / 2, u - 0.2, u + 0.2)) if me else u; z0 = float(np.clip(me[2], z + 0.45, z + 0.85)) if me else z + 0.65
        if tapa: z0 = min(o["caja"]["z0"] for o in tapa) - 0.036; an = 0.6
        o = ya
        if o is None: o = dict(id=max([x["id"] for x in objs] + [0]) + 1, tipo="electrodomestico", nombre="campana", confianza=round(si, 2), detecciones=len(I_), puntos=0, desde_fotos=True, texturas={}); objs.append(o)
        for x in ("foto_aparato", "paneles"): o.pop(x, None)
        im = np.asarray(I_[0]); o.update(estilo="campana", campana=k, frente="y0", color=[30, 30, 32] if k == "inclinada" else [182, 183, 184], caja=_caja(w, float(np.clip(uc, an / 2, L - an / 2)), an, 0.48 if k != "visera" else 0.34, z0, z0 + 0.04 if k == "visera" else H - 0.004)); t.log(f"campana {k} de {100 * an:.0f} cm a {z0:.2f} m del suelo")
        if k != "inclinada" and CFG.get("acabado_campana", True): ac = plantas._notas(M, I_, ACABADO); q_ = max(ac, key=ac.get); o["acabado_campana"] = q_ if ac[q_] > 0.6 else "acero"; t.log("  acabado: " + ", ".join(f"{x_} {v_:.2f}" for x_, v_ in ac.items()))      # (26 dic) por el color no se sabe: el acero refleja la cocina, y al aclarar la casa entera una de acero salía blanca
    if CFG.get("salpicadero", True): salpicaderos(t, esc, cams, X, M)


SALPICA = {"acero": ["a stainless steel splashback behind a gas hob", "a brushed metal panel on the wall behind a cooker"], "cristal": ["a glossy glass splashback behind a cooker hob", "a coloured glass panel on a kitchen wall"], "azulejo": ["kitchen wall tiles behind a hob", "a tiled splashback"], "pared": ["a plain painted kitchen wall", "a kitchen wall with an electrical socket"]}


def salpicaderos(t, esc, cams, X, M):
    """(26 dic) la plancha de acero o de cristal de detrás de la placa, de la encimera a la campana: sin ella se veía la pared pelada. En siete cocinas: la que lo tiene, 0,97 de acero; las demás, 0,18 como mucho → e["salpicaderos"]"""
    import plantas, verificador
    for e, q, w, u in zonas(esc):
        a, eu, n, L = _marco(w); ca = next((o for o in esc["objetos"] if o.get("estilo") == "campana" and abs((np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a) @ eu - u) < 0.5), None); z0, z1 = e["z"] + 0.004, ca["caja"]["z0"] + 0.01 if ca else e["z"] + 0.65; an = max(q["u1"] - q["u0"], ca["caja"]["sx"] - 0.02 if ca else 0.0); c = float((np.array([ca["caja"]["cx"], ca["caja"]["cy"]]) - a) @ eu) if ca else u
        I_ = [f[0] for f in verificador.recortes(cams, dict(caja=_caja(w, c, an, 0.03, z0 + 0.02, z1 - 0.01)), X, n=4, sin_puntos=True)]
        if not I_: continue
        d = plantas._notas(M, I_, SALPICA); k = max(d, key=d.get)
        if k not in ("acero", "cristal") or d[k] < 0.6: continue
        s = dict(u0=round(max(0.0, c - an / 2), 3), u1=round(min(L, c + an / 2), 3), z0=round(z0, 3), z1=round(z1, 3), que=k)
        if k == "cristal":                                                    # su color, sin los brillos
            im, cb = g.textura_nitida(cams, np.array([*(a + eu * s["u0"]), z0]), np.array([*eu, 0.0]), np.array([0, 0, 1.0]), s["u1"] - s["u0"], z1 - z0, normal=np.array([*n, 0.0]), px_m=200, max_cams=8)
            if cb > 0.2: p = im[g.ULTIMA_MASCARA].astype(float); l = p.sum(1); s["color"] = [int(v) for v in np.median(p[(l > np.percentile(l, 15)) & (l < np.percentile(l, 60))], 0)]
        e.setdefault("salpicaderos", []).append(s); t.log(f"salpicadero de {k} detrás de la placa en {w['nombre']} ({d[k]:.2f}): {100 * (s['u1'] - s['u0']):.0f} cm de ancho, hasta {z1:.2f} m")
