"""(24 dic) Las alfombras, con su borde de verdad. El detector dice «por aquí hay una»; su sitio, su giro y su tamaño salen del color de la planta enderezada:
el rectángulo que más alfombra coge y menos suelo, contando como «no se sabe» lo que tapan los muebles. Lo que tapa una silla o unas pesas se rellena con la propia alfombra."""
import math, numpy as np
from PIL import Image
from scipy import ndimage
from comun import CFG


def _lab(z):
    a = np.clip(np.asarray(z, np.float32) / 255, 0, 1); a = np.where(a > 0.04045, ((a + 0.055) / 1.055) ** 2.4, a / 12.92) @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]], np.float32)
    a = np.cbrt(np.maximum(a / np.array([.9505, 1, 1.089], np.float32), 1e-4)); return np.stack([116 * a[..., 1] - 16, 500 * (a[..., 0] - a[..., 1]), 200 * (a[..., 1] - a[..., 2])], -1)


def _rect(S):
    """el rectángulo de mayor suma (Kadane en dos dimensiones) → (suma, f0, f1, c0, c1), f1 y c1 sin incluir"""
    h, w = S.shape; A = np.vstack([np.zeros((1, w)), S.cumsum(0)]); mej = (-1e9, 0, 0, 0, 0)
    for f0 in range(h):
        F = A[f0 + 1:] - A[f0]                                                # cada fila: suma por columnas de f0 a f1
        C = np.hstack([np.zeros((len(F), 1)), F.cumsum(1)]); m = np.minimum.accumulate(C[:, :-1], 1); d = C[:, 1:] - m; k = d.argmax(1); v = d[np.arange(len(F)), k]; i = int(v.argmax())
        if v[i] > mej[0]: c1 = int(k[i]) + 1; c0 = int(np.argmin(C[i, :c1])); mej = (float(v[i]), f0, f0 + 1 + i, c0, c1)
    return mej


def _parecida(im, libre, nucleo, px, c=0.05):
    """por cuadros de 5 cm: +1 si es como la alfombra, −1 si es como el suelo de fuera, 0 si no se ve. Con el color y con lo revuelto que está (una alfombra con dibujo)"""
    n = max(2, int(round(c * px))); h, w = im.shape[0] // n, im.shape[1] // n; L = _lab(im[:h * n, :w * n]).reshape(h, n, w, n, 3).transpose(0, 2, 1, 3, 4).reshape(h, w, n * n, 3); v = libre[:h * n, :w * n].reshape(h, n, w, n).transpose(0, 2, 1, 3).reshape(h, w, n * n)
    ve = v.mean(2) > 0.6; M = np.where(v[..., None], L, np.nan)
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings(): warnings.simplefilter("ignore"); m = np.nanmedian(M, 2); s = np.nanstd(M[..., 0], 2)
    m[~ve] = 0; s = np.where(ve, s, 0); F = np.concatenate([m * [0.55, 1.6, 1.6], s[..., None] * 0.8], -1); nu = nucleo[:h * n, :w * n].reshape(h, n, w, n).mean((1, 3)) > 0.6; D, E = nu & ve, ~ndimage.binary_dilation(nu, iterations=2) & ve
    return F, ve, D, E, n


def _k_medias(P, k, semilla=0, v=12):
    r = np.random.default_rng(semilla); C = [P[r.integers(len(P))]]
    for _ in range(k - 1): d = np.min([((P - c) ** 2).sum(1) for c in C], 0); C.append(P[int(d.argmax())] if d.max() > 0 else P[r.integers(len(P))])
    C = np.array(C)
    for _ in range(v):
        q = ((P[:, None] - C[None]) ** 2).sum(2).argmin(1)
        for i in range(k):
            if (q == i).any(): C[i] = np.median(P[q == i], 0)
    return C


