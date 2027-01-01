"""(24 dic) El sofá, medido en sus fotos: su frente y su asiento se enderezan y se leen las juntas entre cojines del asiento (cuántas plazas tiene de verdad y dónde se parten),
la altura del cojín y del faldón, y las patas. Antes salía siempre un cojín cada 72 cm."""
import math
import numpy as np
from scipy import ndimage
import geometria as g
import cojines
from comun import CFG


def vistas(o, cams, px=300):
    """→ (frente, máscara, asiento desde arriba, máscara) con la u hacia la derecha de quien mira el sofá de frente"""
    c0, ex, ad, L, F = cojines.ejes(o); b = o["caja"]; up = np.array([0, 0, 1.0]); de = np.cross(np.array([*(-ad), 0.0]), up)[:2]; P0 = c0 + ad * (F - 0.02) - de * L; e3 = np.array([*de, 0.0])
    f, c1 = g.textura_nitida(cams, np.array([*P0, b["z0"]]), e3, up, 2 * L, 0.62, normal=np.array([*ad, 0.0]), px_m=px, max_cams=6); m1 = g.ULTIMA_MASCARA.copy() if c1 else np.zeros(f.shape[:2], bool)
    a, c2 = g.textura_nitida(cams, np.array([*P0, b["z0"] + 0.46]), e3, np.array([*(-ad), 0.0]), 2 * L, max(0.4, 2 * F - 0.35), normal=up, px_m=px, max_cams=6); m2 = g.ULTIMA_MASCARA.copy() if c2 else np.zeros(a.shape[:2], bool)
    return f, m1, a, m2, float(np.sign(de @ ex))


def rayas(im, m, px):
    """por columnas, cuánto se parece a una junta: una raya vertical oscura de 1 a 3 cm, en la mayoría de las filas (en niveles de gris; NaN si no se ve)"""
    a = ndimage.gaussian_filter(im.astype(np.float32).mean(2), (0.004 * px, 0.003 * px)); d = max(3, int(0.022 * px)); r = np.full(a.shape, np.nan, np.float32); r[:, d:-d] = (a[:, 2 * d:] + a[:, :-2 * d]) / 2 - a[:, d:-d]; r[~m] = np.nan; v = np.isfinite(r).mean(0) > 0.5
    import warnings
    with warnings.catch_warnings(): warnings.simplefilter("ignore"); s = np.nanmedian(r, 0)
    s[~v] = np.nan; return s


def juntas(f, m1, a, m2, px, alto_asiento=0.46):
    """→ posiciones (de 0 a 1) de las juntas entre los cojines del asiento, o None si no se ve claro"""
    h, w = m1.shape; z = lambda q: int(np.clip(h - q * px, 0, h)); s = rayas(f[z(alto_asiento + 0.02):z(alto_asiento - 0.13)], m1[z(alto_asiento + 0.02):z(alto_asiento - 0.13)], px)
    if m2.mean() > 0.3: s2 = rayas(a[-int(0.32 * px):], m2[-int(0.32 * px):], px)                          # el borde delantero del asiento visto desde arriba (la última fila es la de delante)
    else: s2 = np.full(w, np.nan)
    if np.isfinite(s).mean() < 0.55: return None
    k = max(3, int(0.05 * px)); M = lambda q: ndimage.maximum_filter1d(np.where(np.isfinite(q), q, -99), k); A, B = M(s), M(s2); ru = np.nanmedian(np.abs(s - np.nanmedian(s))) + 0.5; nota = np.where(B > -50, np.maximum(A, 0) + 0.7 * np.maximum(B, 0), 1.3 * np.maximum(A, 0)); P = []
    for x in np.argsort(-nota):
        if nota[x] < max(7.0, 4.5 * ru): break
        if min(x, w - x) < 0.30 * px or any(abs(x - y) < 0.36 * px for y in P): continue
        P.append(int(x))
        if len(P) == 5: break
    return sorted(P)


def franjas(f, m, px):
    """las rayas horizontales del frente: dónde acaba el cojín y empieza el faldón, y dónde acaba el faldón (debajo, patas o sombra) → (z del faldón arriba, z del faldón abajo) o None"""
    a = ndimage.gaussian_filter1d(f.astype(np.float32).mean(2), 0.004 * px, axis=0); h, w = a.shape; per = np.array([np.median(a[r][m[r]]) if m[r].mean() > 0.4 else np.nan for r in range(h)]); z = lambda r: (h - r) / px; d = max(3, int(0.018 * px))
    r1 = [((per[r - d] + per[r + d]) / 2 - per[r], r) for r in range(d, h - d) if 0.22 < z(r) < 0.40 and np.isfinite(per[[r - d, r, r + d]]).all()]
    zs = z(max(r1)[1]) if r1 and max(r1)[0] > 3.5 else None
    r2 = [(per[r - d] - per[r + d], r) for r in range(d, h - d) if 0.05 < z(r) < (zs or 0.3) - 0.06 and np.isfinite(per[[r - d, r + d]]).all()]
    zb = z(max(r2)[1]) if r2 and max(r2)[0] > 14 else None
    return zs, zb


