"""(25 dic) El color del suelo, comparado con el rodapié blanco que tiene pegado, en la misma foto. Se cogía de las fotos y se subía todo con el blanco de la casa: una moqueta beis salía naranja, una roja, rosa pálido, y una tarima clara de roble, marrón.
En 17 casas con rodapié blanco, a la vista, acierta más que lo que había en once, igual en cinco y peor en una (vista en cuatro fotos: ahora se piden doce)."""
import numpy as np
import pared_blanco as pb


def medir(esc, cams, tope=110, claro=140):
    """→ dict(color, fotos, tramos, dispersion, blanco) o None. Se compara por tramos de 40 cm de pared: el rodapié con el suelo que tiene delante, de 10 a 31 cm. Con el blanco casi a oscuras no vale: la cámara oscurece las sombras de más"""
    ro = esc.get("rodapie") or {}; al = float(ro.get("alto") or 0.08); B, F, D = [], [], {}
    for i, w in enumerate(esc["paredes"]):
        a, e, n, L = pb._marco(w); D[i] = np.full(3, pb.BLANCO)
        if not ro.get("color"):                                               # sin rodapié a la vista: con la propia pared, si es blanca
            if min(w.get("color_liso") or [0]) < 200: continue
            D[i] = pb.lineal(w["color_liso"])
        for u in np.arange(0.06, L - 0.05, 0.05):
            if any(q["u0"] - 0.06 < u < q["u1"] + 0.06 and float(q.get("z0", 0)) < 0.2 for k in ("puertas", "vanos", "ventanas", "chimeneas") for q in w.get(k) or []): continue
            for z in np.linspace(0.02, max(0.03, al - 0.015), 4): B.append((*(a + e * u + n * 0.013), z, i, u))
            for d in (0.10, 0.17, 0.24, 0.31): F.append((*(a + e * u + n * d), 0.0, i, u))
    if len(B) < 40: return None
    B, F = np.array(B), np.array(F); V = []
    for c in cams[:: max(1, len(cams) // tope)]:
        b = pb._leer(c, B[:, :3], 0.03); f = pb._leer(c, F[:, :3], 0.04) if b is not None else None; c.libre()
        if f is None: continue
        kb, kf = B[b[1], 3] * 1000 + np.floor(B[b[1], 4] / 0.4), F[f[1], 3] * 1000 + np.floor(F[f[1], 4] / 0.4)
        for k in np.intersect1d(kb, kf):
            x, y = b[0][kb == k], f[0][kf == k]
            if len(x) < 8 or len(y) < 10: continue
            l = x.sum(1); x = np.median(x[l >= np.percentile(l, 50)], 0); y = np.median(y, 0)
            if max(x) > 250 or max(x) < claro or (max(x) - min(x)) / max(x) > 0.45 or min(y) < 4: continue
            V.append((pb.lineal(y) / np.maximum(1e-4, pb.lineal(x)) * D[int(k // 1000)], x, c.nombre, k))
    if len({v[2] for v in V}) < 4: return None
    Q = np.log(np.maximum(1e-3, np.array([v[0] for v in V]))); K = {}
    for q, v in zip(Q, V): K.setdefault(v[3], []).append(q)
    T = np.array([np.median(q, 0) for q in K.values()]); m = np.median(T, 0)      # cada tramo cuenta una vez: uno visto en cuarenta fotos no manda sobre los demás
    return dict(color=[int(round(x)) for x in pb.srgb(np.minimum(np.exp(m), 0.86))], fotos=len({v[2] for v in V}), tramos=len(K), dispersion=round(float(np.median(np.abs(T - m).max(1))), 2), blanco=[int(x) for x in np.median([v[1] for v in V], 0)])


def aplicar(t, esc, cams, cuanto=0.65):
    """→ el color nuevo, o None si no se toca"""
    from etapa_detalle import es_de_madera, pintar_suelo
    S = esc.get("suelo") or {}; ro = (esc.get("rodapie") or {}).get("color")
    if not S.get("color") or S.get("zonas") or (S.get("pieza") or {}).get("img") or ro and (min(ro) < 185 or es_de_madera(ro)): return None      # con dibujo sacado de la foto, o sin blanco con que comparar
    r = medir(esc, cams)
    if r is None or r["fotos"] < 12 or r["tramos"] < 5 or r["dispersion"] > 0.75: return None
    a, b = (np.log(np.maximum(1e-3, pb.lineal(x))) for x in (S["color"], r["color"])); n = [int(round(v)) for v in pb.srgb(np.exp(a + cuanto * (b - a)))]; k = np.array(n, float) / np.maximum(3, np.array(S["color"], float))
    if float(np.abs(np.log(k)).max()) < 0.05: return None
    t.log(f"suelo {[int(v) for v in S['color']]} → {n}, comparado con el rodapié blanco: {r['color']} ({r['fotos']} fotos, {r['tramos']} tramos, ± {r['dispersion']}, blanco {r['blanco']})"); S["color"] = n
    if S.get("baldosa"): S["baldosa"]["junta"] = [int(v) for v in np.clip(np.array(S["baldosa"]["junta"], float) * k, 0, 248)]; pintar_suelo(t, S)
    return n
