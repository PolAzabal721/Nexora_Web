"""(25 dic) El suelo de baldosa, montado con sus propias piezas. El catálogo no tiene la pizarra de una cocina ni el barro cocido de una casa vieja: salían de mármol o de cemento teñido. Aquí, sabiendo ya cada cuánto van las juntas (suelos.juntas_suelo),
se buscan una a una las baldosas que se ven enteras, se recortan justo por su junta, se les quita la luz y se guardan las más nítidas. El suelo se pinta con ellas, repartidas al azar y giradas, con su junta: ninguna fila se repite."""
import math
import numpy as np
from PIL import Image
from scipy import ndimage

PX = 420                                                                      # puntos por metro de las piezas guardadas


def _derecho(im, m, giro):
    """la planta girada para que las juntas vayan derechas → (imagen, máscara)"""
    if abs(giro) < 0.05: return np.asarray(im), m
    import cv2
    h, w = m.shape; c, s = abs(math.cos(math.radians(giro))), abs(math.sin(math.radians(giro))); W, H = int(w * c + h * s) + 2, int(w * s + h * c) + 2; M = cv2.getRotationMatrix2D((w / 2, h / 2), giro, 1.0); M[0, 2] += W / 2 - w / 2; M[1, 2] += H / 2 - h / 2
    return cv2.warpAffine(np.ascontiguousarray(im), M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), cv2.warpAffine(m.astype(np.uint8), M, (W, H), flags=cv2.INTER_NEAREST) > 0


def _fase(J, m, a, b):
    """dónde caen las juntas en un trozo: J, lo que destaca la junta; a × b: la pieza en puntos → (x0, y0, cuánto destacan sobre lo demás)"""
    s, n = (J * m).sum(0), np.maximum(m.sum(0), 1); t, k = (J * m).sum(1), np.maximum(m.sum(1), 1); px, py = s / n, t / k
    def mejor(p, d):
        r = []
        for o in np.arange(0, d, 1.0): i = np.round(np.arange(o, len(p) - 1, d)).astype(int); r.append(float(np.mean([p[max(0, q - 1):q + 2].max() for q in i])) if len(i) else 0.0)
        o = int(np.argmax(r)); return o, r[o] / max(1e-3, float(np.median(p)) + 0.15)
    (x, fx), (y, fy) = mejor(px, a), mejor(py, b); return x, y, min(fx, fy)