def brazo(f, m, px, L):
    """(24 dic) ancho del brazo en el frente: la raya entre el brazo y el cojín del asiento, a la misma distancia de los dos lados → metros o None"""
    h, w = m.shape; z = lambda q: int(np.clip(h - q * px, 0, h)); s = rayas(f[z(0.50):z(0.34)], m[z(0.50):z(0.34)], px); a, b = int(0.07 * px), int(min(0.36, 0.2 * L) * px)
    if np.isfinite(s).mean() < 0.5 or b - a < 10: return None
    q = np.where(np.isfinite(s), s, -99); I, D = q[a:b], q[::-1][a:b]; i, d = int(I.argmax()), int(D.argmax()); ru = np.nanmedian(np.abs(s - np.nanmedian(s))) + 0.5; u = max(6.0, 3.5 * ru)
    if I[i] > u and D[d] > u and abs(i - d) < 0.05 * px: return float((i + d) / 2 + a) / px
    return None


ESTILO = {"mullido": ["an overstuffed leather sofa with thick padded arms", "a chunky sofa with fat soft arms", "a puffy recliner sofa"], "rollo": ["a traditional sofa with rounded scroll arms", "a sofa with rolled arms", "an english roll arm sofa", "a howard style sofa with low set back arms"],
          "recto": ["a modern sofa with straight square arms", "a sofa with boxy track arms"], "fino": ["a mid-century sofa with thin slim arms"], "madera": ["a sofa with exposed wooden arms", "a sofa with a visible wooden frame and loose cushions"], "sin": ["an armless sofa"], "chester": ["a chesterfield sofa with button tufting"]}
PATAS = {"torneadas": ["a sofa with turned wooden legs", "a sofa with carved wooden feet"], "conicas": ["a sofa on tall tapered wooden legs"], "tacos": ["a sofa with short block feet", "a sofa with small square feet"], "metal": ["a sofa with metal legs"],
         "suelo": ["a sofa that sits directly on the floor with no visible legs", "a sofa with a fabric skirt down to the floor"]}


# (24 dic) una butaca suelta: qué modelo es (los dibuja modelos_sillones.py). «cubo», «relax», «rollo» y «chester» se dibujan como un sofá de una plaza
SILLON = {"cubo": ["a boxy armchair with thick straight arms", "a square club armchair with wide arms"], "curvo": ["a slim armchair with a high back, thin curved arms and tapered wooden legs", "a small fabric armchair with slender arms and wooden legs"],
          "orejero": ["a wingback armchair", "a wing chair with a very high back"], "barril": ["a round tub chair", "a barrel armchair with a curved back that wraps around"], "concha": ["a velvet shell armchair with a scalloped back and thin metal legs", "an accent chair with a petal shaped channel back"], "madera": ["an armchair with exposed wooden arms and a wooden frame", "a mid-century lounge chair with wooden armrests"],
          "laminado": ["a bentwood lounge chair with a long cushion", "a cantilever armchair made of bent plywood"], "relax": ["an overstuffed recliner armchair", "a bulky leather recliner"], "rollo": ["a traditional armchair with rolled arms and a skirt"], "chester": ["a chesterfield armchair with button tufting"]}
SIN_MODELO = ("cubo", "relax", "rollo", "chester")


def clase_sillon(n, minimo=0.40, ventaja=1.25):
    """n: {clase: probabilidad} → el modelo, si gana con claridad a los que se dibujan como un sofá corto; si no, None"""
    k = max((q for q in n if q not in SIN_MODELO), key=n.get); return k if n[k] > minimo and n[k] > ventaja * max(n[q] for q in SIN_MODELO if q in n) else None


MADERAS = {"negra": ([38, 30, 26], "black painted wood"), "oscura": ([82, 50, 34], "dark brown wood"), "rojiza": ([128, 66, 40], "reddish mahogany wood"), "media": ([146, 96, 58], "medium brown wood"), "miel": ([184, 128, 74], "honey coloured oak wood"), "clara": ([206, 170, 124], "light pale wood"), "blanca": ([228, 224, 214], "white painted wood")}


def es_tono_de_madera(c): return bool(c) and c[0] > 1.06 * c[1] and c[1] > 1.06 * c[2]


