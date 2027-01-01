"""(24 dic) La forma y el tablero de cada mesa, mirando sus fotos: redonda, ovalada o de esquinas; de cristal claro o ahumado, de madera, lacada, de piedra o con mantel.
La nube no sirve con el cristal (la luz lo atraviesa) y por eso una mesa redonda de cristal se dibujaba cuadrada."""
import math, os
import numpy as np
from PIL import Image
from comun import CFG

FORMA = {"redonda": ["a round table", "a table with a circular top"], "ovalada": ["an oval table"], "esquinas": ["a rectangular table", "a square table with four corners"]}
TABLERO = {"cristal": ["a glass table", "a table with a transparent glass top"], "ahumado": ["a table with a dark smoked glass top", "a black glass table"], "madera": ["a wooden table", "a table with a wood grain top"],
           "blanco": ["a table with a plain white top", "a white lacquered table"], "negro": ["a table with a matte black top"], "piedra": ["a table with a white marble top", "a table with a stone top"], "mantel": ["a table covered with a tablecloth"]}
CRISTAL = ("cristal", "ahumado")
PATAS_BLANCA = {"blancas": ["a white desk with white legs", "a white table with white legs"], "madera": ["a white table with wooden legs"], "metal": ["a white table with metal legs"], "negras": ["a white table with black legs"]}
PUF = {"puf": ["a leather ottoman", "a padded upholstered footstool", "an upholstered pouffe", "a storage ottoman bench with a cushioned top"], "mesa": ["a coffee table", "a low wooden table", "a glass coffee table", "a side table"], "otro": ["a cabinet", "a rug on the floor", "a cardboard box"]}
FORRO = {"piel": ["a leather ottoman", "a leather footstool"], "tela": ["a fabric upholstered ottoman", "a velvet or linen footstool"]}


def esquinas(o, P):
    """parte de los puntos del tablero que cae en las cuatro esquinas de su caja (círculo ≈ 0; rectángulo ≈ 0,07) o None"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); q = P[P[:, 2] > b["z1"] - 0.06][:, :2] - [b["cx"], b["cy"]]; lx, ly = np.abs(q @ [c, s]) / (b["sx"] / 2), np.abs(q @ [-s, c]) / (b["sy"] / 2)
    return float(((lx > 0.74) & (ly > 0.74) & (lx < 1.02) & (ly < 1.02)).sum() / len(q)) if len(q) > 200 else None


def tapa_vista(o, X):
    """(25 dic) qué parte del tablero tiene puntos medidos a su altura. El cristal casi no los da (0 a 0,5 en ocho mesas de cristal); la madera, por mucho que brille, sí (0,65 a 1 en treinta): una mesa de caoba encerada, con los cuadros reflejados, pasaba por cristal → (parte, puntos)"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); q = X[np.abs(X[:, 2] - b["z1"]) < 0.03][:, :2] - [b["cx"], b["cy"]]; lx, ly = q @ [c, s], q @ [-s, c]; H = np.histogram2d(lx, ly, bins=(max(2, int(b["sx"] / 0.06)), max(2, int(b["sy"] / 0.06))), range=((-b["sx"] / 2, b["sx"] / 2), (-b["sy"] / 2, b["sy"] / 2)))[0]; return float((H >= 2).mean()), int(H.sum())


def decidir(o, f, tb, esq=None):
    """f y tb: lo que dicen las fotos; esq: lo que dice la nube → (forma, tablero)"""
    b = o["caja"]; lar, cor = max(b["sx"], b["sy"]), max(1e-3, min(b["sx"], b["sy"])); f = dict(f); k = cor / lar; cr = tb["cristal"] + tb["ahumado"]
    if k < 0.72: f["redonda"] *= 0.15
    if k > 0.90 or k < 0.45: f["ovalada"] *= 0.3
    if esq is not None and cr < 0.5:                                          # con cristal no hay puntos fiables: mandan las fotos
        if esq > 0.035: f["redonda"] *= 0.25; f["ovalada"] *= 0.4
        elif esq < 0.008: f["esquinas"] *= 0.35
    s = sum(f.values()); f = {q: v / s for q, v in f.items()}; q = max(f, key=f.get); q = q if f[q] > 0.5 else "esquinas"; m = "cristal" if cr > 0.5 else max(tb, key=tb.get)
    if m == "cristal" and tb["ahumado"] > 0.6 * cr: m = "ahumado"
    return q, m, f


