"""(25 dic) Las alfombras, foto a foto. Se buscaban en la planta del suelo, cosida de muchas fotos, y allí una mancha de sol al lado de un kilim se tomaba por la alfombra (luego se descartaba, y el comedor se quedaba sin ella).
El segundo detector (menudo.py) las señala en cada foto; se recorta su silueta, se lleva al suelo y las fotos votan palmo a palmo. De lo que queda sale su rectángulo (o su círculo), con su giro."""
import math, os
import numpy as np
from PIL import Image
from scipy import ndimage
import verificador as ve

PASO = 0.04


def _planta(B): nx, ny = max(2, int((B["x1"] - B["x0"]) / PASO)), max(2, int((B["y1"] - B["y0"]) / PASO)); x, y = B["x0"] + (np.arange(nx) + 0.5) * PASO, B["y0"] + (np.arange(ny) + 0.5) * PASO; return np.stack(np.meshgrid(x, y), -1), nx, ny


def votar(cams, B, S, tol=0.05):
    """S: [(foto, máscara en la foto tal cual)] → (parte de las fotos que dicen alfombra, en cuántas se ve) en cada casilla de 4 cm"""
    G, nx, ny = _planta(B); P = np.c_[G.reshape(-1, 2), np.zeros(nx * ny)]; si, n = np.zeros(nx * ny), np.zeros(nx * ny)
    for i, M in S:
        c = cams[i]; u, v, z = c.proyectar(P); ok = (z > 0.3) & (u > 3) & (v > 3) & (u < c.w - 4) & (v < c.h - 4); D = c.profundidad(); c.libre()
        if D is not None and ok.any(): j = np.where(ok)[0]; d = D[(v[j] * D.shape[0] / c.h).astype(int), (u[j] * D.shape[1] / c.w).astype(int)]; ok[j[(d > 0) & (np.abs(d - z[j]) > tol + 0.025 * z[j])]] = False
        w = np.minimum(1.0, 2.2 / np.maximum(0.5, z[ok])) ; n[ok] += w; si[ok] += w * M[v[ok].astype(int), u[ok].astype(int)]
    return np.where(n > 0.6, si / np.maximum(n, 1e-6), np.nan).reshape(ny, nx), n.reshape(ny, nx)


def figuras(P, N, B, area_sala, minimo=0.30):
    """de los votos, cada alfombra → [dict(cx, cy, an, al (metros, desde la esquina de la sala), giro (grados), redonda, area, lleno)]"""
    import cv2
    m = ndimage.binary_opening(np.nan_to_num(P, nan=0.0) > 0.5, iterations=1); m = ndimage.binary_closing(np.pad(m, 6), iterations=5)[6:-6, 6:-6] & ~(np.nan_to_num(P, nan=1.0) < 0.25); l, k = ndimage.label(m); out = []
    for q in range(1, k + 1):
        M = l == q; a = M.sum() * PASO * PASO
        if a < minimo: continue
        y, x = np.where(M); H = cv2.convexHull(np.c_[x, y].astype(np.float32)); (cx, cy), (w, h), g = cv2.minAreaRect(H); w, h = (w + 1) * PASO, (h + 1) * PASO
        if min(w, h) < 0.32 or max(w, h) > 5.0 or w * h > 0.62 * area_sala: continue
        F = np.zeros(M.shape, np.uint8); cv2.fillConvexPoly(F, H.astype(np.int32), 1); hu = F.astype(bool); lleno = float((hu.sum() * PASO * PASO) / (w * h)); den = float((M & hu).sum() / max(1, (hu & (N > 0.6)).sum()))
        if den < 0.62: continue
        if w < h: w, h, g = h, w, g + 90
        g = (g + 90) % 180 - 90
        if abs(g) < 4: g = 0.0
        if abs(abs(g) - 90) < 4: g = 90.0
        out.append(dict(cx=float((cx + 0.5) * PASO), cy=float((cy + 0.5) * PASO), an=float(w), al=float(h), giro=float(g), redonda=bool(lleno < 0.86 and h > 0.80 * w), area=round(float(a), 2), lleno=round(lleno, 2), veces=round(float(np.median(N[M])), 1)))
    return sorted(out, key=lambda q: -q["area"])


