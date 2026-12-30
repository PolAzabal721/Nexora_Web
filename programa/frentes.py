"""(24 dic) Leer mejor el frente de los muebles: tiradores que el detector no ve (brillan o son negros sobre la hoja), dos puertas que parecían una (dos tiradores juntos en el centro),
dos cajones que parecían uno, hojas con el color estropeado por lo que tienen delante, y lo que en la foto es del mueble de al lado."""
import numpy as np
from PIL import Image
from scipy import ndimage
from alfombras import _lab
from comun import CFG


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


def por_tiradores(img, T, W, H):
    """(25 dic) una cómoda blanca lisa no enseña ni una junta, y se dibujaba con las dos puertas de siempre. Los tiradores sí se ven: cuatro tumbados, uno encima de otro, son cuatro cajones; dos de pie y juntos en medio, dos puertas. T: los del detector → (hojas o None, tiradores)"""
    P0 = [dict(u0=0.0, u1=1.0, v0=0.0, v1=1.0, tipo="puerta", color=[int(v) for v in np.median(img.reshape(-1, 3), 0)], visto=1.0)]; V = tiradores_vistos(img, P0, W, H); T = juntar(T, V, P0, W, H); P, n = partir(P0, T, W, H); return (P if n else None), T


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


def alinear(P, W, H, canto=True):
    """las hojas de un mueble casan entre sí: las de una misma columna tienen el mismo ancho, las vecinas comparten el canto y llegan al borde. Lo que baila unos centímetros es de la foto → cuántos cantos se han movido.
    (25 dic) canto=False: van metidas en un marco que se ha visto (marcos.py); no se estiran hasta el borde del mueble"""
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
            if canto and 0 < p[a] * L < 0.07: mueve(p, a, 0.0)
            if canto and 0 < (1 - p[b]) * L < 0.05: mueve(p, b, 1.0)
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


ESPEJO = {"espejo": ["a mirrored wardrobe door reflecting the room", "a large mirror reflecting a room"], "liso": ["a plain white cabinet door", "a glossy white kitchen cabinet with a light reflection", "a wooden wardrobe door", "a grey cupboard door", "a plain wall"], "cristal": ["a glass cabinet door with objects inside", "a window"]}


def es_espejo(im, E):
    """(24 dic) una puerta blanca de brillo también refleja algo, y se dibujaba como un espejo: se mira cada hoja de cerca → probabilidad media"""
    from PIL import Image
    import plantas, verificador
    h, w = im.shape[:2]; F = [Image.fromarray(np.ascontiguousarray(im[int((1 - v1) * h):int((1 - v0) * h), int(u0 * w):int(u1 * w)])) for u0, u1, v0, v1 in E]; return float(np.mean([plantas._notas(verificador._siglip(), [f], ESPEJO)["espejo"] for f in F if min(f.size) > 20] or [0.0]))


def liso_de_color(im, E, vivo=18.0, lleno=0.70):
    """(30 dic) una hoja de un color vivo y todo igual no es un espejo: en un espejo se ve la habitación. (Los de verdad: viveza 10-13)"""
    h, w = im.shape[:2]; P = np.concatenate([im[int((1 - v1 + 0.04 * (v1 - v0)) * h):int((1 - v0 - 0.04 * (v1 - v0)) * h):6, int((u0 + 0.05 * (u1 - u0)) * w):int((u1 - 0.05 * (u1 - u0)) * w):6].reshape(-1, 3) for u0, u1, v0, v1 in E]).astype(np.float32)
    if len(P) < 40: return False
    import cv2
    L = cv2.cvtColor(P.reshape(1, -1, 3) / 255, cv2.COLOR_RGB2LAB)[0]; m = np.median(L, 0); return bool(np.hypot(m[1], m[2]) > vivo and (np.linalg.norm((L - m) * [0.4, 1, 1], axis=1) < 13).mean() > lleno)


def hojas_de_espejo(im, E, W, H):
    """(25 dic) las hojas de un armario de correderas con espejo, por donde se ven, y de qué es su perfil → (paneles, u0, u1). El perfil: cuatro centímetros y medio, del color que hay justo en las juntas"""
    h, w = im.shape[:2]; E = sorted(E); u0, u1 = E[0][0], E[-1][1]; an = sum(q[1] - q[0] for q in E); y = slice(int(0.15 * h), int(0.85 * h)); T = []
    if u0 > 0.13 or u1 < 0.87 or an < 0.8 * (u1 - u0) or max(q[1] - q[0] for q in E) > 1.5 * min(q[1] - q[0] for q in E) or any(not 0.35 < (q[1] - q[0]) * W < 1.35 for q in E): return None
    J = [(a[1] + b[0]) / 2 for a, b in zip(E, E[1:])]
    for u, a, b in [(j, -0.028, 0.006) for j in J] + [(u0, 0.004, 0.032), (u1, -0.032, -0.004)]:
        x0, x1 = int(np.clip((u * W + a) / W * w, 0, w - 2)), int(np.clip((u * W + b) / W * w, 1, w)); z = im[y, x0:max(x0 + 2, x1)].reshape(-1, 3).astype(float)
        if len(z) > 100: T.append(np.median(z, 0))
    if not T: return None
    T = np.array(T); c = np.median(T[:len(J)] if J else T, 0); m, d = float(c.mean()), float(c[0] - c[2]); que = "negro" if m < 58 else "dorado" if d > 45 and m > 90 else "blanco" if m > 196 else "aluminio"
    B = [u0] + J + [u1]; P = [dict(u0=(a - u0) / (u1 - u0), u1=(b - u0) / (u1 - u0), v0=0.0, v1=1.0, tipo="espejo", color=[200, 204, 204], tirador=False, perfil=dict(que=que, color=[int(v) for v in c], ancho=0.045)) for a, b in zip(B, B[1:])]
    return P, float(u0), float(u1)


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


