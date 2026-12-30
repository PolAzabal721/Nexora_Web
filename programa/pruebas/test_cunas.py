"""(30 dic) la cuna de 47333838 salía como una cama de 1,95 atravesando la grande"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class T: log = staticmethod(lambda *a: None)


def _o(sx=1.19, sy=.61): return dict(id=1, tipo="cama", nombre="cama 2", caja=dict(cx=0.0, cy=0.0, sx=sx, sy=sy, yaw=0.0, z0=0.0, z1=.74))


def test_se_marca_y_no_se_alarga():
    import cunas, camas
    n = lambda o, C: {k: .97 if k in ("cuna", "blanca") else .01 for k in C}; o = _o(); X = np.random.default_rng(0).uniform([-1, -1.5, .4], [1, 1.5, .7], (9000, 3)); assert cunas.marcar(T(), [o], None, X, n) == 1 and camas.completar(T(), [o], X) == 0 and o["caja"]["sy"] == .61
    o = _o(); assert cunas.marcar(T(), [o], None, X, lambda o, C: {k: .02 for k in C}) == 0 and cunas.marcar(T(), [_o(1.4, 2.0)], None, X, n) == 0


def test_colchon_y_sabana():
    import cunas
    r = np.random.default_rng(0); X = np.c_[r.uniform(-.5, .5, 4000), r.uniform(-.25, .25, 4000), r.normal(.45, .004, 4000)]; o = _o(); o["cuna"] = dict(de="blanca"); cunas.detalle(T(), o, X, np.tile([0, 0, 1.0], (4000, 1)), np.tile([110, 140, 200], (4000, 1))); d = o["cama"]; assert abs(d["alto_colchon"] - .45) < .02 and d["color_colcha"] == [110, 140, 200] and .75 < o["caja"]["z1"] <= 1.0 and o["frente"] == "x0"
