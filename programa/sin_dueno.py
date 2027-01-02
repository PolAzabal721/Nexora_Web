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


PRONTO = dict(cama=0.55, sofa=0.60, sillon=0.60, mueble_bajo=0.45, armario=0.60, estanteria=0.60, puerta=0.55)      # antes de sacar las fotos de cada mueble
TARDE = dict(radiador=0.60, lampara=0.55, puerta=0.55, espejo_pie=0.80, piano=0.80)                         # cuando ya están los que se buscan pared a pared
NOMBRE = dict(cama="cama", sofa="sofá", sillon="sillón", mueble_bajo="mueble bajo", armario="armario", estanteria="estantería", radiador="radiador", espejo_pie="espejo de pie", piano="piano")


CLASE_RADIADOR = {"liso": ["a flat smooth electric storage heater", "a flat panel radiator with a smooth front"], "panel": ["a panel radiator with vertical ridges", "a white corrugated panel radiator"], "columnas": ["a column radiator made of thick tubes", "a cast iron radiator"]}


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


def espejo_de_pie(g_, R, paredes, H):
    """su caja: el marco se ve de pie entre 0,3 y 1,9 m, y su lado ancho es hacia donde más se reparten sus puntos (los de la luna no cuentan: miden lo que se refleja, mucho más lejos)"""
    c = np.median(g_["X"][:, :2], 0); P = R[1]; m = (np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]) < 0.45) & (P[:, 2] > 0.12) & (P[:, 2] < min(2.0, H - 0.2)) & libres(P, paredes, [], None, H); X = P[m]
    if len(X) < 60: return None
    z1 = float(np.percentile(X[:, 2], 99)); Q = X[X[:, 2] > 0.30][:, :2] if (X[:, 2] > 0.30).sum() > 40 else X[:, :2]; c = np.median(Q, 0); w, v = np.linalg.eigh(np.cov((Q - c).T)); e = v[:, 1]; u = (Q - c) @ e; a, b = np.percentile(u, 3), np.percentile(u, 97)
    if z1 < 0.9: z1 = 1.55
    n = np.array([e[1], -e[0]]); cam = R[0][m][:, :2].mean(0)
    if (cam - c) @ n < 0: e, n = -e, -n                                       # el frente (-y) mira hacia donde estaba la cámara: con yaw = ángulo de e, -y es (e_y, -e_x) = n
    p = c + v[:, 1] * (a + b) / 2; return dict(cx=float(p[0]), cy=float(p[1]), sx=float(np.clip(b - a, 0.42, 0.75)), sy=0.46, yaw=float(math.atan2(e[1], e[0])), z0=0.0, z1=float(np.clip(z1, 1.2, 1.95)))


def _dentro(P, planta):
    d = np.zeros(len(P), bool); Q = np.asarray(planta, float)
    for (x0, y0), (x1, y1) in zip(Q, np.roll(Q, -1, 0)):
        if y0 != y1: d ^= ((y0 > P[:, 1]) != (y1 > P[:, 1])) & (P[:, 0] < (x1 - x0) * (P[:, 1] - y0) / (y1 - y0) + x0)
    return d


