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
