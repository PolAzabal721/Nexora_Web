"""(25 dic) Paredes a rayas de arriba abajo, de papel o pintadas. Salían lisas y grises (la media del blanco y el negro) o, peor, como una cortina. Se ve en que cada columna es igual de arriba abajo y en que se repite de lado a lado:
de ahí salen cada cuánto se repite, de qué ancho y color es cada raya y entre qué alturas van; las rayas se dibujan limpias, con su canto."""
import math
import numpy as np
from PIL import Image
from comun import CFG
from papel import sin_luz

QUE = {"rayas": ["a wall with vertical striped wallpaper", "a wall painted with vertical stripes", "black and white striped wallpaper"], "cortina": ["a striped curtain", "a pleated curtain", "bedding with a striped pattern"], "persiana": ["vertical blinds", "a radiator", "the bars of a bed or a crib"],
       "madera": ["vertical wood panelling on a wall", "a slatted wooden wall", "white beadboard wainscoting"], "cosas": ["a bookcase", "a wardrobe with many doors", "a tiled wall", "a brick wall", "a row of books"], "liso": ["a plain painted wall"]}


def _columnas(z, m, minimo=0.6):
    """lo que vale cada columna de una franja (media de lo que se ve) y si se ve bastante"""
    n = m.sum(0); return np.where(n > 0, (z * m).sum(0) / np.maximum(n, 1), 0.0), n >= minimo * m.shape[0]


def _parecidas(a, b, k):
    if k.sum() < 12: return 0.0
    x, y = a[k] - a[k].mean(), b[k] - b[k].mean(); return float((x * y).sum() / math.sqrt(max(1e-9, (x * x).sum() * (y * y).sum())))


