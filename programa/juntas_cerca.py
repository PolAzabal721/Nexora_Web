"""(25 dic) Cómo es de verdad la junta de las baldosas: cuánto destaca y qué grueso tiene. Se sacaba de la planta entera, cosida de muchas fotos: ahí las juntas de unas y otras no caen en el mismo sitio y se emborronan, y un suelo de barro
con juntas claras de un dedo salía con una rayita del color del barro. Aquí se mira en cada foto por separado, enderezada con las piezas a escuadra: se juntan los perfiles de muchas juntas y se suma todo lo que se apartan del color de la pieza
(eso no lo cambia que la foto esté algo borrosa), y con el grueso sale el color que tiene la junta."""
import math
import numpy as np
from scipy import ndimage

PX = 500
LADO = 1.6


def recorte(c, cen, giro, li, B, px_li, lado=LADO, px=PX):
    """el suelo alrededor de cen (m), con los ejes de las baldosas, en la foto de la cámara c → (foto, lo que es suelo a la vista) o None. li: dónde está el suelo despejado, en la planta de B a px_li puntos por metro"""
    import cv2
    n = int(lado * px); s = 16; k = np.arange(0, n + s, s); Y, X = np.meshgrid(k, k, indexing="ij"); u, v = (X / px - lado / 2).ravel(), (lado / 2 - Y / px).ravel(); a, b = math.cos(giro), math.sin(giro); P = np.stack([cen[0] + a * u - b * v, cen[1] + b * u + a * v, np.zeros(len(u))], 1)
    U, V, z = c.proyectar(P)
    if (z <= 0.05).any(): return None
    I = c.imagen(); f = I.shape[1] / c.w; mu, mv = (cv2.resize((q * f).reshape(X.shape).astype(np.float32), None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR) for q in (U, V)); d = s // 2 - 0.5      # (resize pone los centros a medio paso)
    M = np.array([[1, 0, -d], [0, 1, -d]], np.float32); mu, mv = (cv2.warpAffine(q, M, (n, n), borderMode=cv2.BORDER_REPLICATE) for q in (mu, mv)); de = (mu > 2) & (mv > 2) & (mu < I.shape[1] - 3) & (mv < I.shape[0] - 3)
    if de.mean() < 0.12: return None
    im = cv2.remap(I, mu, mv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); y, x = np.mgrid[:n, :n].astype(np.float32); u, v = x / px - lado / 2, lado / 2 - y / px; gx, gy = cen[0] + a * u - b * v - B["x0"], cen[1] + b * u + a * v - B["y0"]; h, w = li.shape
    m = cv2.remap(li.astype(np.uint8), (gx * px_li).astype(np.float32), (h - gy * px_li).astype(np.float32), cv2.INTER_NEAREST, borderValue=0) > 0; return im, de & m