def estantes(img, D, W, H, detectar):
    """(24 dic) huecos abiertos con libros, discos o cosas en el frente de un armario. Antes, si las puertas no llenaban el frente, el armario salía con tres puertas lisas y sin nada.
    D: lo que ya señaló el detector. → [(u0, u1, v0, v1)] (v desde abajo), sin solaparse"""
    ar = lambda b: max(0, b[1] - b[0]) * max(0, b[3] - b[2]); cor = lambda a, b: ar((max(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), min(a[3], b[3])))
    if not any("open shelf" in e and v > 0.26 and 0.05 < ar(b) < 0.93 for e, v, *b in D): return []
    f = Image.fromarray(img); L = [(v * (1.0 if any(k in e for k in ("book", "record")) else 0.9), tuple(b)) for e, v, *b in detectar(f, ("vinyl records. books. shelf.",)) if v > 0.26]; L += [(0.85 * v, tuple(b)) for e, v, *b in D if "open shelf" in e and v > 0.26]
    h, w = img.shape[:2]; g_ = np.asarray(img).astype(np.float32).mean(2); G = ndimage.gaussian_gradient_magnitude(g_, 1.2); PU = [tuple(b) for e, v, *b in D if ("door" in e or "drawer" in e) and v > 0.30 and ar(b) < 0.5]; out, CO = [], []

    def lleno(b):                                                             # tiene cosas dentro: muchos cantos, o está claramente más oscuro que el mueble
        z = (slice(int((1 - b[3]) * h) + 2, max(int((1 - b[3]) * h) + 4, int((1 - b[2]) * h) - 2)), slice(int(b[0] * w) + 2, max(int(b[0] * w) + 4, int(b[1] * w) - 2))); q, k = G[z], g_[z]
        return q.size > 50 and (float(np.percentile(q, 60)) > 1.6 * max(2.0, float(np.percentile(G, 35))) or float(np.median(k)) < 0.6 * float(np.percentile(g_, 80)))
    for v, b in sorted(L, key=lambda x: -x[0]):
        an, al = (b[1] - b[0]) * W, (b[3] - b[2]) * H
        if not (0.012 < ar(b) < 0.86) or an < 0.12 or al < 0.09 or an > 2.6: continue
        dentro = [c for _, c in L if c != b and cor(b, c) > 0.8 * ar(c) and ar(c) < 0.62 * ar(b)]
        if any(cor(c, d) < 0.2 * min(ar(c), ar(d)) for i, c in enumerate(dentro) for d in dentro[i + 1:]): CO.append(b); continue      # es el conjunto de varios estantes
        if any(cor(b, c) > 0.25 * min(ar(b), ar(c)) for c in out) or any(cor(b, p) > 0.35 * min(ar(b), ar(p)) for p in PU) or not lleno(b): continue
        out.append(b)
    CO = [b for b in CO if sum(cor(b, c) for c in out) > 0.12 * ar(b) and not any(cor(b, p) > 0.3 * ar(p) for p in PU)]
    if out and CO:                                                            # lo que queda del conjunto sin señalar también es estante, si tiene cosas
        b = max(CO, key=ar); n = 60; M = np.zeros((n, n), bool); X, Y = b[0] + (np.arange(n) + .5) / n * (b[1] - b[0]), b[2] + (np.arange(n) + .5) / n * (b[3] - b[2])
        for c in out + PU: M |= ((X > c[0] - 0.01) & (X < c[1] + 0.01))[None] & ((Y > c[2] - 0.01) & (Y < c[3] + 0.01))[:, None]
        for _ in range(5):
            r = _hueco_libre(M)
            if r is None: break
            y0, y1, x0, x1 = r; q = (float(b[0] + x0 / n * (b[1] - b[0])), float(b[0] + x1 / n * (b[1] - b[0])), float(b[2] + y0 / n * (b[3] - b[2])), float(b[2] + y1 / n * (b[3] - b[2]))); M[y0:y1, x0:x1] = True
            if (q[1] - q[0]) * W < 0.13 or (q[3] - q[2]) * H < 0.12: break
            if lleno(q): out.append(q)
    return out


def _hueco_libre(M):
    """el rectángulo más grande sin marcar → (y0, y1, x0, x1)"""
    h = np.zeros(M.shape[1], int); me = (0, None)
    for y in range(M.shape[0]):
        h = np.where(M[y], 0, h + 1); pila = []
        for x in range(M.shape[1] + 1):
            v = h[x] if x < M.shape[1] else 0; ini = x
            while pila and pila[-1][1] >= v:
                ini, hh = pila.pop(); a = hh * (x - ini)
                if a > me[0]: me = (a, (y - hh + 1, y + 1, ini, x))
            pila.append((ini, v))
    return me[1]


def vitrina(q, umbral=26):
    """(24 dic) puerta con cristal: un marco liso de un color y, dentro, otra cosa (lo que hay detrás del cristal) → (izquierda, derecha, abajo, arriba) del marco, de 0 a 1, o None"""
    h, w = q.shape[:2]; mn = min(h, w)
    if mn < 50: return None
    a = ndimage.gaussian_filter(q.astype(np.float32), (1.2, 1.2, 0)); r0, r1 = max(2, int(0.02 * mn)), max(5, int(0.075 * mn)); B = np.zeros((h, w), bool); B[r0:h - r0, r0:w - r0] = True; B[r1:h - r1, r1:w - r1] = False; c0 = np.median(a[B], 0); D = np.abs(a - c0).max(2)
    if np.median(D[B]) > 13 or np.median(D[int(.3 * h):int(.7 * h), int(.3 * w):int(.7 * w)]) < umbral: return None
    Py, Px = np.median(D[:, int(.25 * w):int(.75 * w)], 1), np.median(D[int(.25 * h):int(.75 * h)], 0); lim = int(0.42 * mn); out = []
    for P in (Px, Px[::-1], Py[::-1], Py):
        k = np.where(P[r1:lim] > 0.7 * umbral)[0]
        if not len(k): return None
        out.append((r1 + int(k[0])) / len(P))
    return tuple(round(float(x), 3) for x in out)


def hueco_del_marco(q):
    """(30 dic) una puerta con el espejo (o el cristal) solo en la parte de arriba: vitrina() busca un marco igual por los cuatro lados y lo daba centrado. Se busca la franja de filas donde el centro ya no es del color del marco, y en ella, los lados → (izquierda, derecha, abajo, arriba) o None"""
    h, w = q.shape[:2]
    if min(h, w) < 50: return None
    a = ndimage.gaussian_filter(q.astype(np.float32), (1.2, 1.2, 0)); m = max(3, int(0.09 * w)); r = max(1, int(0.02 * w)); B = np.concatenate([a[int(.05 * h):int(.95 * h), r:m].reshape(-1, 3), a[int(.05 * h):int(.95 * h), w - m:w - r].reshape(-1, 3)]); c0 = np.median(B, 0)
    if np.median(np.abs(B - c0).max(1)) > 36: return None
    D = np.abs(a - c0).max(2) > 34; F = ndimage.binary_closing(np.pad(D[:, int(.25 * w):int(.75 * w)].mean(1) > 0.55, h), iterations=max(1, int(0.05 * h)))[h:-h]; L, n = ndimage.label(F)
    if not n: return None
    k = 1 + int(np.argmax([(L == i + 1).sum() for i in range(n)])); y = np.where(L == k)[0]; y0, y1 = int(y[0]), int(y[-1]) + 1
    if not 0.25 * h < y1 - y0 < 0.95 * h: return None
    C = D[y0 + int(.05 * (y1 - y0)):y1 - int(.05 * (y1 - y0))].mean(0) > 0.55; C = ndimage.binary_closing(np.pad(C, w), iterations=max(1, int(0.04 * w)))[w:-w]; x = w // 2
    if not C[x - 2:x + 3].any(): return None
    i, j = x, x
    while i > 0 and C[max(0, i - 3):i].any(): i -= 1
    while j < w - 1 and C[j + 1:j + 4].any(): j += 1
    if j - i < 0.35 * w: return None
    return tuple(round(float(v), 3) for v in (i / w, 1 - (j + 1) / w, 1 - y1 / h, y0 / h))


QUE_HAY_DENTRO = {"espejo": ["a mirror reflecting a room", "a mirror reflecting a bedroom with a bed", "a reflection of a room in a mirror"], "vitrina": ["objects displayed on shelves behind glass", "books and dishes inside a glass cabinet", "clothes behind a glass door"], "nada": ["frosted glass", "a plain painted panel", "a window with a view outside"]}


