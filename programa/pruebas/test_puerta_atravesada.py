import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import sitio


class T: log = staticmethod(lambda *a: None)


def test_atravesada():
    r = np.random.default_rng(0); n = 6000; C = np.c_[r.uniform(-.8, .8, n), np.full(n, -2.0), np.full(n, 1.4)]; N = np.arange(n) % 20; P = np.c_[r.uniform(-1, 1, n), np.full(n, 2.0), r.uniform(.3, 2, n)]; o = dict(tipo="puerta", caja=dict(cx=0, cy=0, sx=.8, sy=.04, yaw=0., z0=0., z1=2.1)); O = [o]
    assert sitio.puertas_atravesadas(T, O, (C, P, N)) == 1 and not O
    Q = C + (P - C) * .5; O = [o]; assert sitio.puertas_atravesadas(T, O, (C, Q, N)) == 0 and O; O = [dict(o, de_paso=True)]; assert sitio.puertas_atravesadas(T, O, (C, P, N)) == 0
