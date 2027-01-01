"""(24 dic) Las cosas de encima de los muebles (y del suelo): jarrones, libros, el ordenador, cuencos, velas, relojes, la cafetera… Una casa sin nada encima parece de exposición.
Se buscan en unas pocas fotos que enseñen bien cada tapa; la base de cada cosa se lleva al plano del mueble donde se apoya (así se sabe dónde está y cuánto mide de verdad) y solo se queda
lo que se ha visto en dos fotos, o en una muy clara. Los modelos, en modelos_cosas.py."""
import math, os
import numpy as np
from PIL import Image
import geometria as g
import verificador as ve
from cojines import desgirar
from comun import CFG

TEXTOS = ("vase. potted plant. book. laptop. computer monitor. keyboard. printer. picture frame. candle. clock.", "bottle. bowl. cup. jar. basket. box. microwave. coffee machine. kettle. toaster. speaker.")
# etiqueta → (tipo, ancho mínimo y máximo, alto mínimo y máximo, fondo / ancho)
QUE = {"vase": ("jarron", .05, .45, .08, .9, 1.0), "potted plant": ("planta", .08, .9, .1, 1.6, 1.0), "plant": ("planta", .08, .9, .1, 1.6, 1.0), "book": ("libros", .08, .7, .015, .4, .7), "laptop": ("portatil", .22, .48, .01, .36, .7), "computer monitor": ("monitor", .3, 1.0, .2, .7, .3), "monitor": ("monitor", .3, 1.0, .2, .7, .3),
       "keyboard": ("teclado", .22, .55, .0, .12, .35), "printer": ("impresora", .25, .65, .1, .6, .8), "picture frame": ("marco", .07, .8, .08, 1.0, .12), "candle": ("vela", .03, .22, .04, .45, 1.0), "clock": ("reloj", .06, .4, .06, .45, .3), "bottle": ("botella", .04, .16, .1, .42, 1.0), "bowl": ("cuenco", .08, .5, .03, .25, 1.0),
       "cup": ("taza", .05, .15, .05, .18, 1.0), "jar": ("tarro", .05, .22, .06, .4, 1.0), "basket": ("cesta", .12, .7, .08, .7, .8), "box": ("caja", .08, .7, .04, .6, .7), "microwave": ("microondas", .34, .65, .18, .42, .75), "coffee machine": ("cafetera", .1, .45, .15, .5, 1.0), "kettle": ("hervidor", .1, .32, .12, .36, 1.0),
       "toaster": ("tostadora", .14, .45, .1, .32, .6), "speaker": ("altavoz", .06, .5, .06, .6, .9)}
# (25 dic) las que solo conoce el segundo detector (menudo.py)
QUE.update({"plate": ("plato", .10, .36, .005, .12, 1.0), "wine glass": ("copa", .045, .13, .10, .28, 1.0), "jug": ("jarra", .07, .26, .10, .40, 1.0), "teapot": ("tetera", .10, .32, .08, .30, .75), "pot": ("olla", .12, .44, .06, .36, 1.0), "toiletry": ("bote", .025, .15, .05, .34, .62), "remote": ("mando", .035, .26, .0, .07, .3),
            "telephone": ("telefono", .05, .26, .0, .28, .7), "tissue box": ("panuelos", .08, .30, .04, .17, .5), "stuffed toy": ("peluche", .08, .65, .08, .75, .7), "handbag": ("bolso", .14, .65, .10, .60, .42), "globe": ("globo", .12, .50, .18, .65, 1.0), "cutting board": ("tabla", .15, .50, .005, .48, .1),
            "toilet paper": ("papel", .08, .16, .06, .16, 1.0), "shoes": ("zapatos", .10, .45, .05, .32, .8), "suitcase": ("maleta", .25, .80, .20, .85, .4), "computer tower": ("torre", .10, .30, .25, .55, 2.2), "trash can": ("papelera", .13, .55, .15, .85, 1.0), "Lantern": ("vela", .08, .35, .14, .75, 1.0), "Frying Pan": ("sarten", .16, .5, .03, .25, 1.0), "Umbrella": ("paraguas", .05, .3, .5, 1.1, .5)})
FAMILIA = [{"jarron", "botella", "tarro", "vela", "taza", "bote", "jarra", "copa"}, {"cuenco", "taza", "plato"}, {"monitor", "portatil"}, {"caja", "impresora", "altavoz", "libros", "panuelos"}, {"microondas", "cafetera", "hervidor", "tostadora", "tetera", "jarra"}, {"cesta", "caja", "bolso"}, {"marco", "libros"}, {"olla", "cuenco", "tetera"}, {"mando", "telefono"}, {"planta", "jarron"}]
FONDO = {"libros": (.10, .26), "monitor": (.05, .22), "marco": (.015, .06), "reloj": (.03, .12), "teclado": (.10, .18), "tabla": (.012, .03), "mando": (.035, .06), "bolso": (.08, .22), "torre": (.30, .50)}


def apoyos(esc):
    """las superficies donde puede haber cosas → [dict(cx, cy, sx, sy, yaw, z, de)]"""
    S = []
    for o in esc["objetos"]:
        b = o["caja"]
        if o["tipo"] in ("mueble_bajo", "armario", "estanteria", "mesa", "mesita") and 0.2 < b["z1"] < (2.25 if o.get("balda") and o.get("desde_fotos") else 1.65) and not o.get("bajo_encimera"): S.append(dict(cx=b["cx"], cy=b["cy"], sx=b["sx"], sy=b["sy"], yaw=b["yaw"], z=b["z1"], de=o["id"], tras={"y0": (0, 1), "y1": (0, -1), "x0": (1, 0), "x1": (-1, 0)}.get(o.get("frente")) if o["tipo"] not in ("mesa", "mesita") or o.get("estilo") == "escritorio" else None))
    for i, e in enumerate(esc.get("encimeras") or []):
        w = next((w for w in esc["paredes"] if w["nombre"] == e["pared"]), None)
        if not w: continue
        a = np.array(w["a"], float); L = np.hypot(*(np.array(w["b"], float) - a)); eu = (np.array(w["b"], float) - a) / L; n = np.array([eu[1], -eu[0]]); f = float(e.get("fondo", 0.6)); c = a + eu * (e["u0"] + e["u1"]) / 2 + n * f / 2
        S.append(dict(cx=float(c[0]), cy=float(c[1]), sx=float(e["u1"] - e["u0"]), sy=f, yaw=float(math.atan2(eu[1], eu[0])), z=float(e["z"]), de=f"encimera{i}"))
    if CFG.get("cosas_en_alto", True): S += otros_apoyos(esc, {s["de"] for s in S})
    B = esc["medidas"]["caja"]; S.append(dict(cx=(B["x0"] + B["x1"]) / 2, cy=(B["y0"] + B["y1"]) / 2, sx=B["x1"] - B["x0"], sy=B["y1"] - B["y0"], yaw=0.0, z=0.0, de="suelo"))
    return S


