"""Lo que ve el programa de una superficie en UN vídeo: cómo sale en cada foto y cómo salen las demás cosas de esas mismas fotos. Nunca sabe qué mueble es ni de qué casa."""
import numpy as np, warnings
LUM = np.array([.2126, .7152, .0722])


def _t(x):
    """rojo contra verde, azul contra verde, claridad (log)"""
    l = np.log(np.maximum(x, 2e-3)); return np.stack([l[..., 0] - l[..., 1], l[..., 2] - l[..., 1], np.log(np.maximum(x @ LUM, 2e-3))], -1)


def rasgos(X, techo=None):
    """X: superficies × fotos × 3 (lineal; nan = no se ve); techo: fila del techo o None → superficies × rasgos, y el tono crudo de cada una"""
    warnings.filterwarnings("ignore"); T = _t(X); S = len(T); P = []
    for f in range(T.shape[1]):                                               # cada foto, resumida
        t = T[:, f]; o = np.isfinite(t[:, 2]); v = t[o]
        if len(v) < 3: P.append(np.full(17, np.nan)); continue
        cl = v[np.argsort(v[:, 2])[-max(1, len(v) // 4):]]; gr = v[np.argsort(np.abs(v[:, :2] - np.median(v[:, :2], 0)).sum(1))[:max(1, len(v) // 2)]]; te = t[techo] if techo is not None and o[techo] else np.full(3, np.nan)
        P.append(np.r_[np.median(v, 0), cl.mean(0), np.percentile(v[:, :2], 20, 0), np.percentile(v[:, :2], 80, 0), gr[:, :2].mean(0), te, v[:, :2].std(0)])
    P = np.array(P); R = []
    for s in range(S):
        o = np.isfinite(T[s, :, 2]) & np.isfinite(P[:, 0]); o = o if o.any() else np.isfinite(T[s, :, 2])
        if not o.any(): R.append(np.zeros(len(R[0]) if R else 42)); continue
        t, p = T[s, o], P[o]; d = t - p[:, :3]; c = t - p[:, 3:6]; e = t - p[:, 12:15]; m = np.nanmean
        casa = np.nanmedian(T.reshape(-1, 3), 0); ht = np.isfinite(e[:, 0]).any(); te = np.nanmedian(P[:, 12:15], 0) if techo is not None and np.isfinite(P[:, 12]).any() else np.full(3, np.nan)
        R.append(np.r_[np.median(t, 0), t.std(0), m(d, 0), m(c, 0), m(e, 0) if ht else np.zeros(3), float(ht), np.nan_to_num(te), float(np.isfinite(te[0])), m(p[:, 6:12], 0), m(p[:, 15:17], 0), np.median(t, 0) - casa, casa, o.sum() / 10, T[s, o][np.argmax(t[:, 2])]])
    return np.nan_to_num(np.array(R)), np.array([np.nanmedian(T[s], 0) for s in range(S)])


def a_color(t):
    """de (rojo, azul, claridad) a lineal"""
    c = np.exp(np.stack([t[..., 0], np.zeros(t.shape[:-1]), t[..., 1]], -1)); return c * (np.exp(t[..., 2]) / (c @ LUM))[..., None]
