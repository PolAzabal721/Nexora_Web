"""Dónde se pierde la nota de color. Uso: python medir.py <hoja.json>   con [{"casa": "47334597", "foto": "ruta/foto.jpg", "dibujo": "ruta/dibujo.jpg"}, …]
Da por casa: la nota de hoy y la que saldría si cada mancha del dibujo tuviera bien la claridad, el tono, o las dos cosas (es el máximo que se puede ganar por ahí, no una nota real)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from PIL import Image
import parecido as P


def nota(A, B):
    """la misma cuenta que parecido.nota_color, sobre rejillas ya hechas"""
    A, B = A * [0.7, 1, 1], B * [0.7, 1, 1]; H, W = A.shape[:2]; R = np.full((2, H, W), 1e9)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            y0, y1, x0, x1 = max(0, dy), H + min(0, dy), max(0, dx), W + min(0, dx); d = np.linalg.norm(A[y0:y1, x0:x1] - B[y0 - dy:y1 - dy, x0 - dx:x1 - dx], axis=-1); R[0, y0:y1, x0:x1] = np.minimum(R[0, y0:y1, x0:x1], d); R[1, y0 - dy:y1 - dy, x0 - dx:x1 - dx] = np.minimum(R[1, y0 - dy:y1 - dy, x0 - dx:x1 - dx], d)
    return float(np.clip(1 - np.minimum(R.mean(0), 45).mean() / P.CERO_COLOR, 0, 1) * 100)


def manchas(B, k=8):
    """los k colores del dibujo → a cuál va cada casilla"""
    X = B.reshape(-1, 3); c = X[np.random.default_rng(0).choice(len(X), k, replace=False)]
    for _ in range(15): l = ((X[:, None] - c[None]) ** 2).sum(2).argmin(1); c = np.array([X[l == i].mean(0) if (l == i).any() else c[i] for i in range(k)])
    return l.reshape(B.shape[:2])


def igual_de_pie(a, b):
    """la foto del móvil puede venir tumbada"""
    if (a.width > a.height) == (b.width > b.height): return a
    g = lambda z: np.asarray(z.resize((24, 24)).convert("L"), float); return min((a.rotate(q, expand=True) for q in (90, 270)), key=lambda z: np.abs(g(z) - g(b)).mean())


def una(foto, dibujo):
    b = Image.open(dibujo).convert("RGB"); a = igual_de_pie(Image.open(foto).convert("RGB"), b); A, B = P._tonos(a), P._tonos(b.resize(a.size)); H, W = min(A.shape[0], B.shape[0]), min(A.shape[1], B.shape[1]); A, B = A[:H, :W], B[:H, :W]; l = manchas(B); s = []
    for wl, wc in ((0, 0), (1, 0), (0, 1), (1, 1)):
        O = B.copy()
        for i in range(8):
            if (l == i).any(): O[l == i] += np.median((A - B)[l == i], 0) * [wl, wc, wc]
        s.append(nota(A, O))
    return s


if __name__ == "__main__":
    N = {}
    for q in json.load(open(sys.argv[1], encoding="utf8")): N.setdefault(q["casa"], []).append(una(q["foto"], q["dibujo"]))
    print("casa       hoy | con su claridad | con su tono | con las dos")
    for k, v in N.items(): print(k, np.round(np.mean(v, 0), 1).tolist())
    print("MEDIA   ", np.round(np.mean([np.mean(v, 0) for v in N.values()], 0), 1).tolist(), len(N), "casas")
