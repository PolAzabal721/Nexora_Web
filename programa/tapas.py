"""(25 dic) La tapa de cada mesa, mirada desde arriba. Todas salían como un rectángulo de esquinas vivas y de un color; en las casas, una de cada tres tiene las esquinas redondeadas y muchas llevan algo que las hace esa mesa y no otra:
los tablones y los nudos de una mesa de campo, un tapete de ganchillo, el veteado de una piedra. Se endereza la tapa en las fotos: de su silueta sale cuánto se redondean las esquinas, y si tiene dibujo de verdad se le pone su foto, sin la luz ni lo que tiene encima."""
import math
import numpy as np
from scipy import ndimage
import geometria as g
from comun import CFG

PX = 300
MARGEN = 0.12


def vista(cams, b, px=PX, m=MARGEN, tapan=None):
    """la tapa enderezada con un margen alrededor → (foto, lo que se ve). Marco de la mesa: columnas = x, filas de arriba abajo = de +y a −y"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); w, h = b["sx"] + 2 * m, b["sy"] + 2 * m; p0 = np.array([b["cx"] - c * w / 2 + s * h / 2, b["cy"] - s * w / 2 - c * h / 2, b["z1"]])
    im, _ = g.textura_nitida(cams, p0, np.array([c, s, 0.0]), np.array([-s, c, 0.0]), w, h, normal=np.array([0, 0, 1.0]), px_m=px, max_cams=10, tapan=tapan); return im, g.ULTIMA_MASCARA.copy()


def _lejos(P, x, r=None, oval=False):
    """distancia con signo de los puntos P al borde de un rectángulo de esquinas redondas (o de un óvalo): x = (cx, cy, ancho, alto, giro)"""
    c, s = math.cos(x[4]), math.sin(x[4]); d = P - x[:2]; u, v = np.abs(d[:, 0] * c + d[:, 1] * s), np.abs(-d[:, 0] * s + d[:, 1] * c); a, b = x[2] / 2, x[3] / 2
    if oval:
        k = np.hypot(u / a, v / b) + 1e-9; return (k - 1) * np.hypot(u, v) / k
    r = min(r, 0.999 * a, 0.999 * b); qx, qy = u - a + r, v - b + r; return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def _borde_de(x, r=None, oval=False, n=240):
    """puntos a lo largo del borde de la figura, y si cada uno es de una esquina (0-3) o de un lado (−1)"""
    a, b = x[2] / 2, x[3] / 2; c, s = math.cos(x[4]), math.sin(x[4])
    if oval: t = np.linspace(0, 2 * math.pi, n, endpoint=False); Q = np.stack([a * np.cos(t), b * np.sin(t)], 1); E = (t // (math.pi / 2)).astype(int)
    else:
        r = min(max(r, 1e-6), 0.999 * a, 0.999 * b); L = []
        for k, (sx, sy, a0) in enumerate(((1, 1, 0.0), (-1, 1, 0.5), (-1, -1, 1.0), (1, -1, 1.5))):
            t = math.pi * (a0 + 0.5 * np.linspace(0, 1, max(3, int(r * math.pi / 2 / 1.5)))); L.append((np.stack([sx * (a - r) + r * np.cos(t), sy * (b - r) + r * np.sin(t)], 1), np.full(len(t), k)))
        Q, E = [], []
        for k in range(4):
            q, e = L[k]; Q.append(q); E.append(e); p0, p1 = q[-1], L[(k + 1) % 4][0][0]; m = max(2, int(np.hypot(*(p1 - p0)) / 3)); f = np.linspace(0, 1, m + 2)[1:-1, None]; Q.append(p0 + (p1 - p0) * f); E.append(np.full(m, -1))
        Q, E = np.concatenate(Q), np.concatenate(E)
    return np.stack([Q[:, 0] * c - Q[:, 1] * s + x[0], Q[:, 0] * s + Q[:, 1] * c + x[1]], 1), E


def forma(M, V, px, w, h, m=MARGEN):
    """la figura de la tapa en su silueta: se prueban esquinas de todos los radios y el óvalo, moviendo, girando y estirando un poco la caja, y sin hacer caso de lo que la tapa por un lado
    → dict(que "recta" | "redondeada" | "ovalada", r (m), ancho, alto, dx, dy, giro, ajuste (0-1)) o None si la silueta no se parece a una mesa"""
    import cv2
    from scipy.optimize import least_squares
    from scipy.spatial import cKDTree
    k = cv2.findContours(M.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
    if not k: return None
    P = max(k, key=len)[:, 0].astype(float); H, W = M.shape; P = P[(P[:, 0] > 2) & (P[:, 1] > 2) & (P[:, 0] < W - 3) & (P[:, 1] < H - 3)]
    if len(P) < 60: return None
    P = P[:: max(1, len(P) // 500)]; T = cKDTree(P); wp, hp = w * px, h * px; x0 = np.array([W / 2, H / 2, wp, hp, 0.0]); lim = np.array([0.12 * px, 0.12 * px, 0.20 * px, 0.20 * px, 0.12]); u = 0.012 * px; R = []
    for oval, f in [(False, 0.0), (False, 0.12), (False, 0.25), (False, 0.4), (False, 0.7), (False, 0.99), (True, None)]:
        r0 = 0.0 if oval else f * min(wp, hp) / 2
        if oval or f == 0.0: fn = lambda x: _lejos(P, x, 0.0, oval); x_ = x0.copy(); lo, hi = x0 - lim, x0 + lim
        else: fn = lambda x: _lejos(P, x[:5], abs(x[5])); x_ = np.append(x0, r0); lo, hi = np.append(x0 - lim, 0.0), np.append(x0 + lim, 0.52 * min(wp, hp) + 1)
        try: q = least_squares(fn, x_, bounds=(lo, hi), loss="cauchy", f_scale=u, max_nfev=80).x
        except Exception: continue
        r = 0.0 if oval or f == 0.0 else float(q[5]); d = np.abs(_lejos(P, q[:5], r, oval)); B, E = _borde_de(q[:5], r, oval); de = (B[:, 0] > 2) & (B[:, 1] > 2) & (B[:, 0] < W - 3) & (B[:, 1] < H - 3); db = T.query(B)[0]
        a1, a2 = float((d < u).mean()), float((db[de] < u).mean()) if de.any() else 0.0; ap = [float((db[(E == k_) & de] < 1.3 * u).mean()) if ((E == k_) & de).any() else 0.0 for k_ in range(4)]; R.append(dict(oval=oval, r=r / px, x=q[:5], ajuste=2 * a1 * a2 / max(1e-6, a1 + a2), esquinas=ap))
    if not R: return None
    b0 = max((q for q in R if not q["oval"] and q["r"] < 0.02), key=lambda q: q["ajuste"], default=None); b = max(R, key=lambda q: q["ajuste"]); a0, e0 = (b0["ajuste"], b0["esquinas"]) if b0 else (0.0, [0.0] * 4)
    forma.vistas = [("óvalo" if q["oval"] else round(q["r"], 3), round(q["ajuste"], 2), [round(v, 1) for v in q["esquinas"]]) for q in R]
    if b["oval"] or b["r"] > 0.03:                                            # esquinas que son redondas y no podrían ser vivas. Un arco grande bien seguido no lo hace una silla que se mete por medio; una esquina viva sí
        re = sum(v > 0.55 and w_ < 0.3 for v, w_ in zip(b["esquinas"], e0)); cl = sum(v > 0.85 and w_ < 0.3 for v, w_ in zip(b["esquinas"], e0)); ok = b["ajuste"] > 0.48 and b["ajuste"] > a0 + 0.02 and (re >= 3 or (b["r"] >= 0.12 and cl >= 2))
        if not ok: b = b0 or b
    if b["ajuste"] < 0.55 and b is b0: return None
    x = b["x"]; r = b["r"]; que = "ovalada" if b["oval"] else "recta" if r < 0.03 else "redondeada"
    return dict(que=que, r=round(0.0 if que == "recta" else float(r), 3), ancho=round(float(x[2]) / px, 3), alto=round(float(x[3]) / px, 3), dx=round(float(x[0] - W / 2) / px, 3), dy=round(-float(x[1] - H / 2) / px, 3), giro=round(-float(x[4]), 4), ajuste=round(float(b["ajuste"]), 3))


def sin_luz(im, M, cuanto=0.9):
    """la luz que cae sobre la tapa (más clara hacia la ventana) fuera, sin tocar lo que es de otro color: en una mesa con su tapete, el blanco y la madera se miran cada uno por su lado y solo se quita lo que cambia poco a poco en los dos → foto en coma flotante"""
    f = im.astype(np.float32); h, w = M.shape; s = max(1, int(min(h, w) / 60)); q, m = f[s // 2::s, s // 2::s], M[s // 2::s, s // 2::s]
    if m.sum() < 200: return f
    Y, X = np.mgrid[:m.shape[0], :m.shape[1]]; x, y = (X[m] / m.shape[1] - 0.5) * 2, (Y[m] / m.shape[0] - 0.5) * 2; P = np.log(np.maximum(q[m], 4)); T = P - P.mean(1, keepdims=True); l = P.mean(1); D = np.c_[l * 1.0, T * 4]
    r = np.random.default_rng(1); C = D[r.choice(len(D), 3, replace=False)]
    for _ in range(12):
        k = ((D[:, None] - C[None]) ** 2).sum(-1).argmin(1); C = np.stack([D[k == j].mean(0) if (k == j).any() else C[j] for j in range(3)])
    A = np.c_[np.eye(3)[k], x, y, x * y, x * x - 0.33, y * y - 0.33]; S = np.zeros((5, 3)); p = np.ones(len(l))
    for c in range(3):
        for _ in range(6): R = A.T @ (A * p[:, None]) + np.diag([1e-3] * 3 + [0.02 * len(l)] * 2 + [0.08 * len(l)] * 3); z = np.linalg.solve(R, A.T @ (P[:, c] * p)); e = np.abs(P[:, c] - A @ z); p = 1 / np.maximum(0.03, e)
        S[:, c] = np.clip(z[3:], -0.5, 0.5); p = np.ones(len(l))
    Y, X = np.mgrid[:h, :w].astype(np.float32); x, y = (X / w - 0.5) * 2, (Y / h - 0.5) * 2; B = np.stack([x, y, x * y, x * x - 0.33, y * y - 0.33], -1) @ S.astype(np.float32); return f * np.exp(-cuanto * B)


def tapar(Z, H, px, ring=0.045):
    """los huecos H (donde había algo encima) con otro trozo de la misma tapa: el que mejor casa con lo que rodea al hueco, y mejor si es de la misma altura de la mesa (así siguen los tablones) → foto o None si alguno no tiene de dónde"""
    import cv2
    Z = Z.astype(np.float32).copy(); h, w = H.shape; g_ = int(ring * px); gordo = ndimage.binary_opening(np.pad(H, g_, mode="edge"), iterations=max(1, int(0.018 * px)))[g_:-g_, g_:-g_]; gordo = ndimage.binary_dilation(gordo, iterations=3) & H; fino = H & ~gordo
    if fino.any(): i = ndimage.distance_transform_edt(H, return_distances=False, return_indices=True); Z[fino] = Z[i[0][fino], i[1][fino]]; H = gordo       # los filos: el color de al lado
    R = Z.copy(); L, n = ndimage.label(H); libre = ~H
    for i, sl in enumerate(ndimage.find_objects(L)):
        q = L[sl] == i + 1
        if q.sum() < 6: continue
        y0, y1, x0, x1 = max(0, sl[0].start - g_), min(h, sl[0].stop + g_), max(0, sl[1].start - g_), min(w, sl[1].stop + g_); K = libre[y0:y1, x0:x1]; T = R[y0:y1, x0:x1]; bh, bw = K.shape
        if bh > 0.8 * h and bw > 0.8 * w: return None
        c = np.pad(np.cumsum(np.cumsum(libre.astype(np.int64), 0), 1), ((1, 0), (1, 0))); S = c[bh:, bw:] - c[:-bh, bw:] - c[bh:, :-bw] + c[:-bh, :-bw]; ok = S >= 0.995 * bh * bw
        if not ok.any() or K.sum() < 20: return None
        d = 2; e = cv2.matchTemplate(cv2.resize(Z.astype(np.float32), None, fx=1 / d, fy=1 / d, interpolation=cv2.INTER_AREA), cv2.resize(T, None, fx=1 / d, fy=1 / d, interpolation=cv2.INTER_AREA), cv2.TM_SQDIFF, mask=cv2.resize(np.repeat(K[..., None], 3, 2).astype(np.float32), None, fx=1 / d, fy=1 / d, interpolation=cv2.INTER_AREA))
        o2 = ok[::d, ::d][:e.shape[0], :e.shape[1]]; e = e[:o2.shape[0], :o2.shape[1]] / max(1.0, 3 * K.sum() / d ** 2); e = e + 6.0 * (np.abs(np.arange(e.shape[0]) * d - y0) / px / 0.1)[:, None]; e = np.where(o2 & np.isfinite(e), e, np.inf); j = np.unravel_index(int(np.argmin(e)), e.shape)
        if not np.isfinite(e[j]): return None
        sy, sx = min(j[0] * d, h - bh), min(j[1] * d, w - bw); s = Z[sy:sy + bh, sx:sx + bw].astype(np.float32); s = s + (T[K].mean(0) - s[K].mean(0));
        hq = np.zeros((bh, bw), bool); hq[sl[0].start - y0:sl[0].stop - y0, sl[1].start - x0:sl[1].stop - x0] = q; a = np.clip(1 - ndimage.distance_transform_edt(~hq) / max(2.0, 0.6 * g_), 0, 1)[..., None]; R[y0:y1, x0:x1] = T * (1 - a) + s * a
    return R


def dibujo(Z, M, px):
    """cuánto dibujo tiene la tapa, ya sin luz: lo que cambia entre uno y diez centímetros (tablones, nudos, puntillas, vetas), en tanto por uno. Una chapa lisa o un laminado, menos de 0,05"""
    l = np.log(np.maximum(Z.astype(np.float32).mean(-1), 6)); m = M.astype(np.float32); f = lambda s: ndimage.gaussian_filter(np.where(M, l, 0), s * px) / np.maximum(ndimage.gaussian_filter(m, s * px), 1e-3); d = (f(0.004) - f(0.05))[ndimage.binary_erosion(M, iterations=max(1, int(0.02 * px)))]
    return float(np.percentile(d, 95) - np.percentile(d, 5)) / 2 if len(d) > 200 else 0.0


def figura(o, w, h, px):
    """los puntos que son tapa en una foto de w × h de su caja: sin las esquinas que no tiene"""
    Y, X = np.mgrid[:h, :w]; P = np.stack([X.ravel(), Y.ravel()], 1).astype(np.float32)
    return (_lejos(P, (w / 2, h / 2, w, h, 0.0), max(1.0, float(o.get("esquina_r") or 0) * px), o.get("tapa_forma") == "ovalada") < -0.5).reshape(h, w)


def foto(cams, o, X=None, tapan=None, minimo=0.085, mira=None):
    """→ dict(img (foto limpia), ancho, alto, dibujo, color) o None si no se ve bien; img=None si es lisa. La foto se deja como es: solo se cambia lo que tiene algo encima (los agujeros de su silueta y lo que dice la nube)"""
    import siluetas
    b = o["caja"]; px = 420; im, V = vista(cams, b, px, 0.0, tapan)
    if V.mean() < 0.80: return None
    h, w = V.shape; F = figura(o, w, h, px); r = 480 / max(h, w); d = 0.12; me = [(q * w, p * h) for q, p in ((0.5, 0.5), (0.25, 0.3), (0.75, 0.7), (0.25, 0.7), (0.75, 0.3))]; S = siluetas.mascaras([im], [(2, 2, w - 3, h - 3)], lado=480, por=1, mas=[me])[0]
    A = ndimage.binary_fill_holes(S) & F; S = ndimage.binary_opening(S, iterations=2); hu = F & ~ndimage.binary_closing(S, iterations=max(1, int(0.006 * px))); c, s = math.cos(b["yaw"]), math.sin(b["yaw"])
    if X is not None:                                                         # y donde la nube dice que casi todo lo que hay está por encima de la tapa
        q = X[:, :2] - [b["cx"], b["cy"]]; u, v = q[:, 0] * c + q[:, 1] * s + b["sx"] / 2, -q[:, 0] * s + q[:, 1] * c + b["sy"] / 2; k = (u > 0) & (u < b["sx"]) & (v > 0) & (v < b["sy"]) & (X[:, 2] > b["z1"] - 0.10) & (X[:, 2] < b["z1"] + 0.5); n = int(0.05 * px); hh, wh = h // n + 1, w // n + 1; z = X[k, 2]; ce = np.clip(((h - v[k] * px) / n).astype(int), 0, hh - 1) * wh + np.clip((u[k] * px / n).astype(int), 0, wh - 1)
        if k.sum() > 200:
            hi, bo = np.histogram(z[z < b["z1"] + 0.06], bins=np.arange(b["z1"] - 0.10, b["z1"] + 0.061, 0.01)); zt = float(bo[int(np.argmax(np.convolve(hi, [1, 1, 1], "same")))]) + 0.005; D = np.c_[np.ones(k.sum()), u[k] - b["sx"] / 2, v[k] - b["sy"] / 2]; pl = np.array([zt, 0.0, 0.0])      # donde está la tapa de verdad, que en la nube puede salir algo inclinada
            for _ in range(5):
                q = np.abs(z - D @ pl) < 0.035
                if q.sum() > 100: pl = np.linalg.solve(D[q].T @ D[q] + np.diag([1e-6, 1.0, 1.0]), D[q].T @ z[q])
            z = z - np.clip(D @ pl, zt - 0.05, zt + 0.05); zt = 0.0
            G = np.bincount(ce[z > zt + 0.05], minlength=hh * wh).reshape(hh, wh); T = np.bincount(ce[np.abs(z - zt) < 0.04], minlength=hh * wh).reshape(hh, wh); L, nl = ndimage.label((G > 4) & (G > 0.7 * (G + T)), np.ones((3, 3)))
            for i in range(1, nl + 1):                                        # lo que llega hasta el borde de la mesa puede ser el respaldo de una silla o el brazo de un sofá: ahí manda la foto
                q = np.kron((L == i).astype(np.uint8), np.ones((n, n), np.uint8))[:h, :w] > 0; hu |= q if not (q & ~ndimage.binary_erosion(F, iterations=int(0.05 * px))).any() else False
    hu |= (im.max(-1) > 250) & (im.min(-1) > 246); hu = ndimage.binary_opening(hu, iterations=max(1, int(0.003 * px))); hu = ndimage.binary_dilation(hu, iterations=int(0.014 * px)); M = V & F & ~hu
    if mira is not None: mira.update(im=im, M=M, V=V, S=S)
    if (M & F).sum() < 0.62 * F.sum(): return None
    Z = sin_luz(im, M); d = dibujo(Z, M, px)
    if d < minimo: return dict(dibujo=d, img=None, Z=Z, M=M, px=px)
    if d > 0.35: return None                                                  # eso no es una tapa: es lo que hay encima (las teclas de un piano, un montón de cosas)
    R = tapar(Z, hu | ~V, px)
    return None if R is None else dict(img=np.clip(R, 0, 250).astype(np.uint8), ancho=w / px, alto=h / px, dibujo=d, tapado=round(float(1 - (M & F).sum() / F.sum()), 3), color=[int(v) for v in np.median(Z[M], 0)])


def medir(o, r):
    """la mesa, del tamaño y en el sitio de su silueta cuando se ve bien (la caja de la nube se lleva un trozo de silla o de mantel)"""
    b = o["caja"]
    if r["que"] == "recta" and r["ajuste"] < 0.75: return False
    if max(abs(r["dx"]), abs(r["dy"])) > 0.12 or not (0.72 * b["sx"] < r["ancho"] < 1.12 * b["sx"] and 0.72 * b["sy"] < r["alto"] < 1.12 * b["sy"]): return False
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); o["_caja_nube"] = dict(b); o["caja"] = dict(b, cx=round(b["cx"] + c * r["dx"] - s * r["dy"], 4), cy=round(b["cy"] + s * r["dx"] + c * r["dy"], 4), sx=r["ancho"], sy=r["alto"], yaw=b["yaw"] + r["giro"]); return True


class _tal_cual:
    """las fotos del móvil sin igualar ni corregir, mientras dure: SAM recorta mejor las de verdad"""
    def __init__(s, cams): s.cams = cams
    def __enter__(s):
        s.a = [(c.dir_fotos, getattr(c, "gan", None)) for c in s.cams]
        for c in s.cams:
            c.libre(); c.dir_fotos = getattr(c, "dir_crudas", c.dir_fotos)
            if hasattr(c, "gan"): c.gan = np.ones(3)
    def __exit__(s, *q):
        for c, (d, g_) in zip(s.cams, s.a):
            c.libre(); c.dir_fotos = d
            if g_ is not None: c.gan = g_


def elegir(R):
    """de lo que dicen todas las siluetas de una mesa, cuál vale: si varias la ven redondeada y casi con el mismo radio, lo es (una silueta que se come una esquina o se sale por un lado casa mejor con un rectángulo); si no, la que mejor ajusta → su número"""
    C = [i for i, r in enumerate(R) if r["que"] != "recta"]
    if len(C) >= max(2, 0.4 * len(R)):
        for q in ("redondeada", "ovalada"):
            L = [i for i in C if R[i]["que"] == q]
            if len(L) < 0.6 * len(C): continue
            m = float(np.median([R[i]["r"] for i in L])); L2 = [i for i in L if abs(R[i]["r"] - m) <= 0.03 + 0.25 * m]; return max(L2 or L, key=lambda i: R[i]["ajuste"])
    L = [i for i, r in enumerate(R) if r["que"] == "recta"] or list(range(len(R))); return max(L, key=lambda i: R[i]["ajuste"])


def poner(t, objs, cams, X=None):
    """o["tapa_forma"] y o["esquina_r"] en las mesas de esquinas redondeadas u ovaladas → cuántas. De cada mesa se piden varias siluetas (con la foto igualada y tal cual, con puntos y sin ellos) y vale la que más se parece a una mesa: con una sola, unas veces cogía la mesa y otras, media cocina"""
    import siluetas
    C, n, dicho = [], 0, []; poner.vistas = []; O = [o for o in objs if o["tipo"] in ("mesa", "mesita") and not o.get("sin_puntos") and o.get("estilo") not in ("redonda", "cristal", "tv_cristal", "puf", "cajonera", "pupitre", "secreter") and not o.get("paneles") and o["caja"]["z1"] >= 0.3 and min(o["caja"]["sx"], o["caja"]["sy"]) >= 0.35]
    if not O: return 0
    def mirar(q):
        for k, o in enumerate(O):
            b = o["caja"]; im, V = vista(cams, b, tapan=g.estorban([z for z in objs if z["caja"]["z1"] > b["z1"] + 0.05], menos=(o,)) if CFG.get("tapan_muebles", True) else None)
            if V.mean() >= 0.55: C.append((k, im, V))
    mirar(0)
    with _tal_cual(cams): mirar(1)
    if not C: return 0
    m = int(0.6 * MARGEN * PX); I = [im for _, im, _ in C]; B = [(m, m, im.shape[1] - m, im.shape[0] - m) for im in I]; dentro = [[(q * im.shape[1], r * im.shape[0]) for q, r in ((0.5, 0.5), (0.3, 0.35), (0.7, 0.65), (0.3, 0.65), (0.7, 0.35))] for im in I]; fuera = [[(4, 4), (im.shape[1] - 5, 4), (4, im.shape[0] - 5), (im.shape[1] - 5, im.shape[0] - 5)] for im in I]; me = {}
    for M3 in (siluetas.mascaras(I, B, lado=480, por=2, menos=fuera, mas=dentro, todas=True), siluetas.mascaras(I, B, lado=480, por=2, todas=True)):
        for (k, im, V), L in zip(C, M3):
            b = O[k]["caja"]
            for M in L:
                if not 0.35 < M.mean() < 0.97: continue
                r = forma(ndimage.binary_fill_holes(ndimage.binary_opening(M, iterations=3)), V, PX, b["sx"], b["sy"])
                if r: me.setdefault(k, []).append((r, im, V, M))
    for k, o in enumerate(O):
        if k not in me: t.log(f"{o.get('nombre')}: no se le ve bien el borde a la tapa"); continue
        r, im, V, M = me[k][elegir([q[0] for q in me[k]])]; mo = medir(o, r); o["_tapa_ajuste"] = r["ajuste"]; poner.vistas.append((o, im, V, M, r)); que = r["que"]
        if que != "recta": o["tapa_forma"] = que; o["esquina_r"] = r["r"]; n += 1
        t.log(f"{o.get('nombre')}: tapa {que}" + (f", esquinas de {100 * r['r']:.0f} cm" if que == "redondeada" else "") + f" (ajusta {r['ajuste']:.2f})" + (f", medida por su borde: {o['caja']['sx']:.2f} × {o['caja']['sy']:.2f} m" if mo else ""))
    return n


def chapa_de_mesa(t, esc, o, r):
    """(31 dic) a los armarios se les buscaba la madera del catálogo que más se parece a la suya, con la veta tan marcada como en la foto; las mesas llevaban todas el mismo roble de relleno, que de cerca parece una cebra (19 de 19 mesas en las rondas 16 y 17)"""
    import catalogo, materiales as ma
    c = np.array(o.get("color_tablero") or o["color"], float)
    if o.get("chapa") or o.get("tablero_que") in ("mantel", "piedra", "blanco", "negra") or not (c[0] >= c[1] >= c[2] and c[0] - c[2] > 0.12 * c[0]): return False
    T, _ = ma.mejores_trozos(np.clip(r["Z"], 0, 255).astype(np.uint8), r["M"], r["px"], lados=(0.35, 0.25, 0.17), n=4)
    if not T: return False
    q = catalogo.elegir(T, r["px"], ("chapa",), color=c)
    if not q: return False
    k = q[0][0]; M = esc.setdefault("materiales", {})
    if f"cat:{k}|h" not in M:
        for v in (True, False): M[f"cat:{k}|{'v' if v else 'h'}"] = catalogo.material(k, vertical=v)
        f = round(catalogo.contraste(T, r["px"], M[f"cat:{k}|h"]), 2)
        for v in "vh": M[f"cat:{k}|{v}"]["contraste"] = f
    o["chapa"] = k; t.log(f"  {o.get('nombre')}: madera de {k} ({q[0][1]:.2f}); vetas al {100 * M[f'cat:{k}|h'].get('contraste', 1.0):.0f} %"); return True


def fotos(t, esc, cams, X=None):
    """después de colocar las cosas pequeñas: o["tapa_foto"] en las mesas cuya tapa tiene dibujo → cuántas"""
    from PIL import Image
    n = 0
    for o in esc["objetos"]:
        b = o["caja"]
        if o["tipo"] not in ("mesa", "mesita") or o.get("sin_puntos") or o.get("tablero_img") or o.get("estilo") in ("cristal", "tv_cristal", "puf", "cajonera", "pupitre", "secreter") or o.get("paneles") or b["z1"] < 0.3 or min(b["sx"], b["sy"]) < 0.4 or o.get("_tapa_ajuste", 0) < (0.48 if o.get("tapa_forma") else 0.6): continue      # si ni la silueta se entiende, está llena de cosas
        try: r = foto(cams, o, X, g.estorban([q for q in esc["objetos"] if q["caja"]["z1"] > b["z1"] + 0.05], menos=(o,)))
        except Exception as e: t.log(f"{o.get('nombre')}: foto de la tapa: {type(e).__name__} {e}"); continue
        if not r: t.log(f"{o.get('nombre')}: la tapa no se ve lo bastante limpia para copiarla"); continue
        if r["img"] is None:
            t.log(f"{o.get('nombre')}: tapa lisa (dibujo {r['dibujo']:.3f})")
            try: chapa_de_mesa(t, esc, o, r)
            except Exception as e: t.log(f"{o.get('nombre')}: chapa de la mesa: {type(e).__name__} {e}")
            continue
        nm = f"tapa_{o['id']}.jpg"; Image.fromarray(r["img"]).save(t.ruta("texturas", nm), quality=93); o["tapa_foto"] = dict(img=nm, ancho=round(r["ancho"], 4), alto=round(r["alto"], 4)); o["color_tablero"] = r["color"]; n += 1; t.log(f"{o.get('nombre')}: su tapa de verdad, con su dibujo ({r['dibujo']:.3f}), color {r['color']}")
    return n


def chillon(c):
    """(26 dic) un color que no es de madera ni de tela sufrida: lima, turquesa, fucsia. Encima de un mueble oscuro son notas adhesivas o un juguete, no la tapa"""
    r, g_, b = [float(v) for v in c[:3]]; m, n = max(r, g_, b), min(r, g_, b)
    if m < 110 or (m - n) < 0.5 * m: return False
    return not (r >= g_ >= b and 0.18 < (r - g_) / max(1.0, r - b) < 0.72)


def madera_en_la_nube(o, X, C, cel=0.08):
    """(25 dic) ¿se ve madera en la tapa, por los puntos que están justo a su altura? Encima hay papeles, un portátil, un mantelito; la madera asoma entre ellos → (color, en qué parte de la tapa con puntos se ve) o None si casi no hay puntos.
    Madera: rojo > verde > azul, con bastante diferencia, y del naranja al amarillo tostado"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; u, v = d @ [c, s], d @ [-s, c]; m = (np.abs(u) < b["sx"] / 2 - 0.03) & (np.abs(v) < b["sy"] / 2 - 0.03) & (np.abs(X[:, 2] - b["z1"]) < 0.035)
    if m.sum() < 250: return None
    z = X[m, 2]; h = np.histogram(z, np.arange(b["z1"] - 0.035, b["z1"] + 0.036, 0.005)); k = float(h[1][int(np.argmax(np.convolve(h[0], [1, 1, 1], "same")))] + 0.0025); q = np.abs(z - k) < 0.013; Q, U, V = C[m][q].astype(float), u[m][q], v[m][q]      # el plano de verdad: lo de encima sobresale
    if len(Q) < 200: return None
    r, g_, a = Q.T; di = np.maximum(1.0, r - a); w = (r > g_) & (g_ > a) & (di > 0.24 * r) & ((r - g_) / di > 0.18) & ((r - g_) / di < 0.68) & (r > 40); ce = ((U + b["sx"] / 2) / cel).astype(int) * 1000 + ((V + b["sy"] / 2) / cel).astype(int)
    t, i = np.unique(ce, return_inverse=True); n = np.bincount(i); nw = np.bincount(i, w.astype(float)); parte = float(((nw >= 2) & (nw > 0.4 * n)).sum() / max(1, len(t)))
    if w.sum() < 100: return [0, 0, 0], round(parte, 2)
    l = Q[w].mean(1); f = (l > np.percentile(l, 25)) & (l < np.percentile(l, 85)); return [int(x) for x in np.median(Q[w][f], 0)], round(parte, 2)


