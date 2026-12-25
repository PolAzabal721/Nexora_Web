# (25 dic) Cortinas recogidas con su alzapaños, y a contraluz.
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cortinas


def silueta(h=600, w=200, z=0.45, q=0.35, lado=-1, recta=False):
    M = np.zeros((h, w), bool)
    for y in range(h):
        s = 1 - y / h; an = w * 0.95 if recta else w * (1 - (1 - q) * max(0.0, 1 - (s - z) / (1 - z)) ** 1.5 if s >= z else q + (0.62 - q) * min(1.0, (z - s) / z * 1.6)); M[y, :int(an)] = True
    return M if lado < 0 else M[:, ::-1]


def test_la_recogida_se_ve_en_su_silueta():
    for lado in (-1, 1):
        r = cortinas.recogida(silueta(lado=lado), 260, 0.9); assert r and r["lado"] == lado and abs(r["z"] - 0.45) < 0.09 and abs(r["ancho"] - 0.35) < 0.08, r
    assert cortinas.recogida(silueta(recta=True), 260, 0.9) is None and cortinas.recogida(silueta(), 260, 0.1) is None      # recta, o las fotos dicen que no


def test_a_contraluz_se_aclara_sin_pasarse():
    no = {k: 0.0 for k in cortinas.CLARO}; r = dict(color=[113, 88, 49], foto=np.full((40, 40, 3), (113, 88, 49), np.uint8)); k = cortinas.a_contraluz(np.zeros((50, 50, 3), np.uint8), r, [164, 142, 93], dict(no, beige=0.6, gold=0.4)); assert 1.4 < k < 2.2 and r["foto"].mean() > 110 and r["color"][0] > r["color"][2]
    r = dict(color=[60, 30, 30]); assert cortinas.a_contraluz(np.zeros((50, 50, 3), np.uint8), r, [62, 31, 30], dict(no, burgundy=1.0)) < 1.3 and max(r["color"]) < 80      # una granate oscura lo sigue siendo