def de_una(cams, B, S, F, area_sala):
    """(29 dic) sobre moqueta, cada foto de cerca da un trozo de suelo por alfombra, y entre todas hacían un pegote de 4 × 3 m. Cuando lo que sale no es ni rectángulo ni círculo, o solo lo sostiene una foto, manda la foto que la ve entera: con sus
    cuatro lados rectos y suelo alrededor"""
    if all(q["lleno"] >= 0.86 and q["veces"] >= 2 for q in F): return F
    U = []
    for i, M in S.items():
        P, N = votar(cams, B, [(i, M)])
        for q in figuras(P, N, B, area_sala, 0.7):
            c, s = math.cos(math.radians(q["giro"])), math.sin(math.radians(q["giro"])); V = []
            for u, v, nu, nv in ((0, 1, 1, 0), (0, -1, 1, 0), (1, 0, 0, 1), (-1, 0, 0, 1)):                                # 10 cm por fuera de cada lado: ¿se ve suelo, y no es alfombra?
                w = np.linspace(-0.42, 0.42, 24); a, b = u * (q["an"] / 2 + 0.10) + nu * w * q["an"], v * (q["al"] / 2 + 0.10) + nv * w * q["al"]; x, y = ((q["cx"] + a * c - b * s) / PASO).astype(int), ((q["cy"] + a * s + b * c) / PASO).astype(int); d = (x >= 0) & (y >= 0) & (x < P.shape[1]) & (y < P.shape[0]); z = np.zeros(len(w), bool); z[d] = (N[y[d], x[d]] > 0) & ~(np.nan_to_num(P[y[d], x[d]], nan=0.0) > 0.5); V.append(float(z.mean()))
            if q["lleno"] >= 0.88 and sum(z > 0.5 for z in V) >= 3: U.append((q["area"] * q["lleno"] * sum(V), q))
    out = [q for q in F if q["lleno"] >= 0.86 and q["veces"] >= 2]
    for _, q in sorted(U, key=lambda z: -z[0]):
        if all(math.hypot(q["cx"] - z["cx"], q["cy"] - z["cy"]) > (max(q["an"], q["al"]) + max(z["an"], z["al"])) / 2 for z in out): out.append(dict(q, sola=True))
    return out or F


def buscar(t, cams, B, area_sala, minimo=0.38, tope=16):
    """→ las alfombras que se ven, en el formato de etapa_detalle.suelo (cx, cy, an, al, giro, buena)"""
    import menudo, siluetas
    D = menudo.mirar(t, cams); L = [(q[1] * math.sqrt((q[3] - q[2]) * (q[5] - q[4])), i, q) for i, V in D.items() for q in V if q[0] == "Carpet" and q[1] >= minimo and (q[3] - q[2]) * (q[5] - q[4]) > 0.02]
    me = {}
    for _, i, q in L: me[i] = max(me.get(i, 0.0), q[1])
    L = [z for z in L if z[2][1] >= 0.65 * me[z[1]]]                          # (29 dic) en la misma foto, la alfombra clara (0,89) y un trozo de moqueta dudoso (0,38): salía una alfombra beis de 4 × 3 m en vez de la verde de 1,2 × 2,2
    if len({i for _, i, _ in L}) < 2: return []
    L = sorted(L, key=lambda q: -q[0])[:tope]; I, C, de = [], [], []
    for _, i, q in L: c = cams[i]; k = ve.giro(c); im = np.ascontiguousarray(np.rot90(c.imagen(), k)); c.libre(); H, W = im.shape[:2]; I.append(im); C.append((q[2] * W, (1 - q[5]) * H, q[3] * W, (1 - q[4]) * H)); de.append((i, k))
    S = {}
    for (i, k), M in zip(de, siluetas.mascaras(I, C, lado=500, por=2)): M = np.rot90(M, -k); S[i] = S[i] | M if i in S else M
    P, N = votar(cams, B, list(S.items())); F = de_una(cams, B, S, figuras(P, N, B, area_sala), area_sala); out = []
    for q in F:
        c_, s_ = abs(math.cos(math.radians(q["giro"]))), abs(math.sin(math.radians(q["giro"]))); a, b = (q["an"] * c_ + q["al"] * s_) / 2, (q["an"] * s_ + q["al"] * c_) / 2; q.update(buena=True, vista=True, x0=q["cx"] - a, x1=q["cx"] + a, y0=q["cy"] - b, y1=q["cy"] + b); out.append(q)
    if out: t.log(f"alfombras vistas en {len(S)} fotos: " + "; ".join(f"{q['an']:.2f} × {q['al']:.2f} m" + (f" a {q['giro']:.0f}°" if q["giro"] else "") + (" redonda" if q["redonda"] else "") + f" (llena {q['lleno']}, {q['veces']:.0f} fotos)" for q in out))
    return out