def madera_de_los_brazos(t, o, M, F, notas=None):
    """(29 dic) el color de los brazos y las patas de una butaca de madera: medido a la altura de las patas era el de la tela que cuelga (unos brazos de nogal salían verde claro), y casi siempre faltaba. Si lo medido no es de madera, el que se le ve en las fotos"""
    if es_tono_de_madera(o.get("color_patas")): return False
    import plantas
    r = np.asarray((notas or (lambda I, D: plantas._por_foto(M, I, D)))(F, {k: [f"an armchair with {x[1]} arms", f"a chair with a {x[1]} frame"] for k, x in MADERAS.items()})).mean(0); w = r ** 1.5; c = (w @ np.array([x[0] for x in MADERAS.values()], float)) / w.sum()
    a = o.get("color_patas"); o["color_patas"] = [int(v) for v in c * (1.0 if r[-1] > 0.4 else 0.85)]; t.log(f"{o.get('nombre')}: madera de los brazos {o['color_patas']}" + (f" (medía {a}, que es la tela)" if a else "")); return True


def estilo(t, o, cams, X):
    """de qué estilo es (brazos y patas), por sus fotos: pone o["sofa_estilo"] y o["sofa_patas"] si se ve claro"""
    import verificador, plantas
    F = [f[0] for f in verificador.recortes(cams, o, X, n=3)]
    if not F: return
    n_ = (lambda D: {k: [x.replace("sofa", "armchair") for x in v] for k, v in D.items()}) if o["tipo"] == "sillon" and max(o["caja"]["sx"], o["caja"]["sy"]) < 1.3 else (lambda D: D)      # (24 dic) si solo una frase decía «sillón», esa ganaba siempre
    M = verificador._siglip()
    if o["tipo"] == "sillon" and max(o["caja"]["sx"], o["caja"]["sy"]) < 1.24 and not o.get("partes") and CFG.get("sillon_clase", True):
        n = plantas._notas(M, F, SILLON); k = clase_sillon(n); t.log(f"{o.get('nombre')}: butaca {k or 'de cojines'} ({', '.join(f'{x} {v:.2f}' for x, v in sorted(n.items(), key=lambda z: -z[1])[:3])})")
        if k: o["sillon_clase"] = k
        if k == "concha": q_ = plantas._notas(M, F, {"dorado": ["a chair with thin gold metal legs", "a chair with brass legs"], "negro": ["a chair with thin black metal legs"], "madera": ["a chair with wooden legs"]}); o["patas_de"] = max(q_, key=q_.get)
    a, b = plantas._notas(M, F, n_(ESTILO)), plantas._notas(M, F, n_(PATAS)); k = max(a, key=a.get); q = max(b, key=b.get)
    if k in ("mullido", "recto") and a["rollo"] > 0.30 and b["torneadas"] > 0.35: k = "rollo"                # patas torneadas y brazos que podrían ser de rollo: el inglés de siempre
    if k == "mullido" and o.get("material") != "piel" and a["recto"] > 0.8 * a["mullido"]: k = "recto"      # de tela y casi empatados: los de tela modernos son rectos; los mullidos de verdad se ven clarísimos
    if a[k] < 0.30: return
    o["sofa_estilo"] = k
    if b[q] > 0.36: o["sofa_patas"] = q
    if (k == "madera" or o.get("sillon_clase") in ("madera", "laminado")) and CFG.get("brazos_de_madera", True): madera_de_los_brazos(t, o, M, F)
    t.log(f"{o.get('nombre')}: brazos {k} ({', '.join(f'{x} {v:.2f}' for x, v in sorted(a.items(), key=lambda z: -z[1])[:3])}), patas {o.get('sofa_patas', '¿?')} ({q} {b[q]:.2f})")


def medir(t, o, cams, px=300):
    f, m1, a, m2, sg = vistas(o, cams, px); L = max(o["caja"]["sx"], o["caja"]["sy"]) if False else o["caja"]["sx"]
    if m1.mean() < 0.4: return None
    J = juntas(f, m1, a, m2, px); zs, zb = franjas(f, m1, px); w = m1.shape[1]; d = {}
    if J is not None:
        c = [0.0] + [x / w for x in J] + [1.0]; an = np.diff(c) * L; de = an[1:-1] if len(an) > 2 else an
        if len(J) and (max(an) > 2.1 * min(an) or min(an) < 0.42): J = None                                # partes muy desiguales: no son las juntas
        elif len(J) == 0 and L > 1.75: J = None                                                        # un sofá grande de una sola pieza es raro: seguramente no se ve
    if J is not None: u = [x / w for x in J]; d["juntas"] = [round(v if sg > 0 else 1 - v, 3) for v in (u if sg > 0 else u[::-1])]; d["plazas"] = len(J) + 1
    br = brazo(f, m1, px, L)
    if br: d["brazo"] = round(br, 3)
    if zs: d["z_asiento"] = round(zs, 3)
    if zb: d["z_faldon"] = round(zb, 3)
    if o["tipo"] == "sillon" and L < 1.15 and d.get("plazas", 1) > 1: d["plazas"] = 1; d["juntas"] = []      # (24 dic) en un sillón de un metro no caben dos: era una arruga o el canto del brazo
    if not d: return None
    o["sofa"] = d; t.log(f"{o.get('nombre')}: " + (f"{d['plazas']} cojines de asiento" if "plazas" in d else "juntas no claras") + (f", faldón de {zb or 0.06:.2f} a {zs:.2f} m" if zs else "") + (f", brazos de {100 * br:.0f} cm" if br else ""))
    return d