def _casan(c, k, vuelta, T, liso=0.0, tramos=3):
    """cuánto se parece una fila de columnas a las rayas, por trozos de tres vueltas y cada uno donde mejor case: la pared se monta con varias fotos y entre una y otra las rayas dan un salto → parecido (None si no se ve bastante)"""
    n = len(vuelta); d = max(12, int(round(tramos * T))); S = W = 0.0; x = np.arange(len(c)); J = np.arange(0, n, max(1, n // 16))
    for a in range(0, max(1, len(c) - d // 2), d):
        s = slice(a, min(len(c), a + d)); q = k[s]
        if q.sum() < max(8, 0.5 * (s.stop - s.start)): continue
        if float(c[s][q].std()) < liso: W += q.sum(); S += 0.12 * q.sum(); continue      # ahí la pared es lisa: no casa
        S += q.sum() * max(_parecidas(c[s], vuelta[((x[s] % T) / T * n + j).astype(int) % n], q) for j in J); W += q.sum()
    return None if W < max(12, 0.8 * T) else S / W


def _tramo(v):
    """el tramo seguido que más gana: lo que casa suma y lo que no, resta (lo que no se ve, cero) → (desde, hasta)"""
    me = (-1e9, 0, len(v))
    for i in range(len(v)):
        s = np.cumsum(v[i:]); j = int(s.argmax())
        if s[j] > me[0] + 1e-9: me = (float(s[j]), i, i + j + 1)
    return me[1], me[2]


def _vuelta(c, k, px, dmin, dmax):
    """cada cuánto se repite una fila de columnas → (puntos, cuánto se parece a sí misma corrida) o None"""
    w = len(c); R = np.where(k, c - c[k].mean(), 0.0); N = 2 ** math.ceil(math.log2(2 * w)); fa, fk, fq = np.fft.rfft(R, N), np.fft.rfft(k.astype(float), N), np.fft.rfft(R * R, N); co = lambda a, b: np.fft.irfft(a.conj() * b, N)[:w]; no = co(fk, fk); A = co(fa, fa) / np.sqrt(np.maximum(co(fq, fk) * co(fk, fq), 1e-9)); A[no < max(6, 0.22 * w)] = -1
    P = [i for i in range(max(2, int(dmin * px)), min(int(dmax * px) + 2, w - 2)) if A[i] >= A[i - 1] and A[i] >= A[i + 1] and A[i] > 0.55]
    if not P: return None
    t = max(A[i] for i in P); i = next(i for i in P if A[i] > 0.86 * t); T = float(i); X = np.arange(w)
    if k.sum() < 2.6 * T: return None                                         # menos de tres repeticiones no son rayas, son dos cosas
    for paso in (0.25, 0.05):                                                 # afinar, con todas las vueltas que se ven
        T = max((T + paso * j for j in range(-4, 5)), key=lambda q: sum(np.interp(q * v, X, A) for v in range(1, max(2, int(w / q))) if q * v < w - 2 and no[int(q * v)] > 0.22 * w))
    return T, float(A[i])


def _bordes(z, M, cla, T, ds, px):
    """dónde acaban las rayas por arriba y por abajo, mirado por tiras de tres vueltas: donde a las rayas les sigue pared lisa → ([alturas de arriba], [alturas de abajo]) en metros"""
    h, w = M.shape; an = max(15, int(round(3 * T))); ba = max(3, int(0.04 * px)); AR, AB = [], []
    for x in range(0, max(1, w - an + 1), max(8, int(round(1.5 * T)))):
        V = []
        for y in range(0, h - ba + 1, ba):
            c, k = _columnas(z[y:y + ba, x:x + an], M[y:y + ba, x:x + an], 0.5)
            if k.sum() < 0.6 * len(k): V.append(0); continue
            q = _casan(c, k, cla, T); V.append(-1 if float(c[k].std()) < 0.30 * ds else 0 if q is None or q < 0.62 else 1)      # -1 lisa, 1 rayas, 0 no se sabe
        V = np.array(V)
        for i in range(3, len(V) - 4):
            if (V[i:i + 4] == 1).sum() >= 3 and (V[max(0, i - 5):i] == -1).sum() >= 3 and V[i] == 1 and not (V[:i] == 1).sum() > 2: AR.append((h - i * ba) / px); break
        for i in range(len(V) - 4, 4, -1):
            if (V[i - 4:i] == 1).sum() >= 3 and (V[i:i + 5] == -1).sum() >= 3 and V[i - 1] == 1 and not (V[i:] == 1).sum() > 2: AB.append((h - i * ba) / px); break
    return AR, AB


def buscar(im, li, p, dmin=0.03, dmax=0.70, contraste=0.10):
    """im: la pared enderezada (la primera fila, el techo); li: lo que no tapa nada; p: puntos por metro → None o dict(cada, fase, z0, z1, u0, u1 (metros), rayas=[(desde, hasta, color)] en partes de lo que se repite, contraste, igual)"""
    from scipy import ndimage
    px = 100; f = px / p; i2 = np.asarray(Image.fromarray(im).resize((max(4, round(im.shape[1] * f)), max(4, round(im.shape[0] * f))), Image.BOX)) if abs(f - 1) > 0.02 else im
    M = np.asarray(Image.fromarray(li).resize((i2.shape[1], i2.shape[0]), Image.NEAREST)) if abs(f - 1) > 0.02 else li; M = ndimage.binary_erosion(M, iterations=2); h, w = M.shape
    if w < 0.5 * px or h < 0.5 * px or M.sum() < 0.35 * px * px: return None
    Z = sin_luz(i2, M, px, 0.30); z = Z.mean(-1); b = int(0.20 * px); F = []
    for an in {min(w, int(0.9 * px)), min(w, int(1.8 * px)), w}:              # por ventanas: ¿las columnas mandan y se repiten? (la pared se monta con varias fotos: entera, las rayas dan saltos)
        for y in range(0, h - b + 1, b // 2):
            for x in range(0, w - an + 1, max(1, an // 2)):
                m = M[y:y + b, x:x + an]
                if m.mean() < 0.35: continue
                c, k = _columnas(z[y:y + b, x:x + an], m)
                if k.sum() < 0.45 * px: continue
                q = m & k[None]; t = float(z[y:y + b, x:x + an][q].var()); d = float(c[k].std())
                if d < contraste or d * d < 0.55 * t: continue
                r = _vuelta(c, k, px, dmin, dmax)
                if r: F.append((r[1] * min(d, 0.6) * min(1.0, k.sum() / px) ** 0.5, r[0], r[1], d, y, x, c, k, d * d / t))
    if len(F) < 3: return None
    F.sort(key=lambda q: -q[0]); T = F[0][1]; V = [q for q in F if abs(q[1] / T - 1) < 0.12]
    if len(V) < 3 or len(V) < 0.35 * len(F) or len({q[4] for q in V}) < 2: return None
    T = float(np.average([q[1] for q in V[:5]], weights=[q[0] for q in V[:5]])); igual, ds = float(np.median([q[2] for q in V[:5]])), float(np.median([q[3] for q in V[:5]]))
    # una vuelta entera, de color, de las mejores ventanas (cada una corrida para que case con la primera)
    ny = max(24, int(round(T * 4))); base = np.median((np.log(i2.astype(np.float32) + 8) - Z)[M], 0); per = None; J = [[] for _ in range(ny)]
    for n_, (_, T_, _, _, y, x, c, k, _) in enumerate(V[:6]):
        X = np.arange(len(c)); fi = (X % T_) / T_ * ny; fa = 0
        if per is not None:
            fa = max(range(ny), key=lambda s: _parecidas(c, per[(fi + s).astype(int) % ny], k))
            if _parecidas(c, per[(fi + fa).astype(int) % ny], k) < 0.75: continue
        m = M[y:y + b, x:x + len(c)]
        for i in np.where(k)[0]: J[int(fi[i] + fa) % ny].append(np.median(Z[y:y + b, x + i][m[:, i]], 0))
        if per is None:
            q = np.array([l_ for l_ in range(ny) if J[l_]])
            if len(set((q * int(T) // ny).tolist())) < 0.6 * int(T): return None      # hay trozos de la vuelta que no se ven
            v = np.array([np.mean([a.mean() for a in J[l_]]) for l_ in q]); per = np.interp(np.arange(ny), np.r_[q - ny, q, q + ny], np.tile(v, 3))
    q = np.array([l_ for l_ in range(ny) if J[l_]]); C = np.stack([np.interp(np.arange(ny), np.r_[q - ny, q, q + ny], np.tile([float(np.median([a[e] for a in J[l_]])) for l_ in q], 3)) for e in range(3)], -1); l = C.mean(1); a_, b_ = np.percentile(l, 8), np.percentile(l, 92)
    if b_ - a_ < 2 * contraste: return None
    # ¿dos tonos limpios (o tres)? cada punto, al suyo; los cantos, donde cruza por la mitad
    best = None
    for K in (2, 3, 4):
        ce = np.percentile(l, np.linspace(6, 94, K)); cl = None
        for _ in range(12):
            cl = np.abs(l[:, None] - ce[None]).argmin(1); ce = np.array([l[cl == j].mean() if (cl == j).any() else ce[j] for j in range(K)])
        r = 1 - float(((l - ce[cl]) ** 2).sum() / max(1e-9, ((l - l.mean()) ** 2).sum()))
        if best is None or r > best[0] + 0.09: best = (r, cl.copy(), K)
    r, cl, K = best; cam = [j for j in range(ny) if cl[j] != cl[j - 1]]
    if len(cam) < 2: return None
    RA = [(cam[j], cam[(j + 1) % len(cam)] + (ny if j == len(cam) - 1 else 0)) for j in range(len(cam))]; RA = [(a, b2) for a, b2 in RA if b2 > a]; fina = [(a, b2) for a, b2 in RA if b2 - a < 0.012 * px * 4]      # rayas de menos de 1,2 cm: el canto movido de una más ancha
    if len(fina) < len(RA):
        for a, b2 in fina: cl[np.arange(a, b2) % ny] = cl[(a - 1) % ny]
        cam = [j for j in range(ny) if cl[j] != cl[j - 1]]
        if len(cam) < 2: return None
        RA = [(cam[j], cam[(j + 1) % len(cam)] + (ny if j == len(cam) - 1 else 0)) for j in range(len(cam))]
    me = []
    for a, b2 in RA:                                                          # el color, del centro de cada raya: el canto sale mezclado
        c = (a + b2) / 2; s = np.arange(int(c - 0.25 * (b2 - a)), int(c + 0.25 * (b2 - a)) + 1) % ny; me.append(np.median(C[s], 0))
    ran = [cl[int((a + b2) / 2) % ny] for a, b2 in RA]; por = {j: np.mean([m_ for m_, r_ in zip(me, ran) if r_ == j], 0) for j in set(ran)}
    # entre qué alturas y de lado a lado
    cla = np.array([por[cl[j]].mean() if cl[j] in por else l[j] for j in range(ny)]); ba = max(4, int(0.05 * px)); vz = []
    for y in range(0, h, ba):
        c, kk = _columnas(z[y:y + ba], M[y:y + ba], 0.5); q = _casan(c, kk, cla, T, 0.35 * ds); s_ = float(c[kk].std()) if kk.sum() > 12 else 0.0; vz.append(0.0 if q is None else q - 0.62 if q > 0.55 or h - y > 1.15 * px or s_ < 0.35 * ds else -0.05)      # abajo, algo con dibujo que no casa es lo que hay delante (la colcha de la cama), no el fin de las rayas
    y0, y1 = _tramo(np.array(vz)); z1 = h if not any(x < -0.1 for x in vz[:y0]) else h - y0 * ba; z0 = 0.0 if not any(x < -0.1 for x in vz[y1:]) else h - min(h, y1 * ba); AR, AB = _bordes(z, M, cla, T, ds, px); visto = [bool(AR), bool(AB)]
    if AR: z1 = float(np.median(AR)) * px
    if AB and np.median(AB) * px < z1 - 0.3 * px: z0 = float(np.median(AB)) * px
    elif z0 < 1.0 * px and not AB: z0 = 0.0
    d = max(15, int(round(T))); vu = []; m2 = M.copy(); m2[:max(0, h - int(z1))] = False; m2[h - int(z0):] = False
    for x in range(0, w, d):                                                  # cada vuelta, mirada con sus vecinas (con una sola casa cualquier cosa) y por filas de 20 cm: donde más filas casen
        g_ = slice(max(0, x - d), min(w, x + 2 * d)); L_ = []
        for y in range(max(0, h - int(z1)), h - int(z0) - b + 1, b):
            c, kk = _columnas(z[y:y + b, g_], m2[y:y + b, g_]); en = kk[x - g_.start:x - g_.start + d]
            if kk.sum() < 0.6 * len(kk) or en.sum() < 0.5 * len(en): continue
            e_ = c[x - g_.start:x - g_.start + d][en]; L_.append(-0.5 if float(e_.std()) < 0.30 * ds else (_casan(c, kk, cla, T) or 0.0) - 0.62)
        vu.append(float(np.median(L_)) if L_ else 0.0)
    x0, x1 = _tramo(np.array(vu)); u0 = 0 if not any(x < -0.1 for x in vu[:x0]) else x0 * d; u1 = w if not any(x < -0.1 for x in vu[x1:]) else min(w, x1 * d)
    if CFG.get("rayas_mira"): print("  de arriba abajo", " ".join(f"{x:+.1f}" for x in vz), "| de lado a lado", " ".join(f"{x:+.1f}" for x in vu))
    if u1 - u0 < 0.45 * px or z1 - z0 < 0.35 * px: return None
    fase = V[0][5] % T; co = {j: [int(x) for x in np.clip(np.exp(por[j] + base) - 8, 0, 255)] for j in por}; return dict(cada=T / px, fase=round(float(fase / px), 4), z0=z0 / px, z1=z1 / px, u0=u0 / px, u1=u1 / px, rayas=[(a / ny, b2 / ny, co[cl[int((a + b2) / 2) % ny]]) for a, b2 in RA], contraste=round(ds, 3), igual=round(igual, 3), bordes=visto, limpias=round(r, 2), columnas=round(float(np.median([q[8] for q in V])), 2))


def pieza(r, ppm=500, alto=64):
    """una vuelta de las rayas, con el canto limpio → imagen"""
    n = max(8, int(round(r["cada"] * ppm))); S = 8; x = (np.arange(n * S) + 0.5) / (n * S); A = np.zeros((n * S, 3), np.float32)
    for a, b, c in r["rayas"]:
        for k in (-1, 0, 1): A[(x + k >= a) & (x + k < b)] = c
    return np.repeat(A.reshape(n, S, 3).mean(1)[None], alto, 0).round().astype(np.uint8)


def poner(t, esc, W, pintura=list, notas=None):
    """→ cuántas paredes van a rayas. Pone w["papel"] (la misma ficha que el papel pintado) y w["color_liso"] (lo de encima y lo de debajo)"""
    R = {}
    for w in esc["paredes"]:
        n = w["nombre"]
        if n not in W or w.get("papel") or w.get("alicatado"): continue
        im, li, p = W[n]; r = buscar(im, li, p)
        if not r: continue
        if notas is None:
            import plantas, verificador
            M_ = verificador._siglip(); notas = lambda L: plantas._por_foto(M_, [Image.fromarray(np.ascontiguousarray(z)) for z in L], QUE)
        h, wi = li.shape; l = int(min(0.8, r["z1"] - r["z0"], r["u1"] - r["u0"]) * p); y0, y1, x0, x1 = h - int(r["z1"] * p), h - int(r["z0"] * p), int(r["u0"] * p), int(r["u1"] * p); C = [(li[y:y + l, x:x + l].mean(), y, x) for y in range(max(0, y0), max(1, y1 - l + 1), max(1, l // 3)) for x in range(x0, max(x0 + 1, x1 - l + 1), max(1, l // 3))]; T = []
        for s, y, x in sorted(C, reverse=True):
            if s > 0.55 and all(abs(y - a) > 0.5 * l or abs(x - b) > 0.5 * l for a, b in T): T.append((y, x))
            if len(T) == 4: break
        if not T: continue
        N = np.asarray(notas([im[y:y + l, x:x + l] for y, x in T]), float).mean(0); d = {k: round(float(v), 2) for k, v in zip(QUE, N)}; ok = d["rayas"] > 0.45
        t.log(f"{n}: rayas de arriba abajo cada {100 * r['cada']:.1f} cm, de {r['z0']:.2f} a {r['z1']:.2f} m (contraste {r['contraste']}, se repite {r['igual']}); de cerca {d}" + ("" if ok else ": no es la pared"))
        if ok: R[n] = r
    if not R: return 0
    m = max(R, key=lambda n: (R[n]["u1"] - R[n]["u0"]) * R[n]["igual"] * R[n]["contraste"]); r0 = R[m]; cl = max((c for _, _, c in r0["rayas"]), key=sum); k = np.array(pintura(list(cl)), float) / np.maximum(1.0, cl); q0 = dict(r0, rayas=[(a, b, np.clip(np.array(c) * k, 0, 250)) for a, b, c in r0["rayas"]]); f = "papel_rayas.png"
    Image.fromarray(pieza(q0)).save(t.ruta("texturas", f)); A = pieza(q0).reshape(-1, 3); me = [int(v) for v in A.mean(0)]; H = float(esc["medidas"]["alto"]); n_ = 0
    for q_, k_ in (("z1", 0), ("z0", 1)):                                      # en una habitación van todas a la misma altura: donde el borde no se ha visto, el de las demás
        vi = [r[q_] for r in R.values() if r["bordes"][k_]]
        for r in R.values():
            if vi and not r["bordes"][k_]: r[q_] = float(np.median(vi))
            elif len(vi) > 1 and abs(r[q_] - np.median(vi)) < 0.25: r[q_] = float(np.median(vi))
    for w in esc["paredes"]:
        r = R.get(w["nombre"])
        if not r: continue
        an, ig = r["cada"], f
        if abs(an / r0["cada"] - 1) > 0.20: ig = f"papel_rayas_{w['nombre']}.png"; c2 = max((c for _, _, c in r["rayas"]), key=sum); k2 = np.array(pintura(list(c2)), float) / np.maximum(1.0, c2); Image.fromarray(pieza(dict(r, rayas=[(a, b, np.clip(np.array(c) * k2, 0, 250)) for a, b, c in r["rayas"]]))).save(t.ruta("texturas", ig)); fu = r["fase"]
        else:                                                                 # la misma pieza que en la otra pared: solo cambia dónde empieza
            n = 200; x = (np.arange(n) + .5) / n; per = lambda q: np.array([next((sum(c) for a, b, c in q["rayas"] if a <= v < b or a <= v + 1 < b), 0) for v in x], float); a, b = per(r0), per(r); a, b = a - a.mean(), b - b.mean(); s = int(np.argmax([float((a * np.roll(b, -j)).sum()) for j in range(n)])); fu = r["fase"] + s / n * an
        L = math.dist(w["a"], w["b"]); im, li, p = W[w["nombre"]]; h = li.shape[0]; w["papel"] = dict(img=ig, ancho=round(float(an), 5), alto=0.5, fu=round(float(fu), 4), fz=0.0, z0=round(r["z0"], 3) if r["z0"] > 0.15 else 0.0, z1=round(min(H, r["z1"]), 3) if r["z1"] < H - 0.12 else H, u0=round(r["u0"], 3) if r["u0"] > 0.12 else 0.0, u1=round(r["u1"], 3) if r["u1"] < L - 0.15 else float(L), color=me, rayas=True); n_ += 1; fuera = li.copy(); fuera[max(0, h - int((r["z1"] + 0.05) * p)):h - int(max(0.0, r["z0"] - 0.05) * p)] = False
        if fuera.sum() > 0.10 * p * p: q = im[fuera]; kk = (q // 16).astype(int); kk = kk[:, 0] * 256 + kk[:, 1] * 16 + kk[:, 2]; bi = np.bincount(kk); w["color_liso"] = pintura([int(v) for v in np.median(q[kk == int(bi.argmax())], 0)])
        elif not w.get("color_liso"): w["color_liso"] = [int(v) for v in np.clip(np.array(cl) * k, 0, 250)]
    t.log(f"paredes a rayas: {n_}, cada {100 * r0['cada']:.1f} cm, " + ", ".join(f"{100 * (b - a) * r0['cada']:.1f} cm de {[int(v) for v in c]}" for a, b, c in q0["rayas"])); return n_