def ajustar(im, libre, caja, px, dentro=None):
    """im: planta enderezada (fila 0 = arriba); libre: donde se ve el suelo sin nada encima; caja: (x0, y0, x1, y1) en puntos, lo que dijo el detector. → dict(cx, cy, an, al, giro (grados), nota…) en puntos, o None"""
    h, w = libre.shape; x0, y0, x1, y1 = [int(v) for v in caja]; nu = np.zeros((h, w), bool); ex, ey = 0.2 * (x1 - x0), 0.2 * (y1 - y0); nu[max(0, int(y0 + ey)):int(y1 - ey), max(0, int(x0 + ex)):int(x1 - ex)] = True; li = libre if dentro is None else libre & dentro
    F, ve, D, E, n = _parecida(im, li, nu, px); a = int(0.45 * px); ce = np.zeros((h, w), bool); ce[max(0, y0 - a):y1 + a, max(0, x0 - a):x1 + a] = True; ce = ce[:E.shape[0] * n, :E.shape[1] * n].reshape(E.shape[0], n, E.shape[1], n).mean((1, 3)) > 0.5
    fu = E & ce; dentro_ = np.zeros((h, w), bool); dentro_[max(0, y0):y1, max(0, x0):x1] = True; dentro_ = dentro_[:E.shape[0] * n, :E.shape[1] * n].reshape(E.shape[0], n, E.shape[1], n).mean((1, 3)) > 0.5
    if (fu & ~dentro_).sum() >= 12: E = fu & ~dentro_                         # el suelo de fuera, el de alrededor del recuadro (no el del pasillo)
    elif fu.sum() >= 12: E = fu
    if D.sum() < 12 or E.sum() < 12: return None
    Ca, Cs = _k_medias(F[D], 3 if D.sum() > 120 else 2 if D.sum() > 40 else 1), _k_medias(F[E], 3 if E.sum() > 60 else 1); cuantos = lambda P, C: np.bincount(((P[:, None] - C[None]) ** 2).sum(2).argmin(1), minlength=len(C)) / len(P)
    na, ns, lejos = cuantos(F[D], Ca), cuantos(F[E], Cs), np.sqrt(((Ca[:, None] - Cs[None]) ** 2).sum(-1)); qa, qs = np.ones(len(Ca), bool), np.ones(len(Cs), bool)
    for i in range(len(Ca)):                                                  # el mismo color dentro y fuera: es de quien más tenga (un trozo de alfombra que asoma fuera del recuadro, o suelo que se cuela en una esquina)
        for j in range(len(Cs)):
            if lejos[i, j] < 8:
                if na[i] > ns[j]: qs[j] = False
                else: qa[i] = False
    if not qa.any() or not qs.any(): return None
    Ca, Cs, lejos = Ca[qa], Cs[qs], lejos[qa][:, qs]; da = np.sqrt(((F[:, :, None] - Ca) ** 2).sum(-1).min(-1))
    ds = np.sqrt(((F[:, :, None] - Cs) ** 2).sum(-1).min(-1)); S = np.where(ve, np.clip((ds - da) / np.maximum(3.0, 0.5 * (ds + da)), -1, 1), 0.0); S = np.where(ve, S, -0.04); mej = None
    for a in list(range(-42, 45, 6)):
        R = ndimage.rotate(S, a, reshape=True, order=0, cval=-0.3) if a else S; s, f0, f1, c0, c1 = _rect(R); s *= 1.0 if a == 0 else 0.95   # (casi todas van rectas)
        if mej is None or s > mej[0]: mej = (s, a, f0, f1, c0, c1, R.shape)
    a0 = mej[1]
    if a0:
        for a in (a0 - 4, a0 - 2, a0 + 2, a0 + 4):
            R = ndimage.rotate(S, a, reshape=True, order=0, cval=-0.3); s, f0, f1, c0, c1 = _rect(R); s *= 0.95
            if s > mej[0]: mej = (s, a, f0, f1, c0, c1, R.shape)
    s, a, f0, f1, c0, c1, sh = mej; H, W = S.shape; R = ndimage.rotate(S, a, reshape=True, order=0, cval=0.0) if a else S; Vr = ndimage.rotate(ve.astype(np.float32), a, reshape=True, order=0, cval=0.0) > 0.5 if a else ve
    de, den = R[f0:f1, c0:c1], Vr[f0:f1, c0:c1]
    if den.sum() < 12 or de[den].mean() < 0.35: return None
    B = []                                                                    # los bordes que se ven: dentro alfombra, fuera suelo
    for q_in, q_out in ((np.s_[f0:f0 + 1, c0:c1], np.s_[f0 - 2:f0 - 1, c0:c1]), (np.s_[f1 - 1:f1, c0:c1], np.s_[f1 + 1:f1 + 2, c0:c1]), (np.s_[f0:f1, c0:c0 + 1], np.s_[f0:f1, c0 - 2:c0 - 1]), (np.s_[f0:f1, c1 - 1:c1], np.s_[f0:f1, c1 + 1:c1 + 2])):
        if min(q_out[0].start, q_out[1].start) < 0 or q_out[0].stop > R.shape[0] or q_out[1].stop > R.shape[1]: B.append(None); continue
        i, o, vi, vo = R[q_in].ravel(), R[q_out].ravel(), Vr[q_in].ravel(), Vr[q_out].ravel(); ok = vi & vo; B.append(None if ok.sum() < max(3, 0.12 * len(ok)) else float(((i[ok] > 0.05) & (o[ok] < -0.05)).mean()))
    th = math.radians(a); cy, cx = (f0 + f1) / 2 - R.shape[0] / 2, (c0 + c1) / 2 - R.shape[1] / 2                # de la imagen girada a la derecha (ndimage gira en sentido contrario al reloj con la fila hacia abajo)
    X, Y = cx * math.cos(th) - cy * math.sin(th) + W / 2, cx * math.sin(th) + cy * math.cos(th) + H / 2
    return dict(cx=X * n, cy=Y * n, an=(c1 - c0) * n, al=(f1 - f0) * n, giro=-float(a), dentro=float(de[den].mean()), visto=float(den.mean()), bordes=B, contraste=float(np.median(lejos)), redonda=es_redonda(de, den))


