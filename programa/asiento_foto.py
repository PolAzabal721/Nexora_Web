"""(31 dic) La tela del asiento, tal cual se ve en la foto.

Las sillas con el asiento de cuadros, de zigzag o de lunares salían lisas, o con un tejido hecho de trocitos que no era el suyo: los
trozos de `telas.py` son de 14 cm y ahí no cabe el dibujo. Aquí se endereza el asiento ENTERO visto desde arriba (la mejor foto), y se pone
en el cojín como si fuera una pegatina. Solo cuando lleva dibujo de verdad: en lo liso la foto traería sombras y no gana nada.
"""
import math

import numpy as np
from PIL import Image

import geometria as g
from comun import CFG

QUE = {"dibujo": ["patterned upholstery fabric", "checked plaid fabric", "fabric with polka dots", "striped zigzag fabric", "floral tapestry fabric"], "lisa": ["plain single colour fabric", "plain leather", "smooth plastic"],
       "madera": ["a wooden surface", "a wooden chair seat"], "otro": ["a wooden floor", "a carpet", "a tablecloth", "papers and objects on a surface", "a blurry dark photo"]}
NO = ("concha", "chapa", "oficina", "patin")
DE_MADERA = ("madera", "palillos", "cruz", "rejilla", "plegable", "taburete")


def plano(o, X):
    """dónde está el asiento → (centro, eje u, eje v, medio ancho, medio fondo); hacia +v queda el respaldo"""
    b = o.get("caja_vista") or o["caja"]; gi = o["caja"]["yaw"]; c, s = math.cos(gi), math.sin(gi); baja = b["z1"] < 0.60; D = X[:, :2] - [b["cx"], b["cy"]]
    m = (np.abs(D @ [c, s]) < 0.13) & (np.abs(D @ [-s, c]) < 0.13) & (X[:, 2] > 0.30) & (X[:, 2] < (b["z1"] + 0.03 if baja else 0.60)); hs = float(np.percentile(X[m, 2], 70)) if m.sum() > 40 else b["z1"] if baja else 0.47
    ex, ey = (min(0.24, 0.42 * b["sx"]), min(0.24, 0.42 * b["sy"])) if baja else (0.18, 0.17)
    return np.array([b["cx"], b["cy"], hs]), np.array([c, s, 0.0]), np.array([-s, c, 0.0]), ex, ey


def vistas(cams, P, tapan=None, px=500, n=3):
    """el asiento enderezado en las fotos que lo ven entero y desde arriba, de más a menos nítido"""
    import materiales as ma
    C, u, v, ex, ey = P; R, T = [], []
    for i, k in enumerate(cams):
        d = k.C - C; r = float(np.linalg.norm(d)); Z = np.array([C + a * ex * u + b * ey * v for a in (-1, 1) for b in (-1, 1)]); x, y, z = k.proyectar(Z)
        if d[2] / r > 0.38 and ((z > 0.3) & (x > 0) & (x < k.w) & (y > 0) & (y < k.h)).all(): R.append((d[2] / r * k.fx / r, i))
    for _, i in sorted(R, reverse=True)[:10]:
        im, cob = g.textura_nitida([cams[i]], C - ex * u - ey * v, u, v, 2 * ex, 2 * ey, normal=np.array([0, 0, 1.0]), px_m=px, max_cams=1, tapan=tapan); cams[i].libre()
        if cob > 0.85: T.append((ma.nitidez(im), np.ascontiguousarray(im), i))
    return sorted(T, key=lambda q: -q[0])[:n]


def parecidas(A, B):
    """¿dos fotos del mismo asiento enseñan el mismo dibujo? correlación en grises, a poco tamaño"""
    a, b = (np.asarray(Image.fromarray(q).convert("L").resize((40, 40), Image.BOX), float).ravel() for q in (A, B))
    a, b = a - a.mean(), b - b.mean(); return float(a @ b / max(1e-6, np.linalg.norm(a) * np.linalg.norm(b)))


