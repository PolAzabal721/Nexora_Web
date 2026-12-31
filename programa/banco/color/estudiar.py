"""(31 dic) Prueba en segundos, sin Blender, cuánto y cómo corregir el tono: con los puntos que guarda calibrar.py (CAL_PUNTOS) estima cómo quedaría el dibujo si cada acabado se multiplica por su corrección, y le pone la nota de color de parecido.py (sin el margen).
  python banco/color/estudiar.py <carpeta con */hoy/puntos_0.npz>"""
import sys, os, glob
import numpy as np
LUM = np.array([0.2126, 0.7152, 0.0722]); XYZ = np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]])


def lab(a):
    """puntos de UNA foto (lineal) → Lab con la luz quitada a medias, como parecido._tonos"""
    m = np.exp(np.log(a + 0.01).mean(0)); a = a * (m.mean() / m) ** 0.7 * (0.20 / m.mean()) ** 0.7; f = (np.clip(a, 0, 4) @ XYZ) / [0.9505, 1.0, 1.089]; f = np.where(f > 0.008856, np.cbrt(f), 7.787 * f + 16 / 116); return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def nota(R, P, I):
    return float(np.mean([100 * max(0, 1 - np.minimum(np.linalg.norm((lab(R[I == i]) - lab(P[I == i])) * [0.7, 1, 1], axis=1), 45).mean() / 19.0) for i in np.unique(I) if (I == i).sum() > 30]))


def corregir(d, kn=0.35, kv=0.25, tope=0.25, neutro=0.10, quita=0.33, contraste=0.8, minimo=12, por_foto=False):
    """la corrección del tono (sin la claridad) de cada acabado → factor por punto"""
    R, P, I = d["dibujo"].astype(float), d["real"].astype(float), d["foto"]; g = d["grupo"][d["m"]]; us = d["usa"]; lr, lp = np.log(R), np.log(P) - quita / 0.33 * np.log(d["tinte"]); C = (lp - (lp @ LUM)[:, None]) - (lr - (lr @ LUM)[:, None]); F = np.ones_like(R); u, v = np.array([1, 0, -1]) / 2 ** .5, np.array([1, -2, 1]) / 6 ** .5
    for k in np.unique(g[us]):
        q = us & (g == k)
        if q.sum() < minimo: continue
        x = np.median([np.median(C[q & (I == i)], 0) for i in np.unique(I[q])], 0) if por_foto else np.median(C[q], 0); x = x * q.sum() / (q.sum() + 25); b = np.log(np.maximum(np.nanmean(d["base"][d["m"]][q], 0), 1e-3)); b = b - b.mean(); t = neutro if np.abs(b).max() < 0.12 else tope; F[q] = np.exp(np.clip(kn * (x @ u) * u + kv * (x @ v) * v, -t, t))
    return F


if __name__ == "__main__":
    A = {f.split(os.sep)[-3]: dict(np.load(f)) for f in sorted(glob.glob(os.path.join(sys.argv[1], "*", "hoy", "puntos_0.npz")))}; V = {"nada": None, "hoy": {}}
    for k in (0.6, 0.9):
        for q in (0.0, 0.33, 0.6):
            for n in (0.10, 0.25, 0.5): V[f"k{k} quita{q} neutro{n}"] = dict(kn=k, kv=k, tope=0.7, neutro=n, quita=q)
    V["k0.9 por foto"] = dict(kn=.9, kv=.9, tope=.7, neutro=.5, por_foto=True); print(" " * 26, *A, "MEDIA")
    for n, c in V.items():
        N = [nota(d["dibujo"] * (corregir(d, **c) if c is not None else 1), d["real"], d["foto"]) for d in A.values()]; print(f"{n:26s}", *[f"{x:8.1f}" for x in N], f"{np.mean(N):6.1f}")
