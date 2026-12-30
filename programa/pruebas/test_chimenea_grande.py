import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import chimeneas

R = np.random.default_rng(0); A = np.zeros(2); E = np.array([1.0, 0.0]); N = np.array([0.0, 1.0])


def _nube(fondo):
    n = 30000; u, z = R.uniform(0, 4, n), R.uniform(0, 2.4, n); b = (u > 1.3) & (u < 2.4) & (z < 1.3); return np.c_[u, np.where(b, -fondo, 0.0) + R.normal(0, .01, n), z]


def test_la_boca_de_una_grande():
    q = dict(u0=.85, u1=2.9, z0=.02, z1=1.85, voto=.45); assert chimeneas.grande(q, _nube(.57), A, E, N); b = q["boca"]; assert abs(b[0] - 1.3) < .08 and abs(b[1] - 2.4) < .08 and abs(b[2] - 1.3) < .08


def test_sin_hueco_no_es_chimenea(): assert not chimeneas.grande(dict(u0=.85, u1=2.9, z0=.02, z1=1.85, voto=.5), _nube(.05), A, E, N)


def test_un_hueco_sin_viga_pide_mas_nota(): assert not chimeneas.grande(dict(u0=.85, u1=2.9, z0=.02, z1=1.85, voto=.33), _nube(.57), A, E, N)


def test_la_viga_que_sale():
    n = 12000; v = np.c_[R.uniform(.9, 2.8, n), .18 + R.normal(0, .01, n), R.uniform(1.4, 1.65, n)]; X = _nube(.57); X = X[~((X[:, 2] > 1.4) & (X[:, 2] < 1.65) & (X[:, 0] > .9) & (X[:, 0] < 2.8))]; q = dict(u0=.85, u1=2.9, z0=.02, z1=1.85, voto=.30); assert chimeneas.grande(q, np.r_[X, v], A, E, N); g = q["viga"]
    assert abs(g["u0"] - .9) < .12 and abs(g["u1"] - 2.8) < .12 and abs(g["z0"] - 1.4) < .08 and abs(g["z1"] - 1.65) < .08 and abs(g["sale"] - .18) < .02


def test_jambas_hasta_donde_llega_la_piedra():
    im = np.full((256, 640, 3), (90, 130, 128), np.uint8); im[:, 170:215] = (120, 100, 75); im[:, 384:420] = (120, 100, 75); u0, u1 = chimeneas.jambas_de_piedra(im, np.ones((256, 640), bool), 160, (1.34, 2.4, 1.4)); assert abs(u0 - 170 / 160) < .05 and abs(u1 - 420 / 160) < .05
