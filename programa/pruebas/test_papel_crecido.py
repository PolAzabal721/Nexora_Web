import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from scipy import ndimage
import papel


def damasco(h=230, w=360, an=34, al=50, semilla=0):
    r = np.random.default_rng(semilla); q = ndimage.gaussian_filter(r.normal(0, 1, (al, an)), 2.2, mode="wrap"); q = q / np.abs(q).max(); y, x = np.mgrid[:h, :w]; z = q[y % al, x % an]; m = q[(y + al // 2) % al, (x + an // 2) % an]; p = (z + m) / 2      # cada columna baja media pieza
    return np.clip(np.array([78, 66, 60]) * np.exp(0.5 * p[..., None]) + r.normal(0, 1.0, (h, w, 3)), 0, 255)


def pared():
    I = damasco(); I[:14] = (236, 226, 206); I[40:90, 60:95] = (214, 190, 150); I[60:200, 200:290] = (232, 226, 214); I[:, 118:121] = (34, 30, 30)      # moldura, cuadro, chimenea y la esquina de su cuerpo
    li = np.zeros((230, 360), bool); li[14:28, 5:190] = li[100:135, 10:112] = li[20:110, 100:185] = li[4:14, 30:80] = True; li[28:104, 48:107] = False      # retales, con un trozo de moldura dentro
    pe = np.ones((230, 360), bool); pe[60:200, 200:290] = False; pe[140:] = False; pe[40:90, 60:95] = False; return I.astype(np.uint8), li, pe


def test_crece_hasta_el_canto_de_las_cosas():
    I, li, pe = pared(); q = papel.crecer(I, li, pe, 100)
    assert q.sum() > 1.4 * li.sum() and not q[:12].any() and not q[45:85, 64:92].any() and q[60:80, 15:50].mean() > 0.9 and not q[30:130, 119].any()


def test_una_esquina_si_y_un_papel_a_rayas_no():
    I, li, _ = pared(); assert papel.aristas(I, li, 100)[50, 119] and not papel.aristas(I, li, 100)[50, 30]
    J = damasco(); J[:, ::24] = J[:, 1::24] = (34, 30, 30); assert not papel.aristas(J.astype(np.uint8), np.ones((230, 360), bool), 100).any()


def test_un_papel_dudoso_vale_si_se_repite():
    I, li, pe = pared(); q = papel.crecer(I, li, pe, 100); r = papel.buscar({"p": (I, q, 100)}, notas=lambda L: [0.74] * len(L)); assert r and abs(r["ancho"] - 0.34) < 0.02 and abs(r["alto"] - 0.50) < 0.02
    L = np.clip(np.array([200, 190, 170]) + ndimage.gaussian_filter(np.random.default_rng(3).normal(0, 1, (230, 360)), 3)[..., None] * 60, 0, 255).astype(np.uint8); assert papel.buscar({"p": (L, np.ones((230, 360), bool), 100)}, notas=lambda L: [0.74] * len(L)) is None      # con manchas, pero sin nada que se repita