def cama(g_, paredes, planta=None, objs=()):
    """(30 dic) una cama deshecha en una alcoba que ningún detector dijo: el bulto parecía cama (0,60 en 25 fotos) y se dejaba, porque no se le sabía sacar la medida. Se prueba el rectángulo de una cama (1,90-2,05 m por 0,80-1,80), con la cabecera o un costado contra una pared, y se coge el que mejor tapa el bulto
    sin sobrarle sitio. Un techo inclinado, que también «parecía cama» (0,77), empieza a 78 cm del suelo → su caja (el largo es sx) o None"""
    b = g_["caja"]; X = g_["X"]
    if b["z0"] > 0.35 or not 0.35 < b["z1"] < 1.15 or max(b["sx"], b["sy"]) < 1.0 or b["sx"] * b["sy"] < 0.7: return None
    P = X[(X[:, 2] > 0.22) & (X[:, 2] < 0.95)][:, :2]
    if len(P) < 150: return None
    p = 0.08; lo = P.min(0) - 0.6; k = np.floor((P - lo) / p).astype(int); G = np.zeros(tuple(k.max(0) + 9), int); np.add.at(G, tuple(k.T), 1); G = ndimage.binary_closing(G > 1, np.ones((3, 3))); I = np.argwhere(G); Q = lo + (I + 0.5) * p; me = (0.0, None)
    for a, bb in paredes:
        a = np.asarray(a, float); d = np.asarray(bb, float) - a; L = float(np.hypot(*d)); d = d / max(L, 1e-6); n = np.array([d[1], -d[0]]); u, v = (Q - a) @ d, (Q - a) @ n
        if L < 0.75 or (np.abs(v) < 0.5).sum() < 4: continue
        for lar, anc in [(l, w) for l in (1.90, 2.0) for w in (0.80, 0.90, 1.05, 1.20, 1.40, 1.60, 1.80)]:
            for eu, ev in ((lar, anc), (anc, lar)):                           # de costado o de cabecera contra esta pared
                for u0 in np.arange(-0.02, max(0.0, L - eu) + 0.03, 0.08) if L >= eu - 0.06 else []:
                    m = (u > u0 - 0.04) & (u < u0 + eu + 0.04) & (v > -0.1) & (v < ev + 0.04); hay = m.sum() * p * p / (eu * ev); s = m.mean() * (0.5 + 0.5 * min(1.0, hay / 0.75))
                    if hay < 0.42 or s <= me[0] + 0.004: continue
                    c = a + d * (u0 + eu / 2) + n * (ev / 2 + 0.02); q = dict(cx=float(c[0]), cy=float(c[1]), sx=lar, sy=anc, yaw=float(math.atan2(d[1], d[0]) if eu == lar else math.atan2(n[1], n[0])), z0=0.0, z1=float(np.clip(np.percentile(X[:, 2], 80), 0.40, 0.62)))
                    if planta is not None and len(planta) > 2:
                        co, si = math.cos(q["yaw"]), math.sin(q["yaw"]); U, W = np.meshgrid(np.linspace(-0.47, 0.47, 7) * lar, np.linspace(-0.45, 0.45, 5) * anc)
                        if _dentro(np.c_[(q["cx"] + U * co - W * si).ravel(), (q["cy"] + U * si + W * co).ravel()], planta).mean() < 0.97: continue
                    if _choca(q, objs, 0.06): continue
                    me = (float(s), q)
    return me[1] if me[0] >= 0.55 else None


