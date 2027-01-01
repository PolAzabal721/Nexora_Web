import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import banera_vista as B

R = np.random.default_rng(0)


def test_borde(): z = np.r_[R.uniform(.1, 1.2, 3000), R.normal(.65, .01, 3000)]; assert abs(B.borde(z) - .65) < .03; assert B.borde(R.uniform(.1, 2.2, 6000)) is None


def test_vaso():
    im = np.full((100, 247, 3), (150, 130, 100), np.uint8); im[15:, 42:238] = (225, 226, 224); q = B.vaso(im, np.ones((100, 247), bool), 100); assert q and abs(q[0] - .42) < .05 and abs(q[1] - 2.38) < .05 and abs(q[3] - .85) < .05; assert B.vaso(np.full((100, 247, 3), (150, 120, 80), np.uint8), np.ones((100, 247), bool), 100) is None


def test_murete(): c = np.array([[150, 130, 100]] * 36 + [[225, 225, 222]] * 44); assert abs(B.murete(c, np.array([150, 130, 100]), 100) - .36) < .04 and B.murete(np.array([[225, 225, 222]] * 80), np.array([150, 130, 100]), 100) == 0


def test_no_es_un_murete():
    import math, muretes
    o = dict(tipo="banera", estilo="empotrada", caja=dict(cx=1.1, cy=-.23, sx=1.95, sy=.89, yaw=-math.pi / 2)); assert muretes.con_banera(dict(a=[1.55, 1.16], b=[1.55, -1.31]), [o]) and not muretes.con_banera(dict(a=[1.55, -1.31], b=[-.94, -1.31]), [o]) and not muretes.con_banera(dict(a=[1.55, 1.16], b=[1.55, -1.31]), [dict(o, estilo="ducha")])