def es_redonda(de, den):
    """(24 dic) una alfombra redonda (u ovalada) dentro de su rectángulo: alfombra en el óvalo y suelo en las esquinas. de: +1 alfombra, −1 suelo; den: dónde se ve"""
    h, w = de.shape
    if min(h, w) < 8 or max(h, w) > 1.8 * min(h, w): return False
    y, x = np.mgrid[0:h, 0:w]; r = np.hypot((x + .5) / w * 2 - 1, (y + .5) / h * 2 - 1); E = [(r > 1.08) & den & (x < w / 2 if i % 2 else x >= w / 2) & (y < h / 2 if i // 2 else y >= h / 2) for i in range(4)]; V = [float(de[e].mean()) for e in E if e.sum() >= max(3, 0.012 * h * w)]; d = (r < 0.95) & den
    return len(V) >= 2 and max(V) < -0.05 and float(np.mean(V)) < -0.25 and d.sum() > 0.15 * h * w and float(de[d].mean()) > 0.45


CLASES = {"peluda": ["a thick shaggy rug with long pile", "a fluffy shag carpet rug"], "lisa": ["a plain solid-colour short pile rug", "a plain flat rug of one colour"], "dibujo": ["a rug with a geometric pattern", "a striped rug", "a rug with an abstract pattern"],
          "persa": ["a persian oriental rug", "a traditional rug with a medallion and borders"], "yute": ["a jute rug", "a woven sisal or seagrass rug"], "oveja": ["a sheepskin rug", "a white faux fur sheepskin on the floor"]}


DE_ARRIBA = {"dibujo": ["a patterned rug seen from above", "a rug with stripes seen from above", "a colourful kilim rug seen from above", "a rug with curved lines"], "persa": ["a persian oriental rug seen from above"], "lisa": ["a plain rug of a single colour seen from above", "a plain carpet texture"], "peluda": ["a plain shaggy rug seen from above"],
             "oveja": ["a white sheepskin fur seen from above"], "suelo": ["a wooden floor seen from above", "a tiled floor", "a stone floor tile"], "plastico": ["a transparent plastic mat on a wooden floor"], "cosas": ["chair legs on a plain rug", "furniture on a plain carpet"]}


def de_arriba(t, o):
    """(25 dic) qué parece la alfombra ya enderezada, que siempre es ella: en las fotos sueltas, la mesa de encima la tapa (un kilim con el sol dando a medias salía liso y beis; una losa de pizarra y un parqué, alfombras) → (notas, su dibujo para teñir el pelo o None, contraste) o None"""
    import plantas, verificador
    f = (o.get("texturas") or {}).get("arriba")
    if not f: return None
    I = np.asarray(Image.open(t.ruta("texturas", f)).convert("RGB")); h, w = I.shape[:2]; m = int(0.08 * min(h, w)); A = Image.fromarray(np.ascontiguousarray(I[m:h - m, m:w - m])); return (plantas._notas(verificador._siglip(), [A, A.rotate(90, expand=True)], DE_ARRIBA), *dibujo_de_pelo(I, w / max(0.1, o["caja"]["sx"])))


def muchos_colores(I, px):
    """(31 dic) qué parte de la alfombra se aparta mucho del color de en medio (sin contar la luz) → 0..1. Una infantil de bloques de colores da 0,31 y 0,35; las lisas y las persas, menos de 0,15"""
    q = ndimage.uniform_filter(np.asarray(I).astype(np.float32), (max(3, int(0.06 * px)),) * 2 + (0,)); s = max(1, int(0.04 * px)); c = _lab(q[::s, ::s].reshape(-1, 3))[:, 1:]
    return float((np.linalg.norm(c - np.median(c, 0), axis=1) > 20).mean())


def segun_arriba(k, d, contraste, colores=0.0):
    """k: la clase por las fotos sueltas (o None); d: notas de la foto enderezada → la clase buena, o "suelo" si no es una alfombra"""
    pd, liso = d["dibujo"] + d["persa"], d["lisa"] + d["peluda"] + d["oveja"]; de = "persa" if d["persa"] > d["dibujo"] else "dibujo"
    if d["suelo"] > 0.70 and pd < 0.10 and liso < 0.22: return "suelo"
    if k is None and CFG.get("alfombra_de_verdad", True) and pd + liso < 0.35: return "suelo"      # (29 dic) nadie la vio en las fotos sueltas y desde arriba es suelo con sillas: salía una de pelo marrón en la cocina
    if k is None: return de if pd > 0.5 and contraste > 0.42 else max(("lisa", "peluda", "oveja"), key=d.get)
    if k in ("lisa", "oveja", "yute") and pd > 0.60 and contraste > 0.42: return de
    if k in ("lisa", "yute") and pd > 0.25 and colores > 0.20 and contraste > 0.42 and d.get("cosas", 0) < 0.60 and CFG.get("alfombra_de_colores", True): return "dibujo"      # (31 dic) media alfombra infantil tapada: la nota no llega (0,31), pero ninguna lisa junta las dos cosas (26 alfombras miradas)
    if k == "peluda" and (pd > 0.60 and contraste > 0.42 or pd > 0.35 and contraste > 0.85): return "peluda con dibujo"      # (26 dic) con rayas blancas sobre marrón, el pelo tira de la nota (0,56) pero el contraste no engaña (1,14; las de un solo color, con patas encima y todo, no juntan las dos cosas)
    return "dibujo" if k == "oveja" and liso + pd < 0.30 else k


PARQUET = {"parquet": ["a mosaic parquet floor made of small wooden squares", "a herringbone parquet floor", "wooden floor boards seen from above", "a wooden parquet floor lit by a lamp"],
           "alfombra": ["a patterned rug", "a carpet with a border seen from above", "a fluffy rug", "a plain rug", "a jute rug"], "otro": ["a tiled floor", "furniture legs", "a blanket"]}


def es_parquet(t, o, notas=None):
    """(30 dic) el trozo de parquet que ilumina la lámpara salía como una alfombra naranja con dibujo. En 31 alfombras de 28 casas solo dos pasan de 0,70 (0,86 y 1,00) y las dos eran suelo; la siguiente, 0,44 → probabilidad"""
    f = (o.get("texturas") or {}).get("arriba")
    if not f: return 0.0
    if notas is None:
        import plantas, verificador
        notas = lambda i: plantas._notas(verificador._siglip(), [i], PARQUET)
    return float(notas(Image.open(t.ruta("texturas", f)).convert("RGB"))["parquet"])


def clase(t, o, cams, X):
    """(24 dic) de qué es la alfombra, mirándola en sus fotos: de pelo largo, de pelo corto, con dibujo, persa, de yute o de piel de oveja → o["clase"], y si es de un solo color no se le pega la foto (llevaba pintados los reflejos y las sombras)"""
    import plantas, verificador
    b = o["caja"]; F = [f[0] for f in verificador.recortes(cams, dict(caja=dict(b, z0=0.0, z1=0.03)), X, n=4)]; f0, z1 = (o.get("texturas") or {}).get("arriba"), b["z1"]; r = de_arriba(t, o) if CFG.get("alfombra_de_arriba", True) else None
    if CFG.get("alfombra_o_parquet", True):
        p_ = es_parquet(t, o)
        if p_ > 0.70: o["_es_suelo"] = True; t.log(f"{o.get('nombre', 'alfombra')}: es parquet, no una alfombra ({p_:.2f})"); return "suelo"
    if not F and not r: return None
    k = _con(t, o, plantas._notas(verificador._siglip(), F, CLASES)) if F else None
    if not r: return k
    d, dib, c = r; I_ = np.asarray(Image.open(t.ruta("texturas", f0)).convert("RGB")); mc = muchos_colores(I_, I_.shape[1] / max(0.1, b["sx"])); n = segun_arriba(k, d, c, mc)
    if n == k: return k
    t.log(f"{o.get('nombre', 'alfombra')}: enderezada parece {n} y no {k} (" + ", ".join(f"{a_} {x:.2f}" for a_, x in sorted(d.items(), key=lambda q: -q[1])[:3]) + f"; contraste {c:.2f}, colores {mc:.2f})")
    if n == "suelo": o["_es_suelo"] = True; return n
    if n == "peluda con dibujo":
        if dib is not None: n_ = f"obj{o['id']}_pelo.jpg"; Image.fromarray(np.ascontiguousarray(dib)).save(t.ruta("texturas", n_), quality=94); o.setdefault("texturas", {})["arriba"] = n_
        return n
    o["clase"] = n
    if n in ("dibujo", "persa"): o.setdefault("texturas", {})["arriba"] = f0; o["caja"]["z1"] = z1
    elif n == "peluda": o["caja"]["z1"] = 0.035
    return n


def dibujo_de_pelo(I, px, borde=0.035, minimo=0.42):
    """(25 dic) el dibujo de una alfombra de pelo (rayas blancas sobre marrón), para teñir cada mechón de su color: la foto sin sus luces ni las sombras entre los pelos, y sin el borde, que a veces es ya el suelo → (imagen, contraste) o (None, contraste) si es de un solo color"""
    a = np.asarray(I).astype(np.float32); h, w = a.shape[:2]; n = max(2, int(borde * px))
    if min(h, w) < 8 * n: return None, 0.0
    s2 = max(2, int(0.02 * px)); L_ = []
    for v in (a, a[::-1], a.transpose(1, 0, 2), a[:, ::-1].transpose(1, 0, 2)):      # si la medida se pasó un dedo, el canto es ya del suelo o del hogar de la chimenea: se nota porque cambia de golpe a todo lo largo
        q = ndimage.uniform_filter1d(v[:int(0.12 * px) + s2], max(1, s2 // 2), axis=0); d = [float(np.median(np.abs(q[i] - q[i + s2]).mean(-1))) for i in range(int(0.09 * px))]; m = [i for i in range(len(d)) if d[i] > 15]; L_.append(max(n, m[-1] + s2) if m else n)
    a = np.pad(a[L_[0]:h - L_[1], L_[2]:w - L_[3]], ((L_[0], L_[1]), (L_[2], L_[3]), (0, 0)), mode="edge"); f = lambda s: np.stack([ndimage.gaussian_filter(a[..., k], s * px, mode="nearest") for k in range(3)], -1)
    b = f(0.018); l = np.log(b @ np.array([.3, .59, .11], np.float32) + 8); l = l - ndimage.gaussian_filter(l, 0.60 * px, mode="nearest"); c = float(np.percentile(l, 96) - np.percentile(l, 8)); t_ = np.log((b[..., 0] + 12) / (b[..., 2] + 12)); c = max(c, 1.3 * float(np.percentile(t_, 96) - np.percentile(t_, 8)))
    return (np.clip(f(0.006), 0, 255).astype(np.uint8) if c > minimo else None), round(c, 2)


def _con(t, o, d):
    """de las notas de cada clase a la clase, con lo que se sabe de la alfombra (color, tamaño y si en la foto enderezada es irregular)"""
    b = o["caja"]; d = dict(d); c0 = o.get("color") or (150, 150, 150); area = b["sx"] * b["sy"]
    if max(b["sx"], b["sy"]) > 1.9 or max(c0) < 120: d["peluda"] = d.get("peluda", 0) + (d.pop("oveja", 0) if max(c0) >= 120 else 0 * d.pop("oveja", 0))      # una piel de oveja ni es negra ni mide dos metros
    k = max(d, key=d.get)
    if k in ("lisa", "peluda") and d.get("dibujo", 0) + d.get("persa", 0) < 0.35: k = "peluda" if d.get("peluda", 0) > (0.55 if o.get("irregular") and (d.get("peluda", 0) > 0.36 or not CFG.get("alfombra_de_verdad", True)) else 1.0) * d.get("lisa", 0) and not (area < 0.6 and d.get("peluda", 0) < 0.5) else "lisa"      # de un solo color pero desigual de cerca: es el pelo
    o["clase"] = k; c = o.get("color")
    if k in ("peluda", "lisa", "yute", "oveja"): (o.get("texturas") or {}).pop("arriba", None)
    if k == "oveja" and c and max(c) - min(c) > 0.2 * max(c): m = sum(c) / 3; o["color"] = [int(m + (v - m) * 0.4) for v in c]
    if k == "peluda": o["caja"]["z1"] = 0.035
    t.log(f"{o.get('nombre', 'alfombra')}: {k}{', redonda' if o.get('forma') == 'redonda' else ''} (" + ", ".join(f"{a_} {x:.2f}" for a_, x in sorted(d.items(), key=lambda q: -q[1])[:3]) + ")"); return k


def como_la_moqueta(o, suelo, tope=16.0):
    """(29 dic) una alfombra sin dibujo del mismo color que la moqueta es la propia moqueta, a la sombra de un mueble o donde le da el sol"""
    if o.get("entera"): return False                                          # vista con sus cuatro lados: una de pelo beis sobre una moqueta beis sí es una alfombra (42898024)
    if o["tipo"] != "alfombra" or o.get("clase") not in ("lisa", "peluda", None) or (suelo or {}).get("tipo") != "moqueta" or not suelo.get("color") or not o.get("color"): return False
    from colores_vistos import lab
    a, b = np.log(np.maximum(np.array(o["color"][:3], float), 6)), np.log(np.maximum(np.array(suelo["color"][:3], float), 6)); cl = float(a.mean() - b.mean()); d = (a - a.mean()) - (b - b.mean()); K = o.get("caja") or {}
    if o.get("clase") == "lisa" and 0 < cl < 0.42 and float(np.abs(d).max()) < 0.05 and K.get("sx", 0) * K.get("sy", 0) > 3.5: return True      # (1 ene) grande, lisa, del mismo tono y solo más clara: es donde da el sol del ventanal (48458452: la moqueta salía partida en dos)
    return float(np.linalg.norm(np.array(lab(np.array(o["color"][:3], float)), float) - np.array(lab(np.array(suelo["color"][:3], float)), float))) < tope


def buena(q, px, area):
    """¿es una alfombra o una mancha de luz? Dos bordes claros (o uno solo, si los muebles tapan los demás, pero de un color muy distinto al suelo), medidas de alfombra y que no sea media habitación"""
    an, al = q["an"] / px, q["al"] / px; B = [b for b in q["bordes"] if b is not None]
    return 0.35 < min(an, al) and 0.5 < max(an, al) < 4.6 and an * al < 0.72 * area and q["dentro"] > 0.45 and q["visto"] > 0.2 and (sum(b > 0.55 for b in B) >= 2 or sum(b > 0.8 for b in B) == 1 and q["dentro"] > 0.8 and q["contraste"] > 18)


def _casa(A, M, B, N, minimo):
    """A, B: (h, w, c); M, N: dónde se ven. Para cada desplazamiento de B sobre A, cuánto casan donde se ven las dos (correlación con máscara, por Fourier; Padfield 2012) → (mapa de −1 a 1, mapa de cuánto se solapan)"""
    h, w = M.shape; S = (2 * h, 2 * w); F = lambda x: np.fft.rfft2(x, S); I = lambda x: np.fft.irfft2(x, S); m, n = M.astype(float), N.astype(float); Fm, Fn = F(m), np.conj(F(n)); so = np.maximum(I(Fm * Fn), 1e-6); T = 0.0
    for k in range(A.shape[2]):
        a, b = A[..., k] * m, B[..., k] * n; Fa, Fb = F(a), np.conj(F(b)); sa, sb = I(Fa * Fn), I(Fm * Fb); va, vb = I(F(a * a) * Fn) - sa * sa / so, I(Fm * np.conj(F(b * b))) - sb * sb / so; T = T + (I(Fa * Fb) - sa * sb / so) / np.sqrt(np.maximum(va, 1e-3) * np.maximum(vb, 1e-3) + 1e-3)
    T = np.where(so > minimo * h * w, T / A.shape[2], -1.0); return np.clip(T, -1, 1), so / (h * w)


def _corr(a, b, m):
    """cuánto casan dos trozos donde dice m (−1 a 1), a la vez en claro/oscuro y en color"""
    x, y = a[m], b[m]; x, y = x - x.mean(0), y - y.mean(0); return float((x * y).sum() / max(1e-3, math.sqrt(float((x * x).sum()) * float((y * y).sum()))))


def _cenefa(h, w, g_, dy, dx, ancho=0.26, margen=0.07):
    """la cenefa del borde no se copia en medio de la alfombra (en una persa salía una segunda cenefa cruzada) → dónde vale lo que se trae con ese giro y ese desplazamiento"""
    y, x = np.ogrid[:h, :w]; y0, x0 = y - dy, x - dx; y0, x0 = (y0 if g_[0] > 0 else h - 1 - y0), (x0 if g_[1] > 0 else w - 1 - x0); m = min(h, w); d = lambda a, b: np.minimum(np.minimum(a, h - 1 - a), np.minimum(b, w - 1 - b)) / m
    de, da = d(y0, x0), d(y, x); return ~((de < ancho) & (da > de + margen))


def completar_dibujo(ti, ok, px, veces=10, minimo=0.38, solape=0.10):
    """(25 dic) lo que no se ve de una alfombra con dibujo (debajo de un sillón, o quemado por el sol) se copia de otro trozo de la misma alfombra: girado, en espejo o corrido (un kilim repite sus paneles; una persa es simétrica respecto a su centro).
    Tiene que casar con la alfombra entera y también, de cerca, con lo que rodea al hueco → (imagen, lo que ya está puesto)"""
    h, w = ok.shape; k = max(1, int(round(0.012 * px))); ti = np.asarray(ti).copy(); ok = ok.copy(); H, W = h // k, w // k
    if min(H, W) < 12: return ti, ok
    re = lambda x: x[:H * k, :W * k].reshape(H, k, W, k, -1).mean((1, 3)); lab = lambda x: np.stack([x @ [.3, .59, .11], 0.8 * (x[..., 0] - x[..., 1]), 0.8 * (x[..., 1] - x[..., 2])], -1); G = ((1, 1), (-1, -1), (-1, 1), (1, -1)); vi = ok.copy(); r = max(2, int(0.06 * px / k)); an = max(2, int(round(0.09 * px / k)))
    for _ in range(veces):
        falta = ~ok
        if falta.mean() < 0.01: break
        a0 = re(ti.astype(np.float32)); a0 = np.stack([ndimage.gaussian_filter(a0[..., c], 0.8) for c in range(3)], -1); A = lab(a0); en = re(ok[..., None].astype(np.float32))[..., 0] > 0.9; M = re(vi[..., None].astype(np.float32))[..., 0] > 0.9; fa = ~en; me = None; Ff = np.fft.rfft2(fa.astype(float), (2 * H, 2 * W))
        if M.mean() < 0.2: break
        for g_ in G:
            B, N = A[::g_[0], ::g_[1]], M[::g_[0], ::g_[1]]; T, so = _casa(A, M, B, N, solape); ga = np.clip(np.fft.irfft2(Ff * np.conj(np.fft.rfft2(N.astype(float), (2 * H, 2 * W))), (2 * H, 2 * W)) / max(1, fa.sum()), 0, 1); T = T.copy()
            if g_ == (1, 1): T[:r, :r] = T[-r:, :r] = T[:r, -r:] = T[-r:, -r:] = -1      # (correrse un dedo siempre casa)
            P = np.where((T > (0.10 if g_ != (1, 1) else minimo)) & (ga > 0.04), T * ga ** 0.35, -1.0); C = []; Q = P.copy()
            for _c in range(7):
                y, x = divmod(int(Q.argmax()), 2 * W)
                if Q[y, x] <= 0: break
                C.append((y - 2 * H if y >= H else y, x - 2 * W if x >= W else x)); yy, xx = np.ogrid[:2 * H, :2 * W]; Q[(np.minimum(np.abs(yy - y), 2 * H - np.abs(yy - y)) <= 2) & (np.minimum(np.abs(xx - x), 2 * W - np.abs(xx - x)) <= 2)] = -1
            if g_ != (1, 1): D_ = [(a, b) for a in range(-3, 4) for b in range(-3, 4)]; C.append(max(D_, key=lambda q: T[q[0], q[1]]))      # respecto a su centro (con un par de dedos de error al medirla)
            for dy, dx in C:
                y0, y1, x0, x1 = max(0, dy), H + min(0, dy), max(0, dx), W + min(0, dx); B2, N2 = np.zeros_like(A), np.zeros((H, W), bool); B2[y0:y1, x0:x1] = B[y0 - dy:y1 - dy, x0 - dx:x1 - dx]; N2[y0:y1, x0:x1] = N[y0 - dy:y1 - dy, x0 - dx:x1 - dx]; p = fa & N2 & _cenefa(H, W, g_, dy, dx)
                if p.sum() < 0.03 * H * W and p.sum() < 0.5 * fa.sum(): continue
                ce = ndimage.binary_dilation(p, iterations=an) & en & N2; g2 = p.sum() / max(1, fa.sum())
                if ce.sum() < 0.25 * an * math.sqrt(p.sum()): continue
                c = _corr(A, B2, ce); t_ = float(T[dy, dx]); centro = g_ != (1, 1) and max(abs(dy), abs(dx)) <= 3; n = c * 0.7 + 0.3 * t_ + (0.12 if centro else 0.0)
                if n > minimo and c > 0.32 and (me is None or n * g2 ** 0.25 > me[0]): me = (n * g2 ** 0.25, g_, dy, dx, round(c, 2), round(t_, 2))
        if me is None:
            if vi is ok or (vi == ok).all(): break
            vi = ok.copy(); continue                                          # ya no hay más de lo visto: se tira de lo que ya se ha puesto
        _, g_, dy, dx, *_r = me; Z, V = ti[::g_[0], ::g_[1]], vi[::g_[0], ::g_[1]]; dy_ = dy * k - (h - H * k if g_[0] < 0 else 0); dx_ = dx * k - (w - W * k if g_[1] < 0 else 0); yy, xx = np.mgrid[0:h, 0:w]; ys, xs = yy - dy_, xx - dx_; de = (ys >= 0) & (ys < h) & (xs >= 0) & (xs < w); q = np.zeros((h, w), bool); q[de] = V[ys[de], xs[de]]; p = falta & ndimage.binary_erosion(q, iterations=2) & _cenefa(h, w, g_, dy_, dx_)
        if p.mean() < 0.004: break
        if CFG.get("_ver_alfombra"): print("   copia", me[1:], round(float(p.mean()), 3))
        ti[p] = Z[ys[p], xs[p]]; ok = ok | p
    return ti, ok


def por_reflejo(ti, ok, px, paso=0.08):
    """lo que aún falta, de fuera adentro, con el reflejo de lo que tiene al lado (copiar el último punto visto dejaba franjas)"""
    ti, ok = np.asarray(ti).copy(), ok.copy(); h, w = ok.shape
    for _ in range(40):
        if ok.all(): break
        d, ij = ndimage.distance_transform_edt(~ok, return_indices=True); p = ~ok & (d <= paso * px); y, x = np.where(p); y2, x2 = 2 * ij[0][p] - y, 2 * ij[1][p] - x; de = (y2 >= 0) & (y2 < h) & (x2 >= 0) & (x2 < w); b = np.zeros(len(y), bool); b[de] = ok[y2[de], x2[de]]; y2, x2 = np.where(b, y2, ij[0][p]), np.where(b, x2, ij[1][p]); ti[y, x] = ti[y2, x2]; ok = ok | p
    return ti


def manchas(m, px, radio=0.045):
    """(26 dic) de lo que no casa con la nube (m, a cuadros de diez centímetros), solo las manchas de verdad: un cuadro suelto en mitad del dibujo es una raya blanca donde la nube tiene una marrón"""
    r = max(2, int(round(radio * px * 1.3))); d = ndimage.distance_transform_edt(np.pad(m, r, mode="edge")) > r; return ndimage.distance_transform_edt(~d)[r:-r, r:-r] <= r + 0.015 * px if d.any() else np.zeros(m.shape, bool)


def quemado(ti, ok, px):
    """(25 dic) lo que el sol deja en blanco no es el color de la alfombra: cuenta como no visto, salvo que sea blanca de verdad → máscara"""
    m = ti.min(2); q = ndimage.binary_opening(m > 236, iterations=max(1, int(0.01 * px))); q = q | (ndimage.binary_dilation(q, iterations=max(2, int(0.045 * px))) & (m > 205)); q = ndimage.binary_dilation(q, iterations=max(1, int(0.01 * px)))
    re = ok & ~q; return q if 0.02 < (q & ok).sum() / max(1, ok.sum()) and re.mean() > 0.25 and np.median(ti[re].min(1)) < 200 else np.zeros(ok.shape, bool)


def rellenar(ti, ok, px):
    """la foto de la alfombra (ti) con lo que no se ve (~ok) completado: si es lisa o moteada, tejiendo más de lo mismo; si lleva dibujo, con su lado simétrico; y si no, con lo de al lado → (imagen, qué se ha hecho)"""
    import materiales as ma
    ti = ti.copy(); h, w = ok.shape
    if ok.mean() < 0.12: return None, "no se ve"
    T, k = ma.mejores_trozos(ti, ok, px, lados=(0.35, 0.25, 0.18), n=6, tope=0.085)
    n = max(3, int(0.06 * px)); H, W = h // n, w // n; q = ma.sin_luz(ti, px, 0.35)[:H * n, :W * n].reshape(H, n, W, n, 3).transpose(0, 2, 1, 3, 4).reshape(H, W, -1, 3); v = ok[:H * n, :W * n].reshape(H, n, W, n).mean((1, 3)) > 0.9
    md = np.median(q, 2); pas = [np.abs(md[1:] - md[:-1]).max(-1)[v[1:] & v[:-1]], np.abs(md[:, 1:] - md[:, :-1]).max(-1)[v[:, 1:] & v[:, :-1]]]; pas = np.concatenate(pas) if len(pas) else np.zeros(0)
    lisa = v.sum() > 10 and len(pas) > 10 and float(np.percentile(pas, 80)) < 0.075 * max(40, np.median(q))      # ¿lisa? de un cuadro de 6 cm al de al lado apenas cambia (la luz cambia despacio; un dibujo, no)
    if lisa and T:
        G, c = ma.de_fotos(T, px, lado=1.0, minimo=0.03)
        if G is not None: return np.tile(G, (h // G.shape[0] + 1, w // G.shape[1] + 1, 1))[:h, :w], "lisa"
    if CFG.get("alfombra_se_repite", True): ti, ok = completar_dibujo(ti, ok, px)
    falta = ~ok
    for z, m in ((ti[::-1, ::-1], ok[::-1, ::-1]), (ti[::-1], ok[::-1]), (ti[:, ::-1], ok[:, ::-1])):          # ¿es simétrica?
        co = ok & m
        if co.mean() < 0.12: continue
        a, b = ndimage.gaussian_filter(ti.astype(np.float32).mean(2), 0.02 * px)[co], ndimage.gaussian_filter(z.astype(np.float32).mean(2), 0.02 * px)[co]
        if a.std() > 6 and np.corrcoef(a, b)[0, 1] > 0.6: p = falta & m; ti[p] = z[p]; falta &= ~m
    if falta.any() and falta.mean() < 0.8 and CFG.get("alfombra_se_repite", True): ti = por_reflejo(ti, ~falta, px)
    elif falta.any() and falta.mean() < 0.8:
        ij = ndimage.distance_transform_edt(falta, return_distances=False, return_indices=True); ti[falta] = ti[tuple(ij)][falta]; ti[falta] = ndimage.uniform_filter(ti.astype(np.float32), (9, 9, 0))[falta].astype(np.uint8)
    return ti, "con dibujo"