def dentro_de(X, b, m=0.05):
    """los puntos de la nube que caen en la planta de la caja, del suelo a un poco por encima"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; return X[(np.abs(d[:, 0] * c + d[:, 1] * s) < b["sx"] / 2 + m) & (np.abs(-d[:, 0] * s + d[:, 1] * c) < b["sy"] / 2 + m) & (X[:, 2] > 0.08) & (X[:, 2] < b["z1"] + 0.08)]


def lado_alto(P, b, veces=1.6):
    """(24 dic) en qué lado largo tiene el respaldo: donde hay más casillas de 8 cm con algo alto (no puntos: un cojín cerca de la cámara tiene miles) → 1 (y+), −1 (y−) o None si no está claro, y cuántas veces más"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = P[:, :2] - [b["cx"], b["cy"]]; lx, ly = d[:, 0] * c + d[:, 1] * s, -d[:, 0] * s + d[:, 1] * c; al = P[:, 2] > max(0.52, b["z1"] - 0.30); h = b["sy"] / 2
    if al.sum() < 40: return None, 0.0
    f = lambda m: len(np.unique(np.floor(np.c_[lx[m], ly[m]] / 0.08).astype(int), axis=0)); a, z = f(al & (ly > 0.2 * h)), f(al & (ly < -0.2 * h)); r = (max(a, z) + 1) / (min(a, z) + 1); return (1 if a > z else -1) if a + z > 8 and r > veces else None, r


def forma_l(P, b, lado, minimo=0.45):
    """(24 dic) un sofá en L: hasta dónde llega el asiento a lo hondo, columna a columna desde el respaldo (lado: 1 si está en y+). Si en una punta llega bastante más lejos, y no en una tira estrecha, ahí está la chaise longue → [parte de siempre, chaise] en los ejes de la caja, o None"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = P[:, :2] - [b["cx"], b["cy"]]; lx, ly = d[:, 0] * c + d[:, 1] * s, (-d[:, 0] * s + d[:, 1] * c) * lado; ex, ey = b["sx"] / 2, b["sy"] / 2; m = (P[:, 2] > 0.2) & (P[:, 2] < 0.75) & (ly < ey + 0.03) & (np.abs(lx) < ex + 0.03); lx, ly = lx[m], ly[m]; n = max(4, round(2 * ex / 0.08)); k = np.clip(((lx + ex) / (2 * ex) * n).astype(int), 0, n - 1); F = np.array([ey - np.percentile(ly[k == i], 4) if (k == i).sum() > 12 else np.nan for i in range(n)])
    if np.isfinite(F).mean() < 0.6: return None
    F = np.interp(np.arange(n), np.where(np.isfinite(F))[0], F[np.isfinite(F)]); F = ndimage.median_filter(F, 3, mode="nearest"); best = None
    for i in range(1, n):                                                     # el corte que mejor separa dos fondos distintos
        a, z = np.median(F[:i]), np.median(F[i:]); q = np.abs(F[:i] - a).sum() + np.abs(F[i:] - z).sum()
        if best is None or q < best[0]: best = (q, i, a, z)
    _, i, a, z = best; an = 2 * ex / n; iz = a > z; w = i * an if iz else (n - i) * an; co, la = min(a, z), max(a, z)
    if la - co < 0.35 or w < minimo or w > 0.62 * 2 * ex or not 0.6 < co < 1.3: return None
    x = -ex + i * an; pr, ch = ([x, ex], [-ex, x]) if iz else ([-ex, x], [x, ex]); y = lambda f: sorted((lado * ey, lado * (ey - f))); return [[float(-ex), float(ex), *map(float, y(co))], [float(ch[0]), float(ch[1]), *map(float, y(min(la, 2 * ey)))]]


def en_partes(o, P, m=0.06):
    """qué puntos caen dentro de las partes de un sofá en L"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = P[:, :2] - [b["cx"], b["cy"]]; lx, ly = d[:, 0] * c + d[:, 1] * s, -d[:, 0] * s + d[:, 1] * c; return np.any([(lx > p[0] - m) & (lx < p[1] + m) & (ly > p[2] - m) & (ly < p[3] + m) for p in o["partes"]], 0)


