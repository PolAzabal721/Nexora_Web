# Proyección de puntos 3D (en metros) a las fotos, visibilidad con los mapas de profundidad de COLMAP
import os
import numpy as np
from PIL import Image
from scipy import ndimage
import etapa_colmap as ec
from comun import CFG

ULTIMA_MASCARA = None


class Camara:
    def __init__(self, d, dir_fotos, dir_dense=None):
        self.d = d; self.R = np.array(d["R"]); self.t = np.array(d["t"]); self.C = np.array(d["C"])
        self.w, self.h = d["w"], d["h"]; self.fx, self.fy, self.cx, self.cy = d["fx"], d["fy"], d["cx"], d["cy"]
        self.k1, self.k2, self.p1, self.p2 = d["dist"]
        self.nombre = d["nombre"]; self.dir_fotos = dir_fotos; self.dir_dense = dir_dense
        self._img = None; self._prof = None

    def proyectar(self, X):
        """X (n,3) en metros -> (u, v, profundidad en unidades de COLMAP)"""
        Xc = X @ self.R.T + self.t
        z = Xc[:, 2]; zs = np.where(np.abs(z) < 1e-9, 1e-9, z)
        x = Xc[:, 0] / zs; y = Xc[:, 1] / zs
        r2 = x * x + y * y; rad = 1 + self.k1 * r2 + self.k2 * r2 * r2
        xd = x * rad + 2 * self.p1 * x * y + self.p2 * (r2 + 2 * x * x)
        yd = y * rad + self.p1 * (r2 + 2 * y * y) + 2 * self.p2 * x * y
        return self.fx * xd + self.cx, self.fy * yd + self.cy, z

    def imagen(self):
        if self._img is None:
            self._img = np.asarray(Image.open(os.path.join(self.dir_fotos, self.nombre)).convert("RGB"))
        return self._img

    def profundidad(self):
        """mapa geométrico de COLMAP (sin distorsión: se usa solo como prueba aproximada de oclusión)"""
        if self._prof is None and self.dir_dense:
            r = os.path.join(self.dir_dense, "stereo", "depth_maps", self.nombre + ".geometric.bin")
            if os.path.exists(r):
                self._prof = ec.leer_profundidad(r)
        return self._prof

    def libre(self):
        self._img = None; self._prof = None


def camaras(t):
    cj = t.leer("colmap.json"); f = t.ruta("fotos_luz")                       # (25 dic) las fotos sin el naranja de las bombillas, si hizo falta (luz.py)
    L = [Camara(d, f if os.path.isdir(f) else t.ruta("fotos"), cj["dense"]) for d in t.leer("camaras.json")]
    for c in L: c.dir_crudas = t.ruta("fotos")                                # las del móvil tal cual: para reconocer qué es algo van mejor (con las corregidas se perdía una ventana de noche y un espejo pasaba por ventana)
    return L


def visibles(cam, X, margen=0.03, tol=0.06):
    """máscara de puntos dentro de la foto y no tapados (comparando con la profundidad de COLMAP)"""
    u, v, z = cam.proyectar(X)
    ok = (z > 0) & (u >= 1) & (v >= 1) & (u < cam.w - 1) & (v < cam.h - 1)
    D = cam.profundidad()
    if D is not None and ok.any():
        sy, sx = D.shape[0] / cam.h, D.shape[1] / cam.w
        iu = np.clip((u[ok] * sx).astype(int), 0, D.shape[1] - 1); iv = np.clip((v[ok] * sy).astype(int), 0, D.shape[0] - 1)
        d = D[iv, iu]
        tapado = (d > 0) & (d < z[ok] * (1 - tol)) & (z[ok] - d > margen / cam.d.get("escala", 1))
        okk = ok.copy(); okk[np.where(ok)[0][tapado]] = False
        return okk, u, v, z
    return ok, u, v, z


