"""(1 ene) donde el muro se hunde y las fotos dicen chimenea, la hay; si no lo dicen o el muro es liso, no"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import chimeneas as c

R = np.random.default_rng(0); a, e, n = np.zeros(2), np.array([1.0, 0.0]), np.array([0.0, 1.0])


def muro(hueco): u = R.uniform(0, 4, 40000); z = R.uniform(0, 2, 40000); h = hueco & (u > 1.5) & (u < 2.3) & (z < 1.0); return np.c_[u, np.where(h, -0.4, 0.0), z]


def test_chimenea():
    rec = lambda q, px: (np.zeros((60, 60, 3), np.uint8), 1.0); f = lambda X, v, D: c.por_fotos(X, a, e, n, 4.0, None, rec, lambda im, t: D, notas=v)
    q = f(muro(True), 0.99, []); assert 1.0 < q["u0"] < 1.5 and 2.3 < q["u1"] < 2.8 and 0.95 < q["z1"] < 1.5
    q = f(muro(True), 0.99, [("fireplace", 0.5, 0.2, 0.8, 0.0, 0.65)]); assert abs(q["u0"] - 1.24) < 0.1 and abs(q["z1"] - 1.235) < 0.01      # con su recuadro
    assert f(muro(True), 0.2, []) is None and f(muro(False), 0.99, []) is None


if __name__ == "__main__": test_chimenea(); print("bien")
