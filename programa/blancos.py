"""(24 dic) Muebles pintados de blanco o del color de la pared. A la sombra y con luz de bombilla un armario blanco sale beige en las fotos y se dibujaba de madera clara. La pared de al lado, en la MISMA foto,
dice qué luz hay: si el mueble sale del mismo tono que ella y casi igual de claro, es pintura clara y no madera."""
import math, numpy as np
import geometria as g
from comun import CFG


def _lado(o, X, paredes, H):
    """puntos de pared pelada cerca del mueble"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; u, v = np.abs(d @ [c, s]) - b["sx"] / 2, np.abs(d @ [-s, c]) - b["sy"] / 2; k = (np.maximum(u, v) > 0.10) & (np.maximum(u, v) < 1.3) & (X[:, 2] > 0.9) & (X[:, 2] < H - 0.35); m = np.zeros(len(X), bool)
    for w in paredes:
        a = np.array(w["a"], float); e = np.array(w["b"], float) - a; L = float(np.hypot(*e)); e = e / max(L, 1e-6); q = X[:, :2] - a; uu, ww = q @ e, np.abs(q @ [e[1], -e[0]]); z = k & (ww < 0.045) & (uu > 0.03) & (uu < L - 0.03)
        for h in (w.get("ventanas") or []) + (w.get("puertas") or []) + (w.get("cuadros") or []) + (w.get("vanos") or []) + (w.get("chimeneas") or []): z &= ~((uu > h["u0"] - 0.08) & (uu < h["u1"] + 0.08) & (X[:, 2] > h.get("z0", 0) - 0.08) & (X[:, 2] < h["z1"] + 0.08))
        m |= z
    return X[m]


def razon(cams, o, P, Q, fotos=60, n=220, semilla=0):
    """cuánto se aparta el mueble (P) de la pared de al lado (Q) en las mismas fotos → (razón por canal, nº de fotos) o None"""
    r = np.random.default_rng(semilla); P, Q = (Z[r.choice(len(Z), min(n, len(Z)), replace=False)].astype(np.float64) for Z in (P, Q)); cen = P.mean(0); R = []
    for c in sorted(cams, key=lambda c: float(np.linalg.norm(np.asarray(c.C) - cen)))[: 3 * fotos][::3]:
        a, ua, va, _ = g.visibles(c, P)
        if a.sum() < 15: c._prof = None; continue
        b, ub, vb, _ = g.visibles(c, Q); c._prof = None
        if b.sum() < 15: continue
        im = c.imagen(); A, B = g.muestrear(im, ua[a], va[a]), g.muestrear(im, ub[b], vb[b]); c.libre(); l = A.mean(1); A = np.median(A[(l >= np.percentile(l, 45)) & (l <= np.percentile(l, 92))], 0); l = B.mean(1); B = np.median(B[(l >= np.percentile(l, 25)) & (l <= np.percentile(l, 85))], 0)
        if B.min() < 30 or B.max() > 250: continue
        R.append(np.log(np.maximum(A, 5)) - np.log(B))
    return (np.exp(np.median(R, 0)), len(R)) if len(R) >= 3 else None


PINTURA = {"claro": ["a white painted cabinet", "a cream painted cupboard", "a white cabinet"], "madera": ["a light oak wooden cabinet", "a wooden cabinet with visible wood grain", "a brown wooden cabinet"], "oscuro": ["a dark grey cabinet", "a black cabinet"], "color": ["a blue painted cabinet", "a green painted cabinet"]}


CON_GRIS = {**PINTURA, "gris": ["a light grey painted cabinet", "a grey cabinet"]}


def parece(cams, o, X, clases=PINTURA):
    """SigLIP: ¿pintado de claro, de madera, oscuro o de color?"""
    import verificador, plantas
    F = [f[0] for f in verificador.recortes(cams, o, X, n=3)]
    return plantas._notas(verificador._siglip(), F, clases) if F else {}


def _rejilla(o0, eu, ev, an, al, n=18, m=0.04):
    u, v = np.linspace(m, an - m, max(3, int(n * math.sqrt(an / al)))), np.linspace(m, al - m, max(3, int(n * math.sqrt(al / an)))); U, V = np.meshgrid(u, v); return o0 + U.ravel()[:, None] * eu + V.ravel()[:, None] * ev


def del_frente(A, B):
    """qué parte de estos puntos es del mismo color que B, más claros o más oscuros"""
    r = np.log(np.maximum(np.asarray(A, float), 2) / np.maximum(np.asarray(B, float), 2)); l = r.mean(1); return float(((np.abs(r - l[:, None]).max(1) < 0.07) & (np.abs(l) < 0.55)).mean())


def tapa_contra_frente(cams, o, cajas=(), fotos=60):
    """(24 dic) la tapa y el frente de un mueble en las MISMAS fotos → (razón por canal, fotos, cuánto baila, qué parte de la tapa es del color del frente) o None. Una tapa blanca a la sombra o con cosas encima sale algo más oscura que su frente y baila mucho de una
    foto a otra (la cómoda: de 0,49 a 1,13); una negra sale siempre igual de oscura (la isla: de 0,26 a 0,31)"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); T = _rejilla(np.array([b["cx"] - c * b["sx"] / 2 + s * b["sy"] / 2, b["cy"] - s * b["sx"] / 2 - c * b["sy"] / 2, b["z1"] + 0.004]), np.array([c, s, 0.0]), np.array([-s, c, 0.0]), b["sx"], b["sy"]); q = g.cara(b, o.get("frente") or "y0"); F = _rejilla(q[0] + q[5] * 0.006, *q[1:5]); cen = T.mean(0); R, S = [], []
    for cm in sorted(cams, key=lambda k: float(np.linalg.norm(np.asarray(k.C) - cen)))[:3 * fotos][::3]:
        C = np.asarray(cm.C, float)
        if C[2] < b["z1"] + 0.12 or (C - F.mean(0)) @ q[5] < 0.15: continue
        k, ua, va, _ = g.visibles(cm, T, 0.02, 0.04); m, ub, vb, _ = (None,) * 4 if k.sum() < 40 else g.visibles(cm, F, 0.02, 0.04); cm._prof = None
        if m is None or m.sum() < 40: continue
        if len(cajas): k[np.where(k)[0][g.cortado(C, T[k], cajas)]] = False; m[np.where(m)[0][g.cortado(C, F[m], cajas)]] = False
        if k.sum() < 40 or m.sum() < 40: continue
        im = cm.imagen(); A, B = g.muestrear(im, ua[k], va[k]), np.median(g.muestrear(im, ub[m], vb[m]), 0); cm.libre()
        if B.max() < 250 and B.min() > 20: R.append(np.median(A, 0) / B); S.append(del_frente(A, B))
    if len(R) < 3: return None
    R = np.array(R); l = R.mean(1); return np.median(R, 0), len(R), float(np.percentile(l, 80) - np.percentile(l, 20)), float(np.median(S))