def espejos_en_las_puertas(P, im, notas=None):
    """(30 dic, Pol: «el armario con cristal, con los reflejos») el cristal de las puertas, ¿es un espejo? P: paneles de 0 a 1 sobre la foto im; se miran juntas, que son iguales → cuántas"""
    h, w = im.shape[:2]; L = []
    for p in P:
        if not p.get("cristal") or p["tipo"] != "puerta": continue
        l_, r_, b_, t_ = p["cristal"]; u0, u1, v0, v1 = p["u0"], p["u1"], p["v0"], p["v1"]; du, dv = u1 - u0, v1 - v0; q = im[int((1 - v1 + t_ * dv) * h):int((1 - v0 - b_ * dv) * h), int((u0 + l_ * du) * w):int((u1 - r_ * du) * w)]
        if min(q.shape[:2]) > 30: L.append((p, q))
    if not L: return 0
    if notas is None:
        import plantas, verificador
        notas = lambda F: plantas._notas(verificador._siglip(), [Image.fromarray(np.ascontiguousarray(z)) for z in F], QUE_HAY_DENTRO)
    n = notas([q for _, q in L])
    for p, _ in L: p["_dentro"] = {k: round(float(v), 2) for k, v in n.items()}
    if n["espejo"] < 0.70: return 0                                           # (una puerta blanca de brillo con un reflejo da 0,57; las de espejo, 0,84)
    for p, _ in L: p["espejo_dentro"] = True
    return len(L)


def puertas_con_espejo(Q, im, P, an, al, notas=None):
    """Q: las hojas sobre la foto entera im; P: las mismas en el mueble (es donde se apunta). Vuelve a medir el hueco de las que tienen cristal o van revueltas, y mira si es espejo → cuántas"""
    h, w = im.shape[:2]; H = {}
    for i, q in enumerate(Q):
        if q["tipo"] != "puerta" or (q["u1"] - q["u0"]) * an < 0.2 or (q["v1"] - q["v0"]) * al < 0.7 or not (q.get("cristal") or q.get("revuelto", 0) > 14): continue
        c = hueco_del_marco(im[int((1 - q["v1"]) * h):int((1 - q["v0"]) * h), int(q["u0"] * w):int(q["u1"] * w)])
        if c and (1 - c[2] - c[3]) * (q["v1"] - q["v0"]) * al > 0.35: H[i] = c
    if not H: return 0
    m = np.median(list(H.values()), 0); L = [i for i, q in enumerate(Q) if q["tipo"] == "puerta" and (i in H or q.get("cristal"))]; R = [dict(Q[i], cristal=H.get(i) or tuple(float(v) for v in m)) for i in L]; n = espejos_en_las_puertas(R, im, notas)
    if not n: return 0
    z0, z1 = (float(np.median([(r["v0"] + r["cristal"][2] * (r["v1"] - r["v0"])) for r in R])), float(np.median([(r["v1"] - r["cristal"][3] * (r["v1"] - r["v0"])) for r in R])))
    for i, r in zip(L, R):                                                    # los espejos de un mismo armario van a la misma altura y con el mismo marco
        d = r["v1"] - r["v0"]; l_ = (m[0] + m[1]) / 2; P[i]["cristal"] = tuple(round(float(np.clip(v, 0.01, 0.7)), 3) for v in (l_, l_, (z0 - r["v0"]) / d, (r["v1"] - z1) / d)); P[i]["espejo_dentro"] = True; P[i]["_dentro"] = r["_dentro"]; P[i].pop("cuarteron", None)
        q = im[int((1 - r["v0"] - 0.6 * r["cristal"][2] * d) * h):int((1 - r["v0"] - 0.1 * r["cristal"][2] * d) * h), int(r["u0"] * w):int(r["u1"] * w)] if r["cristal"][2] > 0.12 else None
        if q is not None and q.size: P[i]["color"] = [int(v) for v in np.median(q.reshape(-1, 3), 0)]
    return n


CON_CRISTAL = {"vitrina": ["a glass cabinet door with objects displayed behind it", "a display cabinet with glass doors", "a glazed bookcase door"], "maciza": ["a solid wooden cabinet door", "a plain cabinet door", "a panelled cabinet door", "a drawer front"], "hueco": ["an open shelf with objects"], "espejo": ["a mirrored wardrobe door"]}


def vitrina_mirada(q, notas=None):
    """(25 dic) lo mismo mirando qué es: con varillas en el cristal, o con el marco de arriba fuera de la foto, vitrina() no la ve y una vitrina de porcelanas salía con puertas macizas → (izquierda, derecha, abajo, arriba) del marco, o None"""
    h, w = q.shape[:2]; mn = min(h, w)
    if mn < 40: return None
    if notas is None:
        import plantas, verificador
        notas = plantas._notas(verificador._siglip(), [Image.fromarray(np.ascontiguousarray(q))], CON_CRISTAL)
    if notas["vitrina"] < 0.6: return None
    a = ndimage.gaussian_filter(q.astype(np.float32), (1.2, 1.2, 0)); r = max(3, int(0.05 * mn)); Z = [z.reshape(-1, 3) for z in (a[int(.2 * h):int(.8 * h), 1:r], a[int(.2 * h):int(.8 * h), w - r:w - 1], a[h - r:h - 1, int(.2 * w):int(.8 * w)], a[1:r, int(.2 * w):int(.8 * w)])]
    c0 = np.median(min(Z, key=lambda z: float(np.abs(z - np.median(z, 0)).mean())), 0); D = np.abs(a - c0).max(2) > 0.22 * max(90.0, float(c0.max())); out = []      # el marco: el lado más liso de los cuatro

    def borde(F):                                                             # desde el centro hacia ese lado, el primer listón de verdad (no una varilla): ahí acaba el cristal. Por fuera del marco puede asomar la pared
        n = F.shape[0]; P = F.mean(1) < 0.45; an = max(4, int(0.05 * mn)); k = next((i for i in range(int(0.32 * n), an - 2, -1) if P[max(0, i - an + 1):i + 1].all()), None); return 0.012 if k is None else (k + 1) / n
    C = D[int(.12 * h):int(.88 * h)], D[:, int(.15 * w):int(.85 * w)]
    for F in (C[0].T, C[0].T[::-1], C[1][::-1], C[1]): out.append(borde(F))   # (si empieza ya con cristal, ese lado del marco no salió en la foto)
    return tuple(round(float(x), 3) for x in out)


def parejas(P, img=None):
    """(25 dic) de una vitrina de dos hojas solo se reconocía una (por el cristal de la otra se ve lo de dentro): si al lado queda un sitio del mismo ancho sin otra hoja, ahí va su pareja, igual y al revés. P: paneles de 0 a 1 → los que se añaden"""
    N = []; co = lambda q, g: max(0.0, min(q["u1"], g[1]) - max(q["u0"], g[0])) * max(0.0, min(q["v1"], g[3]) - max(q["v0"], g[2]))
    for p in [q for q in P if q["tipo"] == "puerta"]:
        an = p["u1"] - p["u0"]
        for g in ((p["u1"], p["u1"] + an), (p["u0"] - an, p["u0"])):
            if an < 0.18 or g[0] < -0.07 or g[1] > 1.07: continue
            g = (max(0.0, g[0]), min(1.0, g[1]), p["v0"], p["v1"]); ar = (g[1] - g[0]) * (g[3] - g[2])
            if any(q is not p and q["tipo"] != "hueco" and co(q, g) > 0.12 * min(ar, (q["u1"] - q["u0"]) * (q["v1"] - q["v0"])) for q in P + N) or sum(co(q, g) for q in P if q["tipo"] == "hueco") > 0.45 * ar: continue
            if not (min(p["u0"], g[0]) < 0.07 and max(p["u1"], g[1]) > 0.93 or any(q is not p and q["tipo"] == "puerta" and abs(q["u0"] - g[0]) < 0.06 and abs(q["u1"] - g[1]) < 0.06 for q in P)): continue      # las dos llenan el mueble, o las de abajo están partidas igual
            q = {k: (list(v) if isinstance(v, list) else v) for k, v in p.items()}; q.update(u0=g[0], u1=g[1], pareja=True); c = p.get("cristal")
            if c: q["cristal"] = (c[1], c[0], c[2], c[3])
            if q.get("tiradores"): q["tiradores"] = [[round(1 - k[0], 3), *k[1:]] for k in q["tiradores"]]
            N.append(q)
    return N


