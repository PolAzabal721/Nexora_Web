"""(25 dic) De qué color es de verdad la pintura de una pared, comparada con algo blanco que tiene al lado en la misma foto: el radiador, el cerco de la puerta o el de la ventana. Los dos reciben casi la misma luz, así que lo que se llevan no depende de la bombilla ni de la exposición.
Antes solo se comparaba con el rodapié, que está a la sombra y medio tapado: un comedor verde oscuro salía verde oliva claro."""
import math
import numpy as np
import geometria as g

BLANCO = 0.80                                                                 # lo que refleja un esmalte blanco


def lineal(v): v = np.asarray(v, float) / 255; return np.where(v > 0.04045, ((v + 0.055) / 1.055) ** 2.4, v / 12.92)
def srgb(v): v = np.clip(np.asarray(v, float), 0, 1); return 255 * np.where(v > 0.0031308, 1.055 * v ** (1 / 2.4) - 0.055, 12.92 * v)


def _leer(c, P, holgura=0.05):
    """color de esos puntos en la foto, solo donde lo que se ve está a su distancia → (colores, qué puntos)"""
    u, v, z = c.proyectar(P); D = c.profundidad(); ok = (z > 0.3) & (u > 2) & (v > 2) & (u < c.w - 3) & (v < c.h - 3)
    if D is None or ok.sum() < 6: return None
    i = np.where(ok)[0]; d = D[(v[i] * D.shape[0] / c.h).astype(int), (u[i] * D.shape[1] / c.w).astype(int)]; k = (d > 0) & (np.abs(d - z[i]) < holgura + 0.015 * z[i]); i = i[k]
    if len(i) < 6: return None
    im = c.imagen(); x, y = u[i].astype(int), v[i].astype(int); return np.median(np.stack([im[y + a, x + b] for a in (-1, 0, 1) for b in (-1, 0, 1)]), 0).astype(float), i


def _marco(w):
    a = np.array(w["a"], float); e = np.array(w["b"], float) - a; L = float(np.hypot(*e)); e = e / max(1e-6, L); return a, e, np.array([e[1], -e[0]]), L


def blancos(esc, w):
    """puntos de lo que suele ser blanco en esa pared: el frente de los radiadores y los cercos de puertas y ventanas → [(puntos, u medio, z medio)]"""
    a, e, n, L = _marco(w); R = []
    for o in esc["objetos"]:
        if o["tipo"] != "radiador" or o.get("toallero"): continue
        b = o["caja"]; q = np.array([b["cx"], b["cy"]]) - a
        if abs(q @ n) > 0.25 or not 0 < q @ e < L: continue
        f = q @ n + min(b["sx"], b["sy"]) / 2; la = max(b["sx"], b["sy"]); u = np.linspace(-0.45, 0.45, 26) * la + q @ e; z = np.linspace(b["z0"] + 0.06, b["z1"] - 0.05, 9); R.append((np.array([[*(a + e * x + n * f), y] for x in u for y in z]), float(q @ e), (b["z0"] + b["z1"]) / 2))
    for k, m in (("puertas", 0.035), ("ventanas", 0.03), ("vanos", 0.035)):
        for q in w.get(k) or []:
            z0, z1 = float(q.get("z0", 0.0)), float(q.get("z1") or 2.0)
            for x in (q["u0"] - m, q["u1"] + m, q["u0"] + m, q["u1"] - m): R.append((np.array([[*(a + e * (x + dx) + n * 0.012), y] for y in np.linspace(max(0.3, z0), z1 - 0.05, 26) for dx in (-0.012, 0.012)]), float(x), (max(0.3, z0) + z1) / 2))
    return R


