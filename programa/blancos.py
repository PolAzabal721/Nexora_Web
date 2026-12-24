"""(24 dic) Muebles pintados de blanco o del color de la pared. A la sombra y con luz de bombilla un armario blanco sale beige en las fotos y se dibujaba de madera clara. La pared de al lado, en la MISMA foto,
dice qué luz hay: si el mueble sale del mismo tono que ella y casi igual de claro, es pintura clara y no madera."""
import math, numpy as np
import geometria as g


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


def parece(cams, o, X):
    """SigLIP: ¿pintado de claro, de madera, oscuro o de color?"""
    import verificador, plantas
    F = [f[0] for f in verificador.recortes(cams, o, X, n=3)]
    return plantas._notas(verificador._siglip(), F, PINTURA) if F else {}


def _pintar(o, c):
    c = [int(v) for v in np.clip(c, 0, 244)]
    for e in ("color", "color_frente", "color_lados"):
        if o.get(e): o[e] = list(c)
    o["madera"] = False; o.pop("chapa", None)
    for p in o.get("paneles") or []:
        if p.get("color") and p["tipo"] != "hueco": p["color"] = list(c); p["madera"] = False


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
        q, k = r; l = np.log(q); cr = float(np.abs(l - l.mean()).max()); cl = float(np.exp(l.mean())); pa = parece(cams, o, X) if cl > 0.75 else {}; cla, md = pa.get("claro", 0.0), pa.get("madera", 1.0); ok = cla > (0.80 if COC else 0.90) or not COC and cl > 0.80 and cr < 0.075 and cla > max(0.5, 1.3 * md)      # (un roble claro junto a una pared crema sale igual: lo decide SigLIP)
        t.log(f"{o.get('nombre')}: junto a la pared sale × {[round(float(v), 2) for v in q]} ({k} fotos)" + (f", claro {pa['claro']:.2f}, madera {pa['madera']:.2f}" if pa else "") + (": pintado de claro, no es madera" if ok else ""))
        if not ok: continue
        n += 1
        if cl < 1.15: o["_claro"] = [float(np.clip(cl, 0.92, 1.06) * v) for v in np.exp(0.6 * (l - l.mean()))]; _pintar(o, np.array([228, 226, 220.0]) * o["_claro"])      # como la pared, un poco más clara o más oscura
        else: m = np.array(c0, float); c = m.mean() + 0.3 * (m - m.mean()); _pintar(o, c * max(1.0, 214 / c.mean()))      # junto a una pared oscura: blanco roto
    return n


def rematar(t, esc):
    W = [w["color_liso"] for w in esc["paredes"] if w.get("color_liso")]; w = np.median(np.array(W, float), 0) if W else None
    for o in esc["objetos"]:
        k = o.pop("_claro", None)
        if k and w is not None and w.min() > 150: _pintar(o, w * k); t.log(f"{o.get('nombre')}: pintado de {o['color']}")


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


def perfil_de_abajo(esc, cams, X, fotos=50, tope=0.5):
    """(24 dic) cómo cambia la claridad de la pared desde el suelo hacia arriba, centímetro a centímetro, en las fotos sueltas y comparando cada trozo con la pared de 30-48 cm de su misma foto → (perfil, en cuántos trozos)"""
    from PIL import Image
    import os
    P, U = [], []
    for i, w in enumerate(esc["paredes"]):
        a = np.array(w["a"], float); e = np.array(w["b"], float) - a; L = float(np.hypot(*e)); e = e / max(L, 1e-6)
        if L < 0.5: continue
        q = X[:, :2] - a; u, d = q @ e, np.abs(q @ [e[1], -e[0]]); m = (d < 0.06) & (u > 0.04) & (u < L - 0.04) & (X[:, 2] > -0.02) & (X[:, 2] < tope)
        for v in (w.get("puertas") or []) + (w.get("vanos") or []) + (w.get("chimeneas") or []): m &= ~((u > v["u0"] - 0.1) & (u < v["u1"] + 0.1))
        P.append(X[m]); U.append((i * 1000 + np.floor(u[m] / 0.2)).astype(int))
    if not P or sum(map(len, P)) < 200: return None, 0
    P, U = np.concatenate(P).astype(float), np.concatenate(U); Z = np.floor(P[:, 2] / 0.01).astype(int); n = int(tope / 0.01); A = []
    for c in cams[::max(1, len(cams) // fotos)]:
        ok, u, v, _ = g.visibles(c, P)
        if ok.sum() < 200: c.libre(); continue
        im = np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("L"), float); k = im[np.clip(v[ok].round().astype(int), 0, c.h - 1), np.clip(u[ok].round().astype(int), 0, c.w - 1)]; Uo, Zo = U[ok], Z[ok]; c.libre()
        for q in np.unique(Uo):
            j = Uo == q; ar = j & (Zo >= 30) & (Zo < 48)
            if ar.sum() < 15 or (j & (Zo < 25)).sum() < 15: continue
            r = max(8.0, float(np.median(k[ar]))); f = np.full(n, np.nan)
            for z in range(n):
                h = j & (Zo == z)
                if h.sum() >= 2: f[z] = np.median(k[h]) / r
            A.append(f)
    if not A: return None, 0
    import warnings
    with warnings.catch_warnings(): warnings.simplefilter("ignore"); return np.nanmedian(np.array(A), 0), len(A)


def escalon(p, minimo=0.05):
    """dónde está el borde de arriba del rodapié en ese perfil → (altura en metros, cuánto más claro es que la pared) o None"""
    S = []
    for h in range(5, 38):
        a, b = p[max(0, h - 6):h], p[h + 1:h + 7]
        if np.isfinite(a).sum() < 3 or np.isfinite(b).sum() < 3: continue
        S.append((float(np.nanmean(a) - np.nanmean(b)), h))
    if not S: return None
    d, h = max(S); o, ho = min(S)
    if -o > 0.18 and -o > 2.5 * max(d, 0) and ho >= 6: d, h = o, ho             # más oscuro que la pared: de madera o negro, y muy claro que lo es
    if abs(d) < minimo: return None
    q = [k for s, k in S if s * np.sign(d) > 0.9 * abs(d) and abs(k - h) <= 3]; return (float(np.mean(q)) + 0.5) * 0.01, d