def marcos_iguales(P):
    """los marcos de las hojas de cristal de una misma fila son iguales: el lado que no salió en la foto, como los que sí"""
    F = {}
    for p in P:
        if p.get("cristal"): F.setdefault((round(p["v0"], 1), round(p["v1"], 1)), []).append(p)
    for L in F.values():
        l_, a_ = [k for p in L for k in p["cristal"][:2] if k > 0.03], [k for p in L for k in p["cristal"][2:] if k > 0.02]; l_, a_ = float(np.median(l_)) if l_ else 0.09, float(np.median(a_)) if a_ else 0.055
        for p in L: c = p["cristal"]; p["cristal"] = tuple(round(k if k > 0.03 else l_, 3) for k in c[:2]) + tuple(round(k if k > 0.02 else a_, 3) for k in c[2:])


def _planta(b, m=0.0):
    c, s = np.cos(b["yaw"]), np.sin(b["yaw"]); return lambda x, y: (abs((x - b["cx"]) * c + (y - b["cy"]) * s) < b["sx"] / 2 + m) & (abs(-(x - b["cx"]) * s + (y - b["cy"]) * c) < b["sy"] / 2 + m)


def pisan(a, b, n=24):
    """qué parte de la planta de a cae sobre la de b"""
    c, s = np.cos(a["yaw"]), np.sin(a["yaw"]); u, v = np.meshgrid((np.arange(n) + .5) / n - .5, (np.arange(n) + .5) / n - .5); x, y = a["cx"] + c * u * a["sx"] - s * v * a["sy"], a["cy"] + s * u * a["sx"] + c * v * a["sy"]; return float(_planta(b)(x, y).mean())


def es_pared(X, b, fr, z0, z1):
    """lo que hay encima del mueble, ¿es ya la pared de detrás? Lo dicen los puntos de la nube: en un mueble que sigue están en su frente; si no, en el fondo → True, False o None (no hay puntos)"""
    import geometria as g
    c = g.cara(dict(b, z1=max(z1, b["z0"] + 0.1)), fr); an, fo = (b["sx"], b["sy"]) if fr[0] == "y" else (b["sy"], b["sx"]); p0, eu, n = np.array(c[0], float), np.array(c[1], float), np.array(c[5], float); m = (X[:, 2] > z0) & (X[:, 2] < z1); Q = X[m] - p0; u, d = Q @ eu, Q @ n; d = d[(u > 0.05) & (u < an - 0.05) & (d > -fo - 0.35) & (d < 0.10)]
    if len(d) < 60: return None
    return bool((d < -0.72 * fo).mean() > 0.6 and (d > -0.08).mean() < 0.12)


ENCIMA = {"mueble": ["shelves of a bookcase with books", "cabinet doors", "the upper part of a tall cabinet"], "encima": ["bags and boxes piled on top of a wardrobe", "things standing on top of a piece of furniture against a wall", "a wall above a chest of drawers with ornaments"]}


def cosas_encima(im, notas=None):
    """(30 dic) las mochilas y cajas de encima de un armario parecían estantes, y el armario crecía medio metro → probabilidad de que sean cosas apoyadas"""
    if min(im.shape[:2]) < 12: return 0.0
    if notas is None:
        import plantas, verificador
        notas = lambda F: plantas._notas(verificador._siglip(), F, ENCIMA)
    return float(notas([Image.fromarray(np.ascontiguousarray(im))])["encima"])


def crecer(t, o, cams, fr, H, objs, detectar, X=None):
    """(24 dic) un mueble de obra (vitrina arriba, estantes, armario abajo) salía a trozos: la nube solo coge los estantes con libros. Se endereza su frente hasta el techo y se sigue mientras haya
    puertas o estantes pegados; y si por abajo hay otro mueble, empieza donde acaba ese → True si cambia"""
    import geometria as g
    b = o["caja"]; ha = False
    for q in objs:
        c = q["caja"]
        if q is o or q["tipo"] not in ("mueble_bajo", "mesa") or not b["z0"] - 0.05 < c["z1"] < b["z0"] + 0.62 * (b["z1"] - b["z0"]) or c["z0"] > b["z0"] + 0.1 or pisan(b, c) < 0.5: continue
        t.log(f"{o.get('nombre')}: por debajo es de {q.get('nombre')}: empieza a {c['z1']:.2f} m (antes {b['z0']:.2f})"); b["z0"] = float(c["z1"]); ha = True; break
    if b["z1"] > H - 0.25 or b["z1"] - b["z0"] < 0.35: return ha
    zt = min(H - 0.02, b["z1"] + 0.85); b2 = dict(b, z1=zt); c = g.cara(b2, fr); im, cob = g.textura_nitida(cams, *c[:5], normal=c[5], px_m=300)
    if not cob: return ha
    v = g.ULTIMA_MASCARA; al = zt - b["z0"]; an = b["sx"] if fr[0] == "y" else b["sy"]; k = int((zt - b["z1"]) * 300)
    if v[:k].mean() < 0.35: return ha                                          # lo de encima no se ve
    D = detectar(Image.fromarray(im)); P = [(q[2] * al + b["z0"], q[3] * al + b["z0"], q[0], q[1], e_, s_) for e_, s_, *q in D if s_ > 0.27 and (("door" in e_ or "drawer" in e_ or "shelf" in e_) and (q[1] - q[0]) * an > 0.15 and (q[3] - q[2]) * al > 0.12)]; top = b["z1"]; cambia = True
    while cambia:
        cambia = False
        for z0, z1, u0, u1, e_, s_ in P:
            if z0 < top + 0.10 and z1 > top + 0.06 and z1 - z0 < 1.5:
                if X is not None and es_pared(X, b, fr, top + 0.06, z1): continue      # (24 dic) una cómoda con un cuadro o una puerta detrás no es un armario hasta arriba
                top = z1; cambia = True
    TO = [q[3] * al + b["z0"] for e_, s_, *q in D if s_ > 0.38 and any(x in e_ for x in ("wardrobe", "sideboard", "cabinet")) and "door" not in e_ and q[1] - q[0] > 0.8 and q[3] < 0.985 and q[2] < 0.35]
    if TO and top + 0.02 < max(TO) < top + 0.22 and top > b["z1"] + 0.06: top = max(TO)                        # la cornisa
    if top < b["z1"] + 0.12: return ha
    if CFG.get("cosas_encima", True):
        e_ = cosas_encima(im[max(0, int((zt - top) * 300)):max(8, k)])
        if e_ > 0.75: t.log(f"{o.get('nombre')}: lo de encima, hasta {top:.2f} m, son cosas apoyadas ({e_:.2f}), no el mueble"); return ha
    t.log(f"{o.get('nombre')}: sigue por arriba hasta {top:.2f} m (antes {b['z1']:.2f})"); b["z1"] = float(min(H - 0.01, top + 0.02)); return True


