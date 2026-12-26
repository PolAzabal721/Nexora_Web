"""(25 dic) Sofás, sillones y pufs a rayas. La tela se cogía de trozos de foto tal como se ven (de lado, en escorzo): las rayas, torcidas y con una vuelta cada palmo largo, no casaban y el sillón salía gris liso.
Ahora se endereza el asiento desde arriba en sus mejores fotos, se busca hacia dónde corren las rayas y se saca su perfil de colores de lado a lado; con él se teje la tela, sin sombras. Un puf y un sillón del mismo juego comparten la que mejor se vio."""
import math, os
import numpy as np
from PIL import Image
from scipy import ndimage
import geometria as g
from comun import CFG

LUM = np.array([0.30, 0.59, 0.11], np.float32)


def plano(o, X):
    """el asiento (o la tapa, si es un puf): dónde está su centro, a qué altura y cuánto mide → dict o None"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); eu, ev = np.array([c, s, 0.0]), np.array([-s, c, 0.0]); W, F = b["sx"] / 2, b["sy"] / 2; d = X[:, :2] - [b["cx"], b["cy"]]; u, v, z = d @ eu[:2], d @ ev[:2], X[:, 2]
    puf = o.get("estilo") in ("reposapies", "puf") or o["tipo"] == "mesita"
    if puf: m, hx, hy, y0 = (np.abs(u) < 0.8 * W) & (np.abs(v) < 0.8 * F) & (z > 0.18) & (z < 0.7), W, F, 0.0
    else: m, hx, hy, y0 = (np.abs(u) < 0.6 * W) & (v > -F + 0.04) & (v < 0.05) & (z > 0.28) & (z < 0.64), (W - 0.10 if o["tipo"] == "sofa" else 0.72 * W), 0.42 * F, -0.45 * F
    if m.sum() < 60: return None
    h, e = np.histogram(z[m], np.arange(0.16, 0.74, 0.02)); zt = float(np.median(z[m][np.abs(z[m] - e[h.argmax()] - 0.01) < 0.03])); C = np.array([b["cx"], b["cy"], 0.0]) + ev * y0; C[2] = zt; return dict(C=C, eu=eu, ev=ev, hx=float(hx), hy=float(hy), puf=puf)


def fotos(cams, p, px=300, n=6, cx=None):
    """el asiento enderezado, foto a foto, y dónde se ve de verdad (la distancia medida tiene que ser la del asiento: ni cojines, ni brazos, ni lo de detrás) → [(imagen, máscara)]"""
    C, eu, ev, hx, hy = p["C"], p["eu"], p["ev"], p["hx"], p["hy"]; V, S, R = [], [], []; E = np.array([C + a * eu * hx + b * ev * hy for a in (-1, 1) for b in (-1, 1)])
    for k, c in enumerate(cams):
        q = c.C - C; r = float(np.linalg.norm(q)); u, w, z = c.proyectar(E)
        if q[2] / r > 0.30 and ((z > 0.3) & (u > 0) & (u < c.w) & (w > 0) & (w < c.h)).mean() > 0.7: V.append((q[2] / r * c.fx / r, k))
    for _, k in sorted(V, reverse=True):
        if all(abs(k - j) > max(3, len(cams) // 45) for j in S): S.append(k)
        if len(S) == n: break
    P0 = C - hx * eu - hy * ev
    for k in S:
        c = cams[k]; im, cob = g.textura_nitida([c], P0, eu, ev, 2 * hx, 2 * hy, normal=np.array([0, 0, 1.0]), px_m=px, max_cams=1)
        if cob < 0.1: c.libre(); continue
        M = g.ULTIMA_MASCARA.copy(); D = c.profundidad()
        if D is not None:
            H, W = M.shape; gx, gy = np.meshgrid(np.arange(3, W, 6), np.arange(3, H, 6)); Q = P0[None] + ((gx.ravel() + .5) / px)[:, None] * eu + ((H - gy.ravel() - .5) / px)[:, None] * ev; u, w, z = c.proyectar(Q); d = D[np.clip((w * D.shape[0] / c.h).astype(int), 0, D.shape[0] - 1), np.clip((u * D.shape[1] / c.w).astype(int), 0, D.shape[1] - 1)]
            ok = ((d > 0) & (np.abs(d - z) < 0.055 + 0.015 * z)).reshape(gx.shape); M &= np.asarray(Image.fromarray(ok).resize((W, H), Image.NEAREST))
        M &= ~ndimage.binary_dilation(ndimage.binary_opening(im.min(2) > 243, iterations=2), iterations=4); c.libre()      # ni lo que quema el sol
        if M.mean() > 0.15: R.append((im, ndimage.binary_erosion(M, iterations=3)))
    return R


def _girar(a, m, t):
    if t == 0: return a, m
    return np.stack([ndimage.rotate(a[..., k], t, reshape=False, order=1, mode="nearest") for k in range(3)], -1), ndimage.rotate(m.astype(np.float32), t, reshape=False, order=1, cval=0) > 0.95


def perfil(im, M, px, giros=range(-18, 19, 6)):
    """hacia dónde corren las rayas y de qué color es cada una → dict(eje: 0 si van de delante atrás y 1 si van de lado a lado, giro, orden: 0-1, contraste, p: (n, 3) colores de lado a lado, visto) o None"""
    a = im.astype(np.float32); me = None

    def mira(t, eje):
        nonlocal me
        A, m = _girar(a, M, t)
        if eje: A, m = np.rot90(A, -1), np.rot90(m, -1)                       # (rot90: lo que iba de lado a lado pasa a ir de arriba abajo)
        n = m.sum(0); co = n > max(12, 0.22 * m.shape[0])
        if co.sum() < 0.16 * px: return
        L = np.log(A + 10); w = m.astype(np.float32); r = np.stack([ndimage.gaussian_filter1d((L[..., k] * w).sum(1) / np.maximum(w.sum(1), 1), 0.02 * px) for k in range(3)], -1); r = r - np.average(r, 0, weights=np.maximum(m.sum(1), 1e-3)); Z = np.where(m[..., None], L - r[:, None], np.nan)      # sin lo que cambia de delante atrás: es luz
        import warnings
        with warnings.catch_warnings(): warnings.simplefilter("ignore"); p = np.nanmedian(Z, 0)
        i0, i1 = np.where(co)[0][[0, -1]]; q = p[i0:i1 + 1]; ok = co[i0:i1 + 1] & np.isfinite(q[:, 0])
        if ok.sum() < 0.8 * len(ok): return
        x = np.arange(len(q)); q = np.stack([np.interp(x, x[ok], q[ok, k]) for k in range(3)], -1); s = np.stack([q[:, k] - ndimage.gaussian_filter1d(q[:, k], 0.11 * px, mode="nearest") for k in range(3)], -1); re = Z[:, i0:i1 + 1] - q[None]; e = float(np.nanmedian(np.abs(re))) / 0.6745; v = float(np.sqrt((s ** 2).mean())); l = ndimage.gaussian_filter1d(s @ LUM, 1.0); o_ = v / math.hypot(v, e)
        n_ = o_ * min(1.0, (i1 - i0) / (0.42 * px)) ** 0.5
        if me is None or n_ > me["_n"]: me = dict(_n=n_, eje=eje, giro=float(t), reparto=round(float((np.abs(l) > 0.07).mean()), 2), orden=round(o_, 3), contraste=round(float(np.percentile(l, 95) - np.percentile(l, 5)), 3), p=q, visto=(i1 - i0 + 1) / px, cambios=int((np.abs(np.diff(np.sign(np.where(np.abs(l) < 0.03, 0, l)))) > 0).sum()))
    for eje in (0, 1):
        for t in giros: mira(t, eje)
    if me is None: return None
    for t in (me["giro"] - 3, me["giro"] + 3): mira(t, me["eje"])
    return me


def son_rayas(q):
    """¿rayas de verdad? Tienen que mandar sobre lo que cambia a lo largo de ellas (arrugas, sombras), verse bien y ser varias"""
    return bool(q and q["orden"] > 0.80 and q["contraste"] > 0.30 and q["visto"] > 0.24 and q["cambios"] >= 3 and q["cambios"] > 7 * q["visto"] and abs(q["giro"]) < 17 and q["reparto"] > 0.42)      # (las costuras y las sombras entre cojines son rayas finas y sueltas: casi todo lo demás queda igual)


def el_mejor(Q, px):
    """de las fotos que enseñan las rayas, la más nítida (promediar varias las emborrona: cada una cae a unos milímetros de las demás)"""
    n = lambda q: float(np.abs(np.diff(ndimage.gaussian_filter1d(q["p"], 0.8, axis=0), axis=0)).mean()) * px
    return max(Q, key=lambda q: q["_n"] ** 2 * min(0.5, q["visto"]) ** 0.7 * n(q) ** 0.6)["p"]


def tejer(p, px, sal=500, alto=0.24, semilla=0):
    """p: (n, 3) en logaritmos, a px puntos por metro → (tela que se repite, ancho, alto en metros, color). Si las rayas se repiten, una vuelta entera; si no, el ancho visto y su espejo"""
    n = len(p); l = np.stack([ndimage.gaussian_filter1d(p[:, k], 0.28 * px, mode="nearest") for k in range(3)], -1); q = p - 0.6 * (l - l.mean(0)); s = q - q.mean(0); me = None      # (lo que cambia muy despacio de lado a lado es luz)
    for d in range(int(0.03 * px), int(0.62 * n)):
        x, y = s[:-d].ravel(), s[d:].ravel(); r = float((x * y).sum() / math.sqrt(max(1e-9, (x * x).sum() * (y * y).sum())))
        if me is None or r > me[0] + 0.02: me = (r, d)
    if me and me[0] > 0.72:                                                   # una sola vuelta, la que mejor empalma con la siguiente
        d = me[1]; k = max(2, int(0.006 * px)); i = min(range(0, n - d - k + 1), key=lambda i: float(np.abs(q[i:i + k] - q[i + d:i + d + k]).mean())) if n > d + k else 0; f = q[i:i + d + k].copy(); w = np.linspace(0, 1, k)[:, None]
        if len(f) == d + k: f[:k] = f[:k] * w + f[d:] * (1 - w)
        q = f[:d]
    else: q = np.concatenate([q, q[::-1]])
    an = len(q) / px; W, H = int(round(an * sal)), int(round(alto * sal)); x = (np.arange(W) + 0.5) / W * len(q) - 0.5; t = np.stack([np.interp(x, np.arange(len(q)), q[:, k], period=len(q)) for k in range(3)], -1); a = np.exp(t) - 10
    r = np.random.default_rng(semilla); hilo = ndimage.gaussian_filter(r.normal(0, 1, (H, W)), (3.0, 0.7), mode="wrap"); hilo = hilo / hilo.std() * 0.030 + ndimage.gaussian_filter(r.normal(0, 1, (H, W)), 7, mode="wrap") * 0.25; G = np.clip(a[None] * np.exp(hilo)[..., None], 0, 255).astype(np.uint8); return G, an, alto, [int(v) for v in np.median(G.reshape(-1, 3), 0)]


TELA = {"rayas": ["a {} with striped upholstery", "a {} upholstered in striped fabric"], "otra": ["a plain single colour {}", "a plush velvet {}", "a leather {}", "a {} with a floral print", "a {} with a blanket on it"]}


def parece_a_rayas(o, cams, X):
    """en sus fotos enteras, ¿es una tela a rayas? → de 0 a 1"""
    import plantas, verificador
    n = "sofa" if o["tipo"] == "sofa" else "armchair" if o["tipo"] == "sillon" else "footstool" if o.get("estilo") in ("reposapies", "puf") else "chair"; F = [f[0] for f in verificador.recortes(cams, dict(o, caja=o.get("caja_vista") or o["caja"]), X, n=4)]
    return plantas._notas(verificador._siglip(), F, {k: [x.format(n) for x in v] for k, v in TELA.items()})["rayas"] if F else 0.0


def poner(t, objs, cams, X, px=300, mirar=None):
    """a los asientos a rayas: o["tela"] = dict(img, m, al, color, rayas=True). → cuántos"""
    H = []
    for o in objs:
        if o.get("material") == "piel" or not (o["tipo"] in ("sofa", "sillon") or o["tipo"] == "silla" and o.get("estilo") in ("butaca", "tapizada", "alta", "moderna", "reposapies") or o["tipo"] == "mesita" and o.get("estilo") == "puf"): continue
        p = plano(o, X)
        if p is None: continue
        Q = [q for q in (perfil(im, M, px) for im, M in fotos(cams, p, px)) if q]; S = [q for q in Q if son_rayas(q)]
        if Q: q = max(Q, key=lambda q: q["_n"]); t.log(f"{o.get('nombre', o['tipo'])}: ¿a rayas? en {len(S)} de {len(Q)} fotos (la mejor: orden {q['orden']:.2f}, contraste {q['contraste']:.2f}, {q['cambios']} cambios)")
        if not S: continue
        ej = max((0, 1), key=lambda e: sum(q["_n"] for q in S if q["eje"] == e)); S = [q for q in S if q["eje"] == ej]; v = parece_a_rayas(o, cams, X) if mirar is None else mirar(o)
        if v < (0.35 if len(S) >= 2 and len(S) >= 0.5 * len(Q) else 0.65): t.log(f"  en sus fotos enteras no parece a rayas ({v:.2f})"); continue      # con un cojín encima se ve en menos fotos: entonces tiene que verse claro en las enteras
        H.append((o, ej, S, max(q["_n"] for q in S) * len(S) ** 0.5))
    if not H: return 0
    import telas
    hechos = []
    for o, ej, S, no in sorted(H, key=lambda h: -h[3]):
        G, an, al, c = tejer(el_mejor(S, px), px, semilla=o["id"]); ig = next((h for h in hechos if np.abs(np.log(np.array(h[1], float) + 12) - np.log(np.array(c, float) + 12)).max() < 0.40), None)      # un sillón y su puf: la misma tela
        col = (o.get("colores") or [o["color"]])[0]
        if ig is not None: G, an, al, c = ig[2:]
        G2, c2 = telas.con_su_luz(G, c, col) if sum(col) > 60 else (G, c); n = f"obj{o['id']}_tela.png"; Image.fromarray(np.ascontiguousarray(G2)).save(t.ruta("texturas", n)); o["tela"] = dict(img=n, m=round(float(an), 4), al=round(float(al), 4), color=c2, nitidez=1.0, rayas=True); hechos.append((o, c, G, an, al, c))
        if ej == 1 and (o.get("estilo") in ("reposapies", "puf")): b = o["caja"]; b["yaw"] = float(b["yaw"] + math.pi / 2); b["sx"], b["sy"] = b["sy"], b["sx"]      # el puf, girado: así las rayas de los lados salen de pie, como en la tela de verdad
        t.log(f"{o.get('nombre', o['tipo'])}: tela a rayas, {'de lado a lado' if ej else 'de delante atrás'}, dibujo de {100 * an:.0f} cm, color {c2}" + (f" (la de {ig[0].get('nombre')})" if ig is not None else ""))
    return len(hechos)
