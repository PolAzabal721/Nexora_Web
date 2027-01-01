"""(30 dic) Las vigas del techo. Una de cada diez casas de prueba las tiene (cinco de cincuenta y dos) y el techo salía liso; las grandes, a veces, como un «dintel» del color de la pared.
Si las hay lo dicen las fotos que miran al techo; dónde van, la altura de los puntos: una viga baja del yeso, y las viguetas, aunque solo asomen cuatro centímetros en la nube, se repiten a la misma distancia. El color, de la foto."""
import math
import numpy as np
from scipy import ndimage
from comun import CFG

P = 0.04
QUE = {"vigas": ["exposed dark wooden beams on a white ceiling", "a wooden beam across a white ceiling", "an old cottage ceiling with timber beams"],
       "liso": ["a plain white ceiling", "a white ceiling with a lamp", "a ceiling with recessed spotlights", "a white ceiling with crown moulding"], "tablas": ["a ceiling covered with wooden planks"],
       "otro": ["a wall", "a wardrobe", "a curtain rail", "a bookshelf"]}


def vistas(cams, B, H, n=4):
    """las fotos donde más techo sale, recortadas a él → [(cámara, recorte)]"""
    Q = np.array([[x, y, H] for x in np.linspace(B["x0"] + .2, B["x1"] - .2, 14) for y in np.linspace(B["y0"] + .2, B["y1"] - .2, 14)]); R, out = [], []
    for i, c in enumerate(cams):
        u, v, z = c.proyectar(Q); ok = (z > .3) & (u > 0) & (u < c.w) & (v > 0) & (v < c.h)
        if ok.sum() < 8: continue
        R.append((np.ptp(u[ok]) * np.ptp(v[ok]) / (c.w * c.h), i, (max(0, int(u[ok].min()) - 20), max(0, int(v[ok].min()) - 20), min(c.w, int(u[ok].max()) + 20), min(c.h, int(v[ok].max()) + 20))))
    for a, i, r in sorted(R, reverse=True):
        if a > .12 and all(abs(i - j) > 7 for j, _ in out): out.append((i, r))
        if len(out) == n: break
    return [(cams[i], r) for i, r in out]


def hay(cams, B, H):
    """probabilidad media de que el techo lleve vigas (0,77 o más en las cinco que las tienen; 0,37 la que más de las otras)"""
    import plantas, verificador
    from PIL import Image
    F = []
    for c, r in vistas(cams, B, H): F.append(Image.fromarray(c.imagen()).crop(r)); c.libre()
    return float(np.mean([plantas._notas(verificador._siglip(), [f], QUE)["vigas"] for f in F])) if F else 0.0


def no_es_inclinado(ti, nota):
    """un trozo pequeño (menos de un cuarto de lo plano) y poco inclinado (16° o menos), en una casa con vigas, es una viga y no un tejado. nota: se pregunta a las fotos solo si hace falta"""
    P = ti.get("planos") or []; inc = [p for p in P if p["grados"] > 5]; pl = sum(p["area"] for p in P if p["grados"] <= 5)
    return bool(inc) and max(p["grados"] for p in inc) <= 16 and sum(p["area"] for p in inc) < 0.25 * pl and nota() >= 0.60


def alturas(X, N, B, H, dentro=None):
    """mapa de alturas de lo que mira hacia abajo cerca del techo (x, y); sin puntos, nan"""
    nx, ny = int((B["x1"] - B["x0"]) / P) + 1, int((B["y1"] - B["y0"]) / P) + 1; m = (N[:, 2] < -.75) & (X[:, 2] > H - .5) & (X[:, 2] < H + .12); i, j = ((X[m, 0] - B["x0"]) / P).astype(int), ((X[m, 1] - B["y0"]) / P).astype(int); ok = (i >= 0) & (i < nx) & (j >= 0) & (j < ny); S, K = np.zeros((nx, ny)), np.zeros((nx, ny)); np.add.at(S, (i[ok], j[ok]), X[m, 2][ok]); np.add.at(K, (i[ok], j[ok]), 1)
    A = np.where(K > 0, S / np.maximum(K, 1), np.nan)
    if dentro is not None: A[~dentro] = np.nan
    return A


