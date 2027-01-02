"""(24 dic) ¿Está de verdad? En la primera ronda de casas nuevas lo que más estropeaba el dibujo no era lo que faltaba, sino lo inventado: una escalera en medio de un salón (era la del recibidor, vista por la puerta), una alfombra
donde solo daba la luz, una lámpara de tres brazos en un techo con focos, un radiador delante de una ventana, molduras que eran cenefas de azulejo. Un mueble dudoso ya pasaba por la «segunda mirada»; esto, no.
Aquí cada cosa de adorno se busca en las fotos donde, por su sitio, tendría que verse entera y sin nada delante, y se pregunta qué hay ahí. Si las fotos dicen que no está, no se dibuja."""
import math, os
import numpy as np
from PIL import Image
from comun import CFG
import geometria as g

BAJO_MUEBLE = ("an under cabinet light in a kitchen", "a glow of light on a wall under a cupboard")      # (26 dic) el foco de debajo de un armario de cocina y el resplandor que deja en la pared: sin estas dos respuestas, «lámpara de mesa» (0,90)
QUE = {
    "escalera": (["a staircase inside a room", "stairs with a handrail", "wooden stairs going up"], ["a fireplace", "a plain wall", "a wardrobe", "a bookshelf", "a window", "a door", "a bed", "a radiator", "a chair", "a kitchen"]),
    "alfombra": (["a rug lying on the floor", "an area rug with its border on a wooden floor", "a doormat on the floor"], ["a bare wooden floor", "a bare floor with light reflected on it", "a bare tiled floor", "a bare floor and the legs of furniture", "a wall-to-wall carpet"]),
    "lampara_techo": (["a ceiling lamp", "a pendant light hanging from the ceiling", "a chandelier", "a flush ceiling light fixture"], ["a bare white ceiling", "small recessed ceiling spotlights", "a smoke detector on the ceiling", "a curtain rail near the ceiling", "the corner between a wall and the ceiling", "a window"]),
    "lampara_pie": (["a table lamp with a lampshade", "a floor lamp", "a desk lamp", "a bedside lamp"], ["a picture frame standing on a shelf", "a vase", "a clock", "books on a shelf", "a bottle", "a potted plant", "a curtain", "a statue", "a mirror", "a candle holder", "a speaker", "a plain wall", "a chair", *BAJO_MUEBLE, "an electrical socket on a wall"]),      # (26 dic) en 32 lámparas de 16 casas: las de verdad, de 0,56 para arriba; un marco de fotos, cuatro puertas y tres faroles con vela, por debajo de 0,40
    "foco": (["a small recessed ceiling spotlight", "a round downlight in the ceiling", "a small ceiling lamp"], ["a bare white ceiling", "a smoke detector on the ceiling", "an air vent on the ceiling", "the corner between a wall and the ceiling", "a window"]),
    "radiador": (["a radiator on the wall", "a white panel radiator", "an old column radiator"], ["a bare wall", "a skirting board", "a window", "curtains", "a cabinet", "a chair in front of a wall", "a door", "an air vent", "a wall with vertical black and white stripes", "the slats of a bed or a crib", "a striped blanket"]),
    "cortina": (["a curtain", "curtains hanging next to a window", "a sheer curtain", "window blinds"], ["a bare wall", "a shower curtain", "a door", "a door frame", "a wardrobe", "a window without curtains", "a Christmas tree"]),
    "columna": (["a square pillar in a room", "a structural column against a wall", "a brick pillar", "a chimney breast on a wall", "a boxed-in pipe in the corner of a room"], ["the side of a tall cabinet", "a wooden cabinet", "a refrigerator", "a flat empty wall", "the corner of a room", "a doorway", "a window", "a curtain", "a bathtub with a tiled wall", "clothes hanging on a wall"]),
    "moldura_techo": (["a crown molding between the wall and the ceiling", "a decorative plaster cornice along the ceiling"], ["a plain corner between a wall and the ceiling", "a plain white ceiling meeting a plain wall", "a curtain rail near the ceiling", "tiles up to the ceiling"]),
    "moldura_alta": (["a picture rail on a wall", "a wooden rail running along the upper part of a wall"], ["a plain wall", "a decorative strip of small mosaic tiles on a tiled wall", "a tile border in a bathroom", "a tiled bathroom wall", "a kitchen with wall cabinets", "a curtain rail", "a shelf on the wall", "the top of a door"]),
    "moldura_media": (["a chair rail molding along the middle of a wall", "wainscoting panels on the lower half of a wall", "a dado rail on a wall"], ["a plain wall", "a decorative strip of small mosaic tiles on a tiled wall", "a tile border in a bathroom", "a tiled bathroom wall", "a kitchen backsplash", "a shelf on the wall", "the edge of a worktop", "a bed headboard"]),
}
MINIMO = {"columna": 0.25, "foco": 0.25, "escalera": 0.45, "alfombra": 0.30, "lampara_techo": 0.35, "lampara_pie": 0.45, "radiador": 0.35, "cortina": 0.30, "moldura_techo": 0.40, "moldura_alta": 0.40, "moldura_media": 0.40}      # por debajo, no está
MARGEN = {"columna": 0.15, "foco": 1.2, "escalera": 0.10, "alfombra": 0.18, "lampara_techo": 0.18, "lampara_pie": 0.10, "radiador": 0.20, "cortina": 0.15, "moldura_techo": 0.55, "moldura_alta": 0.5, "moldura_media": 0.5}


