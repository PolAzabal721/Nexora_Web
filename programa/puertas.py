"""(24 dic) Cómo es cada puerta: lisa, de plafones, con cristales arriba o toda de cristal; de qué lado y de qué clase es la manilla; y su color, sin contar los cristales."""
import numpy as np
from PIL import Image
from comun import CFG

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


CON_CRISTAL = {"cristal": ["a door with glass panes", "a glazed interior door you can see through"], "ciega": ["a solid white panelled door", "a solid door without any glass", "a white door with raised panels"], "otro": ["an open doorway without a door", "a wall"]}


def ciega(n):
    """¿es maciza, vista en sus fotos? Con cristal de verdad, aunque sea esmerilado, no baja de 0,17; las macizas no pasan de 0,09"""
    return bool(n and n["cristal"] < 0.13 and n["ciega"] > 0.45)


def mirar_cristal(cams, o=None, X=None, w=None, q=None):
    """(29 dic) una puerta blanca de cuarterones, enderezada desde lejos, parecía llevar cristales. En las fotos tal como son no hay duda → notas o None"""
    import comprobar, plantas, verificador
    F = [z[0] for z in verificador.recortes(cams, o, X, n=4)] if o is not None else comprobar.fotos(cams, comprobar.en_pared(w, q), 0.08, 4) or comprobar.fotos(cams, comprobar.en_pared(w, q), 0.04, 4, estricto="trozos"); return plantas._notas(verificador._siglip(), F, CON_CRISTAL) if F else None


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


PINTURA = {"blanca": ["a white painted door", "a white interior door"], "crema": ["a cream painted door"], "madera": ["a varnished wooden door", "an oak door", "a pine door"], "gris": ["a grey painted door"], "negra": ["a black door"], "color": ["a blue painted door", "a green painted door", "a red painted door"]}
CERCO = {"blanco": ["a white painted door frame", "a door opening with white painted trim"], "madera": ["a varnished wooden door frame", "a natural wood door casing"], "oscuro": ["a dark painted door frame", "a black door frame"], "sin": ["an opening in a wall without a door frame", "a plain wall corner"]}


def pintura(im, c=None, notas=None):
    """(26 dic) una puerta blanca con la luz de la bombilla sale beige, y a oscuras, marrón: seis de veintiuna. Mirándola, las blancas suman 0,71 o más entre blanca y crema, y las de madera, las negras y las grises, 0,14 o menos → [r, g, b] si es blanca (o crema), o c"""
    if notas is None:
        import plantas, verificador
        notas = plantas._notas(verificador._siglip(), [Image.fromarray(np.ascontiguousarray(im)).convert("RGB")], PINTURA)
    if notas["blanca"] + notas["crema"] < 0.55: return c
    return [236, 231, 217] if notas["crema"] > 0.62 and c is not None and c[0] - c[2] > 0.12 * c[0] else [235, 233, 228]


def cerco(im, c=None, notas=None):
    """(26 dic) el cerco de un paso, en la pared enderezada con un palmo por cada lado: la tira de al lado del hueco era a menudo la pared en sombra, y un cerco blanco salía de madera gris (en siete de treinta y cinco). → (color, si de verdad lleva cerco)"""
    if notas is None:
        import plantas, verificador
        notas = plantas._notas(verificador._siglip(), [Image.fromarray(np.ascontiguousarray(im)).convert("RGB")], CERCO)
    if notas["sin"] >= 0.7: return c, False
    claro = c is not None and min(c) > 200
    return (c if claro else [238, 237, 233]) if notas["madera"] + notas["oscuro"] < 0.25 and notas["blanco"] > notas["madera"] + notas["oscuro"] else c, True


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
    Dx = np.gradient(ndimage.gaussian_filter(A, px * .004), axis=1) * px / 100; Dx[~vista] = 0; V = np.zeros(w)
    if len(F) > 2:                                                            # (26 dic) entre dos plafones, el listón también queda entre una raya clara y una oscura: pero no tiene lados. Una de tres filas salía de cinco
        def lado(z0, z1): v = np.abs(Dx[max(0, h - q(z1 - .015)):max(1, h - q(z0 + .015))].mean(0)); a_ = max(float(np.sqrt(v[q(x0):q(x1)].max() * v[max(0, w - q(x1)):w - q(x0)].max())) for x0, x1 in ((.06, .19),)); return a_ / max(1e-5, float(np.median(v[q(.2):w - q(.2)])))
        l_ = [lado(*f) for f in F]; F2 = [f for f, x in zip(F, l_) if x > 0.42 * max(l_)]
        if 2 <= len(F2) < len(F): F = F2; G = [g_ for g_ in G if any(abs((g_[0] + .5) / 100 - z) < 1e-6 for f in F for z in f)]
    dos = float(np.mean([min(1.0, np.abs(C_[max(0, fi(k) - 2):fi(k) + 3]).max() / v) for k, v in G if v > lam])) < 0.65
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


