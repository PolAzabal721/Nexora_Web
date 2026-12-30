import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import etapa_escena as ee

R = np.random.default_rng(0); B = dict(cx=0.0, cy=0.0, sx=1.8, sy=0.6, z0=0.0, z1=2.2, yaw=0.0)


def _plano(x0, x1, y, z0, z1, n=6000): return np.c_[R.uniform(x0, x1, n), np.full(n, y), R.uniform(z0, z1, n)]


def test_el_armario_de_espejos_es_uno():
    X = np.r_[_plano(-0.9, 0.9, -0.3, 0, 0.8), _plano(-0.9, -0.5, -0.3, 0.8, 2.2), _plano(-0.5, 0.9, -0.3, 0.8, 2.2, 9000)]; assert ee.frente_entero(X, B, 0.4, 1.8, 1.82, 0.77)


def test_dos_alturas_de_verdad():
    X = np.r_[_plano(-0.9, 0.9, -0.3, 0, 0.8), _plano(-0.9, -0.5, -0.3, 0.8, 2.2), _plano(-0.5, 0.9, 0.3, 0.8, 2.2)]; assert not ee.frente_entero(X, B, 0.4, 1.8, 1.82, 0.77)      # encima de lo bajo solo se ve la pared
