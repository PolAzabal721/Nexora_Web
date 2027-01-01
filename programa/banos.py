"""(25 dic) Cómo es el baño. En una de cada cinco casas se ve uno y siempre se dibujaba el mismo: inodoro con cisterna, lavabo con pedestal y bañera pelada; la mampara, la cortina, el grifo o la ducha no salían, y el plato de ducha con sus cristales, tampoco.
Aquí se mira en las fotos de qué clase es cada pieza, por qué lado tiene la pared, dónde está el grifo, de qué es el faldón, y se busca la ducha de cristales, que el detector de muebles no conoce. Los modelos, en modelos_banos.py."""
import math, os
import numpy as np
from PIL import Image
import geometria as g
import verificador as ve
from cojines import desgirar
from comun import CFG

INODORO = {"cisterna": ["a toilet with a ceramic cistern tank behind it"], "oculta": ["a toilet without a cistern, fixed against the wall", "a wall-hung toilet with a hidden cistern"]}
COLGADO = {"si": ["a wall-hung toilet floating above the floor"], "no": ["a toilet standing on the floor"]}
LAVABO = [{"pedestal": ["a bathroom basin on a tall ceramic pedestal"], "colgado": ["a wall-hung bathroom basin with nothing under it"], "mueble": ["a bathroom basin on a vanity cabinet"]},      # ninguna pregunta sola los separa: entre las cuatro, sí (11 baños)
          {"pedestal": ["a pedestal sink", "a washbasin with a ceramic column under it"], "colgado": ["a wall-mounted sink with a visible chrome drain pipe under it"], "mueble": ["a sink built into a bathroom vanity cabinet with doors or drawers"]},
          {"pedestal": ["a pedestal sink"], "colgado": ["a wall-mounted sink"], "mueble": ["a vanity cabinet with a sink"]},
          {"pedestal": ["a sink standing on a white ceramic column"], "colgado": ["a floating sink fixed to the wall, with empty space below"], "mueble": ["a bathroom cabinet with a sink on top"]}]
CUENCO = {"si": ["a bowl shaped basin standing on top of a counter"], "no": ["a flat basin built into a vanity unit", "a rectangular ceramic basin on a cabinet"]}
BANERA = {"empotrada": ["a built-in bathtub with a flat side panel"], "exenta": ["a freestanding oval bathtub"], "ducha": ["a shower tray with a glass enclosure"]}
TAPA = {"mampara": ["a bathtub with a glass shower screen"], "cortina": ["a bathtub with a shower curtain"], "sola": ["a bathtub without any screen or curtain", "a tiled wall above a bathtub"]}
FALDON = {"liso": ["a plain white bath side panel"], "azulejo": ["a bath side panel covered with tiles"], "madera": ["a wooden bath side panel"]}
BARRA = {"si": ["a shower head on a rail above a bathtub", "a hand shower with a hose on a tiled wall"], "no": ["a bathtub with bottles on its edge", "a shower curtain", "a plain tiled wall", "a bathtub tap"]}
DUCHA = {"ducha": ["a glass shower enclosure", "a shower cubicle with glass doors", "a walk-in shower with a glass screen"], "otra": ["a bathtub with a glass screen", "a bathtub"], "no": ["a window", "a mirror on a wall", "a glass door to another room", "a tiled wall", "a radiator", "a cabinet"]}
TAPA_WC = [{"abierta": ["a toilet with the lid up, showing the bowl", "an open toilet"], "cerrada": ["a toilet with the lid down", "a closed toilet seat"]}, {"abierta": ["an open toilet with the lid raised", "looking into a toilet bowl"], "cerrada": ["a toilet with its white lid closed"]}]      # (25 dic) uno de cada cinco la tiene levantada
FORMA_WC = {"cuadrada": ["a square toilet seat", "a toilet with a rectangular lid"], "redonda": ["a round toilet seat", "an oval toilet lid"]}
FORMA_LAVABO = {"recto": ["a rectangular ceramic washbasin covering the whole top of a small cabinet", "a slim white rectangular basin on a bathroom cabinet"], "redondo": ["a white ceramic basin with a curved rounded front on a bathroom cabinet", "a semi-recessed round basin sticking out of a bathroom cabinet"], "cuenco": ["a bowl shaped basin standing on top of a counter", "a countertop vessel sink"], "encimera": ["a basin inset in a wooden or stone countertop", "a countertop with a drop-in sink"]}
EJE = {"y0": (1.0, 0.0), "y1": (-1.0, 0.0), "x0": (0.0, -1.0), "x1": (0.0, 1.0)}      # hacia dónde cae el eje x del modelo (de frente, a la derecha), en los ejes de la caja, según a qué lado mire
SALE = {"y0": (0.0, -1.0), "y1": (0.0, 1.0), "x0": (-1.0, 0.0), "x1": (1.0, 0.0)}


def marco(o, fr=None):
    """→ (centro, eje x del modelo, eje y del modelo (hacia la pared), medio ancho, medio fondo) en metros de la casa"""
    b = o["caja"]; fr = fr or o.get("frente", "y0"); c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); R = np.array([[c, -s], [s, c]]); ex = R @ np.array(EJE[fr]); ey = -(R @ np.array(SALE[fr])); W, F = (b["sy"] / 2, b["sx"] / 2) if fr in ("x0", "x1") else (b["sx"] / 2, b["sy"] / 2)
    return np.array([b["cx"], b["cy"]]), ex, ey, W, F


