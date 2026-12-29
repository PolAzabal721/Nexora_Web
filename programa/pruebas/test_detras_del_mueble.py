"""(29 dic) la pared que atraviesa un mueble bien visto, detrás de él"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NADA = (np.zeros((0, 3)), np.zeros((0, 3)))
Q = [(0, 4), (5, 4), (5, 0), (2, 0), (2, 1), (0, 1)]                          # horario; en (2, 1) hay una esquina que entra


def _m(tipo, cx, cy, sx, sy, g, d=5): return dict(tipo=tipo, nombre=tipo, detecciones=d, caja=dict(cx=cx, cy=cy, sx=sx, sy=sy, yaw=math.radians(g), z0=0.0, z1=0.5))


def test_al_bies_delante_de_la_esquina():
    import detras_del_mueble as d
    o = _m("mesa", 2.0, 1.0, 1.4, 0.5, -45); R = d.planta(Q, [o], *NADA, 2.5); assert R and len(R) == 7 and (2, 1) not in R and not [s for s in d.cruza(R, o["caja"], *NADA, 2.5) if s[1] > 0.15]


def test_a_escuadra():
    import detras_del_mueble as d
    R = d.planta(Q, [_m("sofa", 1.0, 1.1, 1.8, 1.0, 0)], *NADA, 2.5); assert R and abs(min(p[1] for p in R if p[0] < 2.1 and p != (2, 0)) - 0.58) < 0.03


def test_si_la_pared_se_ve_encima_no():
    import detras_del_mueble as d
    r = np.random.default_rng(0); n = 9000; X = np.c_[r.uniform(0, 2, n), np.full(n, 1.0), r.uniform(0, 2.4, n)]; N = np.tile([0, 1.0, 0], (n, 1)); assert d.planta(Q, [_m("sofa", 1.0, 1.1, 1.8, 1.0, 0)], X, N, 2.5) is None
    assert d.planta(Q, [_m("sofa", 1.0, 1.1, 1.8, 1.0, 0, 1)], *NADA, 2.5) is None
