"""(25 dic) Lo que cuelga de la pared y no es un rectángulo: un abanico, un plato, una corona, un tapiz de macramé, unas letras. No tienen cuatro lados, así que como cuadro no valían y se perdían: un abanico japonés de metro y medio encima del sofá.
Se buscan en la pared enderezada, se recorta su silueta exacta con SAM y se cuelgan con su foto, un dedo separados de la pared, para que hagan su sombra."""
import numpy as np
from PIL import Image
from scipy import ndimage
from comun import CFG

TEXTOS = ("hand fan. wall decoration. wreath. decorative plate.", "wall hanging. macrame. tapestry. wall art. sculpture on the wall.")
QUE = {"adorno": ["a large decorative hand fan on a wall", "a macrame wall hanging", "a wreath hanging on a wall", "decorative plates on a wall", "wooden letters on a wall", "a carved mask on a wall", "a metal wall sculpture"],
       "cuadro": ["a framed picture on a wall", "a mirror on a wall", "a poster", "a clock"], "nada": ["a plain painted wall", "a shadow on a wall", "patterned wallpaper"], "otra": ["a wall lamp", "a curtain", "a piece of furniture", "a sofa with cushions", "a window", "a shelf with objects", "a coat hanging on a hook", "a television", "a radiator"]}


def _pisa(a, b):
    """qué parte de a pisa b; (u0, u1, z0, z1)"""
    x, y = max(0.0, min(a[1], b[1]) - max(a[0], b[0])), max(0.0, min(a[3], b[3]) - max(a[2], b[2])); return x * y / max(1e-6, (a[1] - a[0]) * (a[3] - a[2]))


def juntar(C, igual=0.45):
    """varios recuadros del mismo adorno → el que más votos junta, con su media"""
    G = []
    for c in sorted(C, key=lambda c: -c[4]):
        g = next((g for g in G if _pisa(c, g[0]) > igual and _pisa(g[0], c) > igual), None)
        if g is not None: g.append(c)
        else: G.append([c])
    return [(*np.average(np.array([c[:4] for c in g]), 0, weights=[c[4] for c in g]), sum(c[4] for c in g)) for g in G]


def silueta_buena(M):
    """la silueta (con agujeros pequeños tapados), o None si no es de un adorno: hecha migas, o tan cuadrada que es un cuadro"""
    M = ndimage.binary_closing(M, iterations=2); la, n = ndimage.label(M)
    if not n: return None
    t = ndimage.sum(np.ones_like(la), la, np.arange(1, n + 1)); G = np.isin(la, 1 + np.where(t > 0.06 * t.max())[0]); ho, k = ndimage.label(~G); t = ndimage.sum(np.ones_like(ho), ho, np.arange(1, k + 1)) if k else np.zeros(0)
    G |= np.isin(ho, 1 + np.where(t < 0.004 * M.size)[0]) if k else False; ys, xs = np.where(G)
    if len(ys) < 200: return None
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; f = G[y0:y1, x0:x1].mean()
    return (G, (x0, x1, y0, y1), float(f)) if 0.25 < f < 0.93 else None


