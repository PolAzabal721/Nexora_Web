"""(26 dic) la hoja de una puerta, entera: filas y columnas de plafones y de cristales"""
import os, sys
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import repartos

PX = 220


def _hoja(plafones=(), cristales=(), W=0.78, H=1.98, color=(205, 198, 186), ruido=1.6, semilla=0):
    r = np.random.default_rng(semilla); h, w = int(H * PX), int(W * PX); im = np.zeros((h, w, 3), np.float32) + color; q = lambda v: int(round(v * PX))
    for u0, u1, z0, z1 in plafones:                                           # la moldura: clara por abajo y por un lado, oscura por arriba y por el otro
        a, b, c, d = q(u0), q(u1), h - q(z1), h - q(z0); im[d - 2:d + 1, a:b] *= 1.08; im[c:c + 3, a:b] *= 0.90; im[c:d, a:a + 3] *= 0.93; im[c:d, b - 3:b] *= 1.06
    for u0, u1, z0, z1 in cristales: im[h - q(z1):h - q(z0), q(u0):q(u1)] = (92, 98, 92); im[h - q(z1):h - q(z0), q(u0):q((u0 + u1) / 2)] *= 1.25
    return np.clip(ndimage.gaussian_filter(im, (1, 1, 0)) + r.normal(0, ruido, im.shape), 0, 255).astype(np.uint8)


def _casa(R, V, m=0.035): return len(R) == len(V) and all(min(max(abs(a - b) for a, b in zip(r, v)) for r in R) < m for v in V)


def _mira(im, es): r = repartos.hoja(im, np.ones(im.shape[:2], bool), PX, es); assert r is not None; return r


def test_la_de_seis_plafones():
    V = [(a, b, c, d) for c, d in ((0.20, 0.74), (0.92, 1.50), (1.62, 1.82)) for a, b in ((0.12, 0.34), (0.44, 0.66))]; cr, pl = _mira(_hoja(V), "plafones"); assert not cr and _casa(pl, V), pl


def test_la_de_los_anos_treinta():
    """un plafón ancho arriba y tres de pie debajo"""
    V = [(0.11, 0.67, 1.50, 1.84)] + [(0.11 + 0.20 * k, 0.27 + 0.20 * k, 0.16, 1.34) for k in range(3)]; cr, pl = _mira(_hoja(V, color=(150, 98, 52)), "plafones"); assert not cr and _casa(pl, V), pl


def test_cuatro_cristales_y_uno_con_un_reflejo():
    V = [(0.14, 0.64, 0.20 + 0.42 * k, 0.52 + 0.42 * k) for k in range(4)]; im = _hoja(cristales=V); h = im.shape[0]; im[h - int(0.40 * PX):h - int(0.20 * PX), int(0.14 * PX):int(0.64 * PX)] = (200, 193, 181); cr, pl = _mira(im, "media"); assert _casa(cr, V, 0.05) and not pl, (cr, pl)


def test_media_de_cristal_y_dos_plafones():
    C, V = [(0.12, 0.66, 1.00, 1.84)], [(0.12, 0.33, 0.22, 0.80), (0.45, 0.66, 0.22, 0.80)]; cr, pl = _mira(_hoja(V, C), "media"); assert _casa(cr, C, 0.05) and _casa(pl, V, 0.05), (cr, pl)


def test_lo_que_no_se_vio_sigue_como_lo_que_si():
    V = [(a, b, c, d) for c, d in ((0.20, 0.74), (0.92, 1.50), (1.62, 1.82)) for a, b in ((0.12, 0.34), (0.44, 0.66))]; im = _hoja(V); vi = np.ones(im.shape[:2], bool); vi[: int(1.05 * PX)] = False; im[: int(1.05 * PX)] = 180; cr, pl = repartos.hoja(im, vi, PX, "plafones"); assert max(q[3] for q in pl) > 1.7 and len(pl) >= 4 and all(q[1] - q[0] < 0.3 for q in pl), pl


def test_una_lisa_no_tiene_nada(): im = _hoja(); r = repartos.hoja(im, np.ones(im.shape[:2], bool), PX, "plafones"); assert r is None, r


if __name__ == "__main__":
    for f in [v for k, v in list(globals().items()) if k.startswith("test_")]: f(); print("bien:", f.__name__)