DE_VERDAD = {"mesa": ["a table with four legs", "a dining table", "a console table with legs", "a coffee table", "a desk"], "estanteria": ["a low open bookcase with shelves", "an open shelving unit with things on the shelves", "a bookshelf"], "mueble": ["a sideboard with doors", "a chest of drawers", "a kitchen cabinet with a worktop"]}


def es_mueble(z1, n):
    """una «mesa» que en sus fotos es un aparador, un mueble de la tele o una estantería baja (de 80 muebles mirados, cambian tres, y los tres con razón: los escritorios y las mesitas con cajón se quedan en 0,6 o menos)"""
    return 0.45 < z1 < 1.5 and n["estanteria"] + n["mueble"] > 0.70


def son_muebles(t, objs, cams, X, notas=None):
    """(25 dic) el detector llama mesa a cualquier cosa con tapa: una estantería baja con libros se dibujaba como una consola de cuatro patas, y el mueble de la tele, como una mesa → cuántas eran muebles"""
    import verificador
    n = 0
    for o in objs:
        if o["tipo"] not in ("mesa", "mesita") or o["caja"]["z0"] > 0.3 or not 0.45 < o["caja"]["z1"] < 1.5 or o.get("paneles") or o.get("estilo") in ("escritorio", "cristal", "tv_cristal"): continue
        if notas is None:
            import plantas
            F = [f[0] for f in verificador.recortes(cams, dict(o, caja=o.get("caja_vista") or o["caja"]), X, n=4)]
            if not F: continue
            d = plantas._notas(verificador._siglip(), F, DE_VERDAD)
        else: d = notas(o)
        if not es_mueble(o["caja"]["z1"], d): continue
        t.log(f"{o.get('nombre')}: no es una mesa, es {'una estantería baja' if d['estanteria'] > d['mueble'] else 'un mueble'} ({', '.join(f'{k} {v:.2f}' for k, v in d.items())})"); o["tipo"] = "estanteria" if d["estanteria"] > max(0.6, d["mueble"]) and CFG.get("estanteria_baja", True) else "mueble_bajo"; o["era_mesa"] = True; o["caja"]["z0"] = 0.0; n += 1      # (26 dic) abierta, con sus baldas: como mueble bajo salía con dos cajones que no tiene
        for k in ("estilo", "forma", "color_tablero", "color_patas", "tablero_que", "patas"): o.pop(k, None)
    return n


