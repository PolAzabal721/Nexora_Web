"""(23 dic) Suelos y paredes de baldosa con dibujo: se busca en la foto enderezada la pieza que se repite, se promedian todas las repeticiones
(así desaparecen sombras, reflejos y lo borroso) y se devuelve una textura que casa por los cuatro lados."""
import numpy as np
from scipy import ndimage


def _gris(im): a = np.asarray(im).astype(np.float32); return a @ np.array([0.3, 0.59, 0.11], np.float32)


def periodo(a, m, dmin, dmax):
    """correlación de a consigo misma desplazada (solo donde se ve) → función c(dy, dx) por FFT con máscara"""
    h, w = a.shape; H, W = 2 * h, 2 * w; m = m.astype(np.float32); z = np.where(m > 0, a, 0); F, M, F2 = np.fft.rfft2(z, (H, W)), np.fft.rfft2(m, (H, W)), np.fft.rfft2(z * z, (H, W))
    n = np.fft.irfft2(M * M.conj(), (H, W)); ab = np.fft.irfft2(F * F.conj(), (H, W)); sa, sb = np.fft.irfft2(F * M.conj(), (H, W)), np.fft.irfft2(M * F.conj(), (H, W)); qa, qb = np.fft.irfft2(F2 * M.conj(), (H, W)), np.fft.irfft2(M * F2.conj(), (H, W))
    n_ = np.maximum(n, 1); cov = ab / n_ - sa * sb / n_ ** 2; va, vb = qa / n_ - (sa / n_) ** 2, qb / n_ - (sb / n_) ** 2; c = cov / np.sqrt(np.maximum(va, 1e-3) * np.maximum(vb, 1e-3)); c[n < 0.12 * m.sum()] = -1; return c


def pieza(im, vista, px, dmin=0.08, dmax=0.65, minimo=0.45):
    """im: superficie enderezada (px por metro). → dict(textura, ancho, alto (m), giro (grados), parecido) o None"""
    g = _gris(im); m = vista.copy()
    if m.sum() < (0.45 * px) ** 2: return None
    g = g - ndimage.gaussian_filter(np.where(m, g, g[m].mean()), 0.35 * px) ; s = g[m].std(); k = max(1, int(round(px / 120))); mejor = None
    if s < 7: return None                                                     # liso: no hay dibujo que copiar
    g /= s; g1, m1 = ndimage.zoom(g, 1 / k, order=1), ndimage.zoom(m.astype(np.float32), 1 / k, order=1) > 0.9; p1 = px / k
    for ang in list(np.arange(-6, 6.1, 1.0)) + [45.0]:
        a, b = (g1, m1) if ang == 0 else (ndimage.rotate(g1, ang, order=1), ndimage.rotate(m1.astype(np.float32), ang, order=1) > 0.95)
        if b.sum() < 400: continue
        c = periodo(a, b, dmin, dmax); d0, d1 = int(dmin * p1), int(dmax * p1); fx, fy = c[0, :d1], c[:d1, 0]; r = []
        for f in (fx, fy):
            pk = [i for i in range(max(2, d0), len(f) - 1) if f[i] >= f[i - 1] and f[i] >= f[i + 1] and f[i] > minimo * 0.8]
            if not pk: r = None; break
            top = max(f[i] for i in pk); i = next(i for i in pk if f[i] > 0.9 * top)
            for k_ in (2, 3):                                                 # la baldosa entera (con su junta) si repite mejor que su dibujo
                w_ = f[max(1, i * k_ - 2):i * k_ + 3] if i * k_ + 3 < len(f) else []
                if len(w_) and w_.max() > f[i] + 0.035: i = max(1, i * k_ - 2) + int(np.argmax(w_)); break
            r.append((float(f[i]), i))   # el primero casi tan bueno como el mejor: el periodo, no un múltiplo
        if r:
            v = min(r[0][0], r[1][0])
            if mejor is None or v > mejor[0]: mejor = (v, ang, r[0][1] / p1, r[1][1] / p1)
    if mejor is None or mejor[0] < minimo: return None
    v, ang, pa, pb = mejor; I, M_ = np.asarray(im).astype(np.float32), m
    if ang: I = np.stack([ndimage.rotate(I[..., q], ang, order=1) for q in range(3)], -1); M_ = ndimage.rotate(m.astype(np.float32), ang, order=1) > 0.95
    G = _gris(I); I = I / np.maximum(20, ndimage.gaussian_filter(np.where(M_, G, G[M_].mean()), 0.3 * px))[..., None]                     # sin sombras
    # afinar el periodo a medio píxel con la repetición más lejana que se ve
    base = np.where(M_, G - ndimage.gaussian_filter(np.where(M_, G, G[M_].mean()), 0.35 * px), 0); c = periodo(base, M_, dmin, dmax)
    def fino(p, eje):
        n_ = 1; e = p * px
        while True:
            q = int(round(e * (n_ + 1))); f = c[0, :] if eje else c[:, 0]
            if q + 4 >= len(f) // 2: break
            w = f[max(1, q - 4):q + 5]
            if w.max() < 0.6 * v: break
            e = (max(1, q - 4) + int(w.argmax())) / (n_ + 1); n_ += 1
        return e
    ex, ey = fino(pa, 1), fino(pb, 0); nx, ny = max(8, int(round(ex))), max(8, int(round(ey))); h, w = M_.shape; yy, xx = np.where(M_)
    # cada píxel cae en su sitio dentro de la pieza; se queda la mediana de las repeticiones alineadas con la pieza mejor vista
    P = []
    for j in range(int(h // ey) + 1):
        for i in range(int(w // ex) + 1):
            y0, x0 = j * ey, i * ex; Y, X = np.meshgrid(y0 + np.arange(ny) * ey / ny, x0 + np.arange(nx) * ex / nx, indexing="ij"); mk = ndimage.map_coordinates(M_.astype(np.float32), [Y, X], order=1, cval=0) > 0.9
            if mk.mean() < 0.6: continue
            t = np.stack([ndimage.map_coordinates(I[..., q], [Y, X], order=1, cval=0) for q in range(3)], -1); t[~mk] = np.nan; P.append(t)
    if len(P) < 2: return None
    nit = [np.nanstd(np.diff(p.mean(-1), axis=1)) for p in P]; ref = P[int(np.argmax(nit))]; L = []; R_ = []
    for p in P:                                                               # lo que se parezca a la más nítida (fuera pies, alfombras…)
        ok = np.isfinite(p[..., 0]) & np.isfinite(ref[..., 0])
        if ok.sum() < 50: continue
        r_ = np.corrcoef(p.mean(-1)[ok], ref.mean(-1)[ok])[0, 1]
        R_.append(float(np.nan_to_num(r_)))
        if r_ > 0.5: L.append((r_, p))
    if len(L) < 2: return None
    L = [p for _, p in sorted(L, key=lambda x: -x[0])[:9]]; T = np.nanmedian(np.stack(L), 0); T = np.where(np.isfinite(T), T, np.nanmean(T)); luz = np.percentile(G[M_], 60); T = np.clip(T * luz, 0, 255).astype(np.uint8)
    return dict(textura=T, ancho=ex / px, alto=ey / px, giro=float(ang), parecido=round(v, 2), usadas=len(L), acuerdo=round(float(np.median(R_)), 2), piezas=len(R_))