def muestrear(img, u, v):
    """color bilineal"""
    h, w = img.shape[:2]
    u = np.clip(u, 0, w - 1.001); v = np.clip(v, 0, h - 1.001)
    u0 = u.astype(int); v0 = v.astype(int); fu = (u - u0)[:, None]; fv = (v - v0)[:, None]
    a = img[v0, u0].astype(np.float32); b = img[v0, u0 + 1].astype(np.float32)
    c = img[v0 + 1, u0].astype(np.float32); d = img[v0 + 1, u0 + 1].astype(np.float32)
    return (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv


def textura_plano(cams, origen, eje_u, eje_v, ancho_m, alto_m, px_m=200, max_cams=12, normal=None, solo_frontal=0.25):
    """Textura real de un rectángulo 3D: para cada píxel, mediana de las fotos donde se ve sin tapar.
    origen = esquina inferior izquierda; eje_u, eje_v = vectores unitarios; devuelve imagen uint8 y cobertura 0..1"""
    global ULTIMA_MASCARA
    W = max(8, int(ancho_m * px_m)); H = max(8, int(alto_m * px_m))
    uu, vv = np.meshgrid((np.arange(W) + 0.5) / px_m, (np.arange(H)[::-1] + 0.5) / px_m)
    X = origen[None] + uu.reshape(-1, 1) * eje_u[None] + vv.reshape(-1, 1) * eje_v[None]
    if normal is None:
        normal = np.cross(eje_u, eje_v)
    centro = origen + eje_u * ancho_m / 2 + eje_v * alto_m / 2
    # elegir las cámaras que miran más de frente y más cerca
    pun = []
    Xs = X[np.linspace(0, len(X) - 1, min(len(X), 600)).astype(int)]
    for c in cams:
        d = centro - c.C; dist = np.linalg.norm(d); d /= dist
        frontal = abs(d @ normal)
        if frontal < solo_frontal:
            continue
        u, v, z = c.proyectar(Xs)   # ¿cuánto del rectángulo cae dentro de esta foto? (una cámara de espaldas no sirve)
        dentro = float(((z > 0) & (u >= 0) & (v >= 0) & (u < c.w) & (v < c.h)).mean())
        if dentro < 0.05:
            continue
        pun.append((frontal * dentro / (0.5 + dist), c))
    pun.sort(key=lambda x: -x[0])
    pila = []
    for _, c in pun[:max_cams]:
        ok, u, v, z = visibles(c, X)
        if ok.mean() < 0.02:
            c.libre(); continue
        col = np.full((len(X), 3), np.nan, np.float32)
        col[ok] = muestrear(c.imagen(), u[ok], v[ok])
        pila.append(col); c.libre()
    if not pila:
        ULTIMA_MASCARA = np.zeros((H, W), bool); return np.zeros((H, W, 3), np.uint8), 0.0
    S = np.stack(pila)
    med = np.nanmedian(S, 0)
    cob = float(np.mean(~np.isnan(med[:, 0])))
    ULTIMA_MASCARA = (~np.isnan(med[:, 0])).reshape(H, W)   # píxeles vistos de verdad (lo demás es relleno)
    med = rellenar(med.reshape(H, W, 3))
    return np.clip(med, 0, 255).astype(np.uint8), cob


def igualar_fotos(cams, X, n=5000, vueltas=4):
    """(23 dic) el móvil cambia la exposición y el tono de una foto a otra: el mismo mueble sale claro en una y pardo en otra. Se miran los mismos
    puntos 3D en muchas fotos y se saca la ganancia de cada una (c.gan, por canal) para que todas coincidan. Devuelve los puntos y su color ya igualado"""
    rng = np.random.default_rng(0); P = X[rng.choice(len(X), min(n, len(X)), replace=False)].astype(np.float64); V = []
    for c in cams: c.gan = np.ones(3, np.float32)
    sel = cams[::max(1, len(cams) // 90)]
    for c in sel:
        ok, u, v, z = visibles(c, P); col = np.full((len(P), 3), np.nan, np.float32)
        if ok.sum() > 30: q = muestrear(c.imagen(), u[ok], v[ok]); q[(q.max(1) > 250) | (q.max(1) < 12)] = np.nan; col[ok] = q
        V.append(np.log(col)); c.libre()
    V = np.array(V); G = np.zeros((len(sel), 3), np.float32)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for _ in range(vueltas):
            M = np.nanmedian(V + G[:, None], 0); D = np.nanmedian(M[None] - V, 1); bien = np.isfinite(D).all(1) & (np.isfinite(V[..., 0]).sum(1) > 60); G = np.where(bien[:, None], np.clip(D, -0.9, 0.9), 0); G -= np.median(G, 0)
        M = np.nanmedian(V + G[:, None], 0)
    G = G.mean(1, keepdims=True) + 0.5 * (G - G.mean(1, keepdims=True))        # el brillo, entero; el tono, a medias (con el móvil pegado a algo de color, engaña)
    T = np.array([cams.index(c) for c in sel])
    for i, c in enumerate(cams): c.gan = np.exp(np.array([np.interp(i, T, G[:, k]) for k in range(3)], np.float32))
    ok = np.isfinite(M).all(1); return P[ok], np.exp(M[ok])


def cara(b, k):
    """cara k (y0, y1, x0, x1) de una caja: origen, eje u (izquierda → derecha vista desde fuera), eje v, ancho, alto, normal"""
    c, s = np.cos(b["yaw"]), np.sin(b["yaw"]); ux, uy, up = np.array([c, s, 0.0]), np.array([-s, c, 0.0]), np.array([0, 0, 1.0]); C = np.array([b["cx"], b["cy"], b["z0"]]); ex, ey, al = b["sx"] / 2, b["sy"] / 2, b["z1"] - b["z0"]
    return {"y0": (C - ex * ux - ey * uy, ux, up, 2 * ex, al, -uy), "y1": (C + ex * ux + ey * uy, -ux, up, 2 * ex, al, uy), "x0": (C - ex * ux + ey * uy, -uy, up, 2 * ey, al, -ux), "x1": (C + ex * ux - ey * uy, uy, up, 2 * ey, al, ux)}[k]


def _detalle(img):
    a = img.astype(np.float32).mean(2)[::2, ::2]; return float((a[1:-1, 1:-1] * 4 - a[:-2, 1:-1] - a[2:, 1:-1] - a[1:-1, :-2] - a[1:-1, 2:]).var())


def cortado(C, X, cajas, encoge=0.03):
    """(24 dic) ¿entre la cámara (C) y cada punto (X) hay alguna de estas cajas de mueble? La profundidad de la cámara es basta y se le escapan los cantos: por ahí se colaba el frente de un armario pintado en el suelo"""
    m = np.zeros(len(X), bool); C = np.asarray(C, float); X = np.asarray(X, float)
    for b in cajas:
        c, s = np.cos(b["yaw"]), np.sin(b["yaw"]); f = lambda P: np.stack([(P[..., 0] - b["cx"]) * c + (P[..., 1] - b["cy"]) * s, -(P[..., 0] - b["cx"]) * s + (P[..., 1] - b["cy"]) * c, P[..., 2]], -1)
        lo = np.array([-b["sx"] / 2 + encoge, -b["sy"] / 2 + encoge, b["z0"]]); hi = np.array([b["sx"] / 2 - encoge, b["sy"] / 2 - encoge, b["z1"] - encoge])
        if (hi <= lo).any(): continue
        a, d = f(C), f(X) - f(C)
        if ((a > lo) & (a < hi)).all(): continue                              # la cámara está dentro de la caja: la caja está mal
        d = np.where(np.abs(d) < 1e-9, 1e-9, d); t0, t1 = (lo - a) / d, (hi - a) / d; en, sa = np.minimum(t0, t1).max(-1), np.maximum(t0, t1).min(-1); m |= (en < sa) & (en > 0) & (en < 0.985)
    return m


def cajas_de(o):
    """(24 dic) las cajas que ocupa de verdad un mueble: un sofá con chaise longue son dos (en el hueco de la L hay suelo, o la alfombra)"""
    P = o.get("partes") or []; b = o["caja"]
    if len(P) != 2: return [b]
    p, q = P; r = [min(p[0], q[0]), max(p[1], q[1]), p[2], p[3]]; c, s = np.cos(b["yaw"]), np.sin(b["yaw"]); f = lambda x0, x1, y0, y1: dict(b, cx=float(b["cx"] + c * (x0 + x1) / 2 - s * (y0 + y1) / 2), cy=float(b["cy"] + s * (x0 + x1) / 2 + c * (y0 + y1) / 2), sx=float(x1 - x0), sy=float(y1 - y0)); return [f(*r), f(*q)]


def estorban(objs, menos=(), alto=0.12):
    """las cajas de los muebles que tapan de verdad (de una mesa, solo el tablero; las sillas, el asiento y el respaldo son casi todo aire: no cuentan)"""
    S = []
    for o in objs:
        if any(o is q for q in menos) or o["tipo"] in ("silla", "lampara_techo", "lampara_pie", "alfombra", "cuadro", "cortina", "planta", "radiador", "escalera", "otro") or o["tipo"] == "puerta" and not o.get("de_paso") or o["caja"]["z1"] < alto: continue      # (26 dic) la hoja de una puerta abierta sí tapa
        for k, b in enumerate(cajas_de(o)):
            if k and o["tipo"] in ("sofa", "sillon"): b = dict(b, z1=min(b["z1"], 0.50))      # la chaise no tiene respaldo
            S.append(dict(b, z0=max(b["z0"], b["z1"] - 0.10)) if o["tipo"] in ("mesa", "mesita") else dict(b, z0=0.0 if b["z0"] < 0.35 else b["z0"]))
    return S


class con_crudas:
    """(25 dic) with con_crudas(cams): las fotos tal cual las hizo el móvil, sin quitarles el naranja de las bombillas: para saber qué es algo van mejor"""
    def __init__(self, cams): self.cams = cams

    def __enter__(self):
        self.antes = [c.dir_fotos for c in self.cams]
        for c in self.cams:
            d = getattr(c, "dir_crudas", None) or c.dir_fotos
            if d != c.dir_fotos: c.libre(); c.dir_fotos = d

    def __exit__(self, *_):
        for c, d in zip(self.cams, self.antes):
            if d != c.dir_fotos: c.libre(); c.dir_fotos = d


def textura_nitida(cams, origen, eje_u, eje_v, ancho_m, alto_m, normal, px_m=300, max_cams=6, margen=0.03, tapan=None, cubrir=False, sube=None):
    """(23 dic) como textura_plano pero NÍTIDA: en vez de la mediana de muchas fotos (que emborrona en cuanto las cámaras bailan un
    centímetro) usa la foto mejor (de frente, cerca y sin mover) y solo rellena con las siguientes lo que esa no ve, igualando el color.
    (24 dic) En un plano grande (el suelo de un salón, una pared larga) ninguna foto ve ni la octava parte: antes no valía ninguna y el suelo se quedaba sin mirar. Ahí se eligen las fotos que entre todas lo cubren mejor"""
    # (31 dic) cubrir: aunque no sea tan grande, elegir las fotos que entre todas la cubren mejor (la mitad amarilla de una alfombra se veía en dos fotos que no entraban entre las diez)
    global ULTIMA_MASCARA
    W, H = max(8, int(ancho_m * px_m)), max(8, int(alto_m * px_m)); uu, vv = np.meshgrid((np.arange(W) + 0.5) / px_m, (np.arange(H)[::-1] + 0.5) / px_m)
    X = origen[None] + uu.reshape(-1, 1) * eje_u[None] + vv.reshape(-1, 1) * eje_v[None] + (0 if sube is None else np.asarray(sube).reshape(-1, 1) * normal[None]); Xs = X[np.linspace(0, len(X) - 1, min(len(X), 500)).astype(int)]; cen = X.mean(0); pun = []; area = ancho_m * alto_m; grande = area > 7.0 or cubrir; minimo = min(0.12, 0.6 / area); VI = {}
    for c in cams:
        if (c.C - cen) @ normal < 0.05: continue                             # cámara detrás del plano: ve la otra cara (la pared desde el pasillo)
        d = cen - c.C; dist = np.linalg.norm(d); fr = abs(d @ normal) / dist
        if fr < 0.3 and not grande: continue
        ok, u, v, z = visibles(c, Xs, margen); c._prof = None
        if tapan and ok.any(): ok[ok] = ~cortado(c.C, Xs[ok], tapan)
        if ok.mean() < minimo: continue
        if grande:                                                            # cómo de bien ve cada punto: de frente y de cerca
            D = Xs - c.C; L = np.linalg.norm(D, axis=1); q = np.where(ok, np.clip(np.abs(D @ normal) / L - 0.12, 0, 1) / (0.8 + L), 0.0)
            if q.max() <= 0: continue
            VI[id(c)] = q; fr, dist = float((np.abs(D @ normal) / L)[ok].mean()), float(L[ok].mean())
        pun.append([fr ** 1.5 * ok.mean() ** 1.5 / (0.6 + dist), c])
    if not pun:
        ULTIMA_MASCARA = np.zeros((H, W), bool); return np.zeros((H, W, 3), np.uint8), 0.0      # (25 dic) sin cámaras que la vean no hay nada visto: antes se quedaba la máscara de la superficie anterior
    if grande and len(pun) > 1:                                               # una detrás de otra, la que más mejora lo que ya se ve
        hay = np.zeros(len(Xs)); E = []; max_cams = int(max_cams + min(20, 0.8 * area))
        while len(E) < max_cams:
            k = max((p for p in pun if not any(p is e for e in E)), key=lambda p: np.maximum(0, VI[id(p[1])] - hay).sum(), default=None)
            if k is None: break
            m = np.maximum(0, VI[id(k[1])] - hay).sum()
            if E and m < 0.004 * hay.sum(): break
            E.append(k); hay = np.maximum(hay, VI[id(k[1])])
        pun = E
    pun = sorted(pun, key=lambda x: -x[0])[:max_cams * 3]; nit = [_detalle(c.imagen()) for _, c in pun]; m = np.median(nit) + 1e-6
    for p, n in zip(pun, nit): p[0] *= min(1.6, (n / m)) ** 0.5
    if CFG.get("sin_quemar", True):                                           # (25 dic) de dos fotos igual de buenas, la que no tiene esa superficie quemada por la ventana: sin color ni dibujo que copiar, una colcha rosada estampada salía blanca y lisa
        for p in pun:
            u, v, z = p[1].proyectar(Xs); k = (z > 0.1) & (u >= 0) & (v >= 0) & (u < p[1].w - 1) & (v < p[1].h - 1)
            if k.sum() > 20: im_ = p[1].imagen(); p[0] *= max(0.05, 1 - float((im_[(v[k] * im_.shape[0] / p[1].h).astype(int), (u[k] * im_.shape[1] / p[1].w).astype(int)].min(1) > 243).mean())) ** 2
    pun.sort(key=lambda x: -x[0]); acc = np.zeros((len(X), 3), np.float32); pes = np.zeros(len(X), np.float32)
    XX = X.reshape(H, W, 3); AC, PE = acc.reshape(H, W, 3), pes.reshape(H, W); P_ = 16; J, I = np.unique(np.r_[np.arange(0, H, P_), H - 1]), np.unique(np.r_[np.arange(0, W, P_), W - 1])
    for _, c in pun[:max_cams]:
        u, v, z = c.proyectar(XX[np.ix_(J, I)].reshape(-1, 3)); q = ((z > 0) & (u > -40) & (v > -40) & (u < c.w + 40) & (v < c.h + 40)).reshape(len(J), len(I))      # (25 dic) una foto ve un trozo de la pared: solo se calcula ese (con todos los puntos eran minutos por habitación)
        if not q.any(): c.libre(); continue
        fj, fi = np.flatnonzero(q.any(1)), np.flatnonzero(q.any(0)); s_ = np.s_[max(0, J[fj[0]] - P_):J[fj[-1]] + P_ + 1, max(0, I[fi[0]] - P_):I[fi[-1]] + P_ + 1]; x_ = XX[s_].reshape(-1, 3); fo = XX[s_].shape[:2]
        ok, u, v, z = visibles(c, x_, margen)
        if sube is not None and ok.any():                                     # (31 dic) con la forma de verdad (alto, ancho, en metros sobre el plano): lo que se ve MÁS ALLÁ tampoco es esa superficie
            D_ = c.profundidad()
            if D_ is not None: d_ = D_[np.clip((v[ok] * D_.shape[0] / c.h).astype(int), 0, D_.shape[0] - 1), np.clip((u[ok] * D_.shape[1] / c.w).astype(int), 0, D_.shape[1] - 1)]; ok[ok] = ~((d_ > 0) & (d_ > z[ok] + 0.10 + 0.03 * z[ok]))
        if tapan and ok.any(): ok[ok] = ~cortado(c.C, x_[ok], tapan)          # (solo lo que se ve: con todos los puntos de un suelo grande eran minutos)
        if ok.sum() / len(X) < min(0.02, 0.1 / area): c.libre(); continue
        acc_, pes_ = AC[s_].reshape(-1, 3), PE[s_].ravel(); col = np.zeros((len(x_), 3), np.float32); col[ok] = muestrear(c.imagen(), u[ok], v[ok]) * getattr(c, "gan", 1.0); c.libre()
        com = ok & (pes_ > 0.5); quemado = col.min(1) > 243
        if com.sum() > 200: gan = np.clip((np.median(acc_[com] / pes_[com, None], 0) + 4) / (np.median(col[com], 0) + 4), 0.7, 1.45); col = np.where(quemado[:, None], col, col * gan)      # (24 dic) lo quemado (el cielo por la ventana) sigue blanco: al igualar los colores salía rosa
        k = ok.reshape(fo); borde = np.clip(ndimage.distance_transform_edt(np.pad(k, 1))[1:-1, 1:-1] / 14.0, 0.02, 1).ravel() * ok; w = borde * (1 - np.clip(pes_, 0, 1)); AC[s_] += (col * w[:, None]).reshape(*fo, 3); PE[s_] += w.reshape(fo)
    for _, c in pun: c.libre()
    im = np.where(pes[:, None] > 0.02, acc / np.maximum(pes[:, None], 1e-6), np.nan).reshape(H, W, 3); cob = float((pes > 0.02).mean())
    ULTIMA_MASCARA = (pes > 0.02).reshape(H, W)
    return np.clip(rellenar(im), 0, 255).astype(np.uint8), cob


def rellenar(img):
    """rellena los NaN (zonas no vistas) desde los vecinos (pirámide push-pull). (24 dic) se recortaban las filas impares y el último nivel podía quedar con casillas vacías: en imágenes
    alargadas (una pared larga, el hueco de una puerta) lo no visto salía negro"""
    v = np.nan_to_num(img); w = (~np.isnan(img[..., :1])).astype(np.float32); pv, pw = [v * w], [w]
    if not w.any(): return np.full_like(v, 128.0)
    while max(pv[-1].shape[:2]) > 1:
        a, b = (np.pad(q, ((0, q.shape[0] % 2), (0, q.shape[1] % 2), (0, 0))) for q in (pv[-1], pw[-1])); h, ww = a.shape[0] // 2, a.shape[1] // 2
        pv.append(a.reshape(h, 2, ww, 2, -1).sum((1, 3))); pw.append(b.reshape(h, 2, ww, 2, -1).sum((1, 3)))
    f = pv[-1] / np.maximum(pw[-1], 1e-6)
    for a, b in zip(pv[-2::-1], pw[-2::-1]):
        up = np.repeat(np.repeat(f, 2, 0), 2, 1)
        if max(up.shape[:2]) > 4: up = ndimage.uniform_filter(up, (3, 3, 0), mode="nearest")      # (24 dic) lo que no se vio, difuminado: salía a cuadrados
        up = up[:a.shape[0], :a.shape[1]]; wt = np.clip(b, 0, 1); f = a / np.maximum(b, 1e-6) * wt + up * (1 - wt)
    return f


def foto_frontal(cams, origen, eje_u, eje_v, ancho_m, alto_m, normal, px_m=400, minimo=0.95):
    """(24 dic) una superficie pequeña con cosas que sobresalen (los tiradores de un horno), desde UNA sola foto: la más de frente, cercana y nítida que la vea entera y sin nada
    delante. Mezclar fotos la dejaba a trozos. → (imagen, qué tan de frente) o (None, 0)"""
    W, H = max(8, int(ancho_m * px_m)), max(8, int(alto_m * px_m)); uu, vv = np.meshgrid((np.arange(W) + .5) / px_m, (np.arange(H)[::-1] + .5) / px_m); X = origen[None] + uu.reshape(-1, 1) * eje_u[None] + vv.reshape(-1, 1) * eje_v[None]; Xs = X[np.linspace(0, len(X) - 1, 400).astype(int)]; cen = X.mean(0); L = []
    for c in cams:
        d = cen - c.C; dist = np.linalg.norm(d); fr = -(d @ normal) / dist
        if fr < 0.5: continue
        u, v, z = c.proyectar(Xs); den = ((z > 0) & (u >= 1) & (v >= 1) & (u < c.w - 2) & (v < c.h - 2)).mean()
        if den < minimo: continue
        vi = visibles(c, Xs + normal * 0.02)[0].mean(); c._prof = None
        if vi > 0.8: L.append([fr ** 3 * vi ** 2 / (0.8 + dist), c, fr])
    if not L: return None, 0.0
    L = sorted(L, key=lambda q: -q[0])[:14]; N = [_detalle(q[1].imagen()) for q in L]; m = np.median(N) + 1e-6
    for q, n in zip(L, N): q[0] *= min(2.0, n / m) ** 0.7
    _, c, fr = max(L, key=lambda q: q[0]); u, v, z = c.proyectar(X); im = np.clip(muestrear(c.imagen(), u, v) * getattr(c, "gan", 1.0), 0, 255).reshape(H, W, 3).astype(np.uint8)
    for q in L: q[1].libre()
    return im, float(fr)