def con_tele(o, objs):
    """¿tiene una tele encima? Entonces es un mueble de la tele, no una mesita"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"])
    for q in objs:
        if q["tipo"] != "tele": continue
        d = [q["caja"]["cx"] - b["cx"], q["caja"]["cy"] - b["cy"]]
        if abs(d[0] * c + d[1] * s) < b["sx"] / 2 + 0.1 and abs(-d[0] * s + d[1] * c) < b["sy"] / 2 + 0.12 and -0.15 < q["caja"]["z0"] - b["z1"] < 0.2 and b["z1"] < 0.8: return True
    return False


def poner(t, objs, cams, X, IX=None, vistas=4):
    import plantas, verificador
    M = None
    for o in objs:
        if o["tipo"] not in ("mesa", "mesita") or o.get("cajones") or o.get("estilo") in ("cajonera", "pupitre") or o.get("paneles"): continue
        I_ = []
        try: I_ = [f[0] for f in verificador.recortes(cams, o, X, n=vistas, sin_puntos=bool(o.get("sin_puntos")))]
        except Exception as e: t.log(f"{o.get('nombre')}: fotos: {e}")
        r = t.ruta("recortes", "obj%02d.jpg" % o["id"])
        if not I_ and os.path.exists(r): I_ = [Image.open(r).convert("RGB")]
        if not I_: continue
        M = M or verificador._siglip()
        if o["caja"]["z1"] < 0.62 and max(o["caja"]["sx"], o["caja"]["sy"]) < 1.6:      # (24 dic) un puf o una banqueta tapizada hace de mesa de centro y el detector la llama mesa
            d = plantas._notas(M, I_, PUF)
            if d["puf"] > 0.55 and d["puf"] > 1.5 * d["mesa"]:
                q = plantas._notas(M, I_, FORRO); o["estilo"] = "puf"; o["material"] = "piel" if q["piel"] > 0.5 else "tela"; o["color"] = list(o.get("color_tablero") or o["color"]); f = plantas._notas(M, I_, FORMA); o["redonda"] = f["redonda"] > 0.6 and min(o["caja"]["sx"], o["caja"]["sy"]) > 0.72 * max(o["caja"]["sx"], o["caja"]["sy"])
                t.log(f"{o.get('nombre', o['tipo'])}: es un puf ({d['puf']:.2f}) de {o['material']} ({q[o['material']]:.2f}){', redondo' if o['redonda'] else ''}"); continue
        f, tb = plantas._notas(M, I_, FORMA), plantas._notas(M, I_, TABLERO); P = X[IX[str(o["id"])]] if IX is not None and str(o["id"]) in IX.files else None
        if X is not None and tb["cristal"] + tb["ahumado"] > 0.3 and CFG.get("tapa_vista", True):
            v_, n_ = tapa_vista(o, X)
            if v_ > 0.66 and n_ > 300: t.log(f"{o.get('nombre', o['tipo'])}: parecía de cristal ({tb['cristal'] + tb['ahumado']:.2f}), pero se le ve la tapa entera ({v_:.2f}, {n_} puntos): brilla, no es cristal"); tb = {k_: x * (0.05 if k_ in CRISTAL else 1.0) for k_, x in tb.items()}; k_ = sum(tb.values()); tb = {a: x / k_ for a, x in tb.items()}; o["brilla"] = True
        q, m, f2 = decidir(o, f, tb, esquinas(o, P) if P is not None else None); antes = o.get("estilo")
        o["_madera"] = round(float(tb["madera"]), 2); o["_era_cristal"] = m not in CRISTAL and (antes in ("cristal", "tv_cristal") or bool(o.get("brilla")))
        if m in CRISTAL and con_tele(o, objs): o["estilo"] = "tv_cristal"; o["vidrio"] = m; o.pop("redonda", None)
        elif m in CRISTAL: o["estilo"] = "cristal"; o["redonda"] = q in ("redonda", "ovalada"); o["vidrio"] = m
        else:
            if o.get("estilo") in ("cristal", "redonda"): o.pop("estilo"); o.pop("redonda", None)
            if q in ("redonda", "ovalada") and o.get("estilo") != "escritorio": o["estilo"] = "redonda"
            if m == "mantel" and tb[m] > 0.5 and CFG.get("mantel_cuelga", True) and solo_un_tapete(plantas._notas(M, I_, CAE)): t.log(f"{o.get('nombre', o['tipo'])}: lleva un tapete encima, no un mantel que cuelgue"); m = "madera"
            if m in ("piedra", "mantel") and tb[m] > 0.5: o["tablero_que"] = m
            if m == "madera" and o.get("estilo") is None and o["caja"]["z1"] > 0.6 and min(o["caja"]["sx"], o["caja"]["sy"]) < 1.0 and CFG.get("alas", True):
                al_ = plantas._notas(M, I_, ALAS)["alas"]
                if al_ > 0.85: o["alas"] = True; t.log(f"{o.get('nombre', o['tipo'])}: con las alas plegadas a los lados ({al_:.2f})")
            elif m == "blanco" and not (o.get("desde_fotos") or o.get("sin_puntos")) and tb[m] > 0.36 and tb[m] > 1.3 * tb["madera"] and CFG.get("mesa_blanca", True):
                o["tablero_que"] = "blanco"; pa = plantas._notas(M, I_, PATAS_BLANCA); k_ = max(pa, key=pa.get); o["_patas_blanca"] = k_ if pa[k_] > 0.45 else None
        t.log(f"{o.get('nombre', o['tipo'])}: {q} ({f2[q]:.2f}), tablero {m} ({tb[m]:.2f}); antes {antes}")


def blanquear(c, claro=86.0, q=0.35):
    """un blanco a media luz o con luz de bombilla, medido gris o tostado → su blanco"""
    from colores_vistos import lab
    from luz import a_rgb
    L, a, b = [float(v) for v in lab(np.array(c, float))]; return [int(v) for v in np.clip(a_rgb(max(L, claro), q * a, q * b), 0, 244)]


ALAS = {"alas": ["a wooden drop-leaf table with its leaves folded down hanging at the sides", "a gateleg table with folded leaves hanging down"], "fija": ["a wooden dining table with four legs", "a coffee table", "a writing desk with drawers", "a side table", "a table covered with a tablecloth"]}      # (30 dic) en 48 mesas, la que las tiene da 0,91 y las demás, 0,78 como mucho


CAE = {"cuelga": ["a table covered with a tablecloth hanging down over the sides", "a table fully covered by a large cloth that drapes over the edges"], "encima": ["a bare wooden table with a small runner or placemat on top", "a wooden drop-leaf table with a cloth on top", "a table with a runner in the middle showing its wooden top"],
       "desnuda": ["a bare table without any cloth", "a wooden table"]}


FALDON = {"mantel": ["a table covered with a tablecloth hanging down the sides", "a round table with a draped tablecloth"], "camino": ["a table with a small table runner or placemats"], "desnuda": ["a bare wooden table", "a plain table without tablecloth", "a desk", "a glass table", "a coffee table"]}


def con_faldon(I_):
    """¿le cuelga un mantel por los lados? Entonces no se le pueden ver cajones: lo oscuro de debajo es la sombra o una silla metida. (31 dic) una mesa ovalada con mantel salía de escritorio con un cajón (42899650). En 82 mesas: ella da 0,76; las que tienen cajones de verdad, 0,27 como mucho"""
    if not I_: return False, 0.0
    import plantas, verificador
    v = float(plantas._notas(verificador._siglip(), I_, FALDON)["mantel"]); return v > 0.45, v


QUE_MADERA = {"tablones": ["a rustic farmhouse table made of wooden planks with knots", "a knotty pine wood table"], "gastada": ["an old worn weathered wooden table with scratches and stains"], "pulida": ["a polished dark mahogany antique table", "a glossy reddish brown wood table"],
              "normal": ["a modern wooden table with a smooth plain top", "an oak table", "a laminate wood effect table"], "otra": ["a white painted table", "a black table", "a glass table", "a table covered with a cloth", "a plastic table"]}


def que_madera(t, objs, cams, X, notas=None):
    """(1 ene) ¿de tablones con nudos, o barnizada y con brillo? → o["madera_que"]. En 103 mesas, con más de 0,6: de tablones, tres de tres; pulidas, ocho de nueve (la otra es un piano). La que ya lleva su foto o su chapa se queda como está"""
    k = 0
    if notas is None:
        import plantas, verificador as ve
        def notas(o): F = [f[0].convert("RGB") for f in ve.recortes(cams, o, X, n=4)]; return plantas._notas(ve._siglip(), F, QUE_MADERA) if F else None
    for o in objs:
        if o["tipo"] not in ("mesa", "mesita") or o.get("sin_puntos") or o.get("tablero_que") or o.get("tapa_foto") or o.get("estilo") in ("cristal", "tv_cristal", "puf"): continue
        n = notas(o); q = n and max(n, key=n.get)
        if n and q in ("tablones", "pulida") and n[q] > 0.6: o["madera_que"] = q; k += 1; t.log(f"{o.get('nombre')}: madera {'de tablones, con sus nudos' if q == 'tablones' else 'barnizada, con brillo'} ({n[q]:.2f})")
    return k


CAMINO = {"camino": ["a dining table with a long fabric table runner down the middle", "a table with a table runner"], "mantel": ["a table fully covered with a tablecloth"], "nada": ["a bare table", "a desk with a laptop", "a table with objects on it", "a sideboard"]}


def franja_de_otro_color(X, C, b, paso=0.04):
    """la tira de tela a lo largo (o a lo ancho) de la mesa, por el color de los puntos de la tapa → (cuánto destaca, eje (0: a lo largo de x), (desde, hasta) desde el centro, color de la tira, color de la mesa) o None"""
    from alfombras import _lab
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); D = X[:, :2] - [b["cx"], b["cy"]]; u, v = D @ [c, s], D @ [-s, c]; m = (np.abs(u) < b["sx"] / 2 - .02) & (np.abs(v) < b["sy"] / 2 - .02) & (np.abs(X[:, 2] - b["z1"]) < .035)
    if m.sum() < 1500: return None
    K = C[m].astype(np.float32); L = np.asarray(_lab(K)); u, v = u[m], v[m]; me = None; pe = np.array([.7, 1.3, 1.3])
    for eje, t, T in ((0, v, b["sy"]), (1, u, b["sx"])):
        n = int(T / paso)
        if n < 8: continue
        k = np.clip(((t + T / 2) / T * n).astype(int), 0, n - 1); P = np.array([np.median(L[k == i], 0) if (k == i).sum() > 25 else [np.nan] * 3 for i in range(n)])
        if np.isnan(P[:, 0]).mean() > .3: continue
        for i in range(2, n - 3):
            for j in range(i + 3, n - 1):
                if not .18 < (j - i) * paso < .62 or abs((i + j) / 2 - n / 2) * paso > .16: continue
                d, f = P[i:j], np.r_[P[:i], P[j:]]
                if np.isnan(d[:, 0]).all() or np.isnan(f[:, 0]).all(): continue
                cd, cf = np.nanmedian(d, 0), np.nanmedian(f, 0); q = float(np.linalg.norm((cd - cf) * pe) / (4 + np.nanmean(np.linalg.norm((d - cd) * pe, axis=1)) + np.nanmean(np.linalg.norm((f - cf) * pe, axis=1))))
                if me is None or q > me[0]: me = (q, eje, (i * paso - T / 2, j * paso - T / 2), k, i, j)
    if me is None: return None
    q, eje, ab, k, i, j = me; en = (k >= i) & (k < j); return q, eje, ab, np.median(K[en], 0), np.median(K[~en], 0)


def camino_de_mesa(t, objs, cams, X, C, notas=None):
    """(1 ene) el camino de mesa: o["camino"] = dict(eje, a, b, color). En 53 mesas, los tres que lo llevan destacan 1,9 o más y en las fotos dan 0,44 o más; ninguna otra cumple las dos cosas (un escritorio con su hule destaca, pero no lo parece) → cuántos"""
    n = 0
    if notas is None:
        import plantas, verificador as ve
        def notas(o): F = [f[0].convert("RGB") for f in ve.recortes(cams, o, X, n=4)]; return plantas._notas(ve._siglip(), F, CAMINO) if F else None
    for o in objs:
        b = o["caja"]
        if o["tipo"] != "mesa" or o.get("tablero_que") == "mantel" or o.get("tapa_foto") or max(b["sx"], b["sy"]) < .9 or b["z1"] < .6: continue
        r = franja_de_otro_color(X, C, b)
        if r is None or r[0] < 1.7: continue
        q = notas(o)
        if not q or q["camino"] < 0.4: continue
        k = np.clip(np.array(o.get("color_tablero") or o["color"], float) / np.maximum(r[4], 8), .6, 1.8).mean(); o["camino"] = dict(eje=r[1], a=round(r[2][0], 3), b=round(r[2][1], 3), color=[int(v) for v in np.clip(r[3] * k, 8, 240)]); n += 1
        t.log(f"{o.get('nombre')}: con un camino de mesa de {100 * (r[2][1] - r[2][0]):.0f} cm {o['camino']['color']} (destaca {r[0]:.1f}; {q['camino']:.2f})")
    return n


def solo_un_tapete(n):
    """(30 dic) una mesa de alas de madera, con un camino navideño encima, salía con un mantel marrón hasta media pata. En siete mesas: las de mantel dan 0,44-0,60 en «cuelga»; la del camino y la del tapete de ganchillo, 0,14 y 0,17"""
    return n["encima"] > 0.5 and n["encima"] > 2.5 * n["cuelga"]


def parda(c):
    """(31 dic) un tablero blanco con luz de bombilla sale crema, no marrón oscuro: [123, 101, 77] es madera (47333040), aunque la foto entera, con sus patas blancas, pareciera de una mesa blanca (0,48)"""
    return max(c) < 150 and c[0] >= c[1] >= c[2] and max(c) - min(c) > 0.33 * max(c)


def rematar(t, objs):
    """(25 dic) la mesa que en las fotos se diría blanca se dibuja blanca: medida de noche salía gris verdosa y con vetas de madera. Las patas, igual si son del mismo color que el tablero (o si se han visto blancas)"""
    n = 0
    for o in objs:
        if o.get("tablero_que") != "blanco": continue
        c = list(o.get("color_tablero") or o["color"])[:3]; p = o.get("color_patas")
        if parda(c): t.log(f"{o.get('nombre')}: parecía blanca, pero mide {[int(v) for v in c]}: se queda con su color"); o["tablero_que"] = None; continue
        if max(c) - min(c) > 0.55 * max(c): continue                          # un color de verdad (amarillo, rojo): el modelo se ha equivocado
        o["color_tablero"] = blanquear(c); o["sin_tono"] = True; n += 1
        if p is None or o.get("patas_que") == "blancas" or o.pop("_patas_blanca", None) == "blancas" or max(p[:3]) - min(p[:3]) < 0.22 * max(p[:3]) and sum(p[:3]) > 0.7 * sum(c):
            o["color_patas"] = blanquear(p[:3] if p else c)
            if o.get("patas_que") in (None, "madera"): o["patas_que"] = "blancas"      # lacadas, sin veta
        if "color" in o: o["color"] = list(o["color_tablero"])
        o["madera"] = False; o.pop("chapa", None); (o.get("texturas") or {}).pop("arriba", None); t.log(f"{o.get('nombre')}: blanca, {[int(v) for v in c]} → {o['color_tablero']}")
    return n