def seguir_de_lado(P, a, b, es_de_espejo, junto=0.10):
    """P: las puertas de arriba abajo que se ven en ese plano [(u0, u1, color Lab)] en metros; de a a b, lo que ya es del armario → (a, b, [huecos que son de espejo]). Se sigue mientras haya otra puerta igual pegada, o al otro lado de una hoja de espejo"""
    ha, E = True, []; mia = [q for q in P if min(q[1], b) - max(q[0], a) > 0.6 * (q[1] - q[0])]; col = np.median([q[2] for q in mia], 0) if mia else None
    while ha:
        ha = False
        for u0, u1, c in sorted(P, key=lambda q: min(abs(q[0] - b), abs(q[1] - a))):
            if col is not None and np.linalg.norm(np.asarray(c, float) - col) > 17: continue      # de otro color: es de otro mueble
            if u1 > b + 0.12 and u0 > b - 0.3 * (u1 - u0): h = (b, u0)
            elif u0 < a - 0.12 and u1 < a + 0.3 * (u1 - u0): h = (u1, a)
            else: continue
            g_ = h[1] - h[0]
            if g_ > junto and not (0.24 <= g_ <= 1.15 and es_de_espejo(*h)): continue
            if g_ > junto: E.append(h)
            a, b, ha = min(a, u0), max(b, u1), True; break
    return a, b, sorted(E)


def hasta_el_canto(img, u0, u1, an, tope=0.09):
    """(26 dic) la puerta con su marco no es todo el mueble: a los lados van las columnas y el vuelo de la tapa. Una mesilla de caoba de 40 cm se quedaba en 28. Si lo que se iba a cortar sigue siendo de su color, sin una raya en medio, es suyo. Solo con muebles oscuros o de color: uno blanco y su pared se confunden.
    → (u0, u1), como mucho tope metros más por cada lado"""
    a = np.asarray(img, np.float32); h, w = a.shape[:2]
    if w < 24 or h < 24: return u0, u1
    c = np.log(np.median(a[int(0.15 * h):int(0.85 * h)], 0) + 8); c = (c + np.roll(c, 1, 0) + np.roll(c, -1, 0)) / 3; n = max(3, int(0.07 * w)); i0, i1 = int(u0 * w), min(w - 1, int(u1 * w) - 1); lin = lambda q: np.exp(np.median(q, 0)) - 8; r0, r1 = lin(c[i0:i0 + n]), lin(c[max(0, i1 - n):i1]); m = np.maximum(r0, r1)
    if m.mean() > 125 and m.max() - m.min() < 0.35 * m.max(): return u0, u1
    p = max(1, int(tope / max(0.05, an) * w)); cr = lambda q: np.array([np.log((q[0] + 6) / (q[1] + 6)), np.log((q[1] + 6) / (q[2] + 6))])

    def va(i, r):                                                             # a la sombra del canto o en una columna torneada es más oscuro, pero del mismo tono; más claro, no
        q = np.exp(c[i]) - 8; l = float(np.log((q.mean() + 6) / (r.mean() + 6))); return -0.95 < l < 0.32 and float(np.abs(cr(q) - cr(r)).max()) < (0.30 if l > -0.4 else 0.22)
    j = i0
    while j > 1 and i0 - j < p and va(j - 1, r0): j -= 1
    k = i1
    while k < w - 2 and k - i1 < p and va(k + 1, r1): k += 1
    return (j / w if i0 - j > 0.015 * w else u0), ((k + 1) / w if k - i1 > 0.015 * w else u1)


def de_lado(t, o, cams, fr, H, objs, caja, detectar, margen=1.3):
    """(25 dic) un armario de tres puertas con la de en medio de espejo salía con una: detrás del espejo la nube ve otra habitación, y ahí se cortaba. Se endereza su plano a los dos lados y se sigue de puerta en puerta → True si cambia"""
    import geometria as g
    b = o["caja"]; k = "sx" if fr[0] == "y" else "sy"; an, al = b[k], b["z1"] - b["z0"]
    if al < 1.65 or an > 2.6: return False
    b2 = dict(b); b2[k] = an + 2 * margen; c = g.cara(b2, fr); im, cob = g.textura_nitida(cams, *c[:5], normal=c[5], px_m=300); v = g.ULTIMA_MASCARA; W = b2[k]
    if cob < 0.2: return False
    h, w = im.shape[:2]; P = []
    for e_, s_, u0, u1, v0, v1 in detectar(Image.fromarray(im)):
        if "door" not in e_ or s_ < 0.27 or not 0.22 < (u1 - u0) * W < 1.3 or v0 > 0.12 or v1 < 0.80: continue
        x0, x1 = int((u0 + 0.12 * (u1 - u0)) * w), int((u1 - 0.12 * (u1 - u0)) * w); z = im[int(0.2 * h):int(0.8 * h), x0:x1][v[int(0.2 * h):int(0.8 * h), x0:x1]]
        if len(z) > 400: P.append((u0 * W, u1 * W, np.median(_lab(z[None]), 1)[0]))
    def espejo(p, q): m = 0.02; f = (slice(int(0.05 * h), int(0.95 * h)), slice(int((p + m) / W * w), int((q - m) / W * w))); return v[f].mean() > 0.45 and es_espejo(im, [((p + m) / W, (q - m) / W, 0.05, 0.95)]) > 0.5
    a0, b0 = margen, margen + an; a1, b1, E = seguir_de_lado(P, a0, b0, espejo)
    if b1 - a1 < an + 0.15: return False
    p0, eu = np.array(c[0], float)[:2], np.array(c[1], float)[:2]; n = np.array(c[5], float)[:2]; fo = b["sy"] if k == "sx" else b["sx"]
    for q in np.linspace(a1, b1, 12):                                         # sin salirse de la habitación
        x, y = p0 + eu * q - n * 0.5 * fo
        if not (caja["x0"] - 0.08 < x < caja["x1"] + 0.08 and caja["y0"] - 0.08 < y < caja["y1"] + 0.08):
            if q > b0: b1 = min(b1, max(b0, q - 0.05)); break
            if q < a0: a1 = max(a1, q + 0.05)
    if b1 - a1 < an + 0.15: return False
    ce = p0 + eu * 0.5 * (a1 + b1) - n * 0.5 * fo; nb = dict(b, cx=float(ce[0]), cy=float(ce[1])); nb[k] = float(b1 - a1)
    if any(q is not o and q["tipo"] in ("armario", "estanteria", "mueble_bajo", "cama", "sofa", "puerta") and pisan(nb, q["caja"]) > max(0.25, pisan(b, q["caja"]) + 0.1) for q in objs): return False      # ahí ya hay otra cosa
    t.log(f"{o.get('nombre')}: sigue de lado, de {an:.2f} a {b1 - a1:.2f} m" + (f", con {len(E)} hoja(s) de espejo en medio" if E else "")); b.update(nb); o["_hojas_espejo"] = [((p - a1), (q - a1)) for p, q in E if p > a1 - 0.02 and q < b1 + 0.02]; return True


def con_espejos(P, E, W):
    """las hojas de espejo que se saltó al crecer de lado, en su sitio entre las puertas → P"""
    for p, q in E:
        u0, u1 = p / W, q / W; P = [z for z in P if min(z["u1"], u1) - max(z["u0"], u0) < 0.5 * min(z["u1"] - z["u0"], u1 - u0)]
        for z in P: z["u1"] = min(z["u1"], u0) if z["u0"] < u0 < z["u1"] else z["u1"]; z["u0"] = max(z["u0"], u1) if z["u0"] < u1 < z["u1"] and z["u0"] > u0 else z["u0"]
        P.append(dict(u0=u0, u1=u1, v0=0.0, v1=1.0, tipo="espejo", color=[200, 204, 204], tirador=False))
    for z in P:                                                               # las demás, enteras: de una se veía media por el mueble que tiene delante
        if z["tipo"] == "puerta" and z["v0"] < 0.12 and not any(y is not z and y["v0"] > z["v0"] and min(y["u1"], z["u1"]) - max(y["u0"], z["u0"]) > 0.3 * (z["u1"] - z["u0"]) for y in P): z["v0"], z["v1"] = 0.0, 1.0
    return sorted(P, key=lambda z: (z["u0"], z["v0"]))