def _sin_canto(z, tope=0.05):
    """la pieza sin el resto de junta que le quede en los bordes: se comen filas y columnas mientras el borde se aparte de lo de dentro"""
    l = np.log(np.asarray(z, np.float32).mean(-1) + 6)
    for eje in (1, 0):
        q = l.mean(0) if eje else l.mean(1); n = len(q); k = max(1, int(tope * n)); a, b = 0, n; ref = lambda i: float(np.median(q[max(0, i):min(n, i + max(4, n // 8))]))
        while a < k and abs(q[a] - ref(a + 2)) > 0.06: a += 1
        while n - b < k and abs(q[b - 1] - ref(b - 2 - max(4, n // 8))) > 0.06: b -= 1
        z, l = (z[:, a:b], l[:, a:b]) if eje else (z[a:b], l[a:b])
    return z


def piezas(im, li, px, r, visto=None, ventana=1.25, tope=24):
    """las baldosas que se ven enteras, sin su luz. r: lo que dio juntas_suelo (ancho, alto, giro, signo) → (lista de (pieza en relativo: 1 = el color de todas, nitidez), color medio) o None"""
    from suelos import _lineas
    a, b = r["ancho"] * px, r["alto"] * px; m0 = li if visto is None else li | visto; me = None
    for g_ in ((r.get("giro", 0.0), -r.get("giro", 0.0)) if abs(r.get("giro", 0.0)) > 0.1 else (0.0,)):      # (el sentido del giro se comprueba: derechas, las juntas destacan más)
        I, M = _derecho(im, m0, g_); J = np.clip(r.get("signo", -1) * _lineas(I, px), 0, None); J = J / max(1.0, float(np.percentile(J[M], 97)) if M.any() else 1.0); J = np.clip(J, 0, 1.5); h, w = M.shape; q = [_fase(J[y:y + int(ventana * px), x:x + int(ventana * px)], M[y:y + int(ventana * px), x:x + int(ventana * px)], a, b)[2] for y in range(0, max(1, h - int(0.6 * px)), int(0.8 * px)) for x in range(0, max(1, w - int(0.6 * px)), int(0.8 * px)) if M[y:y + int(ventana * px), x:x + int(ventana * px)].mean() > 0.35]
        f = float(np.median(q)) if q else 0.0
        if me is None or f > me[0]: me = (f, I, M, J)
    f, I, M, J = me; h, w = M.shape; n = int(max(ventana * px, 2.3 * max(a, b))); s = int(0.45 * n); L = []; hechas = []; ma = max(3, int(0.5 * r.get("grueso", 0.004) * px) + 2)
    for y in range(0, max(1, h - n // 3), s):
        for x in range(0, max(1, w - n // 3), s):
            m, j = M[y:y + n, x:x + n], J[y:y + n, x:x + n]
            if m.mean() < 0.18: continue
            x0, y0, k = _fase(j, m, a, b)
            if k < 1.35: continue
            for v in np.arange(y0, m.shape[0] - b * 0.98, b):
                for u in np.arange(x0, m.shape[1] - a * 0.98, a):
                    c = (x + u + a / 2, y + v + b / 2)
                    if any(abs(c[0] - q[0]) < 0.45 * a and abs(c[1] - q[1]) < 0.45 * b for q in hechas): continue
                    be = None; d = max(2, int(0.045 * min(a, b)))              # cada pieza se ajusta a sus cuatro juntas, que la planta cosida baila un par de centímetros
                    for dy in range(-d, d + 1, 2):
                        for dx in range(-d, d + 1, 2):
                            X0, Y0 = int(round(x + u + dx)), int(round(y + v + dy)); X1, Y1 = int(round(X0 + a)), int(round(Y0 + b))
                            if X0 < 1 or Y0 < 1 or X1 >= w - 1 or Y1 >= h - 1: continue
                            e = [J[Y0:Y1, X0 - 1:X0 + 2].max(1).mean(), J[Y0:Y1, X1 - 1:X1 + 2].max(1).mean(), J[Y0 - 1:Y0 + 2, X0:X1].max(0).mean(), J[Y1 - 1:Y1 + 2, X0:X1].max(0).mean()]; p = float(np.mean(sorted(e)[1:]))
                            if be is None or p > be[0]: be = (p, X0, X1, Y0, Y1)
                    if be is None: continue
                    p, X0, X1, Y0, Y1 = be; z = I[Y0 + ma:Y1 - ma, X0 + ma:X1 - ma]; mz = M[Y0 + ma:Y1 - ma, X0 + ma:X1 - ma]
                    if min(z.shape[:2]) < 12 or mz.mean() < 0.985 or p < 0.22: continue
                    jj = J[Y0:Y1, X0:X1]; o = max(3, int(0.10 * min(jj.shape))); de = max(ndimage.uniform_filter1d(jj[o:-o, o:-o].mean(0), 3).max(), ndimage.uniform_filter1d(jj[o:-o, o:-o].mean(1), 3).max())      # ni una junta por dentro: sería un trozo de dos piezas
                    if de > 0.42 * p or np.percentile(jj[o:-o, o:-o], 99) > 1.1 and de > 0.30 * p: continue
                    hechas.append(c); L.append((_sin_canto(z).astype(np.float32), p))
    if len(L) < 5: return None
    A, B = int(round((r["ancho"]) * PX)) - 2, int(round(r["alto"] * PX)) - 2; Q = []
    for z, p in L:
        z = np.asarray(Image.fromarray(np.clip(z, 0, 255).astype(np.uint8)).resize((max(8, A), max(8, B)), Image.LANCZOS)).astype(np.float32); l = np.log(z + 6); yy, xx = np.mgrid[-1:1:z.shape[0] * 1j, -1:1:z.shape[1] * 1j]; K = np.stack([np.ones(z.shape[:2]), xx, yy], -1).reshape(-1, 3); co = np.linalg.lstsq(K, l.mean(-1).ravel(), rcond=None)[0]; l = l - (K[:, 1:] @ co[1:]).reshape(z.shape[:2])[..., None]; g_ = l.mean(-1); ni = float((g_ - ndimage.gaussian_filter(g_, 1.5)).std()); Q.append((l, np.median(l.reshape(-1, 3), 0), ni, p))
    C = np.array([q[1] for q in Q]); c0 = np.median(C, 0); d = np.abs(C - c0).max(1); u = 3.2 * max(0.05, float(np.median(d))); ok = [i for i in range(len(Q)) if d[i] < u]      # fuera la que tiene encima otra cosa
    if len(ok) < 4: return None
    ok = sorted(ok, key=lambda i: -(Q[i][2] ** 0.7) * (0.4 + Q[i][3]))[:tope]; va = float(np.median(np.abs(C[ok] - np.median(C[ok], 0)).mean(1)))
    return [(np.exp(Q[i][0] - c0 - 0.55 * (Q[i][1] - c0)), Q[i][2]) for i in ok], [int(v) for v in np.clip(np.exp(c0) - 6, 0, 255)], dict(vistas=len(L), varia=round(va, 3))


def guardar(P, ruta):
    """las piezas, una al lado de otra, en relativo (128 = el color de todas)"""
    Image.fromarray(np.clip(np.concatenate([p for p, _ in P], 1) * 128, 0, 255).astype(np.uint8)).save(ruta)


def leer(ruta, n): a = np.asarray(Image.open(ruta).convert("RGB")).astype(np.float32) / 128; return np.split(a, n, 1)


def pintar(P, color, junta, an, al, grueso=0.0044, contraste=1.0, metros=2.4, semilla=0):
    """P: piezas en relativo. → (imagen, ancho, alto en metros): el suelo montado, que se repite sin costura"""
    r = np.random.default_rng(semilla); w, h = int(round(an * PX)), int(round(al * PX)); nx, ny = int(np.clip(math.ceil(metros / an), 3, 12)), int(np.clip(math.ceil(metros / al), 3, 12)); T = np.zeros((h * ny, w * nx, 3), np.float32); e = max(1, int(round(0.5 * grueso * PX))); n = len(P); U = np.full((ny, nx), -1); cu = abs(an - al) < 0.02 * an; G = {}
    for j in range(ny):
        for i in range(nx):
            veto = {U[(j - 1) % ny, i], U[j, (i - 1) % nx], U[(j + 1) % ny, i], U[j, (i + 1) % nx]}; k = r.permutation(n); k = next((q for q in k if q not in veto), k[0]); U[j, i] = k; g_ = int(r.integers(0, 4 if cu else 2)) * (1 if cu else 2)
            if (k, g_) not in G: z = np.rot90(np.asarray(P[k]), g_); G[k, g_] = np.asarray(Image.fromarray(np.clip(z * 128, 0, 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)).astype(np.float32) / 128
            z = np.maximum(G[k, g_], 0.02) ** contraste * np.asarray(color, float); T[j * h:(j + 1) * h, i * w:(i + 1) * w] = z
    ju = np.asarray(junta, float) * (1 + 0.05 * ndimage.gaussian_filter(r.normal(0, 1, (h * ny, w * nx)), 1.2, mode="wrap")[..., None] * 3); m = np.zeros((h * ny, w * nx), bool); bo = ndimage.gaussian_filter(r.normal(0, 1, (h * ny, w * nx)), 3.0, mode="wrap"); bo = bo / max(1e-6, bo.std())      # la junta, un poco desigual
    y, x = np.mgrid[0:h * ny, 0:w * nx]; dx, dy = np.minimum(x % w, w - 1 - x % w), np.minimum(y % h, h - 1 - y % h); d = np.minimum(dx, dy) + 0.5 - 0.35 * bo; k = np.clip(e + 0.5 - d, 0, 1)[..., None]; T = T * (1 - k) + ju * k; so = np.clip((e + 2.5 - d) / 2.0, 0, 1)[..., None] * (1 - k); T *= 1 - 0.10 * so
    return np.clip(T, 0, 255).astype(np.uint8), w * nx / PX, h * ny / PX


BRILLO = {"mate": ["a matte terracotta tile floor", "a rough slate stone floor", "an unpolished stone tile floor"], "satinado": ["a smooth satin ceramic tile floor"], "brillo": ["a shiny polished tile floor with reflections", "a glossy marble floor"]}


def aspereza(F, notas=None):
    """cuánto brilla el suelo en sus fotos → aspereza del material (0,14 pulido; 0,62 barro o pizarra)"""
    if not F: return None
    if notas is None:
        import plantas, verificador
        n = plantas._notas(verificador._siglip(), F[:6], BRILLO)
    else: n = notas
    s = sum(n.values()); return round(float((0.62 * n["mate"] + 0.32 * n["satinado"] + 0.14 * n["brillo"]) / max(1e-6, s)), 2)
