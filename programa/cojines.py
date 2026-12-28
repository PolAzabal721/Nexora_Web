# (24 dic) Los cojines de verdad: se buscan en las mejores fotos de cada sofá y se ponen donde están, con su tamaño, su color y su estampado (antes se ponían tres inventados con colores de la tela).
import math, os
import numpy as np
from PIL import Image
import geometria as g
import verificador as ve
from comun import CFG

PROF = 0.30                                                                   # a qué distancia del fondo del sofá está, más o menos, la cara de los cojines


def ejes(o):
    """en planta: centro, eje a lo largo, eje hacia delante (de donde se sienta uno hacia la habitación), medio largo y medio fondo"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); sg = o.get("respaldo", 1); return np.array([b["cx"], b["cy"]]), np.array([c, s]), np.array([s, -c]) * sg, b["sx"] / 2, b["sy"] / 2


def mejores_vistas(cams, o, X, n=3):
    """fotos donde el respaldo del sofá sale de frente, grande y despejado"""
    c0, ex, ad, L, F = ejes(o); b = o["caja"]; zc = b["z0"] + 0.72 * (b["z1"] - b["z0"]); pl = c0 - ad * (F - PROF); Q = np.array([[*(pl + ex * u), z] for u in np.linspace(-0.85 * L, 0.85 * L, 9) for z in (zc - 0.14, zc, zc + 0.12)]); V = []
    for i, c in enumerate(cams):
        d = c.C[:2] - pl; r = float(np.hypot(*d))
        if not 0.7 < r < 5.0 or d @ ad / r < 0.35: continue
        u, v, z = c.proyectar(Q); k = (z > 0) & (u > 4) & (v > 4) & (u < c.w - 4) & (v < c.h - 4)
        if k.mean() < 0.45: continue
        V.append((float(k.mean()) * (d @ ad / r) * min(1.0, 1.8 / r), i))
    out = []
    for s, i in sorted(V, reverse=True)[:24]:
        ok = g.visibles(cams[i], Q, margen=0.25, tol=0.12)[0].mean(); cams[i].libre()
        if ok > 0.35 and all(abs(i - j) > max(4, len(cams) // 30) for _, j in out): out.append((s * ok, i))
        if len(out) == n: break
    return [i for _, i in sorted(out, reverse=True)]


def al_plano(c, px, pl, ad):
    """el punto de la foto (px) llevado al plano vertical de los cojines → punto 3D, o None"""
    A = np.linalg.inv(np.asarray(c.R)); d = A @ np.array([(px[0] - c.cx) / c.fx, (px[1] - c.cy) / c.fy, 1.0]); k = d[:2] @ ad
    if abs(k) < 1e-6: return None
    t = ((pl - c.C[:2]) @ ad) / k; return c.C + d * t if t > 0 else None


def buscar(t, o, cams, X, detectar):
    """→ lista de cojines [dict(u, z, w, h, voto, color, foto=imagen)] u a lo largo del sofá desde su centro, o None si no se ha podido mirar"""
    I = mejores_vistas(cams, o, X)
    if not I: return None
    c0, ex, ad, L, F = ejes(o); b = o["caja"]; pl = c0 - ad * (F - PROF); alto = b["z1"] - b["z0"]; T = []; vistos = np.zeros(20)
    for orden, i in enumerate(I):
        c = cams[i]; E = ve.superficie(dict(b, z1=b["z1"] + 0.15)); u, v, z = c.proyectar(E); q = z > 0.1; k = ve.giro(c); im = np.rot90(np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")), k); H, W = im.shape[:2]
        r = ve.girar_caja((max(0, u[q].min()), max(0, v[q].min()), min(c.w, u[q].max()), min(c.h, v[q].max())), c.w, c.h, k); m = 0.06 * max(r[2] - r[0], r[3] - r[1]); r = [int(max(0, r[0] - m)), int(max(0, r[1] - m)), int(min(W, r[2] + m)), int(min(H, r[3] + m))]
        if min(r[2] - r[0], r[3] - r[1]) < 60: continue
        f = Image.fromarray(im[r[1]:r[3], r[0]:r[2]].copy()); w_, h_ = f.size; f2 = f.resize((w_ * 2, h_ * 2), Image.BICUBIC) if max(w_, h_) < 500 else f; D = []
        for et, s, u0, u1, v0, v1 in sorted(detectar(f2, ("cushion. throw pillow.", "pillow. cushion on a sofa.")), key=lambda q: -q[1]):
            if "cushion" not in et and "pillow" not in et: continue
            a = (r[0] + u0 * w_, r[1] + (1 - v1) * h_, r[0] + u1 * w_, r[1] + (1 - v0) * h_); P = [al_plano(c, desgirar(px, c.w, c.h, k), pl, ad) for px in (((a[0] + a[2]) / 2, (a[1] + a[3]) / 2), (a[0], (a[1] + a[3]) / 2), (a[2], (a[1] + a[3]) / 2))]
            if any(p is None for p in P): continue
            uc, zc = float((P[0][:2] - c0) @ ex), float(P[0][2]); an = float(np.hypot(*(P[1][:2] - P[2][:2])))
            if not 0.18 < an < 0.80 or abs(uc) > L + 0.12 or not b["z0"] + 0.45 * alto < zc < b["z1"] + 0.22: continue   # (los del asiento quedan más abajo, y el sofá entero es más ancho)
            if any(max(0, min(a[2], z_[2]) - max(a[0], z_[0])) * max(0, min(a[3], z_[3]) - max(a[1], z_[1])) > 0.62 * min((a[2] - a[0]) * (a[3] - a[1]), (z_[2] - z_[0]) * (z_[3] - z_[1])) for z_, *_ in D): continue
            D.append((a, s, uc, zc, an))
        for a, s, uc, zc, an in D:
            z_ = im[int(a[1] + 0.2 * (a[3] - a[1])):int(a[3] - 0.2 * (a[3] - a[1])), int(a[0] + 0.2 * (a[2] - a[0])):int(a[2] - 0.2 * (a[2] - a[0]))]
            if z_.shape[0] < 12 or z_.shape[1] < 12: continue
            m_ = 0.18 * max(a[2] - a[0], a[3] - a[1]); q_ = [int(max(0, a[0] - m_)), int(max(0, a[1] - m_)), int(min(W, a[2] + m_)), int(min(H, a[3] + m_))]; gan = np.array(getattr(c, "gan", np.ones(3)), float); T.append(dict(entero=np.ascontiguousarray(im[q_[1]:q_[3], q_[0]:q_[2]]), caja=(a[0] - q_[0], a[1] - q_[1], a[2] - q_[0], a[3] - q_[1]), gan=gan, u=float(np.clip(uc, -L + 0.12, L - 0.12)), z=zc, w=float(np.clip(0.88 * an, 0.34, 0.52)), voto=float(s), vista=orden, color=[int(v_) for v_ in np.clip(np.median(z_.reshape(-1, 3), 0) * gan, 0, 255)], foto=z_, lado=min(z_.shape[:2])))
    C = []
    for q in sorted(T, key=lambda q: -(q["voto"] * (1.0 if q["vista"] == 0 else 0.8) * min(1.0, q["lado"] / 60))):   # el mismo cojín en varias fotos: la mejor
        if not any(abs(q["u"] - z["u"]) < 0.42 * min(q["w"], z["w"]) + (0.10 if q["vista"] != z["vista"] else 0.0) for z in C): C.append(q)
    if len(I) > 1: C = [q for q in C if q["voto"] > 0.36 or any(z is not q and z["vista"] != q["vista"] and abs(z["u"] - q["u"]) < 0.25 for z in T)]
    return sorted(C, key=lambda q: q["u"])[:9]


def desgirar(p, w, h, k):
    """de la foto puesta derecha (np.rot90 k veces) al píxel de la foto original w × h"""
    x, y = p; W, H = (w, h) if k % 2 == 0 else (h, w)
    for _ in range(k): x, y = H - y, x; W, H = H, W                           # deshace un np.rot90 cada vez
    return x, y


def del_sofa(c, s):
    """¿es del mismo color que el sofá? (mismo tono y casi la misma claridad)"""
    c, s = np.array(c[:3], float) + 6, np.array(s[:3], float) + 6; return bool(np.abs(c / c.sum() - s / s.sum()).max() < 0.022 and 0.62 < c.sum() / s.sum() < 1.45)


DIBUJO = {"liso": ["a plain cushion in one solid color", "a plain velvet cushion", "a smooth leather cushion"], "dibujo": ["a cushion with a printed pattern", "a floral cushion", "a tartan plaid cushion", "a cushion with geometric lines", "an embroidered cushion", "a striped cushion"],
          "entero": ["a Union Jack flag cushion", "a cushion with a flag printed on it", "a cushion with a picture of an animal in the middle", "a cushion with big letters written on it"]}


def al_sofa(c, k, X, ex, ad, c0, r):
    """(26 dic) de un punto del recorte r (x0, y0, x1, y1) de la foto puesta derecha a (u, z) en el plano del cojín: la homografía, o None"""
    import cv2
    x0, y0, x1, y1 = r; E = [al_plano(c, desgirar(q, c.w, c.h, k), np.asarray(X, float)[:2], ad) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    if any(q is None for q in E): return None
    return cv2.getPerspectiveTransform(np.array([[0, 0], [x1 - x0, 0], [x1 - x0, y1 - y0], [0, y1 - y0]], np.float32), np.array([[float((q[:2] - c0) @ ex), float(q[2])] for q in E], np.float32))


def postura(Q, H):
    """(26 dic) lo que mide de verdad y cuánto está ladeado, por sus cuatro puntas: el recuadro de uno puesto de pico es una vez y media el cojín → (ancho, alto, giro en grados) o None"""
    P = np.c_[np.asarray(Q, float), np.ones(4)] @ np.asarray(H, float).T
    if np.abs(P[:, 2]).min() < 1e-6: return None
    P = P[:, :2] / P[:, 2:]; a, b = (P[1] - P[0] + P[2] - P[3]) / 2, (P[0] - P[3] + P[1] - P[2]) / 2; a = a if a[0] >= 0 else -a; an, al, g_ = float(np.hypot(*a)), float(np.hypot(*b)), math.degrees(math.atan2(a[1], a[0]))
    if al > 1.25 * an and abs(g_) > 30: an, al, g_ = al, an, g_ - 90 * np.sign(g_)      # uno riñonero, de pico: lo largo es su ancho
    return (an, al, float(g_)) if 0.24 < an < 0.75 and 0.18 < al < 0.75 and abs(g_) <= 50 else None


def esquinas(M):
    """las cuatro puntas de la silueta (arriba izquierda y derecha, abajo derecha e izquierda) y qué parte de lo que encierran es cojín. Con el rectángulo que la envuelve, uno visto un poco de lado metía el sofá en la foto"""
    import cv2
    from scipy import ndimage
    et, k = ndimage.label(M); M = et == 1 + int(np.argmax(ndimage.sum(M, et, range(1, k + 1)))) if k > 1 else M; c, _ = cv2.findContours(ndimage.binary_fill_holes(M).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); P = np.concatenate(c)[:, 0].astype(np.float32)
    (cx, cy), (a, b), g_ = cv2.minAreaRect(P); r = math.radians(g_); u, v = np.array([math.cos(r), math.sin(r)]), np.array([-math.sin(r), math.cos(r)]); d = P - [cx, cy]; X, Y = d @ u / max(1.0, a), d @ v / max(1.0, b); Q = np.array([P[int(np.argmax(sx * X + sy * Y))] for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], np.float32)
    s = Q[np.argsort(Q[:, 1])]; ar, ab = s[:2][np.argsort(s[:2, 0])], s[2:][np.argsort(s[2:, 0])]; Q = np.array([ar[0], ar[1], ab[1], ab[0]], np.float32); return Q, float(M.sum() / max(1.0, abs(cv2.contourArea(Q)))), M


def enderezar(im, M, lado=256, dentro=0.045):
    """(25 dic) un cojín con una bandera, un animal o una frase: el dibujo es uno solo y va entero, no un trozo repetido. Su silueta, puesta recta por sus cuatro puntas → (imagen, alto entre ancho)"""
    import cv2
    from scipy import ndimage
    Q, _, M = esquinas(M); an, al = (np.linalg.norm(Q[1] - Q[0]) + np.linalg.norm(Q[2] - Q[3])) / 2, (np.linalg.norm(Q[3] - Q[0]) + np.linalg.norm(Q[2] - Q[1])) / 2; ij = ndimage.distance_transform_edt(~M, return_distances=False, return_indices=True); z = im[tuple(ij)]; Q = Q + (Q.mean(0) - Q) * 2 * dentro      # un pelo hacia dentro: entre punta y punta el canto se mete
    H = cv2.getPerspectiveTransform(Q.astype(np.float32), np.array([[0, 0], [lado, 0], [lado, lado], [0, lado]], np.float32)); return cv2.warpPerspective(z, H, (lado, lado), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), float(al / max(1.0, an))


def se_ve_entero(M, caja, minimo=0.84):
    """¿es la silueta de un cojín entero, sin otro que lo tape? De una pieza, llena lo que encierran sus cuatro puntas, no es una tira y no toca el borde de la foto"""
    from scipy import ndimage
    et, k = ndimage.label(M)
    if not k or M.sum() < 100: return False
    t = ndimage.sum(M, et, range(1, k + 1)); Q, lleno, _ = esquinas(M); a, b = np.linalg.norm(Q[1] - Q[0]), np.linalg.norm(Q[3] - Q[0]); c, d = np.linalg.norm(Q[2] - Q[3]), np.linalg.norm(Q[2] - Q[1]); h, w = M.shape; x0, y0, x1, y1 = caja; ys, xs = np.where(M)
    if xs.max() - xs.min() < 0.84 * (x1 - x0) or ys.max() - ys.min() < 0.84 * (y1 - y0): return False      # el recuadro es más grande que lo que asoma: algo lo tapa
    return bool(t.max() > 0.9 * t.sum() and minimo < lleno < 1.30 and min(a, b, c, d) > 0.40 * max(a, b, c, d) and 0.62 < a / max(1, c) < 1.6 and 0.62 < b / max(1, d) < 1.6 and min(x0, y0, w - x1, h - y1) >= 1)


def tela(q, notas=None, silueta=None):
    """(25 dic) la foto del cojín cogía también el de al lado, el sofá o la pared, y las arrugas de verdad se pegaban encima de las del modelo: un cojín verde liso salía como un trapo colgado. Ahora, su silueta: si es liso, su color y nada más; si tiene dibujo,
    el trozo más grande que es solo suyo, sin sombras y a su tamaño (lo que falta, en espejo). q: lo que dio buscar() → (color, imagen de 256 × 256 o None, probabilidad de que tenga dibujo)"""
    from camas import mayor_rectangulo
    from scipy import ndimage
    im, (x0, y0, x1, y1) = q["entero"], q["caja"]; h, w = im.shape[:2]
    if silueta is None:
        import telas
        silueta = telas.silueta
    try: M = silueta(im, (x0, y0, x1, y1))
    except Exception: M = np.zeros((h, w), bool)
    C = np.zeros((h, w), bool); C[int(max(0, y0)):int(y1) + 1, int(max(0, x0)):int(x1) + 1] = True; M = M & C; a = (x1 - x0) * (y1 - y0)
    if M.sum() < 0.25 * a or M.sum() < 150: M = np.zeros((h, w), bool); dx, dy = 0.24 * (x1 - x0), 0.24 * (y1 - y0); M[int(y0 + dy):int(y1 - dy) + 1, int(x0 + dx):int(x1 - dx) + 1] = True
    en_ = CFG.get("cojin_de_frente", True) and se_ve_entero(M, (x0, y0, x1, y1))
    if en_: Q_ = esquinas(M)[0]; q["alto_ancho"] = float((np.linalg.norm(Q_[3] - Q_[0]) + np.linalg.norm(Q_[2] - Q_[1])) / max(1.0, np.linalg.norm(Q_[1] - Q_[0]) + np.linalg.norm(Q_[2] - Q_[3])))      # (26 dic) uno riñonero no es cuadrado, sea liso o con dibujo
    if en_ and q.get("plano") is not None: q["postura"] = postura(Q_, q["plano"])
    E = ndimage.binary_erosion(M, iterations=max(1, int(0.03 * min(x1 - x0, y1 - y0)))); E = E if E.sum() > 100 else M; P = im[E].astype(float); s = P.sum(1); P = P[(s >= np.percentile(s, 25)) & (s <= np.percentile(s, 88))]; col = [int(v) for v in np.clip(np.median(P, 0) * q.get("gan", np.ones(3)), 0, 255)]
    if notas is None:
        import plantas
        ys, xs = np.where(M); z = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; notas = plantas._notas(ve._siglip(), [Image.fromarray(np.ascontiguousarray(z))], DIBUJO)
    if notas.get("entero", 0) > max(0.45, notas["dibujo"]) and min(x1 - x0, y1 - y0) >= 28 and se_ve_entero(M, (x0, y0, x1, y1)) or en_ and notas["dibujo"] >= 0.6 and min(x1 - x0, y1 - y0) >= 44:      # (26 dic) con dibujo y a la vista entero: tal cual es, puesto recto. Un trozo repetido en espejo hacía de un damasco una mancha
        Z, r = enderezar(im, M); A = np.log(Z.astype(np.float32) + 8); L = ndimage.gaussian_filter(A.mean(-1), 60, mode="nearest"); q["alto_ancho"] = r; return col, Image.fromarray(np.clip((np.exp(A - 0.7 * (L - np.median(L))[..., None]) - 8) * q.get("gan", np.ones(3)), 0, 255).astype(np.uint8)), max(notas.get("entero", 0), notas["dibujo"])
    if notas["dibujo"] < 0.6 or min(x1 - x0, y1 - y0) < 40: return col, None, notas["dibujo"]
    n = max(1, int(min(x1 - x0, y1 - y0) / 90)); f0, f1, c0, c1 = (n * v for v in mayor_rectangulo(E[::n, ::n]))
    if min(f1 - f0, c1 - c0) < 0.3 * min(x1 - x0, y1 - y0): return col, None, notas["dibujo"]
    A = np.log(im.astype(np.float32) + 8); L = A.mean(-1); m = E.astype(np.float32); sg = 0.22 * min(x1 - x0, y1 - y0); S = ndimage.gaussian_filter(L * m, sg) / np.maximum(ndimage.gaussian_filter(m, sg), 1e-3); T = np.clip((np.exp((A - S[..., None] + np.median(S[E]))[f0:f1, c0:c1]) - 8) * q.get("gan", np.ones(3)), 0, 255).astype(np.uint8)      # sin lo que cambia despacio, que es luz
    lado = max(x1 - x0, y1 - y0); k = 256 / lado; T = Image.fromarray(T); T = T.resize((max(8, round(T.width * k)), max(8, round(T.height * k))), Image.LANCZOS); Z = Image.new("RGB", (256, 256)); X0, Y0 = round((c0 - x0) * k), round((f0 - y0) * k)
    for i in range(-(256 // T.width) - 2, 256 // T.width + 3):
        for j in range(-(256 // T.height) - 2, 256 // T.height + 3): z = T if i % 2 == 0 else T.transpose(Image.FLIP_LEFT_RIGHT); z = z if j % 2 == 0 else z.transpose(Image.FLIP_TOP_BOTTOM); Z.paste(z, (X0 + i * T.width, Y0 + j * T.height))
    return col, Z, notas["dibujo"]


_SEG = {}


def seguidos(t, o, cams, grupos=None):
    """(25 dic) los cojines, seguidos de foto en foto (menudo.py): el mismo visto diez veces es uno, y está a dos o tres centímetros de donde está. De tres fotos salían uno o dos de cinco → lista como la de buscar(), o None si no se ha mirado"""
    if grupos is None:
        import menudo
        k = (str(getattr(t, "dir", id(t))), len(cams))
        if k not in _SEG: _SEG.clear(); _SEG[k] = menudo.agrupar(cams, menudo.mirar(t, cams), clases={"pillow"})
        grupos = _SEG[k]
    c0, ex, ad, L, F = ejes(o); b = o["caja"]; alto = b["z1"] - b["z0"]; C = []
    for G in grupos:
        if G["veces"] < 3 or G["voto"] < 0.40 or G["veces"] / max(G["veces"], G["vistas"], 1) < 0.18: continue
        d = G["X"][:2] - c0; u, f, z = float(d @ ex), float(d @ ad), float(G["X"][2])
        if abs(u) > L + 0.08 or not -F - 0.12 < f < F + 0.22 or not b["z0"] + 0.40 * alto < z < b["z1"] + 0.24: continue
        V = []
        for q in G["L"]:
            c = cams[q["foto"]]; w = c.C[:2] - G["X"][:2]; r = float(np.hypot(*w)); fr = float(w @ ad) / max(0.2, r)
            if fr > 0.25: V.append((q["valor"] * fr * (0.3 if q["corte"] else 1.0), q["an"] * float(c.proyectar(G["X"][None])[2][0]) / c.fx, q, fr))
        if not V: continue
        V.sort(key=lambda x: -x[0]); an = float(np.median([x[1] for x in V[:5]])); q = V[0][2]; c = cams[q["foto"]]
        if not 0.20 < an < 0.85: continue
        k = ve.giro(c); im = np.rot90(c.imagen(), k); H, W = im.shape[:2]; a = q["a"]; m_ = 0.18 * max(q["an"], q["al"]); q_ = [int(max(0, a[0] - m_)), int(max(0, a[1] - m_)), int(min(W, a[2] + m_)), int(min(H, a[3] + m_))]; gan = np.array(getattr(c, "gan", np.ones(3)), float); z_ = np.ascontiguousarray(im[int(a[1] + 0.2 * q["al"]):int(a[3] - 0.2 * q["al"]) + 1, int(a[0] + 0.2 * q["an"]):int(a[2] - 0.2 * q["an"]) + 1]); en = np.ascontiguousarray(im[q_[1]:q_[3], q_[0]:q_[2]]); c.libre()
        if min(z_.shape[:2]) < 6: continue
        C.append(dict(entero=en, caja=(a[0] - q_[0], a[1] - q_[1], a[2] - q_[0], a[3] - q_[1]), gan=gan, u=float(np.clip(u, -L + 0.12, L - 0.12)), z=z, w=float(np.clip(0.95 * an, 0.30, 0.62)), voto=float(G["voto"]), vista=0, color=[int(v_) for v_ in np.clip(np.median(z_.reshape(-1, 3), 0) * gan, 0, 255)], foto=z_, lado=min(z_.shape[:2]), veces=int(G["veces"]), fondo=f, plano=al_sofa(c, k, G["X"], ex, ad, c0, q_) if CFG.get("cojin_ladeado", True) else None))
    b_ = []
    for q in sorted(C, key=lambda q: -q["voto"] * min(8, q["veces"])):
        if del_sofa(q["color"], (o.get("colores") or [o["color"]])[0]) and (q["w"] > 0.50 or q["voto"] < 0.80) or q["w"] > 0.56 and q["voto"] < 0.75: continue      # del color del sofá, o tan ancho como una plaza y con pocos votos: es su respaldo
        if any(abs(z["u"] - q["u"]) < (0.55 if max(abs(x - y) for x, y in zip(z["color"], q["color"])) < 45 else 0.22) * min(z["w"], q["w"]) and abs(z["z"] - q["z"]) < 0.22 for z in b_): continue      # el mismo, que en unas fotos llevaba otro recuadro
        b_.append(q)
    return sorted(b_, key=lambda q: q["u"])[:9]


def capas(L, F):
    """(26 dic) el que en las fotos está más hacia delante tapa al otro: «capa» de cada cojín, 0 el que toca el respaldo. F: cuánto está cada uno hacia delante, en metros"""
    for i in np.argsort(F): L[i]["capa"] = max([L[j]["capa"] + 1 for j in range(len(L)) if "capa" in L[j] and j != i and F[i] - F[j] > 0.02 and abs(L[i]["u"] - L[j]["u"]) < 0.42 * (L[i]["w"] + L[j]["w"])], default=0)


def poner(t, objs, cams, X, detectar):
    for o in objs:
        if o["tipo"] not in ("sofa", "sillon") or len(o.get("partes") or []) > 1 and not o.get("sofa_estilo"): continue
        import sofas
        C = None
        if CFG.get("cojines_seguidos", True) and CFG.get("menudo", True):
            try: C = seguidos(t, sofas.cuerpo(o), cams)
            except Exception as e_: t.log(f"cojines seguidos: {type(e_).__name__} {e_}")
        if C is None: C = buscar(t, sofas.cuerpo(o), cams, X, detectar)       # (24 dic) con chaise longue, los cojines siguen estando en el respaldo
        if C is None: continue
        if o.get("material") == "piel": C = [q for q in C if q["voto"] > 0.6 or max(abs(a - b) for a, b in zip(q["color"], o["color"])) > 36 or abs((q["color"][0] - q["color"][2]) - (o["color"][0] - o["color"][2])) > 18]      # (24 dic) en un sofá de piel, el «cojín» de su mismo color es su propio respaldo
        else: C = [q for q in C if q["voto"] > 0.6 or not del_sofa(q["color"], (o.get("colores") or [o["color"]])[0])]      # (de tela, lo mismo: tres «cojines» grises en un sofá gris eran sus tres respaldos)
        o["cojines"] = []
        for k, q in enumerate(C):
            d = dict(u=round(q["u"], 3), w=round(q["w"], 3), color=q["color"]); di = -1.0
            if CFG.get("cojin_silueta", True):
                try:
                    d["color"], im_, di = tela(q)
                    if im_ is not None: d["img"] = f"obj{o['id']}_cojin{k}.jpg"; im_.save(t.ruta("texturas", d["img"]), quality=93)
                except Exception as e_: t.log(f"cojín: {e_}")
                q["color"], q["dibujo"] = d["color"], di
                if q.get("alto_ancho", 1.0) < 0.80: d["h"] = round(float(np.clip(q["alto_ancho"], 0.45, 1.0) * d["w"]), 3)      # apaisado
                if q.get("postura"):                                          # (26 dic) con sus cuatro puntas: lo que mide y cómo está de ladeado
                    an, al, gi = q["postura"]; an, al = ((an * al) ** 0.5,) * 2 if 0.80 < al / an < 1.25 else (an, al); d["w"], d["h"], d["giro"] = round(float(np.clip(an, 0.28, 0.66)), 3), round(float(np.clip(al, 0.22, 0.66)), 3), round(gi, 1)
            if di < 0 and q["lado"] >= 28 and CFG.get("cojin_con_foto", True): d["img"] = f"obj{o['id']}_cojin{k}.jpg"; Image.fromarray(np.ascontiguousarray(q["foto"])).resize((256, 256), Image.LANCZOS).save(t.ruta("texturas", d["img"]), quality=93)
            o["cojines"].append(d)
        if CFG.get("cojin_ladeado", True) and all("fondo" in q for q in C): capas(o["cojines"], [q["fondo"] for q in C])
        t.log(f"{o.get('nombre')}: {len(C)} cojines de verdad " + ", ".join(f"{q['u']:+.2f} m {q['color']} ({q['voto']:.2f}{'; con dibujo' if q.get('dibujo', 0) > 0.6 else ''})" for q in C))
