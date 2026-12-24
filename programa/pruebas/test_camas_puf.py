"""(24 dic) Camas vistas a trozos, mesas partidas y fotos desde dentro."""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import camas


class T:
    def log(s, x): s.x = x


def _c(cx, cy, sx, sy, z1=.6, yaw=0.0): return dict(cx=cx, cy=cy, sx=sx, sy=sy, yaw=yaw, z0=0.0, z1=z1)


def test_cama_a_trozos():
    """47430483: se vio 1,03 × 1,38; la cama sigue hasta la pared de la derecha"""
    r = np.random.default_rng(0); X = np.c_[r.uniform(-.45, 1.5, 4000), r.uniform(-1.2, .1, 4000), r.normal(.55, .03, 4000)]; den = lambda p: -2 < p[0] < 1.52 and -2.1 < p[1] < 1.5; di = lambda p: min(p[0] + 2, 1.52 - p[0], p[1] + 2.1, 1.5 - p[1])
    o = dict(id=1, tipo="cama", nombre="cama", caja=_c(.06, -.55, 1.03, 1.38)); assert camas.completar(T(), [o], X, den, di) == 1; b = o["caja"]; assert b["sx"] > 1.84 and abs(b["cx"] - b["sx"] / 2 + .455) < .02 and abs(b["sy"] - 1.38) < 1e-6
    o = dict(id=1, tipo="cama", caja=_c(0, 0, 1.95, 1.4)); assert camas.completar(T(), [o], X, den, di) == 0
    o = dict(id=1, tipo="cama", caja=_c(.06, -.55, 1.38, 1.03, yaw=math.pi / 2)); assert camas.completar(T(), [o], X, den, di) == 1 and abs(max(o["caja"]["sx"], o["caja"]["sy"]) - 1.95) < .11 and o["caja"]["cx"] > .4


def test_cama_sin_sitio():
    """con una cómoda al lado no se alarga hacia ella"""
    den = lambda p: -2 < p[0] < 2 and -2 < p[1] < 2; o = dict(id=1, tipo="cama", caja=_c(1.45, 0, 1.0, 1.4)); m = dict(id=2, tipo="armario", caja=_c(.55, 0, .6, 1.2, 1.0)); X = np.zeros((10, 3)); assert camas.completar(T(), [o, m], X, den, lambda p: 1.0) == 0
