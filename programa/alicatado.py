"""(25 dic) Paredes de azulejo, enteras o hasta media altura (baños, cocinas). Se dibujaban pintadas, o con la foto borrosa. En cada pared enderezada se busca una retícula que se repite (en filas rectas o a rompejuntas);
el azulejo de todas las paredes de la habitación es el mismo, así que se busca con todas a la vez. De ahí sale la pieza de verdad, con su dibujo, limpia de sombras y de lo que tenga delante, y hasta dónde llega."""
import functools, math
import numpy as np
from scipy import ndimage
import baldosas

VEN = (1.1, 0.75)                                                             # la ventana con que se mira la pared, en metros


def realce(I, M, px, fino=0.003, grueso=0.02, tope=1.6, suelo=0.004):
    """las juntas y el dibujo, con la misma fuerza a la luz y a la sombra (y sin que un objeto oscuro mande sobre todo lo demás)"""
    mm = M.astype(np.float32); f = lambda z, s: ndimage.gaussian_filter(z, s * px) / np.maximum(ndimage.gaussian_filter(mm, s * px), 1e-3); out = np.zeros(M.shape, np.float32); fu = 0.0
    for k in range(3):
        z = np.where(M, np.log(np.asarray(I[..., k], np.float32) + 12), 0); d = np.where(M, f(z, fino) - f(z, grueso), 0); sd = np.sqrt(np.maximum(f(d * d, 0.10), 1e-6)); out += np.clip(d / np.maximum(sd, suelo), -tope, tope); fu += float(np.median(sd[M])) if M.any() else 0
    return np.where(M, out / 3, 0), fu / 3


@functools.lru_cache(maxsize=60000)
def nudos(pa, pb, sh, R=0.5):
    """los sitios donde una retícula así se repite, y los de en medio de cada lado (a lo ancho, a lo alto y en diagonal), donde no debería"""
    N, A = [], [[] for _ in range(5)]
    for j in range(0, int(R / pb) + 1):
        for i in range(-int(R / pa) - 1, int(R / pa) + 2):
            x = i * pa + (j % 2) * sh * pa; y = j * pb
            if abs(x) <= R and (j or i > 0): N.append((x, y))
            for k, dx, dy in ((0, 0.5, 0), (1, 0, 0.5), (2, 0.5, 0.5), (3, 1 / 3, 0), (3, 2 / 3, 0), (4, 0, 1 / 3), (4, 0, 2 / 3)):      # los tercios, para no quedarse con tres piezas como si fueran una
                x_, y_ = x + dx * pa, y + dy * pb
                if abs(x_) <= R and y_ <= R: A[k].append((x_, y_))
    return np.array(N), [np.array(a) for a in A if a]


def _nota(C, px, pa, pb, sh, R, S=None):
    """cuánto destacan los nudos sobre lo de en medio, en el peor de los lados: unas rayas (una reja, los montantes de una ventana) se repiten a lo ancho, pero a lo alto es todo igual"""
    c0 = C.shape[1] // 2; S = ndimage.maximum_filter(C, 3) if S is None else S; v = lambda P: S[np.clip(np.round(P[:, 1] * px).astype(int), 0, C.shape[0] - 1), np.clip(np.round(P[:, 0] * px).astype(int) + c0, 0, C.shape[1] - 1)]
    N, A = nudos(pa, pb, sh, R)
    if len(N) < 2 or len(A) < 5: return -1.0
    n = v(N); return (float(n.mean()) - max(float(v(a).mean()) for a in A)) * min(1.0, len(N) / 6) * (1.0 if (n > 0.05).mean() > 0.7 else 0.3)


def _picos(f, desde, minimo):
    f = ndimage.gaussian_filter1d(f, 0.7); return [i for i in range(max(1, desde), len(f) - 1) if f[i] >= minimo and f[i] >= f[i - 1] and f[i] >= f[i + 1]]


