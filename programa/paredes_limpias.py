# Paredes "limpias": a partir de la foto proyectada de cada pared se decide, tramo a tramo, qué es:
#   pintura  -> color liso + los cuadros/enchufes/collages de la foto pegados encima (sin las manchas de los muebles)
#   patrón   -> panel de madera, ladrillo, azulejo… : un trozo bien visto repetido sin costuras
#   irregular-> puertas abiertas, pasillos, huecos: se deja la foto tal cual
# Así la pared queda como en el modelo hecho a mano y no con los fantasmas de lo que había delante.
import numpy as np
from scipy import ndimage


def _tileable(p):
    n0, n1 = p.shape[:2]
    q = np.roll(np.roll(p, n0 // 2, 0), n1 // 2, 1)
    w0 = np.minimum(np.arange(n0), np.arange(n0)[::-1]) / (n0 / 2)
    w1 = np.minimum(np.arange(n1), np.arange(n1)[::-1]) / (n1 / 2)
    w = np.clip(np.minimum(w0[:, None], w1[None, :]) * 2, 0, 1)[..., None]
    return p * w + q * (1 - w)


def tramos(img, H, px_m, z_banda=(1.0, 2.2), ancho_min=0.3):
    """divide la pared en tramos verticales donde cambia el color o el dibujo"""
    h, w = img.shape[:2]
    r0, r1 = int((H - z_banda[1]) * px_m), int((H - z_banda[0]) * px_m)
    banda = img[r0:r1].astype(np.float32)
    lum = banda.mean(2)
    col = ndimage.uniform_filter1d(banda.mean(0), 25, axis=0)                      # color medio por columna
    tex = ndimage.uniform_filter1d(np.abs(np.diff(lum, axis=1, prepend=lum[:, :1])).mean(0), 25)   # cantidad de dibujo
    f = np.concatenate([col, tex[:, None] * 3], 1)
    d = np.linalg.norm(f[30:] - f[:-30], axis=1); d = np.concatenate([np.zeros(15), d, np.zeros(15)])
    mn = int(ancho_min * px_m); cortes = [0]
    orden = np.argsort(-d)
    for i in orden:
        if d[i] < 30: break
        if all(abs(i - c) >= mn for c in cortes + [w]): cortes.append(int(i))
    cortes = sorted(cortes) + [w]
    return [(cortes[k], cortes[k + 1]) for k in range(len(cortes) - 1)], (r0, r1)


def clasificar(seg, bloque=40):
    """seg: banda del tramo. homogeneo (pintura, panel, ladrillo… con algún cuadro) o irregular (puerta abierta, hueco)"""
    h, w = seg.shape[:2]
    medias = []
    for y in range(0, h - bloque + 1, bloque):
        for x in range(0, w - bloque + 1, bloque):
            medias.append(seg[y:y + bloque, x:x + bloque].astype(np.float32).reshape(-1, 3).mean(0))
    if not medias:
        return "irregular", None, 1.0
    medias = np.array(medias); med = np.median(medias, 0)
    raros = float((np.linalg.norm(medias - med, axis=1) > 28).mean())
    return ("irregular" if raros > 0.35 else "homogeneo"), med, raros


def parche(img, c0, c1, r0, r1, color, n):
    mejor = None
    for y in range(r0, max(r0 + 1, r1 - n + 1), max(1, n // 5)):
        for x in range(c0, max(c0 + 1, c1 - n + 1), max(1, n // 5)):
            b = img[y:y + n, x:x + n].astype(np.float32)
            if b.shape[0] < n or b.shape[1] < n: continue
            bm = b.reshape(-1, 3)
            # parecido al color típico del tramo y sin "cosas" (que no haya zonas muy distintas dentro)
            d = np.linalg.norm(bm.mean(0) - color) + 2.0 * np.percentile(np.linalg.norm(bm - color, axis=1), 95) / 10
            if mejor is None or d < mejor[0]: mejor = (d, y, x)
    if mejor is None: return None, 0
    _, y, x = mejor
    return _tileable(img[y:y + n, x:x + n].astype(np.float32)), y


def limpiar(img, H, px_m=220, zonas_ventana=(), tapado=()):
    """img: foto proyectada de la pared. zonas_ventana: (u0,u1) con cortinas. tapado: (u0,u1,z_arriba) de los muebles pegados.
    devuelve (imagen nueva, tramos)"""
    out = img.astype(np.float32).copy()
    h, w = img.shape[:2]
    segs, (r0, r1) = tramos(img, H, px_m)
    # clasificar y juntar tramos vecinos parecidos
    cl = []
    for c0, c1 in segs:
        u0, u1 = c0 / px_m, c1 / px_m
        if any(u0 >= a - 0.05 and u1 <= b + 0.05 for a, b in zonas_ventana):
            cl.append([c0, c1, "ventana", None, 0]); continue
        tipo, color, raros = clasificar(img[r0:r1, c0:c1])
        if cl and cl[-1][2] == tipo == "homogeneo" and np.linalg.norm(cl[-1][3] - color) < 18:
            cl[-1][1] = c1; cl[-1][3] = (cl[-1][3] + color) / 2; continue
        cl.append([c0, c1, tipo, color, raros])
    # hasta qué altura tapan los muebles cada columna (ahí lo de la foto son manchas)
    limite = np.full(w, 0.12)
    for u0, u1, zt in tapado:
        a, b = max(0, int(u0 * px_m)), min(w, int(u1 * px_m) + 1)
        limite[a:b] = np.maximum(limite[a:b], zt + 0.06)
    fila_lim = np.clip(((H - limite) * px_m).astype(int), 0, h)
    info = []
    n = int(0.5 * px_m)
    for c0, c1, tipo, color, raros in cl:
        if tipo == "homogeneo":
            p, y = parche(img, c0, c1, r0, r1, color, min(n, c1 - c0, r1 - r0))
            if p is not None:
                m = p.shape[0]
                tile = np.tile(p, (h // m + 2, (c1 - c0) // m + 2, 1))
                off = (m - (y % m)) % m
                base = tile[off:off + h, :c1 - c0]
                # cuadros, collages, interruptores… : lo que se aparta mucho del dibujo repetido (comparado en borroso)
                sec = img[:, c0:c1].astype(np.float32)
                dif = np.linalg.norm(ndimage.gaussian_filter(sec, (4, 4, 0)) - ndimage.gaussian_filter(base, (4, 4, 0)), axis=2) > 32
                filas = np.arange(h)[:, None]
                dif &= filas < fila_lim[None, c0:c1]
                dif[:int(0.06 * px_m)] = False
                dif = ndimage.binary_opening(dif, iterations=2)
                lab, k = ndimage.label(dif)
                if k:
                    area = ndimage.sum(dif, lab, range(1, k + 1)) / px_m ** 2
                    ok = np.isin(lab, 1 + np.where((area > 0.004) & (area < 1.0))[0])
                    ok = ndimage.binary_dilation(ok, iterations=3) & (filas < fila_lim[None, c0:c1])
                    base[ok] = sec[ok]
                out[:, c0:c1] = base
        info.append(dict(u0=c0 / px_m, u1=c1 / px_m, tipo=tipo, color=None if color is None else [int(v) for v in color], raros=round(raros, 2)))
    return np.clip(out, 0, 255).astype(np.uint8), info
