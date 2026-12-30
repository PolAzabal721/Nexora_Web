"""(24 dic) Las aguas de una pared: el dibujo suave de un estucado, una pintura esponjada o un papel liso, y las manchas de una moqueta. Pintadas de un color plano parecen de plástico.
Se sacan de la superficie enderezada quitando la luz y las sombras (todo lo que cambia despacio), y solo valen si dos grupos de fotos distintos enseñan las mismas manchas: si no,
son costuras entre fotos o reflejos. Se guarda un trozo repetible en gris medio, que luego se tiñe con el color de la pared."""
import math
import numpy as np
from PIL import Image
from scipy import ndimage
import geometria as g
from comun import CFG

FINO, ANCHO = 0.007, 0.17                                                     # metros: lo más pequeño y lo más grande que se considera dibujo


def resto(im, libre, px):
    """→ (cuánto se aparta cada punto del tono de alrededor, dónde vale). En logaritmo: 0,05 es un 5 %"""
    z = np.log(np.maximum(np.asarray(im, np.float32) @ np.array([.3, .59, .11], np.float32), 6.0)); m = ndimage.binary_erosion(np.pad(libre, 1), iterations=max(1, int(0.03 * px)))[1:-1, 1:-1].astype(np.float32)
    f = lambda s: ndimage.gaussian_filter(z * m, s * px) / np.maximum(ndimage.gaussian_filter(m, s * px), 1e-3); return np.where(m > 0, f(FINO) - f(ANCHO), 0).astype(np.float32), m > 0


def marcado(r, lib, px, lado=0.25):
    """cuánto se nota el dibujo, por trozos de 25 cm → (mediana, cuántos trozos)"""
    n = int(lado * px); V = [float(np.percentile(q, 88) - np.percentile(q, 12)) / 2.35 for y in range(0, r.shape[0] - n + 1, n) for x in range(0, r.shape[1] - n + 1, n) if lib[y:y + n, x:x + n].mean() > 0.95 for q in (r[y:y + n, x:x + n],)]
    return (float(np.median(V)), len(V)) if V else (0.0, 0)


def cubre(r, lib, px, f, lado=0.125):
    """qué parte de lo que se ve de la pared lleva el dibujo: un papel o un estucado van de lado a lado; un cuadro o un póster sin marco, solo en su sitio"""
    n = max(4, int(lado * px)); S = [float(np.percentile(q, 88) - np.percentile(q, 12)) / 2.35 > 0.4 * f for y in range(0, r.shape[0] - n + 1, n) for x in range(0, r.shape[1] - n + 1, n) if lib[y:y + n, x:x + n].mean() > 0.9 for q in (r[y:y + n, x:x + n],)]
    return float(np.mean(S)) if S else 0.0


def se_repite(r1, l1, r2, l2, px):
    """parecido (−1 a 1) entre lo que enseñan dos grupos de fotos en los mismos puntos, aunque estén movidas un par de centímetros"""
    k = max(1, int(0.015 * px)); a, b, m = (ndimage.uniform_filter(v.astype(np.float32), k)[::k, ::k] for v in (r1, r2, l1 & l2)); m = m > 0.98; me = 0.0
    if m.sum() < 250: return 0.0
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            q = np.roll(b, (dy, dx), (0, 1)); w = m & np.roll(m, (dy, dx), (0, 1))
            if w.sum() > 200: me = max(me, float(np.corrcoef(a[w], q[w])[0, 1]))
    return me


