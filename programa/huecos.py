"""(1 ene, Pol: «hay un agujero en el techo que tampoco se hace», «se ve claramente un cristal con algo que es una escalera») Huecos en el techo y en el suelo. Se dibujaban tapados, con el techo y el suelo corridos.
Ventana de techo: un rectángulo del techo donde no hay techo, con techo alrededor, y con puntos más arriba. Hueco de escalera: escalones medidos por debajo del suelo, a dos alturas o más, y ningún suelo encima.
La barandilla de cristal no la ve el láser: se pregunta a las fotos, lado por lado del hueco."""
import math
import numpy as np
from scipy import ndimage

P = 0.05
VER = {"cristal": ["a glass balustrade panel around a staircase opening", "a frameless glass railing next to a stairwell", "a clear glass panel with a metal handrail"], "barrotes": ["a wooden banister with balusters", "a stair railing with vertical bars"],
       "nada": ["a plain wall", "a floor with furniture", "a sofa", "a table with chairs", "an open floor without any railing"]}


def _dentro(mu, x, y):
    d = np.zeros(np.broadcast(x, y).shape, bool)
    for xa, ya, xb, yb in mu:
        if ya != yb: d ^= ((ya > y) != (yb > y)) & (x < (xb - xa) * (y - ya) / (yb - ya) + xa)
    return d


def _rejilla(Y, o, forma):
    i, j = np.floor((Y[:, 0] - o[0]) / P).astype(int), np.floor((Y[:, 1] - o[1]) / P).astype(int); k = (i >= 0) & (j >= 0) & (i < forma[0]) & (j < forma[1]); A = np.zeros(forma, int); np.add.at(A, (i[k], j[k]), 1); return A


def _marco(mu):
    M = np.asarray(mu, float); lo = np.r_[M[:, [0, 2]].min(), M[:, [1, 3]].min()] - 0.1; hi = np.r_[M[:, [0, 2]].max(), M[:, [1, 3]].max()] + 0.1; forma = tuple(np.ceil((hi - lo) / P).astype(int)); x = lo[0] + (np.arange(forma[0]) + 0.5) * P; y = lo[1] + (np.arange(forma[1]) + 0.5) * P; return lo, forma, _dentro(mu, x[:, None], y[None])


def techo(X, N, H, mu):
    """→ [dict(x0, x1, y0, y1, fondo)] ventanas de techo: donde hay algo medido por encima del techo, sin techo debajo y con techo por sus lados"""
    o, fo, den = _marco(mu); te = _rejilla(X[(np.abs(X[:, 2] - H) < 0.08) & (np.abs(N[:, 2]) > 0.85)], o, fo) > 0; te = ndimage.binary_closing(np.pad(te, 6), iterations=1)[6:-6, 6:-6]; ar = X[(X[:, 2] > H + 0.12) & (X[:, 2] < H + 2.0)]; A = _rejilla(ar, o, fo); te &= A < 4; R = []      # el canto del hueco, a la altura del techo, no es techo
    for minimo in (20, 6, 2):                                                     # primero lo que se ve bien; luego, lo que tiene pocos puntos
        L, n = ndimage.label(ndimage.binary_dilation((A >= minimo) & den, np.ones((5, 5)), iterations=2))
        for i in range(1, n + 1):
            I, J = np.where((L == i) & (A >= minimo) & den); w = A[I, J]
            if w.sum() < 150 or len(I) < 30: continue
            caja = []
            for K in (I, J):
                h = np.bincount(K, weights=np.minimum(w, 20)).cumsum(); h = h / h[-1]; caja += [int(np.searchsorted(h, 0.02)), int(np.searchsorted(h, 0.98)) + 1]
            a, b, c, d = caja
            for _ in range(4):                                                # hasta donde vuelve a haber techo
                if a > 1 and te[a - 1, c:d].mean() < 0.4: a -= 1
                if b < fo[0] - 1 and te[b, c:d].mean() < 0.4: b += 1
                if c > 1 and te[a:b, c - 1].mean() < 0.4: c -= 1
                if d < fo[1] - 1 and te[a:b, d].mean() < 0.4: d += 1
            an, la = (b - a) * P, (d - c) * P
            if not (0.35 <= an <= 1.8 and 0.35 <= la <= 1.8) or a < 3 or c < 3 or te[a + 1:b - 1, c + 1:d - 1].mean() > 0.22: continue
            lado = [te[max(0, a - 6):a, c:d].any(0).mean(), te[b:b + 6, c:d].any(0).mean(), te[a:b, max(0, c - 6):c].any(1).mean(), te[a:b, d:d + 6].any(1).mean()]
            if sorted(lado)[1] < 0.6 or sum(lado) < 2.6: continue
            x0, x1, y0, y1 = o[0] + a * P, o[0] + b * P, o[1] + c * P, o[1] + d * P
            if any(min(x1, q["x1"]) > max(x0, q["x0"]) and min(y1, q["y1"]) > max(y0, q["y0"]) for q in R): continue
            k = (ar[:, 0] > x0) & (ar[:, 0] < x1) & (ar[:, 1] > y0) & (ar[:, 1] < y1); R.append(dict(x0=round(float(x0), 3), x1=round(float(x1), 3), y0=round(float(y0), 3), y1=round(float(y1), 3), fondo=round(float(np.clip(np.percentile(ar[k, 2] - H, 85), 0.15, 1.6)), 2), puntos=int(k.sum())))
    return R


