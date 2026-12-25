"""(24 dic) Cómo es cada puerta: lisa, de plafones, con cristales arriba o toda de cristal; de qué lado y de qué clase es la manilla; y su color, sin contar los cristales."""
import numpy as np
from PIL import Image

ESTILOS = {"lisa": ["a plain flat interior door", "a flush wooden door"], "plafones": ["an interior door with raised panels", "a white six panel door"], "media": ["a door with frosted glass panes in its upper half", "an interior door with glass panels"], "cristalera": ["a full length glass door", "a glass patio door"], "lamas": ["a louvered wooden door with horizontal slats", "a slatted shutter door"]}


def parecido(im, textos):
    """→ (nombre, seguridad): a cuál de esas cosas se parece más"""
    import torch, verificador
    M = verificador._siglip(); K = [(k, x) for k, L in textos.items() for x in L]; x = M["sp"](text=[f"This is a photo of {q}." for _, q in K], return_tensors="pt", padding="max_length", max_length=64)["input_ids"].to(M["sdev"])
    with torch.no_grad(): z = M["sm"](input_ids=x, **M["sp"](images=[Image.fromarray(np.ascontiguousarray(im))], return_tensors="pt").to(M["sdev"])).logits_per_image[0].cpu().numpy().astype(float)
    p = np.exp(z - z.max()); p /= p.sum(); d = {}
    for (k, _), v in zip(K, p): d[k] = d.get(k, 0) + float(v)
    k = max(d, key=d.get); return k, d[k]


def estilo(im):
    """→ (nombre, seguridad) mirando la puerta enderezada"""
    return parecido(im, ESTILOS)


def manilla(im, W, H, detectar):
    """→ dict(lado: 0 izquierda o 1 derecha, z, tipo) o None"""
    me = None
    for _, s, u0, u1, v0, v1 in detectar(Image.fromarray(im), ("door handle. door knob.",)):
        an, al = (u1 - u0) * W, (v1 - v0) * H; u, z = (u0 + u1) / 2, (v0 + v1) / 2 * H
        if s < 0.25 or an > 0.24 or al > 0.32 or not 0.75 < z < 1.35 or 0.28 < u < 0.72: continue
        if me is None or s > me[0]: me = (s, dict(lado=int(u > 0.5), z=round(float(z), 3), tipo="palanca" if an > 1.35 * al or al > 0.13 else "pomo"), (u0, u1, v0, v1))
    if me is None: return None
    try:                                                                      # pomo o palanca: visto de lado el recuadro engaña, se mira de cerca
        h, w = im.shape[:2]; u0, u1, v0, v1 = me[2]; r = 0.9 * max((u1 - u0) * w, (v1 - v0) * h); cx, cy = (u0 + u1) / 2 * w, (1 - (v0 + v1) / 2) * h; z_ = im[int(max(0, cy - r)):int(cy + r) + 1, int(max(0, cx - r)):int(cx + r) + 1]; k, s_ = parecido(z_, {"pomo": ["a round door knob"], "palanca": ["a lever door handle", "a long door pull handle"]})
        if s_ > 0.65: me[1]["tipo"] = k
    except Exception: pass
    return me[1]


def color(im, vista, est):
    """el de la hoja: con cristales arriba, solo la parte de abajo; toda de cristal, el de su marco"""
    h, w = im.shape[:2]; m = vista.copy()
    if est == "media": m[:int(0.55 * h)] = False
    if est == "cristalera": m[int(.1 * h):int(.93 * h), int(.16 * w):int(.84 * w)] = False
    q = np.asarray(im)[m].astype(float)
    if len(q) < 200: return None
    k = np.round(q / 18).astype(int); u, n = np.unique(k, axis=0, return_counts=True); z = np.abs(k - u[n.argmax()]).max(1) <= 1; c = np.median(q[z], 0)
    return [235, 233, 228] if c.min() > 116 and c.max() - c.min() < 0.27 * c.max() else [int(v) for v in c]      # casi todas las claras y sin color son blancas: la foto las coge en sombra


QUE_ES = {"puerta": ["a closed interior door", "a white panel door", "a closed wooden door with a handle", "an interior door with glass panes"], "abierta": ["an open doorway with a view into another room", "a kitchen seen through an open doorway", "a hallway seen through a door frame"], "pared": ["a plain empty wall", "a corner of a wall with a baseboard"], "armario": ["a wardrobe door", "kitchen cabinets"]}


