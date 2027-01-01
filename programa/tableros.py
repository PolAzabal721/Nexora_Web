"""(24 dic) El dibujo del mantel o del hule de una mesa. Se veía perfectamente en las fotos y la mesa se dibujaba lisa: se endereza el tablero, se quita lo que tiene encima (la caja, el peluche) y se busca la pieza que
se repite (baldosas.pieza). La media de todas sus repeticiones sale nítida y casa por los cuatro lados."""
import math, os
import numpy as np
from scipy import ndimage
import geometria as g
from comun import CFG


def limpio(im, vista, px):
    """lo que es tablero y no lo que tiene encima: el color de fondo (sin el dibujo) parecido al que más se repite"""
    f = im.astype(np.float32); s_ = 0.012 * px; w = np.maximum(1e-3, ndimage.gaussian_filter(vista.astype(np.float32), s_)); b = np.stack([ndimage.gaussian_filter(np.where(vista, f[..., k], 0), s_) / w for k in range(3)], -1); l = b.mean(2); T = b / np.maximum(1, b.sum(2, keepdims=True))
    s = max(1, int(px * 0.02)); v = vista[::s, ::s]; q, L = T[::s, ::s][v], l[::s, ::s][v]
    if len(q) < 30: return np.zeros(vista.shape, bool)
    k = np.round(np.c_[q * 80, L / 22]).astype(int); u, n = np.unique(k, axis=0, return_counts=True); z = np.abs(k - u[n.argmax()]).max(1) <= 1; t0, l0 = np.median(q[z], 0), float(np.median(L[z]))
    m = vista & (np.abs(T - t0).max(2) < 0.022) & (l > 0.62 * l0) & (l < 1.45 * l0); return ndimage.binary_erosion(m, iterations=max(1, int(0.006 * px)))


def costura(T):
    """una pieza que se repite de verdad casa por los cuatro lados: cuánto salta el color al pasar de un borde al de enfrente, comparado con lo que cambia por dentro"""
    A = np.asarray(T, float).mean(2); d = lambda B: float(np.abs(B[:, 0] - B[:, -1]).mean() / (np.abs(np.diff(B, axis=1)).mean() + 0.5)); return max(d(A), d(A.T))


def dibujo(cams, b, px=500, fino=900, minimo=0.55):
    """la pieza que se repite en la tapa de la caja b → dict(textura, ancho, alto (m), giro, parecido, color) o None si es lisa, de madera o casi no se ve"""
    import baldosas
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); m = 0.03; w, h = b["sx"] - 2 * m, b["sy"] - 2 * m
    if min(w, h) < 0.25: return None
    p0 = np.array([b["cx"] - c * w / 2 + s * h / 2, b["cy"] - s * w / 2 - c * h / 2, b["z1"]]); mira = lambda p_: (g.textura_nitida(cams, p0, np.array([c, s, 0.0]), np.array([-s, c, 0.0]), w, h, normal=np.array([0, 0, 1.0]), px_m=p_, max_cams=10)[0], g.ULTIMA_MASCARA.copy())
    im, v = mira(px)
    if v.mean() < 0.35: return None
    z = limpio(im, v, px)
    if z.mean() < 0.3: return None
    p = baldosas.pieza(im, z, px, dmin=0.018, dmax=0.22, minimo=minimo)
    if not p or p["usadas"] < 6 or costura(p["textura"]) > 2.5: return None
    if fino > px:                                                             # con la medida ya sabida, otra vez de más cerca
        i2, v2 = mira(fino); q = baldosas.pieza(i2, limpio(i2, v2, fino), fino, dmin=0.8 * min(p["ancho"], p["alto"]), dmax=1.25 * max(p["ancho"], p["alto"]) + 0.01, minimo=0.8 * minimo)
        if q and abs(q["ancho"] - p["ancho"]) < 0.06 * p["ancho"] and abs(q["alto"] - p["alto"]) < 0.06 * p["alto"]: p = q
    T = p["textura"].astype(float); l = T.mean(2)
    if np.percentile(l, 90) - np.percentile(l, 10) < 10: return None          # casi no se nota: la veta o el grano, no un dibujo
    return dict(p, color=[int(x) for x in np.median(T.reshape(-1, 3), 0)])


