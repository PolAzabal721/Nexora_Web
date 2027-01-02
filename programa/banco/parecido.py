"""(24 dic) Un número para el dibujo: cuánto se parece a la foto hecha desde el mismo sitio, trozo a trozo (DINOv2, licencia Apache 2.0). Mira qué hay en cada parte de la imagen, no si el color es idéntico: un sofá del
revés, un mueble que falta o una papelera de más bajan la nota; una sombra distinta, casi nada. 0 = como una foto de otra casa; 100 = la misma foto. Sirve para comparar rondas en casas nuevas y para saber dónde mirar."""
import math, sys
import numpy as np

_D = {}; CERO = 0.34                                                          # parecido medio entre una foto y el dibujo de OTRA casa (13 dibujos del 24 de diciembre)


def rasgos(im, lado=518):
    """imagen PIL → (filas, columnas, 384) con lo que ve en cada trozo de 14 píxeles"""
    import torch
    from PIL import Image
    if not _D:
        from transformers import AutoModel
        _D.update(m=AutoModel.from_pretrained("facebook/dinov2-small").eval(), dev="cuda" if torch.cuda.is_available() else "cpu"); _D["m"].to(_D["dev"])
    k = lado / max(im.size); w, h = (max(14, round(v * k / 14) * 14) for v in im.size); a = np.asarray(im.convert("RGB").resize((w, h), Image.BICUBIC), np.float32) / 255; a = (a - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    with torch.no_grad(): z = _D["m"](torch.tensor(a, dtype=torch.float32).permute(2, 0, 1)[None].to(_D["dev"])).last_hidden_state[0, 1:].cpu().numpy()
    z = z.reshape(h // 14, w // 14, -1); return z / np.linalg.norm(z, axis=-1, keepdims=True)


def mapa(A, B, margen=1):
    """para cada trozo de la foto, lo más parecido que hay en el mismo sitio del dibujo (con un trozo de margen) y al revés → mapa de 0 a 1"""
    H, W = min(A.shape[0], B.shape[0]), min(A.shape[1], B.shape[1]); A, B = A[:H, :W], B[:H, :W]; R = np.full((2, H, W), -1.0)
    for dy in range(-margen, margen + 1):
        for dx in range(-margen, margen + 1):
            y0, y1, x0, x1 = max(0, dy), H + min(0, dy), max(0, dx), W + min(0, dx); s = (A[y0:y1, x0:x1] * B[y0 - dy:y1 - dy, x0 - dx:x1 - dx]).sum(-1); R[0, y0:y1, x0:x1] = np.maximum(R[0, y0:y1, x0:x1], s); R[1, y0 - dy:y1 - dy, x0 - dx:x1 - dx] = np.maximum(R[1, y0 - dy:y1 - dy, x0 - dx:x1 - dx], s)
    return R.mean(0)


def nota(foto, dibujo):
    """→ (0 a 100, mapa)"""
    M = mapa(rasgos(foto), rasgos(dibujo)); return float(np.clip((M.mean() - CERO) / (1 - CERO), 0, 1) * 100), M


def pintar(foto, dibujo, M, h=300):
    """foto, dibujo y dónde no se parecen (en rojo)"""
    from PIL import Image
    w = int(foto.width * h / foto.height); a, b = np.asarray(foto.convert("RGB").resize((w, h)), np.float32), np.asarray(dibujo.convert("RGB").resize((w, h)), np.float32); m = np.asarray(Image.fromarray(np.uint8(np.clip((0.62 - M) / 0.42, 0, 1) * 255)).resize((w, h), Image.BILINEAR), np.float32)[..., None] / 255
    return Image.fromarray(np.uint8(np.concatenate([a, b, b * (1 - 0.6 * m) + np.array([230, 30, 30]) * 0.6 * m], 1)))


CERO_COLOR = 19.0                                                             # distancia media entre una foto y el dibujo de OTRA casa (105 fotos de 18 casas, 30 dic; la suya, 10,0)


def _tonos(im, lado=26):
    """imagen → rejilla Lab, con la luz de la foto quitada a medias (una bombilla lo tiñe todo por igual; unas sillas beige en vez de negras, no)"""
    from PIL import Image
    k = lado / max(im.size); a = np.asarray(im.convert("RGB").resize((max(4, round(im.width * k)), max(4, round(im.height * k))), Image.BOX), np.float32) / 255; a = np.where(a > 0.04045, ((a + 0.055) / 1.055) ** 2.4, a / 12.92)
    m = np.exp(np.log(a.reshape(-1, 3) + 0.01).mean(0)); g = m.mean() / m; a = a * g ** 0.7 * (0.20 / m.mean()) ** 0.7; f = (np.clip(a, 0, 4) @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]])) / [0.9505, 1.0, 1.089]
    f = np.where(f > 0.008856, np.cbrt(f), 7.787 * f + 16 / 116); return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def nota_color(foto, dibujo, margen=1):
    """(30 dic) la otra mitad: si los colores son los suyos. El parecido no notaba que unas sillas negras salieran beige. 0 = como una foto de otra casa; 100 = los mismos tonos en el mismo sitio"""
    A, B = _tonos(foto), _tonos(dibujo.resize(foto.size)); H, W = min(A.shape[0], B.shape[0]), min(A.shape[1], B.shape[1]); A, B = A[:H, :W] * [0.7, 1, 1], B[:H, :W] * [0.7, 1, 1]; R = np.full((2, H, W), 1e9)
    for dy in range(-margen, margen + 1):
        for dx in range(-margen, margen + 1):
            y0, y1, x0, x1 = max(0, dy), H + min(0, dy), max(0, dx), W + min(0, dx); d = np.linalg.norm(A[y0:y1, x0:x1] - B[y0 - dy:y1 - dy, x0 - dx:x1 - dx], axis=-1); R[0, y0:y1, x0:x1] = np.minimum(R[0, y0:y1, x0:x1], d); R[1, y0 - dy:y1 - dy, x0 - dx:x1 - dx] = np.minimum(R[1, y0 - dy:y1 - dy, x0 - dx:x1 - dx], d)
    return float(np.clip(1 - np.minimum(R.mean(0), 45).mean() / CERO_COLOR, 0, 1) * 100), R.mean(0)


