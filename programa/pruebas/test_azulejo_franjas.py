"""(31 dic) un baño con azulejo granate abajo y blanco arriba, de juntas de pie muy claras, se quedaba con las paredes lisas"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import azulejo_dibujo as ad

PX, H = 200, 2.4


def _pared(L, juntas=True, dos=True):
    im = np.zeros((int(H * PX), int(L * PX), 3), float); im[:] = (205, 190, 180)
    if dos: im[int((H - 1.2) * PX):] = (110, 25, 40)
    if juntas:
        for x in np.arange(0.1, L, 0.24): im[:, int(x * PX) - 1:int(x * PX) + 1] *= 0.55
    im[-150:-60, 40:110] = 235                                                # el inodoro delante
    return np.clip(im + np.random.RandomState(3).normal(0, 3, im.shape), 0, 255).astype(np.uint8), np.ones(im.shape[:2], bool)


class T:
    def __init__(s, d): s.d = str(d); s.L = []
    def log(s, m): s.L.append(m)
    def ruta(s, *a): return os.path.join(s.d, a[-1])


def test_dos_tonos_y_sus_colores(tmp_path):
    PA = {"n": _pared(3.0), "s": _pared(2.4)}; W = {n: dict(nombre=n) for n in PA}; assert ad.a_franjas(T(tmp_path), {}, PA, {"n": (W["n"], 3.0), "s": (W["s"], 2.4)}, H, PX) == 2
    z, b, a = ad.por_alturas(PA, H, PX); assert abs(z - 1.2) < 0.05
    from PIL import Image
    O = np.asarray(Image.open(tmp_path / "azulejo_n.jpg")).astype(float); c = np.median(O[-100:-20].reshape(-1, 3), 0); assert np.abs(c - [110, 25, 40]).max() < 14 and abs(W["n"]["alicatado"]["pieza"][0] - 0.24) < 0.01


def test_una_pintada_no(tmp_path):
    PA = {"n": _pared(3.0, juntas=False), "s": _pared(2.4, juntas=False)}; assert ad.a_franjas(T(tmp_path), {}, PA, {n: (dict(nombre=n), 2.4) for n in PA}, H, PX) == 0
