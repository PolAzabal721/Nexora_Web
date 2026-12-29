"""(30 dic) un taburete blanco de patas verdes"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _T:
    def log(self, m): pass


def _c(col, z=0.43, n=900):
    r = np.random.default_rng(0); return np.c_[r.uniform(-.15, .15, n), r.uniform(-.15, .15, n), r.normal(z, .004, n)], np.tile([0, 0, 1.0], (n, 1)), np.clip(np.array(col) + r.normal(0, 8, (n, 3)), 0, 255)


def _s(es="taburete"): return dict(tipo="silla", estilo=es, nombre="s", color=[44, 60, 50], caja=dict(cx=0.0, cy=0.0, sx=.32, sy=.32, yaw=0.0, z0=0.0, z1=.44))


def test_taburete():
    import asiento_visto as a
    o = _s(); assert a.poner(_T(), [o], *_c([200, 198, 190])) == 1 and min(o["color"]) > 180 and o["color_patas"] == [44, 60, 50]


def test_con_cosas_encima_o_del_mismo_color_no():
    import asiento_visto as a
    X, N, C = _c([200, 198, 190]); C[::2] = [20, 20, 160]; C[1::4] = [250, 40, 40]; assert a.poner(_T(), [_s()], X, N, C) == 0
    assert a.poner(_T(), [_s()], *_c([60, 78, 66])) == 0
