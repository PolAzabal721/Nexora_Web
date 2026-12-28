"""(26 dic) La hoja de una puerta abierta: sus cristales por sus listones (lo que se ve por ellos es distinto en cada uno), y sus cantos con lo de alrededor a la vista."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import puertas

PX = 220


def puerta(colu, fila, W=0.76, H=2.04, semilla=0):
    """una puerta blanca con esos cristales; por ellos se ve una habitación: una pared clara, un abrigo negro, el canto de una mesa"""
    from scipy import ndimage
    r = np.random.default_rng(semilla); h, w = int(H * PX), int(W * PX); D = np.full((h, w, 3), 225, float); D[:, : w // 2] = (30, 32, 36); D[int(0.45 * h):] = D[int(0.45 * h):] * 0.6 + (30, 20, 10); im = np.full((h, w, 3), (222, 218, 208), float); q = lambda v: int(round(v * PX))
    for a, b in colu:
        for c, d in fila: im[h - q(d):h - q(c), q(a):q(b)] = D[h - q(d):h - q(c), q(a):q(b)]
    return np.clip(ndimage.gaussian_filter(im, (1.0, 1.0, 0)) + r.normal(0, 2, im.shape), 0, 255).astype(np.uint8)


def test_nueve_cristales_con_los_de_fuera_estrechos():
    co, fi = [(0.13, 0.22), (0.27, 0.49), (0.54, 0.63)], [(0.70, 0.79), (0.84, 1.82), (1.87, 1.93)]; im = puerta(co, fi); R = puertas.rejilla_de_cristales(im, np.ones(im.shape[:2], bool), PX); assert len(R) == 9
    for a, b in co: assert any(abs(q[0] - a) < 0.015 and abs(q[1] - b) < 0.015 for q in R)
    assert any(abs(q[2] - 0.84) < 0.015 and abs(q[3] - 1.82) < 0.015 for q in R)      # el canto de la mesa de detrás no parte el del medio


def test_dos_columnas_de_cuatro():
    co, fi = [(0.12, 0.36), (0.40, 0.64)], [(0.80 + 0.28 * k, 1.04 + 0.28 * k) for k in range(4)]; im = puerta(co, fi, semilla=2); R = puertas.rejilla_de_cristales(im, np.ones(im.shape[:2], bool), PX); assert len(R) == 8, R


def test_los_cantos_de_la_hoja():
    im = np.full((495, 370, 3), (150, 140, 128), np.uint8); x0, x1 = int(0.42 * PX), int(1.18 * PX); im[495 - int(2.05 * PX):, x0:x1] = (228, 226, 220); im[495 - int(0.9 * PX):, x1:] = (120, 84, 50); im[60:300, x0 + 30:x1 - 30] = (40, 44, 48)
    d = puertas.donde_la_hoja(im, np.ones(im.shape[:2], bool), PX); assert abs(d[0] - 0.42) < 0.02 and abs(d[1] - 1.18) < 0.02 and abs(d[2] - 2.05) < 0.03


def test_una_pared_lisa_no_es_una_hoja(): assert puertas.donde_la_hoja(np.full((495, 370, 3), 200, np.uint8), np.ones((495, 370), bool), PX) is None


if __name__ == "__main__": [f() for n, f in list(globals().items()) if n.startswith("test_")]; print("bien")
