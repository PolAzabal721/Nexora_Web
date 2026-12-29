"""(29 dic) Lo que la cámara vio y nadie dibuja. De cada foto se sabe a qué distancia estaba cada punto: quitando el suelo, el techo, las paredes y los muebles que ya hay, lo que queda son bultos de verdad en medio de la habitación. Un piano de cola,
medio sofá de tres metros o una cajonera entera se quedaban fuera porque ningún detector los dijo; aquí no hace falta que los diga nadie: el bulto está, y solo queda preguntar qué es."""
import math
import numpy as np
from scipy import ndimage

V = 0.10
QUE = {"sofa": ["a sofa", "a couch with cushions"], "sillon": ["an armchair", "a recliner armchair"], "silla": ["a dining chair", "an office chair", "a stool"], "cama": ["a bed", "a headboard of a bed"], "mesa": ["a table", "a desk"], "mesita": ["a coffee table", "a small side table"],
       "armario": ["a wardrobe", "a tall cabinet"], "estanteria": ["a bookcase", "shelves full of things"], "mueble_bajo": ["a chest of drawers", "a sideboard", "a low cabinet", "a storage bench under a window"], "electrodomestico": ["a refrigerator", "a washing machine", "an oven"],
       "radiador": ["a radiator", "a storage heater on a wall"], "piano": ["a grand piano", "an upright piano"], "espejo_pie": ["a standing floor mirror", "a cheval mirror"], "pantalla": ["a fireplace screen", "a fireplace"],
       "puerta": ["an open door", "a door frame"], "cortina": ["curtains", "a window blind"], "ventana": ["a window", "a window sill"], "pared": ["a plain wall", "a wall with a skirting board", "a ceiling corner"], "suelo": ["the floor of a room", "a rug"], "encimera": ["a kitchen counter", "kitchen wall cabinets"],
       "cosas": ["a pile of clutter", "bags and boxes", "clothes on a rack", "toys on the floor", "a bag"], "planta": ["a plant in a pot"], "lampara": ["a floor lamp", "a table lamp"], "escalera": ["a staircase", "a banister"], "persona": ["a person"], "bano": ["a bathtub", "a toilet", "a washbasin", "a shower"]}
FONDO = dict(sofa=0.85, sillon=0.75, armario=0.50, estanteria=0.28, mueble_bajo=0.42, electrodomestico=0.55, radiador=0.09)      # lo que miden de hondo como poco: solo se les ve la cara
MINIMO = dict(sofa=(1.2, 0.5), sillon=(0.5, 0.5), silla=(0.3, 0.4), mesa=(0.6, 0.3), mesita=(0.35, 0.2), armario=(0.4, 1.1), estanteria=(0.4, 0.6), mueble_bajo=(0.4, 0.35), electrodomestico=(0.4, 0.5), radiador=(0.35, 0.35), cama=(0.8, 0.3))      # (ancho, alto) de lo que se ve


def libres(P, paredes, objs, planta, H):
    """qué puntos no son de nada: ni suelo, ni techo, ni una pared, ni algo ya dibujado"""
    m = (P[:, 2] > 0.12) & (P[:, 2] < H - 0.15)
    if planta is not None and len(planta) > 2:
        d = np.zeros(len(P), bool); Q = np.asarray(planta, float)
        for (x0, y0), (x1, y1) in zip(Q, np.roll(Q, -1, 0)):
            if y0 != y1: d ^= ((y0 > P[:, 1]) != (y1 > P[:, 1])) & (P[:, 0] < (x1 - x0) * (P[:, 1] - y0) / (y1 - y0) + x0)
        m &= d
    for a, b in paredes:
        a = np.asarray(a, float); d = np.asarray(b, float) - a; L = float(np.hypot(*d)); d = d / max(L, 1e-6); q = P[:, :2] - a; m &= ~((np.abs(q @ [-d[1], d[0]]) < 0.12) & (q @ d > -0.1) & (q @ d < L + 0.1))
    for o in objs:
        b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); q = P[:, :2] - [b["cx"], b["cy"]]; m &= ~((np.abs(q @ [c, s]) < b["sx"] / 2 + 0.13) & (np.abs(q @ [-s, c]) < b["sy"] / 2 + 0.13) & (P[:, 2] > b["z0"] - 0.15) & (P[:, 2] < b["z1"] + 0.45))
    return m


