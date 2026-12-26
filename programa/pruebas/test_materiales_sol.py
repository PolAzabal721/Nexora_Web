import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from scipy import ndimage
import materiales as ma


def tarima(h, w, color=(140, 90, 55), semilla=0):
    r = np.random.default_rng(semilla); g_ = ndimage.gaussian_filter(r.normal(0, 1, (h, w)), (14, 1.2)); g_ /= g_.std(); return np.clip(np.array(color, float) * (1 + 0.10 * g_)[..., None], 0, 255)


def al_sol(I, px, rects, luz=4.0):
    m = np.zeros(I.shape[:2]); 
    for y0, y1, x0, x1 in rects: m[int(y0 * px):int(y1 * px), int(x0 * px):int(x1 * px)] = 1
    k = 1 + luz * ndimage.gaussian_filter(m, 0.02 * px) + 0.35 * luz * ndimage.gaussian_filter(m, 0.06 * px); return np.clip(I * k[..., None], 0, 255).astype(np.uint8)


def test_el_sol_no_decide_el_color():
    px = 200; I = tarima(3 * px, 3 * px); J = al_sol(I, px, [(0.8, 1.9, 0.5, 2.2), (2.1, 2.6, 0.5, 2.0)]); li = np.ones(J.shape[:2], bool); s = ma.al_sol(J, li, px); assert s is not None and 0.25 < s.mean() < 0.65
    T, _ = ma.mejores_trozos(J, li & ~s, px, manda=True); c = np.median(np.concatenate([z.reshape(-1, 3) for z in T]), 0); assert np.abs(c - [140, 90, 55]).max() < 14, c


def test_sin_sol_o_con_un_suelo_blanco_no_se_toca():
    px = 200; I = tarima(2 * px, 2 * px).astype(np.uint8); li = np.ones(I.shape[:2], bool); assert ma.al_sol(I, li, px) is None
    B = np.clip(tarima(2 * px, 2 * px, (246, 244, 240)) * 1.02, 0, 255).astype(np.uint8); assert ma.al_sol(B, li, px) is None


def test_si_no_queda_sombra_se_deja_como_estaba():
    px = 200; I = tarima(2 * px, 2 * px); J = al_sol(I, px, [(0.0, 2.0, 0.0, 1.97)]); assert ma.al_sol(J, np.ones(J.shape[:2], bool), px) is None


def test_un_brillo_suelto_no_es_sol():
    px = 200; I = al_sol(tarima(2 * px, 2 * px), px, [(0.5, 0.56, 0.5, 0.6)]); assert ma.al_sol(I, np.ones(I.shape[:2], bool), px) is None
