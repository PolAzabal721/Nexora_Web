"""(25 dic) El color del suelo, comparado con el rodapié blanco que tiene pegado, en la misma foto. Se cogía de las fotos y se subía todo con el blanco de la casa: una moqueta beis salía naranja, una roja, rosa pálido, y una tarima clara de roble, marrón.
En 17 casas con rodapié blanco, a la vista, acierta más que lo que había en once, igual en cinco y peor en una (vista en cuatro fotos: ahora se piden doce)."""
import numpy as np
import pared_blanco as pb
from comun import CFG


def _en(P, rect):
    """qué puntos caen en ese rectángulo (None: sin límite por ese lado)"""
    x0, x1, y0, y1 = [(-1e9 if i % 2 == 0 else 1e9) if v is None else float(v) for i, v in enumerate(rect)]; return (P[:, 0] > x0) & (P[:, 0] < x1) & (P[:, 1] > y0) & (P[:, 1] < y1)


def de_madera_o_oscuro(c):
    from etapa_detalle import es_de_madera
    return min(c) < 185 or es_de_madera(c)


def medir(esc, cams, tope=110, claro=140, zona=None, fuera=()):
    """→ dict(color, fotos, tramos, dispersion, blanco, con) o None. Se compara por tramos de 40 cm de pared: el rodapié con el suelo que tiene delante, de 10 a 31 cm. Con el blanco casi a oscuras no vale: la cámara oscurece las sombras de más.
    (25 dic) Con un rodapié de madera o de barro, la vara de medir es la pared, justo encima, si es clara y ya se sabe su color. zona, fuera: solo el suelo de ese rectángulo, o el que no cae en esos"""
    ro = esc.get("rodapie") or {}; al = float(ro.get("alto") or 0.08); B, F, D = [], [], {}; pared = bool(ro.get("color")) and de_madera_o_oscuro(ro["color"])
    for i, w in enumerate(esc["paredes"]):
        a, e, n, L = pb._marco(w); D[i] = np.full(3, pb.BLANCO); cl = w.get("color_liso") or [0]
        if pared or not ro.get("color"):                                      # sin rodapié blanco a la vista: con la propia pared, si es clara
            if min(cl) < (150 if pared else 200) or w.get("papel") or w.get("alicatado") or w.get("piedra"): continue
            D[i] = pb.lineal(cl)
        for u in np.arange(0.06, L - 0.05, 0.05):
            if any(q["u0"] - 0.06 < u < q["u1"] + 0.06 and float(q.get("z0", 0)) < (0.45 if pared else 0.2) for k in ("puertas", "vanos", "ventanas", "chimeneas") for q in w.get(k) or []): continue
            for z in (np.linspace(al + 0.05, al + 0.26, 5) if pared else np.linspace(0.02, max(0.03, al - 0.015), 4)): B.append((*(a + e * u + n * (0.002 if pared else 0.013)), z, i, u))
            for d in (0.10, 0.17, 0.24, 0.31): F.append((*(a + e * u + n * d), 0.0, i, u))
    if len(B) < 40: return None
    B, F = np.array(B), np.array(F); m = np.ones(len(F), bool) if zona is None else _en(F, zona)
    for q in fuera: m &= ~_en(F, q)
    F = F[m]; V = []
    if len(F) < 40: return None
    for c in cams[:: max(1, len(cams) // tope)]:
        b = pb._leer(c, B[:, :3], 0.03); f = pb._leer(c, F[:, :3], 0.04) if b is not None else None; c.libre()
        if f is None: continue
        kb, kf = B[b[1], 3] * 1000 + np.floor(B[b[1], 4] / 0.4), F[f[1], 3] * 1000 + np.floor(F[f[1], 4] / 0.4)
        for k in np.intersect1d(kb, kf):
            x, y = b[0][kb == k], f[0][kf == k]
            if len(x) < 8 or len(y) < 10: continue
            l = x.sum(1); x = np.median(x[l >= np.percentile(l, 50)], 0); y = np.median(y, 0)
            if max(x) > 250 or max(x) < (90 if pared else claro) or (max(x) - min(x)) / max(x) > 0.45 or min(y) < 4: continue
            V.append((pb.lineal(y) / np.maximum(1e-4, pb.lineal(x)) * D[int(k // 1000)], x, c.nombre, k))
    if len({v[2] for v in V}) < 4: return None
    Q = np.log(np.maximum(1e-3, np.array([v[0] for v in V]))); K = {}
    for q, v in zip(Q, V): K.setdefault(v[3], []).append(q)
    T = np.array([np.median(q, 0) for q in K.values()]); m = np.median(T, 0)      # cada tramo cuenta una vez: uno visto en cuarenta fotos no manda sobre los demás
    return dict(color=[int(round(x)) for x in pb.srgb(np.minimum(np.exp(m), 0.86))], fotos=len({v[2] for v in V}), tramos=len(K), dispersion=round(float(np.median(np.abs(T - m).max(1))), 2), blanco=[int(x) for x in np.median([v[1] for v in V], 0)], con="la pared" if pared else "el rodapié blanco" if ro.get("color") else "la pared blanca")


def sin_enfriar(era, sale, tramos):
    """(30 dic) el travertino beige de un baño con el rodapié de lo mismo: comparado con lo «blanco», salía gris azulado. Un suelo cálido que se vuelve frío con menos de diez tramos vistos se queda con su tono y solo cambia de claridad → color"""
    from colores_vistos import lab
    a, b = lab(np.array(era, np.float32)), lab(np.array(sale, np.float32))
    if not (a[2] > 6 and b[2] < 0 and tramos < 10): return [int(v) for v in sale]
    k = np.array(era, float); return [int(v) for v in np.clip(k * (sum(sale) / max(1.0, k.sum())), 3, 245)]


def zocalo_de_baldosa(Z, S, col=None):
    """(30 dic) el zócalo de la misma piedra que el suelo se tomaba por madera pintada de blanco a la sombra, y con ese «blanco» se aclaraba el suelo entero: un travertino beige salía casi blanco. Es de baldosa si el suelo lo es y es cálido, si junto a su pared sale bastante más tostado
    que ella y si tiene el mismo tono que el suelo. Z: los rodapiés vistos; col: los colores del suelo medidos → True/False"""
    if S.get("tipo") not in ("pieza", "baldosa", "marmol", "terrazo") or not S.get("baldosa"): return False
    V = [z for z in Z if z.get("tinte")]
    if not V or sum(z["largo"] for z in V) < 0.6: return False
    t = float(np.average([z["tinte"] for z in V], weights=[z["largo"] for z in V])); c = np.log(np.average([z["color"] for z in V], 0, weights=[z["largo"] for z in V]) + 3); tono = lambda c: np.array([c[0] - c[2], c[1] - c[2]])
    return t >= 1.40 and tono(c)[0] > 0.25 and any(float(np.abs(tono(c) - tono(np.log(np.array(k, float) + 3))).max()) < 0.22 for k in col or [S["color"]])


def tono_por_su_zocalo(Z, c, pared):
    """el zócalo es de la misma piedra que el suelo y tiene encima una pared blanca con su misma luz: cuánto más tostado sale que ella es el tono de verdad de la piedra. La claridad, la que tenía el suelo → color (el mismo si la pared no es blanca)"""
    if not pared or min(pared) < 190 or max(pared) - min(pared) > 0.08 * max(pared): return [int(v) for v in c]
    V = [z for z in Z if z.get("tinte")]; w = [z["largo"] for z in V]; t = float(np.clip(np.average([z["tinte"] for z in V], weights=w), 1.2, 1.6)); q = np.average([z["color"] for z in V], 0, weights=w); k = float(np.clip((q[1] - q[2]) / max(1.0, q[0] - q[2]), 0.4, 0.75))
    n = np.array([t, 1 + (t - 1) * k, 1.0]); l_ = np.array([0.3, 0.59, 0.11]); return [int(v) for v in np.clip(n * float(np.array(c, float) @ l_) / float(n @ l_), 0, 245)]


def madera_a_oscuras(S, r):
    """(30 dic) de noche, un parquet color miel se midió marrón oscuro (47333838). Si es de madera, lo comparado también tiene color de madera y sale vez y media más claro, se le cree aunque los tramos bailen un poco más"""
    from etapa_detalle import es_de_madera
    return S.get("tipo") in ("tarima", "espiga", "laminado") and es_de_madera(r["color"]) and sum(r["color"]) > 1.45 * sum(S["color"]) and r["fotos"] >= 8 and r["tramos"] >= 4 and r["dispersion"] <= 0.75


def moqueta_a_medias(S, r):
    """(31 dic) `sin_enfriar` es para la madera, que gris no puede ser. Una moqueta sí: con las bombillas encendidas se quedaba con todo su amarillo (42445670) → el tono de en medio entre el que tenía y el comparado, con la claridad del comparado, o None"""
    if S.get("tipo") != "moqueta" or r["fotos"] < 8 or r["tramos"] < 5: return None
    a, b = np.maximum(np.array(S["color"], float), 5), np.maximum(np.array(r["color"], float), 5); q = np.sqrt(a / a.mean() * b / b.mean()); return [int(v) for v in np.clip(q / q.mean() * b.mean(), 0, 246)]


def cuanto_fiarse(d):
    """d: cuánto se apartan (en logaritmo) lo que había y lo medido. De cerca, a medias; si están muy lejos, el malo es el de antes: manda lo medido"""
    return 0.65 + 0.25 * float(np.clip((d - 0.25) / 0.40, 0, 1))


def rodapie_crema(c, blanco, techo):
    """(2 ene) la moqueta beis de 42445670 salía gris rosada: su rodapié es crema, y todo lo amarillo que tiene se achacaba a la bombilla y se le quitaba al suelo. La bombilla da también en el techo: si el rodapié es bastante más amarillo que él, lo que sobra es pintura → el color del suelo con ese tono devuelto, o None"""
    b, k = pb.lineal(blanco), pb.lineal(techo); b, k = b / b.mean(), k / k.mean()
    if b[2] / b[0] > 0.85 * k[2] / k[0]: return None
    q = pb.lineal(c) * b / k; return [int(round(v)) for v in pb.srgb(np.minimum(q * pb.lineal(c).mean() / q.mean(), 0.95))]


def aplicar(t, esc, cams, techo=None):
    """→ el color nuevo (el último, si hay dos suelos), o None si no se toca"""
    from etapa_detalle import pintar_suelo
    S0 = esc.get("suelo") or {}; Z = S0.get("zonas") or []; R = None; antes = CFG.get("suelo_con_pared", True); ro = (esc.get("rodapie") or {}).get("color"); M = []
    for i, S in enumerate([S0] + Z):
        if not S.get("color") or (S.get("pieza") or {}).get("img") and not (antes and S.get("baldosa")) or not antes and (Z or ro and de_madera_o_oscuro(ro)): M.append(None); continue      # con dibujo sacado de la foto
        M.append(medir(esc, cams, zona=S.get("rect") if i else None, fuera=[] if i else [q["rect"] for q in Z if q.get("rect")]))
    if len(M) == 2 and all(M) and antes and not Z[0].get("seguro") and min(r["fotos"] for r in M) >= 5 and min(r["tramos"] for r in M) >= 4 and S0.get("tipo") == Z[0].get("tipo") and bool(S0.get("baldosa")) == bool(Z[0].get("baldosa")):      # dos trozos del mismo suelo, uno al sol y otro bajo los focos de la cocina, parecían dos suelos
        d = float(np.abs(np.log(np.maximum(5, M[0]["color"])) - np.log(np.maximum(5, M[1]["color"]))).max())
        if d < 0.12: t.log(f"los dos suelos, comparados con su pared, son el mismo: {M[0]['color']} y {M[1]['color']}"); S0.pop("zonas"); Z = []; M = M[:1]
    for S, r in zip([S0] + Z, M):
        q = rodapie_crema(r["color"], r["blanco"], techo) if r and techo and r["con"] != "la pared" and r.get("blanco") else None
        if q: t.log(f"suelo {[int(v) for v in S['color']]}: su rodapié {r['blanco']} es más amarillo que el techo {[int(v) for v in techo]}: es crema, no blanco; {r['color']} → {q}"); r["color"] = q
        if r and CFG.get("suelo_sin_enfriar", True):
            c_ = sin_enfriar(S["color"], r["color"], r["tramos"])
            if c_ != [int(v) for v in r["color"]] and CFG.get("moqueta_a_medias", True) and moqueta_a_medias(S, r): q = moqueta_a_medias(S, r); t.log(f"suelo {[int(v) for v in S['color']]}: es moqueta y contra lo blanco sale {r['color']}: su tono, a medias: {q}"); r["color"] = c_ = q
            if c_ != [int(v) for v in r["color"]]: t.log(f"suelo {[int(v) for v in S['color']]}: comparado sale frío {r['color']} con solo {r['tramos']} tramos; se queda su tono: {c_}"); r["color"] = c_
    for i, (S, r) in enumerate(zip([S0] + Z, M)):
        if r is None or r["fotos"] < 12 or r["tramos"] < 5 or r["dispersion"] > (0.60 if r["con"] == "la pared" else 0.75):
            if not (r and CFG.get("madera_a_oscuras", True) and madera_a_oscuras(S, r)): continue
        a, b = (np.log(np.maximum(1e-3, pb.lineal(x))) for x in (S["color"], r["color"])); f = cuanto_fiarse(float(np.abs(np.log(np.maximum(5, S["color"])) - np.log(np.maximum(5, r["color"]))).max())) if antes else 0.65; n = [int(round(v)) for v in pb.srgb(np.exp(a + f * (b - a)))]; k = np.array(n, float) / np.maximum(3, np.array(S["color"], float))
        if float(np.abs(np.log(k)).max()) < 0.05: continue
        t.log(f"suelo{' de la otra zona' if i else ''} {[int(v) for v in S['color']]} → {n}, comparado con {r['con']}: {r['color']} ({r['fotos']} fotos, {r['tramos']} tramos, ± {r['dispersion']}, blanco {r['blanco']})"); S["color"] = n; R = n
        if S.get("baldosa"): S["baldosa"]["junta"] = [int(v) for v in np.clip(np.array(S["baldosa"]["junta"], float) * k, 0, 248)]; pintar_suelo(t, S, "2" if i else "")
    return R