def tapa_oscura(t, cams, o, cajas=()):
    """¿la tapa de este mueble claro es negra de verdad? → la deja apuntada con su color (y así no se pinta con el resto)"""
    b = o["caja"]
    if not 0.3 < b["z1"] < 1.35 or b["z0"] > 0.45: return False
    r = tapa_contra_frente(cams, o, cajas)
    if r is None or r[0].mean() > 0.5 or r[2] > 0.25: return False
    c = np.array(o.get("color_frente") or o["color"], float) * r[0]; c = c.mean() + 0.4 * (c - c.mean()); o["color_tapa"] = [int(v) for v in c]; o["_tapa_oscura"] = True; t.log(f"{o.get('nombre')}: la tapa es oscura de verdad, × {r[0].mean():.2f} su frente en {r[1]} fotos → {o['color_tapa']}"); return True


def a_su_tono(t, c0):
    """¿la tapa lleva el mismo tono (más o menos claro) que el frente, tal como salen los dos en las fotos? Bajo la bombilla, un mueble blanco sale crema por todas partes, también por arriba"""
    r = np.log(np.maximum(np.array(t, float), 1) / np.maximum(np.array(c0, float), 1)); return float(np.abs(r - r.mean()).max()) < 0.085 and -1.0 < float(r.mean()) < 0.45