def bandas_de_cristal(im, vista, px):
    """(31 dic, Pol: «los cristales no están bien hechos») la puerta de franjas de cristal tumbadas, iguales y a la misma distancia. No hace falta verle los dos largueros: el color de la hoja es el que más se repite → [[u0, u1, z0, z1]] en metros, o []"""
    from scipy import ndimage
    im = np.asarray(im); h, w = im.shape[:2]; A = np.log(ndimage.uniform_filter(im.astype(np.float32), (3, 3, 0)) + 12); q = A[vista]
    if len(q) < 0.4 * h * w: return []
    k = np.round(q / 0.12).astype(int); u, i, n = np.unique(k, axis=0, return_inverse=True, return_counts=True); c = np.median(q[np.ravel(i) == n.argmax()], 0); D = np.abs(A - c).max(-1)
    for _ in range(3): c = np.median(A[vista & (D < 0.30)], 0); D = np.abs(A - c).max(-1)
    a, b = int(.40 * w), int(.80 * w); f = ndimage.binary_opening(np.median(D[:, a:b], 1) > 0.30, np.ones(max(3, int(.03 * px)))); L, m = ndimage.label(f); B = [(s[0].start, s[0].stop) for s in ndimage.find_objects(L)]
    B = [q for q in B if .05 * px < q[1] - q[0] < .50 * px and q[0] > .04 * px and q[1] < h - .04 * px]
    if len(B) < 3: return []
    al = np.array([q[1] - q[0] for q in B], float); B = [q for q, x in zip(B, al) if abs(x - np.median(al)) < 0.25 * np.median(al)]
    if len(B) < 3: return []
    ce = np.array([(q[0] + q[1]) / 2 for q in B]); p = np.diff(ce)
    if np.abs(p - np.median(p)).max() > 0.12 * np.median(p): return []
    U = []
    for z0, z1 in B:
        d = max(3, int(.05 * px)); e = max(2, int(.015 * px)); ve = np.concatenate([A[max(0, z0 - e - d):max(1, z0 - e)], A[z1 + e:z1 + e + d]]); g = np.abs(np.median(A[z0 + (z1 - z0) // 5:z1 - (z1 - z0) // 5], 0) - np.median(ve, 0)).max(-1) > 0.24      # cada columna, con la madera de justo encima y debajo: el larguero que brilla no es cristal
        g = ndimage.binary_closing(np.pad(g, 9), np.ones(max(3, int(.03 * px))))[9:-9]; L, _ = ndimage.label(g); v = L[a:b][L[a:b] > 0]
        if len(v): j = np.flatnonzero(L == np.bincount(v).argmax()); U.append((j[0], j[-1] + 1))
    if len(U) < 3: return []
    u0, u1 = (float(np.median([x[j] for x in U])) for j in (0, 1)); u0, u1 = max(u0, .05 * px), min(u1, w - .05 * px)      # si llega al canto, es que el larguero no cabía en la foto
    return [[round(u0 / px, 3), round(u1 / px, 3), round((h - z1) / px, 3), round((h - z0) / px, 3)] for z0, z1 in B] if u1 - u0 > 0.35 * w else []


def rejilla_de_cristales(im, vista, px):
    """(26 dic) una vidriera de cuadros no es «lo que no tiene el color de la hoja»: por un cristal se ve una pared clara y por el de al lado, un abrigo negro. Lo que no cambia son sus listones: rayas rectas, iguales a los dos lados. Se prueba cada reparto
    (de 1 a 3 columnas y de 1 a 5 filas, iguales o con las de fuera estrechas) y se queda el que explica las rayas que se ven → [[u0, u1, z0, z1]] en metros, o []"""
    from scipy import ndimage
    im = np.asarray(im); h, w = im.shape[:2]; W, H = w / px, h / px; A = np.log(im.astype(np.float32) + 10); q = lambda v: int(round(v * px)); tope = .10
    if H < 1.6 or W < .5: return []
    def rayas(D, eje):                                                        # la raya que más se ve en cada sitio, de lado a lado de la zona
        v = np.where(vista[D[0], D[1]], np.abs(np.gradient(ndimage.gaussian_filter(A, (px * .012, px * .004, 0) if eje else (px * .004, px * .012, 0)), axis=1 if eje else 0)).max(-1)[D[0], D[1]], np.nan)
        with np.errstate(all="ignore"): f = np.nanpercentile(v, 45, axis=0 if eje else 1)
        return np.minimum(np.nan_to_num(f), tope)
    def trozos(total, a, b, g, f, n):                                         # orilla a, orilla b (None: la misma), listón g y, con tres o más, la de fuera de ancho f (None: todas iguales)
        b = a if b is None else b; li = total - a - b - g * (n - 1); an = [li / n] * n if f is None or n < 3 else [f, *([(li - 2 * f) / (n - 2)] * (n - 2)), f]; x = a; L = []
        for k in an: L.append((x, x + k)); x += k + g
        return L if min(an) >= .055 and .015 <= g <= .075 and a >= .06 else None
    def mejor(F, S, total, A_, B_, ns):                                          # rayas que explica, menos las que se deja y un poco por cada listón que se inventa: primero a grandes pasos, y la mejor de cada clase, afinada
        pi = [k for k in range(2, len(F) - 2) if F[k] >= F[max(0, k - q(.015)):k + q(.015) + 1].max() and F[k] > .02 and q(.05) < k < len(F) - q(.05)]; pv = np.array([k / px for k in pi]); pf = np.array([F[k] for k in pi]); fin = None
        def nota(M, L, n):
            E = np.array([v for c in L for v in c]); k = np.clip(np.round(E * px).astype(int), 0, len(F) - 1); li = [S[min(len(S) - 1, q((c[1] + d[0]) / 2))] for c, d in zip(L, L[1:])]; ma = float(np.mean([max(0.0, .7 - v) for v in li])) if li else 0.0; de = float((pf * (np.abs(pv[:, None] - E[None]).min(1) > .018)).sum()) if len(pi) else 0.0; return float(M[k].mean() - .35 * de / len(E) - .0012 * n - .02 * (M[k] < .012).mean() - .08 * ma), float((M[k] > .015).mean())
        M1, M2 = (ndimage.maximum_filter1d(F, 2 * max(1, q(x)) + 1) for x in (.014, .006))
        for n in ns:
            for con in ((False, True) if n >= 3 else (False,)):
                me = None
                for a in np.arange(A_[0], A_[1] + .001, .02):
                    for b in ([None] if B_ is None else np.arange(B_[0], B_[1] + .001, .03)):
                        for g in ((.025, .045) if n > 1 else (.03,)):
                            for f in (np.arange(.06, .20, .025) if con else (None,)):
                                L = trozos(total, a, b, g, f, n); s_ = nota(M1, L, n)[0] if L else -9
                                if me is None or s_ > me[0]: me = (s_, [a, b, g, f])
                if me[0] < -8: continue
                x = me[1]; L = trozos(total, *x, n); va = nota(M2, L, n)[0]
                for paso in (.012, .006, .003):
                    mueve = True
                    while mueve:
                        mueve = False
                        for k in range(4):
                            if x[k] is None: continue
                            for d in (paso, -paso):
                                y = list(x); y[k] += d; L = trozos(total, *y, n); s_ = nota(M2, L, n)[0] if L else -9
                                if s_ > va + 1e-6: x, va, mueve = y, s_, True
                L = trozos(total, *x, n)
                if fin is None or va > fin[0]: fin = (va, L, nota(M2, L, n)[1])
        return fin
    lar = np.concatenate([A[:, q(.025):q(.06)], A[:, w - q(.06):w - q(.025)]], 1); lar = ndimage.median_filter(np.median(lar, 1), (q(.25) | 1, 1)); hoja = (np.abs(ndimage.uniform_filter(A, (3, 3, 0)) - lar[:, None]).max(-1) < .30)      # del color de los largueros de la hoja, a esa altura
    zz = [slice(q(a), q(b)) for a, b in ((.22, .22 + (H - 1.17) / 3), (.22 + (H - 1.17) / 3, .22 + 2 * (H - 1.17) / 3), (.22 + 2 * (H - 1.17) / 3, H - .95))]; todo = slice(0, w); C = mejor(np.median([rayas((z, todo), 1) for z in zz], 0), np.min([hoja[z].mean(0) for z in zz], 0), W, (.07, .17), None, (1, 2, 3))      # un listón está de arriba abajo; el canto de lo que hay detrás, no
    if C is None or C[2] < .7: return []
    co = [slice(q(a + .2 * (b - a)), max(q(a + .2 * (b - a)) + 2, q(b - .2 * (b - a)))) for a, b in C[1]]; R = mejor(np.min([rayas((slice(0, h), c), 0) for c in co], 0), np.min([hoja[:, c].mean(1) for c in co], 0), H, (.07, .20), (.40, 1.30), (1, 2, 3, 4, 5))
    if R is None or R[2] < .7: return []
    return [[round(float(v), 3) for v in (a, b, H - d, H - c)] for c, d in R[1] for a, b in C[1]]


def donde_la_hoja(im, vista, px, nube=None):
    """(26 dic) la nube da la hoja corrida un palmo y coja: en su plano enderezado, con margen, sus dos cantos son rayas de pie de arriba abajo a una distancia de puerta (77 cm, más o menos), y por arriba acaba en una raya tumbada → (x0, x1, z1) en metros desde la esquina de la imagen, o None"""
    from scipy import ndimage
    h, w = im.shape[:2]; A = np.log(np.asarray(im).astype(np.float32) + 10); D = np.abs(np.gradient(ndimage.gaussian_filter(A, (px * .03, px * .004, 0)), axis=1)).max(-1); r = slice(max(0, int(h - 1.85 * px)), int(h - .25 * px)); ok = vista[r]; L = np.where(ok.mean(0) > .5, np.median(np.where(ok, D[r], 0), 0), 0)
    K = [(i / px, min(.30, float(L[i]))) for i in range(3, w - 3) if L[i] > .01 and L[i] >= L[max(0, i - 5):i + 6].max()]; me = None
    for x0, a in K:
        for x1, b in K:
            an = x1 - x0
            if .58 <= an <= .97 and abs((x0 + x1) / 2 - w / px / 2) < .34:
                if nube is not None:                                          # (26 dic) medida en la nube, los cantos están a menos de un palmo corto de donde ella dice
                    if abs(x0 - nube[0]) > .13 or abs(x1 - nube[1]) > .13: continue
                    s = min(.06, a) + min(.06, b) + .15 * (a + b) - .008 * (((x0 + x1 - nube[0] - nube[1]) / 2 / .07) ** 2 + ((an - nube[1] + nube[0]) / .05) ** 2)
                else: s = min(.06, a) + min(.06, b) + .15 * (a + b) - .015 * ((an - .77) / .06) ** 2 - .02 * abs((x0 + x1) / 2 - w / px / 2) / .3
                if me is None or s > me[0]: me = (s, x0, x1)
    if me is None or me[0] < .055: return None
    _, x0, x1 = me; c = slice(int((x0 + .03) * px), int((x1 - .03) * px)); T = np.abs(np.gradient(ndimage.gaussian_filter(A, (px * .004, px * .02, 0)), axis=0)).max(-1); T[~vista] = 0; t = ndimage.maximum_filter1d(np.percentile(T[:, c], 25, axis=1), 3); za, zb = (nube[2] - .10, min(h / px - .01, nube[2] + .05)) if nube is not None and len(nube) > 2 else (1.86, 2.22); f = [(float(t[k]), (h - k) / px) for k in range(max(2, int(h - zb * px)), int(h - za * px)) if t[k] > .012 and t[k] >= t[max(0, k - 4):k + 5].max()]
    return x0, x1, (min(z for q, z in f if q >= .5 * max(f)[0]) if f else None)


def hoja_abierta(t, o, cams, detectar=None, px=220, X=None):
    """(26 dic) la hoja de una puerta abierta, mirada de frente por la cara que mejor se ve: su estilo, su color, sus cristales y sus plafones. Una blanca con ocho cristales salía de madera y ciega → o["hoja"] con todo en su propio eje (x a lo largo, desde el centro)"""
    import math, geometria as g
    b = o["caja"]; e = np.array([math.cos(b["yaw"]), math.sin(b["yaw"])]); W, H = float(b["sx"]) + 0.9, 2.25; me = None
    for sg in (1, -1):
        eu = sg * e; no = np.array([eu[1], -eu[0]]); a = np.array([b["cx"], b["cy"]]) - eu * W / 2 + no * (b["sy"] / 2); im, cb = g.textura_nitida(cams, np.array([*a, 0.0]), np.array([*eu, 0.0]), np.array([0, 0, 1.0]), W, H, normal=np.array([*no, 0.0]), px_m=px, max_cams=8); vi = g.ULTIMA_MASCARA.copy() if cb else np.zeros(im.shape[:2], bool)
        if me is None or vi.mean() > me[0]: me = (float(vi.mean()), sg, im, vi)
    if me[0] < 0.35: return None
    _, sg, im, vi = me; d = donde_la_hoja(im, vi, px, (0.45, W - 0.45, b["z1"]) if o.get("de_paso") and b["sx"] > 0.66 else None)
    if d: c = sg * ((d[0] + d[1]) / 2 - W / 2); b.update(cx=float(b["cx"] + e[0] * c), cy=float(b["cy"] + e[1] * c), sx=float(d[1] - d[0]), z1=float(d[2] or b["z1"])); x0, x1 = d[:2]
    else: x0, x1 = 0.45, W - 0.45
    W, H = float(b["sx"]), float(b["z1"]); q_ = slice(max(0, im.shape[0] - int(round(H * px))), im.shape[0]), slice(max(0, int(round(x0 * px))), int(round(x1 * px))); im, vi = np.ascontiguousarray(im[q_]), vi[q_].copy(); es, s_ = estilo(im); es = es if s_ > 0.45 else "plafones"
    if es in ("media", "cristalera") and X is not None and CFG.get("puerta_ciega", True):
        n_ = mirar_cristal(cams, dict(o, caja=dict(b)), X)
        if ciega(n_): t.log(f"{o.get('nombre')}: parecía con cristales, pero en las fotos es maciza ({n_['ciega']:.2f}; cristal {n_['cristal']:.2f})"); es = "plafones"
    co = color(im, vi, es); cr = cristales(im, vi, px) if es in ("media", "cristalera") else []
    fr_ = None
    if es in ("media", "cristalera") and CFG.get("franjas_de_cristal", True):
        fr_ = bandas_de_cristal(im, vi, px); ar_ = lambda L: sum((q[1] - q[0]) * (q[3] - q[2]) for q in L)
        if fr_ and ar_(fr_) > 1.2 * ar_(cr): cr = fr_; t.log(f"{o.get('nombre')}: {len(fr_)} franjas de cristal de {fr_[0][1] - fr_[0][0]:.2f} × {fr_[0][3] - fr_[0][2]:.2f} m")
    if es in ("media", "cristalera") and sum((q[1] - q[0]) * (q[3] - q[2]) for q in cr) < 0.15 * W * H: cr = rejilla_de_cristales(im, vi, px) or cr
    pl = plafones(im, vi, px, min(q[2] for q in cr) - 0.02 if cr else None) if es == "plafones" or cr and min(q[2] for q in cr) > 0.43 else []; ma = manilla(im, W, H, detectar) if detectar else None
    if CFG.get("reparto_de_hoja", True):                                      # (26 dic) la hoja entera de una vez: filas y columnas
        import repartos
        r_ = None if cr and cr is fr_ else repartos.hoja(im, vi, px, es)
        if r_: cr, pl = r_
        elif es == "plafones" and not fr_ and (not pl or len({(q[2], q[3]) for q in pl}) > 4): pl = repartos.tipicos(W, H)
    x = lambda q: [round(v, 3) for v in ((q[0] - W / 2, q[1] - W / 2) if sg > 0 else (W / 2 - q[1], W / 2 - q[0]))] + [round(v, 3) for v in q[2:]]; o["hoja"] = dict(estilo=es, cristales=[x(q) for q in cr], plafones=[x(q) for q in pl], **(dict(manilla=dict(lado=-o["bisagra"] if o.get("bisagra") else 1 if (ma["lado"] == 1) == (sg > 0) else -1, z=ma["z"], tipo=ma["tipo"])) if ma else dict(manilla=dict(lado=-o["bisagra"], z=1.02, tipo="palanca")) if o.get("bisagra") else {}))      # (26 dic) la manilla, en el canto que no lleva las bisagras
    if CFG.get("puerta_blanca", True): co = pintura(im, co)
    if co: o["color"] = co
    t.log(f"{o.get('nombre')}: {W:.2f} × {H:.2f} m{'' if d else ' (sin verle los cantos)'}, {es} ({s_:.2f}), {len(cr)} cristales, {len(pl)} plafones, color {co}" + (f", {ma['tipo']}" if ma else "")); return o["hoja"]