def que_es(im):
    """(25 dic) ¿de verdad es una puerta cerrada? El hueco por el que se ve la cocina se dibujaba como una puerta de cristal, y un trozo de pared con su moldura, también. En nueve: las seis puertas, 0,47-0,99 de puerta y 0,02 de paso; los dos pasos, 0,97 y 0,99 → {clase: probabilidad}"""
    import plantas, verificador
    return plantas._notas(verificador._siglip(), [Image.fromarray(np.ascontiguousarray(im)).convert("RGB")], QUE_ES)


def _partir(A, r, px):
    """un cristal ancho que en realidad son dos con un listón en medio (a la sombra no se distingue por el color): la columna central, lisa de arriba abajo y distinta de los dos lados"""
    z0, z1, u0, u1 = r; an = u1 - u0
    if an < 0.40 * px: return [r]
    c = np.median(A[z0 + (z1 - z0) // 8:z1 - (z1 - z0) // 8, u0:u1], 0).mean(-1); s = A[z0 + (z1 - z0) // 8:z1 - (z1 - z0) // 8, u0:u1].mean(-1).std(0); me = None
    for g in range(int(0.025 * px), int(0.13 * px)):
        for a in range(int(0.36 * an), int(0.64 * an) - g):
            f = int(0.03 * px); d = c[a:a + g]
            if a - f < 0 or a + g + f > an: continue
            i, e = np.median(c[a - f:a]), np.median(c[a + g:a + g + f]); k = min(abs(np.median(d) - i), abs(np.median(d) - e)) - d.std() - 0.5 * float(np.median(s[a:a + g]))
            if (np.median(d) - i) * (np.median(d) - e) > 0 and (me is None or k > me[0]): me = (k, a, g)
    return [r] if me is None or me[0] < 0.12 else [(z0, z1, u0, u0 + me[1]), (z0, z1, u0 + me[1] + me[2], u1)]


def cristales(im, vista, px):
    """(25 dic) dónde está cada cristal de la puerta: lo que no tiene el color de la hoja (que se lee en sus dos largueros, a cada altura) y es un rectángulo. Las filas de una puerta son iguales: la que sale rota copia a las demás → [[u0, u1, z0, z1]] en metros"""
    from scipy import ndimage
    im = np.asarray(im); h, w = im.shape[:2]; W = w / px; A = np.log(im.astype(np.float32) + 12); b0, b1 = max(2, int(.035 * px)), max(4, int(.085 * px)); LR = []
    for a, b in ((b0, b1), (w - b1, w - b0)):
        ok = vista[:, a:b].mean(1) > 0.6
        if ok.sum() < 0.4 * h: LR.append(None); continue
        f = np.where(ok)[0]; m = np.median(A[:, a:b], 1); LR.append(ndimage.median_filter(np.stack([np.interp(np.arange(h), f, m[f, k]) for k in range(3)], 1), (int(.25 * px) | 1, 1)))
    if LR[0] is None and LR[1] is None: return []
    i_, d_ = (LR[0] if LR[0] is not None else LR[1]), (LR[1] if LR[1] is not None else LR[0]); t = np.linspace(0, 1, w)[None, :, None]; R = i_[:, None] * (1 - t) + d_[:, None] * t
    N = (np.abs(ndimage.uniform_filter(A, (3, 3, 0)) - R).max(-1) > .24) & vista; a, b = int(.03 * px), int(.02 * px); N = ndimage.binary_closing(ndimage.binary_opening(N, np.ones((a, a))), np.ones((b, b))); T = [_filas(A, N, px, e) for e in (0, max(1, int(.014 * px)))]
    return max(T, key=lambda q: (len(q), sum((z[1] - z[0]) * (z[3] - z[2]) for z in q)))


def _filas(A, N, px, e):
    """las manchas que son un rectángulo, por filas. e: cuánto se encogen antes de contarlas (un listón a medio ver juntaba tres cristales en uno; pero encogidas, por las que se ve a la vez una pared clara y un mueble se rompen: se prueba de las dos maneras)"""
    from scipy import ndimage
    h, w = N.shape; L, _ = ndimage.label(ndimage.binary_erosion(N, np.ones((2 * e + 1, 2 * e + 1))) if e else N); P = []
    for k, s in enumerate(ndimage.find_objects(L)):
        z0, z1, u0, u1 = max(0, s[0].start - e), min(h, s[0].stop + e), max(0, s[1].start - e), min(w, s[1].stop + e)
        if min(u1 - u0, z1 - z0) < .07 * px or (L[s] == k + 1).mean() < .72 or u0 < .045 * px or u1 > w - .045 * px or z0 < .05 * px or u1 - u0 > w - .12 * px: continue
        P += _partir(A, (z0, z1, u0, u1), px)
    if not P: return []
    F = []                                                                    # por filas
    for q in sorted(P, key=lambda q: (q[0] + q[1])):
        f = next((f for f in F if min(q[1], np.median([x[1] for x in f])) - max(q[0], np.median([x[0] for x in f])) > 0.6 * min(q[1] - q[0], np.median([x[1] - x[0] for x in f]))), None); f.append(q) if f else F.append([q])
    U = [sorted((q[2], q[3]) for q in f) for f in F]; me = max(U, key=lambda u: (sum(len(v) == len(u) and all(abs(a[0] - b[0]) < .06 * px and abs(a[1] - b[1]) < .06 * px for a, b in zip(u, v)) for v in U), sum(b - a for a, b in u))); ig = [u for u in U if len(u) == len(me) and all(abs(a[0] - b[0]) < .06 * px and abs(a[1] - b[1]) < .06 * px for a, b in zip(u, me))]; col = [[float(np.median([u[k][j] for u in ig])) for j in (0, 1)] for k in range(len(me))]
    if len(col) == 2: g = (w - col[1][1] - col[0][0]) / 2; col = [[col[0][0] + g, col[0][1] + g], [col[1][0] + g, col[1][1] + g]] if abs(g) < .03 * px else col      # centrados en la hoja
    out = []
    for f, u in zip(F, U):
        a, b = min(q[2] for q in f), max(q[3] for q in f)
        if b - a < 0.6 * (col[-1][1] - col[0][0]): continue
        z0, z1 = float(np.median([q[0] for q in f])), float(np.median([q[1] for q in f])); out += [[round(c / px, 3), round(d / px, 3), round((h - z1) / px, 3), round((h - z0) / px, 3)] for c, d in col]
    return out


def plafones(im, vista, px, techo=None):
    """(25 dic) cuántos plafones tiene la hoja y de qué tamaño: sus molduras son rayas de lado a lado, a la misma altura en las dos mitades, y con la luz de arriba la del borde de abajo es clara y la del de arriba, oscura. Se busca la serie de parejas que más se ve, con listones de 5 a 24 cm entre medias. techo: donde empiezan los cristales → [[u0, u1, z0, z1]] en metros"""
    from scipy import ndimage
    im = np.asarray(im); h, w = im.shape[:2]; W = w / px; A = np.log(im.astype(np.float32).mean(-1) + 10); q = lambda x: int(round(x * px)); N = int(min(h, q(techo) if techo else h) / px * 100); fi = lambda k: min(h - 1, max(1, h - 1 - int((k + .5) / 100 * px)))
    if N < 40 or vista.mean() < 0.5: return []
    def raya_z(a, b):                                                         # a cada altura, cuánto más clara (o más oscura) es que lo de alrededor, de lado a lado
        m = vista[:, q(a):q(b)].astype(np.float32); v = (A[:, q(a):q(b)] * m).sum(1) / np.maximum(m.sum(1), 1); r = ndimage.gaussian_filter1d(v - ndimage.median_filter(v, int(.12 * px) | 1), .7); r[m.mean(1) < 0.6] = 0; return r
    I_, D_, C_ = raya_z(.13 * W + .02, .42 * W), raya_z(.58 * W, .87 * W - .02), raya_z(.47 * W, .53 * W); cm = lambda P: np.array([P[max(0, fi(k) - 2):fi(k) + 3].max() for k in range(N)]).clip(0, .12); cl, os_ = (0.5 * cm(np.minimum(s_ * I_, s_ * D_)) + 0.25 * (cm(s_ * I_) + cm(s_ * D_)) for s_ in (1, -1)); lam = max(4.5 * float(np.median(np.abs(np.concatenate([I_[fi(N - 1):], D_[fi(N - 1):]])))), .014)
    ab, ar = cl - lam, os_ - lam; NO = -1e9; B, T, pb, pt = np.full(N, NO), np.full(N, NO), [None] * N, [None] * N      # B[k]: lo mejor con el borde de abajo de un plafón a la altura k; T[k]: con el de arriba
    for k in range(N):
        if 14 <= k <= 38: B[k] = ab[k]
        a, b = max(0, k - 24), k - 4
        if b > a and T[a:b].max() + ab[k] > B[k]: pb[k] = a + int(T[a:b].argmax()); B[k] = T[pb[k]] + ab[k]
        a, b = max(0, k - 190), k - 13
        if b > a and B[a:b].max() > -1e8: pt[k] = a + int(B[a:b].argmax()); T[k] = B[pt[k]] + ar[k]
    a, b = max(0, N - (24 if techo else 40)), max(1, N - 3); k = a + int(T[a:b].argmax()); F, G = [], []
    if T[k] < 0.03: return []
    while k is not None: j = pt[k]; F.append(((j + .5) / 100, (k + .5) / 100)); G += [(k, os_[k]), (j, cl[j])]; k = pb[j]
    F = F[::-1]
    if np.mean([v > lam for _, v in G]) < 0.7: return []                      # faltan rayas: no son plafones
    dos = float(np.mean([min(1.0, np.abs(C_[max(0, fi(k) - 2):fi(k) + 3]).max() / v) for k, v in G if v > lam])) < 0.65; Dx = np.gradient(ndimage.gaussian_filter(A, px * .004), axis=1) * px / 100; Dx[~vista] = 0; V = np.zeros(w)
    for z0, z1 in F: V += np.abs(Dx[max(0, h - q(z1) + 4):max(1, h - q(z0) - 4)].mean(0)) * (z1 - z0)
    def raya(a, b, de): x = V[q(a):q(b)]; return (q(a) + int(x.argmax())) / px if len(x) and x.max() > 3 * np.median(V) and x.max() > .004 * sum(b_ - a_ for a_, b_ in F) else de
    a, d = raya(.05, .17, .11), raya(W - .17, W - .05, W - .11); n = (a + W - d) / 2; a, d = n, W - n; b, c = raya(W / 2 - .09, W / 2 - .02, W / 2 - .05), raya(W / 2 + .02, W / 2 + .09, W / 2 + .05); g_ = (c - b) / 2
    return [[round(x0, 3), round(x1, 3), z0, z1] for z0, z1 in F for x0, x1 in ([(a, W / 2 - g_), (W / 2 + g_, d)] if dos and W > .5 else [(a, d)])]


def cantos(im, vista, px, m, W, H):
    """(25 dic) el recuadro del detector se queda corto o coge el marco: los cantos de la hoja son dos rayas de pie de arriba abajo y una tumbada de lado a lado. im: la puerta (W × H metros) con m metros de margen por cada lado y por arriba, y desde el suelo → (cuánto se mueve el lado izquierdo, el derecho, lo alto), 0 donde no se ve claro"""
    from scipy import ndimage
    h, w = im.shape[:2]; A = np.log(np.asarray(im).astype(np.float32) + 10); D = np.abs(np.gradient(ndimage.gaussian_filter(A, (px * .03, px * .004, 0)), axis=1)).max(-1); D[~vista] = 0; r = slice(max(0, int(h - .92 * H * px)), int(h - .12 * H * px)); ok = vista[r].mean(0) > .5; L = ndimage.maximum_filter1d(np.where(ok, np.median(D[r], 0), 0), 3); fo = 3 * float(np.median(L[ok])) if ok.any() else 9.0
    P = lambda a, b: [(i / px - m, min(.06, float(L[i]))) for i in range(max(2, int((a + m) * px)), min(w - 2, int((b + m) * px) + 1)) if L[i] > fo and L[i] > .012 and L[i] >= L[max(0, i - 4):i + 5].max()]
    I_, D_ = P(-.12, .10), P(W - .10, W + .12); me = None
    for x0, a in I_:
        for x1, b in D_:
            an = x1 - x0
            if not .58 <= an <= .97: continue
            s = a + b - .015 * ((an - .77) / .06) ** 2 - .02 * (abs(x0) + abs(x1 - W)) / .12
            if me is None or s > me[0]: me = (s, x0, x1 - W)
    d0, d1 = me[1:] if me and me[0] > .02 else (0.0, 0.0); c = slice(max(0, int((m + d0 + .03) * px)), int((m + W + d1 - .03) * px)); T = np.abs(np.gradient(ndimage.gaussian_filter(A, (px * .004, px * .02, 0)), axis=0)).max(-1); T[~vista] = 0; t = ndimage.maximum_filter1d(np.percentile(T[:, c], 25, axis=1), 3); f0 = 3 * float(np.median(t[r])); K = [(float(t[i]), (h - i) / px - H) for i in range(2, h - 2) if 1.68 < (h - i) / px < 2.35 and t[i] > max(f0, .012) and t[i] >= t[max(0, i - 5):i + 6].max()]
    dz = min(z for s, z in K if s >= .35 * max(K)[0]) if K else 0.0          # la más baja de las que se ven bien: por encima vienen las del marco
    return round(float(d0), 3), round(float(d1), 3), round(float(dz), 3)