def _pintar(o, c):
    c = [int(v) for v in np.clip(c, 0, 244)]; c0 = list(o.get("color_frente") or o.get("color") or c)
    for e in ("color", "color_frente", "color_lados"):
        if o.get(e): o[e] = list(c)
    o["madera"] = False; o.pop("chapa", None); t = o.get("color_tapa")
    if t and not o.get("_tapa_oscura") and sum(t) > 0.35 * sum(c) and (max(t) - min(t) < 0.16 * max(t) or a_su_tono(t, c0)): o["color_tapa"] = list(c)      # (24 dic) una tapa gris encima de un mueble blanco es blanca: a la sombra y con cosas encima. Si es de madera o negra, se queda
    for p in o.get("paneles") or []:
        if p.get("color") and p["tipo"] != "hueco": p["color"] = list(c); p["madera"] = False


def madera_o_pintado(o, pa):
    """(29 dic) si es de madera o va pintado se decidía por el color, y en un rincón a media luz una mesilla crema salía de roble oscuro. En 88 muebles de 27 casas: los siete «de madera» a los que SigLIP no se la ve (menos de 0,05) van pintados,
    y los trece de color liso a los que se la ve (más de 0,55) son de madera → «madera», «pintado» o None si no cambia nada. o: el mueble, que se corrige"""
    md, P = pa.get("madera", 0.3), [p for p in o.get("paneles") or [] if p.get("tipo") != "hueco"] + [p for c in (o.get("cajones") or {}).get("cuerpos", []) for p in c.get("paneles", [])]; era = bool(o.get("madera")) or any(p.get("madera") for p in P)
    if md < 0.05 and era:
        o["madera"] = False; o["_pintado"] = True; o.pop("chapa", None)
        for p in P: p["madera"] = False
        return "pintado"
    c = o.get("color_frente") or o.get("color")
    if md > 0.55 and not era and c and c[0] >= c[1] >= c[2] and c[0] - c[2] > 0.15 * c[0]:
        o["madera"] = True
        for p in P:
            if p.get("color") and p["color"][0] >= p["color"][2]: p["madera"] = True
        return "madera"
    return None


