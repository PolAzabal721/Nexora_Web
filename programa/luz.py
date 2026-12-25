"""(25 dic) De qué color es la luz de la casa. De noche y con bombillas el vídeo sale entero naranja: un dormitorio de paredes caqui, techo blanco y colchas blancas se dibujaba con paredes, camas y muebles de color calabaza.
Se sabe cuánto tira a naranja por lo que tendría que ser neutro y no lo es: el techo (casi siempre blanco), las paredes y la ropa de la cama, comparando el color que sale en las fotos con el que se diría con palabras (SigLIP reconoce «paredes crema» aunque salgan naranjas).
Si es mucho, se corrigen las fotos (una copia, en fotos_luz) y la nube antes de mirar ningún color; si es la luz normal de una casa, no se toca nada: de eso ya se encargan pintura() y el calibrado."""
import math, os, shutil
import numpy as np
from PIL import Image
import geometria as g
from comun import CFG

LAB = {"white": (0, 2), "off-white": (0, 5), "cream": (0, 13), "beige": (3, 15), "light yellow": (-3, 27), "yellow": (3, 52), "orange": (32, 52), "brown": (14, 25), "olive green": (-8, 28), "sage green": (-9, 11), "mint green": (-15, 6), "green": (-28, 24), "light grey": (0, 1), "grey": (0, 0), "light blue": (-5, -12),
       "blue": (0, -32), "pink": (15, 5), "red": (48, 28), "purple": (22, -24)}      # lo que mide de color (a, b) una pintura de ese nombre a la luz del día
TECHO = {"blanco": ["a room with a white ceiling", "a plain white ceiling", "a white ceiling lit by a warm lamp"], "madera": ["a room with a wooden ceiling", "a ceiling with wooden boards"], "color": ["a ceiling painted in a strong color", "a dark ceiling"]}
PESO = np.array([0.30, 0.59, 0.11])
BLANCOS = {"inodoro": 1.5, "lavabo": 1.2, "banera": 1.2, "radiador": 0.5}     # lo que en una casa es blanco casi siempre: un baño pintado de naranja, techo incluido, no es un baño con luz naranja
DE_LUZ = 1.5                                                                  # ninguna bombilla deja un blanco más naranja que esto: es pintura


def a_rgb(L, a, b):
    import cv2
    return cv2.cvtColor(np.array([[[L, a, b]]], np.float32), cv2.COLOR_LAB2RGB)[0, 0].clip(0.004, 1) * 255


def dicho(d):
    """{color: probabilidad} → el (a, b) que se diría, sin lo improbable, y cuánto fiarse"""
    K = list(LAB); w = np.array([d.get(k, 0.0) for k in K]) ** 1.5; w = w / max(1e-9, w.sum()); q = np.array([LAB[k] for k in K], float); m = (w[:, None] * q).sum(0); return m, float(np.clip(1.25 - np.sqrt((w[:, None] * (q - m) ** 2).sum()) / 40, 0.3, 1.0))


def tinte(medido, ab):
    """por cuánto sale cada canal de más (en logaritmos, sin la claridad), si lo medido tenía que ser de color ab"""
    from colores_vistos import lab
    L = float(lab(np.array(medido, float))[0]); x = np.log(np.maximum(medido, 2.0)) - np.log(np.maximum(a_rgb(L, *ab), 2.0)); return x - float(x @ PESO)


def juntar(R):
    """[(tinte, peso, qué)] → el de la casa: la media, sin el que se aparta de los demás"""
    R = [r for r in R if r[0][0] - r[0][2] < DE_LUZ]
    if not R: return None
    X, W = np.array([r[0] for r in R]), np.array([r[1] for r in R]); s = X[:, 0] - X[:, 2]; o = np.argsort(s); m = s[o[np.searchsorted(np.cumsum(W[o]), 0.5 * W.sum())]]; k = np.abs(s - m) < 0.55; return (X[k] * W[k, None]).sum(0) / W[k].sum()


def cuanto(x, desde=0.30, hasta=0.60, tope=0.85):
    """del tinte de la casa, lo que se quita: nada si es la luz normal de una casa, casi todo si es mucho → por cuánto multiplicar cada canal, o None"""
    if x is None: return None
    k = float(np.interp(x[0] - x[2], (desde, hasta), (0.0, tope))) * min(1.0, 1.15 / max(1e-6, x[0] - x[2]))
    if k < 0.05: return None
    q = -k * x; return np.exp(q - float(q @ PESO))