def filas_y_columnas(im, v, px):
    """(31 dic) una tela de cuadros es una suma: el tono de cada fila más el de cada columna. Con las medianas sale entera aunque medio mantel esté tapado; lo que no cuadra (el portátil, los platos) se deja fuera y se repite
    → (tela limpia, qué parte cuadra, cuánto dibujo hay a lo alto y a lo ancho)"""
    L0 = np.log(np.maximum(ndimage.gaussian_filter(im.astype(np.float32), (1, 1, 0)), 6)); e = int(0.05 * px); ce = np.zeros(v.shape, bool); ce[e:-e, e:-e] = True; m = v & ce; F = None
    for it in range(6):
        if m.mean() < 0.12: return None
        with np.errstate(all="ignore"):
            import warnings
            warnings.simplefilter("ignore", RuntimeWarning); L = np.where(m[..., None], L0, np.nan); r = np.nanmedian(L, 1, keepdims=True)
            for _ in range(3): r = np.where(np.isfinite(r), r, np.nanmedian(r, 0, keepdims=True)); c = np.nanmedian(L - r, 0, keepdims=True); c = np.where(np.isfinite(c), c, 0); r = np.nanmedian(L - c, 1, keepdims=True)
            r = np.where(np.isfinite(r), r, np.nanmedian(r, 0, keepdims=True))
        F = r + c; d = ndimage.uniform_filter(np.abs(L0 - F).max(2), max(3, int(0.05 * px))); m2 = ndimage.binary_opening(v & (d < max(0.22, 0.5 - 0.07 * it)), iterations=max(1, int(0.02 * px))) & ce
        if m2.mean() < 0.12: break
        m = m2
    q = lambda a: float(np.abs(a - ndimage.gaussian_filter1d(a, 0.10 * px, axis=0)).mean()); F = np.clip(F, np.percentile(L0[m], 1, axis=0), np.percentile(L0[m], 98.5, axis=0))      # donde se cruzan dos rayas claras no es más blanco que lo más blanco
    return np.clip(np.exp(F), 0, 255).astype(np.uint8), float(m.mean()), (q(r[:, 0]), q(c[0]))


def de_cuadros(cams, b, px=400, minimo=0.11):
    """un mantel de cuadros grandes, que no llega a repetirse bastantes veces para sacar la pieza → como dibujo(). En nueve manteles, el de cuadros da 0,157 en el sentido más flojo; los demás, 0,07 como mucho"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); w, h = b["sx"] - 0.06, b["sy"] - 0.06
    if min(w, h) < 0.4: return None
    im, _ = g.textura_nitida(cams, np.array([b["cx"] - c * w / 2 + s * h / 2, b["cy"] - s * w / 2 - c * h / 2, b["z1"]]), np.array([c, s, 0.0]), np.array([-s, c, 0.0]), w, h, normal=np.array([0, 0, 1.0]), px_m=px, max_cams=10, cubrir=True); v = g.ULTIMA_MASCARA.copy()
    r = filas_y_columnas(im, v, px) if v.mean() > 0.35 else None
    if not r or min(r[2]) < minimo: return None
    T = r[0]; T = np.concatenate([T, T[:, ::-1]], 1); T = np.concatenate([T, T[::-1]], 0)      # con su reflejo al lado, casa por los cuatro lados
    return dict(textura=T, ancho=2 * w, alto=2 * h, giro=0, parecido=r[1], color=[int(x) for x in np.median(r[0].reshape(-1, 3), 0)], cuadros=True)


def poner(t, objs, cams):
    from PIL import Image
    n = 0
    for o in objs:
        if o["tipo"] not in ("mesa", "mesita") or o.get("estilo") in ("cristal", "tv_cristal", "puf", "cajonera") or o.get("paneles") or o["caja"]["z1"] < 0.3: continue
        try:
            p = dibujo(cams, o["caja"])
            if not p and o.get("tablero_que") == "mantel" and CFG.get("mantel_cuadros", True): p = de_cuadros(cams, o["caja"])
        except Exception as e: t.log(f"{o.get('nombre')}: dibujo del tablero: {e}"); continue
        if not p: continue
        nm = f"tablero_{o['id']}.png"; Image.fromarray(p.pop("textura")).save(t.ruta("texturas", nm)); o["tablero_img"] = dict(p, img=nm); o["color_tablero"] = p["color"]; n += 1
        t.log(f"{o.get('nombre')}: tablero con dibujo, pieza de {100 * p['ancho']:.1f} × {100 * p['alto']:.1f} cm (se repite {p['parecido']:.2f})")
    return n