COLGABLE = {"marco", "reloj", "tabla", "papel"}      # lo que se ve justo encima de un mueble alto o de una lavadora casi siempre cuelga de la pared
EN_LA_BANERA = {"bote", "botella", "vela", "tarro", "taza"}


def otros_apoyos(esc, ya=()):
    """(31 dic) encima de un armario de dos metros, de la nevera, de la lavadora y en el borde de la bañera también hay cosas: se veían en las fotos y se tiraban por no tener nada debajo (solo se miraban muebles de menos de 1,65 m). El radiador no: lo que se ve encima está en el alféizar (13 de 13), y de eso se ocupa repisas.py"""
    S = []; hay = {q[0] for q in QUE.values()}; techo = float((esc.get("medidas") or {}).get("alto") or 2.5)
    for o in esc["objetos"]:
        b, tp = o["caja"], o["tipo"]
        if o["id"] in ya or o.get("bajo_encimera"): continue
        d = dict(cx=b["cx"], cy=b["cy"], sx=b["sx"], sy=b["sy"], yaw=b["yaw"], z=b["z1"], de=o["id"], tras=None, solo=hay - COLGABLE)
        if tp in ("armario", "estanteria") and 1.65 <= b["z1"] < min(2.5, techo - 0.12): S.append(d)
        elif tp == "electrodomestico" and b["z0"] < 0.3 and 0.6 < b["z1"] < min(2.2, techo - 0.12) and o.get("estilo") not in ("horno", "cocina", "campana"): S.append(d)
        elif tp == "banera" and 0.38 < b["z1"] < 0.80: S.append(dict(d, solo=EN_LA_BANERA, borde=0.045))
    return S


def al_canto(s, u, v):
    """en una bañera las cosas están en el borde, no flotando sobre el agua: al canto que tenga más cerca"""
    a, b = s["sx"] / 2 - s["borde"], s["sy"] / 2 - s["borde"]
    return (math.copysign(a, u), float(np.clip(v, -b, b))) if a - abs(u) < b - abs(v) else (float(np.clip(u, -a, a)), math.copysign(b, v))


EN_SUELO = {"planta": 0.25, "cesta": 0.14, "caja": 0.14, "jarron": 0.28, "bolso": 0.18, "peluche": 0.20, "zapatos": 0.05, "maleta": 0.25, "torre": 0.28, "altavoz": 0.25, "papelera": 0.16, "marco": 0.28, "vela": 0.20, "jarra": 0.18, "olla": 0.14, "botella": 0.2}      # en el suelo, solo esto, y a partir de este alto


EN_CAMA = {"panuelos", "mando", "portatil", "tableta", "libros", "revista", "peluche", "bolso", "caja", "telefono", "bandeja", "cesta", "toalla", "juguete", "bolsa", "maleta"}      # lo que se deja encima de una cama


def camas(esc):
    """(25 dic) la cama también sostiene cosas: unos pañuelos, un mando, unas toallas dobladas. La colcha hace bulto, así que ahí se pide menos puntería con la altura"""
    return [dict(cx=o["caja"]["cx"], cy=o["caja"]["cy"], sx=o["caja"]["sx"] - 0.10, sy=o["caja"]["sy"] - 0.10, yaw=o["caja"]["yaw"], z=float(max(0.32, min(0.72, o["cama"]["alto_colchon"]))) + 0.032, de=o["id"], tras=None, solo=EN_CAMA, holgura=0.10) for o in esc["objetos"] if o["tipo"] == "cama" and (o.get("cama") or {}).get("alto_colchon")]


def al_borde(cosas, objs):
    """(30 dic) el jabón y el vaso que se ven en un lavabo están en su borde, no flotando sobre el seno: a la repisa de atrás, sin chocar con el grifo ni entre ellos → cuántas"""
    n = 0
    for o in objs:
        if o["tipo"] != "lavabo" or not o.get("sobre"): continue
        b = o["caja"]; fr = o.get("frente") or "y0"; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); g = -1 if fr[1] == "0" else 1; at = -np.array([-s, c] if fr[0] == "y" else [c, s]) * g; la = np.array([at[1], -at[0]]); W, F = (b["sx"], b["sy"]) if fr[0] == "y" else (b["sy"], b["sx"]); W, F = W / 2, F / 2; ya = []
        for d in cosas:
            p = np.array([d["x"], d["y"]]) - [b["cx"], b["cy"]]; u, v = float(p @ la), float(p @ at)
            if abs(u) > W or abs(v) > F or abs(d["z"] - b["z1"]) > 0.10: continue
            r = min(0.05, d["an"] / 2); u = (1 if u >= 0 else -1) * float(np.clip(abs(u), 0.07 + r, max(0.07 + r, W - 0.02 - r)))
            while any(abs(u - x) < r + y + 0.01 for x, y in ya) and abs(u) < W: u += 0.02 if u >= 0 else -0.02
            ya.append((u, r)); q = np.array([b["cx"], b["cy"]]) + la * u + at * (F - 0.055); d["x"], d["y"], d["z"] = float(q[0]), float(q[1]), float(b["z1"]); n += 1
    return n


def local(s, p): c, q = math.cos(s["yaw"]), math.sin(s["yaw"]); d = np.asarray(p, float)[..., :2] - [s["cx"], s["cy"]]; return d[..., 0] * c + d[..., 1] * q, -d[..., 0] * q + d[..., 1] * c


