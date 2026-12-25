"""(25 dic) La junta de las baldosas, medida en fotos borrosas: tiene que salir la de verdad."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy import ndimage
import juntas_cerca as jc


def suelo(an, co, ju, gr, borroso=0.004, n=800, corrido=(0.03, 0.05), semilla=0):
    px = jc.PX; r = np.random.default_rng(semilla); y, x = np.mgrid[:n, :n] / px; I = np.zeros((n, n, 3)) + co; d = lambda q, c: np.abs((q - c + an / 2) % an - an / 2); I[(d(x, corrido[0]) < gr / 2) | (d(y, corrido[1]) < gr / 2)] = ju; ix, iy = ((x - corrido[0]) // an).astype(int), ((y - corrido[1]) // an).astype(int); I *= (1 + 0.05 * r.normal(size=(40, 40)))[iy % 40, ix % 40][..., None]
    return np.clip(ndimage.gaussian_filter(I, (borroso * px / 2.35 * 1.6, borroso * px / 2.35 * 1.6, 0)) + r.normal(0, 4, I.shape), 0, 255).astype(np.uint8)


class Foto:
    """una cámara que mira el suelo desde arriba"""
    def __init__(s, im): s.im, s.w, s.h, s.C = im, im.shape[1], im.shape[0], np.array([0.8, 0.8, 1.5])
    def proyectar(s, P): return P[:, 0] * jc.PX, (1.6 - P[:, 1]) * jc.PX, np.full(len(P), 1.5)
    def imagen(s): return s.im
    def libre(s): pass


def mide(co, ju, gr, an=0.17, borroso=0.004):
    C = [Foto(suelo(an, np.array(co, float), np.array(ju, float), gr, borroso, corrido=(0.02 * k, 0.013 * k), semilla=k)) for k in range(9)]; li = np.ones((576, 576), bool)
    return jc.medir(C, dict(x0=0.0, y0=0.0, x1=1.6, y1=1.6), li, 360, dict(ancho=an, alto=an, giro=0.0, color=co, signo=1 if sum(ju) > sum(co) else -1))


def test_barro_con_junta_clara():
    j = mide((140, 74, 45), (178, 150, 128), 0.009); assert j and 0.0065 < j["grueso"] < 0.0125
    a, b = (np.array(j["junta"]) - [140, 74, 45]) * j["grueso"], (np.array([178, 150, 128]) - [140, 74, 45]) * 0.009; assert np.abs(a / b - 1).max() < 0.3, (j, a, b)      # lo que destaca en total, aunque salga algo más fina o más gorda


def test_clara_con_junta_oscura_y_foto_movida():
    for bo in (0.003, 0.009):
        j = mide((220, 212, 190), (120, 116, 108), 0.006, an=0.33, borroso=bo); assert j, bo
        a, b = (np.array(j["junta"]) - [220, 212, 190]) * j["grueso"], (np.array([120, 116, 108]) - [220, 212, 190]) * 0.006; assert np.abs(a / b - 1).max() < 0.35, (bo, j)


def test_sin_juntas_no_se_inventa():
    r = np.random.default_rng(3); C = [Foto(np.clip(np.array([150, 120, 90]) + r.normal(0, 5, (800, 800, 3)), 0, 255).astype(np.uint8)) for _ in range(9)]
    assert jc.medir(C, dict(x0=0.0, y0=0.0, x1=1.6, y1=1.6), np.ones((576, 576), bool), 360, dict(ancho=0.2, alto=0.2, giro=0.0, color=[150, 120, 90], signo=1)) is None