def a_la_pared(o, paredes, lejos=9.0):
    """→ {lado de la caja: a cuántos metros tiene una pared delante}"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); R = np.array([[c, -s], [s, c]]); D = {}
    for l, v in SALE.items():
        n = R @ np.array(v); h = b["sx"] / 2 if l[0] == "x" else b["sy"] / 2; p = np.array([b["cx"], b["cy"]]) + n * h; D[l] = lejos
        for w in paredes:
            a = np.array(w["a"], float); e = np.array(w["b"], float) - a; L = float(np.hypot(*e))
            if L < 0.2: continue
            e = e / L; m = np.array([e[1], -e[0]])
            if n @ m > -0.8: continue                                         # esa pared mira hacia este lado
            d, u = float((p - a) @ m), float((p - a) @ e)
            if -0.25 < d < lejos and -0.05 < u < L + 0.05: D[l] = min(D[l], max(0.0, d))
    return D


def frente_de(o, paredes, largo=True):
    """por qué lado se mira: el largo (si es una bañera) que no tiene la pared detrás"""
    b = o["caja"]; D = a_la_pared(o, paredes); L = ("y0", "y1") if b["sx"] >= b["sy"] else ("x0", "x1"); L = L if largo else tuple(D); at = {"y0": "y1", "y1": "y0", "x0": "x1", "x1": "x0"}
    return max(L, key=lambda l: (min(D[l], 1.5) - min(D[at[l]], 1.5), l == o.get("frente"))), D


def _notas(F, Q):
    import plantas
    return plantas._notas(ve._siglip(), F, Q) if F else None


CISTERNA = {"cisterna": ["a toilet with a ceramic cistern tank behind it", "a close coupled toilet with a water tank and a flush button on top"], "oculta": ["a wall-hung toilet with a flush plate on the wall", "a toilet against a flat wall with no water tank"], "otro": ["a washbasin", "a floor", "a door"]}


def cisterna_vista(o, cams, X):
    """(31 dic) ¿se le ve la cisterna?, con lo de alrededor en la foto (ceñida, el tapón de tela o el recorte la cortaban) → de 0 a 1, o None. Las que la llevan, 0,56 a 0,78; las empotradas, 0,19 como mucho"""
    import plantas, verificador
    F = [f[1].convert("RGB") for f in verificador.recortes(cams, dict(o, caja=dict(o["caja"], z1=1.0)), X, n=6)]
    if not F: return None
    N = [plantas._notas(verificador._siglip(), [f], CISTERNA) for f in F]; w = [1 - n["otro"] for n in N]
    return float(np.average([n["cisterna"] / (n["cisterna"] + n["oculta"] + 1e-6) for n in N], weights=w)) if max(w) > 0.3 else None


def quien_manda(p, oculta):
    """p: la de alrededor; oculta: la de siempre → la nota de «oculta» con la que se sigue"""
    return oculta if p is None or 0.28 < p < 0.45 else 0.05 if p >= 0.45 else 0.95


def _fotos(cams, b, margen=0.10, n=5):
    """las que enseñan un buen trozo de la caja sin nada delante: en un baño pequeño no sale nada entero"""
    import comprobar
    return comprobar.fotos(cams, b, margen, n, estricto="trozos")


def delante(o, fr, z0, z1, sale=0.0):
    """el plano de delante de la pieza, como una caja fina"""
    c0, ex, ey, W, F = marco(o, fr); p = c0 - ey * (F + sale); return dict(cx=float(p[0]), cy=float(p[1]), sx=2 * W, sy=0.05, yaw=float(math.atan2(ex[1], ex[0])), z0=z0, z1=z1)


def clase_lavabo(F, puntos=None):
    """→ (clase, ¿medio pedestal?, detalle). puntos: cuántos hay debajo, a un palmo de la pared, donde estaría la columna"""
    if not F: return None, False, ""
    N = [_notas(F, q) for q in LAVABO]; mu = 0.5 * N[2]["mueble"] + 0.25 * (N[0]["mueble"] + N[3]["mueble"]); pe, co = N[1]["pedestal"] + N[2]["pedestal"], N[0]["colgado"] + N[3]["colgado"]; d = pe - co + (0 if puntos is None else 0.25 if puntos > 60 else -0.25 if puntos < 12 else 0.0)
    return ("mueble" if mu > 0.55 else "pedestal" if d > -0.08 else "colgado"), bool(N[1]["pedestal"] > 0.42), f"mueble {mu:.2f}, pedestal {pe / 2:.2f}, colgado {co / 2:.2f}" + ("" if puntos is None else f", {puntos} puntos debajo")


def _al_plano(c, px, z, k): d = np.linalg.inv(np.asarray(c.R)) @ (lambda q: np.array([(q[0] - c.cx) / c.fx, (q[1] - c.cy) / c.fy, 1.0]))(desgirar(px, c.w, c.h, k)); t = (z - c.C[2]) / d[2] if abs(d[2]) > 1e-6 else -1; return c.C + d * t if t > 0.1 else None


def al_blanco(c, ref):
    """el color de algo con la luz que le da a la loza de al lado, que es blanca: un faldón blanco en penumbra salía gris"""
    r = np.maximum(np.asarray(ref, float), 30); k = np.clip(238.0 / r, 0.95, 1.9); return [int(v) for v in np.clip(np.asarray(c, float) * k, 0, 244)]


def grifo(cams, o, fr, zt, detectar):
    """dónde está el grifo de la bañera → (−1, 0, 1 o None si no se ve, cuántas veces). Cada grifo señalado se lleva al plano del borde"""
    import comprobar
    c0, ex, ey, W, F = marco(o, fr); X = []
    for _, i, _q in comprobar.a_trozos(cams, dict(o["caja"], z0=max(0.2, zt - 0.2), z1=zt + 0.75), 6):
        c = cams[i]; k = ve.giro(c); im = np.ascontiguousarray(np.rot90(np.asarray(Image.open(os.path.join(getattr(c, "dir_crudas", None) or c.dir_fotos, c.nombre)).convert("RGB")), k)); h, w = im.shape[:2]
        for et, s, u0, u1, v0, v1 in detectar(Image.fromarray(im), ("bathtub faucet. shower head.",)):
            if "faucet" not in et or s < 0.30: continue
            p = _al_plano(c, ((u0 + u1) / 2 * w, (1 - (v0 + 0.25 * (v1 - v0))) * h), zt + 0.06, k)
            if p is None: continue
            d = p[:2] - c0; x, y = float(d @ ex) / W, float(d @ ey) / F
            if abs(x) < 1.35 and abs(y) < 1.6: X.append(x)
    return (None if not X else 0 if abs(np.median(X)) < 0.45 else 1 if np.median(X) > 0 else -1), len(X)


def faldon(cams, o, fr, zt, esc):
    """el frente de la bañera, mirado de frente → dict(faldon=color) o dict(faldon_img, faldon_m) si es del azulejo de la pared, o {}"""
    c0, ex, ey, W, F = marco(o, fr); a = c0 - ex * (W - 0.05) - ey * (F - 0.01); al = zt - 0.10
    if al < 0.15: return {}
    im, _ = g.textura_nitida(cams, np.array([*a, 0.04]), np.array([*ex, 0.0]), np.array([0, 0, 1.0]), 2 * W - 0.10, al, normal=np.array([*(-ey), 0.0]), px_m=200); m = g.ULTIMA_MASCARA.copy()
    if m.mean() < 0.2: return {}
    n = _notas([Image.fromarray(im)], FALDON); c = [int(v) for v in np.median(im[m], 0)]
    if n and n["azulejo"] > 0.55:
        q = next((w.get("pieza") or w["alicatado"] for w in sorted(esc["paredes"], key=lambda w: -float(np.hypot(w["b"][0] - w["a"][0], w["b"][1] - w["a"][1]))) if w.get("pieza") or w.get("alicatado")), None)
        if q: return dict(faldon_img=q["img"], faldon_m=[q["ancho"], q["alto"]])
    c = al_blanco(c, o.get("color") or [236] * 3); return {} if min(c) > 185 and max(c) - min(c) < 34 or n and n["liso"] > 0.75 and max(c) - min(c) < 30 else dict(faldon=c)


def cortina(t, cams, o, fr, zt):
    """la tela de la cortina de la ducha → dict(cortina_color, cortina_img, cortina_m)"""
    import cortinas
    c0, ex, ey, W, F = marco(o, fr); a = c0 - ex * W - ey * (F + 0.03); im, _ = g.textura_nitida(cams, np.array([*a, zt - 0.10]), np.array([*ex, 0.0]), np.array([0, 0, 1.0]), 2 * W, 1.90 - zt + 0.10, normal=np.array([*(-ey), 0.0]), px_m=220); m = g.ULTIMA_MASCARA.copy()
    if m.mean() < 0.15: return {}
    r = cortinas.mirar(im, m, 220)
    ref = o.get("color") or [236] * 3
    if not r: return dict(cortina_color=al_blanco(np.median(im[m], 0), ref))
    d = dict(cortina_color=al_blanco(r["color"], ref))
    if r["clase"] in ("rayas", "estampada") and r.get("foto") is not None: f = f"cortina_ducha{o['id']}.png"; Image.fromarray(np.clip(np.asarray(r["foto"]).astype(float) * (np.asarray(d["cortina_color"], float) / np.maximum(1, np.asarray(r["color"], float))), 0, 250).astype(np.uint8)).save(t.ruta("texturas", f)); d.update(cortina_img=f, cortina_m=[float(v) for v in r["trozo"][2:4]])
    return d


def esquinas_libres(paredes):
    """los rincones de la habitación (dos paredes seguidas a escuadra, hacia dentro) → [(vértice, hacia un lado, hacia el otro, cuánto mide cada pared)]"""
    out = []
    for w, q in zip(paredes, paredes[1:] + paredes[:1]):
        a, b, c = np.array(w["a"], float), np.array(w["b"], float), np.array(q["b"], float)
        if np.hypot(*(b - np.array(q["a"], float))) > 0.05: continue
        e, f = a - b, c - b; L, M = float(np.hypot(*e)), float(np.hypot(*f))
        if min(L, M) < 0.6: continue
        e, f = e / L, f / M; n = np.array([-e[1], e[0]])                      # (la pared va de a a b con la habitación a su derecha: e apunta hacia atrás)
        if abs(e @ f) < 0.17 and f @ n > 0.9: out.append((b, e, f, L, M))
    return out


def candidatas_ducha(esc):
    """cajas donde cabría un plato de ducha: en cada rincón, de las medidas que se venden, sin pisar lo que ya hay → [dict(caja, lados abiertos, frente)]"""
    O = [o for o in esc["objetos"] if o["tipo"] in ("inodoro", "lavabo", "banera", "armario", "mueble_bajo", "estanteria", "electrodomestico", "cama", "sofa", "mesa", "silla", "escalera")]; out = []
    def pisa(c, ex, ey, sx, sy):
        P = np.array([[u, v] for u in np.linspace(-0.45, 0.45, 5) for v in np.linspace(-0.45, 0.45, 5)]); P = c + P[:, :1] * sx * ex + P[:, 1:] * sy * ey; n = np.zeros(len(P), bool)
        for o in O: b = o["caja"]; q = P - [b["cx"], b["cy"]]; co, si = math.cos(b["yaw"]), math.sin(b["yaw"]); n |= (np.abs(q[:, 0] * co + q[:, 1] * si) < b["sx"] / 2) & (np.abs(-q[:, 0] * si + q[:, 1] * co) < b["sy"] / 2)
        return n.mean()
    for v, e, f, L, M in esquinas_libres(esc["paredes"]):
        for x in (0.76, 0.9, 1.0, 1.2, 1.4, 1.7):
            for y in (0.76, 0.9, 1.0, 1.2, 1.4, 1.7):
                if min(x, y) > 1.0 or x > L + 0.12 or y > M + 0.12: continue
                x_, y_ = (min(L, x) if L - x < 0.25 else x), (min(M, y) if M - y < 0.25 else y); c = v + e * x_ / 2 + f * y_ / 2
                if pisa(c, e, f, x_, y_) > 0.12: continue
                out.append(dict(c=c, e=e, f=f, x=x_, y=y_, cierra=(L - x_ < 0.08, M - y_ < 0.08)))
    if CFG.get("ducha_en_la_pared", True):                                    # (31 dic) no siempre va en un rincón: una de 1,40 entre la escalera y una silla se ponía en la esquina, con la silla dentro
        for w in esc["paredes"]:
            a = np.asarray(w["a"], float); e = np.asarray(w["b"], float) - a; L = float(np.hypot(*e)); e = e / max(L, 1e-6); f = np.array([e[1], -e[0]])
            for x in (0.9, 1.0, 1.2, 1.4, 1.6):
                for y in (0.76, 0.9):
                    for u in np.arange(0.30, L - x - 0.25, 0.12):
                        c = a + e * (u + x / 2) + f * y / 2
                        if pisa(c, e, f, x, y) > 0.04: continue
                        out.append(dict(c=c, e=e, f=f, x=x, y=y, cierra=(False, False), pared=True))
    return out


def buscar_ducha(t, esc, cams, detectar):
    """la ducha de cristales: el detector la señala en las fotos y se elige el rincón y la medida que mejor cae sobre esos recuadros (el cristal no se puede medir: el láser lo atraviesa) → el objeto, o None"""
    S = [o for o in esc["objetos"] if o["tipo"] in ("inodoro", "lavabo", "banera") and not o.get("encastrado") and o.get("estilo") != "fregadero"]
    if not S: return None
    K = candidatas_ducha(esc)
    if not K: return None
    ce = np.array([[o["caja"]["cx"], o["caja"]["cy"]] for o in S]); I = [i for i, c in enumerate(cams) if np.hypot(*(ce - c.C[:2]).T).min() < 2.6]; I = I[:: max(1, len(I) // 16)][:18]; V = []
    for i in I:
        c = cams[i]; k = ve.giro(c); im = np.ascontiguousarray(np.rot90(np.asarray(Image.open(os.path.join(getattr(c, "dir_crudas", None) or c.dir_fotos, c.nombre)).convert("RGB")), k)); h, w = im.shape[:2]; D = [d for d in detectar(Image.fromarray(im), ("glass shower enclosure. shower cubicle.",)) if d[1] > 0.33 and (d[3] - d[2]) * (d[5] - d[4]) > 0.05]
        if not D: continue
        d = max(D, key=lambda d: d[1]); q = (d[2] * w, (1 - d[5]) * h, d[3] * w, (1 - d[4]) * h); z = im[int(q[1]):int(q[3]) + 1, int(q[0]):int(q[2]) + 1]; n = _notas([Image.fromarray(np.ascontiguousarray(z))], DUCHA)
        if n["ducha"] > 0.45: V.append((i, k, q, (w, h), d[1], n["ducha"]))
    if len(V) < 2: t.log(f"ducha de cristales: vista en {len(V)} de {len(I)} fotos, no se pone"); return None
    best = None
    for z in K:
        P = np.array([[*(z["c"] + z["e"] * z["x"] * a + z["f"] * z["y"] * b), h_] for a in (-.5, .5) for b in (-.5, .5) for h_ in (0.0, 1.95)]); N = []
        for i, k, q, (w, h), s, _ in V:
            c = cams[i]; u, v, zz = c.proyectar(P); m = zz > 0.15
            if m.sum() < 4: N.append(0.0); continue
            r = ve.girar_caja((u[m].min(), v[m].min(), u[m].max(), v[m].max()), c.w, c.h, k); r = (max(0, r[0]), max(0, r[1]), min(w, r[2]), min(h, r[3])); a = max(0, min(q[2], r[2]) - max(q[0], r[0])) * max(0, min(q[3], r[3]) - max(q[1], r[1])); N.append(a / max(1.0, (q[2] - q[0]) * (q[3] - q[1]) + max(0, r[2] - r[0]) * max(0, r[3] - r[1]) - a))
        n = float(np.average(N, weights=[x[4] for x in V])) - 0.01 * (z["x"] * z["y"])      # a igualdad, la más pequeña
        if z.get("pared"): n -= 0.06                                          # a igualdad, en un rincón
        if best is None or n > best[0]: best = (n, z)
    n, z = best
    if n < float(CFG.get("ducha_minimo", 0.42)): t.log(f"ducha de cristales: vista en {len(V)} fotos, pero no cae bien en ningún rincón ({n:.2f})"); return None
    yaw = math.atan2(z["e"][1], z["e"][0]); eje_y = np.array([-math.sin(yaw), math.cos(yaw)]); sg = 1 if z["f"] @ eje_y > 0 else -1; ab = [] if z["cierra"][0] else ["x1"]; ab += [] if z["cierra"][1] else ["y1" if sg > 0 else "y0"]; ab += ["x0"] if z.get("pared") else []      # lados abiertos, en los ejes de su caja (el vértice está en −x y en −sg·y)
    if not ab: ab = ["x1"]
    fr = max(ab, key=lambda l: z["y"] if l[0] == "x" else z["x"]); o = dict(id=max([q["id"] for q in esc["objetos"]] + [-1]) + 1, tipo="banera", nombre="ducha", estilo="ducha", confianza=round(float(np.mean([x[4] for x in V])), 2), detecciones=len(V), puntos=0, desde_fotos=True, color=[236, 236, 234], frente=fr, texturas={}, caja=dict(cx=float(z["c"][0]), cy=float(z["c"][1]), sx=float(z["x"]), sy=float(z["y"]), yaw=float(yaw), z0=0.0, z1=0.075))
    _, ex, _, _, _ = marco(o); R = lambda l: np.array([math.cos(yaw) * SALE[l][0] - math.sin(yaw) * SALE[l][1], math.sin(yaw) * SALE[l][0] + math.cos(yaw) * SALE[l][1]]); o["lados"] = [int(round(float(R(l) @ ex))) for l in ab if l != fr]
    t.log(f"ducha de cristales de {z['x']:.2f} × {z['y']:.2f} m {'contra la pared' if z.get('pared') else 'en un rincón'}: {len(V)} fotos, cae al {100 * n:.0f} %, abierta por {len(ab)} lado(s)"); return o


def _bajo(X, o, fr, x=0.13, y=(0.07, 0.32), z=(0.10, 0.50)):
    """cuántos puntos de la nube hay delante de la pared de detrás de la pieza, en esa franja de ancho, de lo que sale y de alto"""
    if X is None: return None
    c0, ex, ey, W, F = marco(o, fr); q = X[:, :2] - c0; u, v = q @ ex, F - q @ ey; return int(((np.abs(u) < x) & (v > y[0]) & (v < y[1]) & (X[:, 2] > z[0]) & (X[:, 2] < z[1])).sum())


def mueble_debajo(o, objs):
    """el mueble bajo que comparte sitio con el lavabo, si lo hay"""
    b = o["caja"]; M = []
    for q in objs:
        k = q["caja"]
        if q["tipo"] not in ("mueble_bajo", "mesita", "armario") or k["z1"] > b["z1"] + 0.15 or k["z1"] < 0.45 or max(k["sx"], k["sy"]) > 1.3: continue
        c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); u, v = np.meshgrid(np.linspace(-.45, .45, 10) * b["sx"], np.linspace(-.45, .45, 10) * b["sy"]); x, y = b["cx"] + u * c - v * s - k["cx"], b["cy"] + u * s + v * c - k["cy"]; c, s = math.cos(k["yaw"]), math.sin(k["yaw"]); f = float(np.mean((np.abs(x * c + y * s) < k["sx"] / 2) & (np.abs(-x * s + y * c) < k["sy"] / 2)))
        if f > 0.5: M.append((f, q))
    return max(M, key=lambda p: p[0])[1] if M else None


def sobre_su_mueble(t, esc, o, X):
    """(25 dic) la loza tapa el mueble entero: tan ancha como él y un dedo más, pegada a la pared y con el borde a su altura; el mueble acaba justo debajo"""
    m = next((q for q in esc["objetos"] if q["id"] == o.get("mueble")), None)
    if m is None: return
    fr = m.get("frente", o.get("frente", "y0")); c0, ex, ey, W, F = marco(m, fr); b = o["caja"]
    if W > (0.53 if o.get("forma_lavabo") == "recto" and CFG.get("loza_de_un_metro", True) else 0.46): return      # un mueble de más de un metro (de noventa, si no es de frente recto): la loza no lo tapa
    z = borde_de(X, dict(m["caja"], sx=m["caja"]["sx"] + 0.06, sy=m["caja"]["sy"] + 0.06), max(0.70, m["caja"]["z1"] - 0.03), 0.99); zt = float(np.clip(z if z is not None else max(m["caja"]["z1"] + 0.04, min(b["z1"], 0.88)), 0.74, 0.98)); re = o["forma_lavabo"] == "recto"
    w, f = W + 0.012, max(F + 0.008, 0.0 if re else min(0.23, F + 0.06)); c = c0 + ey * (F - f); o["caja"] = dict(cx=float(c[0]), cy=float(c[1]), sx=2 * w, sy=2 * f, yaw=float(math.atan2(ex[1], ex[0])), z0=zt - 0.15, z1=zt); o["frente"] = "y0"; al = 0.045 if re else 0.105; o["alto_loza"] = al
    m["sin_tapa"] = True                                                      # (25 dic) la tapa del mueble asomaba, de madera, dentro del seno
    if m["caja"]["z0"] > 0.45 and zt - m["caja"]["z0"] < 0.42: t.log(f"  del mueble del lavabo solo se midió lo de arriba ({m['caja']['z0']:.2f}-{m['caja']['z1']:.2f} m): llega al suelo"); m["caja"]["z0"] = 0.0      # (26 dic) era una tabla metida dentro del seno
    m["caja"]["z1"] = float(min(m["caja"]["z1"], zt - al + 0.012)) if m["caja"]["z1"] > zt - al else float(zt - al + 0.004); t.log(f"  la loza tapa el mueble: {2 * w:.2f} × {2 * f:.2f} m, con el borde a {zt:.2f} m" + ("" if z is not None else " (supuesto)"))


def hondo_taza(X, o, fr):
    """(25 dic) cuánto baja el centro de la taza por debajo de su borde: con la tapa cerrada, nada; abierta, un palmo → metros, o None si casi no hay puntos"""
    if X is None: return None
    c0, ex, ey, W, F = marco(o, fr); q = X[:, :2] - c0; u, v, z = q @ ex, q @ ey + F, X[:, 2]; ce = (np.abs(u) < 0.09) & (v > 0.12) & (v < 0.32) & (z > 0.05) & (z < 0.62); bo = (np.abs(u) < 0.17) & (v > 0.02) & (v < 0.40) & (z > 0.25) & (z < 0.60)
    return float(np.percentile(z[bo], 85) - np.median(z[ce])) if ce.sum() >= 40 and bo.sum() >= 60 else None


def tapa_abierta(a, b, h):
    """a, b: lo que dicen las dos preguntas a las fotos; h: hondo_taza. En 31 inodoros mirados a mano, las fotos solas aciertan 25; con lo que baja la nube, 29"""
    if h is not None and h > 0.13: return b > 0.5
    return b > 0.80 and a > 0.5 and (h is None or h > 0.04)


def borde_de(X, b, z0=0.70, z1=1.0):
    """a qué altura está el borde de la loza: donde más puntos hay en llano sobre su planta → metros o None"""
    if X is None: return None
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; m = (np.abs(d @ [c, s]) < b["sx"] / 2) & (np.abs(d @ [-s, c]) < b["sy"] / 2) & (X[:, 2] > z0) & (X[:, 2] < z1)
    if m.sum() < 80: return None
    h, e = np.histogram(X[m, 2], bins=np.arange(z0, z1 + 0.005, 0.01)); h = np.convolve(h, [1, 1, 1], "same"); i = int(h.argmax()); return float(e[i] + 0.005) if h[i] > 0.12 * m.sum() else None


def poner(t, esc, cams, detectar, X=None):
    """completa las piezas de baño de esc["objetos"] y añade la ducha si la hay. X: los puntos de la nube"""
    L = [o for o in esc["objetos"] if o["tipo"] in ("inodoro", "lavabo", "banera") and not o.get("encastrado") and o.get("estilo") != "fregadero"]; cerca = lambda o, q: math.hypot(o["caja"]["cx"] - q["caja"]["cx"], o["caja"]["cy"] - q["caja"]["cy"])
    L = [o for o in L if o["tipo"] != "lavabo" or any(q["tipo"] in ("inodoro", "banera") and cerca(o, q) < 3.0 for q in L) or not esc.get("encimeras") and not any(q["tipo"] == "electrodomestico" and cerca(o, q) < 2.5 for q in esc["objetos"])]      # el fregadero de la cocina no es un lavabo
    if not L: return
    for o in L:
        b = o["caja"]
        if o["tipo"] == "inodoro":
            al_ = (o.get("frente") or "y0")[0]; lar = "x" if b["sx"] > 1.25 * b["sy"] else "y" if b["sy"] > 1.25 * b["sx"] else al_
            if lar != al_ and CFG.get("inodoro_a_lo_largo", True): D_ = a_la_pared(o, esc["paredes"]); o["frente"] = max((lar + "0", lar + "1"), key=lambda l: D_[l]); t.log(f"inodoro: se mira por la punta, no por el costado: {o['frente']}")      # (1 ene)
            n = _notas(_fotos(cams, dict(b, z1=0.9)), INODORO); k = _bajo(X, o, o.get("frente", "y0"), 0.20, (0.06, 0.26), (0.55, 0.85))      # la cisterna, si se ve, tiene puntos
            p_ = cisterna_vista(o, cams, X) if n and CFG.get("cisterna_alrededor", True) else None
            if p_ is not None: n["oculta"] = quien_manda(p_, n["oculta"]); t.log(f"  con lo de alrededor, cisterna a la vista: {p_:.2f}")
            if n and CFG.get("cajon_de_obra", True):
                try:
                    import cajon_obra
                    cajon_obra.mirar(t, o, esc["paredes"], X, cams, n["oculta"])
                except Exception as e_: t.log(f"detrás del inodoro: {type(e_).__name__} {e_}")
            if p_ is not None and p_ >= 0.45 and o.get("estilo") == "oculta": o.pop("estilo")
            if n and (p_ is not None and p_ <= 0.28 or o.get("estilo") == "oculta" or n["oculta"] > float(CFG.get("cisterna_oculta", 0.68)) and (k is None or k < 150) or n["oculta"] > 0.55 and k is not None and k < 15):
                o["estilo"] = "oculta"; b = o["caja"]; m = _notas(_fotos(cams, dict(b, z1=0.5), 0.15), COLGADO); o["colgado"] = bool(m and m["si"] > 0.4)
            if n: t.log(f"inodoro: cisterna {'metida en la pared' if o.get('estilo') == 'oculta' else 'a la vista'} ({n['oculta']:.2f}; {k} puntos donde iría)" + (", colgado" if o.get("colgado") else ""))
            if CFG.get("inodoro_como_es", True):                              # (25 dic) la tapa, como esté, y su forma
                F_ = _fotos(cams, dict(b, z1=0.9))
                if F_: a_, b_, c_, h_ = _notas(F_, TAPA_WC[0])["abierta"], _notas(F_, TAPA_WC[1])["abierta"], _notas(F_, FORMA_WC)["cuadrada"], hondo_taza(X, o, o.get("frente", "y0")); o["tapa_wc"] = "abierta" if tapa_abierta(a_, b_, h_) else "cerrada"; o["forma_wc"] = "cuadrada" if c_ > 0.72 else "redonda"; t.log(f"  tapa {o['tapa_wc']} ({a_:.2f}, {b_:.2f}; el centro, {'sin puntos' if h_ is None else format(100 * h_, '.0f') + ' cm por debajo del borde'}), forma {o['forma_wc']} ({c_:.2f})")
        elif o["tipo"] == "lavabo":
            if CFG.get("lavabo_de_loza", True):                               # (25 dic) de loza y de una pieza: con el frente recto o con barriga
                F_ = _fotos(cams, dict(b, z0=b["z1"] - 0.12, z1=b["z1"] + 0.10), 0.22); n = _notas(F_, FORMA_LAVABO); o["forma_lavabo"] = "redondo" if not n else "recto" if n["recto"] > n["redondo"] else "redondo"
                if n and o.get("sobre") and n["encimera"] > 0.45: o.pop("forma_lavabo")      # metido en una encimera de madera o de piedra: ese no tapa el mueble
                if n: t.log("lavabo de loza: " + ", ".join(f"{k_} {v_:.2f}" for k_, v_ in n.items()))
            if o.get("sobre"):
                n = _notas(_fotos(cams, dict(b, z0=b["z1"] - 0.10, z1=b["z1"] + 0.18), 0.15), CUENCO)
                if n and n["si"] > 0.62: o["estilo"] = "cuenco"; t.log(f"lavabo de cuenco, encima de su mueble ({n['si']:.2f})")
                if o.get("forma_lavabo") and o.get("estilo") != "cuenco": sobre_su_mueble(t, esc, o, X)
                continue
            D = a_la_pared(o, esc["paredes"]); at = {"y0": "y1", "y1": "y0", "x0": "x1", "x1": "x0"}; de = min(D, key=D.get)
            if D[de] < 0.35: o["frente"] = at[de]                             # la pared, detrás
            fr = o.get("frente", "y0"); k, medio, inf = clase_lavabo(_fotos(cams, dict(b, z0=0.03, z1=b["z1"] + 0.05)), _bajo(X, o, fr)); t.log(f"lavabo: {k} ({inf})")
            if k == "colgado": o["estilo"] = "colgado"; o["medio"] = medio
            elif k == "mueble":                                               # tiene un mueble debajo que el detector no vio
                q_ = mueble_debajo(o, esc["objetos"])
                if q_ is not None:                                            # (29 dic) sí que estaba: se ponía otro encima, con la tapa a la altura del borde, y el seno salía tapado por un tablero
                    o["sobre"] = True; o["mueble"] = q_["id"]; t.log(f"  va en {q_.get('nombre')}, que ya estaba"); sobre_su_mueble(t, esc, o, X); continue
                zt = float(np.clip(b["z1"], 0.78, 0.95)); m = dict(id=max(q["id"] for q in esc["objetos"]) + 1, tipo="mueble_bajo", nombre="mueble del lavabo", confianza=0.5, detecciones=1, puntos=0, desde_fotos=True, votos_tipo={}, color=[232, 231, 227], texturas={}, frente=fr, caja=dict(b, sx=b["sx"] + 0.02, sy=b["sy"] + 0.02, z0=0.0, z1=zt))
                esc["objetos"].append(m); o["sobre"] = True; o["mueble"] = m["id"]; b["z1"] = zt; t.log(f"  va en un mueble que no se había visto: {b['sx'] + 0.02:.2f} × {b['sy'] + 0.02:.2f} m"); sobre_su_mueble(t, esc, o, X)
        else:
            fr, D = frente_de(o, esc["paredes"]); zt = max(0.45, min(b["z1"], 0.62)); n = _notas(_fotos(cams, dict(b, z1=zt + 0.05)), BANERA); o["frente"] = fr; o["mirada"] = True
            if n and n["exenta"] > 0.6: o["estilo"] = "exenta"
            elif n and n["ducha"] > 0.6 and max(b["sx"], b["sy"]) < 1.45: o["estilo"] = "ducha"; ab = [l for l, d in D.items() if d > 0.25]; o["lados"] = [int(round(float(np.array(EJE[fr]) @ np.array(SALE[l])))) for l in ab if l != fr and abs(np.array(EJE[fr]) @ np.array(SALE[l])) > 0.5]
            inf = "" if not n else ", ".join(f"{q} {v:.2f}" for q, v in n.items())
            if o.get("estilo") != "ducha":
                s, k = grifo(cams, o, fr, zt, detectar); ex_ = {q: D[l] for l in SALE for q in (-1, 1) if np.array(EJE[fr]) @ np.array(SALE[l]) * q > 0.5}      # lo que hay a cada punta
                if s is None: s = 0 if o.get("estilo") == "exenta" else min(ex_, key=ex_.get)      # sin verlo: a los pies, en la punta que tiene la pared
                import plantas
                F = _fotos(cams, delante(o, fr, zt - 0.06, 1.90), 0.10, 6); du = float(plantas._por_foto(ve._siglip(), F, BARRA)[:, 0].max()) if F else 0.0      # la ducha sale entera en una o dos fotos
                o["grifo"] = s; o["ducha"] = bool(du > 0.6 and (s == 0 or ex_[s] < 0.30)); inf += f"; grifo {'en medio' if s == 0 else 'a la derecha' if s > 0 else 'a la izquierda'} ({k}), ducha {du:.2f}"
            if not o.get("estilo"):
                if F:
                    p = plantas._por_foto(ve._siglip(), F, TAPA); k_ = list(TAPA); m = {a: float(np.sort(p[:, j])[::-1][:max(1, (len(F) + 1) // 2)].mean()) for j, a in enumerate(k_)}; inf += "; " + ", ".join(f"{a} {v:.2f}" for a, v in m.items()); q = max(("mampara", "cortina"), key=m.get)      # recogida a un lado, solo sale en algunas fotos
                    if m[q] > 0.5: o["tapa"] = q
                try: o.update(faldon(cams, o, fr, zt, esc))
                except Exception as e_: t.log(f"faldón: {e_}")
                if o.get("tapa") == "cortina":
                    try: o.update(cortina(t, cams, o, fr, zt))
                    except Exception as e_: t.log(f"cortina de la ducha: {e_}")
            t.log(f"bañera: {inf}" + (f"; faldón {o.get('faldon') or 'del azulejo'}" if o.get("faldon") or o.get("faldon_img") else "")); b["z1"] = zt if o.get("estilo") != "ducha" else 0.075
    if not any(o.get("estilo") == "ducha" for o in L):
        d = buscar_ducha(t, esc, cams, detectar)
        if d: esc["objetos"].append(d)


def arrimar(o, paredes, hueco=0.17, tope=2.0):
    """(1 ene) una bañera de obra va de pared a pared: salía con una rendija de 5 a 16 cm por detrás y por las puntas. Se estira hasta la pared que tiene a menos de un palmo (la que lleva su piedra al lado, no). Y la exenta, que se dibuja de 1,40 como
    poco y con su grifo de pie detrás, se aparta para no atravesar la pared → qué se ha hecho, o nada"""
    b = o["caja"]; fr = o.get("frente") or ("y0" if b["sx"] >= b["sy"] else "x0"); at = {"y0": "y1", "y1": "y0", "x0": "x1", "x1": "x0"}; D = a_la_pared(o, paredes); c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); R = np.array([[c, -s], [s, c]]); de = at[fr]; pu = [l for l in SALE if l not in (fr, de)]; h = []
    if o.get("estilo") == "ducha": return ""
    k = lambda l: "sx" if l[0] == "x" else "sy"
    if o.get("estilo") == "exenta":
        _, _, _, W, F = marco(o, fr); W, F = max(0.70, min(W, 0.92)), max(0.34, min(F, 0.42)); D = con_signo(o, paredes); sale = lambda l, m: D[l] + b[k(l)] / 2 - m; x = np.zeros(2); q = sale(de, F + 0.09)
        if q < 0: x += R @ np.array(SALE[fr]) * min(-q, 0.35)
        q = [sale(l, W + 0.03) for l in pu]
        if min(q) < 0: m = (q[0] - q[1]) / 2 if max(q) < -min(q) else q[0] if q[0] < 0 else -q[1]; x += R @ np.array(SALE[pu[0]]) * float(np.clip(m, -0.35, 0.35))
        if np.hypot(*x) < 0.01: return ""
        b["cx"] += float(x[0]); b["cy"] += float(x[1]); return f"apartada {100 * np.hypot(*x):.0f} cm de la pared"
    if o.get("repisa"): return ""
    for l in [de] + sorted(pu, key=D.get):
        if 0.01 < D[l] <= hueco and b[k(l)] + D[l] <= (tope if l != de else 1.0):
            v = R @ np.array(SALE[l]) * D[l] / 2; b["cx"] += float(v[0]); b["cy"] += float(v[1]); b[k(l)] += float(D[l]); h.append(f"{100 * D[l]:.0f} cm {'por detrás' if l == de else 'por una punta'}")
    return "estirada hasta la pared: " + ", ".join(h) if h else ""


def con_signo(o, paredes, lejos=9.0):
    """como a_la_pared, pero negativo si ya la atraviesa"""
    b = o["caja"]; q = dict(o, caja=dict(b, sx=0.02, sy=0.02)); D = a_la_pared(q, paredes, lejos); return {l: d + 0.01 - (b["sx"] if l[0] == "x" else b["sy"]) / 2 for l, d in D.items()}


def repetidos(t, esc):
    """(1 ene) en un baño pequeño, lo que se ve a través del cristal de la ducha se mide en el cristal: salían dos inodoros y dos lavabos en 4 m², con medio mueble de cocina en el rincón. Se queda el visto muchas más veces; el lavabo repetido es el que no tiene
    mueble debajo habiendo otro que sí, y con él se va el trozo de mueble que salió a su lado → los quitados"""
    import cocina
    O = esc["objetos"]; P = np.array([w["a"] for w in esc["paredes"]], float); q = np.roll(P, -1, 0); m2 = abs(float((P[:, 0] * q[:, 1] - q[:, 0] * P[:, 1]).sum())) / 2
    if m2 > 9.0 or not cocina.es_bano(O): return []
    fu = [o for o in O if o.get("nombre") == "mueble del rincón"]; I = sorted((o for o in O if o["tipo"] == "inodoro"), key=lambda o: -(o.get("detecciones") or 0)); fu += [o for o in I[1:] if 3 * (o.get("detecciones") or 0) <= (I[0].get("detecciones") or 0)]
    L = [o for o in O if o["tipo"] == "lavabo"]; con = [o for o in L if o.get("mueble") is not None]; di = lambda a, b: math.hypot(a["caja"]["cx"] - b["caja"]["cx"], a["caja"]["cy"] - b["caja"]["cy"])
    if con:
        for o in L:
            if o.get("mueble") is not None or not o.get("sobre") or max((c.get("detecciones") or 0) for c in con) < (o.get("detecciones") or 0): continue
            fu.append(o); fu += [m for m in O if m["tipo"] == "mueble_bajo" and di(m, o) < 0.5 and not any(c["mueble"] == m["id"] for c in con) and (m.get("detecciones") or 0) <= 5 and not any(m is f for f in fu)]
    if fu: O[:] = [o for o in O if not any(o is f for f in fu)]; t.log("baño, visto a través de un cristal o repetido, fuera: " + ", ".join(f"{o.get('nombre')} ({o.get('detecciones')} veces)" for o in fu))
    return fu