CERO_VISTA = 15.7                                                             # distancia media entre una foto y el dibujo de OTRA casa (diez casas, 2 ene)


def _lab(im, lado=26):
    from PIL import Image
    k = lado / max(im.size); a = np.asarray(im.convert("RGB").resize((max(4, round(im.width * k)), max(4, round(im.height * k))), Image.BOX), np.float32) / 255; return np.where(a > 0.04045, ((a + 0.055) / 1.055) ** 2.4, a / 12.92)


def _a_lab(a):
    f = (np.clip(a, 0, 4) @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]])) / [0.9505, 1.0, 1.089]; f = np.where(f > 0.008856, np.cbrt(f), 7.787 * f + 16 / 116); return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def _dist(p, q):
    """diferencia tal como la nota el ojo (CIE94): en un naranja vivo un poco más o menos de color casi no se ve; en un gris, sí"""
    d = p - q; c1, c2 = np.hypot(p[..., 1], p[..., 2]), np.hypot(q[..., 1], q[..., 2]); c = np.sqrt(c1 * c2); dc = c1 - c2; dh = np.maximum(d[..., 1] ** 2 + d[..., 2] ** 2 - dc ** 2, 0); return np.sqrt((0.7 * d[..., 0]) ** 2 + (dc / (1 + 0.045 * c)) ** 2 + dh / (1 + 0.015 * c) ** 2)


def nota_vista(foto, dibujo, margen=1):
    """(2 ene 2027) nota_color quitaba la bombilla suponiendo que la media de cada foto es gris: una cocina naranja casi clavada sacaba 13,5 (47333117). Aquí la luz se iguala entre las dos imágenes, y solo lo que puede cambiar una bombilla: una ganancia por color, la de en medio entre todos los trozos, entre 0,7 y 1,4, y a medias"""
    a, b = _lab(foto), _lab(dibujo.resize(foto.size)); H, W = min(a.shape[0], b.shape[0]), min(a.shape[1], b.shape[1]); a, b = a[:H, :W], b[:H, :W]; r = np.median(np.log((a + 0.02) / (b + 0.02)).reshape(-1, 3), 0); l = r.mean(); g = np.exp(np.clip(l, -0.9, 0.9) * 0.8 + np.clip(r - l, -0.34, 0.34) * 0.7); b = b * g; k = 0.20 / max(float(np.exp(np.log(a.mean(-1) + 0.01).mean())), 1e-3); k = k ** 0.7
    A, B = _a_lab(a * k), _a_lab(b * k); R = np.full((2, H, W), 1e9)
    for dy in range(-margen, margen + 1):
        for dx in range(-margen, margen + 1):
            y0, y1, x0, x1 = max(0, dy), H + min(0, dy), max(0, dx), W + min(0, dx); d = _dist(A[y0:y1, x0:x1], B[y0 - dy:y1 - dy, x0 - dx:x1 - dx]); R[0, y0:y1, x0:x1] = np.minimum(R[0, y0:y1, x0:x1], d); R[1, y0 - dy:y1 - dy, x0 - dx:x1 - dx] = np.minimum(R[1, y0 - dy:y1 - dy, x0 - dx:x1 - dx], d)
    M = np.minimum(R.mean(0), 45); return float(np.clip(1 - M.mean() / CERO_VISTA, 0, 1) * 100), M