def junta(img, v, u0, u1, H, banda=0.035):
    """(24 dic) ¿hay una raya recta, fina y oscura a esa altura del frente? → parte del ancho en que se ve, toda a la misma altura. Las juntas de verdad dan 0,5-1; el borde de un reflejo en una puerta con brillo, 0,1-0,3"""
    a = np.asarray(img).astype(np.float32).mean(2); h, w = a.shape; pm = h / H; r = int(round((1 - v) * h)); b = max(3, int(banda * pm)); c0, c1 = int(u0 * w) + 2, int(u1 * w) - 2
    if c1 - c0 < 8 or r - b < 4 or r + b > h - 4: return 1.0
    z = ndimage.uniform_filter1d(a[r - b - 4:r + b + 5, c0:c1], 3, axis=1); d = ndimage.uniform_filter1d(z, max(5, int(0.05 * pm)), axis=0) - z; k, m = d.argmax(0), d.max(0); ok = m > max(2.5, 0.05 * float(np.median(a[max(0, r - 4 * b):r + 4 * b, c0:c1])))
    if ok.sum() < 4: return 0.0
    f = np.convolve(np.bincount(k[ok], minlength=len(z)), [1, 1, 1], "same"); return float(f.max() / z.shape[1])


def columna(img, P, W, H, minimo=0.4):
    """una columna de cocina (nevera, horno en alto, despensa) son una, dos o tres puertas del ancho entero, una encima de otra: solo cuentan las juntas que se ven de lado a lado. Con brillo, el detector veía cajones en los reflejos"""
    if not P or W > 0.85 or H < 1.5: return P
    V = sorted({round(p[q], 3) for p in P for q in ("v0", "v1") if 0.07 < p[q] < 0.97}); B = [0.0]
    for v in V:
        if junta(img, v, 0.0, 1.0, H) >= minimo and (v - B[-1]) * H > 0.12: B.append(v)
    if (1.0 - B[-1]) * H < 0.12 and len(B) > 1: B.pop()
    B.append(1.0); Q = []
    for a, b in zip(B, B[1:]):
        d = [p for p in P if min(p["v1"], b) - max(p["v0"], a) > 0.5 * (p["v1"] - p["v0"])] or P; q = dict(max(d, key=lambda p: (p["u1"] - p["u0"]) * (p["v1"] - p["v0"]))); q.update(u0=0.0, u1=1.0, v0=float(a), v1=float(b), tipo="puerta" if (b - a) * H > 0.42 else "cajon"); Q.append(q)
    return Q


def tono_del_tirador(img, T, an, al, panel):
    """(25 dic) de qué son los tiradores: negros, de latón, de acero, blancos o del mismo color que la hoja. Se compara cada uno con la hoja que lo rodea en la misma foto (panel: el color de verdad de esa hoja) → (clase, color, cuántos lo dicen) o None.
    Todos se dibujaban de acero, y en las casas la mitad son negros, dorados o de madera"""
    H, W = img.shape[:2]; I = img.astype(np.float32); V = []
    for q in T:
        x, y, w, h = q["u"] / an * W, H - q["v"] / al * H, q["an"] / an * W, q["al"] / al * H; x0, x1, y0, y1 = int(x - w / 2), int(x + w / 2) + 1, int(y - h / 2), int(y + h / 2) + 1; m = max(4, int(0.012 / an * W))
        if x0 < m or y0 < m or x1 > W - m or y1 > H - m or min(x1 - x0, y1 - y0) < 3: continue
        A = np.concatenate([I[y0 - m:y0 - 1, x0 - m:x1 + m].reshape(-1, 3), I[y1 + 1:y1 + m, x0 - m:x1 + m].reshape(-1, 3)]); f = np.median(A, 0); D = I[y0:y1, x0:x1].reshape(-1, 3); d = np.abs(D - f).max(1); k = d >= np.percentile(d, 60); c = np.median(D[k], 0)
        if f.mean() < 25: continue
        r = (c + 4) / (f + 4) * np.asarray(panel, float); l = float(r.mean()); s = float((r[0] - r[2]) / max(1.0, r.max())); sp = (panel[0] - panel[2]) / max(1.0, max(panel)); di = float(d[k].mean())
        que = "igual" if di < 16 else "negro" if l < 66 and s < 0.35 else "bronce" if l < 80 and s >= 0.35 else "laton" if s > 0.30 and s > sp + 0.10 and r[1] > r[2] + 0.35 * (r[0] - r[2]) and 85 < l < 215 else "blanco" if l > 205 and s < 0.14 and max(panel) < 215 else "igual" if l > 0.86 * np.mean(panel) and abs(s - sp) < 0.10 else "acero"
        V.append((que, r, di))
    if not V: return None
    n = {}; [n.__setitem__(q, n.get(q, 0) + 1) for q, _, _ in V]; k = max(n, key=n.get)
    return k, [int(x) for x in np.clip(np.median([r for q, r, _ in V if q == k], 0), 0, 248)], f"{n[k]}/{len(V)}"


def hilo(q, px=400):
    """(25 dic) hacia dónde va la veta de una hoja de madera: compara lo que cambia de lado con lo que cambia de arriba abajo, sin tiradores ni cantos → de −1 (tumbada, como en casi todos los cajones) a 1 (de pie, como en las puertas); 0 si no se sabe"""
    from scipy import ndimage as nd
    a = np.asarray(q, np.float32); a = a.mean(2) if a.ndim == 3 else a; h, w = a.shape
    if min(h, w) < 24: return 0.0
    s = px / 400; a = nd.gaussian_filter(a, 0.8); f = a - nd.gaussian_filter(a, 9 * s); m = int(max(5, 0.08 * min(h, w))); f = f[m:-m, m:-m]; gx, gy = np.abs(f[:, 2:] - f[:, :-2])[1:-1], np.abs(f[2:] - f[:-2])[:, 1:-1]
    k = np.maximum(gx, gy); t = np.percentile(k, 97); v = (k < t) & (k > np.percentile(k, 40))      # ni lo liso ni los herrajes
    if v.sum() < 200: return 0.0
    # por ventanas, para que un mueble de delante o una sombra no decidan por todos
    X, Y = nd.uniform_filter(gx * v, 21), nd.uniform_filter(gy * v, 21); r = np.log((X + 0.05) / (Y + 0.05))[10:-10:12, 10:-10:12]
    return float(np.clip(np.median(r) / 0.5, -1, 1)) if r.size else 0.0


def tiradores_a_juego(o, q):
    """(25 dic) Dos muebles del mismo color con tiradores distintos: manda el que se vio más veces, pero solo sobre uno que casi no se vio. Si se han visto bien los dos, cada uno lleva el suyo (una cómoda con doce barras de acero a la vista salía con pomos porque el armario de al lado los tenía)"""
    a, b = o.get("_tir_vistos") or 0, q.get("_tir_vistos") or 0
    if min(a, b) >= 3: return False
    o["tirador"] = q["tirador"] = (o if a > b else q)["tirador"] if a != b else "pomo"; return True