def fotos_de(cams, S, por=2, tope=22):
    """las fotos donde mejor se ve cada tapa, sin repetir → índices"""
    I = []
    for s in S:
        c, q = math.cos(s["yaw"]), math.sin(s["yaw"]); Q = np.array([[s["cx"] + c * u - q * v, s["cy"] + q * u + c * v, s["z"] + 0.03] for u in np.linspace(-.44, .44, 7) * s["sx"] for v in np.linspace(-.38, .38, 3) * s["sy"]]); V = []
        for i, k in enumerate(cams):
            al, d = k.C[2] - s["z"], float(np.hypot(k.C[0] - s["cx"], k.C[1] - s["cy"]))
            if al < 0.12 or d > 4.5: continue
            u, v, z = k.proyectar(Q); m = (z > 0.25) & (u > 4) & (v > 4) & (u < k.w - 4) & (v < k.h - 4)
            if m.mean() >= 0.5: V.append((float(m.mean()) * min(1.0, 1.7 / max(0.5, d)) * min(1.0, 0.45 + al / max(0.4, d)), i))
        n = 0
        for v, i in sorted(V, reverse=True)[:18]:
            if any(abs(i - j) < max(3, len(cams) // 45) for j in I): n += any(i == j for j in I); continue
            if g.visibles(cams[i], Q, margen=0.2, tol=0.1)[0].mean() < 0.4: cams[i].libre(); continue
            cams[i].libre(); I.append(i); n += 1
            if n >= por: break
    return I[:tope]


def rayo(c, px): d = np.linalg.inv(np.asarray(c.R)) @ np.array([(px[0] - c.cx) / c.fx, (px[1] - c.cy) / c.fy, 1.0]); return d


def color_de(im, a):
    """color de la cosa: el que más se repite en el centro de su recuadro"""
    x0, y0, x1, y1 = a; z = im[int(y0 + .25 * (y1 - y0)):int(y1 - .15 * (y1 - y0)) + 1, int(x0 + .3 * (x1 - x0)):int(x1 - .3 * (x1 - x0)) + 1].reshape(-1, 3).astype(float)
    if len(z) < 4: return [150, 140, 130]
    k = np.round(z / 28).astype(int); u, n = np.unique(k, axis=0, return_counts=True); m = np.abs(k - u[n.argmax()]).max(1) <= 1; return [int(v) for v in np.median(z[m], 0)]


PORQUE = None                                                                 # para mirar por qué se descarta cada señal: cosas.PORQUE = []


def _no(c, et, s, a, r):
    if PORQUE is not None: PORQUE.append((c.nombre, et, round(float(s), 2), tuple(round(float(x)) for x in a), r))


def ver(c, S, detectar, ocupado=lambda p: False):
    """lo que hay en una foto, ya puesto en su sitio → [dict(tipo, apoyo, u, v, an, al, voto, color, foto, ...)]"""
    k = ve.giro(c); im = np.rot90(np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")), k); H, W = im.shape[:2]; D = c.profundidad(); R = []; ga = np.array(getattr(c, "gan", np.ones(3)), float); f = Image.fromarray(np.ascontiguousarray(im))
    for et, s, u0, u1, v0, v1 in detectar(f, TEXTOS):
        q = next((QUE[x] for x in sorted(QUE, key=len, reverse=True) if x in et), None)
        if q is None or s < 0.30: continue
        a = (u0 * W, (1 - v1) * H, u1 * W, (1 - v0) * H); an_, al_ = a[2] - a[0], a[3] - a[1]
        if min(an_, al_) < 7 or an_ * al_ > 0.3 * W * H or a[0] < 2 or a[2] > W - 2 or a[3] > H - 2: _no(c, q[0], s, a, "pequeña" if min(an_, al_) < 7 else "borde"); continue                  # cortado por el borde de la foto: no se sabe cuánto mide
        cen = ((a[0] + a[2]) / 2, (a[1] + a[3]) / 2); ba = (cen[0], a[3] - 0.04 * al_); prof = []
        for px in (cen, (cen[0], a[3] - 0.12 * al_), (cen[0], min(H - 2, a[3] + 0.06 * al_ + 2)), (cen[0] - 0.2 * an_, a[3] - 0.2 * al_), (cen[0] + 0.2 * an_, a[3] - 0.2 * al_)):
            if D is None: break
            dc = desgirar(px, c.w, c.h, k); x, y = int(np.clip(dc[0] * D.shape[1] / c.w, 0, D.shape[1] - 1)), int(np.clip(dc[1] * D.shape[0] / c.h, 0, D.shape[0] - 1)); z_ = D[max(0, y - 1):y + 2, max(0, x - 1):x + 2]
            if (z_ > 0).any(): prof.append(float(np.median(z_[z_ > 0])))
        d = rayo(c, desgirar(ba, c.w, c.h, k)); mej = None
        for i, sup in enumerate(S):
            if abs(d[2]) < 1e-6: continue
            t = (sup["z"] - c.C[2]) / d[2]
            if t <= 0.2: continue
            p = c.C + d * t; lu, lv = local(sup, p); m = 0.05 + 0.12 * an_ * t / c.fx
            if abs(lu) > sup["sx"] / 2 + m or abs(lv) > sup["sy"] / 2 + m: continue
            zc = float((np.asarray(c.R) @ (p - c.C))[2])                       # distancia de la foto a la base
            if prof and min(abs(p_ - zc) for p_ in prof) > 0.12 + 0.06 * zc: continue
            if mej is None or t < mej[0]: mej = (t, i, p, zc)
        if mej is None and prof:                                              # mirando casi de canto, el plano no afina: manda la distancia medida
            for z_ in sorted(prof):
                p = c.C + d * z_
                for i, sup in enumerate(S[:-1]):
                    lu, lv = local(sup, p)
                    if abs(p[2] - sup["z"]) < 0.13 and abs(lu) < sup["sx"] / 2 + 0.10 and abs(lv) < sup["sy"] / 2 + 0.10: mej = (z_, i, p, z_); break
                if mej: break
        if mej is None: _no(c, q[0], s, a, "sin apoyo"); continue
        t, i, p, zc = mej; an = an_ * zc / c.fx; n = np.array([c.C[0] - p[0], c.C[1] - p[1]]); n /= max(1e-6, np.hypot(*n)); fo = an * q[5]; fo = float(np.clip(fo, *FONDO[q[0]])) if q[0] in FONDO else fo
        e = c.C[:2] - p[:2]; dt = rayo(c, desgirar((cen[0], a[1] + 0.02 * al_), c.w, c.h, k)); pc = p[:2] - n * fo / 2; r = ((pc - c.C[:2]) @ -n) / max(1e-6, dt[:2] @ -n); zt = float(c.C[2] + dt[2] * r); al = zt - S[i]["z"]
        if q[0] == "libros" and al < 0.03: al = 0.03
        if q[0] in ("teclado",) or q[0] == "portatil" and al < 0.12: al = 0.02
        if not (q[1] <= an <= q[2] and q[3] - 1e-6 <= al <= q[4]): _no(c, q[0], s, a, f"medida {100 * an:.0f}x{100 * al:.0f}"); continue
        if S[i]["de"] == "suelo" and (al < EN_SUELO.get(q[0], 9) or ocupado(pc)): _no(c, q[0], s, a, "suelo " + ("ocupado" if al >= EN_SUELO.get(q[0], 9) else f"no, {100 * al:.0f} cm")); continue
        lu, lv = local(S[i], pc); z_ = im[int(a[1]):int(a[3]) + 1, int(a[0]):int(a[2]) + 1]; yaw = math.atan2(n[1], n[0]) + math.pi / 2                       # el frente (−y propio) mira a quien hace la foto
        R.append(dict(tipo=q[0], apoyo=i, u=float(lu), v=float(lv), an=float(an), al=float(al), fo=float(fo), voto=float(s), mira=float(yaw), color=[int(x) for x in np.clip(np.array(color_de(im, a)) * ga, 0, 255)], foto=np.clip(z_ * ga, 0, 255).astype(np.uint8), lado=min(an_, al_)))
        if q[0] == "jarron":                                                  # (25 dic) el recuadro coge solo el jarrón: las flores están por encima, y a los lados
            xa, xb, ya = max(0, int(a[0] - 0.9 * an_)), min(W, int(a[2] + 0.9 * an_) + 1), max(0, int(a[1] - 1.9 * al_)); R[-1]["alta"] = np.clip(im[ya:int(a[3]) + 1, xa:xb] * ga, 0, 255).astype(np.uint8); R[-1]["px_m"] = float(c.fx / zc)
        if q[0] == "planta":                                                  # la maceta es lo de abajo
            z2 = im[int(a[3] - .2 * al_):int(a[3] - .04 * al_), int(cen[0] - .12 * an_):int(cen[0] + .12 * an_) + 1].reshape(-1, 3); R[-1]["maceta"] = [int(x) for x in np.clip(np.median(z2, 0) * ga, 0, 255)] if len(z2) else None
    PL = [q for q in R if q["tipo"] == "planta"]; fu = []
    for q in R:                                                               # el «jarrón» que hay dentro del recuadro de una planta es su maceta
        p = next((p for p in PL if q["tipo"] in ("jarron", "tarro", "cuenco", "taza", "cesta") and p["apoyo"] == q["apoyo"] and math.hypot(p["u"] - q["u"], p["v"] - q["v"]) < 0.5 * p["an"] + 0.05 and q["an"] < p["an"]), None)
        if p is not None: p["maceta"] = q["color"]; p["an_maceta"] = q["an"]; fu.append(id(q))
    c.libre(); return [q for q in R if id(q) not in fu]


def cuadro_recto(im):
    """(24 dic) un cuadro apoyado, visto de lado: su silueta (SAM), sus cuatro esquinas y a escuadra → imagen, o None"""
    import telas, cuadros
    from scipy import ndimage
    h, w = im.shape[:2]
    if min(h, w) < 40: return None
    M = telas.silueta(im, (1, 1, w - 2, h - 2)); lab, n = ndimage.label(ndimage.binary_opening(M, iterations=2))
    if not n: return None
    M = lab == 1 + int(np.argmax(ndimage.sum_labels(np.ones_like(lab), lab, range(1, n + 1)))); ys, xs = np.where(M)
    if M.mean() < 0.35: return None
    P = np.c_[xs, ys].astype(float); E = np.array([P[np.argmin(P[:, 0] + P[:, 1])], P[np.argmax(P[:, 0] - P[:, 1])], P[np.argmax(P[:, 0] + P[:, 1])], P[np.argmin(P[:, 0] - P[:, 1])]]); a = 0.5 * abs(np.dot(E[:, 0], np.roll(E[:, 1], 1)) - np.dot(E[:, 1], np.roll(E[:, 0], 1)))
    if not 0.82 < M.sum() / max(1.0, a) < 1.12: return None                  # la silueta no es un rectángulo visto de lado
    c = E.mean(0); return cuadros.enderezar(im, c + (E - c) * 0.985)


def familia(a, b): return a == b or any(a in f and b in f for f in FAMILIA)


def juntar(T, minimo=2, claro=0.46):
    """la misma cosa en varias fotos es una; lo que solo sale en una foto, únicamente si está muy claro"""
    G = []
    for q in sorted(T, key=lambda q: -q["voto"]):
        r = next((r for r in G if r[0]["apoyo"] == q["apoyo"] and familia(r[0]["tipo"], q["tipo"]) and math.hypot(np.median([x["u"] for x in r]) - q["u"], np.median([x["v"] for x in r]) - q["v"]) < 0.07 + (0.3 if q["tipo"] == "marco" else 0.55) * min(r[0]["an"], q["an"]) and all(x["foto_n"] != q["foto_n"] for x in r)), None)
        if r: r.append(q)
        else: G.append([q])
    out = []
    for r in G:
        if len(r) < minimo and r[0]["voto"] < claro: continue
        t = {}
        for x in r: t[x["tipo"]] = t.get(x["tipo"], 0) + x["voto"]
        k = max(t, key=t.get); m = max((x for x in r if x["tipo"] == k), key=lambda x: x["voto"] * min(1.0, x["lado"] / 60)); f = lambda n: float(np.median([x[n] for x in r if x["tipo"] == k])); out.append(dict(m, tipo=k, u=f("u"), v=f("v"), an=f("an"), al=f("al"), fo=f("fo"), veces=len(r), voto=max(x["voto"] for x in r), fotos=[x["foto"] for x in sorted((x for x in r if x["tipo"] == k), key=lambda x: -x["voto"] * min(1.0, x["lado"] / 120))][:5]))
    return out


def sin_macetas_sueltas(C, suelo):
    """(24 dic) en el suelo, un jarrón del mismo color que la maceta de la planta de al lado es esa maceta, vista en otra foto: salían dos"""
    f = lambda c: np.asarray(c, float) / max(1.0, float(np.sum(c))); P = [q for q in C if q["tipo"] == "planta" and q["apoyo"] == suelo and q.get("maceta")]
    return [q for q in C if not (q["tipo"] == "jarron" and q["apoyo"] == suelo and any(math.hypot(p["u"] - q["u"], p["v"] - q["v"]) < 0.35 + 0.35 * p["an"] and np.abs(f(p["maceta"]) - f(q["color"])).max() < 0.05 and 0.6 < (sum(p["maceta"]) + 1) / (sum(q["color"]) + 1) < 1.7 for p in P))]


PLANAS = ("libros", "mando", "telefono", "plato", "caja", "tabla", "panuelos", "portatil", "teclado", "cuenco")


def _alto_visto(cams, g_, z0):
    """a qué altura sobre su apoyo llega, según el mapa de distancias dentro de su recuadro → metros, o None"""
    A = []
    for q in sorted((q for q in g_["L"] if not q["corte"]), key=lambda q: -q["valor"])[:6]:
        c = cams[q["foto"]]; D = c.profundidad(); k = ve.giro(c)
        if D is None: return None
        hx, hy = (0.30 * q["an"], 0.46 * q["al"]) if k % 2 == 0 else (0.46 * q["al"], 0.30 * q["an"]); sx, sy = D.shape[1] / c.w, D.shape[0] / c.h; x0, x1, y0, y1 = max(0, int((q["px"][0] - hx) * sx)), int((q["px"][0] + hx) * sx) + 1, max(0, int((q["px"][1] - hy) * sy)), int((q["px"][1] + hy) * sy) + 1
        z = D[y0:y1, x0:x1]; Y, X = np.mgrid[y0:y0 + z.shape[0], x0:x0 + z.shape[1]]; m = z > 0; c.libre()
        if m.sum() < 8: continue
        d = np.c_[((X[m] + 0.5) / sx - c.cx) / c.fx, ((Y[m] + 0.5) / sy - c.cy) / c.fy, np.ones(int(m.sum()))] @ np.linalg.inv(np.asarray(c.R)).T; P = c.C + d * z[m][:, None]; P = P[np.linalg.norm(P[:, :2] - g_["X"][:2], axis=1) < 0.62 * g_["an"] + 0.03]
        if len(P) >= 6: A.append(float(np.percentile(P[:, 2], 92)) - z0)
    return float(np.median(A)) if len(A) >= 2 else None


def seguidas(t, esc, cams, S, ocupado):
    """(25 dic) las cosas pequeñas, seguidas de foto en foto con el segundo detector (menudo.py): cada una sale con su sitio a dos o tres centímetros, y se deja en lo que tiene justo debajo → (lista como la de juntar(), las que no tienen nada debajo)"""
    import menudo
    D = menudo.mirar(t, cams); FA = [{e for e, q in QUE.items() if q[0] in f} for f in FAMILIA]; out, aire = [], []
    for g_ in menudo.agrupar(cams, D, clases=set(QUE), familias=FA):
        n, parte = g_["veces"], g_["veces"] / max(g_["veces"], g_["vistas"], 1)
        if not (n >= 3 and parte >= 0.2 or n >= 2 and g_["voto"] >= 0.5 and parte >= 0.4): continue
        V = {}
        for e, x in g_["votos"].items(): V[QUE[e][0]] = V.get(QUE[e][0], 0.0) + x
        X, bien = g_["X"], None
        for tipo in sorted(V, key=lambda k: -V[k]):                           # lo que más dicen las fotos, si le cuadra el tamaño
            q = next(q for q in QUE.values() if q[0] == tipo); al, fo = menudo.alto_y_fondo(g_, q[5], FONDO.get(tipo, (0.01, 1.2))); zb = X[2] - al / 2; me = None
            for i, s in enumerate(S):                                         # lo que tiene justo debajo
                lu, lv = local(s, X); m = 0.05 + 0.25 * g_["an"]; fu = math.hypot(max(0.0, abs(lu) - s["sx"] / 2), max(0.0, abs(lv) - s["sy"] / 2)); dz = zb - s["z"]
                if s.get("solo") and tipo not in s["solo"]: continue
                ho = s.get("holgura", 0.0)
                if fu > m or not -0.07 - 0.25 * al - ho < dz < 0.07 + 0.12 * al + ho: continue
                if me is None or abs(dz) + 0.5 * fu < me[0]: me = (abs(dz) + 0.5 * fu, i, float(lu), float(lv), dz)
            if me is not None:
                al = float(np.clip(X[2] + al / 2 - S[me[1]]["z"], 0.75 * al, 1.3 * al)); v_ = _alto_visto(cams, g_, S[me[1]]["z"]) if tipo in PLANAS else None
                if v_ is not None and v_ < 0.6 * al: al = max(0.012, v_, 0.35 * al)      # un libro tumbado, visto desde arriba, parece alto
            if 0.85 * q[1] <= g_["an"] <= 1.15 * q[2] and 0.8 * q[3] - 0.004 <= al <= 1.15 * q[4]: bien = (tipo, al, fo, me); break
        if bien is None or bien[3] is None: aire.append(dict(tipo=bien[0] if bien else max(V, key=V.get), X=[round(float(v), 3) for v in X], an=round(g_["an"], 3), al=round(g_["al"], 3), veces=n)); continue
        tipo, al, fo, (_, i, lu, lv, dz) = bien; s = S[i]; cc, k = math.cos(s["yaw"]), math.sin(s["yaw"])
        if s["de"] == "suelo" and (al < EN_SUELO.get(tipo, 9) or ocupado(X[:2], al)): aire.append(dict(tipo=tipo, X=[round(float(v), 3) for v in X], an=round(g_["an"], 3), al=round(al, 3), veces=n)); continue
        R = [recorte(cams[q["foto"]], q, g_["X"], tipo) for q in sorted(g_["L"], key=lambda q: -q["valor"] * (0.4 if q["corte"] else 1.0))[:5]]; b = R[0]
        out.append(dict(tipo=tipo, apoyo=i, u=lu, v=lv, an=g_["an"], al=al, fo=fo, voto=g_["voto"], veces=n, a_la_vista=g_["vistas"], mira=b["mira"], color=[int(v) for v in np.median([r["color"] for r in R[:3]], 0)], foto=b["foto"], fotos=[r["foto"] for r in R], lado=b["lado"], _g=g_, **{k_: b[k_] for k_ in ("maceta", "alta", "px_m") if k_ in b}))
    if out and CFG.get("que_es", True):
        try:
            import siluetas
            siluetas.que_es(out); cam = [f"{q0} → {q['que']}" for q in out if (q0 := q["tipo"]) != _afinar(q)]; nf = siluetas.formas(t, cams, out); t.log(f"qué es cada una: {len(cam)} con otro nombre ({', '.join(cam[:12])}); {nf} con la forma de su silueta")
        except Exception as e_: t.log(f"qué es cada cosa: {type(e_).__name__} {e_}")
    PL = [q for q in out if q["tipo"] == "planta"]; fu = set()
    for n, q in enumerate(out):                                               # el «jarrón» que hay dentro de una planta es su maceta
        p = next((p for p in PL if q["tipo"] in ("jarron", "tarro", "cuenco", "taza", "cesta", "bote") and p["apoyo"] == q["apoyo"] and math.hypot(p["u"] - q["u"], p["v"] - q["v"]) < 0.4 * p["an"] + 0.03 and q["an"] < 0.9 * p["an"] and q["al"] < 0.75 * p["al"]), None)
        if p is not None: p["maceta"], p["an_maceta"], p["al_maceta"] = q["color"], q["an"], q["al"]; fu.add(n)
    return [q for n, q in enumerate(out) if n not in fu], aire


TAMANO = {"vaso": (.05, .11, .07, .2), "figura": (.04, .4, .06, .6), "juguete": (.05, .5, .03, .4), "lamparita": (.07, .3, .12, .5), "cuchillos": (.08, .24, .15, .42), "bandeja": (.2, .65, .01, .1), "tableta": (.16, .34, .1, .3), "router": (.1, .4, .02, .28), "tarjeta": (.07, .28, .08, .34), "revista": (.14, .45, .0, .06), "bolsa": (.12, .6, .08, .6), "utensilios": (.08, .26, .18, .48), "sarten": (.16, .5, .03, .28),
          "toalla": (.14, .6, .02, .4), "papelera": (.15, .5, .18, .8), "papel": (.08, .2, .06, .4)}


def _afinar(q):
    """el nombre que le da quien reconoce las fotos, si le cuadra el tamaño → el tipo que queda"""
    import siluetas
    if not q.get("que"): return q["tipo"]
    for k, v in ((q["que"], q["que_voto"]), (q["que2"], q["que_voto"] * 0.6)):
        tipo, ex = siluetas.ES[k][:2]; m = TAMANO.get(tipo) or next((x[1:5] for x in QUE.values() if x[0] == tipo), None)
        if tipo == q["tipo"]: q.update({a: b for a, b in ex.items() if a != "alto"}); break
        if v < 0.30 or m is None or not (0.85 * m[0] <= q["an"] <= 1.15 * m[1] and 0.8 * m[2] - 0.004 <= q["al"] <= 1.15 * m[3]): continue
        q["tipo"] = tipo; q.update({a: b for a, b in ex.items() if a != "alto"}); r = next((x[5] for x in QUE.values() if x[0] == tipo), None); q["fo"] = float(np.clip(q["an"] * r, *FONDO.get(tipo, (0.01, 1.2)))) if r else q["fo"]; break
    if not q.get("de") and q.get("material_voto", 0) > 0.5: q["de"] = q["material"]
    return q["tipo"]


def recorte(c, q, X, tipo):
    """su trozo de foto, su color y hacia dónde mira quien la hizo"""
    k = ve.giro(c); im = np.rot90(c.imagen(), k); H, W = im.shape[:2]; ga = np.array(getattr(c, "gan", np.ones(3)), float); a = q["a"]; n = c.C[:2] - X[:2]; n = n / max(1e-6, np.hypot(*n)); z_ = im[max(0, int(a[1])):int(a[3]) + 1, max(0, int(a[0])):int(a[2]) + 1]; z = float(c.proyectar(np.asarray(X, float)[None])[2][0])
    r = dict(foto=np.clip(z_ * ga, 0, 255).astype(np.uint8), lado=min(q["an"], q["al"]), color=[int(x) for x in np.clip(np.array(color_de(im, a)) * ga, 0, 255)], mira=float(math.atan2(n[1], n[0]) + math.pi / 2))
    if tipo == "jarron": xa, xb, ya = max(0, int(a[0] - 0.9 * q["an"])), min(W, int(a[2] + 0.9 * q["an"]) + 1), max(0, int(a[1] - 1.9 * q["al"])); r["alta"] = np.clip(im[ya:int(a[3]) + 1, xa:xb] * ga, 0, 255).astype(np.uint8); r["px_m"] = float(c.fx / z)
    if tipo == "planta":
        cx = (a[0] + a[2]) / 2; z2 = im[int(a[3] - .2 * q["al"]):int(a[3] - .04 * q["al"]), int(cx - .12 * q["an"]):int(cx + .12 * q["an"]) + 1].reshape(-1, 3)
        if len(z2): r["maceta"] = [int(x) for x in np.clip(np.median(z2, 0) * ga, 0, 255)]
    c.libre(); return r


UNICOS = {"microondas", "tostadora", "cafetera", "hervidor", "impresora"}


def ramo(q, detectar):
    """(25 dic) lo que sale del jarrón: cuánto mide de alto (desde donde se apoya) y de ancho → (alto, ancho) en metros"""
    f, px = q["alta"], q["px_m"]; h, w = f.shape[:2]; D = [d for d in detectar(Image.fromarray(np.ascontiguousarray(f)), ("bouquet of flowers. flowers. dried branches.",)) if d[1] > 0.28]
    if not D: return 1.9 * q["al"], 1.7 * q["an"]
    d = max(D, key=lambda d: d[1] * math.sqrt((d[3] - d[2]) * (d[5] - d[4]))); return float(np.clip(d[5] * h / px, 1.25 * q["al"], 3.2 * q["al"])), float(np.clip((d[3] - d[2]) * w / px, q["an"], 4.0 * q["an"]))


def sin_repetir(C, S):
    """(24 dic) el mismo microondas visto desde dos sitios caía en dos encimeras distintas, y la tostadora a un palmo de sí misma: salían dos. De esos aparatos hay uno; de lo demás, la misma cosa en dos muebles si se pisan"""
    out = []; suelo = [s["de"] == "suelo" for s in S]
    for q in sorted(C, key=lambda q: (-q["veces"], -q["voto"])):
        s = S[q["apoyo"]]; c, k = math.cos(s["yaw"]), math.sin(s["yaw"]); q["_m"] = (s["cx"] + c * q["u"] - k * q["v"], s["cy"] + k * q["u"] + c * q["v"], s["z"])
        p = next((p for p in out if familia(p["tipo"], q["tipo"]) and not suelo[p["apoyo"]] and not suelo[q["apoyo"]] and abs(p["_m"][2] - q["_m"][2]) < 0.15 and (d := math.hypot(p["_m"][0] - q["_m"][0], p["_m"][1] - q["_m"][1])) < (0.8 if p["tipo"] == q["tipo"] and q["tipo"] in UNICOS else 0.4 * (p["an"] + q["an"]) if p["apoyo"] != q["apoyo"] and q["tipo"] != "marco" else 0)), None)
        if p is None: out.append(q)
        else: p["veces"] += q["veces"]; p["fotos"] = (p.get("fotos") or [p["foto"]]) + (q.get("fotos") or [q["foto"]])
    for q in out: q.pop("_m", None)
    return out


def colocar(C, S):
    """dentro de su tapa y sin pisarse (los más seguros primero)"""
    out = []
    for q in sorted(C, key=lambda q: (-q["veces"], -q["voto"])):
        s = S[q["apoyo"]]; r = max(q["an"], q["fo"]) / 2; mu, mv = max(0.0, s["sx"] / 2 - r * 0.9), max(0.0, s["sy"] / 2 - min(r, q["fo"] / 2 + 0.02)); q["u"], q["v"] = float(np.clip(q["u"], -mu, mu)), float(np.clip(q["v"], -mv, mv)); ok = True
        if s.get("borde"): q["u"], q["v"] = al_canto(s, q["u"], q["v"])
        for _ in range(6):
            p = next((p for p in out if p["apoyo"] == q["apoyo"] and p["tipo"] != "marco" and q["tipo"] != "marco" and math.hypot(p["u"] - q["u"], p["v"] - q["v"]) < 0.42 * (min(p["an"], 1.2 * p["fo"]) + min(q["an"], 1.2 * q["fo"]))), None)
            if p is None: break
            d = np.array([q["u"] - p["u"], q["v"] - p["v"]]); d = d / max(1e-6, np.hypot(*d)) if np.hypot(*d) > 1e-3 else np.array([1.0, 0]); f = 0.44 * (min(p["an"], 1.2 * p["fo"]) + min(q["an"], 1.2 * q["fo"])); n = np.array([p["u"], p["v"]]) + d * f; q["u"], q["v"] = float(np.clip(n[0], -mu, mu)), float(np.clip(n[1], -mv, mv))
            if s.get("borde"): q["u"], q["v"] = al_canto(s, q["u"], q["v"])
        else: ok = False
        if ok: out.append(q)
    return out


def poner(t, esc, cams, detectar):
    """→ esc["cosas"] = [dict(tipo, x, y, z, an, al, fo, yaw, color, img)]"""
    S = apoyos(esc)
    if not S: return
    if CFG.get("repisas", True) and CFG.get("menudo", True):                  # (25 dic) la repisa de las ventanas y la de la chimenea; el suelo, siempre el último
        try:
            import repisas
            S = S[:-1] + repisas.apoyos(esc) + S[-1:]
        except Exception as e_: t.log(f"repisas: {e_}")
    if CFG.get("cosas_en_la_cama", True) and CFG.get("menudo", True): S = S[:-1] + camas(esc) + S[-1:]
    MU = [dict(o["caja"], tp=o["tipo"]) for o in esc["objetos"] if o["tipo"] not in ("alfombra", "lampara_techo", "cuadro", "cortina", "puerta", "tele") and o["caja"]["z0"] < 0.4]
    def ocupado(p, al=None):                                                  # debajo o dentro de un mueble no hay plantas; debajo de una mesa sí cabe una cesta
        return any(abs(local(b, p)[0]) < b["sx"] / 2 - 0.02 and abs(local(b, p)[1]) < b["sy"] / 2 - 0.02 and not (al is not None and b["tp"] in ("mesa", "mesita") and al < b["z1"] - 0.06) for b in MU)
    I, C = [], None
    if CFG.get("menudo", True):                                               # (25 dic) con el segundo detector, muchas fotos en vez de 5
        try:
            C, aire = seguidas(t, esc, cams, S, ocupado)
            try:
                import estantes_deducidos
                if estantes_deducidos.poner(t, esc, cams, aire):              # (31 dic) con los estantes puestos, sus cosas ya tienen dónde apoyarse
                    za_ = {o["id"]: o["caja"]["z1"] for o in esc["objetos"] if o.get("balda")}; S = [dict(s, z=za_[s["de"]]) if s["de"] in za_ else s for s in S]
                    ya_ = {s["de"] for s in S}; S = S[:-1] + [s for s in apoyos(esc) if s["de"] not in ya_] + S[-1:]; C, aire = seguidas(t, esc, cams, S, ocupado)
            except Exception as e_: t.log(f"estantes deducidos: {type(e_).__name__} {e_}")
            t.log(f"cosas pequeñas: {len(C)} sobre los muebles y el suelo; {len(aire)} sin nada debajo: " + ", ".join(f"{q['tipo']} a {100 * q['X'][2]:.0f} cm" for q in aire[:14]))
        except Exception as e_: t.log(f"cosas pequeñas: {type(e_).__name__} {e_}")
    if C is None:
        I = fotos_de(cams, S[:-1]); T = []
        for n, i in enumerate(I):
            for q in ver(cams[i], S, detectar, ocupado): T.append(dict(q, foto_n=n))
        C = juntar(T)
    ya = [(o["caja"]["cx"], o["caja"]["cy"], o["tipo"], max(o["caja"]["sx"], o["caja"]["sy"])) for o in esc["objetos"] if o["tipo"] in ("planta", "lampara_pie", "tele")]; bien = []
    for q in C:
        s = S[q["apoyo"]]; c, k = math.cos(s["yaw"]), math.sin(s["yaw"]); x, y = s["cx"] + c * q["u"] - k * q["v"], s["cy"] + k * q["u"] + c * q["v"]
        if any(math.hypot(x - a, y - b) < 0.10 + 0.5 * r and (tp == "planta" and q["tipo"] in ("planta", "jarron") or tp == "tele" and q["tipo"] in ("monitor", "portatil", "marco", "altavoz") or tp == "lampara_pie" and q["tipo"] in ("jarron", "botella", "vela", "tarro")) for a, b, tp, r in ya): continue
        bien.append(q)
    for q in bien:                                                            # un cuadro grande de pie está apoyado en la pared, y mira hacia fuera
        s = S[q["apoyo"]]; tr = s.get("tras")
        if not tr: continue
        fuera = s["yaw"] + math.atan2(-tr[1], -tr[0]) + math.pi / 2; de = abs(math.remainder(q["mira"] - fuera, 2 * math.pi))
        if q["tipo"] == "marco" and q["al"] > 0.2 or q["tipo"] == "monitor" and de < 0.7: q["mira"] = fuera
        if q["tipo"] == "marco" and q["al"] > 0.2: k_ = q["fo"] / 2 + 0.05 + 0.10 * q["al"] * 0.5; q["u"], q["v"] = (tr[0] * (s["sx"] / 2 - k_), q["v"]) if tr[0] else (q["u"], tr[1] * (s["sy"] / 2 - k_)); q["fijo"] = True
    su = len(S) - 1; DP = esc.pop("_de_pie", None) or []                      # lo que se buscó aparte, de pie en el suelo (de_pie.py)
    for q in DP:
        lu, lv = local(S[su], np.array([q["x"], q["y"]])); d = dict(q, apoyo=su, u=float(lu), v=float(lv), fo={"marco": 0.04, "cesta": 0.8 * q["an"], "caja": 0.7 * q["an"]}.get(q["tipo"], q["an"]), fotos=[q["foto"]], voto=q["voto"] + 1)
        if q["tipo"] == "marco":                                              # apoyado en la pared más cercana, mirando hacia dentro
            me = None
            for w in esc["paredes"]:
                a = np.array(w["a"], float); e = np.array(w["b"], float) - a; l = float(np.hypot(*e)); e = e / l; n_ = np.array([e[1], -e[0]]); x = (np.array([q["x"], q["y"]]) - a) @ e; z = (np.array([q["x"], q["y"]]) - a) @ n_
                if -0.1 < x < l + 0.1 and -0.15 < z < 0.6 and (me is None or z < me[0]): me = (z, a, e, n_, float(np.clip(x, min(q["an"] / 2, l / 2), max(l - q["an"] / 2, l / 2))))
            if me is None: continue
            z, a, e, n_, x = me; p = a + e * x + n_ * (0.05 + 0.07 * q["al"]); d["u"], d["v"] = (float(k_) for k_ in local(S[su], p)); d["mira"] = math.atan2(n_[1], n_[0]) + math.pi / 2; d["fijo"] = True
        bien = [z for z in bien if not (z["apoyo"] == su and z["tipo"] == q["tipo"] and math.hypot(z["u"] - d["u"], z["v"] - d["v"]) < 0.5)] + [d]
    if CFG.get("cosas_del_hogar", True) and any(w.get("chimeneas") for w in esc["paredes"]):      # (26 dic) el panel de azulejos y el cestillo de la lumbre son de la chimenea
        import chimeneas
        mu_ = lambda q, s: (s["cx"] + math.cos(s["yaw"]) * q["u"] - math.sin(s["yaw"]) * q["v"], s["cy"] + math.sin(s["yaw"]) * q["u"] + math.cos(s["yaw"]) * q["v"]); fu = [q for q in bien if (q["apoyo"] == su or str(S[q["apoyo"]]["de"]).startswith("losa_")) and chimeneas.del_hogar(esc["paredes"], *mu_(q, S[q["apoyo"]]), q)]
        if fu: t.log("son de la chimenea, no cosas sueltas: " + ", ".join(f"{q['tipo']} de {100 * q['an']:.0f} × {100 * q['al']:.0f} cm" for q in fu)); bien = [q for q in bien if not any(q is z for z in fu)]
    bien = colocar(sin_repetir(sin_macetas_sueltas(bien, su), S), S); esc["cosas"] = []
    if any(s.get("repisa") for s in S):
        try: nv = repisas.ahondar(esc, S, bien); nb = repisas.borrar_de_la_foto(t, esc, S, bien) if nv else 0; t.log(f"repisas: {sum(bool(S[q['apoyo']].get('repisa')) for q in bien)} cosas; {nv} ventanas con lo suyo, {nb} fotos limpias") if nv or nb else None
        except Exception as e_: t.log(f"repisas: {type(e_).__name__} {e_}")
    for n, q in enumerate(bien):
        s = S[q["apoyo"]]; c, k = math.cos(s["yaw"]), math.sin(s["yaw"]); rel = (q["mira"] - s["yaw"]) % (2 * math.pi); yaw = s["yaw"] + round(rel / (math.pi / 2)) * math.pi / 2 if q["tipo"] in ("microondas", "cafetera", "impresora", "monitor", "altavoz", "teclado", "libros", "tostadora") else q["mira"]
        d = dict(tipo=q["tipo"], x=round(s["cx"] + c * q["u"] - k * q["v"], 3), y=round(s["cy"] + k * q["u"] + c * q["v"], 3), z=round(s["z"], 3), an=round(q["an"], 3), al=round(q["al"], 3), fo=round(q["fo"], 3), yaw=round(float(yaw), 3), color=q["color"], de=s["de"], veces=q["veces"], voto=round(q["voto"], 2))
        if q.get("maceta"): d["maceta"] = q["maceta"]
        for k_ in ("forma", "clase", "de", "que", "lena", "ropa", "pila", "vacio"):
            if q.get(k_) and not (k_ == "de" and q["tipo"] in ("planta", "libros", "marco")): d["hecho" if k_ == "de" else k_] = q[k_]
        if q.get("perfil") and q["tipo"] in ("jarron", "botella", "tarro", "vela") and not q.get("forma"): d["perfil"] = q["perfil"]; d["bandas"] = q.get("bandas")
        if q.get("bulto") is not None: d["bulto"] = f"cosa{n}.npz"; d["img"] = f"cosa{n}_b.jpg"; np.savez_compressed(t.ruta("texturas", d["bulto"]), g=q["bulto"].astype(np.float32)); Image.fromarray(np.ascontiguousarray(q["bulto_img"])).resize((256, max(8, round(256 * q["bulto_img"].shape[0] / q["bulto_img"].shape[1]))), Image.LANCZOS).save(t.ruta("texturas", d["img"]), quality=93)
        if q.get("an_maceta"): d["an_maceta"] = round(q["an_maceta"], 3)
        if q["tipo"] in ("planta", "jarron") and CFG.get("especies", True):    # (24 dic) qué planta es: una yuca, un ficus y una orquídea no se parecen en nada
            try:
                import plantas
                r_ = plantas.reconocer(q.get("fotos") or [q["foto"]]) if q["tipo"] == "planta" else plantas.en_jarron([q["alta"]] if q.get("alta") is not None else q.get("fotos") or [q["foto"]])
                if r_ and q["tipo"] == "jarron" and q.get("alta") is not None: d["an_maceta"], d["al_maceta"] = d["an"], d["al"]; d["al"], d["an"] = (round(v_, 3) for v_ in ramo(q, detectar))
                if r_:
                    d["especie"], d["recipiente"] = r_["especie"], r_["recipiente"]
                    if q["tipo"] == "jarron": d["tipo"], d["maceta"] = "planta", d["color"]; d.pop("perfil", None); d.pop("bandas", None)      # (25 dic) con su perfil girado salía un jarrón macizo de medio metro donde había un ramo
                    if r_["verde"]: d["color"] = r_["verde"]
                    if r_["flor"]: d["flor"] = r_["flor"]
                    if r_.get("flor_tipo"): d["flor_tipo"] = r_["flor_tipo"]
                    t.log(f"{q['tipo']} de {100 * d['an']:.0f} × {100 * d['al']:.0f} cm: {r_['especie']} {r_['notas']} en {r_['recipiente']}")
            except Exception as e_: t.log(f"qué planta es: {e_}")
        if q["tipo"] == "papelera" and CFG.get("especies", True):
            try:
                import plantas
                k_, v_ = plantas.que_papelera(q.get("fotos") or [q["foto"]])
                if k_: d["clase"] = k_; t.log(f"papelera de {100 * d['an']:.0f} × {100 * d['al']:.0f} cm: {k_} ({v_:.2f}), color {d['color']}")
            except Exception as e_: t.log(f"qué papelera es: {e_}")
        if q["tipo"] == "cesta" and CFG.get("especies", True):                # de qué es la cesta
            try:
                import plantas
                k_, v_ = plantas.que_cesta(q.get("fotos") or [q["foto"]])
                if k_: d["clase"] = k_; t.log(f"cesta de {100 * d['an']:.0f} × {100 * d['al']:.0f} cm: {k_} ({v_:.2f}), color {d['color']}")
            except Exception as e_: t.log(f"qué cesta es: {e_}")
        if q["tipo"] in ("cafetera", "tostadora", "microondas", "altavoz", "impresora") and CFG.get("aparatos", True):      # (24 dic) qué cafetera es y si es de acero
            try:
                import aparatos
                r_ = aparatos.reconocer(q["tipo"], q.get("fotos") or [q["foto"]])
                if r_:
                    d["aparato"] = r_[0]; d.update(dict(acabado=r_[2]) if r_[2] else {}); t.log(f"{q['tipo']} de {100 * d['an']:.0f} × {100 * d['al']:.0f} cm: {r_[0]} ({r_[1]:.2f}), acabado {r_[2]} ({r_[3]:.2f})")
            except Exception as e_: t.log(f"qué aparato es: {e_}")
        if q["tipo"] == "marco":
            r_ = None
            for z_ in q.get("fotos") or [q["foto"]]:                          # la primera foto en la que sus cuatro esquinas salen claras
                try: r_ = cuadro_recto(np.ascontiguousarray(z_))
                except Exception as e_: t.log(f"cuadro apoyado: {e_}")
                if r_ is not None: break
            if r_ is None: h_, w_ = q["foto"].shape[:2]; q["foto"] = q["foto"][int(.2 * h_):int(.8 * h_), int(.2 * w_):int(.8 * w_)]; t.log("cuadro apoyado: sin esquinas claras, solo el centro de la lámina")
            if r_ is not None:
                import cuadros
                e_ = r_.shape[0] / d["al"]; M_ = cuadros.marco(np.asarray(Image.fromarray(r_).resize((max(60, int(r_.shape[1] * 500 / e_)), max(60, int(r_.shape[0] * 500 / e_)))))  , 500); d["an"] = round(d["al"] * r_.shape[1] / r_.shape[0], 3) if 0.4 < r_.shape[1] / r_.shape[0] < 2.6 else d["an"]; q["foto"] = r_
                if M_: d["marco_ancho"], d["color"], d["marco_metal"] = round(M_["ancho"], 3), M_["color"], M_["metal"]; k_ = int(M_["ancho"] * e_) + 1; q["foto"] = r_[k_:-k_, k_:-k_] if min(r_.shape[:2]) > 3 * k_ else r_
        if q["tipo"] in ("microondas", "cafetera", "impresora", "marco", "reloj", "caja", "altavoz", "libros", "tostadora") and q["lado"] >= 34: d["img"] = f"cosa{n}.jpg"; Image.fromarray(np.ascontiguousarray(q["foto"])).resize((256, 256), Image.LANCZOS).save(t.ruta("texturas", d["img"]), quality=92)
        esc["cosas"].append(d)
    n_ = al_borde(esc["cosas"], esc["objetos"])
    if n_: t.log(f"  {n_} cosa(s) del lavabo, del seno a su repisa")
    t.log(f"cosas encima de los muebles: {len(esc['cosas'])} de {len(C)} ({len(I)} fotos): " + ", ".join(f"{d['tipo']} {100 * d['an']:.0f}×{100 * d['al']:.0f} cm" for d in esc["cosas"]))
