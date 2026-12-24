"""(24 dic) Leer mejor el frente de los muebles: tiradores que el detector no ve (brillan o son negros sobre la hoja), dos puertas que parecían una (dos tiradores juntos en el centro),
dos cajones que parecían uno, hojas con el color estropeado por lo que tienen delante, y lo que en la foto es del mueble de al lado."""
import numpy as np
from scipy import ndimage
from alfombras import _lab


def tiradores_vistos(img, P, W, H):
    """manchas alargadas (o redondas y pequeñas) que destacan de su hoja → [dict(u, v, an, al, voto)] en metros desde la esquina de abajo a la izquierda, como tiradores_dino"""
    h, w = img.shape[:2]; px = w / W; k = max(1, int(round(px / 200))); L = _lab(img[::k, ::k]); px /= k; h, w = L.shape[:2]; out = []
    for p in P:
        if p["tipo"] not in ("puerta", "cajon", "cristal"): continue
        x0, x1, y0, y1 = int(p["u0"] * w), int(p["u1"] * w), int((1 - p["v1"]) * h), int((1 - p["v0"]) * h); m = max(2, int(0.012 * px)); q = L[y0 + m:y1 - m, x0 + m:x1 - m]
        if min(q.shape[:2]) < 0.07 * px: continue
        s = max(5, int(0.12 * px)) | 1; f = np.stack([ndimage.median_filter(q[::2, ::2, c], size=max(3, s // 2) | 1, mode="nearest") for c in range(3)], -1).repeat(2, 0).repeat(2, 1)[:q.shape[0], :q.shape[1]]      # el fondo de alrededor: así la veta y las sombras suaves no cuentan
        d = np.sqrt(((q - f) ** 2 * [0.6, 1.5, 1.5]).sum(-1)); d = ndimage.gaussian_filter(d, 0.6); u = max(9.0, 5.0 * float(np.median(d)) + 4); lab, n = ndimage.label(ndimage.binary_closing(np.pad(d > u, 2), iterations=1)[2:-2, 2:-2])
        for i, sl in enumerate(ndimage.find_objects(lab), 1):
            r, c = sl; al, an = (r.stop - r.start) / px, (c.stop - c.start) / px; lg, gr = max(al, an), min(al, an)
            if not (0.05 <= lg <= 0.36 and gr <= 0.055 and lg > 1.9 * gr or 0.018 <= gr and lg <= 0.05 and lg < 1.5 * gr): continue
            if r.start <= 1 or r.stop >= q.shape[0] - 1 or c.start <= 1 or c.stop >= q.shape[1] - 1: continue          # llega al borde de la hoja: es la junta o la sombra
            M = lab[sl] == i; z = q[sl][M]; fo = np.median(f[sl][M], 0); col = np.median(z, 0); cr, cf = float(np.hypot(*col[1:])), float(np.hypot(*fo[1:]))
            if cf > 12 and cr > 0.8 * cf and abs(col[0] - fo[0]) < 22: continue                                         # del color de la madera: un nudo
            if M.mean() < 0.28: continue
            out.append(dict(u=((c.start + c.stop) / 2 + x0 + m) / px, v=(h - ((r.start + r.stop) / 2 + y0 + m)) / px, an=an, al=al, voto=round(0.25 + min(0.2, float(d[sl][M].mean()) / 200), 2), fuerza=float(d[sl][M].sum())))
    return out


def juntar(T, V, P=(), W=1.0, H=1.0):
    """los del detector y los vistos por su brillo, sin repetir. De los segundos solo valen los que completan: la pareja de uno ya visto (a su misma altura o en su misma vertical, y del mismo tamaño) o el único de una hoja sin ninguno.
    En una puerta con moldura no se usan: la propia moldura brilla"""
    out = list(T); de = lambda q: next((p for p in P if p["u0"] * W <= q["u"] <= p["u1"] * W and p["v0"] * H <= q["v"] <= p["v1"] * H), None)
    if P:
        def vale(q):
            p = de(q)
            if p is None or p.get("cuarteron"): return False
            lg = max(q["an"], q["al"])
            if any(((abs(q["v"] - z["v"]) < 0.05 and abs(q["u"] - z["u"]) < 0.9) or abs(q["u"] - z["u"]) < 0.05) and (q["an"] > q["al"]) == (z["an"] > z["al"]) and 0.55 < lg / max(0.01, max(z["an"], z["al"])) < 1.8 for z in T): return True
            return not any(de(z) is p for z in T) and sum(de(z) is p for z in V) == 1 and lg > 0.07
        V = [q for q in V if vale(q)]
    for q in sorted(V, key=lambda q: -q["fuerza"]):
        if not any(abs(q["u"] - z["u"]) < 0.5 * max(q["an"], z["an"]) + 0.02 and abs(q["v"] - z["v"]) < 0.5 * max(q["al"], z["al"]) + 0.02 for z in out): out.append({k: v for k, v in q.items() if k != "fuerza"})
    return out


def partir(P, T, W, H):
    """dos tiradores de pie y juntos en medio de una puerta = dos puertas; varios tiradores tumbados uno encima de otro = varios cajones → (hojas, cuántas se han partido)"""
    R, n = [], 0
    for p in P:
        if p["tipo"] not in ("puerta", "cajon"): R.append(p); continue
        x0, x1, z0, z1 = p["u0"] * W, p["u1"] * W, p["v0"] * H, p["v1"] * H; an, al = x1 - x0, z1 - z0; D = [q for q in T if x0 < q["u"] < x1 and z0 < q["v"] < z1]
        ve, hz = [q for q in D if q["al"] > 1.4 * q["an"]], [q for q in D if q["an"] > 1.4 * q["al"]]; hecho = False
        for i, a in enumerate(ve):
            for b in ve[i + 1:]:
                me = (a["u"] + b["u"]) / 2
                if abs(a["v"] - b["v"]) < 0.05 and 0.025 < abs(a["u"] - b["u"]) < 0.17 and 0.3 < (me - x0) / an < 0.7 and an > 0.45 and not hecho:
                    c = {k: v for k, v in p.items() if k != "tiradores"}; R += [dict(c, u1=me / W, tipo="puerta", bisagra="i"), dict(c, u0=me / W, tipo="puerta", bisagra="d")]; hecho = True; n += 1
        if hecho: continue
        if len(hz) >= 2:
            hz = sorted(hz, key=lambda q: -q["v"]); G = [[hz[0]]]
            for q in hz[1:]:
                if G[-1][0]["v"] - q["v"] < 0.05: G[-1].append(q)
                else: G.append([q])
            pa = [G[i][0]["v"] - G[i + 1][0]["v"] for i in range(len(G) - 1)]
            if len(G) >= 2 and min(pa) > 0.085 and max(pa) < 1.8 * min(pa) and all(abs(np.mean([q["u"] for q in g_]) - np.mean([q["u"] for q in G[0]])) < 0.10 for g_ in G) and al < 1.75 * len(G) * max(pa):
                m = min(z1 - G[0][0]["v"], 0.5 * min(pa)); cor = [z1] + [G[i][0]["v"] + m for i in range(1, len(G))] + [z0]; c = {k: v for k, v in p.items() if k != "tiradores"}
                if min(cor[i] - cor[i + 1] for i in range(len(cor) - 1)) > 0.06:
                    R += [dict(c, v1=cor[i] / H, v0=cor[i + 1] / H, tipo="cajon") for i in range(len(cor) - 1)]; n += 1; continue
        R.append(p)
    return R, n


def colores_parejos(P):
    """una hoja de otro color y revuelto, entre hermanas iguales, es que tiene algo delante (o sombra): se queda con el de sus hermanas"""
    F = [p for p in P if p["tipo"] in ("puerta", "cajon") and p.get("color")]
    if len(F) < 2: return 0
    A = [(p["u1"] - p["u0"]) * (p["v1"] - p["v0"]) for p in F]; C = np.array([p["color"] for p in F], float); n = 0; ton = C / np.maximum(1, C.sum(1, keepdims=True)); i = int(np.argmax([sum(a for a, t, c in zip(A, ton, C) if np.abs(t - ton[k]).max() < 0.03 and np.abs(c - C[k]).max() < 45) for k in range(len(F))])); ref = C[i]; igual = [np.abs(t - ton[i]).max() < 0.03 and np.abs(c - ref).max() < 45 for t, c in zip(ton, C)]
    if sum(a for a, e in zip(A, igual) if e) < 0.5 * sum(A): return 0
    ref = np.median(C[np.array(igual)], 0)
    for p, t, c, e in zip(F, ton, C, igual):
        if e: continue
        d = np.abs(t - ton[i]).max(); k = c.sum() / max(1.0, ref.sum())
        if d < 0.075 and k < 1.0 or p.get("revuelto", 0) > 22 or k < 0.45 and max(ref) - min(ref) > 0.15 * max(ref): p["color"] = [int(v) for v in ref]; p["madera"] = F[i].get("madera"); n += 1                     # misma gama pero en sombra, o con cosas delante. Una puerta blanca entre maderas se respeta
    return n


def alinear(P, W, H):
    """las hojas de un mueble casan entre sí: las de una misma columna tienen el mismo ancho, las vecinas comparten el canto y llegan al borde. Lo que baila unos centímetros es de la foto → cuántos cantos se han movido"""
    F = [p for p in P if p["tipo"] in ("puerta", "cajon", "cristal", "espejo")]; n = 0
    if not F: return 0
    def mueve(p, k, v):
        nonlocal n
        if abs(p[k] - v) > 1e-4: n += 1; p[k] = float(v)
    for a, b, c, d, L, M in (("u0", "u1", "v0", "v1", W, H), ("v0", "v1", "u0", "u1", H, W)):
        G = []                                                                # columnas (y luego filas): las que comparten casi todo el tramo
        for p in sorted(F, key=lambda p: -(p[b] - p[a]) * (p[d] - p[c])):
            g_ = next((g_ for g_ in G if min(p[b], g_[0][b]) - max(p[a], g_[0][a]) > 0.7 * max(p[b] - p[a], g_[0][b] - g_[0][a]) and abs(p[a] - g_[0][a]) * L < 0.12 and abs(p[b] - g_[0][b]) * L < 0.12), None)
            if g_: g_.append(p)
            else: G.append([p])
        for g_ in G:
            if len(g_) > 1:
                w = np.array([p[d] - p[c] for p in g_]); A, B = min(p[a] for p in g_), max(p[b] for p in g_); x0 = A if A * L < 0.08 else float(np.average([p[a] for p in g_], weights=w)); x1 = B if (1 - B) * L < 0.08 else float(np.average([p[b] for p in g_], weights=w))
                for p in g_: mueve(p, a, x0); mueve(p, b, x1)
        for p in F:                                                           # hasta el canto del mueble
            if 0 < p[a] * L < 0.07: mueve(p, a, 0.0)
            if 0 < (1 - p[b]) * L < 0.05: mueve(p, b, 1.0)
        for p in F:                                                           # vecinas: ni hueco ni pisarse
            for q in F:
                if q is p or min(p[d], q[d]) - max(p[c], q[c]) < 0.5 * min(p[d] - p[c], q[d] - q[c]) or (p[a] + p[b]) >= (q[a] + q[b]): continue
                h = (q[a] - p[b]) * L
                if h and -0.09 < h < 0.07: m = (q[a] + p[b]) / 2; mueve(p, b, m); mueve(q, a, m)
    return n


def ajeno(img, W, U0, U1, hojas):
    """el recuadro «del mueble» coge a veces lo del vecino: si entre su borde y la primera hoja hay más de 4 cm que no se parecen a las hojas, el mueble empieza en la hoja → (U0, U1)"""
    h, w = img.shape[:2]; a, b = min(q[0] for q in hojas), max(q[1] for q in hojas); C = np.concatenate([img[int((1 - q[3]) * h):int((1 - q[2]) * h), int(q[0] * w):int(q[1] * w)].reshape(-1, 3)[::17] for q in hojas]).astype(float); m = _lab(np.median(C, 0)[None, None])[0, 0]; v0, v1 = min(q[2] for q in hojas), max(q[3] for q in hojas)
    def raro(x0, x1):
        z = img[int((1 - v1) * h):int((1 - v0) * h), int(x0 * w):int(x1 * w)]
        if z.size < 300: return False
        d = np.abs(_lab(z[::3, ::3]) - m) @ [0.5, 1.0, 1.0]; return float((d < 14).mean()) < 0.5
    if (a - U0) * W > 0.04 and raro(U0, a): U0 = a
    if (U1 - b) * W > 0.04 and raro(b, U1): U1 = b
    return U0, U1


def espejos(D, W, H):
    """D: lo que dice el detector con «mirror» → hojas de espejo [(u0, u1, v0, v1)] de un armario alto, o [] si no las hay claras. Una sola tiene que verse clara; dos o más puestas en fila, menos"""
    E = []
    for e, s, u0, u1, v0, v1 in sorted(D, key=lambda q: -(q[1] + 0.12 * (q[5] - q[4]))):
        an, al = (u1 - u0) * W, (v1 - v0) * H
        if "mirror" not in e or s < 0.25 or not (0.28 < an < 1.6 and al > 0.6 * H) or (u1 - u0) > 0.97 and W > 1.3: continue
        if any(min(u1, q[1]) - max(u0, q[0]) > 0.3 * min(u1 - u0, q[1] - q[0]) for q in E): continue
        E.append((u0, u1, v0, v1, s))
    if not E or not (max(q[4] for q in E) >= 0.33 and sum(q[1] - q[0] for q in E) > 0.4 or len(E) >= 2 and sum(q[1] - q[0] for q in E) > 0.6): return []
    return sorted(q[:4] for q in E)


def dar_al_vecino(o, viejo, objs, t=None):
    """o se ha estrechado porque su recuadro cogía un trozo del mueble de al lado: ese trozo es del vecino pegado a él → los vecinos que han crecido"""
    import math
    b = o["caja"]; eje = lambda c: np.array([math.cos(c["yaw"]), math.sin(c["yaw"])]); fr = o["frente"]; d = eje(b) if fr[0] == "y" else np.array([-eje(b)[1], eje(b)[0]]); la = "sx" if fr[0] == "y" else "sy"; out = []
    cen = lambda c: np.array([c["cx"], c["cy"]]); n = np.array([-d[1], d[0]]); m0, m1 = cen(viejo) @ d, cen(b) @ d; ext = lambda c: (lambda e: (e.min(), e.max()))(np.array([(cen(c) + eje(c) * sx * c["sx"] / 2 + np.array([-eje(c)[1], eje(c)[0]]) * sy * c["sy"] / 2) for sx in (-1, 1) for sy in (-1, 1)]) @ d)
    for sg in (-1, 1):
        a, z = m0 + sg * viejo[la] / 2, m1 + sg * b[la] / 2; tira = abs(a - z)                                         # del canto viejo al nuevo
        if not 0.04 < tira < 0.5: continue
        for q in objs:
            if q is o or q["tipo"] not in ("estanteria", "armario", "mueble_bajo") or q.get("bajo_encimera") or q.get("balda"): continue
            c = q["caja"]; pa = abs(eje(c) @ d)
            if min(pa, 1 - pa) > 0.03 or abs(cen(c) @ n - cen(b) @ n) > 0.5 * (b["sy" if la == "sx" else "sx"] + min(c["sx"], c["sy"])) or min(c["z1"], b["z1"]) - max(c["z0"], b["z0"]) < 0.3: continue
            lo, hi = ext(c); borde = hi if sg < 0 else lo
            if abs(borde - a) > 0.09 or (cen(c) @ d - m1) * sg < 0: continue
            k = "sx" if pa > 0.5 else "sy"; c[k] = float(c[k] + abs(borde - z)); q0 = cen(c) + d * (z - borde) / 2; c["cx"], c["cy"] = float(q0[0]), float(q0[1]); out.append(q)
            if t: t.log(f"  {tira:.2f} m eran de {q.get('nombre')}, que ahora mide {c[k]:.2f} m")
    return out


def con_repaso(objs, rehacer):
    """recorre los muebles y, al final, otra vez los que han cambiado de tamaño por el camino"""
    for o in list(objs): yield o
    hechos = set()
    while rehacer:
        o = rehacer.pop(0)
        if id(o) not in hechos: hechos.add(id(o)); yield o