def red(C, px, R=0.5):
    """C: parecido de la pared consigo misma desplazada (filas: hacia abajo 0..R; columnas: −R..R) → (nota, pa, pb, sh), en metros"""
    c0 = C.shape[1] // 2; S = ndimage.maximum_filter(C, 3); me = (-1, 0, 0, 0); nota = lambda *q: _nota(C, px, *q, R, S); d0 = int(0.042 * px)
    for x in _picos(C[:2, c0:].max(0), d0, 0.05):                             # el ancho de la pieza es un pico a lo ancho; el alto, un pico justo debajo (en filas rectas) o media pieza al lado (a rompejuntas)
        pa = x / px
        if pa > 0.62: break
        for sh in (0.0, 0.5):
            k = int(round(sh * x)); f = np.maximum(C[:, max(0, c0 + k - 1):c0 + k + 2].max(1), C[:, max(0, c0 - k - 1):c0 - k + 2].max(1))
            for y in _picos(f, d0, 0.03):
                pb = y / px
                if pb < 0.62 and 0.3 < pa / pb < 4.5: me = max(me, (nota(pa, pb, sh), pa, pb, sh))
    if me[0] <= 0: return None
    for paso in (0.003, 0.0015, 0.0007):                                      # afinar
        for _ in range(6):
            s, pa, pb, sh = me; me = max([me] + [(nota(round(pa + a, 5), round(pb + b, 5), sh), round(pa + a, 5), round(pb + b, 5), sh) for a in (-paso, 0, paso) for b in (-paso, 0, paso) if pa + a > 0.04 and pb + b > 0.04], key=lambda q: q[0])
            if me[0] == s: break
    return me


def correla(E, M, px, R=0.5):
    c = baldosas.periodo(E, M, 0, 0); d = int(R * px) + 2; return np.concatenate([c[:d, -d:], c[:d, :d]], 1)


def ventanas(M, px, paso=0.25, lleno=0.8):
    h, w = M.shape; an, al = int(min(VEN[0], w / px) * px), int(min(VEN[1], h / px) * px); S = np.pad(M.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0))); s = max(1, int(paso * px))
    return [(y, x, al, an) for y in range(0, h - al + 1, s) for x in range(0, w - an + 1, s) if S[y + al, x + an] - S[y, x + an] - S[y + al, x] + S[y, x] > lleno * al * an] if an > 0.5 * px else []


def doblar(E, M, px, r, y0=0, x0=0, res=None):
    """todas las repeticiones, una encima de otra → (media, cuántas) en una celda de una pieza de ancho y una (o dos, a rompejuntas) de alto. Origen: arriba a la izquierda de la pared, y hacia abajo"""
    _, pa, pb, sh = r; nf = 2 if sh else 1; res = res or 260; H, W = int(round(nf * pb * res)), int(round(pa * res)); y, x = np.nonzero(M); u, v = ((x + x0) / px / pa) % 1.0, ((y + y0) / px / (nf * pb)) % 1.0
    k = np.minimum((v * H).astype(int), H - 1) * W + np.minimum((u * W).astype(int), W - 1); n = np.bincount(k, minlength=H * W).astype(np.float32); s = np.bincount(k, E[y, x], H * W)
    return (s / np.maximum(n, 1)).reshape(H, W), n.reshape(H, W)


def encajar(F, T):
    """el mejor desplazamiento de la celda F para que caiga sobre T → (parecido, dy, dx)"""
    a, b = F - F.mean(), T - T.mean(); c = np.fft.irfft2(np.fft.rfft2(b) * np.conj(np.fft.rfft2(a)), F.shape) / max(1e-6, float(np.sqrt((a * a).sum() * (b * b).sum()))); k = np.unravel_index(int(np.argmax(c)), c.shape); return float(c[k]), int(k[0]), int(k[1])