def bultos(R, paredes, objs, planta, H, minimo=24, fotos=4):
    """→ [dict(caja recta que lo ciñe, vox, fotos, X, C)] de mayor a menor"""
    C, P, N = R; m = libres(P, paredes, objs, planta, H)
    if m.sum() < 60: return []
    X, C, N = P[m], C[m], N[m]; lo = X.min(0) - V; k = np.floor((X - lo) / V).astype(int); G = np.zeros(k.max(0) + 3, np.int32); np.add.at(G, tuple(k.T), 1); L, n = ndimage.label(G >= 2, np.ones((3, 3, 3))); l = L[tuple(k.T)]; S = []
    for i in range(1, n + 1):
        s = l == i; v = int((L == i).sum()); f = len(np.unique(N[s]))
        if v < minimo or f < fotos: continue
        a, b = np.percentile(X[s], 2, 0), np.percentile(X[s], 98, 0); S.append(dict(caja=dict(cx=float(a[0] + b[0]) / 2, cy=float(a[1] + b[1]) / 2, sx=float(max(0.05, b[0] - a[0])), sy=float(max(0.05, b[1] - a[1])), yaw=0.0, z0=float(a[2]), z1=float(b[2])), vox=v, fotos=f, X=X[s], C=C[s]))
    return sorted(S, key=lambda q: -q["vox"])


def que_es(cams, b, n=4):
    """→ (qué es, cuánto, la segunda, recortes)"""
    import plantas, verificador
    F = verificador.recortes(cams, dict(caja=b["caja"]), b["X"], n=n)
    if not F: return None, 0.0, None, []
    d = {k: 0.0 for k in QUE}
    for j, w in ((0, 0.5), (1, 0.5)):
        for k, x in plantas._notas(verificador._siglip(), [f[j] for f in F], QUE).items(): d[k] += w * x
    z = sorted(d.items(), key=lambda q: -q[1]); return z[0][0], z[0][1], z[1], F


PRONTO = dict(sofa=0.60, sillon=0.60, mueble_bajo=0.45, armario=0.60, estanteria=0.60, puerta=0.55)      # antes de sacar las fotos de cada mueble
TARDE = dict(radiador=0.60, lampara=0.55, puerta=0.55)                         # cuando ya están los que se buscan pared a pared
NOMBRE = dict(sofa="sofá", sillon="sillón", mueble_bajo="mueble bajo", armario="armario", estanteria="estantería", radiador="radiador")