def medir(esc, cams, w, cerca=0.75, tope=60):
    """→ dict(color=[r, g, b] (lo que refleja, en sRGB), fotos, dispersion, blanco) o None"""
    a, e, n, L = _marco(w); R = blancos(esc, w)
    if not R: return None
    H = float(esc["medidas"]["alto"]); hu = [(q["u0"] - 0.10, q["u1"] + 0.10, float(q.get("z0", 0.0)) - 0.10, float(q.get("z1") or 2.0) + 0.10) for k in ("puertas", "ventanas", "vanos", "cuadros", "chimeneas") for q in w.get(k) or []]; G = np.array([[u, z] for u in np.arange(0.08, L - 0.05, 0.09) for z in np.arange(0.35, min(H - 0.15, 2.1), 0.09) if not any(x0 < u < x1 and z0 < z < z1 for x0, x1, z0, z1 in hu)])
    if len(G) < 12: return None
    W = np.c_[a + G[:, :1] * e, G[:, 1]]; V = []
    for c in cams[:: max(1, len(cams) // 90)]:
        r = _leer(c, W, 0.035)
        if r is None: c.libre(); continue
        for P, u, z in R:
            q = _leer(c, P, 0.045)
            if q is None or len(q[1]) < 8: continue
            bl = np.median(P[q[1]], 0); m = np.linalg.norm(W[r[1]] - bl, axis=1) < cerca
            if m.sum() < 6: continue
            B = q[0]; l = B.sum(1); B = B[l >= np.percentile(l, 50)]; b = np.median(B, 0); p = np.median(r[0][m], 0)
            if max(b) > 252 or max(b) < 90 or (max(b) - min(b)) / max(b) > 0.48 or min(p) < 4: continue      # quemado, a oscuras o de color: no sirve
            V.append((lineal(p) / np.maximum(1e-4, lineal(b)), len(q[1]) * min(1.0, m.sum() / 20), b, c.nombre))
        c.libre()
        if len(V) >= tope: break
    if len({v[3] for v in V}) < 3: return None
    Q = np.log(np.maximum(1e-3, np.array([v[0] for v in V]))); m = np.median(Q, 0); di = float(np.median(np.abs(Q - m).max(1))); lum = np.exp(m) * BLANCO; return dict(color=[int(round(x)) for x in srgb(np.minimum(lum, 0.92))], fotos=len({v[3] for v in V}), dispersion=round(di, 2), blanco=[int(x) for x in np.median([v[2] for v in V], 0)], bajo=_bajo(Q))


def _bajo(Q):
    """(30 dic) el color en las vistas sin brillo: el reflejo de una ventana solo puede aclarar"""
    k = np.argsort(Q.sum(1))[:max(2, int(0.25 * len(Q)))]; return [int(round(x)) for x in srgb(np.minimum(np.exp(np.median(Q[k], 0)) * BLANCO, 0.92))]


def buena(r): return bool(r) and r["fotos"] >= 5 and r["dispersion"] <= 0.30 and max(r["blanco"]) >= 175      # visto en cinco fotos que dicen lo mismo, y con el blanco bien iluminado: contra una ventana, el cerco sale gris y la pared, demasiado clara


def sin_apoyo(x, c, otras, fotos=10):
    """(2 ene) x: lo que dice la única pared bien medida; c: el color que tiene la pintura; otras: las medidas con más dudas. Una pared junto a un blanco azulado de la ventana puso de rosa oscuro una casa crema (45662816), cuando las otras dos, con 14 y 24 fotos, la veían clara → ¿todas las demás quedan más cerca de c que de x?"""
    l = lambda v: float(np.log(np.asarray(v, float).mean() + 0.02)); O = [l(lineal(r["color"])) for r in otras if r["fotos"] >= fotos]; return len(O) >= 2 and abs(l(x) - l(lineal(c))) > 0.3 and all(abs(o - l(lineal(c))) < abs(o - l(x)) for o in O)


def tono_en_medio(x, c):
    """(2 ene) paredes grises que salían lilas (45261598): a la pared le daba la ventana y a su rodapié la bombilla, y una sola pared así la volvía azul. Cuánta luz refleja se queda como se midió; el tono, si lo medido tira a azul y lo que se ve a cálido (o al revés) y no hay otra pared que lo confirme, en medio"""
    x, c = np.asarray(x, float), np.asarray(c, float); a, b = x / x.mean(), c / max(c.mean(), 1e-6)
    if (a[2] - a[0]) * (b[2] - b[0]) >= 0: return x
    m = np.sqrt(np.maximum(a * b, 1e-6)); return m / m.mean() * x.mean()


def aplicar(t, esc, cams, techo=None):
    """las paredes de la misma pintura, con lo medido en todas ellas → cuántos colores cambia"""
    J, n = {}, 0
    for w in esc["paredes"]:
        if w.get("color_liso"): J.setdefault(tuple(int(v) for v in w["color_liso"]), []).append(w)
    for c, L in J.items():
        V = [(w["nombre"], medir(esc, cams, w)) for w in L]; B = [r for _, r in V if buena(r)]
        if not B: continue
        if techo:                                                             # (2 ene) un rodapié (o radiador) crema, más amarillo que el techo, pintaba de lila las paredes grises de 45261598: lo que le sobra de amarillo es pintura suya
            import suelo_blanco
            for r in B:
                q = suelo_blanco.rodapie_crema(r["color"], r["blanco"], techo)
                if q: t.log(f"pared {list(c)}: lo blanco de al lado {r['blanco']} es crema (techo {[int(v) for v in techo]}): {r['color']} → {q}"); r["color"] = q
        p = np.array([r["fotos"] / (0.08 + r["dispersion"]) for r in B]); x = np.exp(np.average(np.log(np.maximum(1e-3, lineal([r["color"] for r in B]))), axis=0, weights=p)); d = float(np.abs(np.log((x + 0.02) / (lineal(c) + 0.02))).max())
        if d < 0.18: continue
        if len(B) == 1 and sin_apoyo(x, c, [r for _, r in V if r and not buena(r)]): t.log(f"pared {list(c)}: una sola da {B[0]['color']} ({B[0]['fotos']} fotos) y las demás salen más parecidas a como está: se queda"); continue
        if len(B) == 1 and B[0]["dispersion"] > 0.15: x = tono_en_medio(x, lineal(c))      # si sus fotos no se ponen de acuerdo
        z = [int(round(v)) for v in srgb(x)]; n += 1
        for w in L: w["color_liso"] = list(z)
        t.log(f"pared {list(c)} → {z}, comparada con lo blanco que tiene al lado: " + "; ".join(f"{k} {r['color']} ({r['fotos']} fotos, ± {r['dispersion']}, blanco {r['blanco']}{'' if buena(r) else ', no cuenta'})" for k, r in V if r))
    return n


def con_el_rodapie(esc, cams, w, claro=110):
    """(29 dic) la pintura de una pared, comparada por tramos de 40 cm con el rodapié blanco que tiene debajo → dict(color, fotos, dispersion, blanco) o None"""
    al = float((esc.get("rodapie") or {}).get("alto") or 0.08); a, e, n, L = _marco(w); B, F, V = [], [], []
    for u in np.arange(0.06, L - 0.05, 0.05):
        if any(q["u0"] - 0.08 < u < q["u1"] + 0.08 and float(q.get("z0", 0)) < 0.5 for k in ("puertas", "vanos", "ventanas", "chimeneas") for q in w.get(k) or []): continue
        B += [(*(a + e * u + n * 0.013), z, u) for z in np.linspace(0.25 * al, al - 0.015, 4)]; F += [(*(a + e * u + n * 0.002), z, u) for z in np.linspace(al + 0.05, al + 0.35, 6)]
    if len(B) < 20: return None
    B, F = np.array(B), np.array(F)
    for c in cams[:: max(1, len(cams) // 110)]:
        b = _leer(c, B[:, :3], 0.03); f = _leer(c, F[:, :3], 0.03) if b is not None else None; c.libre()
        if f is None: continue
        kb, kf = np.floor(B[b[1], 3] / 0.4), np.floor(F[f[1], 3] / 0.4)
        for k in np.intersect1d(kb, kf):
            x, y = b[0][kb == k], f[0][kf == k]
            if len(x) < 8 or len(y) < 10: continue
            l = x.sum(1); x = np.median(x[l >= np.percentile(l, 50)], 0); y = np.median(y, 0)
            if max(x) > 250 or max(x) < claro or (max(x) - min(x)) / max(x) > 0.45 or min(y) < 4: continue
            V.append((lineal(y) / np.maximum(1e-4, lineal(x)), x, c.nombre))
    if len({v[2] for v in V}) < 3: return None
    Q = np.log(np.maximum(1e-3, np.array([v[0] for v in V]))); m = np.median(Q, 0); return dict(color=[int(round(x)) for x in srgb(np.minimum(np.exp(m) * BLANCO, 0.92))], fotos=len({v[2] for v in V}), dispersion=round(float(np.median(np.abs(Q - m).max(1))), 2), blanco=[int(x) for x in np.median([v[1] for v in V], 0)], bajo=_bajo(Q))


def oscuras(t, esc, cams, medidas=None):
    """(29 dic) una habitación pintada de un color oscuro: cada pared salía de un color (azul claro la del ventanal, marrón la de la lámpara, gris la otra) y es la misma pintura. El rodapié blanco lo dice: si cuatro paredes o más, cada una con su luz, dan el mismo color oscuro, es ese.
    Con las claras no se toca nada: el rodapié está a la sombra y las sube → cuántas paredes cambia"""
    ro = (esc.get("rodapie") or {}).get("color")
    W = [w for w in esc["paredes"] if w.get("color_liso") and not any(w.get(k) for k in ("papel", "alicatado", "piedra", "ladrillo"))]
    if not ro or min(ro) < 200 or len(W) < 4 or sum(1 for w in W if np.mean(w["color_liso"]) < 165) < 0.6 * len(W): return 0
    M = [(w, (medidas or con_el_rodapie)(esc, cams, w)) for w in W]; B = [(w, r) for w, r in M if r and r["fotos"] >= 5 and r["dispersion"] <= 0.36]
    if len(B) < 4: return 0
    Q = np.log([np.maximum(1e-3, lineal(r["color"])) for _, r in B]); p = np.array([r["fotos"] ** 0.5 / (0.1 + r["dispersion"]) for _, r in B]); m = np.average(Q, axis=0, weights=p); ig = np.abs(Q - m).max(1) < 0.55
    if ig.sum() < 4 or ig.mean() < 0.75: return 0
    m = np.average(Q[ig], axis=0, weights=p[ig]); z = [int(round(v)) for v in srgb(np.exp(m))]
    if np.mean(z) > 140: return 0
    otras = [w for (w, r) in B if not any(w is b[0] and k for b, k in zip(B, ig))]; n = 0
    for w in W:
        if any(w is o for o in otras) or np.mean(w["color_liso"]) >= 165: continue
        w["color_liso"] = list(z); n += 1
    t.log(f"pintura oscura: {int(ig.sum())} paredes, cada una con su luz, dicen lo mismo contra el rodapié blanco: {z} (" + "; ".join(f"{w['nombre']} {r['color']}" for w, r in B) + ")"); return n


def _bien_iluminada(k, p, pct=0.75):
    """de lo que dicen varias paredes (k) de largo p, lo de las mejor iluminadas: la que hace tres cuartos del largo, de oscura a clara"""
    o = np.argsort(k); a = np.cumsum(np.array(p, float)[o]); return float(np.array(k, float)[o][int(np.searchsorted(a, pct * a[-1]))])


def por_el_techo(t, esc, crudo, techo, antes, mejor=False):
    """(30 dic) sin rodapié blanco ni nada con que comparar, la pintura se quedaba con la claridad de la pared peor iluminada: paredes blancas en gris y una amarilla en verdoso (47334597). El techo es blanco y le da la misma luz. En las veinte casas que sí tenían referencia, esta cuenta se aparta 14 de 255.
    crudo: {pared: su color en las fotos}; techo: el del techo en las fotos; antes: {pared: el color que tenía antes de compararla con lo blanco}. Solo aclara, y solo grupos de dos paredes o más que nadie haya corregido ya → [(antes, después)]"""
    if not techo or min(techo) < 100: return []
    T = np.array(techo, float); G = {}; de = lambda w: math.hypot(w["b"][0] - w["a"][0], w["b"][1] - w["a"][1]); S = []
    if (T.max() - T.min()) / T.max() > 0.34: return []
    for w in esc["paredes"]:
        if w.get("color_liso") and not any(w.get(k) for k in ("papel", "alicatado", "piedra", "ladrillo", "franja")): G.setdefault(tuple(int(v) for v in w["color_liso"]), []).append(w)
    for c, L in G.items():
        V = [(w, np.array(crudo[w["nombre"]], float)) for w in L if crudo.get(w["nombre"])]
        if len(V) < 2 or any(antes.get(w["nombre"]) and list(antes[w["nombre"]]) != list(w["color_liso"]) for w in L): continue
        p = [de(w) for w, _ in V]; k = float(np.average([min(1.15, x.sum() / T.sum()) for _, x in V], weights=p))
        if mejor: k = max(k, 0.94 * min(1.0, _bien_iluminada([x.sum() / T.sum() for _, x in V], p)))      # (31 dic) la misma pintura en la pared en sombra sale a la mitad: con la media, una cocina amarilla clara (47334597) se quedaba verdosa y oscura
        me = 235 * 0.97 * min(1.0, k); a = np.array(c, float)
        if k < 0.85 or me < 1.10 * a.mean(): continue
        q = np.average([np.log(np.maximum(x, 6) / T) for _, x in V], axis=0, weights=p); tb, ta = float(q[0] - q[2]), float(np.log(max(6, a[0]) / max(6, a[2]))); n = a
        if 0.22 < tb < 0.9 and tb > ta + 0.04: n = np.exp(q)                  # de color de verdad: con el tono que le saca al techo
        n = n * me / n.mean(); n = n * min(1.0, 246 / n.max()); z = [int(v) for v in n]; S.append((list(c), z)); t.log(f"paredes {list(c)}: comparadas con el techo blanco ({', '.join(w['nombre'] for w, _ in V)}; × {k:.2f}) son más claras: {z}")
        for w in L: w["color_liso"] = list(z)
    return S


def acento_oscuro(t, esc, cams, medidas=None):
    """(30 dic) una sola pared azul marino en una habitación crema se igualaba con las demás y salía beige (40958748). Contra su rodapié blanco es oscurísima y las otras, contra el suyo, claras: es otra pintura. Se pasa al final del todo → [paredes cambiadas]"""
    ro = (esc.get("rodapie") or {}).get("color")
    if not ro or min(ro) < 200: return []
    W = [w for w in esc["paredes"] if w.get("color_liso") and not any(w.get(k) for k in ("papel", "alicatado", "piedra", "ladrillo", "franja"))]; lu = lambda c: float(np.array(c, float) @ [0.3, 0.59, 0.11]); de = lambda w: math.hypot(w["b"][0] - w["a"][0], w["b"][1] - w["a"][1])
    f = medidas or (lambda e, c, w: (con_el_rodapie(e, c, w), medir(e, c, w))); M = [(w, *f(esc, cams, w)) for w in W if de(w) > 0.8]; ve = lambda r: bool(r) and r["fotos"] >= 5
    if not any(ve(r) and lu(r["color"]) > 165 for _, a, b in M for r in (a, b)): return []      # ninguna otra se ve clara: puede ser la luz
    S = []
    for w, a, b in M:
        if ve(a) and a["dispersion"] <= 0.55 and lu(a["color"]) < 92 and (not ve(b) or lu(b["color"]) < 125) and lu(w["color_liso"]) > 1.35 * lu(a["color"]):
            z = [int(v) for v in a["color"]]; t.log(f"{w['nombre']} {w['color_liso']}: contra su rodapié blanco es oscura ({a['fotos']} fotos, ± {a['dispersion']}) y otras paredes son claras: pared de otro color, {z}"); w["color_liso"] = z; w["oscura_de_verdad"] = True; S.append(w["nombre"])
    return S


def las_otras_oscuras(t, esc, hechas):
    """(1 ene) hechas: las paredes que `acento_oscuro` ha pasado a su color. Las que contra el rodapié también salían oscurísimas (_otra_pintura) pero se ven en pocas fotos son de esa misma pintura → las cambiadas"""
    W = {w["nombre"]: w for w in esc["paredes"]}; S = [n for n, w in W.items() if w.pop("_otra_pintura", False) and n not in hechas and w.get("color_liso")]
    if not hechas: return []
    for n in S: t.log(f"{n} {W[n]['color_liso']}: contra su rodapié es igual de oscura que {hechas[0]}: {W[hechas[0]]['color_liso']}"); W[n]["color_liso"] = list(W[hechas[0]]["color_liso"]); W[n]["oscura_de_verdad"] = True
    return S


def no_tan_clara(t, esc, cams, medidas=None):
    """(30 dic) un dormitorio verde azulado salía BLANCO: su rodapié, medio tapado por la moqueta, parecía igual de claro que la pared. Mirado pared a pared y por tramos, tres daban el mismo verde azulado contra lo blanco que tienen al lado (el rodapié o el radiador).
    En 60 casas, las claras dan de 180 para arriba y solo tres dan menos de 165, y las tres son oscuras de verdad → cuántas paredes cambia"""
    W = [w for w in esc["paredes"] if w.get("color_liso") and not any(w.get(k) for k in ("papel", "alicatado", "piedra", "ladrillo"))]
    if len(W) < 3 or np.max([np.mean(w["color_liso"]) for w in W]) < 150: return 0
    M = [(w["nombre"], r) for w in W for f in ((medidas,) if medidas else (con_el_rodapie, medir)) for r in (f(esc, cams, w),) if r and r["fotos"] >= 3 and r["dispersion"] <= 0.36]
    if len({n for n, _ in M}) < 3: return 0
    z = np.median([r["color"] for _, r in M], 0); me = float(z.mean())
    if me >= 165 or max(np.mean(r["color"]) for _, r in M) > 185: return 0      # con que una sola salga clara, ya no es seguro
    L = [w for w in W if np.mean(w["color_liso"]) > 1.25 * me]; de = sorted({tuple(w["color_liso"]) for w in L})
    for w in L: w["color_liso"] = [int(round(v)) for v in z]
    if L: t.log(f"paredes {de}: contra lo blanco que tienen al lado, {len({n for n, _ in M})} paredes dicen que no son claras (" + "; ".join(f"{n} {r['color']}" for n, r in M) + f"): {L[0]['color_liso']}")
    return len(L)


def oscura_con_brillo(t, esc, cams, medidas=None):
    """(30 dic) una pared negra satinada, enfrente del ventanal, salía gris y con nubes: su reflejo. Contra el blanco de al lado, una pared mate da siempre lo mismo; esta, de una foto a otra, muy distinto (± 0,7 a 0,9). El reflejo solo suma luz: su color es el de las fotos en que no lo hay → nombres de las que cambia"""
    R = []
    for w in esc["paredes"]:
        if not w.get("color_liso") or any(w.get(k) for k in ("papel", "alicatado", "piedra", "ladrillo")): continue
        V = [r for f in ((medidas,) if medidas else (con_el_rodapie, medir)) for r in (f(esc, cams, w),) if r and r["fotos"] >= 12 and r["dispersion"] > 0.5 and r.get("bajo")]
        if not V or max(np.mean(r["bajo"]) for r in V) > 75 or max(np.mean(r["color"]) for r in V) > 145: continue
        z = [int(round(v)) for v in np.mean([r["bajo"] for r in V], 0)]
        if np.mean(w["color_liso"]) < 1.3 * np.mean(z): continue
        t.log(f"{w['nombre']} {w['color_liso']}: oscura y con brillo, según la foto sale de {V[0]['bajo']} a más de {V[0]['color']} contra lo blanco: {z}"); w["color_liso"] = z; w["satinada"] = True; w["oscura_de_verdad"] = True; R.append(w["nombre"])
    return R


def claras(t, esc, cams, medidas=None):
    """(29 dic) una pared salía gris y la de al lado crema, y es la misma pintura con otra luz: contra su rodapié, las dos dan lo mismo. Se quedan con un color entre los dos (el rodapié, a la sombra, no sirve para decir cuál) → cuántas cambia"""
    W = [w for w in esc["paredes"] if w.get("color_liso") and not any(w.get(k) for k in ("papel", "alicatado", "piedra", "ladrillo"))]; la = lambda w: math.hypot(w["b"][0] - w["a"][0], w["b"][1] - w["a"][1])
    ro = (esc.get("rodapie") or {}).get("color")
    if ro and min(ro) < 200 or len({tuple(w["color_liso"]) for w in W}) < 2: return 0
    M = [(w, (medidas or con_el_rodapie)(esc, cams, w)) for w in W if np.mean(w["color_liso"]) > 140]; B = [(w, r) for w, r in M if r and r["fotos"] >= 5 and r["dispersion"] <= 0.20 and np.mean(r["color"]) > 170]
    if len(B) < 2: return 0
    C = np.array([w["color_liso"] for w, _ in B], float); Q = np.log(np.maximum(1e-3, lineal([r["color"] for _, r in B])))
    if np.ptp(Q, 0).max() > 0.16 or np.ptp(np.log(C.mean(1))) < 0.12: return 0      # contra el rodapié no dan lo mismo, o ya van iguales
    z = [int(v) for v in np.exp(np.average(np.log(C), axis=0, weights=[la(w) for w, _ in B]))]; J = {tuple(w["color_liso"]) for w, _ in B}; n = 0
    for w in W:
        if tuple(w["color_liso"]) in J: w["color_liso"] = list(z); n += 1
    t.log(f"misma pintura: {len(B)} paredes dan lo mismo contra su rodapié y salían de {len(J)} colores {sorted(J)}: {z}"); return n


def blanca_como_su_rodapie(t, esc, cams, medidas=None):
    """(29 dic) el rodapié está más a la sombra que la pared, así que solo no sirve para decir cómo de clara es; pero si la pared sale TAN clara o más que su rodapié blanco, gris no puede ser. Un dormitorio blanco salía gris (165), y con él la mesilla crema y las
    cómodas, que se miden contra la pared, gris oscuro → cuánto se ha subido (1, nada)"""
    ro = (esc.get("rodapie") or {}).get("color"); W = [w for w in esc["paredes"] if w.get("color_liso") and not any(w.get(k) for k in ("papel", "alicatado", "piedra", "ladrillo"))]
    if ro and (min(ro) < 180 or (max(ro) - min(ro)) / max(ro) > 0.08) or not W: return 1.0      # (el rodapié blanco, medido con la misma luz, sale de 195 a 215 según el día)
    gris = lambda c, lo: lo < float(np.mean(c)) < 208 and (max(c) - min(c)) / max(c) <= (0.16 if ro else 0.08)      # sin saber de qué color es el rodapié, solo una pared sin color: una gris lo lleva blanco; una beis lo puede llevar beis
    M = [(w, (medidas or con_el_rodapie)(esc, cams, w)) for w in W if gris(w["color_liso"], 135) or np.mean(w["color_liso"]) >= 208 or gris(w["color_liso"], 95)]; L = [w for w, _ in M if gris(w["color_liso"], 135)]; B = [(w, r) for w, r in M if r and r["fotos"] >= 4 and r["dispersion"] <= 0.30]
    largo = lambda w: math.hypot(w["b"][0] - w["a"][0], w["b"][1] - w["a"][1])
    if not L or sum(largo(w) for w in L) < 0.4 * sum(largo(w) for w in W) or not any(w is z for w, _ in B for z in L) or sum(r["fotos"] for _, r in B) < 10: return 1.0
    v = srgb(np.exp(np.average(np.log(np.maximum(1e-3, lineal([r["color"] for _, r in B]))), axis=0, weights=[r["fotos"] / (0.1 + r["dispersion"]) for _, r in B])))      # todas las paredes juntas: cada una sale de un gris según la luz que le da
    if np.mean(v) < 222: return 1.0
    L += [w for w, r in B if np.mean(w["color_liso"]) <= 135 and np.mean(r["color"]) > 205]; L = [w for w in L if not any(w is z and np.mean(r["color"]) < 200 for z, r in B)]
    if not L: return 1.0
    c = np.average([w["color_liso"] for w in L], axis=0, weights=[largo(w) for w in L]); me = float(np.mean(c)); z = np.clip(226.0 * c / me, 0, 236); k = float(min(1.5, 226.0 / me)); de = sorted({tuple(w["color_liso"]) for w in L})
    for w in L: w["color_liso"] = [int(x) for x in z]
    if ro and min(ro) < 228: esc["rodapie"]["color"] = [int(x) for x in np.clip(np.array(ro, float) * 234 / np.mean(ro), 0, 240)]
    t.log(f"paredes {de}: tan claras como su rodapié blanco ({[int(x) for x in v]} contra él, {sum(r['fotos'] for _, r in B)} fotos): son blancas, {[int(x) for x in z]}"); n = 0
    for o in esc["objetos"]:
        if o["tipo"] not in ("mueble_bajo", "armario", "estanteria", "mesita") or o.get("madera") is not False or o.get("_claro") or o.get("pintada_como") or np.mean(o.get("color_frente") or o["color"]) > 150: continue      # (los que ya se han visto claros en su foto, como están)
        for e in CAMPOS:
            if o.get(e): o[e] = [int(x) for x in np.clip(np.array(o[e], float) * k, 0, 240)]
        for p in o.get("paneles") or []:
            if p.get("color") and p["tipo"] != "hueco": p["color"] = [int(x) for x in np.clip(np.array(p["color"], float) * k, 0, 240)]
        n += 1
    if n: t.log(f"{n} muebles pintados, medidos contra esa pared: × {k:.2f}")
    return k


def medir_puntos(cams, A, R, lejos=3.0, tope=90):
    """lo mismo con un mueble: A, sus puntos; R, los trozos blancos de alrededor (blancos()) → dict(color, fotos, dispersion, blanco) o None"""
    cen = A.mean(0); R = [r for r in R if np.linalg.norm(np.median(r[0], 0) - cen) < lejos]
    if not R or len(A) < 80: return None
    A = A[np.random.default_rng(0).choice(len(A), min(500, len(A)), replace=False)].astype(float); V = []
    for c in cams[:: max(1, len(cams) // tope)]:
        r = _leer(c, A)
        if r is None or len(r[1]) < 40: c.libre(); continue
        l = r[0].mean(1); p = np.median(r[0][(l >= np.percentile(l, 35)) & (l <= np.percentile(l, 85))], 0)
        for Q, _, _ in R:
            q = _leer(c, Q, 0.045)
            if q is None or len(q[1]) < 8: continue
            l = q[0].sum(1); b = np.median(q[0][l >= np.percentile(l, 50)], 0)
            if max(b) > 252 or max(b) < 90 or (max(b) - min(b)) / max(b) > 0.48 or min(p) < 4: continue
            V.append((lineal(p) / np.maximum(1e-4, lineal(b)), b, c.nombre))
        c.libre()
    if len({v[2] for v in V}) < 3: return None
    Q = np.log(np.maximum(1e-3, np.array([v[0] for v in V]))); m = np.median(Q, 0); return dict(color=[int(round(x)) for x in srgb(np.minimum(np.exp(m) * BLANCO, 0.86))], fotos=len({v[2] for v in V}), dispersion=round(float(np.median(np.abs(Q - m).max(1))), 2), blanco=[int(x) for x in np.median([v[1] for v in V], 0)])


CAMPOS = ("color", "color_frente", "color_lados", "color_asiento", "color_brazos", "color_tapa", "color_tablero")


def muebles(t, esc, cams, X, IX):
    """(25 dic) sofás, camas y muebles que se ven junto a algo blanco en la misma foto: si todas dicen lo mismo, ese es su color. Un sofá gris claro salía marrón y una librería blanca, beis (la media de sus puntos, a la sombra y con los cojines).
    En 23 casas, con dispersión de 0,20 o menos salen seis muebles y en los seis queda más cerca de lo que se ve; con 0,26, un sofá gris oscuro salía beis → cuántos cambia"""
    if IX is None: return 0
    R = [r for w in esc["paredes"] for r in blancos(esc, w)]; n = 0
    if not R: return 0
    for o in esc["objetos"]:
        if o["tipo"] not in ("sofa", "sillon", "cama", "mueble_bajo", "armario", "estanteria") or str(o["id"]) not in IX.files or o.get("bajo_encimera") or o.get("pintada_como") or any(p.get("tipo") == "espejo" for p in o.get("paneles") or []): continue
        A = X[IX[str(o["id"])]].astype(float); c0 = o.get("color_frente") or o.get("color")
        if o["tipo"] == "cama":
            import camas
            if not o.get("cama") or not o["cama"].get("color_colcha") or (o.get("texturas") or {}).get("colcha"): continue
            q0, p, q, L, _ = camas.ejes(o); zc = o["cama"].get("alto_colchon", 0.5); A = A[(((A[:, :2] - q0) @ p) / L > -0.25) & (A[:, 2] > zc - 0.06)]; c0 = o["cama"]["color_colcha"]
        elif o["tipo"] in ("sofa", "sillon"): A = A[A[:, 2] > 0.20]
        if len(A) < 80 or not c0: continue
        r = medir_puntos(cams, A, R)
        if r is None or r["fotos"] < 3 or r["dispersion"] > 0.20 or max(r["blanco"]) < 150: continue
        a, b = np.maximum(3.0, np.array(c0, float)), np.array(r["color"], float); d = float(np.abs(np.log(b / a)).max())
        if d < 0.10: continue
        k = np.clip(b / a, 0.5, 2.0); D = o["cama"] if o["tipo"] == "cama" else o; n += 1
        for e in ("color_colcha",) if o["tipo"] == "cama" else CAMPOS:
            if D.get(e): D[e] = [int(v) for v in np.clip(np.array(D[e], float) * k, 0, 246)]
        for z in o.get("paneles") or []:
            if z.get("color") and z["tipo"] != "hueco": z["color"] = [int(v) for v in np.clip(np.array(z["color"], float) * k, 0, 246)]
        t.log(f"{o.get('nombre', o['tipo'])}: {[int(v) for v in c0]} → {[int(v) for v in np.clip(a * k, 0, 246)]}, comparado con lo blanco de al lado ({r['fotos']} fotos, ± {r['dispersion']}, blanco {r['blanco']})")
    return n
