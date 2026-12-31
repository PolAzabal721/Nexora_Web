"""(31 dic) La bañera que ningún detector dice: el programa veía el bulto (35 fotos, «de baño», 0,98) y lo dejaba sin dibujar. Su borde es una capa de puntos a la misma altura; enderezada desde arriba, lo blanco es el vaso y lo que queda hasta las paredes, la repisa de obra."""
import math
import numpy as np
from scipy import ndimage

QUE = {"banera": ["a bathtub", "a white bath with taps", "an empty bathtub in a bathroom"], "ducha": ["a shower tray", "a shower cubicle"], "inodoro": ["a toilet"], "lavabo": ["a washbasin", "a sink"], "otro": ["a towel rail with towels", "a bathroom wall", "a bathroom floor", "a laundry basket"]}


def borde(z):
    """alturas de los puntos → la del borde (la capa más alta con muchos puntos, entre 38 y 75 cm, con poco por encima) o None"""
    h, e = np.histogram(z, bins=np.arange(0.0, 2.6, 0.02)); h = ndimage.gaussian_filter1d(h.astype(float), 1.0); c = (e[:-1] + e[1:]) / 2; q = (c > 0.38) & (c < 0.75)
    if h.sum() < 200 or not q.any(): return None
    i = int(np.flatnonzero(q)[np.argmax(h[q])]); arriba = h[(c > c[i] + 0.10) & (c < c[i] + 0.8)].mean(); return float(c[i]) if h[i] > 4 * max(arriba, 1e-3) else None


def vaso(im, v, px, minimo=1.25):
    """im: la bañera desde arriba (columnas, a lo largo; fila de abajo, pegada a la pared del fondo o no, da igual) → (u0, u1, v0, v1) de lo blanco, en metros, o None"""
    a = im.astype(np.float32); mx, mn = a.max(2), a.min(2); bl = float(np.percentile(mn[v], 92)) if v.any() else 0
    if bl < 90: return None
    m = v & (mn > 0.70 * bl) & (mx - mn < 0.16 * np.maximum(mx, 1)); m = ndimage.binary_closing(m, np.ones((5, 5)), iterations=3); L, n = ndimage.label(m)
    if not n: return None
    k = 1 + int(np.argmax(ndimage.sum(m, L, range(1, n + 1)))); m = L == k; c, f = m.mean(0), m.mean(1); U, W = np.flatnonzero(c > 0.45 * c.max()), np.flatnonzero(f > 0.40 * f.max()); H = im.shape[0]
    u0, u1, y0, y1 = U[0] / px, (U[-1] + 1) / px, (H - 1 - W[-1]) / px, (H - W[0]) / px; return (u0, u1, y0, y1) if u1 - u0 >= minimo and y1 - y0 >= 0.5 else None


def murete(col, piedra, px, tope=0.75):
    """col: los colores de una franja de la pared, de abajo arriba → hasta qué altura (m) sigue la piedra de la repisa; 0 si no la hay"""
    d = np.abs(np.asarray(col, float) - piedra).max(1); d = ndimage.median_filter(d, 5); n = int(tope * px); k = np.flatnonzero(d[:n] > 34); i = int(k[0]) if len(k) else n
    return float(i / px) if 0.10 * px < i < 0.97 * n else 0.0


