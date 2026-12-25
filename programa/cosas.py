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
FAMILIA = [{"jarron", "botella", "tarro", "vela", "taza"}, {"cuenco", "taza"}, {"monitor", "portatil"}, {"caja", "impresora", "altavoz", "libros"}, {"microondas", "cafetera", "hervidor", "tostadora"}, {"cesta", "caja"}, {"marco", "libros"}]
FONDO = {"libros": (.10, .26), "monitor": (.05, .22), "marco": (.015, .06), "reloj": (.03, .12), "teclado": (.10, .18)}


def apoyos(esc):
    """las superficies donde puede haber cosas → [dict(cx, cy, sx, sy, yaw, z, de)]"""
    S = []
    for o in esc["objetos"]:
        b = o["caja"]
        if o["tipo"] in ("mueble_bajo", "armario", "estanteria", "mesa", "mesita") and 0.2 < b["z1"] < 1.65 and not o.get("bajo_encimera"): S.append(dict(cx=b["cx"], cy=b["cy"], sx=b["sx"], sy=b["sy"], yaw=b["yaw"], z=b["z1"], de=o["id"], tras={"y0": (0, 1), "y1": (0, -1), "x0": (1, 0), "x1": (-1, 0)}.get(o.get("frente")) if o["tipo"] not in ("mesa", "mesita") or o.get("estilo") == "escritorio" else None))
    for i, e in enumerate(esc.get("encimeras") or []):
        w = next((w for w in esc["paredes"] if w["nombre"] == e["pared"]), None)
        if not w: continue
        a = np.array(w["a"], float); L = np.hypot(*(np.array(w["b"], float) - a)); eu = (np.array(w["b"], float) - a) / L; n = np.array([eu[1], -eu[0]]); f = float(e.get("fondo", 0.6)); c = a + eu * (e["u0"] + e["u1"]) / 2 + n * f / 2
        S.append(dict(cx=float(c[0]), cy=float(c[1]), sx=float(e["u1"] - e["u0"]), sy=f, yaw=float(math.atan2(eu[1], eu[0])), z=float(e["z"]), de=f"encimera{i}"))
    B = esc["medidas"]["caja"]; S.append(dict(cx=(B["x0"] + B["x1"]) / 2, cy=(B["y0"] + B["y1"]) / 2, sx=B["x1"] - B["x0"], sy=B["y1"] - B["y0"], yaw=0.0, z=0.0, de="suelo"))
    return S


EN_SUELO = {"planta": 0.25, "cesta": 0.14, "caja": 0.14, "jarron": 0.28}      # en el suelo, solo esto, y a partir de este alto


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


