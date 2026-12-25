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


def sin_azular(antes, c):
    """(25 dic) lo que en la foto tiraba a naranja y al corregirlo queda azul es que era blanco y le daba otra luz (la sábana junto a la puerta): se deja casi neutro. Lo que ya salía gris o azul con luz de bombilla es azul de verdad y azul se queda"""
    a, c = np.asarray(antes, np.float32), np.asarray(c, np.float32); r = np.maximum(a[..., 2], 3) / np.maximum(a[..., 0], 3); k = np.where(c[..., 2] > c[..., 0], 0.9 * np.clip((1.03 - r) / 0.17, 0, 1), 0)[..., None]
    l = (c * PESO.astype(np.float32)).sum(-1, keepdims=True); return c * (1 - k) + l * k


def corregir(im, q):
    """una foto (uint8) con cada canal × q; lo quemado (la bombilla, la ventana) se queda como está: al subirle el azul saldría celeste"""
    I = im.astype(np.float32); t = np.clip((I.max(-1) - 232) / 20, 0, 1)[..., None]; return np.clip(sin_azular(I, I * (np.asarray(q, np.float32) * (1 - t) + t)), 0, 255).astype(np.uint8)


def recolorear(cams, X, viejo, fotos=130, n=13):
    """(25 dic) el color de cada punto de la nube, sacado otra vez de las fotos ya corregidas (la mediana de las que lo ven, con el brillo igualado). Multiplicar la nube entera por lo mismo no bastaba: junto a la lámpara la
    colcha blanca seguía saliendo marrón, aunque en su foto ya fuera blanca. Donde se ve poco se queda el de antes. viejo: su color de ahora"""
    N = len(X); A = np.zeros((N, n, 3), np.uint8); K = np.zeros(N, int); g.igualar_fotos(cams, X, n=6000); sel = cams[:: max(1, len(cams) // fotos)]; B = X.astype(np.float32)
    for i in np.random.default_rng(0).permutation(len(sel)):
        c = sel[i]; j = np.flatnonzero(K < n)
        if len(j) < 100: break
        ok, u, v, _ = g.visibles(c, B[j]); j, u, v = j[ok], u[ok], v[ok]
        if len(j): px = c.imagen()[v.astype(int), u.astype(int)]; m = (px.max(1) < 251) & (px.max(1) > 8); j = j[m]; A[j, K[j]] = np.clip(px[m] * float(np.mean(c.gan)), 0, 255); K[j] += 1
        c.libre()
    for c in cams: c.gan = np.ones(3, np.float32)
    out = viejo.astype(np.float32).copy(); h = K >= 3
    for k in range(3, n + 1):
        i = np.flatnonzero(K == k)
        for a in range(0, len(i), 60000): out[i[a:a + 60000]] = np.median(A[i[a:a + 60000], :k], 1)
    if h.sum() > 500: f = float(np.median(viejo[h] @ PESO) / max(1.0, np.median(out[h] @ PESO))); out[h] *= f      # la claridad de siempre: lo que cambia es el color
    return np.clip(out, 0, 255).astype(np.uint8), h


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
    """los puntos (con su color ya igualado) del techo, de las paredes por encima de los muebles y de cada cama → {qué: color}. En neutros.donde quedan qué puntos son de cada cosa"""
    en = np.zeros(len(P), bool); out = {}; neutros.donde = D = {}
    for o in objs:
        b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = P[:, :2] - [b["cx"], b["cy"]]; m = (np.abs(d @ [c, s]) < b["sx"] / 2 + 0.05) & (np.abs(d @ [-s, c]) < b["sy"] / 2 + 0.05) & (P[:, 2] < b["z1"] + 0.05) & (P[:, 2] > b["z0"] - 0.05)
        if o["tipo"] == "cama":
            q = m & (P[:, 2] > b["z0"] + 0.5 * (b["z1"] - b["z0"])) & (np.abs(N[:, 2]) > 0.5)
            if q.sum() > 25: out["cama", o["id"]] = np.median(Q[q], 0); D["cama", o["id"]] = np.flatnonzero(q)
        elif o["tipo"] in BLANCOS and m.sum() > 25: q = Q[m]; l = q @ PESO; D[o["tipo"], o["id"]] = np.flatnonzero(m); out[o["tipo"], o["id"]] = np.median(q[(l >= np.percentile(l, 45)) & (l <= np.percentile(l, 92))], 0)
        en |= m
    te = (P[:, 2] > H - 0.15) & (np.abs(N[:, 2]) > 0.8); pa = ~en & (np.abs(N[:, 2]) < 0.25) & (P[:, 2] > 1.1) & (P[:, 2] < 0.9 * H)
    if te.sum() > 40: out["techo"] = np.median(Q[te], 0); D["techo"] = np.flatnonzero(te)
    if pa.sum() > 80: out["paredes"] = np.median(Q[pa], 0); D["paredes"] = np.flatnonzero(pa)
    return out


def medir(t, cams, objs, H, P, Q, N, notas=None):
    """→ (tinte de la casa o None, [(tinte, peso, qué)]). En medir.refs, [(qué puntos, el (a, b) que tendrían que tener, peso)]"""
    medir.refs = Z = []
    M = neutros(P, Q, N, objs, H); cal = lambda c: math.log(max(2.0, c[0]) / max(2.0, c[2])); R = []
    if not M or max(cal(c) for c in M.values()) < 0.33: return None, []       # nada tira a naranja: ni se pregunta
    import plantas, verificador
    M_ = verificador._siglip() if notas is None else None; notas = notas or (lambda I, D: plantas._por_foto(M_, I, D)); I = [Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB") for c in cams[:: max(1, len(cams) // 20)]]; I = [Image.fromarray(np.rot90(np.asarray(i), verificador.giro(c)).copy()) for i, c in zip(I, cams[:: max(1, len(cams) // 20)])]
    v = np.asarray(notas(I, {"cerca": ["a close-up of an object", "a photo of the floor", "a blurry photo"], "pared": ["a room with painted walls", "a bedroom with bare walls", "a living room wall"], "techo": ["a photo of the ceiling", "the ceiling of a room"]})); me = lambda k, n: [I[i] for i in np.argsort(-v[:, k])[:n]]; di = lambda F, T: dict(zip(LAB, np.asarray(notas(F, {c: [q.format(c) for q in T] for c in LAB})).mean(0)))
    if "techo" in M:
        b = float(np.asarray(notas(me(2, 5), TECHO)).mean(0)[0])
        if b > 0.5: R.append((tinte(M["techo"], (0, 3)), 1.2, "techo")); Z.append((neutros.donde["techo"], (0, 3), 1.2))
    if "paredes" in M: ab, f = dicho(di(me(1, 8), ("a room with {} walls", "{} painted walls"))); R.append((tinte(M["paredes"], ab), 1.0 * f, "paredes")); Z.append((neutros.donde["paredes"], ab, 0.6 * f))
    R += [(tinte(M[o["tipo"], o["id"]], (0, 3)), BLANCOS[o["tipo"]], o.get("nombre", o["tipo"])) for o in objs if o["tipo"] in BLANCOS and (o["tipo"], o["id"]) in M]
    for o in objs:
        if ("cama", o["id"]) not in M: continue
        try: F = [f[0] for f in verificador.recortes(cams, o, P, n=4)]
        except Exception: F = []
        if F: ab, f = dicho(di(F, ("a bed with {} bedding", "a {} duvet cover"))); R.append((tinte(M["cama", o["id"]], ab), 0.6 * f, o.get("nombre", "cama"))); Z.append((neutros.donde["cama", o["id"]], ab, 1.5 * f if np.hypot(*ab) < 9 else 0.4 * f))
    return juntar(R), R


def de_la_foto(c, P, refs, x0, minimo=25):
    """(25 dic) el tinte de esta foto, por lo que se ve en ella que tendría que ser neutro: el móvil cambia el blanco sobre la marcha y al lado de una lámpara la luz es otra. Con lo mismo para todas, la mitad de las fotos
    se quedaba naranja y la otra mitad azulada. x0: lo que se espera de ella por las demás"""
    S, W = 0.35 * np.asarray(x0, float), 0.35; im = None
    for i, ab, p in refs:
        ok, u, v, _ = g.visibles(c, P[i])
        if ok.sum() < minimo: continue
        im = c.imagen() if im is None else im; px = im[v[ok].astype(int), u[ok].astype(int)]; px = px[(px.max(1) < 246) & (px.max(1) > 25)]
        if len(px) < minimo: continue
        k = p * min(1.0, len(px) / 150); S = S + k * tinte(np.median(px, 0), ab); W += k
    c.libre(); return S / W


def poner(t, objs, cams, H, notas=None):
    """corrige fotos, nube y colores de los muebles si la luz de la casa tira mucho a naranja → [r, g, b] por lo que se multiplica, o None"""
    from scipy.spatial import cKDTree
    quitar(t); COL = lambda o: [k for k in o if k.startswith("color") and k != "colores" and isinstance(o[k], (list, tuple)) and len(o[k]) == 3 and not isinstance(o[k][0], (list, tuple))]
    def por(o, k_):
        lampara = str(o.get("tipo", "")).startswith("lampara")
        def f(c):
            q_ = np.array(c, float) * k_
            if lampara and c[0] >= c[1] >= c[2]: l = float(q_ @ PESO); q_ = np.array([1.03 * l, 0.99 * l, 0.90 * l])      # (25 dic) una pantalla encendida se ve del color de su bombilla: es crema, no amarilla ni (al corregirla) turquesa
            return [int(v) for v in np.clip(q_, 0, 255)]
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
    refs = medir.refs if CFG.get("luz_en_cada_foto", True) else []; TI = np.array([de_la_foto(c, P, refs, x - np.clip(d, -0.35, 0.35)) for c, d in zip(cams, D)]); T2 = np.array([np.median(TI[max(0, i - 2):i + 3], 0) for i in range(len(TI))])      # (con sus vecinas: una foto suelta puede engañar)
    if refs: t.log(f"  foto a foto: de {np.percentile(T2[:, 0] - T2[:, 2], 5):+.2f} a {np.percentile(T2[:, 0] - T2[:, 2], 95):+.2f}")
    for c, x_ in zip(cams, T2):
        f = os.path.join(t.ruta("fotos"), c.nombre); s = t.ruta("fotos_luz", c.nombre); os.makedirs(os.path.dirname(s), exist_ok=True); im = np.asarray(Image.open(f).convert("RGB")); k = -0.92 * x_ * min(1.0, 1.4 / max(1e-6, abs(x_[0] - x_[2]))); k = np.exp(k - float(k @ PESO)); Image.fromarray(corregir(im, sin_pasarse(im, k))).save(s, quality=95); c.dir_fotos = t.ruta("fotos_luz"); c.libre()
    z["rgb_crudo"] = z["rgb"]; z["rgb"] = np.clip(z["rgb"].astype(np.float32) * q, 0, 255).astype(np.uint8); IX = None
    if CFG.get("luz_en_cada_punto", True):
        z["rgb"], h = recolorear(cams, X, z["rgb"]); f = t.ruta("objetos_idx.npz"); IX = np.load(f) if os.path.exists(f) else None; t.log(f"  color de la nube, otra vez de las fotos corregidas: {100 * h.mean():.0f} % de los puntos")
    np.savez_compressed(t.ruta("nube.npz"), **z); q = [round(float(v), 4) for v in q]
    for o in objs:
        k = np.array(q); i = IX[str(o["id"])] if IX is not None and str(o.get("id")) in IX.files else []
        if len(i) >= 60 and max(i) < len(X):                                  # cada mueble, lo que cambian sus puntos: no todos tienen la misma luz
            a, b = np.median(z["rgb_crudo"][i], 0), np.median(z["rgb"][i], 0); k = np.clip(b / np.maximum(a, 3), 0.4, 4.0)
        por(o, k); o["luz"] = [round(float(v), 4) for v in k]
    return q


def madera_creible(c, tope=40.0):
    """(25 dic) la madera con luz de bombilla llega sin nada de azul (167, 97, 2): no hay madera así. La misma claridad, el tono dentro de lo que es madera y la viveza con un tope → el color"""
    from colores_vistos import lab
    L, a, b = [float(v) for v in lab(np.array(c[:3], float))]; C, h = math.hypot(a, b), math.degrees(math.atan2(b, a))
    if C <= tope or not 20 < h < 100: return [int(v) for v in c[:3]]
    h = math.radians(min(76.0, max(48.0, h))); return [int(round(float(v))) for v in np.clip(a_rgb(L, tope * math.cos(h), tope * math.sin(h)), 0, 255)]


def maderas(t, objs, tope=40.0):
    """todas las maderas de la casa (muebles, patas, camas, marcos) con un color creíble → cuántas cambia"""
    es = lambda c: isinstance(c, (list, tuple)) and len(c) >= 3 and c[0] >= c[1] >= c[2] and max(c[:3]) - min(c[:3]) > 0.35 * max(c[:3]); n = 0
    def mira(d, K):
        nonlocal n
        for k in K:
            if es(d.get(k)):
                c = madera_creible(d[k], tope)
                if max(abs(a - b) for a, b in zip(c, d[k])) > 3: d[k] = c; n += 1
    for o in objs:
        if o["tipo"] in ("armario", "mueble_bajo", "estanteria", "mesa", "mesita", "silla") and not (o["tipo"] == "silla" and o.get("estilo") in ("oficina", "tapizada", "concha")):
            mira(o, ("color", "color_frente", "color_lados", "color_tapa", "color_tablero", "color_patas")); [mira(p, ("color",)) for p in o.get("paneles") or []]
        elif o["tipo"] == "cama" and o.get("cama"): mira(o["cama"], ("color_base", "color_cabecero", "color_brazos", "color_armazon"))
    if n: t.log(f"  maderas demasiado vivas por la bombilla: {n} colores, más apagados")
    return n
