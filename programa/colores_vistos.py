"""(25 dic) El color de sillas, sillones y sofás, por su nombre. La nube mezcla el asiento con la mesa de al lado, el suelo que se ve entre las patas y la base: una silla de oficina rosa con la base blanca salía gris con la base cromada.
SigLIP mira sus fotos y dice de qué color es («a pink office chair»); el tono exacto sale de los puntos de esas fotos que son de ese color, los del centro primero."""
import math
import numpy as np
from PIL import Image

NOMBRE = {"silla": "chair", "oficina": "office chair", "sofa": "sofa", "sillon": "armchair", "butaca": "armchair", "taburete": "stool", "puf": "pouf"}
#            cómo se le pregunta                    matiz (grados)  viveza       claridad
COLOR = {"blanco": (("white",), None, (0, 16), (62, 101)), "gris claro": (("light gray",), None, (0, 10), (52, 88)), "gris": (("gray",), None, (0, 10), (32, 70)), "gris oscuro": (("dark gray", "charcoal"), None, (0, 10), (12, 48)), "negro": (("black",), None, (0, 12), (0, 32)),
         "crema": (("beige", "cream colored"), (45, 110), (4, 30), (55, 100)), "marrón claro": (("light brown", "tan"), (35, 90), (12, 50), (35, 78)), "marrón": (("brown", "dark brown"), (10, 90), (6, 45), (8, 48)), "rojo": (("red",), (0, 50), (28, 120), (15, 70)), "granate": (("burgundy", "dark red"), (-25, 45), (12, 60), (8, 45)),
         "rosa": (("pink",), (-60, 42), (6, 80), (42, 95)), "naranja": (("orange",), (38, 78), (32, 130), (35, 85)), "amarillo": (("yellow", "mustard yellow"), (68, 108), (28, 130), (40, 97)), "verde": (("green", "olive green"), (98, 190), (7, 100), (15, 90)), "verde oscuro": (("dark green",), (100, 195), (5, 60), (6, 45)),
         "turquesa": (("turquoise", "teal"), (165, 245), (8, 80), (15, 90)), "azul claro": (("light blue",), (205, 300), (5, 60), (50, 92)), "azul": (("blue",), (225, 305), (10, 110), (15, 70)), "azul marino": (("navy blue", "dark blue"), (220, 310), (4, 60), (4, 40)), "morado": (("purple", "lilac"), (285, 350), (8, 90), (12, 85))}
CERCA = [("blanco", "gris claro", "crema"), ("gris claro", "gris"), ("gris", "gris oscuro"), ("gris oscuro", "negro"), ("marrón", "negro"), ("crema", "marrón claro"), ("marrón claro", "marrón"), ("rojo", "granate"), ("rosa", "morado"), ("rosa", "rojo"), ("naranja", "rojo"), ("naranja", "amarillo"), ("verde", "verde oscuro"), ("verde", "turquesa"), ("azul", "azul claro", "azul marino"), ("azul claro", "turquesa"), ("azul marino", "negro")]


def lab(q):
    """RGB de 0 a 255 → L, a, b"""
    import cv2
    q = np.asarray(q, np.float32); return cv2.cvtColor((q.reshape(1, -1, 3) / 255).astype(np.float32), cv2.COLOR_RGB2LAB)[0].reshape(q.shape)


def es_de(L, n):
    """qué puntos (en Lab) son de ese color"""
    _, h, c, l = COLOR[n]; C = np.hypot(L[..., 1], L[..., 2]); m = (C >= c[0]) & (C < c[1]) & (L[..., 0] >= l[0]) & (L[..., 0] < l[1])
    if h is not None: H = np.degrees(np.arctan2(L[..., 2], L[..., 1])); m &= ((H - h[0]) % 360) <= h[1] - h[0]
    return m


def nombrar(M, fotos, cosa):
    """→ {color: probabilidad}, media de sus fotos"""
    import plantas
    return plantas._notas(M, fotos, {k: [f"a {q} {cosa}" for q in v[0]] for k, v in COLOR.items()})