def poner(t, esc, cams, X, IX, tipos=("armario", "mueble_bajo", "estanteria")):
    """marca los que van pintados de claro (o["_claro"]) y los deja de un blanco roto; rematar() les da el tono de la pared cuando ya se sabe"""
    H = float(esc["medidas"]["alto"]); n = 0
    if IX is None: return
    COC = bool(esc.get("encimeras"))                                          # en la cocina los suyos van a juego entre ellos (cocina_a_juego); aquí, solo los demás, y si se ve muy claro
    for o in esc["objetos"]:
        c0 = o.get("color_frente") or o.get("color")
        if o["tipo"] not in tipos or o.get("bajo_encimera") or COC and (o.get("isla") or o["caja"]["z0"] > 0.9) or not c0 or sum(c0) < 3 * 95 or str(o["id"]) not in IX.files or any(p.get("tipo") == "espejo" for p in o.get("paneles") or []): continue
        P = X[IX[str(o["id"])]]; Q = _lado(o, X, esc["paredes"], H)
        if len(P) < 80 or len(Q) < 80: continue
        r = razon(cams, o, P, Q)
        if r is None: continue
        q, k = r; l = np.log(q); cr = float(np.abs(l - l.mean()).max()); cl = float(np.exp(l.mean())); pa = parece(cams, o, X) if cl > 0.75 or not COC and CFG.get("madera_o_pintado", True) else {}; cla, md = pa.get("claro", 0.0), pa.get("madera", 1.0); ok = cla > (0.80 if COC else 0.90) or md < 0.05 and cla > 0.5 and cl > 0.85 and cr < 0.10 or not COC and cl > 0.80 and cr < 0.075 and cla > max(0.5, 1.3 * md)      # (un roble claro junto a una pared crema sale igual: lo decide SigLIP)
        if ok and cl <= 0.75: ok = parece(cams, o, X, CON_GRIS).get("claro", 0.0) > 0.6      # (29 dic) tan a la sombra, que no sea gris
        cl0 = cla if md < 0.05 else 0.0                                       # (29 dic) lo claro que parece, antes de preguntar si es gris
        if not ok and not COC and 0.60 < cl < 1.2 and cr < 0.05:                # (25 dic) la mesilla blanca del rincón, más abajo que la pared y a la sombra de la cama, sale una cuarta parte más oscura, pero sin color: se pregunta si es blanca o gris
            pa = parece(cams, o, X, CON_GRIS); cla, md = pa.get("claro", 0.0), pa.get("madera", 1.0); ok = cla > 0.62 and md < 0.06 and cla > 2.5 * pa.get("gris", 1.0)
        t.log(f"{o.get('nombre')}: junto a la pared sale × {[round(float(v), 2) for v in q]} ({k} fotos)" + (f", claro {pa['claro']:.2f}, madera {pa['madera']:.2f}" if pa else "") + (": pintado de claro, no es madera" if ok else ""))
        if pa and not COC and CFG.get("madera_o_pintado", True):
            v_ = madera_o_pintado(o, pa)
            if v_: t.log(f"{o.get('nombre')}: " + ("es de madera, se le ve la veta" if v_ == "madera" else f"va pintado, no es de madera (madera {md:.2f})"))
        if not ok and not COC and CFG.get("madera_o_pintado", True) and cl0 > 0.70 and max(c0) < 190:      # pintado de claro pero no blanco (gris perla, verde agua): en su rincón medía gris oscuro
            m = np.array(c0, float); z = (0.45 * m + 0.55 * m.mean()) * 178 / m.mean(); _pintar(o, z); o["_pintado"] = True; t.log(f"  pintado de claro ({cl0:.2f}), sin ser blanco: {[int(v) for v in c0]} → {o['color']}"); continue
        if not ok: continue
        n += 1
        try: tapa_oscura(t, cams, o, [q_["caja"] for q_ in esc["objetos"] if q_ is not o and q_["tipo"] not in ("alfombra", "cuadro", "lampara_techo")])
        except Exception as e_: t.log(f"tapa y frente: {e_}")
        ta = o.get("color_tapa")
        if ta and not o.get("_tapa_oscura") and max(ta) - min(ta) >= 0.16 * max(ta):      # (25 dic) la tapa salía de roble: era el tiesto naranja de encima. En las fotos donde se ven las dos, la tapa contra su frente dice si tiene color
            try: rt = tapa_contra_frente(cams, o, [q_["caja"] for q_ in esc["objetos"] if q_ is not o and q_["tipo"] not in ("alfombra", "cuadro", "lampara_techo")])
            except Exception: rt = None
            if rt is not None and (rt[0].min() > 0.86 * rt[0].max() and rt[0].mean() > 0.6 or CFG.get("tapa_con_pano", True) and rt[3] > 0.18): o["color_tapa"] = list(o.get("color_frente") or c0); t.log(f"  la tapa, como el frente (× {rt[0].round(2).tolist()} en {rt[1]} fotos; {100 * rt[3]:.0f} % de ella es de su color, lo demás es lo que tiene encima)")
            elif rt is not None: t.log(f"  la tapa, de otro color que el frente (× {rt[0].round(2).tolist()} en {rt[1]} fotos; {100 * rt[3]:.0f} % es del color del frente)")
        if cl < 1.15: o["_claro"] = [float(np.clip(cl, 0.92, 1.06) * v) for v in np.exp(0.6 * (l - l.mean()))]; _pintar(o, np.array([228, 226, 220.0]) * o["_claro"])      # como la pared, un poco más clara o más oscura
        else: m = np.array(c0, float); c = m.mean() + 0.3 * (m - m.mean()); _pintar(o, c * max(1.0, 214 / c.mean()))      # junto a una pared oscura: blanco roto
    return n


REPASO = {"pintado": ["a white painted cabinet", "a white wardrobe", "white drawers", "a glossy white cupboard"], "madera": ["a wooden cabinet with visible wood grain", "a pine chest of drawers", "an oak wardrobe", "a dark wood cupboard"], "gris": ["a grey or coloured painted cabinet"]}