def ver(c, S, detectar, ocupado=lambda p: False):
    """lo que hay en una foto, ya puesto en su sitio → [dict(tipo, apoyo, u, v, an, al, voto, color, foto, ...)]"""
    k = ve.giro(c); im = np.rot90(np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")), k); H, W = im.shape[:2]; D = c.profundidad(); R = []; ga = np.array(getattr(c, "gan", np.ones(3)), float); f = Image.fromarray(np.ascontiguousarray(im))
    for et, s, u0, u1, v0, v1 in detectar(f, TEXTOS):
        q = next((QUE[x] for x in sorted(QUE, key=len, reverse=True) if x in et), None)
        if q is None or s < 0.30: continue
        a = (u0 * W, (1 - v1) * H, u1 * W, (1 - v0) * H); an_, al_ = a[2] - a[0], a[3] - a[1]
        if min(an_, al_) < 7 or an_ * al_ > 0.3 * W * H or a[0] < 2 or a[2] > W - 2 or a[3] > H - 2: continue                  # cortado por el borde de la foto: no se sabe cuánto mide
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
        if mej is None: continue
        t, i, p, zc = mej; an = an_ * zc / c.fx; n = np.array([c.C[0] - p[0], c.C[1] - p[1]]); n /= max(1e-6, np.hypot(*n)); fo = an * q[5]; fo = float(np.clip(fo, *FONDO[q[0]])) if q[0] in FONDO else fo
        e = c.C[:2] - p[:2]; dt = rayo(c, desgirar((cen[0], a[1] + 0.02 * al_), c.w, c.h, k)); pc = p[:2] - n * fo / 2; r = ((pc - c.C[:2]) @ -n) / max(1e-6, dt[:2] @ -n); zt = float(c.C[2] + dt[2] * r); al = zt - S[i]["z"]
        if q[0] == "libros" and al < 0.03: al = 0.03
        if q[0] in ("teclado",) or q[0] == "portatil" and al < 0.12: al = 0.02
        if not (q[1] <= an <= q[2] and q[3] - 1e-6 <= al <= q[4]): continue
        if S[i]["de"] == "suelo" and (al < EN_SUELO.get(q[0], 9) or ocupado(pc)): continue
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
        for _ in range(6):
            p = next((p for p in out if p["apoyo"] == q["apoyo"] and p["tipo"] != "marco" and q["tipo"] != "marco" and math.hypot(p["u"] - q["u"], p["v"] - q["v"]) < 0.42 * (min(p["an"], 1.2 * p["fo"]) + min(q["an"], 1.2 * q["fo"]))), None)
            if p is None: break
            d = np.array([q["u"] - p["u"], q["v"] - p["v"]]); d = d / max(1e-6, np.hypot(*d)) if np.hypot(*d) > 1e-3 else np.array([1.0, 0]); f = 0.44 * (min(p["an"], 1.2 * p["fo"]) + min(q["an"], 1.2 * q["fo"])); n = np.array([p["u"], p["v"]]) + d * f; q["u"], q["v"] = float(np.clip(n[0], -mu, mu)), float(np.clip(n[1], -mv, mv))
        else: ok = False
        if ok: out.append(q)
    return out


def poner(t, esc, cams, detectar):
    """→ esc["cosas"] = [dict(tipo, x, y, z, an, al, fo, yaw, color, img)]"""
    S = apoyos(esc)
    if not S: return
    MU = [dict(o["caja"], tp=o["tipo"]) for o in esc["objetos"] if o["tipo"] not in ("alfombra", "lampara_techo", "cuadro", "cortina", "puerta", "tele") and o["caja"]["z0"] < 0.4]
    def ocupado(p):                                                           # debajo o dentro de un mueble no hay plantas
        return any(abs(local(b, p)[0]) < b["sx"] / 2 - 0.02 and abs(local(b, p)[1]) < b["sy"] / 2 - 0.02 for b in MU)
    I = fotos_de(cams, S[:-1]); T = []
    for n, i in enumerate(I):
        for q in ver(cams[i], S, detectar, ocupado): T.append(dict(q, foto_n=n))
    C = juntar(T); ya = [(o["caja"]["cx"], o["caja"]["cy"], o["tipo"], max(o["caja"]["sx"], o["caja"]["sy"])) for o in esc["objetos"] if o["tipo"] in ("planta", "lampara_pie", "tele")]; bien = []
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
    bien = colocar(sin_repetir(sin_macetas_sueltas(bien, su), S), S); esc["cosas"] = []
    for n, q in enumerate(bien):
        s = S[q["apoyo"]]; c, k = math.cos(s["yaw"]), math.sin(s["yaw"]); rel = (q["mira"] - s["yaw"]) % (2 * math.pi); yaw = s["yaw"] + round(rel / (math.pi / 2)) * math.pi / 2 if q["tipo"] in ("microondas", "cafetera", "impresora", "monitor", "altavoz", "teclado", "libros", "tostadora") else q["mira"]
        d = dict(tipo=q["tipo"], x=round(s["cx"] + c * q["u"] - k * q["v"], 3), y=round(s["cy"] + k * q["u"] + c * q["v"], 3), z=round(s["z"], 3), an=round(q["an"], 3), al=round(q["al"], 3), fo=round(q["fo"], 3), yaw=round(float(yaw), 3), color=q["color"], de=s["de"], veces=q["veces"], voto=round(q["voto"], 2))
        if q.get("maceta"): d["maceta"] = q["maceta"]
        if q.get("an_maceta"): d["an_maceta"] = round(q["an_maceta"], 3)
        if q["tipo"] in ("planta", "jarron") and CFG.get("especies", True):    # (24 dic) qué planta es: una yuca, un ficus y una orquídea no se parecen en nada
            try:
                import plantas
                r_ = plantas.reconocer(q.get("fotos") or [q["foto"]]) if q["tipo"] == "planta" else plantas.en_jarron([q["alta"]] if q.get("alta") is not None else q.get("fotos") or [q["foto"]])
                if r_ and q["tipo"] == "jarron" and q.get("alta") is not None: d["an_maceta"], d["al_maceta"] = d["an"], d["al"]; d["al"], d["an"] = (round(v_, 3) for v_ in ramo(q, detectar))
                if r_:
                    d["especie"], d["recipiente"] = r_["especie"], r_["recipiente"]
                    if q["tipo"] == "jarron": d["tipo"], d["maceta"] = "planta", d["color"]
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
    t.log(f"cosas encima de los muebles: {len(esc['cosas'])} de {len(C)} ({len(I)} fotos): " + ", ".join(f"{d['tipo']} {100 * d['an']:.0f}×{100 * d['al']:.0f} cm" for d in esc["cosas"]))