def _hondo(A, metros=1.0):
    """cuánto baja cada punto respecto al yeso de los lados (a lo largo del segundo eje va la viga)"""
    F = np.where(np.isnan(A), -9.0, A); k = max(3, int(metros / P) | 1); y = np.full_like(A, np.nan)
    for i in range(A.shape[0]):
        a, b = max(0, i - k // 2), min(A.shape[0], i + k // 2 + 1); Z = np.sort(F[a:b], 0); n = (Z > -5).sum(0); q = np.clip(Z.shape[0] - 1 - (0.25 * n).astype(int), 0, Z.shape[0] - 1); y[i] = np.where(n >= 3, Z[q, np.arange(A.shape[1])], np.nan)
    return y - A


def grandes(A, minimo=0.055):
    """vigas a lo largo del segundo eje → [(i0, i1, j0, j1, altura)] en celdas"""
    D = _hondo(A); M = np.nan_to_num(D, nan=0.0) > minimo; M = ndimage.binary_closing(np.pad(M, 12), np.ones((1, 15)))[12:-12, 12:-12]; M = ndimage.binary_opening(M, np.ones((1, 10))); L, n = ndimage.label(M, np.ones((3, 3))); R = []
    for k, s in enumerate(ndimage.find_objects(L), 1):
        Z = L[s] == k; la = Z.shape[1] * P
        if la < 0.8: continue
        c = Z.sum(0); an = float(np.median(c[c > 0])) * P; i_ = np.array([np.mean(np.where(Z[:, j])[0]) if c[j] else np.nan for j in range(Z.shape[1])]); torc = float(np.nanpercentile(i_, 90) - np.nanpercentile(i_, 10)) * P
        if not 0.07 < an < 0.5 or la < 3 * an or (c > 0).mean() < 0.6 or torc > 0.16: continue
        m = float(np.nanmedian(i_)) + s[0].start + 0.5; w = max(0.10, an) / P; q = np.nanmedian(A[s][Z & ~np.isnan(A[s])]) if (Z & ~np.isnan(A[s])).any() else np.nan
        if np.isnan(q): continue
        R.append([m - w / 2, m + w / 2, s[1].start, s[1].stop, float(q)])
    R.sort(key=lambda r: r[2] - r[3]); F = []
    for r in R:                                                               # dos trozos de la misma viga
        q = next((f for f in F if abs((f[0] + f[1]) - (r[0] + r[1])) / 2 < 4 and abs(f[4] - r[4]) < 0.12), None)
        if q is None: F.append(r)
        else: q[2], q[3] = min(q[2], r[2]), max(q[3], r[3])
    return F


def viguetas(A, oscuro=None, dmin=0.24, dmax=0.95):
    """a lo largo del segundo eje; oscuro: mapa de lo oscuro que es cada punto en la foto (0-1) → dict(cada, primera, ancho, fuerza) en metros o None. Tienen que verse cuatro o más, a la misma distancia"""
    D = np.clip(np.nan_to_num(_hondo(A, 0.7), nan=np.nan), -0.03, 0.12); n = (~np.isnan(D)).sum(1); v = n > max(8, 0.15 * A.shape[1]); q = np.where(v, np.nanmean(np.where(np.isnan(D), np.nan, D), 1), np.nan); S = [q]
    if oscuro is not None: k = (~np.isnan(oscuro)).sum(1) > max(8, 0.12 * A.shape[1]); S.append(np.where(k, np.nanmean(oscuro, 1), np.nan))
    me = None
    for t, s in enumerate(S):
        ok = ~np.isnan(s)
        if ok.sum() * P < 1.6: continue
        x = np.where(ok, s, 0.0); w = ndimage.gaussian_filter1d(ok.astype(float), 8); x = np.where(ok, x - ndimage.gaussian_filter1d(x, 8) / np.maximum(w, 1e-3), 0.0); e = float(np.sqrt((x ** 2).sum() / ok.sum()))
        if e < (0.006 if t == 0 else 0.05): continue
        for d in np.arange(dmin, dmax, 0.005):
            f = np.arange(len(x)) * P; z = np.exp(-2j * np.pi * f / d); c = (x * z)[ok].sum() / ok.sum(); h = abs((x * z ** 2)[ok].sum()) / ok.sum(); fu = 2 * (abs(c) ** 2 + h ** 2) / max(1e-9, e ** 2); vis = ok.sum() * P / d
            if h > 0.8 * abs(c): continue                                     # la mitad encaja mejor: es esa
            if vis >= 4 and (me is None or fu > me[0]): me = (float(fu), float(d), float((-np.angle(c) / (2 * np.pi)) % 1.0), t)
    if me is None or me[0] < 0.42: return None
    return dict(cada=me[1], primera=me[2] * me[1], fuerza=round(me[0], 2), por="altura" if me[3] == 0 else "color", ancho=float(np.clip(0.33 * me[1], 0.07, 0.15)))


def _recortar(r, R):
    """el trozo de rectángulo que cae dentro de la planta (R: rectángulos que la llenan) → [(x0, x1, y0, y1)], unidos a lo largo"""
    lx = r[1] - r[0] > r[3] - r[2]; m = (r[2] + r[3]) / 2 if lx else (r[0] + r[1]) / 2; T = []
    for x0, x1, y0, y1 in R:
        if lx and y0 - .02 <= m <= y1 + .02: a, b = max(r[0], x0), min(r[1], x1)
        elif not lx and x0 - .02 <= m <= x1 + .02: a, b = max(r[2], y0), min(r[3], y1)
        else: continue
        if b - a > 0.05: T.append([a, b])
    T.sort(); U = []
    for a, b in T:
        if U and a - U[-1][1] < 0.03: U[-1][1] = max(U[-1][1], b)
        else: U.append([a, b])
    return [(a, b, r[2], r[3]) if lx else (r[0], r[1], a, b) for a, b in U if b - a > 0.25]


def colores(im, li, px, V, B):
    """color de las vigas y del yeso en la foto enderezada (im: filas de arriba abajo = de y1 a y0)"""
    h = im.shape[0]; M = np.zeros(im.shape[:2], bool)
    for x0, x1, y0, y1 in V: M[max(0, int(h - (y1 - B["y0"]) * px)):max(0, int(h - (y0 - B["y0"]) * px)), max(0, int((x0 - B["x0"]) * px)):max(0, int((x1 - B["x0"]) * px))] = True
    a, b = im[M & li], im[~M & li]
    if len(a) < 200 or len(b) < 200: return None, None
    l = b.mean(1); return np.median(a, 0), np.median(b[l > np.percentile(l, 50)], 0)


def de_la_nube(V, X, C, H, minimo=60):
    """(1 ene) el color de cada viga, por los puntos que caen dentro de ella. En la foto enderezada a la altura del techo, una viga que cuelga medio metro queda corrida y se mide el yeso de al lado: ocho vigas casi negras salían blancas (41159828) → ([color o None], color del yeso o None)"""
    te = C[np.abs(X[:, 2] - H) < 0.05]; yeso = None
    if len(te) > 200: l = te.mean(1); yeso = np.median(te[l >= np.percentile(l, 50)], 0)
    S = []
    for v in V: m = (X[:, 0] > v["x0"] + .02) & (X[:, 0] < v["x1"] - .02) & (X[:, 1] > v["y0"] + .05) & (X[:, 1] < v["y1"] - .05) & (X[:, 2] > v["z0"] - .05) & (X[:, 2] < H - .07); S.append(np.median(C[m], 0) if m.sum() >= minimo else None)
    return S, yeso


def una_a_una(V, S, yeso, te, H=None):
    """qué vigas son de madera oscura y cuáles van pintadas; las que no se ven bien, como la mayoría (por metros). → cuántas de madera, o None si la nube no basta"""
    largo = lambda v: max(v["x1"] - v["x0"], v["y1"] - v["y0"]); J = [(v, s) for v, s in zip(V, S) if s is not None]
    if yeso is None or not J or sum(largo(v) for v, _ in J) < 1.5: return None
    k = float(np.clip(te.mean() / max(20.0, yeso.mean()), 0.6, 1.8)); osc = lambda s: s.mean() < 0.62 * yeso.mean(); D = [(v, s) for v, s in J if osc(s)]; mad = sum(largo(v) for v, _ in D) >= 0.5 * sum(largo(v) for v, _ in J); n = 0
    med = np.median([s for _, s in D], 0) if D else None
    for v, s in zip(V, S):
        if s is None and H is not None and H - v["z0"] < 0.16 and "madera" in v: n += v["madera"]; continue      # la que va pegada al techo se mide bien en la foto enderezada
        q = s if s is not None and osc(s) else med if s is None and mad else None
        if q is None: v.update(color=[int(x) for x in te], madera=False); continue
        c = [int(x) for x in np.clip(np.asarray(q) * k, 12, 235)]; v.update(color=c if c[0] > c[2] else [70, 52, 38], madera=True); n += 1
    return n


def poner(t, esc, cams, X, N, nota=None):
    """esc["vigas"]: [dict(x0, x1, y0, y1, z0, color, madera)] → cuántas"""
    import geometria as g, techos_bajos as tb
    B, H = esc["medidas"]["caja"], float(esc["medidas"]["alto"]); p = hay(cams, B, H) if nota is None else nota
    if p < 0.60: return 0
    mu = [(*w["a"], *w["b"]) for w in esc["paredes"]]; R = tb.planta_a_rects(mu) if mu else []; R = R or [(B["x0"], B["x1"], B["y0"], B["y1"])]; N = N / np.maximum(1e-6, np.linalg.norm(N, axis=1))[:, None]
    nx, ny = int((B["x1"] - B["x0"]) / P) + 1, int((B["y1"] - B["y0"]) / P) + 1; I, J = np.arange(nx) * P + B["x0"], np.arange(ny) * P + B["y0"]; de = np.zeros((nx, ny), bool)
    for x0, x1, y0, y1 in R: de |= ((I > x0 + .03) & (I < x1 - .03))[:, None] & ((J > y0 + .03) & (J < y1 - .03))[None]
    A = alturas(X, N, B, H, de); G = []; px = 100
    for eje in (0, 1):                                                        # 0: a lo largo de y; 1: a lo largo de x
        for i0, i1, j0, j1, z in grandes(A if eje == 0 else A.T):
            if z < H - .085: G.append((eje, i0, i1, j0, j1, z))
    for q in esc.get("techos_bajos") or []:                                   # los «dinteles» estrechos de una casa con vigas son vigas
        lx = q["x1"] - q["x0"] > q["y1"] - q["y0"]; an, la = sorted((q["x1"] - q["x0"], q["y1"] - q["y0"]))
        if an > 0.45 or la < 3 * an or q["z"] > H - .085: continue
        i0, i1, j0, j1 = ((q["y0"] - B["y0"]) / P, (q["y1"] - B["y0"]) / P, (q["x0"] - B["x0"]) / P, (q["x1"] - B["x0"]) / P) if lx else ((q["x0"] - B["x0"]) / P, (q["x1"] - B["x0"]) / P, (q["y0"] - B["y0"]) / P, (q["y1"] - B["y0"]) / P)
        if not any(e_ == int(lx) and min(i1, b_) - max(i0, a_) > -2 for e_, a_, b_, *_ in G): G.append((int(lx), i0, i1, int(j0), int(j1), q["z"]))
    lar = [sum((g_[4] - g_[3]) * P for g_ in G if g_[0] == e and (g_[2] - g_[1]) * P > .15) for e in (0, 1)]; cruz = None if max(lar) < 1.5 or min(lar) > 0.5 * max(lar) else int(np.argmin(lar))      # las viguetas van cruzadas a las grandes
    im, cob = g.textura_nitida(cams, np.array([B["x0"], B["y0"], H]), np.array([1., 0, 0]), np.array([0, 1., 0]), B["x1"] - B["x0"], B["y1"] - B["y0"], normal=np.array([0, 0, -1.]), px_m=px, max_cams=14); li = g.ULTIMA_MASCARA.copy() if cob else np.zeros(im.shape[:2], bool)
    f = im.astype(np.float32).mean(2)[::-1].T; q = li[::-1].T; cl = ndimage.maximum_filter(np.where(q, ndimage.uniform_filter(f, 9), 0), 90) + 5; O = np.where(q, 1 - np.clip(f / cl, 0, 1), np.nan); s = P * px; ii, jj = (np.minimum((np.arange(n) * s).astype(int), m - 1) for n, m in ((nx, O.shape[0]), (ny, O.shape[1]))); O = O[np.ix_(ii, jj)]; O[~de] = np.nan
    A2, O2 = A.copy(), O.copy()
    for eje, i0, i1, j0, j1, z in G:                                          # sin las grandes
        s_ = slice(max(0, int(i0) - 2), int(i1) + 3), slice(j0, j1)
        for M in (A2, O2): (M if eje == 0 else M.T)[s_] = np.nan
    C = [(viguetas(A2 if e == 0 else A2.T, O2 if e == 0 else O2.T), e) for e in (0, 1) if cruz in (None, e)]; C = [c for c in C if c[0]]; V = []; vg = max(C, key=lambda c: c[0]["fuerza"], default=None)
    if vg:                                                                    # las que van como las viguetas y no son más gordas, ya están contadas
        d, e = vg; G = [r for r in G if r[0] != e or (r[2] - r[1]) * P > 1.5 * d["ancho"] and r[5] < H - 0.20]
    for eje, i0, i1, j0, j1, z in G:
        a0, a1 = (B["x0"], B["y0"]) if eje == 0 else (B["y0"], B["x0"]); M = A if eje == 0 else A.T; D = _hondo(M); c = slice(max(0, int(i0)), max(1, int(math.ceil(i1))))
        for paso, k in ((-1, j0 - 1), (1, j1)):                               # hasta la pared, mientras no se vea el yeso
            while 0 <= k < M.shape[1] and not np.nanmean(np.r_[0.0 if np.isnan(D[c, k]).all() else np.nan, D[c, k] < 0.03]) > 0.7: k += paso
            if paso < 0: j0 = k + 1
            else: j1 = k
        r = (a0 + i0 * P, a0 + i1 * P, a1 + j0 * P - .05, a1 + j1 * P + .05); r = r if eje == 0 else (r[2], r[3], r[0], r[1])
        V += [dict(zip(("x0", "x1", "y0", "y1"), (round(float(v), 3) for v in q)), z0=round(min(z, H - .10), 3), grande=True) for q in _recortar(r, R)]
    if vg:
        d, e = vg; a0, a1 = (B["x0"], B["x1"]) if e == 0 else (B["y0"], B["y1"])
        for u in np.arange(a0 + d["primera"], a1, d["cada"]):
            w = d["ancho"] / 2; r = (u - w, u + w, B["y0"], B["y1"]) if e == 0 else (B["x0"], B["x1"], u - w, u + w); V += [dict(zip(("x0", "x1", "y0", "y1"), (round(float(v), 3) for v in q)), z0=round(H - .09, 3), grande=False) for q in _recortar(r, R)]
    if not V: t.log(f"techo con vigas ({p:.2f}), pero no se sabe dónde van"); return 0
    a, b = colores(im, li, px, [(v["x0"], v["x1"], v["y0"], v["y1"]) for v in V], B); te = np.array(esc["techo"].get("color_liso") or [230, 228, 222], float); mad = False
    if a is not None: k = float(np.clip(te.mean() / max(20.0, b.mean()), 0.6, 1.8)); mad = a.mean() < 0.72 * b.mean()
    co = [int(v) for v in np.clip(a * k, 12, 235)] if mad else [int(v) for v in te]
    if mad and not co[0] > co[2]: co = [70, 52, 38]
    for v in V: v.update(color=co, madera=bool(mad))
    from comun import CFG
    if CFG.get("vigas_de_la_nube", True):
        try:
            C_ = np.load(t.ruta("nube.npz"))["rgb"].astype(float); n_ = una_a_una(V, *de_la_nube(V, X, C_, H), te, H) if len(C_) == len(X) else None
            if n_ is not None: mad = n_ > 0; co = next((v["color"] for v in V if v["madera"]), [int(v) for v in te]); t.log(f"vigas, por sus puntos: {n_} de {len(V)} de madera {co if mad else ''}")
        except Exception as e_: t.log(f"color de las vigas: {type(e_).__name__} {e_}")
    pi = lambda q: sum(max(0.0, min(q["x1"], v["x1"] + .06) - max(q["x0"], v["x0"] - .06)) * max(0.0, min(q["y1"], v["y1"] + .06) - max(q["y0"], v["y0"] - .06)) for v in V) / max(1e-6, (q["x1"] - q["x0"]) * (q["y1"] - q["y0"])); viejos = esc.get("techos_bajos") or []; esc["techos_bajos"] = [q for q in viejos if min(q["x1"] - q["x0"], q["y1"] - q["y0"]) > 0.55 or pi(q) < 0.4]
    esc["vigas"] = V; n = sum(v["grande"] for v in V)
    t.log(f"techo con vigas ({p:.2f}): {n} grandes" + (f" y viguetas cada {100 * vg[0]['cada']:.0f} cm (por {vg[0]['por']}, {vg[0]['fuerza']})" if vg else "") + f", {'de madera' if mad else 'pintadas como el techo'} {co}" + (f"; {len(viejos) - len(esc['techos_bajos'])} «dinteles» eran vigas" if len(viejos) > len(esc["techos_bajos"]) else "")); return len(V)