def repaso(t, esc, tipos=("armario", "mueble_bajo", "estanteria"), cams=None, X=None, notas=None):
    """(1 ene) los blancos que siguen saliendo de madera: poner() los compara con la pared de al lado, y sin pared al lado (una cómoda bajo la ventana, los de la cocina) ni los mira. En 478 muebles de todas las casas, 191 iban de madera y 21 eran blancos o crema (41098157, 47333838, 48018188…); con más de 0,80, ninguno de madera → cuántos"""
    from etapa_detalle import es_de_madera
    from mesas import blanquear
    if notas is None:
        import verificador, plantas
        def notas(o): F = [f[0].convert("RGB") for f in verificador.recortes(cams, o, X, n=3)]; return plantas._notas(verificador._siglip(), F, REPASO) if F else None
    n = 0
    for o in esc["objetos"]:
        c = o.get("color_frente") or o.get("color")
        if o["tipo"] not in tipos or not c or o.get("_claro") or not (o.get("madera") or es_de_madera(c)) or sum(c) < 3 * 75: continue
        q = notas(o)
        if not q or q["pintado"] < 0.80: continue
        _pintar(o, blanquear(c)); o["_pintado"] = True; n += 1; t.log(f"{o.get('nombre')}: en las fotos va pintado de blanco ({q['pintado']:.2f}; madera {q['madera']:.2f}), aunque con esta luz parecía de madera: {[int(v) for v in c]} → {o.get('color_frente') or o['color']}")
    return n


def encimera_sin_reflejos(t, esc, cams, X, N, fotos=90):
    """(24 dic) una encimera oscura refleja la ventana y el techo: en casi todas las fotos sale gris clara, y así se dibujaba. Los reflejos solo suman luz: comparada con la pared de al lado en la misma foto, manda el tramo
    donde menos brilla (el de debajo de la ventana es un espejo) → el color nuevo, o None si no hace falta o no hay fotos bastantes"""
    E = esc.get("encimeras") or []; W = {w["nombre"]: w for w in esc["paredes"]}; H = float(esc["medidas"]["alto"]); R = []; P_ = []
    if not E or E[0].get("material") and (E[0].get("que") or "liso") != "liso": return None
    r = np.random.default_rng(0)
    for q in E:
        w = W.get(q["pared"])
        if not w: continue
        a = np.array(w["a"], float); e = np.array(w["b"], float) - a; e = e / max(1e-6, float(np.hypot(*e))); n = np.array([e[1], -e[0]]); d = X[:, :2] - a; u, s = d @ e, d @ n; s = -s if np.median(s) < 0 else s; P = X[(u > q["u0"] + 0.05) & (u < q["u1"] - 0.05) & (s > 0.08) & (s < q["prof"] - 0.05) & (np.abs(X[:, 2] - q["z"]) < 0.025) & (np.abs(N[:, 2]) > 0.9)]
        c = a + e * (q["u0"] + q["u1"]) / 2; Q = _lado(dict(caja=dict(cx=float(c[0]), cy=float(c[1]), sx=q["u1"] - q["u0"], sy=2 * q["prof"], yaw=math.atan2(e[1], e[0]))), X, esc["paredes"], H)
        if len(P) < 60 or len(Q) < 80: continue
        P, Q = (Z[r.choice(len(Z), min(260, len(Z)), replace=False)].astype(float) for Z in (P, Q)); cen = P.mean(0); K = []
        for cm in sorted(cams, key=lambda cm: float(np.linalg.norm(np.asarray(cm.C) - cen)))[: 4 * fotos][::2]:
            ok, u1, v1, _ = g.visibles(cm, P)
            if ok.sum() < 10: cm._prof = None; continue
            o2, u2, v2, _ = g.visibles(cm, Q); cm._prof = None
            if o2.sum() < 10: continue
            im = cm.imagen(); A, B = g.muestrear(im, u1[ok], v1[ok]), g.muestrear(im, u2[o2], v2[o2]); cm.libre(); l = B.mean(1); B = np.median(B[(l >= np.percentile(l, 25)) & (l <= np.percentile(l, 85))], 0)
            if B.min() < 30 or B.max() > 250: continue
            q_ = np.median(A, 0) / B
            if q_.mean() < 1.1: K.append(q_)
        if len(K) >= 5: R.append(np.percentile(np.array(K), 40, axis=0))
        P_.append(w.get("color_liso"))
    if not R or not any(P_): return None
    k = min(R, key=lambda x: float(x.mean())); pared = np.median(np.array([p for p in P_ if p], float), 0); c = np.maximum(k * pared, 30); c0 = np.array(E[0]["color"][:3], float)
    if c.mean() > 0.78 * c0.mean(): return None
    m = c.mean(); c = m + 0.4 * (c - m); return [int(v) for v in c]