def _color(cams, X):
    """el de sus puntos en las fotos que más lo ven"""
    import geometria as g
    Q = X[np.linspace(0, len(X) - 1, min(400, len(X))).astype(int)]; S = []
    for c in cams[::max(1, len(cams) // 40)]:
        ok, u, v, _ = g.visibles(c, Q)
        if ok.mean() > 0.4: S.append((float(ok.mean()), np.median(g.muestrear(c.imagen(), u[ok], v[ok]), 0)))
        c.libre()
    return [int(x) for x in np.median([z for _, z in sorted(S, key=lambda q: -q[0])[:7]], 0)] if S else [180, 172, 162]


def hoja(X, H=2.5):
    """una puerta abierta: una lámina de pie, fina, de 55 a 100 cm de ancho y hasta los dos metros → su caja, o None"""
    P = X[(X[:, 2] > 0.2)][:, :2]
    if len(P) < 40 or np.percentile(X[:, 2], 98) < 1.45: return None
    m = np.ones(len(P), bool)
    for _ in range(4):                                                        # la recta que más puntos junta (el pomo y lo que asoma detrás, fuera)
        c = np.median(P[m], 0); w, v = np.linalg.eigh(np.cov((P[m] - c).T)); e, f = v[:, 1], v[:, 0]; d = np.abs((P - c) @ f); m = d < max(0.05, 1.5 * np.median(d[m]))
        if m.sum() < 30: return None
    u = (P[m] - c) @ e; a, b = np.percentile(u, 2), np.percentile(u, 98); an = float(b - a)
    if not 0.40 <= an <= 1.05 or m.mean() < 0.6 or np.std((P[m] - c) @ f) > 0.05: return None
    an = max(an, 0.62); p = c + e * (a + b) / 2; return dict(cx=float(p[0]), cy=float(p[1]), sx=an, sy=0.04, yaw=float(math.atan2(e[1], e[0])), z0=0.01, z1=float(np.clip(np.percentile(X[:, 2], 99), 1.93, 2.10)))


def _pared(p, paredes, tope=0.6):
    """la pared más cercana → (distancia, punto a, dirección, normal hacia dentro, largo) o None"""
    S = []
    for a, b in paredes:
        a = np.asarray(a, float); d = np.asarray(b, float) - a; L = float(np.hypot(*d)); d = d / max(L, 1e-6); n = np.array([d[1], -d[0]]); q = np.asarray(p, float) - a; u = float(q @ d)
        if -0.1 < u < L + 0.1: S.append((abs(float(q @ n)), a, d, n, L))
    r = min(S, key=lambda q: q[0], default=None); return r if r and r[0] <= tope else None


def _choca(b, objs, tope=0.35):
    """¿ocupa el sitio de otro mueble? (en planta y en alto)"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); U, W = np.meshgrid(np.linspace(-0.48, 0.48, 13) * b["sx"], np.linspace(-0.48, 0.48, 9) * b["sy"]); X, Y = b["cx"] + U * c - W * s, b["cy"] + U * s + W * c; m = np.zeros(X.shape, bool)
    for o in objs:
        q = o["caja"]
        if o["tipo"] in ("alfombra", "cortina", "cuadro", "lampara_techo") or q["z0"] > b["z1"] - 0.1 or q["z1"] < b["z0"] + 0.1: continue
        co, si = math.cos(q["yaw"]), math.sin(q["yaw"]); dx, dy = X - q["cx"], Y - q["cy"]; m |= (np.abs(dx * co + dy * si) < q["sx"] / 2) & (np.abs(-dx * si + dy * co) < q["sy"] / 2)
    return float(m.mean()) > tope


def caja_de(tipo, g_, paredes, H):
    """la caja del mueble a partir de lo que se le ve (casi siempre, solo la cara): su lado largo, y de hondo lo que mide un mueble así, hacia la pared o hacia donde no mira la cámara"""
    b = dict(g_["caja"]); an, al = max(b["sx"], b["sy"]), b["z1"] - b["z0"]; mi = MINIMO.get(tipo)
    if mi and (an < mi[0] or al < mi[1]): return None
    k = 0 if b["sx"] >= b["sy"] else 1; fo = FONDO.get(tipo, 0.4); c = np.array([b["cx"], b["cy"]]); h = min(b["sx"], b["sy"]); pa = _pared(c, paredes, 0.9)
    if tipo == "radiador":
        if not pa or pa[0] > 0.35 or b["z0"] > 0.6 or al > 1.2: return None
        _, a, d, n, L = pa; u = (g_["X"][:, :2] - a) @ d; u0, u1 = np.percentile(u, 2), np.percentile(u, 98)
        if u1 - u0 < 0.35: return None
        p = a + d * (u0 + u1) / 2 + n * 0.055 * (1 if (g_["C"][:, :2].mean(0) - a) @ n > 0 else -1); return dict(cx=float(p[0]), cy=float(p[1]), sx=float(u1 - u0), sy=0.10, yaw=float(math.atan2(d[1], d[0])), z0=float(max(0.06, b["z0"] - (0.08 if b["z0"] < 0.25 else 0))), z1=float(b["z1"]))
    e = np.array([0.0, 1.0]) if k == 0 else np.array([1.0, 0.0])              # de hondo
    if h < fo:                                                                # se alarga hacia atrás: al otro lado de la cámara, sin pasar de la pared
        sg = -1.0 if (g_["C"][:, :2].mean(0) - c) @ e > 0 else 1.0; fr = c - e * sg * h / 2; r = fo
        for a, bb in paredes:
            a = np.asarray(a, float); d = np.asarray(bb, float) - a; L = float(np.hypot(*d)); d = d / max(L, 1e-6); n = np.array([-d[1], d[0]])
            if abs(n @ e) > 0.9 and -0.05 < (c - a) @ d < L + 0.05:
                t_ = float((a - fr) @ n / (sg * e @ n))
                if h - 0.05 < t_: r = min(r, t_) if t_ < fo + 0.0 else (t_ if t_ < fo + 0.15 else r)
        r = max(r, h, 0.12); c = fr + e * sg * r / 2; h = r
    if h > {"sofa": 1.15, "sillon": 1.05}.get(tipo, 0.75): return None        # tan hondo no es uno solo
    b.update(cx=float(c[0]), cy=float(c[1]), z0=0.0 if b["z0"] < 0.6 else b["z0"]); b["sx" if k else "sy"] = float(h); b.update(dict(sx=b["sy"], sy=b["sx"], yaw=math.pi / 2) if k else {}); return b


def poner(t, objs, R, cams, paredes, planta, H, cuales, tope=10):
    """los bultos que son algo que se sabe dibujar, a la lista → cuántos"""
    n = 0
    for g_ in bultos(R, paredes, objs, planta, H)[:tope]:
        q, p, s, _ = que_es(cams, g_)
        if q not in cuales or p < cuales[q]: (t.log(f"  bulto sin dueño ({g_['vox']} palmos, {g_['fotos']} fotos): parece {q} ({p:.2f})") if q and p > 0.4 else None); continue
        if q == "puerta": b = hoja(g_["X"], H); o = dict(tipo="puerta", nombre="puerta abierta", abierta=True)
        elif q == "lampara":
            c = g_["caja"]
            if c["z1"] < 1.1 or c["z1"] > 2.1 or max(c["sx"], c["sy"]) > 0.75: continue
            r = float(np.clip(max(c["sx"], c["sy"]), 0.28, 0.6)); b = dict(c, sx=r, sy=r, z0=0.0); o = dict(tipo="lampara_pie", nombre="lámpara de pie", base=0.0)
        else: b = caja_de(q, g_, paredes, H); o = dict(tipo=q, nombre=NOMBRE[q])
        if b is None: t.log(f"  bulto sin dueño: {q} ({p:.2f}), pero no tiene su medida"); continue
        if q == "puerta" and any(o_["tipo"] == "puerta" and math.hypot(o_["caja"]["cx"] - b["cx"], o_["caja"]["cy"] - b["cy"]) < 0.6 for o_ in objs): continue
        if _choca(b, objs): t.log(f"  bulto sin dueño: {q} ({p:.2f}), pero ahí ya hay otro mueble"); continue
        o.update(id=max([z["id"] for z in objs] + [-1]) + 1, confianza=round(p, 2), detecciones=g_["fotos"], puntos=0, sin_puntos=True, desde_fotos=True, sin_dueno=True, color=[238, 237, 233] if q == "radiador" else _color(cams, g_["X"]), texturas={}, caja=b); objs.append(o); n += 1
        t.log(f"se vio y no estaba: {o['nombre']} ({p:.2f}) de {b['sx']:.2f} × {b['sy']:.2f} × {b['z1']:.2f} m en ({b['cx']:.2f}, {b['cy']:.2f}), {g_['fotos']} fotos")
    return n