def buscar(PA, px, minimo=0.16, log=None):
    """PA: {pared: (imagen enderezada, dónde se ve sin nada delante)} → dict(ancho, alto, corrido, nota, paredes={pared: dict(fu, fz (m, dónde empieza una pieza), hits, vistas)}) o None"""
    V = []; EE = {}
    for n, (im, m) in PA.items():
        m = ndimage.binary_erosion(m, iterations=max(1, int(0.008 * px)))
        if m.sum() < 0.25 * px * px: continue
        E, f = realce(im, m, px); EE[n] = (E, m, f)
        for y, x, al, an in ventanas(m, px):
            e, k = E[y:y + al, x:x + an], m[y:y + al, x:x + an]; V.append(dict(n=n, y=y, x=x, al=al, an=an, C=correla(e, k, px)))
    if not V: return None
    # la retícula: la que mejor se ve en una ventana, y luego con todas las que están de acuerdo
    d = min(v["C"].shape[0] for v in V); w = min(v["C"].shape[1] for v in V) // 2; rec = lambda C: C[:d, C.shape[1] // 2 - w:C.shape[1] // 2 + w]
    def fuerza(C):                                                            # cuánto destaca algo lejos del centro: para no probar la retícula en ventanas donde no hay nada
        c = C[:, :].copy(); q = int(0.04 * px); c[:q, C.shape[1] // 2 - q:C.shape[1] // 2 + q] = 0; return float(np.percentile(c, 99.7) - np.percentile(c, 50))
    V.sort(key=lambda v: -fuerza(rec(v["C"]))); me = None
    for v in V[:12]:
        if fuerza(rec(v["C"])) < 0.12: break
        r = red(rec(v["C"]), px, min(0.5, (d - 3) / px, (w - 3) / px))
        if r and (me is None or r[0] > me[0]): me = r
    if me is None or me[0] < 0.6 * minimo: return None
    R_ = min(0.5, (d - 3) / px, (w - 3) / px)
    nota = lambda C, r: _nota(C, px, *r[1:], R_)
    for _ in range(2):
        L = [v for v in V if nota(rec(v["C"]), me) > 0.5 * me[0]]
        if not L: return None
        r = red(np.mean([rec(v["C"]) for v in L], 0), px, R_)
        if r is None or r[0] < 0.5 * me[0]: break
        me = r
    if log: log(f"retícula {100 * me[1]:.1f} × {100 * me[2]:.1f} cm{' a rompejuntas' if me[3] else ''}, nota {me[0]:.2f}, {len(L)} de {len(V)} ventanas")
    if me[0] < minimo: return None
    fu = float(np.median([EE[v["n"]][2] for v in L])); EE = {n: (*realce(PA[n][0], e[1], px, suelo=0.6 * fu)[:1], e[1], e[2]) for n, e in EE.items()}      # otra vez, sin inflar lo que es liso: la pintura de encima no se parece a nada
    en = float(np.median([np.mean(EE[v["n"]][0][v["y"]:v["y"] + v["al"], v["x"]:v["x"] + v["an"]] ** 2) for v in L])); return dict(r=me, V=V, L=L, EE=EE, energia=en)


def _origen(T, sh):
    """dónde cae la junta en la celda: la raya (clara u oscura) que la cruza entera, a lo ancho y a lo alto → (fila, columna)"""
    H, W = T.shape; k = lambda p: int(np.argmax(np.abs(ndimage.gaussian_filter1d(p, 1.0, mode="wrap") - np.median(p))))
    if not sh: return k(T.mean(1)), k(T.mean(0))
    h = H // 2; f = k(T[:h].mean(1) + T[h:2 * h].mean(1)); Z = np.roll(T, -f, 0); return f, k(Z[:h].mean(0) + np.roll(Z[h:2 * h], W // 2, 1).mean(0))


def molde(B, px):
    """la celda media de todas las ventanas que están de acuerdo, con la junta en su borde"""
    r = B["r"]; Q = sorted(B["L"], key=lambda v: -B["EE"][v["n"]][1][v["y"]:v["y"] + v["al"], v["x"]:v["x"] + v["an"]].mean()); F = []
    for v in Q:
        E, m, _ = B["EE"][v["n"]]; q = (slice(v["y"], v["y"] + v["al"]), slice(v["x"], v["x"] + v["an"])); F.append(doblar(E[q], m[q], px, r, v["y"], v["x"])[0])
    T = max(F, key=lambda f: sum(encajar(g, f)[0] for g in F))
    for _ in range(3):
        L = [(encajar(f, T), f) for f in F]; ok = [(e, f) for e, f in L if e[0] > 0.35] or L[:1]; T = np.mean([np.roll(f, e[1:], (0, 1)) for e, f in ok], 0)
    return np.roll(T, [-k for k in _origen(T, r[3])], (0, 1))


def una(T, sh):
    """de la celda a rompejuntas, la pieza sola (la media de sus dos filas)"""
    if not sh: return T
    h = T.shape[0] // 2; return 0.5 * (T[:h] + np.roll(T[h:2 * h], T.shape[1] // 2, 1))


def en_pared(E, M, T1, r, px, minimo=0.2, energia=0.0):
    """E, M: la pared realzada y lo que se ve; T1: la pieza sola. El mismo azulejo puede ir recto en una pared y a rompejuntas en otra → dict(sh, fu, fy (dónde empieza una pieza, en metros desde la izquierda y desde arriba),
    P (fila, columna, x, y de cada pieza), R (parecido de cada una), V (cuánto se ve), nota) o None"""
    _, pa, pb, _ = r; me_ = None
    for sh in (0.0, 0.5):
        T = celda(T1, sh); q = _una_colocacion(E, M, T, pa, pb, sh, px, minimo, energia)
        if q is not None and (me_ is None or (q["R"][q["V"] > 0.6] > 0.3).sum() > 1.1 * (me_["R"][me_["V"] > 0.6] > 0.3).sum()): me_ = q
    return me_


def _una_colocacion(E, M, T, pa, pb, sh, px, minimo, energia):
    nf = 2 if sh else 1; F, n = doblar(E, M, px, (0, pa, pb, sh))
    if (n > 0).mean() < 0.6: return None
    if F.shape != T.shape: F = ndimage.zoom(F, (T.shape[0] / F.shape[0], T.shape[1] / F.shape[1]), order=1)
    c, dy, dx = encajar(F, T)
    if c < minimo: return None
    H, W = T.shape; fu, fy = (-dx / W) % 1.0 * pa, (-dy / H) % 1.0 * nf * pb; h, w = M.shape; y, x = np.mgrid[0:h, 0:w].astype(np.float32); u, v = ((x / px - fu) / pa) % 1.0, ((y / px - fy) / (nf * pb)) % 1.0
    Z = T[np.minimum((v * H).astype(int), H - 1), np.minimum((u * W).astype(int), W - 1)].astype(np.float32); g = M.astype(np.float32); s = (max(3, int(pb * px)) | 1, max(3, int(pa * px)) | 1); b = lambda q: ndimage.uniform_filter(q, s, mode="constant"); me = np.full((h, w), -1, np.float32); q = max(1, int(0.006 * px))
    for a in (-q, 0, q):                                                      # la pared no está enderezada al milímetro
        for e in (-q, 0, q):
            z = np.roll(Z, (a, e), (0, 1)) * g; me = np.maximum(me, b(E * z) / np.sqrt(np.maximum(b(E * E * g) * b(z * z), 1e-9)))
    if energia > 0: me = me * np.clip(b(E * E * g) / np.maximum(b(g), 1e-3) / (0.4 * energia), 0, 1)
    ve = b(g); filas = int(math.ceil((h / px - fy) / pb)) + 1; R, V, P = [], [], []
    for j in range(-nf, filas):
        cu = fu + (0.5 * pa if sh and j % 2 else 0.0)
        for i in range(-1, int(w / px / pa) + 2):
            cx, cy = cu + (i + 0.5) * pa, fy + (j + 0.5) * pb; X, Y = int(cx * px), int(cy * px)
            if 0 <= X < w and 0 <= Y < h: P.append((j, i, cx, cy)); R.append(float(me[Y, X])); V.append(float(ve[Y, X]))
    return dict(sh=sh, fu=fu, fy=fy, nota=c, P=np.array(P), R=np.array(R), V=np.array(V))


SI, NO = 2.5, 0.65                                                           # lo que pesa cada pieza que coincide y cada una que se ve y no: dentro del azulejo coincide la mitad (hay cosas delante); fuera, una de cada veinticinco


def tramo(Q, pa, largo, desde=0.0):
    """de dónde a dónde de la pared hay azulejo: donde se ven piezas iguales, seguido por lo que no se ve; lo que se ve y es otra cosa (el pasillo, un armario) lo corta → (u0, u1) o None. desde: metros desde arriba donde
    empieza el azulejo (la pintura de encima no cuenta)"""
    n = max(1, int(math.ceil(largo / pa))); c = np.minimum((Q["P"][:, 2] / pa).astype(int), n - 1); ve = (Q["V"] > 0.6) & (Q["P"][:, 3] > desde); ok = ve & (Q["R"] > 0.3); O, S = np.bincount(c[ok], minlength=n), np.bincount(c[ve], minlength=n); g = SI * O - NO * (S - O)
    me, s, a = (0.0, 0, 0), 0.0, 0
    for i in range(n):
        if s <= 0: s, a = 0.0, i
        s += g[i]
        if s > me[0]: me = (s, a, i + 1)
    if me[0] <= SI: return None
    _, a, b = me
    for lado in (-1, 1):                                                      # hasta el final de la pared si no hay nada en contra
        k, s = (a - 1 if lado < 0 else b), 0.0
        while 0 <= k < n and s + g[k] > -5.0: s += g[k]; k += lado
        if lado < 0: a = k + 1
        else: b = k
    return float(a * pa), float(min(largo, b * pa)) if b < n else float(largo)


def hasta_donde(Q, pb, alto):
    """hasta qué altura hay azulejo → (metros, si se le ve el final). Q: lo que devuelve en_pared; alto: el de la pared. El corte que mejor separa las filas de abajo, con piezas iguales, de las de arriba, sin ellas"""
    J = sorted({int(p[0]) for p in Q["P"]}, reverse=True); de = (Q["P"][:, 2] > Q["tramo"][0]) & (Q["P"][:, 2] < Q["tramo"][1]) if Q.get("tramo") else np.ones(len(Q["P"]), bool); me, s, C = (0.0, None), 0.0, {}
    for j in J:                                                               # la fila 0 es la de arriba
        k = (Q["P"][:, 0] == j) & (Q["V"] > 0.6) & de; n, o = int(k.sum()), int((Q["R"][k] > 0.3).sum()); C[j] = (n, o); s += SI * o - NO * (n - o)
        if o and s > me[0]: me = (s, j)
    if me[1] is None: return None, False
    z = me[1]; ar = [C[j] for j in J if z - max(2, 0.4 / pb) <= j < z]; return float(min(alto, alto - (Q["fy"] + z * pb))), sum(n for n, _ in ar) >= 3 and sum(o for _, o in ar) <= 0.2 * sum(n for n, _ in ar)


def situar(Q, r, largo, alto):
    """pone en Q el tramo de pared con azulejo y hasta qué altura llega → True si lo hay"""
    Q["tramo"] = tramo(Q, r[1], largo)
    if Q["tramo"] is None: return False
    for _ in range(2):
        z, fin = hasta_donde(Q, r[2], alto)
        if z is None: return False
        t = tramo(Q, r[1], largo, alto - z)
        if t is None: return False
        Q["tramo"] = t
    Q["z1"], Q["fin"] = z, fin; k = (Q["V"] > 0.6) & (Q["P"][:, 2] > t[0]) & (Q["P"][:, 2] < t[1]) & (Q["P"][:, 3] > alto - z); Q["iguales"], Q["vistas"] = int((Q["R"][k] > 0.3).sum()), int(k.sum()); return True


def pieza(PA, B, QQ, px, res=420):
    """la foto de una pieza: la mediana de las que mejor se ven, sin sombras → (imagen, color medio, junta, si es lisa)"""
    _, pa, pb, sh = B["r"]; H, W = int(round(pb * res)), int(round(pa * res)); L = []
    for n, Q in QQ.items():
        im, m = PA[n]; I = np.asarray(im, np.float32); lu = I.mean(2); g = m.astype(np.float32); so = ndimage.gaussian_filter(lu * g, 0.12 * px) / np.maximum(ndimage.gaussian_filter(g, 0.12 * px), 1e-3); k = np.where((Q["R"] > 0.35) & (Q["V"] > 0.97))[0]
        for i in sorted(k, key=lambda i: -Q["R"][i])[:60]:
            _, _, cx, cy = Q["P"][i]; Y, X = np.meshgrid((cy + (np.arange(H) + 0.5) / res - pb / 2) * px, (cx + (np.arange(W) + 0.5) / res - pa / 2) * px, indexing="ij")
            if Y.min() < 0 or X.min() < 0 or Y.max() > lu.shape[0] - 1 or X.max() > lu.shape[1] - 1: continue
            t = np.stack([ndimage.map_coordinates(I[..., c], [Y, X], order=1) for c in range(3)], -1); s = ndimage.map_coordinates(so, [Y, X], order=1); L.append((Q["R"][i], float(np.abs(np.diff(t.mean(2), axis=1)).mean() / max(8.0, s.mean())), t / np.maximum(12, s)[..., None], float(s.mean()), np.median(t.reshape(-1, 3), 0)))
    if len(L) < 3: return None
    q = np.median([l[1] for l in L]); L = sorted(L, key=lambda l: -(l[0] + 0.25 * min(2.0, l[1] / max(q, 1e-6))))[:15]; T = np.median(np.stack([l[2] for l in L]), 0); luz = float(np.percentile([l[3] for l in L], 60)); T = np.clip(T * luz, 0, 255)
    d = T[int(.18 * H):int(.82 * H), int(.18 * W):int(.82 * W)].mean(2); bo = np.concatenate([T[:max(1, int(.02 * H))].reshape(-1, 3), T[-max(1, int(.02 * H)):].reshape(-1, 3)]); return T.astype(np.uint8), [int(v) for v in np.median(T.reshape(-1, 3), 0)], [int(v) for v in np.median(bo, 0)], float(ndimage.gaussian_filter(d, 1.5).std() / max(20.0, d.mean()))


def celda(T, sh):
    """la pieza, o las dos filas a rompejuntas"""
    return np.concatenate([T, np.roll(T, T.shape[1] // 2, 1)], 0) if sh else T


QUE = {"azulejo": ["a wall covered with ceramic tiles", "bathroom wall tiles with grout lines", "kitchen wall tiles"], "ladrillo": ["an exposed brick wall", "a brick wall painted white"],
       "otro": ["a window with bars", "window blinds", "a bookshelf full of books", "a plain painted wall", "a wall covered with wooden planks", "a radiator", "a curtain", "a wardrobe", "a wire fence", "a garage door"]}


def _reducir(im, m, k):
    from PIL import Image
    h, w = m.shape; q = (max(1, int(round(w * k))), max(1, int(round(h * k)))); return np.asarray(Image.fromarray(np.ascontiguousarray(im)).resize(q, Image.BOX)), np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize(q, Image.NEAREST)) > 0


def encontrar(PA, px, notas=None, log=lambda s: None):
    """PA: {pared: (imagen, dónde se ve)} a px por metro → dict(img, celda (ancho, alto), una (ancho, alto), color, junta, lisa, clase, paredes={pared: dict(u0, u1, z1, fin, fu, fz, sh)}) o None"""
    def probar(PA, px, minimo):
        B = buscar(PA, px)
        if B is None: return None
        T = una(molde(B, px), B["r"][3]); QQ = {}
        for n, (E, m, _) in B["EE"].items():
            q = en_pared(E, m, T, B["r"], px, energia=B["energia"]); h, w = m.shape
            if q is not None and situar(q, B["r"], w / px, h / px) and q["iguales"] >= 4 and q["iguales"] >= 0.3 * q["vistas"]: QQ[n] = q
        bu = max(QQ, key=lambda n: QQ[n]["iguales"]) if QQ else None
        return None if bu is None or QQ[bu]["iguales"] < minimo or QQ[bu]["iguales"] < 0.55 * QQ[bu]["vistas"] or sum(q["iguales"] for q in QQ.values()) < 1.3 * minimo else (B, QQ, bu)
    if px > 200 and probar({n: _reducir(im, m, 160 / px) for n, (im, m) in PA.items()}, 160, 9) is None: return None      # primero, deprisa y en pequeño: en casi todas las casas no hay nada
    R_ = probar(PA, px, 12)
    if R_ is None: return None
    B, QQ, bu = R_
    p = pieza(PA, B, QQ, px)
    if p is None: return None
    im, m = PA[bu]; q = QQ[bu]; h, w = m.shape; clase = "azulejo"; inf = ""
    if notas:
        F = []; ok = [i for i in np.argsort(-q["R"]) if q["V"][i] > 0.95][:30]
        for i in ok:
            _, _, x, y = q["P"][i]; a = 2.2 * max(B["r"][1], B["r"][2], 0.16); c = im[max(0, int((y - a) * px)):int((y + a) * px), max(0, int((x - a) * px)):int((x + a) * px)]
            if min(c.shape[:2]) > 60 and len(F) < 4: F.append(c)
        N = notas(F); clase = max(N, key=N.get); inf = f" ({clase} {N[clase]:.2f})"
        if clase == "otro": log(f"se repite cada {100 * B['r'][1]:.0f} × {100 * B['r'][2]:.0f} cm en {bu}, pero no es azulejo ({N})"); return None
    fi = [(Q["iguales"], Q["z1"]) for Q in QQ.values() if Q["fin"] and Q["z1"] > 1.0]; al = h / px; z1 = max(fi)[1] if fi else max(Q["z1"] for Q in QQ.values()); z1 = al if not fi and z1 > al - 0.55 else z1; out = {}
    for n, Q in QQ.items():
        # la altura es la misma en toda la habitación, menos donde se le ve otro final (debajo de una ventana, un zócalo)
        z = Q["z1"] if Q["fin"] and abs(Q["z1"] - z1) > 0.12 and Q["iguales"] >= 20 else z1; nf = 2 if Q["sh"] else 1; out[n] = dict(u0=round(Q["tramo"][0], 3), u1=round(Q["tramo"][1], 3), z1=round(z, 3), fu=round(float(Q["fu"]), 4), fz=round(float(al - Q["fy"]), 4), sh=float(Q["sh"]))
        log(f"azulejo en {n}: de {Q['tramo'][0]:.2f} a {Q['tramo'][1]:.2f} m, hasta {z:.2f}{' (se le ve el final)' if Q['fin'] else ''}, {'a rompejuntas' if Q['sh'] else 'en filas rectas'}; coinciden {Q['iguales']} de {Q['vistas']} piezas a la vista")
    log(f"azulejo: pieza de {100 * B['r'][1]:.1f} × {100 * B['r'][2]:.1f} cm{inf}, color {p[1]}, junta {p[2]}, {'liso' if p[3] < 0.02 else 'con dibujo'} ({p[3]:.3f})")
    return dict(una=p[0], ancho=float(B["r"][1]), alto=float(B["r"][2]), color=p[1], junta=p[2], lisa=p[3], clase=clase, paredes=out)


def poner(t, esc, cams, det, PX=300):
    """busca el azulejo de las paredes y lo apunta en cada una: w["alicatado"] = dict(img, ancho, alto, u0, u1, z1, fu, fz, color, junta, clase). Se llama antes de mirar la pintura, que solo cuenta por encima"""
    import geometria as g
    import plantas, verificador
    from PIL import Image
    H = float(esc["medidas"]["alto"]); PA = {}
    for w in esc["paredes"]:
        a = np.array(w["a"], float); L = float(np.hypot(*(np.array(w["b"]) - a)))
        if L < 0.6: continue
        eu = (np.array(w["b"]) - a) / L; im, c = g.textura_nitida(cams, np.array([*a, 0.0]), np.array([*eu, 0.0]), np.array([0, 0, 1.0]), L, H, normal=np.array([eu[1], -eu[0], 0.0]), px_m=PX, max_cams=12)
        if not c: continue
        m = g.ULTIMA_MASCARA.copy(); h = m.shape[0]
        for k in ("ventana", "puerta", "chimenea", "cortina"):                # los cristales y las rejas también se repiten
            for q in det.get(w["nombre"], {}).get(k, []):
                if q["voto"] >= 0.3: m[max(0, int(h - (q["z1"] + 0.03) * PX)):max(0, int(h - max(0, q["z0"] - 0.03) * PX)), max(0, int((q["u0"] - 0.03) * PX)):max(0, int((q["u1"] + 0.03) * PX))] = False
        PA[w["nombre"]] = (im, m)
    if not PA: return None
    M = verificador._siglip(); r = encontrar(PA, PX, lambda L: plantas._notas(M, [Image.fromarray(np.ascontiguousarray(z)) for z in L], QUE), t.log)
    if r is None: return None
    for sh in {q["sh"] for q in r["paredes"].values()}: Image.fromarray(celda(r["una"], sh)).save(t.ruta("texturas", f"alicatado{int(2 * sh)}.png"))
    for w in esc["paredes"]:
        q = r["paredes"].get(w["nombre"])
        if q: w["alicatado"] = dict(q, img=f"alicatado{int(2 * q['sh'])}.png", ancho=r["ancho"], alto=r["alto"] * (2 if q["sh"] else 1), pieza=[r["ancho"], r["alto"]], color=list(r["color"]), junta=list(r["junta"]), clase=r["clase"], lisa=bool(r["lisa"] < 0.02))
    return r