def solo_tela(im, minimo=0.55):
    """el asiento está movido unos centímetros y por el borde asoma la puerta o el suelo: se quitan las filas y columnas del borde que no tienen los colores del centro → (y0, y1, x0, x1)"""
    from scipy.cluster.vq import kmeans2
    from scipy.ndimage import uniform_filter
    from alfombras import _lab
    L = uniform_filter(np.asarray(_lab(im.reshape(-1, 3).astype(float))).reshape(im.shape), (5, 5, 0)); h, w = L.shape[:2]; c = L[int(0.25 * h):int(0.75 * h), int(0.25 * w):int(0.75 * w)].reshape(-1, 3); K, _ = kmeans2(c[::7], 16, seed=0, minit="++")
    D = np.min(np.linalg.norm(L[:, :, None] - K[None, None], axis=3), axis=2); lim = max(9.0, 1.3 * float(np.percentile(D[int(0.25 * h):int(0.75 * h), int(0.25 * w):int(0.75 * w)], 97))); B = D < lim; y0, y1, x0, x1 = 0, h, 0, w
    while True:                                                               # de fuera a dentro, siempre por el lado peor
        q = {"y0": B[y0:y0 + 8, x0:x1].mean(), "y1": B[y1 - 8:y1, x0:x1].mean(), "x0": B[y0:y1, x0:x0 + 8].mean(), "x1": B[y0:y1, x1 - 8:x1].mean()}; k = min(q, key=q.get)
        if q[k] > 0.93 or (y1 - y0 if k[0] == "y" else x1 - x0) <= minimo * (h if k[0] == "y" else w): return y0, y1, x0, x1
        if k == "y0": y0 += 4
        elif k == "y1": y1 -= 4
        elif k == "x0": x0 += 4
        else: x1 -= 4


def vale(notas, V, ya=False):
    """con dibujo claro en las fotos, o (si ya se sabía que la tela lo lleva) con dos fotos que enseñan lo mismo"""
    if not V: return False
    if notas["dibujo"] > 0.6: return True
    return ya and len(V) > 1 and parecidas(V[0][1], V[1][1]) > 0.6 and notas["otro"] < 0.97


def poner(t, objs, cams, X, notas=None):
    """a las sillas y escabeles con dibujo en el asiento: o["asiento_foto"] = dict(img, ancho, fondo, color). → cuántos"""
    S = [o for o in objs if o["tipo"] == "silla" and o.get("estilo") not in NO and o.get("material") != "piel"]
    if not S: return 0
    tapan = g.estorban([q for q in objs if q["tipo"] in ("mesa", "mesita", "mueble_bajo", "armario")]); H = []
    if notas is None:
        import plantas, verificador
        notas = lambda I: {k: float(np.mean([plantas._notas(verificador._siglip(), [Image.fromarray(q)], QUE)[k] for q in I])) for k in QUE}
    for o in S:
        P = plano(o, X); V = vistas(cams, P, tapan)
        if not V: continue
        n = notas([q[1] for q in V]); ok = vale(n, V, bool(o.get("tela"))); t.log(f"asiento de {o.get('nombre')}: dibujo {n['dibujo']:.2f}, {len(V)} foto(s) enteras" + (f" → la foto {V[0][2]}" if ok else ""))
        if not ok: continue
        im = V[0][1]; y0, y1, x0, x1 = solo_tela(im); im = im[y0:y1, x0:x1]; ga = np.array(getattr(cams[V[0][2]], "gan", np.ones(3)), float); im = np.clip(im * ga, 0, 255).astype(np.uint8); nom = f"obj{o['id']}_asiento_foto.png"; Image.fromarray(im).save(t.ruta("texturas", nom))
        o["asiento_foto"] = dict(img=nom, ancho=round(im.shape[1] / 500, 3), fondo=round(im.shape[0] / 500, 3), color=[int(v) for v in np.median(im.reshape(-1, 3), 0)], nota=round(n["dibujo"], 2)); H.append(o)
        if o.get("estilo") in DE_MADERA and not o.get("tapizada"): o["color_asiento"] = list(o["asiento_foto"]["color"]); o["asiento_que"] = "tela"
    for o in S:                                                               # las demás del juego llevan la misma
        if o.get("asiento_foto") or o.get("_juego") is None: continue
        q = next((q for q in H if q.get("_juego") == o["_juego"] and q.get("estilo") == o.get("estilo")), None)
        if q is None: continue
        o["asiento_foto"] = dict(q["asiento_foto"]); t.log(f"{o.get('nombre')}: el asiento, como el de {q.get('nombre')}")
        for k in ("color_asiento", "asiento_que"):
            if q.get(k): o[k] = q[k]
    return sum(1 for o in S if o.get("asiento_foto"))