def suelo(X, N, mu):
    """→ dict(x0, x1, y0, y1, baja='x-'…, arriba, huella, tabica, escalones) del hueco de la escalera que baja, o None"""
    o, fo, den = _marco(mu); up = np.abs(N[:, 2]) > 0.8; b = X[up & (X[:, 2] < -0.13) & (X[:, 2] > -2.9)]; B = _rejilla(b, o, fo) >= 2; S = _rejilla(X[up & (np.abs(X[:, 2]) < 0.08)], o, fo) >= 2; B &= den & ~S; L, n = ndimage.label(ndimage.binary_closing(np.pad(B, 4), iterations=2)[4:-4, 4:-4]); me = None
    for i, s in enumerate(ndimage.find_objects(L), 1):
        M = L[s] == i
        if M.sum() * P * P < 0.25: continue
        I, J = np.where(L == i); x, y = o[0] + (I + 0.5) * P, o[1] + (J + 0.5) * P; lx, ly = np.percentile(x, [4, 96]), np.percentile(y, [4, 96]); k = (b[:, 0] > lx[0]) & (b[:, 0] < lx[1]) & (b[:, 1] > ly[0]) & (b[:, 1] < ly[1]); Q = b[k]
        if len(Q) < 150: continue
        h = np.histogram(Q[:, 2], np.arange(-2.9, -0.10, 0.03))[0]; h = np.convolve(h, [1, 1, 1], "same"); ce = np.arange(-2.9, -0.10, 0.03)[:len(h)] + 0.015; pi = [j for j in range(1, len(h) - 1) if h[j] >= h[j - 1] and h[j] > h[j + 1] and h[j] > 0.06 * len(Q)]; ni = []
        for j in sorted(pi, key=lambda j: -h[j]):
            if all(abs(ce[j] - z) > 0.12 for z in ni): ni.append(float(ce[j]))
        ni.sort(reverse=True)
        if len(ni) < 3 or not 0.13 < ni[0] - ni[1] < 0.27 or not -0.27 < ni[0] < -0.13: continue      # tres escalones por lo menos, a distancia de escalón: con dos, puede ser un cambio de nivel
        cx = [[np.median(Q[np.abs(Q[:, 2] - z) < 0.06, e]) for z in ni] for e in (0, 1)]; e = int(abs(cx[1][1] - cx[1][0]) > abs(cx[0][1] - cx[0][0])); sg = 1 if cx[e][1] > cx[e][0] else -1; hue = abs(cx[e][1] - cx[e][0])
        if not 0.10 < hue < 0.45: continue
        if me is None or len(Q) > me[0]: me = (len(Q), lx, ly, ni, e, sg, hue, Q)
    if me is None: return None
    _, lx, ly, ni, e, sg, hue, Q = me; lar, anc = (lx, ly) if e == 0 else (ly, lx); p1 = Q[np.abs(Q[:, 2] - ni[0]) < 0.06]; ini = float(np.percentile(p1[:, e], 97 if sg < 0 else 3)) - sg * 0.02; anc = np.percentile(p1[:, 1 - e], [2, 98]); hue = float(np.clip(hue, 0.20, 0.32)); tab = float(np.clip((ni[0] - ni[-1]) / (len(ni) - 1), 0.16, 0.23))
    fin = ini; Z = S if e == 0 else S.T; D = den if e == 0 else den.T; j0, j1 = [int((v - o[1 - e]) / P) for v in (anc[0] + 0.1, anc[1] - 0.1)]; i = int((ini + sg * 0.10 - o[e]) / P); mal = 0
    while 0 <= i < Z.shape[0] and abs(i * P + o[e] - ini) < 4.2:                # el hueco sigue, bajando, mientras no haya suelo ni pared
        f, d = Z[i, j0:j1].mean(), D[i, j0:j1].mean(); mal = mal + 1 if f > 0.35 or d < 0.5 else 0
        if mal > 2: break
        fin = o[e] + (i + 0.5) * P if not mal else fin; i += sg
    if abs(fin - ini) < 0.7 or not 0.5 < anc[1] - anc[0] < 1.8: return None
    u = sorted((ini, fin)); r = dict(x0=u[0], x1=u[1], y0=anc[0], y1=anc[1]) if e == 0 else dict(x0=anc[0], x1=anc[1], y0=u[0], y1=u[1]); return dict({k: round(float(v), 3) for k, v in r.items()}, eje=e, sentido=sg, huella=round(hue, 3), tabica=round(tab, 3), escalones=[round(z, 2) for z in ni])


