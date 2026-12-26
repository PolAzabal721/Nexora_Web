"""(24 dic) Los cuadros, como son: se busca su borde exacto en la foto (aunque salga algo torcido), se endereza, y se separa el marco de la lámina.
El marco se dibuja de verdad, con su ancho y su color (dorado, negro, madera…); antes la foto llevaba ya su marco y encima se le ponía otro.
Y si es un espejo (lo dice el detector y lo que se ve dentro cambia al moverse la cámara), se pone un espejo."""
import math, numpy as np
from PIL import Image
from scipy import ndimage
from alfombras import _lab
from comun import CFG


def _linea(G, F, lado, busca, tramo, n=48):
    """el borde del cuadro por ese lado: por fuera es pared (F = 0) y por dentro ya no (F = 1); G = cuánto cambia el color justo ahí, para afinar. lado: «izq», «der», «arr», «aba»;
    busca: (desde, hasta) contando desde el borde de la imagen hacia dentro; tramo: (a, b) a lo largo → (posición al principio del tramo, al final, nota) o None"""
    gira = lambda M: {"izq": M, "der": M[:, ::-1], "arr": M.T, "aba": M[::-1].T}[lado]; G, F = gira(G), gira(F); h, w = G.shape; a, b = tramo; y = np.linspace(a, b, n).astype(int).clip(0, h - 1); lo, hi = max(2, busca[0]), min(w - 6, busca[1]); inc = max(2, int(0.07 * (b - a)))
    if hi - lo < 3 or b - a < 12: return None
    f = F[y].astype(np.float32); g = G[y]; g = g / max(2.0, float(np.percentile(g, 98))); C = np.hstack([np.zeros((n, 1), np.float32), f.cumsum(1)])                       # medias rápidas por filas
    x0 = np.arange(lo, hi); D = np.unique(np.r_[np.arange(-inc, inc + 1, max(1, inc // 9)), 0]); P = np.clip(np.round(x0[:, None, None] + D[None, :, None] * np.linspace(0, 1, n)[None, None]).astype(int), 2, w - 6); I = np.arange(n)[None, None]
    fuera = (C[I, P - 1] - C[I, np.maximum(0, P - 9)]) / np.maximum(1, P - 1 - np.maximum(0, P - 9)); den = (C[I, P + 5] - C[I, P + 1]) / 4                          # tira de fuera (8 puntos) y de dentro (4)
    s = np.minimum(den - fuera, 0.9).mean(2) + 0.35 * np.minimum(np.maximum(g[I, P], np.maximum(g[I, P - 1], g[I, P + 1])), 1).mean(2) - 0.004 * np.abs(D)[None] / inc * 5; i, j = np.unravel_index(int(s.argmax()), s.shape)
    return (float(x0[i]), float(x0[i] + D[j]), float(s[i, j])) if (den - fuera)[i, j].mean() > 0.38 else None


def esquinas(im, px, m, vista=None):
    """im: trozo de pared enderezado con el cuadro y m metros de margen. → las cuatro esquinas del marco (arriba izq, arriba der, abajo der, abajo izq) en puntos, o None"""
    H, W = im.shape[:2]; k = int(m * px); L = _lab(im); a = ndimage.gaussian_filter(L, (1.4, 1.4, 0)); gx, gy = np.abs(ndimage.convolve1d(a, [1, 1, 0, -1, -1], axis=1)).max(2) / 2, np.abs(ndimage.convolve1d(a, [1, 1, 0, -1, -1], axis=0)).max(2) / 2; an, al = W - 2 * k, H - 2 * k
    if min(an, al) < 24: return None
    ani = np.ones((H, W), bool); ani[k:H - k, k:W - k] = False
    if vista is not None: ani &= vista
    if ani.sum() < 200: return None
    q = L[ani]; c = np.median(q, 0)
    for _ in range(4): d = np.abs(q - c) @ [0.6, 1.0, 1.0]; c = np.median(q[d <= max(6, np.percentile(d, 55))], 0)      # el color de la pared: el que más se repite alrededor
    dif = np.sqrt((0.55 * (a[..., 0] - c[0])) ** 2 + (a[..., 1] - c[1]) ** 2 + (a[..., 2] - c[2]) ** 2); ru = float(np.percentile(dif[ani], 50)); F = np.clip((dif - max(3.0, 1.5 * ru)) / 7.0, 0, 1)
    bh, bv = (0, k + int(0.16 * an)), (0, k + int(0.16 * al)); ty, tx = (k + int(0.10 * al), H - k - int(0.10 * al)), (k + int(0.10 * an), W - k - int(0.10 * an))
    I, D_, A, B = _linea(gx, F, "izq", bh, ty), _linea(gx, F, "der", bh, ty), _linea(gy, F, "arr", bv, tx), _linea(gy, F, "aba", bv, tx)
    if any(q is None for q in (I, D_, A, B)): return None
    vert = lambda q, der: ((W - 1 - q[0], ty[0]), (W - 1 - q[1], ty[1])) if der else ((q[0], ty[0]), (q[1], ty[1])); hori = lambda q, aba: ((tx[0], H - 1 - q[0]), (tx[1], H - 1 - q[1])) if aba else ((tx[0], q[0]), (tx[1], q[1]))

    def corte(p, q):
        (x1, y1), (x2, y2), (x3, y3), (x4, y4) = *p, *q; d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4); a_, b_ = x1 * y2 - y1 * x2, x3 * y4 - y3 * x4; return ((a_ * (x3 - x4) - (x1 - x2) * b_) / d, (a_ * (y3 - y4) - (y1 - y2) * b_) / d) if abs(d) > 1e-6 else (1e9, 1e9)
    i, d, ar, ab = vert(I, False), vert(D_, True), hori(A, False), hori(B, True); E = np.array([corte(i, ar), corte(d, ar), corte(d, ab), corte(i, ab)])
    if (E < -3).any() or (E[:, 0] > W + 3).any() or (E[:, 1] > H + 3).any(): return None
    l = [np.hypot(*(E[(j + 1) % 4] - E[j])) for j in range(4)]
    if min(l) < 20 or not 0.88 < l[0] / l[2] < 1.14 or not 0.88 < l[1] / l[3] < 1.14 or not 0.72 < (l[0] + l[2]) / 2 / an < 1.3 or not 0.72 < (l[1] + l[3]) / 2 / al < 1.3: return None
    return E


def enderezar(im, E):
    w, h = int(round((np.hypot(*(E[1] - E[0])) + np.hypot(*(E[2] - E[3]))) / 2)), int(round((np.hypot(*(E[3] - E[0])) + np.hypot(*(E[2] - E[1]))) / 2)); O = np.array([(0, 0), (w, 0), (w, h), (0, h)], float); A, b = [], []
    for (x, y), (u, v) in zip(O, E): A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]; b += [u, v]
    c = np.linalg.solve(np.array(A), np.array(b)); return np.asarray(Image.fromarray(im).transform((w, h), Image.PERSPECTIVE, tuple(c), Image.BICUBIC))


def marco(im, px):
    """im: el cuadro ya enderezado y justo por su borde. → dict(ancho (m), color, metal, relieve) del marco, o None si no lleva (un lienzo)"""
    h, w = im.shape[:2]; L = _lab(im); T = min(int(0.13 * px), int(0.24 * min(h, w)))
    if T < 6: return None
    def lados(d): m_ = d + 2; return L[m_:h - m_, d], L[m_:h - m_, w - 1 - d], L[d, m_:w - m_], L[h - 1 - d, m_:w - m_]
    P = np.array([[np.median(q, 0) for q in lados(d)] for d in range(T)]); V = np.array([[np.median(np.abs(q - np.median(q, 0)).max(1)) for q in lados(d)] for d in range(T)]); R = np.median(P, 1)          # color de cada anillo, y cuánto cambia a lo largo
    e = max(2, int(0.004 * px)); f0 = np.median(R[e:max(e + 2, int(0.010 * px))], 0); cr = float(np.hypot(*f0[1:])); esc_ = None
    S = np.zeros((T, 4))
    for d in range(3, T - 3): S[d] = np.abs(P[d + 2] - P[d - 2]).max(1)       # salto de color al pasar por ahí, en cada lado
    S = ndimage.maximum_filter1d(S, 5, axis=0); s = np.sort(S, 1)[:, 1]; tope = max(7.0, 0.32 * s.max())
    for d in range(max(3, int(0.005 * px)), T - 4):
        if s[d] < tope or s[d] < s[max(0, d - 2):d + 3].max(): continue
        den = np.median(R[d + 3:d + 3 + max(4, int(0.012 * px))], 0) if d + 5 < T else R[-1]; c2 = float(np.hypot(*den[1:]))
        if cr > 17: otro = c2 < 0.55 * cr or float(f0[1:] @ den[1:]) / max(1e-3, cr * c2) < 0.8          # dorado o madera: mientras siga el mismo tono (claro u oscuro), son molduras del marco
        else: otro = abs(den[0] - f0[0]) > 16 or np.abs(den[1:] - f0[1:]).max() > 9
        if otro: esc_ = d; break
    if esc_ is None or np.median(V[e:max(e + 1, esc_ - 1)]) > 13: return None                                # sin raya común en los cuatro lados, o cada punto de un color: es la propia lámina
    q = np.concatenate([np.concatenate([im[2:h - 2, d], im[2:h - 2, w - 1 - d], im[d, 2:w - 2], im[h - 1 - d, 2:w - 2]]) for d in range(e, max(e + 1, esc_ - 2))]).astype(float); l = q.mean(1); col = np.median(q[(l >= np.percentile(l, 40)) & (l <= np.percentile(l, 90))], 0); la = _lab(col[None, None])[0, 0]
    oro = la[1] > -3 and la[2] > 24 and 35 < la[0] < 85 and float(np.percentile(R[e:esc_, 0], 90) - np.percentile(R[e:esc_, 0], 10)) > 7   # amarillo y con brillos: metal
    return dict(ancho=float(np.clip(esc_ / px, 0.008, 0.13)), color=[int(v) for v in col], metal=bool(oro), relieve=float(np.percentile(R[e:max(e + 2, esc_), 0], 90) - np.percentile(R[e:max(e + 2, esc_), 0], 10)))


def separar(im, px, m, vista=None):
    """→ dict(lamina (imagen), esquinas, marco, du0, du1, dz0, dz1) o None. Los d… dicen cuánto se mueve cada lado respecto a la caja del detector (metros)"""
    E = esquinas(im, px, m, vista)
    if E is None: return None
    R = enderezar(im, E); H, W = im.shape[:2]; k = m * px; x0, x1, y0, y1 = (E[0, 0] + E[3, 0]) / 2, (E[1, 0] + E[2, 0]) / 2, (E[0, 1] + E[1, 1]) / 2, (E[2, 1] + E[3, 1]) / 2; M = marco(R, px)
    d = int(round(M["ancho"] * px)) + 1 if M else 1; d = min(d, R.shape[0] // 3, R.shape[1] // 3)
    return dict(lamina=np.ascontiguousarray(R[d:-d, d:-d]), entero=R, marco=M, du0=(x0 - k) / px, du1=(x1 - (W - k)) / px, dz0=((H - k) - y1) / px, dz1=(k - y0) / px)


def como_la_pared(color, im, vista, px, m):
    """¿el «marco» es del color de la pared de alrededor?"""
    k = int(m * px * 0.6); a = np.ones(im.shape[:2], bool); a[k:-k, k:-k] = False; a &= vista
    if a.sum() < 100: return False
    c, w = _lab(np.array(color, float)[None, None])[0, 0], np.median(_lab(im)[a], 0); return float(np.abs(c - w) @ [0.5, 1.0, 1.0]) < 13


def a_juego(L):
    """dos cuadros parecidos de tamaño y con el marco del mismo tono (dorado con dorado) llevan el mismo marco: el del que se vio con más brillo"""
    F = [c for c in L if c.get("marco") and c.get("marco_ancho", 0) >= 0.025]; t = lambda c: np.array(c["marco"], float) / max(1.0, sum(c["marco"]))
    for c in F:
        q = max((q for q in F if q is not c and abs(q["marco_ancho"] - c["marco_ancho"]) < 0.02 and np.abs(t(q) - t(c)).max() < 0.05 and abs((q["z1"] - q["z0"]) - (c["z1"] - c["z0"])) < 0.12 and abs((q["u1"] - q["u0"]) - (c["u1"] - c["u0"])) < 0.12), key=lambda q: (bool(q.get("marco_metal")), max(q["marco"]) - min(q["marco"])), default=None)
        if q and (q.get("marco_metal") and not c.get("marco_metal") or bool(q.get("marco_metal")) == bool(c.get("marco_metal")) and max(q["marco"]) - min(q["marco"]) > max(c["marco"]) - min(c["marco"])): c["marco"] = list(q["marco"]); c["marco_metal"] = q.get("marco_metal"); c["marco_ancho"] = q["marco_ancho"]


def cambia(cams, origen, eu, up, an, al, normal, px=90):
    """¿lo de dentro cambia de una foto a otra? Parecido medio entre fotos hechas desde sitios distintos: un cuadro da casi 1; un espejo, poco o nada. → (parecido, fotos)"""
    import geometria as g
    I = []; C = np.array(origen) + np.array(eu) * an / 2 + np.array(up) * al / 2
    for c in sorted(cams, key=lambda c: np.linalg.norm(c.C - C) + 3 * (abs((c.C - C) @ normal) / max(1e-6, np.linalg.norm(c.C - C)) < 0.45)):
        if (c.C - C) @ normal < 0.25 or any(np.linalg.norm(c.C - d.C) < 0.35 for d, _ in I): continue
        im, cob = g.textura_nitida([c], np.array(origen), eu, up, an, al, normal=normal, px_m=px, max_cams=1); v = g.ULTIMA_MASCARA
        if cob < 0.85: continue
        I.append((c, ndimage.gaussian_filter(np.asarray(im).astype(np.float32).mean(2), 1.5)))
        if len(I) == 5: break
    N = [np.corrcoef(I[a][1].ravel(), I[b][1].ravel())[0, 1] for a in range(len(I)) for b in range(a) if I[a][1].std() > 2 and I[b][1].std() > 2]
    return (float(np.median(N)) if N else None), len(I)


def anillo(im, vista, px, margen):
    """(24 dic) de qué color sale la pared justo alrededor del cuadro, en esa misma foto → color o None"""
    h, w = im.shape[:2]; k = max(3, int(0.6 * margen * px)); m = np.zeros((h, w), bool); m[:k] = m[-k:] = True; m[:, :k] = m[:, -k:] = True; m &= vista
    if m.sum() < 0.25 * 2 * k * (h + w): return None
    q = np.asarray(im)[m].astype(float); c = np.median(q, 0); z = np.abs(q - c).max(1) < 0.22 * max(40.0, c.max())
    return [float(v) for v in np.median(q[z], 0)] if z.mean() > 0.5 else None


def con_luz(im, ganancia):
    """la lámina, llevada a la luz de la pared ya medida (lo muy claro se aprieta en vez de quemarse)"""
    x = np.asarray(im, np.float32) / 255; x = np.where(x > 0.04045, ((x + 0.055) / 1.055) ** 2.4, x / 12.92) * np.asarray(ganancia, np.float32); x = np.where(x > 0.75, 0.75 + 0.25 * (1 - np.exp(-(x - 0.75) / 0.25)), x)
    return (255 * np.clip(np.where(x > 0.0031308, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - 0.055, 12.92 * x), 0, 1)).round().astype(np.uint8)


def a_la_luz(paredes, ruta):
    """(24 dic) un cuadro fotografiado a contraluz salía pardo sobre una pared ya blanca: lo que haya que aclarar la pared de alrededor en esa foto, se aclara también el cuadro. ruta(nombre) → archivo de su lámina"""
    n = 0; lin = lambda c: np.array([((v / 255 + 0.055) / 1.055) ** 2.4 if v > 10.3 else v / 255 / 12.92 for v in np.maximum(np.asarray(c, float), 3)])
    for w in paredes:
        for c in w.get("cuadros") or []:
            a = c.pop("_anillo", None)
            if not a or not w.get("color_liso") or w.get("pieza") or w.get("franja") and (c["z0"] + c["z1"]) / 2 > w["franja"]["z"]: continue
            g_ = lin(w["color_liso"]) / lin(a); g_ = np.maximum(g_ / max(1.0, g_.max() / 6.0), 0.45)      # si hay que aclarar demasiado, se aclara menos pero sin perder el tono
            if np.abs(np.log(g_)).max() < 0.12: continue
            f = ruta(c["textura"]); Image.fromarray(con_luz(np.asarray(Image.open(f).convert("RGB")), g_)).save(f, quality=94); n += 1
            if c.get("marco") and max(c["marco"]) > 60: c["marco"] = [int(v) for v in con_luz(np.array([[c["marco"]]], np.uint8), g_)[0, 0]]
    return n


def aro(im, px, m, vista=None):
    """(25 dic) el aro de un espejo redondo. im: el trozo de pared enderezado, con m metros de margen. Se mira el color por anillos, de fuera adentro: pared, aro y cristal → dict(ancho (m), color, r (m)) o None"""
    a = im.astype(np.float32); h, w = a.shape[:2]; R = (min(h, w) / 2 - m * px); yy, xx = np.mgrid[0:h, 0:w]; d = np.hypot(xx - w / 2 + 0.5, yy - h / 2 + 0.5)
    if R < 0.08 * px: return None
    ok = np.ones((h, w), bool) if vista is None else vista; P = 0.008 * px; L = []
    for r in np.arange(R + 0.8 * m * px, 0.35 * R, -P):
        q = ok & (np.abs(d - r) < P / 2 + 0.5); L.append((r, np.median(a[q], 0) if q.sum() > 24 else np.full(3, np.nan)))
    C = np.array([c for _, c in L]); r = np.array([x for x, _ in L]); n_ = np.isfinite(C).all(1)
    if n_.sum() < 8: return None
    fu = np.median(C[n_][:max(2, int(0.35 * m * px / P))], 0); dif = np.abs(C - fu).mean(1); i = next((k for k in range(1, len(r) - 2) if n_[k] and dif[k] > 14 and dif[k + 1] > 14), None)
    if i is None: return None
    co = np.median(C[i + 1:i + 3], 0); j = next((k for k in range(i + 2, len(r)) if n_[k] and np.abs(C[k] - co).mean() > 20), None)
    if j is None: return None
    an = float((r[i] - r[j]) / px); return dict(ancho=an, color=[int(v) for v in np.median(C[i + 1:max(i + 2, j)], 0)], r=float(r[i] / px + 0.004)) if 0.012 < an < 0.16 else None


def cantos(im, vista, px, m, tope=0.16, dz=0.009):
    """a cada lado del recuadro (im lo coge con m metros de margen), las rayas rectas que recorren el lado entero → {lado: [(d, fuerza, color de fuera, color de dentro)]}, d en metros desde el recuadro, hacia fuera"""
    a = np.asarray(im).astype(np.float32); h, w = vista.shape; M = int(m * px); H, W = h - 2 * M, w - 2 * M; R = {}; n = max(2, int(dz * px))
    for lado in ("iz", "de", "ar", "ab"):
        ve = lado in ("iz", "de"); q, v = (a, vista) if ve else (a.transpose(1, 0, 2), vista.T); L, N = (H, W) if ve else (W, H); e = M if lado in ("iz", "ar") else M + N; s = -1 if lado in ("iz", "ar") else 1; f0, f1 = M + int(0.14 * L), M + int(0.86 * L); D = np.arange(-int(min(tope * px, 0.36 * N)), M - n - 1); G = []
        for d in D:
            x1, x0 = e + s * (d + n), e + s * (d - n)                         # fuera y dentro de la raya
            if not (0 <= x1 < q.shape[1] and 0 <= x0 < q.shape[1]): G.append((0.0, 0.0)); continue
            b = v[f0:f1, x0] & v[f0:f1, x1]
            if b.mean() < 0.40: G.append((0.0, 0.0)); continue
            z = q[f0:f1, x0][b] - q[f0:f1, x1][b]; md = np.median(z, 0); k = int(np.abs(md).argmax()); G.append((float(abs(md[k])), float((np.sign(z[:, k]) == np.sign(md[k])).mean())))
        E = np.array([g_ * max(0.0, (c - 0.5) / 0.5) for g_, c in G]); C = []
        for i in range(2, len(E) - 2):
            if E[i] > 9 and G[i][1] > 0.74 and E[i] >= E[max(0, i - n):i + n + 1].max():
                d = D[i]; cl = lambda x: np.median(q[f0:f1, x][v[f0:f1, x]], 0) if 0 <= x < q.shape[1] and v[f0:f1, x].any() else np.full(3, np.nan); C.append((d / px, float(E[i]), cl(e + s * (d + n + 1)), cl(e + s * (d - n - 1))))
        R[lado] = C
    return R


def marco_por_fuera(im, vista, px, m, ancho=(0.014, 0.18), minimo=4.5):
    """(25 dic) a diez de dieciséis espejos no se les encontraba el marco: el recuadro cogía a veces el cristal, a veces el marco entero, y a veces iba corrido. Se buscan a cada lado las dos rayas rectas (la de fuera y la del cristal) y el ancho en el que coinciden los lados
    → dict(du0, du1, dz0, dz1, ancho, color, nota): lo que hay que mover cada lado para que el recuadro coja el marco entero; o None"""
    C = cantos(im, vista, px, m); me = None
    if sum(bool(c) for c in C.values()) < 2: return None
    An = sorted({round(a[0] - b[0], 3) for c in C.values() for a in c for b in c if ancho[0] <= a[0] - b[0] <= ancho[1]}); dif = lambda x, y: float(np.abs(np.log(np.asarray(x) + 15) - np.log(np.asarray(y) + 15)).max())
    for W in An:
        P = {}; n = 0.0
        for lado, c in C.items():
            K = [(min(a[1], 60) ** 0.5 + min(b[1], 60) ** 0.5 - 60 * abs(a[0] - b[0] - W) - 9 * abs(a[0] if a[0] > 0 else 0.6 * a[0]), a, b) for a in c for b in c if abs(a[0] - b[0] - W) < max(0.009, 0.16 * W)]
            if K: k = max(K, key=lambda q: q[0]); P[lado] = k; n += max(0.0, k[0]) / 6.0
        if len(P) < 2: continue
        F = {l: np.nanmedian(np.array([k[1][3], k[2][2]]), 0) for l, k in P.items()}; F = {l: f for l, f in F.items() if np.isfinite(f).all()}
        if len(F) < 2: continue
        f = np.median(np.array(list(F.values())), 0); B = [l for l in F if dif(F[l], f) < 0.55]
        if len(B) < 2: continue
        n = sum(max(0.0, P[l][0]) / 6.0 for l in B) - 0.8 * float(np.mean([dif(F[l], f) for l in B])); op = {"iz": "de", "de": "iz", "ar": "ab", "ab": "ar"}; n += 0.3 * any(op[l] in B for l in B)
        u_, co_ = [], []
        for l in B:                                                           # entre las dos rayas tiene que haber una sola cosa (madera, dorado), no media pared ni medio reflejo
            q, v = (np.asarray(im), vista) if l in ("iz", "de") else (np.asarray(im).transpose(1, 0, 2), vista.T); M, h, w = int(m * px), *v.shape; e, s_ = (M, -1) if l in ("iz", "ar") else (w - M, 1); x = sorted((e + s_ * P[l][1][0] * px, e + s_ * P[l][2][0] * px)); f0, f1 = M + int(0.14 * (h - 2 * M)), M + int(0.86 * (h - 2 * M)); x0, x1 = int(x[0] + 2), int(x[1] - 1)
            if x1 <= x0: continue
            z, k_ = np.log(q[f0:f1, max(0, x0):x1].astype(np.float32) + 15), v[f0:f1, max(0, x0):x1]
            if k_.sum() > 30: z = z[k_]; co_.append(np.exp(np.median(z, 0)) - 15); u_.append(float(np.median(np.abs(z - np.median(z, 0)).max(1))))
        if co_ and sum(np.isfinite(P[l][1][2]).all() and dif(P[l][1][2], np.median(np.array(co_), 0)) > 0.22 for l in B) < 2: continue      # del color de la pared: es la pared, no un marco
        n += 11 * W - 7 * max(0.0, (max(u_) if u_ else 0.3) - 0.10)
        if CFG.get("_ver_marcos"): print(f"     {W:.3f} nota {n:.2f} lados {sorted(B)} parejo {np.round(u_, 2).tolist()}")
        if me is None or n > me[0]: me = (n, W, P, B, np.median(np.array(co_), 0) if co_ else f)
    if me is None or me[0] < minimo or len(me[3]) < 3: return None
    n, W, P, B, f = me; fu = [P[l][1][0] for l in B]; d = lambda l: float(P[l][1][0] if l in B else np.clip(np.median(fu), -0.02, 0.2))
    return dict(du0=-d("iz"), du1=d("de"), dz1=d("ar"), dz0=-d("ab"), ancho=round(float(W), 3), color=[int(x) for x in f], nota=round(float(n), 2), lados=sorted(B))
