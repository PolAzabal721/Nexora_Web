# Proyección de puntos 3D (en metros) a las fotos, visibilidad con los mapas de profundidad de COLMAP
import os
import numpy as np
from PIL import Image
import etapa_colmap as ec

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
    cj = t.leer("colmap.json")
    return [Camara(d, t.ruta("fotos"), cj["dense"]) for d in t.leer("camaras.json")]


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
        return np.zeros((H, W, 3), np.uint8), 0.0
    S = np.stack(pila)
    med = np.nanmedian(S, 0)
    cob = float(np.mean(~np.isnan(med[:, 0])))
    global ULTIMA_MASCARA
    ULTIMA_MASCARA = (~np.isnan(med[:, 0])).reshape(H, W)   # píxeles vistos de verdad (lo demás es relleno)
    med = rellenar(med.reshape(H, W, 3))
    return np.clip(med, 0, 255).astype(np.uint8), cob


def rellenar(img):
    """rellena los NaN (zonas no vistas) desde los vecinos (pirámide push-pull)"""
    v = np.nan_to_num(img); w = (~np.isnan(img[..., :1])).astype(np.float32)
    pv, pw = [v * w], [w]
    while min(pv[-1].shape[:2]) > 1:
        a, b = pv[-1], pw[-1]; h, ww = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
        if h == 0 or ww == 0:
            break
        pv.append(a[:h, :ww].reshape(h // 2, 2, ww // 2, 2, -1).sum((1, 3)))
        pw.append(b[:h, :ww].reshape(h // 2, 2, ww // 2, 2, -1).sum((1, 3)))
    f = pv[-1] / np.maximum(pw[-1], 1e-6)
    if pw[-1].sum() == 0:
        f = np.full_like(f, 128.0)
    for a, b in zip(pv[-2::-1], pw[-2::-1]):
        up = np.repeat(np.repeat(f, 2, 0), 2, 1)
        up = np.pad(up, ((0, a.shape[0] - up.shape[0]), (0, a.shape[1] - up.shape[1]), (0, 0)), mode="edge")[:a.shape[0], :a.shape[1]]
        wt = np.clip(b, 0, 1); f = a / np.maximum(b, 1e-6) * wt + up * (1 - wt)
    return f
