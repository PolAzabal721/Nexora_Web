"""La red, sin más que numpy: así funciona también dentro de Blender. Un solo vídeo → el color de verdad de cada superficie, sin la luz. Se entrena con habitaciones inventadas (entrenar.py) y se examina con casas reales (examen.py)."""
import os, numpy as np
from mirada import rasgos, a_color


def cargar(f=None):
    d = np.load(f or os.path.join(os.path.dirname(os.path.abspath(__file__)), "red_v2.npz")); return d["media"], d["escala"], [(d[f"w{i}"], d[f"b{i}"]) for i in range(int(d["n"]))]


def tonos(X, techo=None, red=None):
    """X: superficies × fotos × 3 (lineal, nan = no se ve) → (rojo contra verde, azul contra verde, claridad) de cada una, en log"""
    m, e, C = red or cargar(); E, c = rasgos(X, techo); h = (E - m) / e
    for i, (w, b) in enumerate(C):
        h = h @ w + b
        if i < len(C) - 1: h = np.maximum(h, 0)
    return np.clip(c, -4, 4) + h


def factores(R, M, I, grupos, base, no=lambda m: False, minimo=8, seguro=25):
    """R: puntos × 3 (lineal) vistos en las fotos; M, I: su acabado y su foto; grupos: {clave: [acabados]}; base: {acabado: color que lleva} → {clave: por cuánto multiplicarlo para darle el tono de la red, con su claridad}"""
    K = [k for k, L in grupos.items() if (np.isin(M, L)).sum() >= minimo]; F = np.unique(I); X = np.full((len(K), len(F), 3), np.nan)
    for i, k in enumerate(K):
        q = np.isin(M, grupos[k])
        for j, f in enumerate(F):
            w = q & (I == f)
            if w.sum() >= minimo: X[i, j] = np.median(R[w], 0)
    o = np.isfinite(X[..., 0]).any(1); K = [k for k, v in zip(K, o) if v]; X = X[o]
    if len(K) < 5: return {}
    te = next((i for i, k in enumerate(K) if "m_techo" in grupos[k]), None); T = tonos(X, te); lum = np.array([.2126, .7152, .0722]); S = {}
    for k, t in zip(K, T):
        L = grupos[k]
        if any(no(m) for m in L) or np.isin(M, L).sum() < seguro: continue
        b = np.maximum(np.mean([base[m] for m in L], 0), 1e-4); c = a_color(np.r_[np.clip(t[:2], [-.8, -3.5], [3.5, 1.5]), 0.0]); c = c * float(b @ lum) / float(c @ lum); S[k] = c / b
    return S
