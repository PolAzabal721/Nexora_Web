"""(24 dic) El suelo de tablas, hecho a medida. Se cogía una muestra del catálogo tal cual: tiras de 6 cm todas iguales donde había tablas de roble de 24 cm, cada una de un tono. Ahora se mide en el suelo enderezado cada
cuánto se repiten las juntas y cuánto cambia el tono de una tabla a otra, y se montan tablas sueltas (con la veta de una chapa libre parecida) de ese ancho, cortadas a distinto largo."""
import math
import numpy as np
from PIL import Image
from scipy import ndimage


def girar(a, m, g):
    """la imagen girada para que las tablas vayan a lo largo de x"""
    g = (g + 90) % 180 - 90
    if abs(g) < 0.5: return a, m
    if abs(abs(g) - 90) < 0.5: return np.rot90(a), np.rot90(m)
    return ndimage.rotate(a, -g, order=1, mode="nearest"), ndimage.rotate(m.astype(np.float32), -g, order=1) > 0.98


def perfiles(im, libre, px, giro=0.0, largo=0.6, alto=1.3):
    """ventanas de 0,6 × 1,3 m: por cada fila, cuánto parece una junta (raya fina oscura o escalón de tono) y cómo de clara es → [(junta, claridad)] con nan donde no se ve"""
    a = np.asarray(im).astype(np.float32).mean(2); a, m = girar(a, libre, giro); g = ndimage.gaussian_filter; w = np.maximum(1e-3, g(m.astype(np.float32), 0.012 * px)); f = g(np.where(m, a, 0), 0.012 * px) / w; r = np.clip((f - g(a, max(0.7, 0.0014 * px))) / np.maximum(20, f), -0.05, 0.2)
    k = max(2, int(0.012 * px)); c = ndimage.uniform_filter1d(np.where(m, a, 0), k, axis=0); st = (np.roll(c, k // 2 + 1, 0) - np.roll(c, -(k // 2 + 1), 0)) / np.maximum(20, f); m = ndimage.binary_erosion(m, iterations=max(2, int(0.014 * px))); L, A = int(largo * px), int(alto * px); H, W = a.shape; P = []
    for y in range(0, max(1, H - A // 2), A // 2):
        for x in range(0, max(1, W - L // 2), L // 2):
            v = m[y:y + A, x:x + L]
            if v.shape[0] < 0.5 * px or v.shape[1] < 0.3 * px: continue
            n = v.sum(1); fi = n > 0.55 * v.shape[1]
            if fi.sum() < 0.5 * px: continue
            q = []
            for z in (r[y:y + A, x:x + L], st[y:y + A, x:x + L]):
                p = np.where(fi, (z * v).sum(1) / np.maximum(1, n), 0); p = np.abs(p) if len(q) else p; p = p - ndimage.median_filter(p, int(0.035 * px) | 1); q.append(np.clip(p / (1.48 * np.median(np.abs(p[fi])) + 1e-6), 0, 6))
            p = q[0] + 0.6 * q[1]; p[~fi] = np.nan; P.append((p, np.where(fi, (a[y:y + A, x:x + L] * v).sum(1) / np.maximum(1, n), np.nan)))
    return P


def _peine(p, w, t):
    """las rayas puestas cada w píxeles, en el mejor sitio → (cuánto destacan, dónde empiezan)"""
    fi = np.isfinite(p); q = ndimage.maximum_filter1d(np.where(fi, p, 0), 2 * t + 1); n = len(p); f = np.arange(0, w, max(1, t)); k = int(n / w) + 1; Y = (f[:, None] + np.arange(k)[None] * w).round().astype(int); ok = Y < n; Y = np.minimum(Y, n - 1); o = ok & fi[Y]; c = o.sum(1)
    T = np.where(c >= max(3, 0.5 * k), (q[Y] * o).sum(1) / np.maximum(1, c), 0); i = int(T.argmax()); return max(0.0, float(T[i] - q[fi].mean())) * math.sqrt(max(1, c.max())), float(f[i])


def ancho(P, px, lo=0.05, hi=0.30, tol=0.003, vueltas=4):
    """(ancho de tabla en metros, cuánto destaca sobre la casualidad) con las ventanas de perfiles(…). Contra 19 suelos de medida conocida: 16 bien; por debajo de 6 no hay que fiarse"""
    if len(P) < 2: return None, 0.0
    W = np.exp(np.arange(math.log(lo), math.log(hi), 0.012)); t = max(1, int(round(tol * px))); r = np.random.default_rng(0); nota = lambda L: np.array([sum(_peine(p, w * px, t)[0] for p in L) / len(L) for w in W]); R = nota([p for p, _ in P]); C = []; b = max(2, int(0.012 * px))
    for _ in range(vueltas): C.append(nota([np.concatenate([p[i * b:(i + 1) * b] for i in r.permutation(len(p) // b)] + [p[len(p) // b * b:]]) for p, _ in P]))      # las mismas rayas, barajadas
    C = np.array(C); z = (R - C.mean(0)) / (C.std(0).mean() + 1e-6); i = int(z.argmax()); return float(W[i]), float(z[i])


def tono(P, px, w):
    """cuánto cambia la claridad de una tabla a la de al lado (0,02 casi nada; 0,10 mucho)"""
    t = max(1, int(round(0.003 * px))); S = []
    for p, l in P:
        s, y0 = _peine(p, w * px, t); M = [np.nanmedian(l[int(y) + 2 * t:int(y + w * px) - 2 * t]) for y in np.arange(y0, len(l) - 0.7 * w * px, w * px) if np.isfinite(l[int(y) + 2 * t:int(y + w * px) - 2 * t]).mean() > 0.7]
        if len(M) >= 3: d = np.diff(np.log(np.maximum(M, 5))); S.append(float(np.sqrt(np.mean((d - np.median(d)) ** 2) / 2)))      # de una a la siguiente: así la luz que cae poco a poco no cuenta
    return float(np.clip(np.median(S), 0.015, 0.14)) if S else 0.04


def medir(im, libre, px, giro):
    """→ dict(ancho, destaca, tono) o None si no se ven las juntas"""
    P = perfiles(im, libre, px, giro); w, z = ancho(P, px); return None if w is None or z < 6 else dict(ancho=round(w, 3), destaca=round(z, 1), tono=round(tono(P, px, w), 3))


def aguas(trozos, px, chapa):
    """lo que cambia la claridad por dentro de una tabla (vetas anchas, zonas más grises) y no trae la chapa, que es lisa → desviación, en logaritmo"""
    import catalogo
    f = [catalogo.fuerza(z, px) for z in trozos if min(np.asarray(z).shape[:2]) > 0.14 * px]
    if not f: return 0.0
    try: k = max(128, int(400 * float(chapa["m"]))); m = catalogo.fuerza(np.asarray(Image.open(chapa["color"]).convert("RGB").resize((k, k), Image.BOX)), 400)
    except Exception: m = 0.0
    return float(min(0.07, 1.5 * math.sqrt(max(0.0, float(np.median(f)) ** 2 - m ** 2))))


def pintar(w, to, chapa, lado=4.6, px=440, semilla=0, contraste=1.0, ag=0.0):
    """suelo que casa por los cuatro lados: tablas de ancho w a lo largo de x, cada una con un trozo distinto de la chapa, su tono y su junta. chapa: dict(color, m, veta) → (color, relieve, lado en metros)"""
    r = np.random.default_rng(semilla); n = max(4, int(round(lado / w))); M = n * w; px = min(px, 2560 / M); S = int(round(M * px)); im = Image.open(chapa["color"]).convert("RGB"); im = im.rotate(90, expand=True) if chapa.get("veta") == "v" else im; k = int(round(chapa["m"] * px)); Z = np.asarray(im.resize((k, k), Image.LANCZOS)).astype(np.float32)
    me = Z.reshape(-1, 3).mean(0); Z = me + contraste * (Z - me); Z = Z * (me.mean() / np.maximum(8, ndimage.gaussian_filter(Z.mean(2), 0.25 * k, mode="wrap")))[..., None]; Z = np.concatenate([Z, Z[:, ::-1]], 1); T = np.zeros((S, S, 3), np.float32); H = np.full((S, S), 9.0, np.float32); J = np.ones((S, S), np.float32)
    V = r.normal(0, 1, (S // 4, S // 4)); V = ndimage.gaussian_filter(V, (0.011 * px / 4, 0.16 * px / 4), mode="wrap"); V = V / V.std(); V2 = ndimage.gaussian_filter(r.normal(0, 1, V.shape), (0.035 * px / 4, 0.30 * px / 4), mode="wrap"); V = 0.75 * V + 0.65 * V2 / V2.std(); V = ndimage.zoom(V, 4, order=1); V = np.pad(V, ((0, max(0, S - V.shape[0])),) * 2, mode="wrap")      # aguas alargadas a lo largo de la veta
    a, b = (1.2, 2.2) if w >= 0.1 else (0.45, 1.1); yy = np.round(np.arange(n + 1) * S / n).astype(int); ant = []
    for i in range(n):
        y0, y1 = yy[i], yy[i + 1]; C = [r.uniform(0, a)]
        while C[-1] + a < C[0] + M: C.append(C[-1] + r.uniform(a, b))
        if len(C) > 1 and C[0] + M - C[-1] < 0.55 * a: C.pop()
        for _ in range(20):                                                   # que las cabezas no caigan junto a las de la fila de al lado
            if not ant or min(abs((c - q + M / 2) % M - M / 2) for c in C for q in ant) > min(0.25, 0.2 * a): break
            s_ = r.uniform(0, M); C = [c + s_ for c in C]
        ant = C
        for c, d in zip(C, C[1:] + [C[0] + M]):
            x0 = int(round(c * px)); x1 = int(round(C[0] * px)) + S if d == C[0] + M else int(round(d * px)); L = x1 - x0; h = y1 - y0; f = Z[::-1] if r.random() < 0.5 else Z; y = r.integers(0, max(1, f.shape[0] - h)); X = (r.integers(0, f.shape[1]) + np.arange(L)) % f.shape[1]; q = f[y:y + h][:, X]
            if q.shape[0] < h: q = np.asarray(Image.fromarray(np.clip(q, 0, 255).astype(np.uint8)).resize((L, h), Image.BICUBIC)).astype(np.float32)
            e = float(np.clip(r.normal(0, to), -2.2 * to, 2.2 * to)); q = q * np.exp([e + r.normal(0, 0.10 * to), e, e + r.normal(0, 0.18 * to)]); I = np.arange(x0, x1) % S; vy = r.integers(0, S)
            if ag > 0.004: q = q * np.exp(ag * V[(vy + np.arange(h)) % S][:, (r.integers(0, S) + np.arange(L)) % S])[..., None]
            T[y0:y1, I] = q
            u, v = np.minimum(np.arange(L), np.arange(L)[::-1]) + 0.5, np.minimum(np.arange(h), np.arange(h)[::-1]) + 0.5; H[y0:y1, I] = np.minimum(u[None], v[:, None]); J[y0:y1, I] = r.uniform(0.55, 1.0)      # a cuántos píxeles queda la junta más cercana, y lo que se marca
    j = max(0.6, 0.0011 * px); T *= (1 - 0.52 * J * np.exp(-(H / j) ** 2) - 0.09 * np.exp(-(H / (4 * j)) ** 2))[..., None]; z = -np.exp(-(H / (1.6 * j)) ** 2) * 2.2; dx, dy = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) / 2, (np.roll(z, -1, 0) - np.roll(z, 1, 0)) / 2; N = np.stack([-dx, dy, np.ones_like(z)], -1); N /= np.linalg.norm(N, axis=2, keepdims=True)
    return np.clip(T, 0, 255).astype(np.uint8), np.clip(127.5 + 127.5 * N, 0, 255).astype(np.uint8), float(M)