def color_de_madera(o, X, C, madera, era_cristal=False):
    """el color de la tapa si se le ve la madera y lo que hay apuntado no lo es: la mesa de despacho llena de papeles salía blanca, y las que brillan tanto que parecían de cristal se quedaban con el color del cristal (una de pino, blanca; una de caoba, verdosa) → color o None"""
    r = madera_en_la_nube(o, X, C)
    if r is None or max(r[0]) < 30: return None
    a = [float(v) for v in (o.get("color_tablero") or o["color"])[:3]]; sat = (max(a) - min(a)) / max(1.0, max(a)); su = (r[0][0] - r[0][2]) / r[0][0]
    if era_cristal and a[0] > a[1] > a[2] and sat > 0.35 and sum(r[0]) > 1.35 * sum(a): return None      # (1 ene) ya tenía color de madera oscura: lo más claro que se ve encima es el camino de mesa (41126494)
    if era_cristal: return r[0] if r[1] >= 0.12 and su > 0.30 else None
    if madera > 0.35 and r[1] >= 0.22 and sat < 0.22 and max(a) > 120: return r[0]
    return r[0] if papeles_azulados(a, o.get("color")) and r[1] >= 0.12 and su > 0.30 else None


def papeles_azulados(a, cuerpo):
    """(31 dic) el tablero sale azul muy clarito y el mueble es de madera: son papeles blancos con la luz de la ventana (48018872, un escritorio de roble que salía celeste)"""
    c = [float(v) for v in (cuerpo or [0, 0, 0])[:3]]; return a[2] >= a[1] >= a[0] and a[2] > 200 and (a[2] - a[0]) < 0.36 * a[2] and c[0] > c[1] > c[2] and c[0] - c[2] > 0.32 * c[0] and c[0] > 70


