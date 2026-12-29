"""(29 dic) la península que falta, por su encimera"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _T:
    def log(self, m): pass


def _b(i, cx, cy, sx, sy): return dict(id=i, tipo="mueble_bajo", nombre=f"m{i}", color=[200, 195, 180], caja=dict(cx=cx, cy=cy, sx=sx, sy=sy, yaw=0.0, z0=0.0, z1=0.9))


def _tapa(cx, cy, sx, sy, z=0.9):
    r = np.random.default_rng(int(1e3 * (cx + 5 * cy + 20))); n = int(900 * sx * sy); return np.c_[cx + r.uniform(-.5, .5, n) * sx, cy + r.uniform(-.5, .5, n) * sy, r.normal(z, 0.004, n)]


O = [_b(0, 0.5, 0.0, 1.0, 0.6), _b(1, 1.5, 0.0, 1.0, 0.6), _b(2, 2.5, 0.0, 1.0, 0.6)]


def test_peninsula():
    import encimeras_vistas as e
    X = np.r_[_tapa(1.5, 0, 3.0, 0.6), _tapa(2.7, 1.1, 0.6, 1.6)]; N = np.tile([0, 0, 1.0], (len(X), 1)); L = [dict(o) for o in O]; assert e.poner(_T(), L, X, N, np.full((len(X), 3), 90)) == 1
    b = L[-1]["caja"]; assert abs(b["cx"] - 2.7) < 0.08 and abs(b["cy"] - 1.1) < 0.12 and abs(b["sy"] - 1.6) < 0.2 and L[-1]["tipo"] == "mueble_bajo"


def test_una_mesa_suelta_no():
    import encimeras_vistas as e
    X = np.r_[_tapa(1.5, 0, 3.0, 0.6), _tapa(1.5, 2.2, 1.0, 0.7)]; assert e.poner(_T(), [dict(o) for o in O], X, np.tile([0, 0, 1.0], (len(X), 1)), np.zeros((len(X), 3))) == 0