def poner(t, esc, ims, TAPAS, recortar, detectar, mascara=None, notas=None):
    """ims: {pared: (imagen enderezada, dónde se ve, px)}; TAPAS: {pared: rectángulos de muebles, ventanas y cuadros}; recortar(pared, u0, u1, z0, z1, px) → (imagen, máscara de lo visto). Pone w["adornos"] = [dict(u0, u1, z0, z1, img)] → cuántos"""
    import cuadros
    if mascara is None:
        import telas
        mascara = telas.silueta
    if notas is None:
        import plantas, verificador
        notas = lambda I: plantas._notas(verificador._siglip(), [I], QUE)
    n = 0
    for w in esc["paredes"]:
        if w["nombre"] not in ims: continue
        im, vi, px = ims[w["nombre"]][:3]; h, W_ = vi.shape; L, H = W_ / px, h / px
        if L < 0.6 or vi.mean() < 0.15: continue
        T = [r[:4] for r in TAPAS.get(w["nombre"], [])] + [(q["u0"], q["u1"], q.get("z0", 0.0), q["z1"]) for k in ("ventanas", "puertas", "vanos", "cuadros", "chimeneas", "espejos") for q in w.get(k) or []] + [(d["u"] - d["an"] / 2 - 0.03, d["u"] + d["an"] / 2 + 0.03, d["z"] - d["al"] / 2 - 0.03, d["z"] + d["al"] / 2 + 0.03) for d in w.get("detalles") or []]; C = []
        for et, s, a, b, c, d in detectar(Image.fromarray(np.ascontiguousarray(im)), TEXTOS):
            q = (a * L, b * L, c * H, d * H, s); an, al = q[1] - q[0], q[3] - q[2]
            if s < 0.27 or not (0.16 < an < 2.4 and 0.16 < al < 1.8) or (q[2] + q[3]) / 2 < 0.9 or an * al > 0.45 * L * H: continue
            if any(_pisa(q, r) > 0.35 for r in T) or vi[max(0, int(h - q[3] * px)):int(h - q[2] * px), int(q[0] * px):int(q[1] * px)].mean() < 0.75: continue
            C.append(q)
        for u0, u1, z0, z1, s in sorted(juntar(C), key=lambda q: -q[4]):
            if s < 0.38: continue
            m = 0.14; p2 = 330 if max(u1 - u0, z1 - z0) < 1.3 else 240; I, V = recortar(w["nombre"], u0 - m, u1 + m, z0 - m, z1 + m, p2)
            if V.mean() < 0.55: continue
            hh, ww = V.shape; k = int(0.04 * p2); d = notas(Image.fromarray(np.ascontiguousarray(I[int(m * p2) - k:hh - int(m * p2) + k, int(m * p2) - k:ww - int(m * p2) + k])))
            if d["adorno"] < 0.62: t.log(f"  en {w['nombre']} parecía un adorno, y no ({', '.join(f'{a} {x:.2f}' for a, x in sorted(d.items(), key=lambda q: -q[1])[:2])})"); continue
            r = silueta_buena(mascara(np.ascontiguousarray(I), (m * p2, m * p2, ww - m * p2, hh - m * p2)) & V)
            if r is None: t.log(f"  en {w['nombre']} hay un adorno ({d['adorno']:.2f}), pero su silueta no sale clara"); continue
            M, (x0, x1, y0, y1), f = r; a0, a1, b0, b1 = u0 - m + x0 / p2, u0 - m + x1 / p2, z1 + m - y1 / p2, z1 + m - y0 / p2
            if not 0.5 < (a1 - a0) * (b1 - b0) / max(1e-6, (u1 - u0) * (z1 - z0)) < 1.8: continue
            al = np.clip(ndimage.gaussian_filter(ndimage.binary_erosion(M, iterations=1).astype(np.float32), 0.8) * 255, 0, 255).astype(np.uint8)[y0:y1, x0:x1]; J = np.asarray(I)[y0:y1, x0:x1]; ij = ndimage.distance_transform_edt(~ndimage.binary_erosion(M, iterations=2)[y0:y1, x0:x1], return_distances=False, return_indices=True); J = J[tuple(ij)]      # el borde, con su propio color y no con el de la pared
            i_ = len(w.get("adornos") or []); nm = f"{w['nombre']}_adorno{i_}.png"; Image.fromarray(np.dstack([J, al])).save(t.ruta("texturas", nm)); w.setdefault("adornos", []).append(dict(u0=round(float(a0), 3), u1=round(float(a1), 3), z0=round(float(b0), 3), z1=round(float(b1), 3), img=nm, silueta=contornos(ndimage.binary_erosion(M, iterations=1)[y0:y1, x0:x1]), _anillo=cuadros.anillo(I, V & ~ndimage.binary_dilation(M, iterations=6), p2, m))); n += 1
            t.log(f"adorno en {w['nombre']}: {a1 - a0:.2f} × {b1 - b0:.2f} m a {b0:.2f} del suelo (votos {s:.2f}, parece adorno {d['adorno']:.2f}, llena el {100 * f:.0f} % de su recuadro)")
    return n


def contornos(M, tol=0.0018):
    """(26 dic) la silueta como dibujo de líneas (y sus agujeros: el centro de una corona), en tantos por uno del recuadro, con v hacia arriba. Con cuatro láminas transparentes la luz no llegaba a la pared de detrás y salía un recuadro gris alrededor"""
    import cv2
    h, w = M.shape; B = cv2.GaussianBlur(np.pad(M.astype(np.float32), 2), (0, 0), 0.9) > 0.5; C, J = cv2.findContours(B.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); R = []
    for c, j in zip(C, J[0] if J is not None else []):
        if cv2.contourArea(c) < 0.004 * h * w: continue
        q = cv2.approxPolyDP(c, tol * max(h, w), True)[:, 0].astype(float) - 1.5
        if len(q) >= 3: R.append(dict(hueco=bool(j[3] >= 0), p=[[round(float(np.clip(x / w, 0, 1)), 4), round(float(np.clip(1 - y / h, 0, 1)), 4)] for x, y in q]))
    return R if any(not r["hueco"] for r in R) else None


def a_la_luz(paredes, ruta):
    """como los cuadros: lo que haya que aclarar su pared en esa foto se aclara también el adorno"""
    import cuadros
    lin = lambda c: np.array([((v / 255 + 0.055) / 1.055) ** 2.4 if v > 10.3 else v / 255 / 12.92 for v in np.maximum(np.asarray(c, float), 3)])
    for w in paredes:
        for c in w.get("adornos") or []:
            a = c.pop("_anillo", None)
            if not a or not w.get("color_liso"): continue
            g_ = lin(w["color_liso"]) / lin(a); g_ = np.maximum(g_ / max(1.0, g_.max() / 6.0), 0.45)
            if np.abs(np.log(g_)).max() < 0.12: continue
            f = ruta(c["img"]); I = np.asarray(Image.open(f)); Image.fromarray(np.dstack([cuadros.con_luz(I[..., :3], g_), I[..., 3]])).save(f)