def _vistas_de_la_tapa(o, cams, tope=90):
    """el color mediano de la tapa en cada foto donde se ve de verdad → [(r, g, b)]"""
    b = o["caja"]; c, s = np.cos(b["yaw"]), np.sin(b["yaw"]); P = np.array([[b["cx"] + c * x - s * y, b["cy"] + s * x + c * y, b["z1"]] for x in np.linspace(-.42, .42, 17) * b["sx"] for y in np.linspace(-.42, .42, 13) * b["sy"]]); V = []
    for k in cams[::max(1, len(cams) // tope)]:
        u, v, z = k.proyectar(P); D = k.profundidad(); ok = (z > .3) & (u > 2) & (u < k.w - 3) & (v > 2) & (v < k.h - 3)
        if D is None or ok.sum() < 30: k.libre(); continue
        i = np.where(ok)[0]; e = D[(v[i] * D.shape[0] / k.h).astype(int), (u[i] * D.shape[1] / k.w).astype(int)]; i = i[(e > 0) & (np.abs(e - z[i]) < .04 + .01 * z[i])]
        if len(i) >= 25: V.append(np.median(k.imagen()[v[i].astype(int), u[i].astype(int)].astype(float), 0))
        k.libre()
    return V


def color_sin_reflejo(V):
    """(30 dic) una mesa de madera oscura barnizada, junto al ventanal: en unas fotos se ve marrón y en otras gris azulado, que es el cielo reflejado; salía clara. El tono lo dice: si en las vistas oscuras es de madera y en general ha perdido el color, manda el de las oscuras → color o None.
    (Por lo claras que son las fotos no vale: habría oscurecido una mesilla y un escritorio blancos)"""
    if len(V) < 8: return None
    V = np.asarray(V, float); j = np.argsort(V.mean(1)); a, m = np.median(V[j[:max(2, len(j) // 4)]], 0), np.median(V, 0); sa = lambda c: (max(c) - min(c)) / max(1.0, max(c))
    if not (a[0] > a[1] > a[2] and sa(a) > 0.38 and a.mean() > 15): return None
    return [int(v) for v in a] if m.mean() > 1.5 * a.mean() and (sa(m) < 0.6 * sa(a) or m[2] >= m[0]) else None


QUE_MESA = {"negra": ["a black lacquered table", "a shiny black coffee table"], "oscura": ["a dark brown wooden table", "a walnut table"], "media": ["an oak wooden table", "a pine table"], "blanca": ["a white table"], "cristal": ["a glass table"], "piedra": ["a marble table"], "mantel": ["a table covered with a tablecloth"]}


def es_lacada_negra(o, cams, X=None, notas=None):
    """(31 dic) una mesa baja negra y brillante, vista desde arriba, es el reflejo de la ventana: salía con la tapa de madera. En 38 mesas de 21 casas solo tres pasan las tres cosas (brilla, patas oscuras, «negra» por encima de 0,5), y las tres son negras"""
    if o["tipo"] not in ("mesa", "mesita") or not o.get("brilla") or o.get("mantel") or not o.get("color_patas") or np.mean(o["color_patas"]) > 62 or np.mean(o.get("color_tablero") or o["color"]) > 165: return False
    if notas is None:
        import plantas, verificador
        F = [f[0] for f in verificador.recortes(cams, o, X, n=5)]; notas = plantas._notas(verificador._siglip(), F, QUE_MESA) if F else None
    return bool(notas) and notas["negra"] >= 0.5


def sin_reflejo(t, objs, cams, X=None):
    """→ cuántas mesas cambian de color"""
    from PIL import Image
    n = 0
    for o in objs:
        if X is not None and es_lacada_negra(o, cams, X): t.log(f"{o.get('nombre')}: lacada en negro; {o.get('color_tablero')} era el reflejo"); o.pop("tapa_foto", None); o.update(color=[30, 29, 28], color_tablero=[30, 29, 28], madera=False, tablero_que="negra", patas_que="negras", color_patas=[28, 27, 27]); n += 1; continue
        if o["tipo"] not in ("mesa", "mesita") or o.get("mantel") or o.get("estilo") == "cristal": continue
        c = color_sin_reflejo(_vistas_de_la_tapa(o, cams)); a = np.array(o.get("color_tablero") or o["color"], float)
        if not c or a.mean() < 1.15 * np.mean(c): continue
        k = np.array(c, float) / np.maximum(1, a); q = o.get("tapa_foto")
        if q:
            r = t.ruta("texturas", q["img"]); Image.fromarray(np.clip(np.asarray(Image.open(r).convert("RGB")).astype(float) * k, 0, 250).astype(np.uint8)).save(r, quality=93)
        t.log(f"{o.get('nombre')}: su tapa brilla, y {[int(v) for v in a]} era el reflejo de la ventana: {c}"); o["color_tablero"] = c; n += 1
        if np.mean(o["color"]) > 1.15 * np.mean(c): o["color"] = list(c)
    return n