def piano(g_):
    """de cola o de pared: el teclado es el lado más recto y ancho, con todo a la altura de las teclas"""
    X = g_["X"]; b = g_["caja"]; an, ho, al = max(b["sx"], b["sy"]), min(b["sx"], b["sy"]), b["z1"]
    if not (1.0 <= an <= 2.9 and 0.8 <= al <= 2.0): return None
    if (X[:, 2] > 0.60).sum() < 60: return None
    if ho < 0.85:                                                             # de pared: el teclado, hacia la cámara
        k = 0 if b["sx"] >= b["sy"] else 1; e = np.array([1.0, 0.0]) if k == 0 else np.array([0.0, 1.0]); n = np.array([e[1], -e[0]]); c = np.array([b["cx"], b["cy"]])
        if (g_["C"][:, :2].mean(0) - c) @ n < 0: e = -e
        return dict(cx=b["cx"], cy=b["cy"], sx=1.48, sy=float(np.clip(ho, 0.55, 0.68)), yaw=float(math.atan2(e[1], e[0])), z0=0.0, z1=float(np.clip(al, 1.05, 1.32)))
    import cv2                                                                # de cola: su silueta (recta por los graves, en curva por los agudos) solo encaja de una manera
    N = X[(X[:, 2] > 0.60)][:, :2]; c0 = (np.percentile(N, 2, 0) + np.percentile(N, 98, 0)) / 2; pa = 0.05; T = 72; G = np.zeros((T, T), np.uint8); k = np.floor((N - c0) / pa).astype(int) + T // 2; k = k[((k >= 0) & (k < T)).all(1)]; np.add.at(G, (k[:, 1], k[:, 0]), 1); G = cv2.morphologyEx((G > 0).astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)); G = cv2.morphologyEx(G, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)); H_, _ = cv2.findContours(G, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not H_: return None
    h = max(H_, key=cv2.contourArea); G = np.zeros_like(G); cv2.drawContours(G, [h], -1, 1, -1); G = G.astype(bool); m0 = np.array([q.mean() for q in np.nonzero(G)[::-1]]); mejor = (0, None)
    for L in (1.45, 1.6, 1.8, 2.05, 2.3, 2.6):
        S = silueta_piano(L)
        for t in np.arange(0, 2 * math.pi, math.pi / 36):
            Q = S @ np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]]) / pa; B = np.zeros((T, T), np.uint8); cv2.fillPoly(B, [np.round((Q + T // 2) * 16).astype(np.int32)], 1, shift=4); mb = np.array([q.mean() for q in np.nonzero(B)[::-1]]); d0 = np.round(m0 - mb).astype(int)
            for dx in (-2, 0, 2):
                for dy in (-2, 0, 2):
                    D = np.roll(np.roll(B, d0[1] + dy, 0), d0[0] + dx, 1).astype(bool); r = (D & G).sum() / max(1, (D | G).sum())
                    if r > mejor[0]: mejor = (float(r), (L, t, (d0 + [dx, dy]) * pa))
    r, q = mejor
    if r < 0.55: return None
    L, t, d = q; p = c0 + d; return dict(cx=float(p[0]), cy=float(p[1]), sx=1.48, sy=float(L), yaw=float(math.remainder(t, 2 * math.pi)), z0=0.0, z1=float(np.clip(al, 1.0, 1.75)))


def silueta_piano(L, W=0.74, k=24):
    """la misma de modelos_grandes.piano_pro, en el marco del piano (el teclado en -y, los graves en -x)"""
    yf = -L / 2; S = [(-W, yf), (W, yf), (W, yf + 0.42 * L)]; a, b, c, e = (np.array(z) for z in ((W, yf + 0.42 * L), (W, yf + 0.70 * L), (0.02, yf + 0.62 * L), (-0.16, yf + 0.97 * L)))
    for i in range(1, k): t = i / k; S.append(tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * e))
    cx, r = (-0.16 - W) / 2, (W - 0.16) / 2; return np.array(S + [(cx + r * math.cos(math.pi * i / 10), yf + 0.97 * L + 0.03 * L * math.sin(math.pi * i / 10)) for i in range(11)])


def recolocar(t, g_, objs, R):
    """una silla que la vista atraviesa y, a menos de 80 cm, un bulto que es una silla sin dueño: es la misma, mal puesta. Se lleva allí solo si así encaja mejor con lo que se vio"""
    import sitio
    b0 = g_["caja"]; S = []
    for o in objs:
        b = o["caja"]; d = math.hypot(b["cx"] - b0["cx"], b["cy"] - b0["cy"])
        if o["tipo"] not in ("silla", "sillon") or d > 0.8 or d < 0.10: continue
        r, n, k = sitio.cruzan(R, b, 0.04)
        if n >= 200 and k >= 5 and r >= 0.40: S.append((d, r, o))
    if not S: return False
    d, r, o = min(S, key=lambda z: z[0]); b = o["caja"]; X = g_["X"]
    def cubre(q): c, s = math.cos(q["yaw"]), math.sin(q["yaw"]); x, y = X[:, 0] - q["cx"], X[:, 1] - q["cy"]; return float(((np.abs(x * c + y * s) < q["sx"] / 2 + 0.06) & (np.abs(-x * s + y * c) < q["sy"] / 2 + 0.06) & (X[:, 2] < q["z1"] + 0.08)).mean())
    V = []
    for f in (0.4, 0.6, 0.8, 1.0):
        q = dict(b, cx=b["cx"] + f * (b0["cx"] - b["cx"]), cy=b["cy"] + f * (b0["cy"] - b["cy"]), z1=float(np.clip(max(b["z1"], b0["z1"]), 0.7, 1.35)))
        if not _choca(q, [z for z in objs if z is not o and z["tipo"] != "mesa"]): V.append((cubre(q) - sitio.cruzan(R, q, 0.04)[0], f, q))
    if not V: return False
    v, f, q = max(V, key=lambda z: z[0])
    if v < cubre(b) - r + 0.25: return False
    b.update(cx=q["cx"], cy=q["cy"], z1=q["z1"]); o["movido"] = True; t.log(f"{o.get('nombre', o['tipo'])}: estaba {f * d:.2f} m corrida (la vista la atravesaba en el {r:.0%}); donde está el bulto encaja mejor"); return True


def cara(Y, c, e, a, b, H, mas=0.8):
    """a lo largo de un plano de pie, el trozo seguido que se ve cubierto y que toca lo que va de a a b → (a, b, z0, z1, cuánto se ve) o None. Y: todos los puntos pegados a ese plano, también los que se había llevado el mueble de al lado"""
    u = (Y[:, :2] - c) @ e; z = Y[:, 2]; m = (u > a - mas) & (u < b + mas) & (z > 0.1) & (z < H - 0.05); u, z = u[m], z[m]
    if len(u) < 60: return None
    o = a - mas; n = int(math.ceil((b - a + 2 * mas) / 0.1)); G = np.zeros((n, int(math.ceil(H / 0.1))), bool); G[np.minimum(((u - o) / 0.1).astype(int), n - 1), (z / 0.1).astype(int)] = True; arriba = G[:, int((H - 0.75) / 0.1):].any(1); ok = (G.sum(1) >= 0.38 * H / 0.1) & arriba; ok = ndimage.binary_closing(np.pad(ok, 2), np.ones(3))[2:-2]; L, k = ndimage.label(ok); I = [i for i in range(1, k + 1) if ((o + 0.1 * np.flatnonzero(L == i)) < b).any() and ((o + 0.1 * np.flatnonzero(L == i) + 0.1) > a).any()]
    if not I: return None
    j = np.flatnonzero(L == max(I, key=lambda i: (L == i).sum())); q = (u >= o + 0.1 * j[0]) & (u <= o + 0.1 * j[-1] + 0.1); a2, b2 = np.percentile(u[q], 1), np.percentile(u[q], 99); z0, z1 = np.percentile(z[q], 2), np.percentile(z[q], 98); return float(a2), float(b2), float(z0), float(z1), float(G[j].sum() / max(1.0, len(j) * (z1 - z0) / 0.1))


def sigue_detras(paredes, objs, junto=0.16):
    """(2 ene, Pol: «la pared del fondo, mal y rara») en 42444474 una pared se acababa donde acaba el otro cuarto, y los armarios y la nevera seguían en fila con la espalda al aire: desde el salón se veía una nevera suelta donde hay una pared. Si los muebles siguen en la misma línea, pegados unos a otros, la pared sigue hasta el último alto (los bajos solos no: eso es una barra) → [(pared, punto donde acaba, hasta dónde, hacia dónde queda la espalda)]"""
    S = []
    for w in paredes:
        for a, b in ((w["a"], w["b"]), (w["b"], w["a"])):
            a, b = np.array(a, float), np.array(b, float); L = float(np.hypot(*(b - a)))
            if L < 0.4: continue
            e = (b - a) / L; n = np.array([-e[1], e[0]])
            for lado in (1, -1):
                F = []
                for o in objs:
                    c = o["caja"]
                    if o["tipo"] not in ("armario", "mueble_bajo", "electrodomestico") or c["z1"] < 0.75 or c["z0"] > 0.3: continue
                    k, m = math.cos(c.get("yaw", 0)), math.sin(c.get("yaw", 0)); P = np.array([[c["cx"] + k * x - m * y, c["cy"] + m * x + k * y] for x in (-c["sx"] / 2, c["sx"] / 2) for y in (-c["sy"] / 2, c["sy"] / 2)]); u, v = (P - b) @ e, (P - b) @ n * lado
                    if abs(v.min()) < junto and v.max() > 0.25: F.append((u.min(), u.max(), c["z1"]))
                x = 0.0; alto = 0.0
                for u0, u1, z in sorted(F):
                    if u0 > x + 0.15: break
                    if u1 > x:
                        x = u1
                        if z > 1.7: alto = u1
                if alto >= 0.3: S.append((w, b, b + e * alto, -n * lado))
    return S


def seguir_paredes(t, objs, R, paredes, H):
    import sitio
    k = 0
    for w, p, q, n in sigue_detras(paredes, objs):
        m = (p + q) / 2 + n * 0.05; L = float(np.hypot(*(q - p)))
        if any(abs(float((np.array(z["a"], float) - m) @ n)) < 0.25 and abs(float((np.array(z["b"], float) - np.array(z["a"], float)) @ n)) < 0.1 and min((np.array(z["a"], float) - p) @ (q - p), (np.array(z["b"], float) - p) @ (q - p)) < 0.5 * L * L < max((np.array(z["a"], float) - p) @ (q - p), (np.array(z["b"], float) - p) @ (q - p)) for z in paredes if z is not w): continue      # ya hay otra pared ahí
        b = dict(cx=float(m[0]), cy=float(m[1]), sx=L, sy=0.08, yaw=float(math.atan2(*(q - p)[::-1])), z0=0.0, z1=float(H)); r, v, _ = sitio.cruzan(R, b, 0.0)
        if v >= 60 and r > 0.45: t.log(f"detrás de los muebles que siguen a {w['nombre']} ({L:.2f} m) se ve a través ({r:.0%} de {v}): no hay pared"); continue
        objs.append(dict(id=max([z["id"] for z in objs] + [-1]) + 1, tipo="otro", nombre="tabique", columna=True, tabique=True, confianza=0.8, detecciones=0, puntos=0, sin_puntos=True, desde_fotos=True, sin_dueno=True, pintada_como=w["nombre"], color=list(w.get("color_liso") or [225, 222, 216]), texturas={}, caja=b)); k += 1; t.log(f"{w['nombre']} sigue {L:.2f} m por detrás de los muebles ({r:.0%} de {v} líneas la cruzan)")
    return k


def tabiques(X, H, camaras=None, paredes=(), semilla=0, todo=None, decir=lambda m: None):
    """(2 ene, Pol: «la pared del fondo, mal y rara») un bulto que es pared: el bloque entre el salón y la cocina de 42444474 se veía en 16 fotos, se reconocía (0,90) y se tiraba. Sus caras planas, de pie y que llegan arriba → [caja de 8 cm de gordo, del suelo al techo]"""
    az = np.random.default_rng(semilla); q = np.asarray(X, float); S = []
    for _ in range(3):
        if len(q) < 40: break
        P = q[:, :2]; mejor = np.zeros(len(q), bool)
        for _ in range(300):
            i, j = az.choice(len(q), 2, replace=False); e = P[j] - P[i]; L = float(np.hypot(*e))
            if L < 0.25: continue
            m = np.abs((P - P[i]) @ np.array([-e[1], e[0]]) / L) < 0.04
            if m.sum() > mejor.sum(): mejor = m
        if mejor.sum() < 40: break
        c = P[mejor].mean(0); w, v = np.linalg.eigh(np.cov((P[mejor] - c).T)); an = math.atan2(v[1, 1], v[0, 1]); r = round(an / (math.pi / 2)) * math.pi / 2; an = r if abs(an - r) < math.radians(9) else an; e, n = np.array([math.cos(an), math.sin(an)]), np.array([-math.sin(an), math.cos(an)]); d = float(np.median((P[mejor] - c) @ n)); c = c + n * d; Y = q[mejor]; q = q[~mejor]
        u = (Y[:, :2] - c) @ e; a, b = np.percentile(u, 2), np.percentile(u, 98); T = Y if todo is None else todo[np.abs((todo[:, :2] - c) @ n) < 0.05]; r = cara(T, c, e, a, b, H) if b - a >= 0.15 else None
        if r is None: decir(f"una cara de {b - a:.2f} m en ({c[0]:.2f}, {c[1]:.2f}) que no llega de abajo arriba"); continue
        a, b, z0, z1, v_ = r
        if not 0.35 <= b - a <= 3.5 or z1 < H - 0.7 or z1 - z0 < 0.9 or v_ < 0.5: decir(f"una cara de {b - a:.2f} m, de {z0:.2f} a {z1:.2f}, vista al {v_:.0%}: no vale de tabique"); continue
        m = c + e * (a + b) / 2
        if any(abs(float((np.asarray(p, float) - m) @ n)) < 0.30 and abs(float((np.asarray(o, float) - np.asarray(p, float)) @ e)) > 0.9 * math.dist(p, o) and min((np.asarray(p, float) - m) @ e, (np.asarray(o, float) - m) @ e) < 0 < max((np.asarray(p, float) - m) @ e, (np.asarray(o, float) - m) @ e) for p, o in paredes): continue      # la de al lado, medida con unos centímetros de error
        if camaras is not None and len(camaras): m = m - n * 0.04 * (1 if float(np.median((np.asarray(camaras)[:, :2] - m) @ n)) > 0 else -1)      # el grueso, por detrás de lo que se ve
        S.append(dict(cx=float(m[0]), cy=float(m[1]), sx=float(b - a), sy=0.08, yaw=float(an), z0=0.0, z1=float(H), visto=float(z1)))
    return S


def poner(t, objs, R, cams, paredes, planta, H, cuales, tope=10):
    """los bultos que son algo que se sabe dibujar, a la lista → cuántos"""
    n = 0
    for g_ in bultos(R, paredes, objs, planta, H)[:tope]:
        q, p, s, F_ = que_es(cams, g_)
        if q in ("silla", "sillon") and p >= 0.5 and recolocar(t, g_, objs, R): n += 1; continue
        if q == "bano" and p >= 0.7 and cuales is PRONTO:                     # (31 dic)
            import banera_vista
            o = banera_vista.poner(t, objs, g_, cams, paredes, H)
            if o: o.update(id=max([z["id"] for z in objs] + [-1]) + 1, confianza=round(p, 2), detecciones=g_["fotos"], puntos=0, sin_puntos=True, desde_fotos=True, sin_dueno=True, texturas={}); objs.append(o); n += 1; continue
        if q == "pared" and p >= 0.7 and cuales is PRONTO:
            import sitio
            for b in tabiques(g_["X"], H, [c.C for c in cams], paredes, todo=np.asarray(R[1], float), decir=lambda m: t.log("  tabique: " + m)):
                r_, m_, k_ = sitio.cruzan(R, b, 0.0)
                v_ = b.pop("visto", H)
                if v_ < H - 0.45:                                             # (2 ene) no se llega a ver hasta arriba (el bloque de 42444474, hasta 1,83 m de 2,34): sube al techo si por encima no se ve nada a través
                    ra, ma, _ = sitio.cruzan(R, dict(b, z0=v_ + 0.1, z1=H - 0.05), 0.0)
                    if ma >= 40 and ra > 0.25: t.log(f"  tabique de {b['sx']:.2f} m, visto hasta {v_:.2f}: por encima se ve a través ({ra:.0%} de {ma}): no llega al techo"); continue
                if m_ >= 60 and r_ > 0.25: t.log(f"  tabique de {b['sx']:.2f} m en ({b['cx']:.2f}, {b['cy']:.2f}): la vista lo atraviesa ({r_:.0%} de {m_} líneas)"); continue
                objs.append(dict(id=max([z["id"] for z in objs] + [-1]) + 1, tipo="otro", nombre="tabique", columna=True, tabique=True, confianza=round(p, 2), detecciones=g_["fotos"], puntos=0, sin_puntos=True, desde_fotos=True, sin_dueno=True, color=_color(cams, g_["X"]), texturas={}, caja=b)); n += 1
                t.log(f"se vio y no estaba: un tabique ({p:.2f}) de {b['sx']:.2f} m en ({b['cx']:.2f}, {b['cy']:.2f}), {g_['fotos']} fotos")
        if q not in cuales or p < cuales[q]: (t.log(f"  bulto sin dueño ({g_['vox']} palmos, {g_['fotos']} fotos): parece {q} ({p:.2f})") if q and p > 0.4 else None); continue
        if q == "puerta": b = hoja(g_["X"], H); o = dict(tipo="puerta", nombre="puerta abierta", abierta=True)
        elif q == "lampara":
            c = g_["caja"]
            if c["z1"] < 1.1 or c["z1"] > 2.1 or max(c["sx"], c["sy"]) > 0.75: continue
            r = float(np.clip(max(c["sx"], c["sy"]), 0.28, 0.6)); b = dict(c, sx=r, sy=r, z0=0.0); o = dict(tipo="lampara_pie", nombre="lámpara de pie", base=0.0)
        elif q == "espejo_pie":
            b = espejo_de_pie(g_, R, paredes, H); o = dict(tipo=q, nombre=NOMBRE[q])
            for z in [z for z in objs if b and z["tipo"] in ("lampara_pie", "espejo_pie") and math.hypot(z["caja"]["cx"] - b["cx"], z["caja"]["cy"] - b["cy"]) < 0.5 and z["caja"]["z0"] < 1.0]: objs[:] = [w for w in objs if w is not z]; t.log(f"{z.get('nombre', z['tipo'])}: era este espejo de pie, fuera")
        elif q == "cama":
            if any(o_["tipo"] == "cama" and math.hypot(o_["caja"]["cx"] - g_["caja"]["cx"], o_["caja"]["cy"] - g_["caja"]["cy"]) < 1.3 for o_ in objs): continue
            b = cama(g_, paredes, planta, [o_ for o_ in objs if o_["tipo"] in ("armario", "sofa", "mesa", "mueble_bajo", "estanteria")]); o = dict(tipo=q, nombre=NOMBRE[q])
        elif q == "piano": b = piano(g_); o = dict(tipo=q, nombre=NOMBRE[q])
        else: b = caja_de(q, g_, paredes, H); o = dict(tipo=q, nombre=NOMBRE[q])
        if b is None: t.log(f"  bulto sin dueño: {q} ({p:.2f}), pero no tiene su medida"); continue
        if q == "puerta" and any(o_["tipo"] == "puerta" and math.hypot(o_["caja"]["cx"] - b["cx"], o_["caja"]["cy"] - b["cy"]) < 0.6 for o_ in objs): continue
        if _choca(b, objs): t.log(f"  bulto sin dueño: {q} ({p:.2f}), pero ahí ya hay otro mueble"); continue
        if q in ("puerta", "armario", "sofa", "sillon", "mueble_bajo", "radiador"):      # y, puesto ahí, ¿la vista lo atraviesa? Los puntos de una foto mal medida hacen un bulto en mitad de la habitación (una puerta en 47331771 tapaba un armario)
            import sitio
            r_, m_, k_ = sitio.cruzan(R, b, 0.0 if q in ("puerta", "radiador") else 0.05)
            if m_ >= 60 and r_ > 0.45: t.log(f"  bulto sin dueño: {q} ({p:.2f}), pero la vista lo atraviesa ({r_:.0%} de {m_} líneas)"); continue
        o.update(id=max([z["id"] for z in objs] + [-1]) + 1, confianza=round(p, 2), detecciones=g_["fotos"], puntos=0, sin_puntos=True, desde_fotos=True, sin_dueno=True, color=[238, 237, 233] if q == "radiador" else [120, 70, 38] if q == "espejo_pie" else _color(cams, g_["X"]), texturas={}, caja=b); objs.append(o); n += 1
        if q == "radiador" and F_:                                            # los de siempre ya pasaron por radiadores.py; a este se le mira aquí la clase
            import plantas, verificador
            k = plantas._notas(verificador._siglip(), [f[0] for f in F_], CLASE_RADIADOR); o["clase"] = max(k, key=k.get)
        t.log(f"se vio y no estaba: {o['nombre']} ({p:.2f}) de {b['sx']:.2f} × {b['sy']:.2f} × {b['z1']:.2f} m en ({b['cx']:.2f}, {b['cy']:.2f}), {g_['fotos']} fotos")
    return n