def trozo(r, lib, px, lados=(1.6, 1.3, 1.05, 0.85, 0.7, 0.55)):
    """el cuadrado libre más grande; entre varios, el más normal (ni el más liso ni el más manchado) → (fila, columna, lado) o None"""
    S = np.pad(lib.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    for l in lados:
        k = int(l * px); C = []
        for y in range(0, r.shape[0] - k + 1, max(1, k // 6)):
            for x in range(0, r.shape[1] - k + 1, max(1, k // 6)):
                if S[y + k, x + k] - S[y, x + k] - S[y + k, x] + S[y, x] >= 0.985 * k * k: q = r[y:y + k, x:x + k]; C.append((float(np.abs(q).mean()), float(np.abs(q).max()), y, x))
        if C: m = np.median([c[0] for c in C]); _, _, y, x = min(C, key=lambda c: abs(c[0] - m) / max(m, 1e-4) + 0.25 * c[1] / max(m, 1e-4) / 10); return y, x, k
    return None


def repetible(a, solape=0.22):
    """para poder repetirlo sin que se vea la junta: cada borde se funde con el de enfrente (guardando la fuerza del dibujo)"""
    for _ in range(2):
        n = a.shape[1]; o = max(2, int(solape * n)); t = np.linspace(0, 1, o, dtype=np.float32); k = np.sqrt(t * t + (1 - t) ** 2); a = np.concatenate([(a[:, :o] * t + a[:, n - o:] * (1 - t)) / k, a[:, o:n - o]], 1).T
    return np.ascontiguousarray(a)


def guardar(a, ruta, lado):
    """en gris medio (0,5 = igual que la pared; es un dato, no un color): multiplicado por el doble, da la pared con sus aguas"""
    l = 0.5 * np.exp(2.2 * np.clip(a - np.median(a), -0.5, 0.3)); l = np.clip(l * 0.5 / l.mean(), 0, 1); i = Image.fromarray((255 * l).round().astype(np.uint8)); n = int(min(1024, max(256, i.width))); i.resize((n, n), Image.BICUBIC).convert("RGB").save(ruta, quality=95)


def con_cosa(a, tope=5.0):
    """(29 dic) ¿en el trozo hay una cosa suelta? Un aplique con su sombra, solo en mitad de una pared lisa, se repetía por toda la cocina como un papel de manchas. En unas aguas de verdad lo más marcado no se aparta mucho de lo normal"""
    q = np.abs(a - np.median(a)); s = max(1e-4, float(np.percentile(a, 88) - np.percentile(a, 12)) / 2.35); e = float(np.percentile(q, 98.5)); return e > 0.12 and e / s > tope


def medir(cams, origen, eu, ev, an, al, nor, im, libre, px, minimo):
    """→ (fuerza, parecido entre grupos de fotos, trozo repetible, lado en metros) o None"""
    r, l = resto(im, libre, px); f, n = marcado(r, l, px)
    if n < 4 or f < minimo: return (f, None, None, 0)
    if cubre(r, l, px, f) < (0.80 if f > 0.07 else 0.60) or f > 0.07 and n < 14: return (f, 0.0, None, 0)      # (24 dic) un cuadro de rayas se tomó por papel pintado y se repitió por toda la casa
    k = max(3, len(cams) // 12); R = []
    for p in (0, 1):
        i2, c2 = g.textura_nitida([c for i, c in enumerate(cams) if (i // k) % 2 == p], origen, eu, ev, an, al, normal=nor, px_m=px, max_cams=8); R.append(resto(i2, g.ULTIMA_MASCARA & libre, px) if c2 > 0.05 else None)
    v = se_repite(*R[0], *R[1], px) if R[0] and R[1] else 0.0
    if v < CFG.get("aguas_parecido", 0.35): return (f, v, None, 0)
    c = trozo(r, l, px)
    if c is None: return (f, v, None, 0)
    y, x, k = c; a = r[y:y + k, x:x + k]; p2, la = 420, k / px
    if px < 0.8 * p2:                                                         # ese trozo, otra vez y con todo el detalle que tengan las fotos
        i2, c2 = g.textura_nitida(cams, origen + eu * (x / px) + ev * ((im.shape[0] - y - k) / px), eu, ev, la, la, normal=nor, px_m=p2, max_cams=4)
        if c2 > 0.97:
            r2, l2 = resto(i2, np.ones(i2.shape[:2], bool), p2); n = int(0.03 * p2) + 1; r2 = r2[n:-n, n:-n]
            if 0.5 < marcado(r2, np.ones(r2.shape, bool), p2)[0] / max(f, 1e-4) < 2: a, px = r2, p2
    if CFG.get("aguas_sin_cosas", True) and con_cosa(a): return (f, v, None, 0)
    a = repetible(a); return (f, v, a, a.shape[0] / px)


def sin_cabeceros(esc, AG):
    """(30 dic) los botones de un cabecero acolchado salieron repetidos por las paredes de todo el dormitorio: lo que tapa el cabecero no es pared, aunque esté pegado a ella → cuántos quita"""
    import camas
    n = 0
    for w in esc["paredes"]:
        if w["nombre"] not in AG: continue
        a = np.array(w["a"], float); e = np.array(w["b"], float) - a; L = float(np.hypot(*e)); e = e / max(1e-6, L); no = np.array([e[1], -e[0]]); _, li, px = AG[w["nombre"]]
        for o in esc["objetos"]:
            c = o.get("cama")
            if o["tipo"] != "cama" or not c or not c.get("con_cabecero"): continue
            q0, p, q, lo, an = camas.ejes(o); q0 = q0 - p * lo
            if abs(q @ e) < 0.9 or abs((q0 - a) @ no) > 0.45: continue
            m = max(float(an), float((c.get("cabecero") or {}).get("ancho") or 0) / 2) + 0.12; u = float((q0 - a) @ e); z = float(c.get("alto_cabecero") or 1.3) + 0.15; li[max(0, li.shape[0] - int(z * px)):, max(0, int((u - m) * px)):max(0, int((u + m) * px))] = False; n += 1
    return n


def paredes(t, esc, cams, AG):
    """AG: {pared: (imagen enderezada, dónde está libre, px)}; las del mismo color comparten las aguas"""
    P = [w for w in esc["paredes"] if w["nombre"] in AG and w.get("color_liso") and not w.get("pieza")]; hechas = []
    for w in sorted(P, key=lambda w: -int(AG[w["nombre"]][1].sum())):
        c = np.array(w["color_liso"], float)
        if any(np.abs(c - h["c"]).max() < 26 for h in hechas): continue
        im, li, px = AG[w["nombre"]]; a = np.array(w["a"], float); L = float(np.hypot(*(np.array(w["b"], float) - a))); u = (np.array(w["b"], float) - a) / L; q = medir(cams, np.array([*a, 0.0]), np.array([*u, 0.0]), np.array([0, 0, 1.0]), L, im.shape[0] / px, np.array([u[1], -u[0], 0.0]), im, li, px, CFG.get("aguas_min", 0.028)); h = dict(c=c, img=None); hechas.append(h)
        t.log(f"aguas de {w['nombre']}: se marca un {100 * q[0]:.1f} %" + ("" if q[1] is None else f", se repite en otras fotos {q[1]:.2f}") + (f"; trozo de {q[3]:.2f} m" if q[2] is not None else ""))
        if q[2] is not None and (q[3] < 0.5 or q[0] * float(np.mean(im[li])) < 3.2): t.log(f"  no vale: un trozo tan pequeño, o {q[0] * float(np.mean(im[li])):.1f} niveles de 255, es el grano de la foto"); q = (q[0], q[1], None, None)      # (25 dic) una pared granate lisa salía con un dibujo de ladrillos
        if q[2] is not None: h["img"] = f"aguas{len(hechas)}.jpg"; h["m"] = round(q[3], 3); guardar(q[2], t.ruta("texturas", h["img"]), q[3])
    for w in esc["paredes"]:
        if not w.get("color_liso") or w.get("pieza"): continue
        h = min(hechas, key=lambda h: np.abs(np.array(w["color_liso"], float) - h["c"]).max(), default=None)
        if h and h["img"] and np.abs(np.array(w["color_liso"], float) - h["c"]).max() < 26: w["aguas"] = dict(img=h["img"], m=h["m"])


def suelo(t, S, cams, origen, eu, ev, an, al, im, libre, px, suf=""):
    """una moqueta con manchas (las de pelo cambian de tono según se pisan): lo mismo, en el suelo"""
    q = medir(cams, origen, eu, ev, an, al, np.array([0, 0, 1.0]), im, libre, px, CFG.get("aguas_min_suelo", 0.03)); t.log(f"aguas del suelo: se marca un {100 * q[0]:.1f} %" + ("" if q[1] is None else f", se repite en otras fotos {q[1]:.2f}") + (f"; trozo de {q[3]:.2f} m" if q[2] is not None else ""))
    if q[2] is not None: S["aguas"] = dict(img=f"aguas_suelo{suf}.jpg", m=round(q[3], 3)); guardar(q[2], t.ruta("texturas", f"aguas_suelo{suf}.jpg"), q[3])