def orientar(o, P=None):
    """(24 dic) el lado largo de un sofá va a lo largo de su x y el respaldo detrás; los que añade el revisor venían cruzados (0,8 de largo por 1,9 de fondo) y se dibujaban como un sofá en L raro → True si lo ha girado"""
    b = o["caja"]; giro = False
    if max(b["sx"], b["sy"]) >= 1.2 and b["sy"] > 1.1 * b["sx"]: b["sx"], b["sy"] = b["sy"], b["sx"]; b["yaw"] = float((b["yaw"] + math.pi / 2 + math.pi) % (2 * math.pi) - math.pi); o.pop("partes", None); o.pop("respaldo", None); giro = True
    if P is not None and len(P) > 300:                                        # el respaldo está donde hay puntos altos
        l, r = lado_alto(P, b); de = o.get("respaldo_por") == "pared" or "respaldo" not in o or giro
        if l is not None and (de or l != o["respaldo"] and r > 2.2):          # (24 dic, Pol: «el sofá del revés») antes no se miraba nunca, porque ya venía puesto por la pared más cercana o por la forma de la caja
            if l != o.get("respaldo"): o.pop("partes", None)                  # una L deducida con el respaldo en el otro lado no vale
            o["respaldo"] = l; o["respaldo_por"] = "puntos"
        pa = o.get("partes") or []
        if len(pa) > 1 and pa[1][1] - pa[1][0] < 0.45: o.pop("partes"); pa = []      # una «chaise longue» de un palmo no es nada
        if len(pa) < 2 and b["sx"] > 1.5 and b["sy"] > 1.2 and o.get("respaldo"):
            q = forma_l(P, b, o["respaldo"])
            if q: o["partes"] = q
    return giro


CARA = {"delante": ["the front of a sofa with its seat cushions", "a sofa facing the camera"], "detras": ["the back of a sofa seen from behind", "a sofa facing away from the camera", "the rear side of a couch"]}


def cuadra(desde, delante, frente):
    """desde: desde dónde se hizo cada foto (vector del mueble a la cámara); delante: probabilidad de que en esa foto se le vea de frente → cuánto apoyan entre todas que mire hacia «frente» (negativo: mira al revés)"""
    f = np.asarray(frente, float) / np.linalg.norm(frente); s = 0.0
    for d, p in zip(desde, delante): d = np.asarray(d, float)[:2]; s += float(d @ f / max(1e-6, np.linalg.norm(d))) * math.tanh(math.log(max(1e-6, p) / max(1e-6, 1 - p)) - 0.1)
    return s


def segun_fotos(t, o, P):
    """(24 dic) hacia dónde mira un sofá o una butaca: lo que dicen sus fotos (orientacion.py) y dónde tiene lo alto, juntos. Con las cajas de Apple acierta 25 de 25 sofás y 6 de 10 butacas y pufs; solo con lo alto, 19 de 35 → apoyo que gana, o None"""
    import orientacion
    v = (o.get("rumbos") or {}).get("v"); b = o["caja"]
    if not v or len(o.get("partes") or []) > 1: return None
    n = [orientacion.apoyo(v, b["yaw"] + k * math.pi / 2) for k in range(4)]; l, r = lado_alto(P, b) if len(P) > 300 else (None, 0)
    if l is not None: n[3 if l == 1 else 1] += 0.7 * min(3.0, math.log(max(1.0, r)))
    if b["sx"] > 1.35 * b["sy"]: n[0] -= 1.0; n[2] -= 1.0                     # un sofá mira por un lado largo
    k = int(np.argmax(n)); ahora = 3 if o.get("respaldo", 1) == 1 else 1
    if k == ahora or n[k] - n[ahora] < 0.15: return n[ahora]
    if k in (0, 2): b["yaw"] = float((b["yaw"] + (math.pi / 2 if k == 0 else -math.pi / 2) + math.pi) % (2 * math.pi) - math.pi); b["sx"], b["sy"] = b["sy"], b["sx"]; o["respaldo"] = 1      # con el respaldo en +y se mira hacia −y
    else: o["respaldo"] = 1 if k == 3 else -1
    o["respaldo_por"] = "fotos"; t.log(f"{o.get('nombre')}: por sus fotos y lo alto que tiene mira hacia otro lado ({n[k]:+.2f} frente a {n[ahora]:+.2f}): se gira {'media vuelta' if k in (1, 3) else 'un cuarto'}"); return n[k]