def medir(fotos, n, minimo=0.035):
    """el tono exacto: la mediana de los puntos de ese color, contando más los del centro de la foto → (color, qué parte de la foto es) o None"""
    Q, W, T = [], [], 0.0
    for f in fotos:
        a = np.asarray(f.convert("RGB").resize((96, 96), Image.BOX)).astype(np.float32); yy, xx = np.mgrid[0:96, 0:96] / 95.0 - 0.5; w = np.exp(-(xx ** 2 + yy ** 2) / (2 * 0.26 ** 2)); L = lab(a); m = np.any([es_de(L, k) for k in ([n] if isinstance(n, str) else n)], 0); Q.append(a[m]); W.append(w[m]); T += w.sum()
    q, w = np.concatenate(Q), np.concatenate(W)
    if w.sum() < minimo * T or len(q) < 40: return None
    l = q.sum(1); o = np.argsort(l); ac = np.cumsum(w[o]) / w.sum(); a, b = l[o[np.searchsorted(ac, 0.30)]], l[o[min(len(o) - 1, np.searchsorted(ac, 0.92))]]; k = (l >= a) & (l <= b); return np.median(q[k], 0), float(w.sum() / T)      # sin lo más oscuro (la sombra) ni los brillos


def mirar(o, cams, X, M, n=4):
    """→ dict(color, voto, rgb, parte, notas) o None. El voto suma los colores vecinos (un gris y un gris oscuro no se llevan la contraria)"""
    import verificador
    c = "oficina" if o.get("estilo") == "oficina" else "butaca" if o.get("estilo") == "butaca" else "puf" if o.get("estilo") == "puf" else "taburete" if o.get("estilo") == "taburete" else o["tipo"]
    try: F = [f[0] for f in verificador.recortes(cams, dict(o, caja=o.get("caja_vista") or o["caja"]), X, n=n)]
    except Exception: return None
    if not F or c not in NOMBRE: return None
    d = nombrar(M, F, NOMBRE[c]); k = max(d, key=d.get); v = d[k] + max((sum(d[q] for q in g if q != k) for g in CERCA if k in g), default=0.0); ve_ = [k] + sorted({q for g in CERCA if k in g for q in g if q != k and d[q] > 0.15}); r = medir(F, ve_ if len(ve_) > 1 and k in ("rosa", "rojo", "naranja", "granate") else k); return dict(color=k, solo=round(d[k], 2), voto=round(v, 2), rgb=None if r is None else [int(x) for x in r[0]], parte=0.0 if r is None else round(r[1], 3), notas={q: round(x, 2) for q, x in sorted(d.items(), key=lambda z: -z[1])[:4]}, fotos=F)


BASE = {"blancas": ["an office chair with a white plastic base and white wheels", "a white and colored children's desk chair with a white frame"], "negras": ["an office chair with a black base and black wheels"], "metal": ["an office chair with a shiny chrome metal base", "an office chair with a silver aluminium base"]}
DE_MADERA = ("tubo", "madera", "palillos", "clasica", "cruz", "rejilla", "taburete", "plegable")      # en estas el color que se nombra es el de la madera, y ya se mide aparte


def al_color(o, c):
    """(1 ene) los sofás y los sillones se dibujan con «colores», no con «color»: uno crema reconocido como crema salía igual de oscuro (48458452)"""
    o["color"] = list(c)
    if o.get("colores") and not (o.get("tela") or {}).get("img"): o["colores"] = [list(c)] + o["colores"][1:]


def poner(t, objs, cams, X, M=None):
    """el color de las sillas forradas, los sillones y los sofás donde SigLIP lo dice sin dudar, y la base de las de oficina → cuántos cambia"""
    import plantas, verificador
    M = M or verificador._siglip(); n = 0; dudas = {}
    for o in objs:
        if o["tipo"] not in ("silla", "sofa", "sillon") or o["tipo"] == "silla" and o.get("estilo") in DE_MADERA: continue
        r = mirar(o, cams, X, M)
        if not r: continue
        nom = o.get("nombre", o["tipo"])
        if o.get("estilo") == "oficina":
            b = plantas._notas(M, r["fotos"], BASE); k = max(b, key=b.get)
            if b[k] > 0.60: o["patas_que"] = k; o["color_patas"] = {"blancas": [232, 231, 228], "negras": [30, 30, 32], "metal": [200, 200, 202]}[k]; t.log(f"{nom}: base {k} ({b[k]:.2f})")
        if r["rgb"] is not None and r["solo"] < 0.55 and o["tipo"] == "silla": dudas.setdefault(o.get("estilo"), []).append((o, r))
        if r["solo"] < 0.55 or r["rgb"] is None or r["parte"] < 0.05: continue
        g_ = o.get("_gan"); c = [int(v) for v in np.clip(np.array(r["rgb"], float) * (np.ones(3) if g_ is None else np.array(g_, float)), 0, 250)]; d = float(np.linalg.norm(lab(np.array(c, float)) - lab(np.array(o["color"], float))))
        if d < 6: continue
        t.log(f"{nom}: es de color {r['color']} ({r['solo']:.2f}): {[int(v) for v in o['color']]} → {c}"); al_color(o, c); n += 1
    for es, L in dudas.items():
        if es in ("tapizada", "patin", "barra_patas", None) and len(L) >= 3:
            try:
                k_ = asiento_claro(t, es, L, M)
                if k_: n += k_; continue
            except Exception as e_: t.log(f"asiento de otro color: {type(e_).__name__} {e_}")
        n += juntas(t, es, L)
    return n