def _de_cara(S, b, C):
    """los puntos de las caras de la caja que dan a la cámara (los de detrás los tapa la propia caja)"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]]); o = np.array([b["cx"], b["cy"], (b["z0"] + b["z1"]) / 2]); h = np.array([b["sx"], b["sy"], b["z1"] - b["z0"]]) / 2; q, k = (S - o) @ R.T, R @ (np.asarray(C, float) - o); m = np.zeros(len(S), bool)
    for i in range(3):
        for g_ in (-1, 1):
            if k[i] * g_ > h[i]: m |= np.abs(q[:, i] - g_ * h[i]) < 1e-3 + 0.01 * h[i]
    return m


def vistas(cams, b, n=4, tapa=0.35, holgura=0.12, estricto=False):
    """las fotos donde la caja b sale entera y sin nada delante: [(nota, foto, recuadro)]. Se compara a qué distancia está cada cara con lo que la cámara midió ahí.
    (25 dic) estricto: punto a punto y solo con las caras que dan a la cámara. Con la distancia a la esquina más cercana, una bañera de metro y medio «se veía» desde el pasillo, a través de la pared"""
    import verificador
    S = verificador.superficie(b, 7); L = []
    for i, c in enumerate(cams):
        q = S @ np.asarray(c.R).T + np.asarray(c.t); f = q[:, 2] > 0.1
        if f.mean() < 0.9: continue
        u, v = c.fx * q[f, 0] / q[f, 2] + c.cx, c.fy * q[f, 1] / q[f, 2] + c.cy; den = ((u > 0) & (u < c.w) & (v > 0) & (v < c.h)).mean()
        if den < 0.45: continue
        r = (max(0, u.min()), max(0, v.min()), min(c.w, u.max()), min(c.h, v.max())); ar = (r[2] - r[0]) * (r[3] - r[1]) / (c.w * c.h); L.append((den * min(ar, 0.4) ** 0.5, i, r))
    out = []
    for no, i, r in sorted(L, reverse=True)[:24]:
        c = cams[i]; D = c.profundidad(); q = S @ np.asarray(c.R).T + np.asarray(c.t); e = float(c.d.get("escala", 1.0)); u, v = c.fx * q[:, 0] / q[:, 2] + c.cx, c.fy * q[:, 1] / q[:, 2] + c.cy; ok = (q[:, 2] > 0.1) & (u > 0) & (u < c.w - 1) & (v > 0) & (v < c.h - 1); c.libre()
        if D is None: out.append((no, i, r)); continue
        if estricto: ok &= _de_cara(S, b, c.C)
        z = D[(v[ok] / c.h * D.shape[0]).astype(int).clip(0, D.shape[0] - 1), (u[ok] / c.w * D.shape[1]).astype(int).clip(0, D.shape[1] - 1)]; hay = z > 0
        if hay.sum() < 10: out.append((0.5 * no, i, r)); continue
        cerca = q[ok, 2][hay] * e if estricto else q[:, 2].min() * e; li = z[hay] * e > cerca - holgura - 0.03 * cerca; libre = float(li.mean())      # ¿hay algo más cerca que la propia caja?
        if libre > 1 - tapa: out.append((no * libre, i, r))
        elif libre > 0.25:                                                    # (25 dic) un radiador detrás de la cama: se mira solo el trozo que asoma, no la cama
            x, y = u[ok][hay][li], v[ok][hay][li]; r2 = (x.min(), y.min(), x.max(), y.max()); den2 = (u[ok][hay] >= r2[0]) & (u[ok][hay] <= r2[2]) & (v[ok][hay] >= r2[1]) & (v[ok][hay] <= r2[3])
            if li[den2].mean() > 0.8 and (r2[2] - r2[0]) * (r2[3] - r2[1]) > 0.25 * (r[2] - r[0]) * (r[3] - r[1]): out.append((no * libre * 0.8, i, r2))
    ele = []
    for x in sorted(out, reverse=True):
        if all(abs(x[1] - y[1]) > max(2, len(cams) // 45) for y in ele): ele.append(x)
        if len(ele) == n: break
    return ele


def a_trozos(cams, b, n=4, minimo=0.22, holgura=0.12):
    """(25 dic) en un cuarto pequeño ninguna foto enseña entera una bañera: las que mejor enseñan un buen trozo de la caja sin nada delante → [(nota, foto, recuadro de lo que se ve)]"""
    import verificador
    S = verificador.superficie(b, 9); L = []
    for i, c in enumerate(cams):
        q = S @ np.asarray(c.R).T + np.asarray(c.t); m = (q[:, 2] > 0.12) & _de_cara(S, b, c.C)
        if m.sum() < 12: continue
        u, v = c.fx * q[:, 0] / np.maximum(q[:, 2], 1e-6) + c.cx, c.fy * q[:, 1] / np.maximum(q[:, 2], 1e-6) + c.cy; en = m & (u > 0) & (u < c.w - 1) & (v > 0) & (v < c.h - 1)
        if en.sum() / m.sum() >= minimo: L.append((en.sum() / m.sum(), i, q, u, v, en, m.sum()))
    out = []
    for f, i, q, u, v, en, tot in sorted(L, key=lambda x: -x[0])[:40]:
        c = cams[i]; D = c.profundidad(); e = float(c.d.get("escala", 1.0)); c.libre(); ve_ = en.copy()
        if D is not None: z = D[(v[en] / c.h * D.shape[0]).astype(int).clip(0, D.shape[0] - 1), (u[en] / c.w * D.shape[1]).astype(int).clip(0, D.shape[1] - 1)] * e; ve_[en] = (z <= 0) | (z > q[en, 2] * e * 0.97 - holgura)
        k = ve_.sum() / tot
        if k < minimo: continue
        r = (u[ve_].min(), v[ve_].min(), u[ve_].max(), v[ve_].max()); ar = (r[2] - r[0]) * (r[3] - r[1]) / (c.w * c.h)
        if ar > 0.02: out.append((k * min(ar, 0.5) ** 0.3, i, r))
    ele = []
    for x in sorted(out, reverse=True):
        if all(abs(x[1] - y[1]) > max(2, len(cams) // 45) for y in ele): ele.append(x)
        if len(ele) == n: break
    return ele


def fotos(cams, b, margen, n=4, estricto=False):
    import verificador as ve
    F = []
    for _, i, q in (a_trozos(cams, b, n) if estricto == "trozos" else vistas(cams, b, n, estricto=estricto)):
        c = cams[i]; k = ve.giro(c); im = np.rot90(np.asarray(Image.open(os.path.join(getattr(c, "dir_crudas", None) or c.dir_fotos, c.nombre)).convert("RGB")), k); q = ve.girar_caja(q, c.w, c.h, k); H, W = im.shape[:2]; m = margen * max(q[2] - q[0], q[3] - q[1], 40)
        r = [int(max(0, q[0] - m)), int(max(0, q[1] - m)), int(min(W, q[2] + m)), int(min(H, q[3] + m))]
        if min(r[2] - r[0], r[3] - r[1]) >= 24: F.append(Image.fromarray(im[r[1]:r[3], r[0]:r[2]].copy()))
    return F


def nota(cams, b, que, n=4):
    """→ (probabilidad de que sea eso, en cuántas fotos se ha podido mirar, lo que parece si no)"""
    import plantas, verificador
    F = fotos(cams, b, MARGEN[que], n)
    if not F: return None, 0, None
    si, no = QUE[que]; P = plantas._por_foto(verificador._siglip(), F, {**{"si": si}, **{f"no{i}": [x] for i, x in enumerate(no)}}); p = np.sort(P[:, 0])[::-1]; m = float(np.mean(p[:max(1, (len(p) + 1) // 2)]))      # la media de la mejor mitad: en alguna foto sale de refilón
    return m, len(F), no[int(P[:, 1:].mean(0).argmax())]


ESPEJO = {"espejo": ["a mirror hanging on a wall", "a framed mirror reflecting a room"], "cuadro": ["a framed painting", "a framed photograph", "a poster on a wall", "a framed print"], "otro": ["a window", "a television", "a shelf", "a wall clock"]}
CON_DIBUJO = {"dibujo": ["a wall with patterned wallpaper", "an exposed brick wall", "a wood panelled wall", "a natural stone wall"], "liso": ["a plain painted wall", "a wall with a window", "a wall with furniture and objects in front of it", "a kitchen wall with cabinets"], "azulejo": ["a tiled wall"]}


def en_pared(w, q, grueso=0.05):
    """la caja 3D de algo plano que está en la pared w, de q["u0"] a q["u1"]"""
    a = np.array(w["a"], float); e = np.array(w["b"], float) - a; e = e / max(1e-6, float(np.hypot(*e))); p = a + e * (q["u0"] + q["u1"]) / 2; return dict(cx=float(p[0]), cy=float(p[1]), sx=float(q["u1"] - q["u0"]), sy=grueso, yaw=float(math.atan2(e[1], e[0])), z0=float(q["z0"]), z1=float(q["z1"]))


def es_espejo(cams, w, q):
    """(24 dic) → probabilidad de que lo colgado sea un espejo y no un cuadro, por cómo se ve en las fotos; None si no se ve. En la foto enderezada un espejo parece un cuadro con la habitación dentro (y con quien graba)"""
    import plantas, verificador
    F = fotos(cams, en_pared(w, q), 0.12, 4)
    return plantas._notas(verificador._siglip(), F, ESPEJO)["espejo"] if F else None


FORMA_ESPEJO = {"redondo": ["a round mirror on a wall", "a circular mirror with a round frame"], "ovalado": ["an oval mirror on a wall"], "arco": ["an arched mirror with a curved top"], "octogonal": ["an octagonal mirror on a wall", "a mirror with cut corners"], "adornado": ["an ornate mirror with a carved crest on top"], "recto": ["a rectangular mirror on a wall", "a square mirror with straight edges"]}


MARCO_ESPEJO = {"madera": ["a mirror with a wooden frame"], "negro": ["a mirror with a black frame"], "dorado": ["a mirror with a gold frame", "a brass framed mirror"], "plateado": ["a mirror with a silver metal frame"], "blanco": ["a mirror with a white frame"], "espejo": ["a venetian mirror with a mirrored glass frame", "a mirror framed with bevelled mirror strips"], "mimbre": ["a mirror with a rattan or wicker frame"], "sin": ["a frameless mirror"]}
DE_MARCO = {"madera": [168, 116, 66], "negro": [32, 31, 30], "dorado": [186, 150, 88], "plateado": [178, 180, 182], "espejo": [196, 200, 200], "blanco": [232, 230, 225], "mimbre": [186, 146, 98], "sin": [196, 200, 200]}


def marco_espejo(cams, w, q):
    """de qué es el aro → (qué, probabilidad) o None"""
    import plantas, verificador
    F = fotos(cams, en_pared(w, q), 0.15, 4)
    if not F: return None
    d = plantas._notas(verificador._siglip(), F, MARCO_ESPEJO); k = max(d, key=d.get); return k, d[k]


def forma_espejo(cams, w, q):
    """(25 dic) un espejo redondo con su aro de madera se dibujaba como un cuadro de esquinas → (forma, probabilidad) o None"""
    import plantas, verificador
    F = fotos(cams, en_pared(w, q), 0.12, 4)
    if not F: return None
    d = plantas._notas(verificador._siglip(), F, FORMA_ESPEJO); r = (q["u1"] - q["u0"]) / max(0.05, q["z1"] - q["z0"]); d["redondo"] *= 1.0 if 0.78 < r < 1.28 else 0.6 if 0.55 < r < 1.6 else 0.1; d["ovalado"] *= 1.0 if not 0.88 < r < 1.14 else 0.4; s = sum(d.values()); k = max(d, key=d.get); return k, d[k] / max(1e-6, s)


VENTANA = {"ventana": ["a window", "a window with a view outside", "a glass door", "a window with blinds"], "espejo": ["a mirror hanging on a wall", "a framed mirror reflecting a room"], "cuadro": ["a framed painting", "a poster on a wall"], "tele": ["a television screen"], "otro": ["a kitchen cabinet", "a door", "a plain wall", "a fireplace"]}


HUECO = {"ventana": VENTANA["ventana"] + ["a window at night with dark glass"], "puerta": ["a closed door", "a wooden interior door", "an open doorway"], "espejo": VENTANA["espejo"], "cuadro": VENTANA["cuadro"], "otro": ["a kitchen cabinet", "a plain wall", "a fireplace", "a wardrobe"]}


def que_hueco(cams, w, q):
    """(25 dic) ¿ventana, puerta, espejo…? Una ventana alta de noche es un rectángulo oscuro que llega casi al suelo: el detector decía «ventana» y «puerta» a la vez y no se dibujaba ninguna → {clase: probabilidad} o None"""
    import plantas, verificador
    F = fotos(cams, en_pared(w, q), 0.10, 4)
    return plantas._notas(verificador._siglip(), F, HUECO) if F else None


def que_ventana(cams, w, q):
    """(24 dic) lo que se ha tomado por ventana, ¿lo es? Un espejo con marco, con la habitación dentro, salía como una ventana por la que se veía a quien graba → {clase: probabilidad} o None"""
    import plantas, verificador
    F = fotos(cams, en_pared(w, q), 0.10, 4)
    return plantas._notas(verificador._siglip(), F, VENTANA) if F else None


def pared_con_dibujo(cams, w, H):
    """(24 dic) → probabilidad de que la pared tenga dibujo de verdad (papel pintado, ladrillo, madera): solo entonces se dibuja con su foto; si no, es una pared pintada con cosas delante. None si no se ve"""
    import plantas, verificador
    L = math.dist(w["a"], w["b"]); k = max(1, int(round(L / 1.6))); F = []
    for i in range(k): F += fotos(cams, en_pared(w, dict(u0=L * i / k, u1=L * (i + 1) / k, z0=0.3, z1=H - 0.1)), 0.02, 2)
    return plantas._notas(verificador._siglip(), F, CON_DIBUJO)["dibujo"] if F else None


PIZARRA = {"pizarra": ["a chalkboard wall covered with white chalk writing and drawings", "a blackboard with chalk handwriting"], "otra": ["a plain dark painted wall", "a dark wardrobe or cupboard door", "a dark wall with pictures and shelves", "a wallpapered wall", "a window at night"]}


def es_pizarra(im, vista, notas=None):
    """(30 dic) una pared pintada de pizarra, llena de tizas, salía blanca: no tenía ni un trozo liso y en las fotos no era papel ni ladrillo. im: la pared enderezada → probabilidad (0 si no es oscura)"""
    if vista.mean() < 0.6 or np.median(im[vista].mean(1)) > 110: return 0.0
    if notas is None:
        import plantas, verificador
        from PIL import Image
        notas = plantas._notas(verificador._siglip(), [Image.fromarray(np.ascontiguousarray(im))], PIZARRA)
    return float(notas["pizarra"])


def cajas_de_moldura(esc, z, alto=0.10, largo=1.1):
    """trozos de pared de un metro a la altura de la moldura"""
    out = []
    for w in esc["paredes"]:
        a = np.array(w["a"], float); e = np.array(w["b"], float) - a; L = float(np.hypot(*e)); e = e / max(L, 1e-6)
        if L < 0.7: continue
        k = max(1, int(L / largo))
        for i in range(k): p = a + e * L * (i + 0.5) / k; out.append(dict(cx=float(p[0]), cy=float(p[1]), sx=float(min(largo, L / k)), sy=0.05, yaw=float(math.atan2(e[1], e[0])), z0=z - alto, z1=z + alto * 0.5))
    return out


def moldura(cams, esc, m, n=6):
    """la moldura se mira en los trozos de pared donde mejor se ve"""
    H = float(esc["medidas"]["alto"]); q = {"techo": "moldura_techo", "alta": "moldura_alta", "media": "moldura_media"}.get(m["tipo"])
    if q is None: return None, 0, None
    C = [(vistas(cams, b, 1), b) for b in cajas_de_moldura(esc, min(H - 0.02, m["z"]))]; C = sorted([(v[0][0], b) for v, b in C if v], key=lambda x: -x[0])[:n]
    if not C: return None, 0, None
    N = [nota(cams, b, q, 1) for _, b in C]; N = [x for x in N if x[0] is not None]
    if not N: return None, 0, None
    p = sorted((x[0] for x in N), reverse=True); return float(np.mean(p[:max(1, (len(p) + 1) // 2)])), len(N), max(set(x[2] for x in N), key=[x[2] for x in N].count)


def clase(o):
    """con qué se compara: una lámpara de techo de un palmo es un foco empotrado"""
    if o.get("tabique"): return None                                          # (2 ene) ya se ha mirado en sus fotos
    if o.get("columna"): return "columna"                                     # (25 dic) tres de tres no lo eran: el rincón de una vitrina y los de dos bañeras
    return "foco" if o["tipo"] == "lampara_techo" and max(o["caja"]["sx"], o["caja"]["sy"]) < 0.20 else o["tipo"]


def no_esta(p, n, minimo):
    """con dos fotos o más, por debajo del mínimo; con una sola, muy por debajo"""
    return p is not None and p < (minimo if n > 1 else 0.4 * minimo)


def minimo(k, n, suelo=None, bano=False):
    """(26 dic) una alfombra vista en tres fotos o más, o encima de una moqueta, tiene que verse mejor: el trozo de moqueta de delante de un mueble salía como una alfombra gris (0,40 en una foto). En 22: las de verdad, 0,67 o más; una medio tapada en un baño, 0,34 en una foto"""
    if k == "cortina" and bano: return 0.65                                    # (26 dic) en un baño casi nunca hay cortinas en la ventana: unas toallas colgadas salían como dos cortinas grises hasta el suelo (0,51 en una foto)
    return 0.45 if k == "alfombra" and (n >= 3 or suelo == "moqueta") else MINIMO.get(k, 0)


def objetos(t, objs, cams, solo=None, menos=(), suelo=None):
    """solo: nada más que estas clases (las lámparas se miran en cuanto se ponen: si era un farol o un marco, su sitio queda libre para él). quita de la lista lo que las fotos dicen que no está → cuántas cosas. Se pasa dos veces: antes de montar la escena (una escalera inventada tapaba la chimenea de verdad) y al final, con lo que haya añadido el detalle"""
    fuera = objetos.fuera = []; bano = any(o["tipo"] in ("inodoro", "banera", "ducha") for o in objs)
    for o in objs:
        k = clase(o)
        if k not in QUE or "comprobado" in o or solo and k not in solo or k in menos or k == "lampara_pie" and not CFG.get("comprobar_lamparas", True): continue
        b = dict(o["caja"]); b["z1"] = max(b["z1"], b["z0"] + 0.04); p, n, otra = nota(cams, b, k)
        if no_esta(p, 9 if k == "alfombra" and suelo == "moqueta" else n, minimo(k, n, suelo, bano)): o["parece"] = otra; fuera.append(o); t.log(f"comprobado {o.get('nombre', k)}: no está ({p:.2f} en {n} fotos; parece «{otra}»): fuera"); continue
        o["comprobado"] = None if p is None else round(p, 2); t.log(f"comprobado {o.get('nombre', k)}: " + ("no se ve entero en ninguna foto, se queda" if p is None else f"{p:.2f} en {n} foto(s)"))
    objs[:] = [o for o in objs if not any(o is q for q in fuera)]
    if solo: return len(fuera)
    for o in repetidas(objs): fuera.append(o); objs[:] = [q for q in objs if q is not o]; t.log(f"{o.get('nombre')}: es la misma lámpara que la de al lado, vista en menos fotos: fuera")
    return len(fuera)


def repetidas(objs, cerca=1.5):
    """la misma lámpara colgada, puesta en dos sitios: de dos a menos de metro y medio, la que se vio en la mitad de fotos (o menos) y peor"""
    L = [o for o in objs if o["tipo"] == "lampara_techo" and o["caja"]["z1"] - o["caja"]["z0"] > 0.3 and o.get("detecciones")]
    return [b for b in L if any(a is not b and math.hypot(a["caja"]["cx"] - b["caja"]["cx"], a["caja"]["cy"] - b["caja"]["cy"]) < cerca and b["detecciones"] <= 0.5 * a["detecciones"] and (b.get("comprobado") or 0) < (a.get("comprobado") or 0) - 0.1 for a in L)]


DE_CERCA = {"si": ["a horizontal wooden picture rail molding fixed on a wall", "a white dado rail running across a painted wall", "decorative plaster cornice molding"], "liso": ["a plain painted wall", "a blurry plain wall"], "pintura": ["the edge between two different paint colors on a wall", "a wall with paint test patches", "wallpaper ending in a straight line"],
            "otro": ["furniture against a wall", "a window sill", "a curtain", "window shutters with horizontal slats", "a kitchen worktop edge", "ceiling beams", "a baseboard at the floor"]}


def moldura_de_cerca(cams, esc, z):
    """(30 dic) la moldura, enderezada y en una tira de 40 cm: la media de lo que dicen todos los trozos de pared → (nota, cuántos)"""
    import geometria as g, plantas, verificador
    R = []
    for w in esc["paredes"]:
        a = np.array(w["a"], float); e = np.array(w["b"], float) - a; L = float(np.hypot(*e))
        if L < 0.7: continue
        e = e / L; k = max(1, int(L / 1.1))
        for i in range(k):
            im, _ = g.textura_nitida(cams, np.array([*(a + e * L * i / k), z - 0.2]), np.array([*e, 0.0]), np.array([0, 0, 1.0]), L / k, 0.4, normal=np.array([e[1], -e[0], 0.0]), px_m=250, max_cams=3)
            if g.ULTIMA_MASCARA.mean() >= 0.75: R.append(plantas._notas(verificador._siglip(), [Image.fromarray(np.ascontiguousarray(im))], DE_CERCA)["si"])
    return (float(np.mean(R)), len(R)) if len(R) >= 4 else (None, len(R))


def moldura_vale(tipo, antes, cerca):
    """en doce: las siete de verdad, 0,17 o más de cerca (una de escayola oscura, 0,08, pero 0,86 antes); las cinco inventadas (dos pinturas, muestras de color, el rodapié), 0,13 o menos"""
    return cerca is None or cerca >= 0.15 or tipo == "alta" and (antes or 0) >= 0.80


def molduras(t, esc, cams, cerca=None):
    M = []; antes_ = len(esc.get("molduras") or []); L = [m for m in esc.get("molduras") or [] if m["tipo"] != "techo"]
    if CFG.get("moldura_de_cerca", True) and len(L) >= 4:                     # (30 dic) cinco alturas en una pared eran las lamas de unas contraventanas
        t.log(f"{len(L)} molduras a la vez, a {' '.join(str(round(m['z'], 2)) for m in L)} m: son lamas, no molduras: fuera"); esc["molduras"] = [m for m in esc["molduras"] if not any(m is q for q in L)]
    for m in esc.get("molduras") or []:
        p, n, otra = moldura(cams, esc, m)
        if CFG.get("moldura_de_cerca", True) and m["tipo"] != "techo" and not no_esta(p, n, MINIMO.get("moldura_" + m["tipo"], 0)):
            c_, k_ = (cerca or moldura_de_cerca)(cams, esc, m["z"])
            if not moldura_vale(m["tipo"], p, c_): t.log(f"comprobada la moldura {m['tipo']} a {m['z']:.2f} m: de lejos {p or 0:.2f}, pero de cerca no lo es ({c_:.2f} en {k_} trozos): fuera"); continue
        if no_esta(p, n, MINIMO.get("moldura_" + m["tipo"], 0)): t.log(f"comprobada la moldura {m['tipo']} a {m['z']:.2f} m: no está ({p:.2f} en {n} trozos; parece «{otra}»): fuera"); continue
        M.append(m); t.log(f"comprobada la moldura {m['tipo']} a {m['z']:.2f} m: " + ("no se ve" if p is None else f"{p:.2f} en {n} trozos"))
    f = antes_ - len(M)
    if "molduras" in esc: esc["molduras"] = M
    return f


DE_PARED = {"aplique": ["a wall lamp mounted on a wall", "a wall sconce light", "a picture light above a painting"], "techo": ["a lamp hanging from the ceiling", "a chandelier hanging from the ceiling", "a ceiling light fixture"]}


def donde_tocan(miradas, paredes, H):
    """(25 dic) un aplique visto en tres fotos casi iguales salía flotando a setenta centímetros de su pared, como una araña de brazos: su sitio es donde esas miradas tocan la primera pared → (pared, u, z) o None"""
    import detalles_pared as dp
    P = []
    for c, d in miradas or []:
        c, d = np.array(c, float), np.array(d, float); me = None
        for w in paredes:
            a, e, m, L = dp._marco(w); k = float(d[:2] @ m)
            if k > -1e-3: continue                                            # la pared se mira desde dentro
            t_ = float((a - c[:2]) @ m) / k; q = c + d * t_; u = float((q[:2] - a) @ e)
            if t_ > 0.3 and -0.02 < u < L + 0.02 and (me is None or t_ < me[0]): me = (t_, w, u, float(q[2]))
        if me and 1.1 < me[3] < H - 0.15: P.append(me)
    if len(P) < 2: return None
    n = max({q[1]["nombre"] for q in P}, key=lambda k: sum(q[1]["nombre"] == k for q in P)); Q = [q for q in P if q[1]["nombre"] == n]; u, z = float(np.median([q[2] for q in Q])), float(np.median([q[3] for q in Q])); Q = [q for q in Q if abs(q[2] - u) < 0.35 and abs(q[3] - z) < 0.35]
    return (Q[0][1], u, z) if len(Q) >= 2 and len(Q) > 0.5 * len(miradas) else None


def lamparas_de_pared(t, esc, cams):
    """(24 dic) el detector llama igual a todas las lámparas altas: la que está pegada a la pared a media altura es un aplique y se dibujaba colgando del techo por un hilo"""
    import plantas, verificador, detalles_pared as dp
    H = float(esc["medidas"]["alto"]); n = 0
    for o in list(esc["objetos"]):
        b = o["caja"]
        if o["tipo"] != "lampara_techo" or b["z0"] < 1.1 or b["z0"] > H - 0.45: continue
        p = np.array([b["cx"], b["cy"]]); C = []
        for w in esc["paredes"]:
            a, e, m, L = dp._marco(w); u, d = float((p - a) @ e), abs(float((p - a) @ m))
            if -0.05 < u < L + 0.05: C.append((d, u, w))
        if not C: continue
        d, u, w = min(C, key=lambda q: q[0])
        lejos, mi_ = None, o.pop("_miradas", None)
        if d > 0.42 and b["z1"] < H - 0.2 and CFG.get("aplique_por_miradas", True): lejos = donde_tocan(mi_, esc["paredes"], H)
        if lejos is None and d > (0.15 if b["z1"] > H - 0.18 and (b["z0"] + b["z1"]) / 2 > H - 0.5 else 0.42): continue      # si llega al techo, solo si está pegada a la pared (la mancha de luz del aplique sube hasta arriba)
        ru_ = t.ruta("recortes", "obj%02d.jpg" % o["id"]); F = [Image.open(ru_).convert("RGB")] if lejos is not None and os.path.exists(ru_) else fotos(cams, b, 0.5, 4)      # (mal situada, en su sitio no se ve nada: vale la foto donde se encontró)
        if not F: continue
        if lejos is not None: q_ = np.asarray(F[0]).astype(float); h_, w_ = q_.shape[:2]; q_ = q_[int(0.30 * h_):int(0.62 * h_), int(0.32 * w_):int(0.68 * w_)].reshape(-1, 3); o["color"] = [int(v_) for v_ in np.median(q_[q_.mean(1) <= np.percentile(q_.mean(1), 60)], 0)] if len(q_) > 50 else o.get("color")      # la pantalla: lo del centro, sin la pared
        r = plantas._notas(verificador._siglip(), F, DE_PARED)
        if r["aplique"] < (0.55 if lejos is None else 0.75): continue
        if lejos is not None: w, u, z_ = lejos; d = 0.0; b = dict(b, z0=z_ - (b["z1"] - b["z0"]) / 2, z1=z_ + (b["z1"] - b["z0"]) / 2)
        esc["objetos"][:] = [q for q in esc["objetos"] if q is not o]; n += 1; z = float(np.clip((b["z0"] + b["z1"]) / 2, 1.3, H - 0.3)); ya = next((q for q in w.get("detalles") or [] if q["que"] == "aplique" and abs(q["u"] - u) < 0.45), None); k = plantas._notas(verificador._siglip(), F, dp.LUZ); k = max(k, key=k.get)
        os_ = [q_ for q_ in (dp.color_de_pantalla(f_) for f_ in F) if q_] if k == "pantalla" and CFG.get("aplique_oscuro", True) else []; os_ = [int(v_) for v_ in np.median([q_[0] for q_ in os_], 0)] if os_ and np.median([q_[1] for q_ in os_]) < 0.62 else None
        if not ya: w.setdefault("detalles", []).append(dict(que="aplique", u=round(u, 3), z=round(z, 3), an=round(float(np.clip(max(b["sx"], b["sy"]), 0.10, 0.36)), 3), al=round(float(np.clip(b["z1"] - b["z0"], 0.12, 0.36)), 3), color=list(o.get("color") or (232, 220, 196)), clase=k, encendido=True, **(dict(oscura=True) if os_ else {}))); w["detalles"][-1].update(dict(color=os_, encendido=False) if os_ else {})
        t.log(f"{o.get('nombre')}: está en la pared ({r['aplique']:.2f}), a {d:.2f} m: aplique {k} en {w['nombre']} a {z:.2f} m" + (" (ya estaba)" if ya else ""))
    L = [d for w in esc["paredes"] for d in w.get("detalles") or [] if d["que"] == "aplique" and d.get("clase") == "pantalla"]; os_ = [d for d in L if d.get("oscura")]
    if os_ and len(os_) < len(L) and len(L) <= 6: [d.update(color=list(os_[0]["color"]), oscura=True, encendido=False) for d in L if not d.get("oscura")]      # van a pares: si a una se le vio la tela oscura, la otra también lo es
    return n