def al_reves(p, u0, u1):
    """la misma hoja, vista en un espejo, puesta de u0 a u1"""
    q = {k: (list(v) if isinstance(v, list) else v) for k, v in p.items() if k not in ("pareja", "_t")}; q.update(u0=float(u0), u1=float(u1)); c = p.get("cristal")
    if c: q["cristal"] = (c[1], c[0], c[2], c[3])
    if q.get("tiradores"): q["tiradores"] = [[round(1 - k[0], 3), *k[1:]] for k in q["tiradores"]]
    if q.get("bisagra"): q["bisagra"] = "d" if q["bisagra"] == "i" else "i"
    return q


def _sin_cubrir(P, W, H, junto=0.03):
    """los rectángulos del frente donde no hay ninguna hoja, dentro de lo que ocupan todas (los lados pueden ser su marco)"""
    F = [p for p in P if p["tipo"] != "hueco"] or P; lim = {k: f(p[k] for p in F) for k, f in (("u0", min), ("u1", max), ("v0", min), ("v1", max))}
    def cortes(a, b, L):
        S = sorted({min(lim[b], max(lim[a], float(p[k]))) for p in P for k in (a, b)}); R = [S[0]]
        for s in S[1:]:
            if (s - R[-1]) * L > junto: R.append(s)
        R[-1] = max(R[-1], S[-1]); return R
    U, V = cortes("u0", "u1", W), cortes("v0", "v1", H); n, m = len(U) - 1, len(V) - 1; T = np.zeros((m, n), bool); L = []
    for i in range(m):
        for j in range(n): a, b, c, d = U[j], U[j + 1], V[i], V[i + 1]; T[i, j] = sum(max(0, min(p["u1"], b) - max(p["u0"], a)) * max(0, min(p["v1"], d) - max(p["v0"], c)) for p in P) < 0.4 * (b - a) * (d - c)
    while T.any():
        me = None
        for i in range(m):
            for j in range(n):
                if not T[i, j]: continue
                for k in range(i + 1, m + 1):
                    for l in range(j + 1, n + 1):
                        if T[i:k, j:l].all():
                            s = (U[l] - U[j]) * W * (V[k] - V[i]) * H
                            if me is None or s > me[0]: me = (s, i, k, j, l)
        _, i, k, j, l = me; T[i:k, j:l] = False; L.append((U[j], U[l], V[i], V[k]))
    return L


def sin_agujeros(P, W, H, img=None, ocupado=()):
    """(26 dic) un trozo de frente sin hoja, entre las demás, se dibujaba como un agujero negro: a una cómoda le faltaba un cajón y a un armario media puerta. Por este orden: la pareja de la que hay al otro lado o justo al lado, lo que le falta a la de encima (o debajo) para llegar adonde llegan sus vecinas, o una lisa como las demás. Si en la foto se ve de verdad un hueco con cosas, un hueco. ocupado: trozos (u0, u1, v0, v1) donde hay un aparato → los paneles y cuántos se han puesto"""
    F = [p for p in P if p["tipo"] in ("puerta", "cajon", "cristal")]; P = list(P); n = 0
    if len(F) < 2: return P, 0
    base = np.median([p["color"] for p in F if p.get("color")] or [[128] * 3], 0); ce = lambda a, b, L, m=0.045: abs(a - b) * L < m; hay = any(p.get("tiradores") for p in F)
    def lisa(a, b, c, d):
        ej = max((p for p in F if p.get("color")), key=lambda p: (p["u1"] - p["u0"]) * (p["v1"] - p["v0"])); an, al = (b - a) * W, (d - c) * H; q = {k: ej[k] for k in ("madera", "veta", "cuarteron") if k in ej}; q.update(u0=a, u1=b, v0=c, v1=d, tipo="cajon" if an > 1.3 * al and al < 0.45 else "puerta", color=[int(x) for x in base], visto=0.0)
        if not hay: q["tirador"] = False
        return q
    for a, b, c, d in _sin_cubrir(P, W, H):
        if (b - a) * W < 0.10 or (d - c) * H < 0.08 or sum(max(0, min(b, o[1]) - max(a, o[0])) * max(0, min(d, o[3]) - max(c, o[2])) for o in ocupado) > 0.25 * (b - a) * (d - c): continue
        if img is not None:                                                 # se ve oscuro y con cosas: es un hueco de verdad
            h, w = img.shape[:2]; q = img[int((1 - d) * h):int((1 - c) * h) + 1, int(a * w):int(b * w) + 1].reshape(-1, 3).astype(float)
            if len(q) > 50:
                me = np.median(q, 0); lu = me.mean() / max(1.0, base.mean())
                if lu < 0.62 and np.abs(q - me).max(1).mean() > 16: P.append(dict(u0=a, u1=b, v0=c, v1=d, tipo="hueco", lleno=True, visto=1.0, color=[int(x) for x in me])); n += 1; continue
        la = [p for p in F if (ce(p["u1"], a, W) or ce(p["u0"], b, W)) and min(p["v1"], d) - max(p["v0"], c) > 0.3 * min(p["v1"] - p["v0"], d - c)]      # las de los lados
        C = sorted({c, d, *(v for p in la for v in (p["v0"], p["v1"]) if (v - c) * H > 0.08 and (d - v) * H > 0.08)}); C = [v for i, v in enumerate(C) if i == 0 or (v - C[i - 1]) * H > 0.05 or v == d]
        for e, f in zip(C, C[1:]):
            k0, k1 = min(p["u0"] for p in F), max(p["u1"] for p in F); ig = [p for p in F if ce(p["v0"], e, H) and ce(p["v1"], f, H) and ce(p["u1"] - p["u0"], b - a, W, 0.08)]; es = [p for p in ig if ce(k0 + k1 - p["u1"], a, W, 0.07) or ce(p["u1"], a, W) or ce(p["u0"], b, W)]
            if es: P.append(al_reves(es[0], a, b)); P[-1].update(v0=e, v1=f, tapado=True); F.append(P[-1]); n += 1; continue
            ar = [p for p in F if ce(p["u0"], a, W) and ce(p["u1"], b, W) and ce(p["v0"], f, H)]; ab = [p for p in F if ce(p["u0"], a, W) and ce(p["u1"], b, W) and ce(p["v1"], e, H)]; hecho = False
            for p, x in ((q, "v0") for q in ar): hecho = hecho or _alarga(p, x, e, p["v1"], la, H)
            for p, x in ((q, "v1") for q in ab): hecho = hecho or _alarga(p, x, f, p["v0"], la, H)
            if not hecho: P.append(dict(lisa(a, b, e, f), tapado=True)); F.append(P[-1])
            n += 1
    return P, n


def _alarga(p, lado, v, otro, la, H):
    """la hoja p llega hasta v si la de al lado es de una pieza y va de «otro» a v; sus tiradores se quedan donde estaban"""
    if not any(q["tipo"] == p["tipo"] and abs(min(q["v0"], q["v1"]) - min(v, otro)) * H < 0.07 and abs(max(q["v0"], q["v1"]) - max(v, otro)) * H < 0.07 for q in la): return False
    v0, v1 = p["v0"], p["v1"]; p[lado] = float(v); al = p["v1"] - p["v0"]
    if p.get("tiradores"): p["tiradores"] = [[k[0], round((v0 + k[1] * (v1 - v0) - p["v0"]) / al, 3), *k[2:]] for k in p["tiradores"]]
    return True