DOS = {"dos": ["a wooden chair with a light cream upholstered seat", "a wooden chair frame with a fabric seat of a different color"], "uno": ["a chair completely upholstered in brown leather", "an all wooden brown chair", "a chair in a single color"], "patas": ["an upholstered chair with thin legs"]}


def asiento_claro(t, estilo, L, M, notas=None):
    """(1 ene) cinco sillas de madera de cerezo con el asiento y el respaldo de tela crema: «entre todas, marrón» nombraba la madera, y la tela salía del mismo naranja. Si la mitad de las fotos que mejor lo ven dicen que son dos materiales y la tela clara ocupa
    un buen trozo, la tela es la clara y la madera, la del color cálido → cuántas cambia"""
    if sum(r["color"] in CALIDOS for _, r in L) < 0.6 * len(L): return 0
    F = [f for _, r in L for f in r["fotos"]]
    if notas is None:
        import plantas
        notas = plantas._por_foto(M, F, DOS)[:, 0]
    v = float(np.sort(np.asarray(notas, float))[::-1][:max(1, len(F) // 2)].mean()); q = medir(F, "crema")
    if v < 0.42 or q is None or q[1] < 0.16: return 0
    ma = [np.array(o["color_patas"], float) for o, _ in L if o.get("color_patas") and lab(np.array(o["color_patas"], float))[2] > 12 and sum(o["color_patas"]) < 420]; w = np.median(ma, 0) if ma else None
    for o, _ in L:
        g = np.ones(3) if o.get("_gan") is None else np.array(o["_gan"], float); c = q[0] * g; o["color"] = [int(x) for x in c * min(1.0, 228 / max(1.0, float(c.max())))]      # sin quemarla: al subirla con la luz de la casa se iba a amarillo limón
        if w is not None: o["color_patas"] = [int(x) for x in w]
    t.log(f"{len(L)} sillas iguales ({estilo}): de madera con la tela clara ({v:.2f}; ocupa el {100 * q[1]:.0f} %): tela {L[0][0]['color']}" + (f", madera {L[0][0]['color_patas']}" if w is not None else "")); return len(L)


CALIDOS = ("marrón claro", "marrón", "naranja", "amarillo")


def juntas(t, estilo, L):
    """(29 dic) seis sillas iguales de madera curvada debajo de una mesa de cristal: de una en una, ninguna llega a la mitad de los votos (marrón, marrón claro, naranja…), y se quedaban con el gris verdoso de la mezcla con el suelo. Entre todas, si casi todas dicen un color cálido, es ese → cuántas cambia"""
    if len(L) < 3 or sum(r["color"] in CALIDOS for _, r in L) < 0.8 * len(L): return 0
    c = np.median([np.array(r["rgb"], float) * (np.ones(3) if o.get("_gan") is None else np.array(o["_gan"], float)) for o, r in L if r["color"] in CALIDOS], 0); q = lab(c); viv = float(np.hypot(q[1], q[2]))
    if viv < 18 or not c[0] > c[1] > c[2]: return 0
    n = 0
    for o, _ in L:
        p = lab(np.array(o["color"], float))
        if np.hypot(p[1], p[2]) < viv - 5: o["color"] = [int(v) for v in np.clip(c, 0, 250)]; n += 1
    if n: t.log(f"{len(L)} sillas iguales ({estilo}): entre todas, de un color cálido ({', '.join(sorted({r['color'] for _, r in L}))}): {[int(v) for v in c]} en {n}")
    return n
