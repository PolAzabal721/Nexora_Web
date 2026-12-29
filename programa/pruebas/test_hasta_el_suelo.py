"""(29 dic) un armario medido solo por arriba llega hasta el suelo; uno de cocina, colgado, se queda"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _T:
    def log(self, m): pass


def _arm(z0, z1): return dict(tipo="armario", nombre="a", caja=dict(cx=0.0, cy=0.0, sx=0.9, sy=0.5, yaw=0.0, z0=z0, z1=z1))


def _nube(z0, z1, y=-0.25, n=12000):
    r = np.random.default_rng(0); return np.c_[r.uniform(-0.45, 0.45, n), r.normal(y, 0.004, n), r.uniform(z0, z1, n)], np.tile([0, -1.0, 0], (n, 1))


def test_baja_hasta_el_suelo():
    import hasta_el_suelo as h
    o = _arm(1.58, 2.2); X, N = _nube(0.0, 2.2); assert h.bajar(_T(), [o], X, N, lambda b: "y0") == 1 and o["caja"]["z0"] == 0.0


def test_el_de_cocina_se_queda_colgado():
    import hasta_el_suelo as h
    o = _arm(1.4, 2.1); a, na = _nube(1.4, 2.1); b, nb = _nube(0.0, 0.9, -0.5); assert h.bajar(_T(), [o], np.r_[a, b], np.r_[na, nb], lambda b: "y0") == 0


def test_se_para_encima_de_lo_que_hay_debajo():
    import hasta_el_suelo as h
    o, p = _arm(1.4, 2.1), _arm(0.0, 0.8); X, N = _nube(0.0, 2.1); h.bajar(_T(), [o, p], X, N, lambda b: "y0"); assert abs(o["caja"]["z0"] - 0.8) < 1e-6


def test_torre_con_un_estante_abierto():
    import hasta_el_suelo as h
    o, p = _arm(0.92, 1.8), _arm(0.0, 0.46); a, na = _nube(0.92, 1.8); b, nb = _nube(0.0, 0.46); c, nc = _nube(0.46, 0.92, 0.0, 2000); h.bajar(_T(), [o, p], np.r_[a, b, c], np.r_[na, nb, nc], lambda b: "y0"); assert abs(o["caja"]["z0"] - 0.46) < 1e-6
    q, r = _arm(1.4, 2.1), _arm(0.0, 0.9); r["caja"].update(sy=0.9, cy=-0.2); a, na = _nube(1.4, 2.1); c, nc = _nube(0.9, 1.4, -0.4, 2000); h.bajar(_T(), [q, r], np.r_[a, c], np.r_[na, nc], lambda b: "y0"); assert q["caja"]["z0"] == 1.4
