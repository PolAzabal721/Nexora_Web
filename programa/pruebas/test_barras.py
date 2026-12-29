"""(29 dic) la barra de un bar, medida en la nube: su tapa entera y qué lados llegan al suelo"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _T:
    def log(self, m): pass


def _nube(atras):
    r = np.random.default_rng(0); n = 9000; T = np.c_[r.uniform(-1.1, 1.1, n), r.uniform(-0.35, 0.35, n), r.normal(1.1, 0.006, n)]; F = np.c_[r.uniform(-1.05, 1.05, n), r.normal(-0.27, 0.005, n), r.uniform(0, 1.05, n)]; L = [(T, (0, 0, 1)), (F, (0, -1, 0))]
    if atras: L.append((F * [1, -1, 1], (0, 1, 0)))
    return np.concatenate([p for p, _ in L]), np.concatenate([np.tile(np.array(v, float), (len(p), 1)) for p, v in L]), np.concatenate([np.tile([60, 160, 190] if i else [190, 120, 70], (len(p), 1)) for i, (p, _) in enumerate(L)])


def test_barra_y_su_otra_punta():
    import barras
    a = dict(id=0, tipo="mesa", nombre="mesa 1", caja=dict(cx=-0.2, cy=0.0, sx=1.6, sy=0.6, yaw=0.0, z0=0.02, z1=1.12)); b = dict(id=1, tipo="mesa", nombre="mesa 2", caja=dict(cx=1.0, cy=0.1, sx=0.7, sy=1.0, yaw=0.0, z0=0.0, z1=1.1)); O = [a, b]; X, N, C = _nube(False); assert barras.poner(_T(), O, X, N, C) == 1 and O == [a]
    assert abs(a["caja"]["sx"] - 2.2) < 0.12 and set(a["mostrador"]) == {"y0"} and a["mostrador"]["y0"]["color"] == [60, 160, 190] and 0.04 < a["mostrador"]["y0"]["mete"] < 0.13


def test_una_mesa_alta_no_es_una_barra():
    import barras
    r = np.random.default_rng(1); X = np.c_[r.uniform(-0.6, 0.6, 4000), r.uniform(-0.3, 0.3, 4000), r.normal(1.0, 0.005, 4000)]; O = [dict(id=0, tipo="mesa", nombre="mesa", caja=dict(cx=0.0, cy=0.0, sx=1.2, sy=0.6, yaw=0.0, z0=0.0, z1=1.0))]; assert barras.poner(_T(), O, X, np.tile([0, 0, 1.0], (4000, 1)), np.zeros((4000, 3))) == 0 and "mostrador" not in O[0]
