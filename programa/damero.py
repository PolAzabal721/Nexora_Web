"""(30 dic) El parquet de damero: cuadros de un palmo hechos de tablillas, uno a lo largo y el de al lado a lo ancho. Salía a tablas grandes (47333838), porque solo se conocían las tablas y la espiga."""
import math
import numpy as np
from PIL import Image
from scipy import ndimage

QUE = {"damero": ["a mosaic parquet floor made of small wooden squares with strips in alternating directions", "a basket weave parquet floor"], "espiga": ["a herringbone parquet floor"], "tablas": ["a floor of long wooden planks", "a laminate wood floor"], "otro": ["a tiled floor", "a carpeted floor"]}


def es(fotos, notas=None):
    """fotos: lo que da suelos.fotos_de_suelo → (¿es de damero?, notas). Una espiga de verdad llega a 0,45 de damero, pero lleva casi lo mismo de espiga"""
    import os
    I = [Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB").crop(r) for c, r in fotos if r[2] - r[0] > 60 and r[3] - r[1] > 60] if notas is None else fotos
    if not I: return False, {}
    if notas is None:
        import plantas, verificador
        notas = lambda F: plantas._notas(verificador._siglip(), F, QUE)
    n = notas(I); return bool(n["damero"] > 0.52 and n["damero"] > 2.2 * n["espiga"] and n["damero"] > 2.0 * n["tablas"]), n


def medir(im, li, px, lados=(0.10, 0.32)):
    """el lado de los cuadros y su giro: hacia dónde van las tablillas cambia de golpe cada cuadro, así que la dirección se repite cada dos → dict(lado, giro en grados (0-90), fuerza) o None"""
    e = 200.0 / px; h, w = int(im.shape[0] * e), int(im.shape[1] * e); a = np.asarray(Image.fromarray(im).resize((w, h), Image.BOX)).astype(np.float32).mean(2); m = np.asarray(Image.fromarray(np.uint8(li) * 255).resize((w, h))) > 128; m = ndimage.binary_erosion(m, iterations=4)
    if m.sum() < 200 * 200 * 0.5: return None
    a = np.log(a + 8); a = a - ndimage.gaussian_filter(a, 12); gx, gy = ndimage.gaussian_filter(a, 1.0, order=(0, 1)), ndimage.gaussian_filter(a, 1.0, order=(1, 0)); c2, s2 = gx * gx - gy * gy, 2 * gx * gy; H = np.hypot(c2, s2); an = np.arctan2(s2, c2)[m]; p = H[m]; f = np.sum(p * np.exp(2j * an)); th = float(np.angle(f)) / 4      # las dos direcciones, a 90°, caen juntas al multiplicar el ángulo por cuatro
    S = (c2 * math.cos(2 * th) + s2 * math.sin(2 * th)) / (ndimage.gaussian_filter(H, 14) + 1e-9); S = ndimage.gaussian_filter(np.where(m, np.clip(S, -3, 3), 0), 5) ; S = np.where(m, S - S[m].mean(), 0.0); n = [2 ** int(math.ceil(math.log2(2 * v))) for v in (h, w)]
    A = np.fft.irfft2(np.abs(np.fft.rfft2(S, n)) ** 2, n); M = np.fft.irfft2(np.abs(np.fft.rfft2(m.astype(float), n)) ** 2, n); R = np.where(M > 0.12 * m.sum(), A / np.maximum(M, 1), 0.0); R = np.fft.fftshift(R / max(1e-9, R[0, 0])); cy, cx = n[0] // 2, n[1] // 2; me = None
    for g in np.arange(-4, 4.1, 1.0) + math.degrees(th):
        c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
        for l in np.arange(lados[0], lados[1], 0.0025):
            d = l * 200; v = lambda i, j: float(ndimage.map_coordinates(R, [[cy + (i * s + j * c) * d], [cx + (i * c - j * s) * d]], order=1)[0]); no = np.mean([v(1, 0), v(0, 1), v(-1, 0), v(0, -1)]); si = np.mean([v(1, 1), v(1, -1), v(2, 0), v(0, 2)]); q = si - no      # el de al lado, al revés; el de la esquina, igual
            if me is None or q > me[0]: me = (q, l, g)
    if me is None or me[0] < 0.10: return None
    return dict(lado=round(float(me[1]), 4), giro=round(float(-me[2]) % 90, 1), fuerza=round(float(me[0]), 3))


def pintar(lado, to, chapa, n=None, px=440, semilla=0, cuadros=14, contraste=1.0):
    """suelo que casa por los cuatro lados: cuadros × cuadros, cada uno de n tablillas con su trozo de chapa y su tono → (color, relieve, lado en metros)"""
    r = np.random.default_rng(semilla); cuadros += cuadros % 2; n = n or max(4, round(lado / 0.026)); M = cuadros * lado; px = min(px, 2560 / M); q = int(round(lado * px)); S = q * cuadros; im = Image.open(chapa["color"]).convert("RGB"); im = im.rotate(90, expand=True) if chapa.get("veta") == "v" else im; k = max(q + 8, int(round(chapa["m"] * px))); Z = np.asarray(im.resize((k, k), Image.LANCZOS)).astype(np.float32); me = Z.reshape(-1, 3).mean(0); Z = me + contraste * (Z - me); Z = np.concatenate([Z, Z[:, ::-1]], 1)
    T = np.zeros((S, S, 3), np.float32); H = np.zeros((S, S), np.float32); yy = np.round(np.arange(n + 1) * q / n).astype(int)
    for i in range(cuadros):
        for j in range(cuadros):
            C = np.zeros((q, q, 3), np.float32); D = np.zeros((q, q), np.float32)
            for a, b in zip(yy, yy[1:]):
                y, x = r.integers(0, max(1, Z.shape[0] - (b - a))), r.integers(0, max(1, Z.shape[1] - q)); f = Z[y:y + b - a, x:x + q]; f = f[:, ::-1] if r.random() < 0.5 else f; e = float(np.clip(r.normal(0, to), -2.2 * to, 2.2 * to)); C[a:b] = f * np.exp([e + r.normal(0, 0.10 * to), e, e + r.normal(0, 0.2 * to)]); u, v = np.minimum(np.arange(q), np.arange(q)[::-1]) + 0.5, np.minimum(np.arange(b - a), np.arange(b - a)[::-1]) + 0.5; D[a:b] = np.minimum(u[None], 1.6 * v[:, None])      # la junta entre cuadros se marca más que la de dentro
            if (i + j) % 2: C, D = C.transpose(1, 0, 2), D.T
            T[i * q:(i + 1) * q, j * q:(j + 1) * q] = C; H[i * q:(i + 1) * q, j * q:(j + 1) * q] = D
    z = max(0.6, 0.0010 * px); T *= (1 - 0.48 * np.exp(-(H / z) ** 2) - 0.08 * np.exp(-(H / (4 * z)) ** 2))[..., None]; g = -np.exp(-(H / (1.6 * z)) ** 2) * 1.8; dx, dy = (np.roll(g, -1, 1) - np.roll(g, 1, 1)) / 2, (np.roll(g, -1, 0) - np.roll(g, 1, 0)) / 2; N = np.stack([-dx, dy, np.ones_like(g)], -1); N /= np.linalg.norm(N, axis=2, keepdims=True)
    return np.clip(T, 0, 255).astype(np.uint8), np.clip(127.5 + 127.5 * N, 0, 255).astype(np.uint8), float(M)
