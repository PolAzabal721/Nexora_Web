"""(31 dic, Pol: «es súper rígido todo») Cómo de blando se ve cada sofá: de 0 (recto y tenso) a 1 (hundido, o con una funda arrugada). Todos salían igual de tiesos.
Ordenados por esta nota, 74 asientos de más de 40 casas van de los rectos de diseño (0,08-0,25) a los de cojines gordos (0,35-0,6), los hundidos (0,6-0,8) y los de funda o manta por encima (0,85-0,99)."""
import math

import numpy as np
from PIL import Image

import geometria as g

QUE = {"firme": ["a firm tailored sofa with smooth tight upholstery", "a neat boxy sofa with flat cushions"], "blanda": ["a soft sofa with plump sagging cushions", "a comfortable sofa with soft rounded cushions"],
       "arrugada": ["an old slouchy sofa with wrinkled crumpled upholstery", "a sofa with a loose wrinkled cover"]}


def nota(n): return round(float(np.clip(0.5 * n["blanda"] + n["arrugada"], 0, 1)), 2)


def poner(t, objs, cams, X, notas=None):
    """a sofás y sillones: o["blandura"] → cuántos"""
    k = 0
    if notas is None:
        import plantas, verificador as ve
        def notas(o):
            F = [f[0].convert("RGB") for f in ve.recortes(cams, o, X, n=3)]; return plantas._notas(ve._siglip(), F, QUE) if F else None
    for o in objs:
        if o["tipo"] not in ("sofa", "sillon"): continue
        n = notas(o)
        if n: o["blandura"] = nota(n); k += 1; t.log(f"{o.get('nombre')}: blandura {o['blandura']:.2f} (" + ", ".join(f"{a} {b:.2f}" for a, b in n.items()) + ")")
    return k


def forma(X, O, eu, ev, n, W, H, lo, hi, paso=0.045, alto=85):
    """la superficie que se ve sobre un plano (asiento desde arriba, respaldo de frente), palmo a palmo: cuánto sale hacia n → (matriz de abajo arriba, qué parte tiene puntos)"""
    from scipy import ndimage
    D = X - O; u, v, w = D @ eu, D @ ev, D @ n; m = (u > 0) & (u < W) & (v > 0) & (v < H) & (w > lo) & (w < hi); nx, ny = max(4, int(W / paso)), max(4, int(H / paso)); Z = np.full(nx * ny, np.nan)
    if m.sum() < 200: return None, 0.0
    k = np.clip((v[m] / H * ny).astype(int), 0, ny - 1) * nx + np.clip((u[m] / W * nx).astype(int), 0, nx - 1); o_ = np.argsort(k, kind="stable"); k, z = k[o_], w[m][o_]
    for t_ in np.split(np.arange(len(k)), np.flatnonzero(np.diff(k)) + 1):
        if len(t_) >= 3: Z[k[t_[0]]] = np.percentile(z[t_], alto)
    Z = Z.reshape(ny, nx); ok = np.isfinite(Z); I = ndimage.distance_transform_edt(~ok, return_distances=False, return_indices=True); return ndimage.median_filter(Z[tuple(I)], 3), float(ok.mean())


def enderezar(cams, X, O, eu, ev, n, W, H, lo, hi, tapan=None, px=200):
    """la foto de una superficie que no es plana, proyectada sobre su forma medida → (imagen, parte vista, alturas) o (None, 0, None)"""
    from scipy import ndimage
    Z, hay = forma(X, O, eu, ev, n, W, H, lo, hi)
    if Z is None or hay < 0.45: return None, 0.0, None
    w, h = max(8, int(W * px)), max(8, int(H * px)); y, x = np.meshgrid((np.arange(h) + 0.5) / h * Z.shape[0] - 0.5, (np.arange(w) + 0.5) / w * Z.shape[1] - 0.5, indexing="ij"); S = ndimage.map_coordinates(Z[::-1], [y, x], order=1, mode="nearest")
    im, cob = g.textura_nitida(cams, O, eu, ev, W, H, normal=n, px_m=px, max_cams=8, tapan=tapan, cubrir=True, sube=S)
    for c in cams: c.libre()
    return np.ascontiguousarray(im), cob, S


