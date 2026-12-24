"""(24 dic) Las alfombras, con su borde de verdad. El detector dice «por aquí hay una»; su sitio, su giro y su tamaño salen del color de la planta enderezada:
el rectángulo que más alfombra coge y menos suelo, contando como «no se sabe» lo que tapan los muebles. Lo que tapa una silla o unas pesas se rellena con la propia alfombra."""
import math, numpy as np
from PIL import Image
from scipy import ndimage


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


def clase(t, o, cams, X):
    """(24 dic) de qué es la alfombra, mirándola en sus fotos: de pelo largo, de pelo corto, con dibujo, persa, de yute o de piel de oveja → o["clase"], y si es de un solo color no se le pega la foto (llevaba pintados los reflejos y las sombras)"""
    import plantas, verificador
    b = o["caja"]; F = [f[0] for f in verificador.recortes(cams, dict(caja=dict(b, z0=0.0, z1=0.03)), X, n=4)]
    if not F: return None
    return _con(t, o, plantas._notas(verificador._siglip(), F, CLASES))


def _con(t, o, d):
    """de las notas de cada clase a la clase, con lo que se sabe de la alfombra (color, tamaño y si en la foto enderezada es irregular)"""
    b = o["caja"]; d = dict(d); c0 = o.get("color") or (150, 150, 150); area = b["sx"] * b["sy"]
    if max(b["sx"], b["sy"]) > 1.9 or max(c0) < 120: d["peluda"] = d.get("peluda", 0) + (d.pop("oveja", 0) if max(c0) >= 120 else 0 * d.pop("oveja", 0))      # una piel de oveja ni es negra ni mide dos metros
    k = max(d, key=d.get)
    if k in ("lisa", "peluda") and d.get("dibujo", 0) + d.get("persa", 0) < 0.35: k = "peluda" if d.get("peluda", 0) > (0.55 if o.get("irregular") else 1.0) * d.get("lisa", 0) and not (area < 0.6 and d.get("peluda", 0) < 0.5) else "lisa"      # de un solo color pero desigual de cerca: es el pelo
    o["clase"] = k; c = o.get("color")
    if k in ("peluda", "lisa", "yute", "oveja"): (o.get("texturas") or {}).pop("arriba", None)
    if k == "oveja" and c and max(c) - min(c) > 0.2 * max(c): m = sum(c) / 3; o["color"] = [int(m + (v - m) * 0.4) for v in c]
    if k == "peluda": o["caja"]["z1"] = 0.035
    t.log(f"{o.get('nombre', 'alfombra')}: {k}{', redonda' if o.get('forma') == 'redonda' else ''} (" + ", ".join(f"{a_} {x:.2f}" for a_, x in sorted(d.items(), key=lambda q: -q[1])[:3]) + ")"); return k


def buena(q, px, area):
    """¿es una alfombra o una mancha de luz? Dos bordes claros (o uno solo, si los muebles tapan los demás, pero de un color muy distinto al suelo), medidas de alfombra y que no sea media habitación"""
    an, al = q["an"] / px, q["al"] / px; B = [b for b in q["bordes"] if b is not None]
    return 0.35 < min(an, al) and 0.5 < max(an, al) < 4.6 and an * al < 0.72 * area and q["dentro"] > 0.45 and q["visto"] > 0.2 and (sum(b > 0.55 for b in B) >= 2 or sum(b > 0.8 for b in B) == 1 and q["dentro"] > 0.8 and q["contraste"] > 18)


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
    falta = ~ok
    for z, m in ((ti[::-1, ::-1], ok[::-1, ::-1]), (ti[::-1], ok[::-1]), (ti[:, ::-1], ok[:, ::-1])):          # ¿es simétrica?
        co = ok & m
        if co.mean() < 0.12: continue
        a, b = ndimage.gaussian_filter(ti.astype(np.float32).mean(2), 0.02 * px)[co], ndimage.gaussian_filter(z.astype(np.float32).mean(2), 0.02 * px)[co]
        if a.std() > 6 and np.corrcoef(a, b)[0, 1] > 0.6: p = falta & m; ti[p] = z[p]; falta &= ~m
    if falta.any() and falta.mean() < 0.8:
        ij = ndimage.distance_transform_edt(falta, return_distances=False, return_indices=True); ti[falta] = ti[tuple(ij)][falta]; ti[falta] = ndimage.uniform_filter(ti.astype(np.float32), (9, 9, 0))[falta].astype(np.uint8)
    return ti, "con dibujo"