def por_fotos(t, o, cams, X, n=8):
    """(24 dic, Pol: «el sofá del revés») ¿se le ve el asiento desde donde debería, o la espalda? En 20 sofás medidos por Apple las fotos apoyan a los 18 bien puestos y llevan la contraria a los 2 que no. Solo se da la vuelta si lo dicen claro"""
    import verificador, plantas
    from PIL import Image
    import os
    if len(o.get("partes") or []) > 1: return None                            # en un sofá en L ya manda su forma
    b = o["caja"]; I, D = [], []
    for _, i, q, _ok in verificador.mejores(cams, b, X, n):
        c = cams[i]; k = verificador.giro(c); im = np.rot90(np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")), k); q = verificador.girar_caja(q, c.w, c.h, k); H, W = im.shape[:2]; m = 0.15 * max(q[2] - q[0], q[3] - q[1]); r = [int(max(0, q[0] - m)), int(max(0, q[1] - m)), int(min(W, q[2] + m)), int(min(H, q[3] + m))]
        if min(r[2] - r[0], r[3] - r[1]) >= 24: I.append(Image.fromarray(im[r[1]:r[3], r[0]:r[2]].copy())); D.append(np.asarray(c.C)[:2] - [b["cx"], b["cy"]])
    if len(I) < 2: return None
    p = plantas._por_foto(verificador._siglip(), I, CARA)[:, 0]; fr = cojines.ejes(o)[2]; s = cuadra(D, p, fr); la = np.array([-fr[1], fr[0]]); L = {0: s, 180: -s}
    if max(b["sx"], b["sy"]) < 1.35 * min(b["sx"], b["sy"]): L[90] = cuadra(D, p, la); L[-90] = -L[90]      # casi cuadrado: el respaldo puede estar en cualquiera de los cuatro lados
    k = max(L, key=L.get)
    if k == 0 or L[k] < 0.5 or L[k] - s < 1.0: return s
    if k == 180: o["respaldo"] = -o.get("respaldo", 1)
    else: b["yaw"] = float((b["yaw"] + math.radians(k) + math.pi) % (2 * math.pi) - math.pi); b["sx"], b["sy"] = b["sy"], b["sx"]
    t.log(f"{o.get('nombre')}: en las fotos se le ve del otro lado ({s:+.2f} como estaba, {L[k]:+.2f} girado {abs(k)}°, {len(I)} fotos): se gira"); return L[k]


def con_chaise(o, q):
    """¿es q (una pieza baja, sin respaldo, pegada a una punta y que sale hacia delante) la chaise longue del sofá o? → la caja nueva y las dos partes, o None"""
    b, d = o["caja"], q["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); g_ = 1 if o.get("respaldo", 1) > 0 else -1; ex, ey = b["sx"] / 2, b["sy"] / 2; an = abs((d["yaw"] - b["yaw"] + math.pi / 4) % (math.pi / 2) - math.pi / 4)
    if b["sx"] < 1.2 or an > math.radians(20) or d["z1"] > min(0.62, b["z1"] - 0.12): return None
    cc, ss = math.cos(d["yaw"]), math.sin(d["yaw"]); E = np.array([[d["cx"] + cc * x - ss * y, d["cy"] + ss * x + cc * y] for x in (-d["sx"] / 2, d["sx"] / 2) for y in (-d["sy"] / 2, d["sy"] / 2)]) - [b["cx"], b["cy"]]; lx, ly = E @ [c, s], E @ [-s, c]; v = ey - g_ * ly; x0, x1, v0, v1 = float(lx.min()), float(lx.max()), float(v.min()), float(v.max()); w = x1 - x0; dr = (x0 + x1) / 2 > 0
    if not 0.42 < w < 1.3 or v1 < 2 * ey + 0.2 or v1 > 2 * ey + 1.4 or v0 > 2 * ey + 0.3 or v0 < -0.1 or (x0 > ex + 0.3 or (x0 + x1) / 2 < ex - 0.75 * w if dr else x1 < -ex - 0.3 or (x0 + x1) / 2 > -ex + 0.75 * w): return None
    X0, X1 = (-ex, max(ex, min(x1, ex + 1.0))) if dr else (min(-ex, max(x0, -ex - 1.0)), ex); a, z = (min(x0, X1 - 0.5), X1) if dr else (X0, max(x1, X0 + 0.5)); m, L, V = (X0 + X1) / 2, X1 - X0, v1; yc = g_ * (ey - V / 2)      # centro nuevo, en los ejes del sofá
    fr, tr = lambda t: g_ * (V / 2 - t), V; pr = sorted((fr(0.0), fr(2 * ey))); ch = sorted((fr(0.0), fr(tr))); return dict(b, cx=float(b["cx"] + c * m - s * yc), cy=float(b["cy"] + s * m + c * yc), sx=float(L), sy=float(V)), [[float(-L / 2), float(L / 2), *map(float, pr)], [float(a - m), float(z - m), *map(float, ch)]]


def bordes(X, b, n=8):
    """hasta dónde llega el asiento en cada casilla (n × n) de su planta → (lo alto del centro de cada uno de los cuatro bordes, parte de las casillas que pasan de 60 cm, cuántas se ven)"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; u, v = (d @ [c, s]) / b["sx"], (d @ [-s, c]) / b["sy"]; k = (np.abs(u) < 0.52) & (np.abs(v) < 0.52) & (X[:, 2] > 0.1) & (X[:, 2] < max(b["z1"], 0.5) + 0.45); i, j, z = np.clip(((u[k] + 0.5) * n).astype(int), 0, n - 1), np.clip(((v[k] + 0.5) * n).astype(int), 0, n - 1), X[k][:, 2]
    A = np.full((n, n), np.nan)
    for p in range(n):
        for q in range(n):
            m = (i == p) & (j == q)
            if m.sum() > 8: A[p, q] = np.percentile(z[m], 90)
    v_ = np.isfinite(A); med = lambda e: float(np.median(e[np.isfinite(e)])) if np.isfinite(e).sum() >= n // 2 else None; return [med(e) for e in (A[0], A[-1], A[:, 0], A[:, -1])], float((A[v_] > 0.6).mean()) if v_.any() else 1.0, float(v_.mean())


def baja_por_los_bordes(q, X):
    """(1 ene) el saliente del sofá en L de 42444474, medido pisando el sofá, tenía 88 cm de alto: los del respaldo del otro. Mirando sus bordes, ninguno de los tres que se ven pasa de 60: no tiene respaldo ni brazos → True/False"""
    B, _, visto = bordes(X, q["caja"]); B = [e for e in B if e is not None]; return len(B) >= 3 and max(B) <= 0.62 and visto > 0.7


def sin_respaldo(t, objs, X):
    """(29 dic) la pieza baja de un sofá modular (la chaise con su manta roja) salía con respaldo y brazos, y el sofá de al lado, medido con ella dentro, rojo y medio metro más largo. En 39 asientos, los dos que no tienen respaldo no pasan de 52 cm por ningún borde; el siguiente llega a 61.
    → cuántos"""
    n = 0
    for o in objs:
        if o["tipo"] not in ("sofa", "sillon") or len(o.get("partes") or []) > 1 or o["caja"]["z1"] > 0.62 or min(o["caja"]["sx"], o["caja"]["sy"]) < 0.6: continue
        B, altas, visto = bordes(X, o["caja"])
        if any(e is None for e in B) or max(B) > 0.56 or altas > 0.05 or visto < 0.7: continue
        o["sin_respaldo"] = True; o["macizo"] = True; n += 1; t.log(f"{o.get('nombre')}: sin respaldo ni brazos (por los bordes llega a {', '.join(f'{e:.2f}' for e in B)} m)")
        for q in objs:                                                        # el sofá que se midió con ella dentro
            if q is o or q["tipo"] not in ("sofa", "sillon") or len(q.get("partes") or []) > 1: continue
            b, c = q["caja"], o["caja"]; k, s = math.cos(b["yaw"]), math.sin(b["yaw"]); L, F = b["sx"], b["sy"]; kc, sc = math.cos(c["yaw"]), math.sin(c["yaw"])
            E = np.array([[c["cx"] + x * c["sx"] / 2 * kc - y * c["sy"] / 2 * sc - b["cx"], c["cy"] + x * c["sx"] / 2 * sc + y * c["sy"] / 2 * kc - b["cy"]] for x in (-1, 1) for y in (-1, 1)]); u, v = E @ [k, s], E @ [-s, k]
            if L < F: u, v, L, F = v, -u, F, L
            lo, hi = max(-L / 2, u.min()), min(L / 2, u.max()); an = min(F / 2, v.max()) - max(-F / 2, v.min())
            if hi - lo < 0.2 or an < 0.55 * F or hi - lo > 0.62 * L or min(lo + L / 2, L / 2 - hi) > 0.25: continue
            a0, a1 = (-L / 2, lo) if L / 2 - hi < lo + L / 2 else (hi, L / 2); m = (a0 + a1) / 2; largo = "sx" if b["sx"] >= b["sy"] else "sy"; e = (k, s) if largo == "sx" else (-s, k)
            q["caja"] = b = dict(b, cx=float(b["cx"] + e[0] * m), cy=float(b["cy"] + e[1] * m)); b[largo] = float(a1 - a0); t.log(f"{q.get('nombre')}: medido con {o.get('nombre')} dentro: {L:.2f} → {a1 - a0:.2f} m"); q["_recortado"] = True
    return n


def salientes_pronto(t, objs, X):
    """(1 ene) el saliente del sofá en L, unido nada más empezar: si se espera, antes lo apartan 20 cm porque «atraviesa» el sofá, y ya no encaja → los objetos"""
    import copy
    S = sorted([o for o in objs if o["tipo"] in ("sofa", "sillon")], key=lambda o: -max(o["caja"]["sx"], o["caja"]["sy"])); fuera = []
    for o in S:
        if len(o.get("partes") or []) > 1 or any(o is z for z in fuera): continue
        for q in S:
            if q is o or any(q is z for z in fuera): continue
            o_, q_ = copy.deepcopy(o), copy.deepcopy(q); orientar(o_, dentro_de(X, o_["caja"])); orientar(q_, dentro_de(X, q_["caja"]))
            if not baja_por_los_bordes(q_, X): continue
            r = con_chaise(o_, dict(q_, caja=dict(q_["caja"], z1=0.58)))
            if r is None: continue
            o.update(caja=r[0], partes=r[1], tipo="sofa", respaldo=o_.get("respaldo", 1)); fuera.append(q); t.log(f"{o.get('nombre')}: en L, con {q.get('nombre')} de saliente: {o['caja']['sx']:.2f} × {o['caja']['sy']:.2f} m"); break
    return [o for o in objs if not any(o is z for z in fuera)]


def preparar(t, objs, X, IX, cams=None):
    """los sofás, con su lado largo y su respaldo donde toca, y la chaise longue (que el detector da como otro sillón) unida al sofá"""
    S = [o for o in objs if o["tipo"] in ("sofa", "sillon")]; P = lambda o: dentro_de(X, o["caja"])      # (24 dic) toda la nube de su sitio: los puntos apuntados al mueble no estaban si lo había añadido el revisor
    for o in S:
        if orientar(o, P(o)): t.log(f"{o.get('nombre')}: girado: {o['caja']['sx']:.2f} de largo × {o['caja']['sy']:.2f} de fondo")
        if cams is not None and CFG.get("sofa_por_fotos", True):
            try: segun_fotos(t, o, P(o)) if o.get("rumbos") else por_fotos(t, o, cams, X)
            except Exception as e_: t.log(f"hacia dónde mira el sofá: {e_}")
    for o in sorted(S, key=lambda o: -max(o["caja"]["sx"], o["caja"]["sy"])):
        if len(o.get("partes") or []) < 2 or not any(o is z for z in objs): continue
        for q in S:                                                           # (24 dic) lo que ya es parte del sofá en L no es otro sofá
            if q is o or not any(q is z for z in objs): continue
            Q = P(q); f = en_partes(o, Q).mean() if len(Q) > 100 else 0
            if f > 0.6: objs[:] = [z for z in objs if z is not q]; t.log(f"{q.get('nombre')}: es la chaise longue de {o.get('nombre')} ({f:.0%} de sus puntos): fuera")
    for o in sorted(S, key=lambda o: -max(o["caja"]["sx"], o["caja"]["sy"])):
        if len(o.get("partes") or []) > 1 or not any(o is q for q in objs): continue
        for q in S:
            if q is o or not any(q is z for z in objs): continue
            r = con_chaise(o, q)
            if r is None and CFG.get("chaise_por_bordes", True) and baja_por_los_bordes(q, X): r = con_chaise(o, dict(q, caja=dict(q["caja"], z1=0.58)))
            if r is None: continue
            o["caja"], o["partes"] = r; o["tipo"] = "sofa"; objs[:] = [z for z in objs if z is not q]; t.log(f"{o.get('nombre')}: con chaise longue ({q.get('nombre')}): {o['caja']['sx']:.2f} × {o['caja']['sy']:.2f} m"); break
    if CFG.get("sin_respaldo", True) and sin_respaldo(t, objs, X):
        C = np.load(t.ruta("nube.npz"))["rgb"]
        for o in [o for o in objs if o.pop("_recortado", False)]:             # su color, sin la manta de la otra pieza
            b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; k = (np.abs(d @ [c, s]) < b["sx"] / 2 - 0.04) & (np.abs(d @ [-s, c]) < b["sy"] / 2) & (X[:, 2] > 0.12) & (X[:, 2] < b["z1"])
            if k.sum() < 300 or len(C) != len(X): continue
            q = C[k].astype(float); q = q[np.random.default_rng(0).choice(len(q), min(8000, len(q)), replace=False)]; from scipy.cluster.vq import kmeans2
            ce, la = kmeans2(q, 5, seed=1, minit="++"); cu = np.bincount(la, minlength=5); l = ce.mean(1); i = max((i for i in range(5) if cu[i] > 0.12 * len(q)), key=lambda i: cu[i] * (0.4 + l[i] / 255), default=int(cu.argmax())); z = [int(v) for v in ce[i]]
            t.log(f"{o.get('nombre')}: su color, sin la otra pieza: {o.get('color')} → {z}"); o["color"] = z; o["colores"] = [list(z)] + [c_ for c_ in (o.get("colores") or [])[1:] if max(c_) - min(c_) < 60]


def cuerpo(o):
    """el sofá sin la chaise: su caja, para mirar de frente el respaldo y los cojines"""
    if len(o.get("partes") or []) != 2: return o
    b, (p, c) = o["caja"], o["partes"]; xa, xb = min(p[0], c[0]), max(p[1], c[1]); m, h = (xa + xb) / 2, (p[2] + p[3]) / 2; k, s = math.cos(b["yaw"]), math.sin(b["yaw"]); return dict(o, partes=None, caja=dict(b, cx=float(b["cx"] + k * m - s * h), cy=float(b["cy"] + s * m + k * h), sx=float(xb - xa), sy=float(p[3] - p[2])))