def sin_cojines(im, S, za, delante, alto=0.08, margen=4):
    """lo que está muy por encima del asiento (un cojín, el brazo) no es su tela: se pone el color de la suya. delante: qué filas son el asiento → (imagen, qué parte del asiento queda a la vista)"""
    from scipy import ndimage
    if delante.any(): za = min(za + 0.03, float(np.percentile(S[delante], 25)))
    ok = S < za + alto; v = float(ok[delante].mean()) if delante.any() else 0.0
    if ok.all() or v < 0.05: return im, v
    ok = ndimage.binary_erosion(ok, iterations=margen) if ok.mean() > 0.2 else ok
    if not ok.any(): return im, 0.0
    from alfombras import _lab
    L = np.asarray(_lab(im.reshape(-1, 3).astype(np.float32))).reshape(im.shape); me = np.median(L[ok & delante] if (ok & delante).sum() > 50 else L[ok], 0); raro = np.linalg.norm((L - me) * [0.6, 1, 1], axis=2) > 16      # lo que asoma del cojín o de la manta: de otro color y pegado a lo quitado
    e, n = ndimage.label(ndimage.binary_dilation(raro | ~ok, iterations=2)); toca = np.unique(e[~ok]); ok = ok & ~(np.isin(e, toca[toca > 0]) & (raro | ndimage.binary_dilation(raro, iterations=5)))
    if ok.sum() < 200: return im, 0.0
    c = np.median(im[ok & delante] if (ok & delante).sum() > 50 else im[ok], 0); p = np.clip(ndimage.gaussian_filter((~ok).astype(np.float32), 5) * 2, 0, 1); p[~ok] = 1; return (im * (1 - p[..., None]) + c * p[..., None]).astype(np.uint8), v      # ahí, la tela del sofá


def su_tela(t, objs, cams, X, desde=0.45, minimo=0.75):
    """a los sofás blandos o con funda, su tela de verdad: el asiento visto desde arriba y el respaldo de frente, con sus arrugas, botones y mantas → o["sofa_foto"] = dict(asiento, respaldo). De cuántos"""
    import camas
    k = 0
    for o in objs:
        if o["tipo"] not in ("sofa", "sillon") or o.get("material") == "piel" or o.get("blandura", 0) < desde or o.get("chaise") or o.get("esquina"): continue
        b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); eu, ev, ez = np.array([c, s, 0.0]), np.array([-s, c, 0.0]), np.array([0, 0, 1.0]); sg = 1 if o.get("respaldo", 1) > 0 else -1; C = np.array([b["cx"], b["cy"], 0.0]); A, B = b["sx"] / 2, b["sy"] / 2; za = float((o.get("sofa") or {}).get("alto_asiento") or 0.43); col = (o.get("colores") or [o["color"]])[0]; r = {}
        tapan = g.estorban([q for q in objs if q is not o and q["tipo"] in ("mesa", "mesita", "mueble_bajo", "armario", "silla")])
        im, cob, S = enderezar(cams, X, C - A * eu - B * ev, eu, ev, ez, 2 * A, 2 * B, 0.15, b["z1"] + 0.12, tapan)
        if im is not None and cob >= minimo:
            y = (np.arange(len(im)) + 0.5) / len(im) * 2 * B; y = y if sg > 0 else 2 * B - y; de = np.zeros(S.shape, bool); de[(y > 0.36) & (y < 2 * B - 0.08)] = True; de[:, :int(0.12 * de.shape[1])] = de[:, -int(0.12 * de.shape[1]):] = False      # y: desde la trasera
            im, v = sin_cojines(im, S, za, de, *((0.045, 12) if o.get("cojines") else ()))
            if v >= 0.45: r["asiento"] = im
        fr = -sg * ev; H = b["z1"] - za + 0.02                                  # el respaldo, visto de frente: su derecha es la de quien lo mira
        if H > 0.2 and not o.get("cojines"):
            d = eu * sg; O = C - A * d + sg * ev * (B - 0.24) + ez * (za - 0.02); im2, cob2, _ = enderezar(cams, X, O, d, ez, fr, 2 * A, H, -0.22, 0.30, tapan)
            if im2 is not None and cob2 >= minimo: r["respaldo"] = im2; r["alto"] = H
        if "asiento" not in r: continue
        f = dict(ancho=round(2 * A, 3), fondo=round(2 * B, 3), z=round(za - 0.02, 3), respaldo_a=sg)
        for q in ("asiento", "respaldo"):
            if q in r: n = f"obj{o['id']}_sofa_{q}.jpg"; Image.fromarray(camas.a_su_luz(r[q], col, False)).save(t.ruta("texturas", n), quality=93); f[q] = n
        if "alto" in r: f["alto"] = round(r["alto"], 3)
        o["sofa_foto"] = f; k += 1; t.log(f"{o.get('nombre')}: con su tela de la foto (asiento {cob:.0%} a la vista" + (f", respaldo {cob2:.0%})" if "respaldo" in f else ", respaldo no)"))
    return k