def lados(h, mu):
    """los lados del hueco donde puede haber barandilla: ni el de bajar, ni los que tocan pared → [(x0, y0, x1, y1)]"""
    x0, x1, y0, y1 = h["x0"], h["x1"], h["y0"], h["y1"]; L = {(0, -1): (x0, y0, x0, y1), (0, 1): (x1, y0, x1, y1), (1, -1): (x0, y0, x1, y0), (1, 1): (x0, y1, x1, y1)}; entra = (h["eje"], -h["sentido"]); R = []
    for k, l in L.items():
        if k == entra: continue
        libres = 0                                                            # lo que no tiene una pared a menos de 30 cm
        for f in np.linspace(0.05, 0.95, 19):
            m = np.array([l[0] + f * (l[2] - l[0]), l[1] + f * (l[3] - l[1])]); d = 9.0
            for xa, ya, xb, yb in mu:
                a, e = np.array([xa, ya]), np.array([xb - xa, yb - ya]); t = np.clip((m - a) @ e / max(1e-9, e @ e), 0, 1); d = min(d, float(np.hypot(*(a + e * t - m))))
            libres += d > 0.30
        if libres / 19 * math.hypot(l[2] - l[0], l[3] - l[1]) >= 0.5: R.append(tuple(float(v) for v in l))
    return R


def _de_que(cams, X, N, h):
    """(2 ene) una escalera de roble que baja salía blanca y enmoquetada (42445670): de qué es, por sus fotos, y su color, por lo que se ve de los escalones → dict(material, color) o None"""
    import plantas, verificador, escaleras, sin_dueno
    m = (X[:, 0] > h["x0"] + .04) & (X[:, 0] < h["x1"] - .04) & (X[:, 1] > h["y0"]) & (X[:, 1] < h["y1"]) & (X[:, 2] < -0.08) & (X[:, 2] > -1.9); Y = X[m & (np.abs(N[:, 2]) > 0.8)]
    if len(Y) < 80: return None
    al = X[(np.abs(X[:, 2]) < 0.04) & (N[:, 2] > 0.9) & (X[:, 0] > h["x0"] - 1.2) & (X[:, 0] < h["x1"] + 1.2) & (X[:, 1] > h["y0"] - 1.2) & (X[:, 1] < h["y1"] + 1.2)]      # el suelo de al lado, medido igual
    o = dict(tipo="escalera", caja=dict(cx=(h["x0"] + h["x1"]) / 2, cy=(h["y0"] + h["y1"]) / 2, sx=h["x1"] - h["x0"], sy=h["y1"] - h["y0"], yaw=0.0, z0=float(np.percentile(Y[:, 2], 2)) - 0.1, z1=0.05)); F = [f[0] for f in verificador.recortes(cams, o, X[m], n=5)]
    return elegir(plantas._notas(verificador._siglip(), F, escaleras.QUE), sin_dueno._color(cams, Y), sin_dueno._color(cams, al) if len(al) > 200 else None) if F else None


def elegir(q, c, suelo=None):
    """notas de cada clase, color de los escalones y el del suelo de al lado (los dos tal como salen en las fotos) → dict o None. En la foto hay más moqueta que escalera, y la foto sola decía «moqueta» de unos escalones naranjas de roble: si tienen mucho más color que el suelo, no son de la misma moqueta"""
    q = {k: float(v) for k, v in q.items()}; q["madera"] = q.get("madera", 0) + q.pop("abierta", 0); v = lambda x: (max(x) - min(x)) / max(1.0, max(x)); c = [int(x) for x in c]
    if suelo is not None and q.get("moqueta", 0) and v(c) > 0.35 and v(c) > v([float(x) for x in suelo[:3]]) + 0.2 and c[0] > c[1] > c[2]: del q["moqueta"]; z = sum(q.values()) or 1.0; q = {k: x / z for k, x in q.items()}
    k = max(q, key=q.get); return dict(material=k, color=c) if q[k] >= 0.55 else None