def rematar(t, esc):
    W = [w["color_liso"] for w in esc["paredes"] if w.get("color_liso")]; w = np.median(np.array(W, float), 0) if W else None
    for o in esc["objetos"]:
        k = o.pop("_claro", None)
        if k and w is not None and w.min() > 150: _pintar(o, w * k); t.log(f"{o.get('nombre')}: pintado de {o['color']}")
        o.pop("_tapa_oscura", None)


def rodapie_y_pared(esc, cams, X, alto=None, fotos=40):
    """(24 dic) cuánto más claro es el rodapié que la pared de encima, en las mismas fotos y en los mismos metros de pared → [dict(pared, claro, tinte, largo, fotos)]. La pared enderezada apenas enseña el rodapié
    (casi siempre lo tapa algo); en las fotos sueltas se ve por muchos sitios"""
    h = float(alto or (esc.get("rodapie") or {}).get("alto") or 0.1); out = []
    for w in esc["paredes"]:
        a = np.array(w["a"], float); e = np.array(w["b"], float) - a; L = float(np.hypot(*e)); e = e / max(L, 1e-6)
        if L < 0.5: continue
        q = X[:, :2] - a; u, d = q @ e, np.abs(q @ [e[1], -e[0]]); z = X[:, 2]; m = (d < 0.05) & (u > 0.04) & (u < L - 0.04)
        for v in (w.get("puertas") or []) + (w.get("vanos") or []) + (w.get("chimeneas") or []): m &= ~((u > v["u0"] - 0.1) & (u < v["u1"] + 0.1))
        p, r = m & (z > 0.025) & (z < min(0.085, 0.8 * h)), m & (z > h + 0.07) & (z < h + 0.36); k = np.floor(u / 0.25).astype(int); T = [i for i in range(int(L / 0.25) + 1) if (p & (k == i)).sum() >= 6 and (r & (k == i)).sum() >= 12]
        if len(T) < 2: continue
        s = np.isin(k, T); R = razon(cams, None, X[p & s], X[r & s], fotos=fotos)
        if R: out.append(dict(pared=w["nombre"], claro=round(float(R[0].mean()), 2), tinte=round(float(R[0][0] / max(1e-3, R[0][2])), 2), largo=round(0.25 * len(T), 2), fotos=R[1]))
    return out