def corregir(im, q):
    """una foto (uint8) con cada canal × q; lo quemado (la bombilla, la ventana) se queda como está: al subirle el azul saldría celeste"""
    I = im.astype(np.float32); t = np.clip((I.max(-1) - 232) / 20, 0, 1)[..., None]; return np.clip(I * (np.asarray(q, np.float32) * (1 - t) + t), 0, 255).astype(np.uint8)


def sin_pasarse(im, k, azul=0.02, parte=88):
    """en una foto que el móvil ya había arreglado, la colcha blanca acabaría azul: se corrige solo hasta donde lo claro queda neutro. k: por cuánto se multiplica cada canal → k, entero o en parte"""
    a = np.asarray(Image.fromarray(im).resize((96, 72), Image.BOX)).astype(np.float32).reshape(-1, 3); l = a @ PESO; m = (a.max(1) < 236) & (l > 30); lk = np.log(np.asarray(k, float))
    if m.sum() < 300: return np.exp(lk)
    m &= l >= np.percentile(l[m], 45); r = float(np.percentile(np.log(np.maximum(a[m, 2], 3) / np.maximum(a[m, 0], 3)), parte)); d = lk[2] - lk[0]      # lo más azul (o menos naranja) de lo claro
    return np.exp(lk * float(np.clip((azul - r) / d, 0.15, 1.0))) if d > 0.05 else np.exp(lk)


def quitar(t):
    """las fotos y la nube, como salieron del móvil"""
    shutil.rmtree(t.ruta("fotos_luz"), ignore_errors=True); f = t.ruta("nube.npz")
    if os.path.exists(f):
        z = dict(np.load(f))
        if "rgb_crudo" in z: z["rgb"] = z.pop("rgb_crudo"); np.savez_compressed(f, **z)


def neutros(P, Q, N, objs, H):
    """los puntos (con su color ya igualado) del techo, de las paredes por encima de los muebles y de cada cama → {qué: color}"""
    en = np.zeros(len(P), bool); out = {}
    for o in objs:
        b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = P[:, :2] - [b["cx"], b["cy"]]; m = (np.abs(d @ [c, s]) < b["sx"] / 2 + 0.05) & (np.abs(d @ [-s, c]) < b["sy"] / 2 + 0.05) & (P[:, 2] < b["z1"] + 0.05) & (P[:, 2] > b["z0"] - 0.05)
        if o["tipo"] == "cama":
            q = m & (P[:, 2] > b["z0"] + 0.5 * (b["z1"] - b["z0"])) & (np.abs(N[:, 2]) > 0.5)
            if q.sum() > 25: out["cama", o["id"]] = np.median(Q[q], 0)
        elif o["tipo"] in BLANCOS and m.sum() > 25: q = Q[m]; l = q @ PESO; out[o["tipo"], o["id"]] = np.median(q[(l >= np.percentile(l, 45)) & (l <= np.percentile(l, 92))], 0)
        en |= m
    te = (P[:, 2] > H - 0.15) & (np.abs(N[:, 2]) > 0.8); pa = ~en & (np.abs(N[:, 2]) < 0.25) & (P[:, 2] > 1.1) & (P[:, 2] < 0.9 * H)
    if te.sum() > 40: out["techo"] = np.median(Q[te], 0)
    if pa.sum() > 80: out["paredes"] = np.median(Q[pa], 0)
    return out


