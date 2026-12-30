"""(30 dic) La cajonera de frentes de espejo. Su color medido es el de lo que refleja (una pared dorada por la lámpara), y salía de madera clara; y como en el espejo casi no hay puntos, la altura se iba hasta la viga de encima"""
TEXTOS = {"espejo": ["a mirrored chest of drawers", "a chest of drawers with mirrored glass fronts reflecting the room"], "madera": ["a wooden chest of drawers", "an oak cabinet"], "pintado": ["a white chest of drawers", "a painted cabinet", "a grey chest of drawers"],
          "brillo": ["a glossy lacquered chest of drawers", "a black glossy cabinet"], "otro": ["a wardrobe", "a kitchen cabinet", "a metal filing cabinet"]}


def candidato(o):
    """una cajonera suelta: tres cajones o más, de lado a lado"""
    return o.get("tipo") in ("armario", "mueble_bajo", "comoda") and "caja" in o and sum(p["tipo"] == "cajon" and p["u1"] - p["u0"] > 0.85 for p in o.get("paneles") or []) >= 3 and not any(p["tipo"] == "espejo" for p in o["paneles"])


def sin_aire_encima(o):
    """en una de espejo, el «hueco» de encima del último cajón es lo que hay detrás: acaba en el cajón → True si se ha bajado"""
    P = o["paneles"]; h = [p for p in P if p["tipo"] == "hueco" and p["v1"] > 0.97 and p["u1"] - p["u0"] > 0.85]; c = [p for p in P if p["tipo"] == "cajon"]
    if len(h) != 1 or not 0.45 < h[0]["v0"] < 0.93 or max(p["v1"] for p in c) > h[0]["v0"] + 0.02: return False
    k = h[0]["v0"]; b = o["caja"]; b["z1"] = b["z0"] + (b["z1"] - b["z0"]) * k; o["paneles"] = [dict(p, v0=min(1.0, p["v0"] / k), v1=min(1.0, p["v1"] / k)) for p in P if p is not h[0]]; o["texturas"] = {}; return True


def poner(t, objs, cams, X, notas=None):
    """→ a cuántas se les pone el frente de espejo"""
    n = 0
    for o in objs:
        if not candidato(o): continue
        if notas is None:
            import plantas, verificador as ve
            F = [f[0] for f in ve.recortes(cams, o, X, n=5)]
            if not F: continue
            p = plantas._notas(ve._siglip(), F, TEXTOS)
        else: p = notas(o)
        if p["espejo"] < 0.6: continue                                        # la de verdad, 0,98; de otras diecinueve, la que más, 0,25
        a = o["caja"]["z1"]; b = sin_aire_encima(o); o["espejado"] = True; o["madera"] = False; o["color"] = o["color_lados"] = o["color_frente"] = [196, 197, 196]; o["texturas"] = {}; n += 1
        for q in o["paneles"]: q.update(madera=False, color=[196, 197, 196])
        t.log(f"{o.get('nombre')}: de espejo ({p['espejo']:.2f})" + (f"; acaba en el último cajón, a {o['caja']['z1']:.2f} m y no a {a:.2f}" if b else ""))
    return n