def lineas(im, m, an, sg, px=PX, ancho=0.045):
    """las juntas de pie (las que se repiten cada «an» metros a lo ancho) → [perfil (2·ancho·px + 1, 3) de lo que se aparta del color de la pieza], cada uno centrado en su junta; sg: +1 si la junta es más clara, −1 si más oscura"""
    import cv2
    n = im.shape[0]; e = 4; q = cv2.resize(im, None, fx=1 / e, fy=1 / e, interpolation=cv2.INTER_AREA); k = int(0.55 * an * px / e) | 1; k = int(np.clip(k, 9, 61)); L = cv2.resize(np.stack([cv2.medianBlur(q[..., j], k) for j in range(3)], -1), (n, n), interpolation=cv2.INTER_LINEAR).astype(np.float32); R = im.astype(np.float32) / np.maximum(L, 8) - 1; R[~m] = 0
    p = an * px; al = int(min(0.10, 0.5 * an) * px); w = int(ancho * px); out = []
    for y in range(0, n - al + 1, al):
        M = m[y:y + al].sum(0); ok = M > 0.7 * al
        if ok.sum() < 1.2 * p: continue
        s = R[y:y + al].sum(0) / np.maximum(M, 1)[:, None]; s[~ok] = np.nan; g_ = np.where(ok, sg * np.nan_to_num(s).mean(1), 0.0); g2 = ndimage.gaussian_filter1d(g_, 0.003 * px) - ndimage.gaussian_filter1d(g_, 0.018 * px); F = [float(np.mean(g2[np.arange(f, n, p).astype(int)])) for f in range(int(p))]; f = int(np.argmax(F)); ru = 1.48 * float(np.median(np.abs(F - np.median(F)))) + 1e-6
        if F[f] < 3.5 * ru or F[f] < 0.004: continue
        for x in np.arange(f, n, p).astype(int):
            a, b = max(0, x - int(0.010 * px)), min(n, x + int(0.010 * px) + 1); x = a + int(np.argmax(g2[a:b]))
            if x - w < 0 or x + w + 1 > n or not ok[x - w:x + w + 1].all(): continue
            t = s[x - w:x + w + 1]; fu = np.r_[t[:w // 2], t[-(w // 2):]]; t = t - np.median(fu, 0)
            if sg * float(t[w - 2:w + 3].mean()) > 0: out.append(t)
    return out


def junta(P, px=PX, borroso=0.0045):
    """P: perfiles de una foto → (cuánto se aparta en total, en metros × tanto por uno, por canal; grueso; altura) o None"""
    if len(P) < 4: return None
    A = np.stack(P); m = np.median(A, 0); w = len(m) // 2; k = int(0.013 * px); g_ = np.abs(m.mean(1)); al = float(g_[w - 1:w + 2].max())
    if al < 0.01: return None
    d = np.where(g_[w - k:w + k + 1] > 0.5 * al)[0]; an = (d.max() - d.min() + 1) / px; return m[w - k:w + k + 1].sum(0) / px, float(math.sqrt(max(an ** 2 - borroso ** 2, 0.0028 ** 2))), al


def medir(cams, B, li, px_li, r, giro=None, fotos=24):
    """r: la rejilla de suelos.juntas_suelo (ancho, alto, giro en grados, color, signo) → dict(junta, grueso, perfiles, fotos) o None si no se ven de cerca"""
    a = math.radians(-float(r.get("giro") or 0.0)) if giro is None else giro; sg = r.get("signo", 1); li = ndimage.binary_erosion(li, iterations=max(1, int(0.03 * px_li))); ys, xs = np.where(li)
    if len(ys) < 200: return None
    h = li.shape[0]; k = np.random.default_rng(0).choice(len(ys), min(900, len(ys)), replace=False); G = np.stack([B["x0"] + (xs[k] + 0.5) / px_li, B["y0"] + (h - ys[k] - 0.5) / px_li, np.zeros(len(k))], 1); C = []
    for i, c in enumerate(cams):
        U, V, z = c.proyectar(G); de = (z > 0.05) & (U > 3) & (V > 3) & (U < c.w - 4) & (V < c.h - 4); D = G - c.C; di = np.linalg.norm(D, axis=1); se = np.abs(D[:, 2]) / np.maximum(di, 1e-6); de &= (di < 2.6) & (se > 0.42)
        if de.sum() < 12: continue
        C.append((float((se[de] / di[de] ** 1.5).sum()), i, c, np.median(G[de], 0)))      # cerca y desde arriba
    C.sort(key=lambda q: -q[0]); E = []
    for q in C:
        if all(abs(q[1] - e[1]) > 2 for e in E): E.append(q)
        if len(E) >= fotos: break
    J = []
    for _, i, c, cen in E:
        z = recorte(c, cen, a, li, B, px_li)
        if z is None or z[1].mean() < 0.10: continue
        im, m = z; m &= im.max(-1) < 246; P = lineas(im, m, r["ancho"], sg) + lineas(np.ascontiguousarray(im.transpose(1, 0, 2)), m.T, r["alto"], sg); j = junta(P)
        if j: J.append((j[2], len(P), j))
        c.libre()
    if len(J) < 2: return None
    J.sort(key=lambda q: -q[0]); J = J[:max(2, (2 * len(J) + 2) // 3)]                    # las fotos movidas, fuera
    S = np.median([q[2][0] for q in J], 0); gr = float(np.median([q[2][1] for q in J])); gr = float(np.clip(max(gr, float(-S.mean()) / 0.45, float(S.mean()) / 1.1), 0.0028, 0.014)); f = np.clip(1 + S / gr, 0.25, 4.0)
    co = np.array(r["color"], float); return dict(junta=[int(v) for v in np.clip(co * f, 4, 246)], grueso=round(gr, 4), perfiles=int(sum(q[1] for q in J)), fotos=len(J), veces=[round(float(v), 2) for v in f])      # el grueso, medido con la foto algo borrosa, no es fino: antes una junta un poco más ancha que una negra o una blanca del todo