def aparatos_en(o, objs, fr, W, H):
    """los trozos del frente donde hay un aparato (horno, lavavajillas…) → [(u0, u1, v0, v1)]"""
    b = o["caja"]; c, s = np.cos(b["yaw"]), np.sin(b["yaw"]); R = []
    for q in objs:
        if q is o or q["tipo"] != "electrodomestico": continue
        k = q["caja"]; dx, dy = k["cx"] - b["cx"], k["cy"] - b["cy"]; x, y = c * dx + s * dy, -s * dx + c * dy; g = k["yaw"] - b["yaw"]; ex, ey = [abs(np.cos(g)) * k[p] / 2 + abs(np.sin(g)) * k[r] / 2 for p, r in (("sx", "sy"), ("sy", "sx"))]
        a, e, B, E = (x, ex, b["sx"], y) if fr[0] == "y" else (y, ey, b["sy"], x)
        if abs(E) - (ey if fr[0] == "y" else ex) > (b["sy"] if fr[0] == "y" else b["sx"]) / 2 + 0.05: continue
        u = sorted((0.5 + (a - e) / B, 0.5 + (a + e) / B)); u = u if fr in ("y0", "x1") else [1 - u[1], 1 - u[0]]; R.append((u[0], u[1], (k["z0"] - b["z0"]) / H, (k["z1"] - b["z0"]) / H))
    return R


def estanteria_ordenada(P, W, H, hueco_min=0.15):
    """(29 dic) una estantería es regular: los montantes van de arriba abajo y las baldas, de lado a lado de su columna. El detector ve los libros, las cajas y los juguetes, y con sus cantos salía un puzle de veinte trozos.
    Se quedan los montantes que cubren más de la mitad del alto y las baldas que cubren más de la mitad de su columna; lo que tiene puerta o cajón, en su sitio → los paneles nuevos, o los mismos si no hay nada que ordenar"""
    G = [p for p in P if p["tipo"] == "hueco"]; ar = lambda p: (p["u1"] - p["u0"]) * (p["v1"] - p["v0"])
    if len(G) < 4 or sum(map(ar, G)) < 0.6 * max(1e-6, sum(map(ar, P))): return P
    u0, u1, v0, v1 = min(p["u0"] for p in P), max(p["u1"] for p in P), min(p["v0"] for p in P), max(p["v1"] for p in P); eu, ev = 0.05 / W, 0.05 / H

    def grupos(L, e):                                                         # L: [(dónde, desde, hasta)] → [(dónde, cuánto cubre)] juntando los que caen casi en el mismo sitio
        L = sorted(L); S = []
        for x in L:
            if S and x[0] - S[-1][-1][0] < e: S[-1].append(x)
            else: S.append([x])
        R = []
        for g in S:
            n = np.zeros(200, bool)
            for _, a, b in g: n[int(round(a * 200)):int(round(b * 200))] = True
            R.append((float(np.average([x[0] for x in g], weights=[x[2] - x[1] + 1e-6 for x in g])), float(n.sum() / 200)))
        return R
    M = [x for x, c in grupos([(p[k], p["v0"], p["v1"]) for p in P for k in ("u0", "u1") if u0 + eu * 1.5 < p[k] < u1 - eu * 1.5], eu) if c >= 0.55 * (v1 - v0)]
    C = [u0]
    for x in M:
        if (x - C[-1]) * W >= 0.16 and (u1 - x) * W >= 0.16: C.append(x)
    C.append(u1); out = []; vistas = []
    for a, b in zip(C, C[1:]):
        B = sorted(grupos([(p[k], max(a, p["u0"]), min(b, p["u1"])) for p in P for k in ("v0", "v1") if v0 + ev * 1.5 < p[k] < v1 - ev * 1.5 and min(b, p["u1"]) - max(a, p["u0"]) > 0.02], ev), key=lambda q: -q[1]); K = []
        for y, c in B:                                                        # primero las que más cubren; ninguna a menos de 15 cm de otra
            if c >= 0.55 * (b - a) and all(abs(y - z) * H >= hueco_min for z in K + [v0, v1]): K.append(y)
        L = [v0, *sorted(K), v1]; g = np.diff(L); m = float(np.median(g))
        if len(g) >= 4 and m * H >= 0.18:                                     # repartidas por igual y un hueco que es justo el doble: ahí hay otra, tapada por lo que tiene encima
            for y, d in zip(L, g):
                n = int(round(d / m))
                if n in (2, 3) and abs(d / m - n) < 0.17 * n: K += [y + d * i / n for i in range(1, n)]
        vistas.append(sorted(K))
    for i, K in enumerate(vistas):                                            # la misma balda en dos columnas, a la misma altura
        for j, y in enumerate(K):
            z = [q for L in vistas[:i] for q in L if abs(q - y) * H < 0.06]
            if z: K[j] = z[0]
    for (a, b), K in zip(zip(C, C[1:]), vistas):
        L = [v0, *sorted(K), v1]
        for c, d in zip(L, L[1:]):
            q = dict(u0=float(a), u1=float(b), v0=float(c), v1=float(d), tipo="hueco"); pi = lambda p: max(0, min(q["u1"], p["u1"]) - max(q["u0"], p["u0"])) * max(0, min(q["v1"], p["v1"]) - max(q["v0"], p["v0"])); p = max(P, key=pi)
            out.append(dict(p, **{k: q[k] for k in ("u0", "u1", "v0", "v1")}) if p["tipo"] != "hueco" and pi(p) > 0.55 * ar(q) else dict({k: x for k, x in max(G, key=pi).items()}, **q))
    return out


def libreria_con_cajones(P, W, H):
    """(29 dic) una librería con cajones o puertas debajo (o encima): los huecos, juntos en una franja de lado a lado, se ordenan como una estantería; lo demás no se toca. Salía de huecos sueltos en escalera sobre un tablero macizo"""
    G = [p for p in P if p["tipo"] == "hueco"]
    if len(G) < 5 or len(G) == len(P): return P
    a, b = min(p["v0"] for p in G), max(p["v1"] for p in G); F = [p for p in P if p["tipo"] != "hueco"]
    for q in F:                                                               # la franja llega hasta lo que tiene debajo y encima
        if q["v0"] < b - 0.03 and q["v1"] > a + 0.03: return P                # una puerta en medio: no es esto
    de, en = max([q["v1"] for q in F if q["v1"] <= a + 0.03], default=0.0), min([q["v0"] for q in F if q["v0"] >= b - 0.03], default=1.0); u0, u1 = min(p["u0"] for p in P), max(p["u1"] for p in P); ar = sum((p["u1"] - p["u0"]) * (p["v1"] - p["v0"]) for p in G)
    if (en - de) * H < 0.4 or ar < 0.5 * (u1 - u0) * (en - de): return P
    h = en - de; a0, b0 = min(p["u0"] for p in G), max(p["u1"] for p in G); est = lambda x: u0 if x - a0 < 0.03 and (a0 - u0) < 0.25 * (u1 - u0) else u1 if b0 - x < 0.03 and (u1 - b0) < 0.25 * (u1 - u0) else x
    Q = [dict(p, u0=est(p["u0"]), u1=est(p["u1"]), v0=0.0 if p["v0"] - a < 0.03 else (p["v0"] - de) / h, v1=1.0 if b - p["v1"] < 0.03 else (p["v1"] - de) / h) for p in G]; R = estanteria_ordenada(Q, W, H * h)
    return F + [dict(p, v0=de + p["v0"] * h, v1=de + p["v1"] * h) for p in R] if R is not Q else P