def poner(t, esc, X, N, cams=None, mirar=None, de_que=None):
    """esc["ventanas_techo"] y esc["hueco_escalera"]"""
    med = esc["medidas"]; B = med["caja"]; mu = B.get("muros") or [(*w["a"], *w["b"]) for w in esc["paredes"]]; H = float(med["alto"]); esc.pop("ventanas_techo", None); esc.pop("hueco_escalera", None)
    if not esc.get("techo_inclinado") and not esc.get("vigas"):              # entre viga y viga no hay ventanas
        T = []
        for q in techo(X, N, H, mu):
            l = paredes_del_hueco(X, N, H, q); si = sorted(l)[1] >= 0.6; t.log(f"¿hueco en el techo de {q['x1'] - q['x0']:.2f} × {q['y1'] - q['y0']:.2f} m? pared que sube por sus lados: {', '.join(f'{v:.0%}' for v in l)}" + ("" if si else " → no"))
            if si: T.append(q)
        if T: esc["ventanas_techo"] = T; t.log("huecos en el techo: " + ", ".join(f"{q['x1'] - q['x0']:.2f} × {q['y1'] - q['y0']:.2f} m, {q['fondo']:.2f} de fondo" for q in T))
    h = suelo(X, N, mu)
    if h:
        t.log(f"hueco de escalera en el suelo: {h['x1'] - h['x0']:.2f} × {h['y1'] - h['y0']:.2f} m, escalones a {h['escalones']}"); h["barandillas"] = []
        for l in lados(h, mu):
            v = mirar(l) if mirar else que_hay(cams, X, l); t.log(f"  lado ({l[0]:.2f}, {l[1]:.2f})-({l[2]:.2f}, {l[3]:.2f}): " + (", ".join(f"{k} {p:.2f}" for k, p in v.items()) if v else "no se ve"))
            if v and max(v["cristal"], v["barrotes"]) >= 0.5: h["barandillas"].append(dict(lado=[round(q, 3) for q in l], como="cristal" if v["cristal"] >= v["barrotes"] else "barrotes", nota=round(float(max(v["cristal"], v["barrotes"])), 2)))
        try:
            d = (de_que(cams, X, N, h) if de_que else _de_que(cams, X, N, h)) if (de_que or cams) else None
            if d: h.update(d); t.log(f"  la escalera que baja es de {d['material']} {d['color']}")
        except Exception as e_: t.log(f"de qué es la escalera que baja: {type(e_).__name__} {e_}")
        esc["hueco_escalera"] = h
    return esc


def que_hay(cams, X, l):
    import plantas, verificador
    L = math.hypot(l[2] - l[0], l[3] - l[1]); o = dict(tipo="otro", caja=dict(cx=(l[0] + l[2]) / 2, cy=(l[1] + l[3]) / 2, sx=L, sy=0.12, yaw=math.atan2(l[3] - l[1], l[2] - l[0]), z0=0.05, z1=1.05)); F = [f[0] for f in verificador.recortes(cams, o, X, n=5)]
    return {k: float(v) for k, v in plantas._notas(verificador._siglip(), F, VER).items()} if F else None


def paredes_del_hueco(X, N, H, q):
    """qué parte de cada lado del hueco tiene una pared de pie que sube → [0-1] × 4. Los de verdad tienen tres lados o más; un espejo, un escalón del techo o un altillo mal medido, ninguno"""
    L = []
    for e, a, b0, b1 in ((0, q["x0"], q["y0"], q["y1"]), (0, q["x1"], q["y0"], q["y1"]), (1, q["y0"], q["x0"], q["x1"]), (1, q["y1"], q["x0"], q["x1"])):
        m = (np.abs(N[:, 2]) < 0.45) & (np.abs(N[:, e]) > 0.7) & (np.abs(X[:, e] - a) < 0.15) & (X[:, 2] > H + 0.08) & (X[:, 2] < H + 0.5); u = np.unique(np.floor((X[m, 1 - e] - b0) / 0.1).astype(int)); n = max(1, int((b1 - b0) / 0.1)); L.append(float(((u >= 0) & (u < n)).sum() / n))
    return L