def medir(t, cams, objs, H, P, Q, N, notas=None):
    """→ (tinte de la casa o None, [(tinte, peso, qué)])"""
    M = neutros(P, Q, N, objs, H); cal = lambda c: math.log(max(2.0, c[0]) / max(2.0, c[2])); R = []
    if not M or max(cal(c) for c in M.values()) < 0.33: return None, []       # nada tira a naranja: ni se pregunta
    import plantas, verificador
    M_ = verificador._siglip() if notas is None else None; notas = notas or (lambda I, D: plantas._por_foto(M_, I, D)); I = [Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB") for c in cams[:: max(1, len(cams) // 20)]]; I = [Image.fromarray(np.rot90(np.asarray(i), verificador.giro(c)).copy()) for i, c in zip(I, cams[:: max(1, len(cams) // 20)])]
    v = np.asarray(notas(I, {"cerca": ["a close-up of an object", "a photo of the floor", "a blurry photo"], "pared": ["a room with painted walls", "a bedroom with bare walls", "a living room wall"], "techo": ["a photo of the ceiling", "the ceiling of a room"]})); me = lambda k, n: [I[i] for i in np.argsort(-v[:, k])[:n]]; di = lambda F, T: dict(zip(LAB, np.asarray(notas(F, {c: [q.format(c) for q in T] for c in LAB})).mean(0)))
    if "techo" in M:
        b = float(np.asarray(notas(me(2, 5), TECHO)).mean(0)[0])
        if b > 0.5: R.append((tinte(M["techo"], (0, 3)), 1.2, "techo"))
    if "paredes" in M: ab, f = dicho(di(me(1, 8), ("a room with {} walls", "{} painted walls"))); R.append((tinte(M["paredes"], ab), 1.0 * f, "paredes"))
    R += [(tinte(M[o["tipo"], o["id"]], (0, 3)), BLANCOS[o["tipo"]], o.get("nombre", o["tipo"])) for o in objs if o["tipo"] in BLANCOS and (o["tipo"], o["id"]) in M]
    for o in objs:
        if ("cama", o["id"]) not in M: continue
        try: F = [f[0] for f in verificador.recortes(cams, o, P, n=4)]
        except Exception: F = []
        if F: ab, f = dicho(di(F, ("a bed with {} bedding", "a {} duvet cover"))); R.append((tinte(M["cama", o["id"]], ab), 0.6 * f, o.get("nombre", "cama")))
    return juntar(R), R


def poner(t, objs, cams, H, notas=None):
    """corrige fotos, nube y colores de los muebles si la luz de la casa tira mucho a naranja → [r, g, b] por lo que se multiplica, o None"""
    from scipy.spatial import cKDTree
    quitar(t); COL = lambda o: [k for k in o if k.startswith("color") and k != "colores" and isinstance(o[k], (list, tuple)) and len(o[k]) == 3 and not isinstance(o[k][0], (list, tuple))]
    def por(o, k_):
        f = lambda c: [int(v) for v in np.clip(np.array(c, float) * k_, 0, 255)]
        for k in COL(o): o[k] = f(o[k])
        if o.get("colores"): o["colores"] = [f(c) for c in o["colores"]]
    for o in objs:                                                            # si ya venían corregidos (se vuelve a montar la escena), se deshace
        a = o.pop("luz", None)
        if a: por(o, 1 / np.array(a, float))
    for c in cams: c.dir_fotos = t.ruta("fotos"); c.libre()
    z = dict(np.load(t.ruta("nube.npz"))); X = z["xyz"]; N = z["n"] if "n" in z else None
    if N is None: return None
    P, Q = g.igualar_fotos(cams, X, n=9000); D = np.log(np.array([c.gan for c in cams], float)); D = D - (D @ PESO)[:, None]; D = 2.0 * (D - np.median(D, 0))      # lo que cada foto se aparta en tono (igualar_fotos da la mitad)
    for c in cams: c.gan = np.ones(3, np.float32)
    x, R = medir(t, cams, objs, H, P, Q, N[cKDTree(X).query(P)[1]], notas); q = cuanto(x)
    if R: t.log("luz de la casa: tira a naranja " + ", ".join(f"{n} {r[0] - r[2]:+.2f}" for r, _, n in R) + f" → {x[0] - x[2]:+.2f}" + (f": fotos × {np.round(q, 2).tolist()}" if q is not None else ", lo normal"))
    if q is None: return None
    for c, d in zip(cams, D):
        f = os.path.join(t.ruta("fotos"), c.nombre); s = t.ruta("fotos_luz", c.nombre); os.makedirs(os.path.dirname(s), exist_ok=True); im = np.asarray(Image.open(f).convert("RGB")); k = np.log(q) + 0.85 * np.clip(d, -0.35, 0.35); Image.fromarray(corregir(im, sin_pasarse(im, np.exp(k - float(k @ PESO))))).save(s, quality=95); c.dir_fotos = t.ruta("fotos_luz"); c.libre()
    z["rgb_crudo"] = z["rgb"]; z["rgb"] = np.clip(z["rgb"].astype(np.float32) * q, 0, 255).astype(np.uint8); np.savez_compressed(t.ruta("nube.npz"), **z); q = [round(float(v), 4) for v in q]
    for o in objs: por(o, np.array(q)); o["luz"] = q
    return q