def poner(t, objs, g_, cams, paredes, H):
    """g_: el bulto de sin_dueno → la bañera (tipo, caja, repisa…) o None"""
    import geometria as g, plantas, verificador
    b = g_["caja"]
    if any(o["tipo"] == "banera" and o.get("estilo") != "ducha" for o in objs) or max(b["sx"], b["sy"]) < 1.2: return None
    F = [f[0] for f in verificador.recortes(cams, dict(caja=b), g_["X"], n=5)]; n = plantas._notas(verificador._siglip(), F, QUE) if F else None
    if not n or n["banera"] < 0.7: return None
    z = borde(g_["X"][:, 2])
    if z is None: t.log(f"  bañera ({n['banera']:.2f}) sin un borde claro: fuera"); return None
    X = g_["X"][np.abs(g_["X"][:, 2] - z) < 0.06][:, :2]; me = None; ce = g_["C"][:, :2].mean(0)
    for a, bb in paredes:                                                     # contra qué pared: la que corre a su lado largo
        a = np.asarray(a, float); d = np.asarray(bb, float) - a; L = float(np.hypot(*d)); d = d / max(L, 1e-6); s = np.array([d[1], -d[0]]); s = s if (ce - a) @ s > 0 else -s; u, v = (X - a) @ d, (X - a) @ s; an, ho = np.ptp(np.percentile(u, [2, 98])), float(np.percentile(v, 97))
        if L > 1.25 and an > 1.1 and an > 1.3 * np.ptp(np.percentile(v, [2, 98])) and 0.5 < ho < 1.25 and np.percentile(v, 5) < 0.45 and (me is None or ho < me[0]): me = (ho, a, d, s, L)
    if me is None: t.log(f"  bañera ({n['banera']:.2f}) que no va contra una pared: fuera"); return None
    ho, a, d, s, L = me; ho = min(ho + 0.10, 1.25); im, co = g.textura_nitida(cams, np.array([*a, z]), np.array([*d, 0.0]), np.array([*s, 0.0]), L, ho, normal=np.array([0, 0, 1.0]), px_m=100, max_cams=12); m = g.ULTIMA_MASCARA.copy(); q = vaso(im, m, 100)
    if q is None: t.log(f"  bañera ({n['banera']:.2f}): desde arriba no se le ve el vaso"); return None
    u0, u1, y0, y1 = q; u0, u1 = (max(u0, u1 - 1.95), u1) if u1 - u0 > 2.05 else (u0, u1); fo = float(np.clip(y1, 0.62, 0.95)); iz, de = u0 if u0 < 0.7 else 0.0, L - u1 if L - u1 < 0.7 else 0.0; c = a + d * (u0 + u1) / 2 + s * fo / 2
    e = d                                       # con yaw = ángulo de e, el frente (-y) mira a la sala
    r = np.array([e[1], -e[0]]); e = e if r @ s > 0 else -e; o = dict(tipo="banera", nombre="bañera", estilo="empotrada", color=[240, 240, 238], grifo=0, caja=dict(cx=float(c[0]), cy=float(c[1]), sx=float(u1 - u0), sy=fo, yaw=float(math.atan2(e[1], e[0])), z0=0.0, z1=float(np.clip(z, 0.45, 0.62))))
    if iz > 0.08 or de > 0.08:
        K = np.zeros(im.shape[:2], bool); K[:, :max(0, int(100 * iz) - 5)] = iz > 0.08; K[:, min(im.shape[1], int(100 * u1) + 5):] = de > 0.08; K &= m
        if K.sum() > 60:
            pi = np.median(im[K], 0); mu = []; al = 0.8
            for p, q_, l, w_ in ((a, d, L, s), (a, s, fo, d), (a + d * L, s, fo, -d)):      # la pared del fondo y las de las puntas
                f, _ = g.textura_nitida(cams, np.array([*p, z + 0.01]), np.array([*q_, 0.0]), np.array([0, 0, 1.0]), l, al, normal=np.array([*w_, 0.0]), px_m=100, max_cams=8); M = g.ULTIMA_MASCARA
                if M.mean() > 0.35: A = np.where(M[..., None], f, np.nan); mu.append(murete(np.nan_to_num(np.nanmedian(A, 1), nan=pi.mean())[::-1], pi, 100))
            va_ = im[int(100 * (ho - y1)) + 8:max(int(100 * (ho - y1)) + 9, int(100 * (ho - y0)) - 8), int(100 * u0) + 8:int(100 * u1) - 8].reshape(-1, 3); bl = np.percentile(va_, 70, axis=0) if len(va_) else np.array([236.0] * 3); pi = np.clip(pi / np.maximum(bl, 60) * 232, 0, 235)      # la loza es blanca: dice con qué luz se vio la piedra
            mu = [k for k in mu if k > 0]; x = (de, iz) if e @ d < 0 else (iz, de); o["repisa"] = dict(izq=round(float(x[0]), 3), der=round(float(x[1]), 3), color=[int(k) for k in pi], murete=round(float(np.median(mu)), 3) if mu else 0.0)
    if o.get("repisa"): o["faldon"] = list(o["repisa"]["color"])
    t.log(f"se vio y no estaba: bañera ({n['banera']:.2f}) de {u1 - u0:.2f} × {fo:.2f} m, borde a {z:.2f}" + (f", con repisa de obra {o['repisa']}" if o.get("repisa") else "")); return o
