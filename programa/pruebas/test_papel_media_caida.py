import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from scipy import ndimage
import papel


def damasco(H=2.2, W=1.6, px=100, an=0.34, al=0.50, semilla=0):
    """un dibujo a media caída con la luz de una lámpara y una nota pegada → (imagen, dónde está libre)"""
    r = np.random.default_rng(semilla); ny, nx = int(al * px), int(an * px); m = ndimage.gaussian_filter(r.normal(0, 1, (ny, nx)), 2.2, mode="wrap"); m = m + np.roll(m, (ny // 2, nx // 2), (0, 1)); m /= m.std(); h, w = int(H * px), int(W * px); Y, X = np.mgrid[:h, :w]; D = m[Y % ny, X % nx]; L = 0.35 * np.exp(-((X - 30) ** 2 + (Y - 60) ** 2) / 9000.0); I = np.array([78, 66, 62.0]) * np.exp(0.10 * D + L)[..., None] * (1 + r.normal(0, 0.012, (h, w, 1))); li = np.zeros((h, w), bool); li[5:75, 5:-5] = True; li[75:150, 100:-5] = True; I[20:30, 60:70] = (240, 240, 70); return np.clip(I, 0, 255).astype(np.uint8), li


def test_se_encuentra_la_media_caida():
    I, li = damasco(); l2 = papel.sin_lo_que_se_sale(I, li, 100); assert not l2[22:28, 62:68].any() and l2.sum() > 0.85 * li.sum()      # la nota, fuera
    r = papel.a_media_caida(papel.sin_luz(I, l2, 100), l2, 100); assert r and abs(r[1] - 0.34) < 0.025 and abs(r[2] - 0.50) < 0.025, r


def test_la_pieza_sale_nitida_aunque_la_pared_baile():
    I, li = damasco(semilla=2); J = I.copy(); J[:, 85:] = np.roll(I, 2, 0)[:, 85:]; Z = papel.sin_luz(J, li, 100); T, V = papel.juntar_encajando(papel._dos([(Z, li, 0.0, 0.0, 50.0, 34.0, 1.0)], True), 50, 34, metros=0.5); A, _ = papel.juntar(papel._dos([(Z, li, 0.0, 0.0, 50.0, 34.0, 1.0)], True), 50, 34); assert V.mean() > 0.95 and T.mean(-1).std() > 0.75 * Z[li].mean(-1).std() * 0.9 and T.mean(-1).std() >= 0.95 * A.mean(-1).std()


def test_una_pared_lisa_no_tiene_papel():
    r = np.random.default_rng(5); I = np.clip(np.array([200, 190, 180.0]) + r.normal(0, 3, (220, 160, 3)), 0, 255).astype(np.uint8); li = np.ones((220, 160), bool); assert papel.a_media_caida(papel.sin_luz(I, li, 100), li, 100) is None
