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
        q, k = r; l = np.log(q); cr = float(np.abs(l - l.mean()).max()); cl = float(np.exp(l.mean())); pa = parece(cams, o, X) if cl > 0.75 else {}; cla, md = pa.get("claro", 0.0), pa.get("madera", 1.0); ok = cla > (0.80 if COC else 0.90) or md < 0.05 and cla > 0.5 and cl > 0.85 and cr < 0.10 or not COC and cl > 0.80 and cr < 0.075 and cla > max(0.5, 1.3 * md)      # (un roble claro junto a una pared crema sale igual: lo decide SigLIP)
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