def perfil_de_abajo(esc, cams, X=None, fotos=60, tope=0.5, paso=0.07):
    """(24 dic) cómo cambia la claridad de la pared desde el suelo hacia arriba, centímetro a centímetro, en las fotos sueltas y comparando cada trozo con la pared de 30-48 cm de su misma foto → (perfil, en cuántos trozos).
    Se mira en una rejilla sobre la propia pared, no en los puntos de la nube: en una pared lisa apenas hay puntos y en casas enteras no salía nada (y se quedaba un rodapié de 37 cm)"""
    from PIL import Image
    import os, warnings
    n = int(tope / 0.01); zs = (np.arange(n) + 0.5) * 0.01; P, U, Z = [], [], []
    for i, w in enumerate(esc["paredes"]):
        a = np.array(w["a"], float); e = np.array(w["b"], float) - a; L = float(np.hypot(*e)); e = e / max(L, 1e-6)
        for u in np.arange(0.06, L - 0.05, paso):
            if any(h["u0"] - 0.1 < u < h["u1"] + 0.1 and h.get("z0", 0) < tope for k in ("puertas", "vanos", "chimeneas", "ventanas") for h in (w.get(k) or [])): continue
            p = a + e * u; P.append(np.c_[np.full(n, p[0]), np.full(n, p[1]), zs]); U += [i * 1000 + int(u / 0.2)] * n; Z += list(range(n))
    if not P: return None, 0
    P, U, Z = np.concatenate(P), np.array(U), np.array(Z); A = []
    for c in cams[::max(1, len(cams) // fotos)]:
        ok, u, v, _ = g.visibles(c, P, 0.02, 0.05)
        if ok.sum() < 200: c.libre(); continue
        im = np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("L"), float); k = im[np.clip(v[ok].round().astype(int), 0, c.h - 1), np.clip(u[ok].round().astype(int), 0, c.w - 1)]; Uo, Zo = U[ok], Z[ok]; c.libre()
        for q in np.unique(Uo):
            j = Uo == q; ar = j & (Zo >= 30) & (Zo < 48)
            if ar.sum() < 15 or (j & (Zo < 25)).sum() < 20 or k[ar].std() > 14: continue      # (con algo delante de la pared, ese trozo no vale)
            r = max(8.0, float(np.median(k[ar]))); f = np.full(n, np.nan)
            for z in range(n):
                h = j & (Zo == z)
                if h.any(): f[z] = np.median(k[h]) / r
            A.append(f)
    if not A: return None, 0
    with warnings.catch_warnings(): warnings.simplefilter("ignore"); return np.nanmedian(np.array(A), 0), len(A)


def escalon(p, minimo=0.05, hasta=38):
    """dónde está el borde de arriba del rodapié en ese perfil → (altura en metros, cuánto más claro es que la pared) o None"""
    S = []
    for h in range(5, hasta):
        a, b = p[max(0, h - 6):h], p[h + 1:h + 7]
        if np.isfinite(a).sum() < 3 or np.isfinite(b).sum() < 3: continue
        S.append((float(np.nanmean(a) - np.nanmean(b)), h))
    if not S: return None
    d, h = max(S); o, ho = min(S)
    if -o > 0.18 and -o > 2.5 * max(d, 0) and ho >= 6: d, h = o, ho             # más oscuro que la pared: de madera o negro, y muy claro que lo es
    if abs(d) < minimo: return None
    q = [k for s, k in S if s * np.sign(d) > 0.9 * abs(d) and abs(k - h) <= 3]; return (float(np.mean(q)) + 0.5) * 0.01, d


def es_salto(s, minimo=0.07, veces=3.0):
    """¿son dos colores de verdad? El cambio tiene que ser claro, hacia el mismo lado en casi todos los trozos y bastante mayor que lo que ya cambia la pared por la luz donde no hay nada"""
    d = max(abs(math.log(max(v, 1e-3))) for v in (s["claro"], *s["color"])); return bool(d > minimo and d > veces * s["fondo"] and s["parejo"] >= 0.8)


def salto_en(esc, cams, z, fotos=70, ancho=0.20, lejos=0.16, tapan=()):
    """(24 dic) ¿cambia de verdad el color de la pared a la altura z? En cada foto suelta se compara lo que hay justo encima con lo que hay justo debajo, trozo a trozo; y, para saber cuánto cambia la pared por la luz,
    lo mismo un palmo más arriba y un palmo más abajo. Antes se miraba la pared enderezada, que está cosida con muchas fotos: la costura entre dos fotos con distinta luz parecía una pared pintada de dos colores
    → dict(claro: razón encima/debajo, color: por canales, parejo: en cuántos trozos cambia hacia el mismo lado, fondo: lo que cambia donde no hay nada, n: trozos) o None"""
    G, de = [], []; dz = np.arange(0.035, lejos, 0.025); f3 = np.array([-0.22, 0.0, 0.22])
    for i, w in enumerate(esc["paredes"]):
        a = np.array(w["a"], float); e = np.array(w["b"], float) - a; L = float(np.hypot(*e)); e = e / max(L, 1e-6)
        for u in np.arange(0.12, L - 0.1, ancho):
            if any(h["u0"] - 0.12 < u < h["u1"] + 0.12 and h["z1"] > z - 0.45 and h.get("z0", 0) < z + 0.45 for k in ("ventanas", "puertas", "vanos", "cuadros", "chimeneas", "espejos") for h in (w.get(k) or [])): continue
            p = a + e * u
            for j, d in enumerate(f3):
                for s in (1, -1): G += [(p[0], p[1], z + d + s * q) for q in dz]; de += [(i * 1000 + int(u / ancho), j, s)] * len(dz)
    if not G: return None
    G, de = np.array(G, float), np.array(de); k0 = de[:, 0] * 10 + de[:, 1]; R = {0: [], 1: [], 2: []}
    for c in cams[::max(1, len(cams) // fotos)]:
        ok, u, v, _ = g.visibles(c, G, 0.02, 0.05); c._prof = None
        if ok.sum() < 40: continue
        C = g.muestrear(c.imagen(), u, v).astype(float); c.libre()
        for k in np.unique(k0[ok]):
            m = ok & (k0 == k); A, B = C[m & (de[:, 2] == 1)], C[m & (de[:, 2] == -1)]
            if len(A) < 4 or len(B) < 4 or max(A.mean(1).std(), B.mean(1).std()) > 9: continue      # un trozo con algo delante no sirve
            a_, b_ = np.median(A, 0), np.median(B, 0)
            if min(a_.min(), b_.min()) < 25 or max(a_.max(), b_.max()) > 249: continue
            R[int(k % 10)].append((k // 10, *(np.log(a_) - np.log(b_))))
    if len(R[1]) < 12: return None
    T = np.array(R[1]); q = np.array([np.median(T[T[:, 0] == k, 1:], 0) for k in np.unique(T[:, 0])]); m = np.median(q, 0); l = q.mean(1); F = np.concatenate([np.array(R[j])[:, 1:].mean(1) for j in (0, 2) if R[j]]) if R[0] or R[2] else np.zeros(1)
    return dict(claro=round(float(np.exp(m.mean())), 3), color=[round(float(np.exp(v)), 3) for v in m], parejo=round(float(np.mean(np.sign(l) == np.sign(np.median(l)))), 2), fuerte=round(float(np.mean(np.abs(q).max(1) > 0.06)), 2), fondo=round(float(np.median(np.abs(F))), 3), trozos=len(q), n=len(T))


def color_en_fotos(esc, cams, w, paso=0.08, fotos=70, delante=0.05):
    """(24 dic) el color de una pared que en la foto enderezada no enseña ni un trozo limpio (una ventana grande, un armario delante…): se mira punto a punto en las fotos sueltas, donde de verdad asoma.
    Antes se le ponía el color de las demás, y una pared morada salía blanca → (color, metros cuadrados vistos) o None"""
    from PIL import Image
    H = float(esc["medidas"]["alto"]); a = np.array(w["a"], float); e = np.array(w["b"], float) - a; L = float(np.hypot(*e)); e = e / max(L, 1e-6); G = []
    for u in np.arange(0.08, L - 0.05, paso):
        for z in np.arange(0.35, H - 0.12, paso):
            if any(h["u0"] - 0.10 < u < h["u1"] + 0.10 and h.get("z0", 0) - 0.10 < z < h["z1"] + 0.10 for k in ("ventanas", "puertas", "vanos", "cuadros", "chimeneas", "espejos") for h in (w.get(k) or [])): continue
            G.append((*(a + e * u), z))
    if len(G) < 10: return None
    G = np.array(G); C = [[] for _ in G]
    for c in cams[::max(1, len(cams) // fotos)]:
        ok, u, v, _ = g.visibles(c, G, 0.02, delante); c._prof = None
        if ok.sum() < 6: continue
        im = np.asarray(Image.fromarray(c.imagen()).reduce(4), np.float32); c.libre(); ga = np.array(getattr(c, "gan", np.ones(3)), float); I = np.where(ok)[0]; x, y = (u[ok] / 4).astype(int), (v[ok] / 4).astype(int); h, n = im.shape[:2]; m = (x > 1) & (y > 1) & (x < n - 2) & (y < h - 2)
        for i, xx, yy in zip(I[m], x[m], y[m]):
            q = im[yy - 2:yy + 3, xx - 2:xx + 3].reshape(-1, 3)
            if q.mean(1).std() < 5 and 18 < q.mean() < 246: C[i].append(np.median(q, 0) * ga)
    P = np.array([np.median(q, 0) for q in C if len(q) >= 2])
    if len(P) < 25: return color_en_fotos(esc, cams, w, paso, fotos, 0.24) if delante < 0.1 else None      # el antepecho de una ventana sale un palmo hacia dentro
    l = np.log(np.maximum(P, 6)); cr = l - l.mean(1, keepdims=True); n = [((np.abs(cr - c).max(1) < 0.09) & (np.abs(l.mean(1) - b) < 0.4)).sum() for c, b in zip(cr, l.mean(1))]; k = int(np.argmax(n)); m = (np.abs(cr - cr[k]).max(1) < 0.09) & (np.abs(l.mean(1) - l[k].mean()) < 0.4)      # el tono que más se repite
    if m.sum() < 20 or m.mean() < 0.22: return None
    Q = P[m]; b = Q.mean(1); return [int(v) for v in np.clip(np.median(Q[b >= np.percentile(b, 35)], 0), 0, 250)], round(float(m.sum() * paso * paso), 2)
