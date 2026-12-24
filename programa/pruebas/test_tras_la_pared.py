"""Un sofá medido de más atraviesa la pared: se corta por ella; una balda o un armario colgado encima no son la pared, y un tabique con cámaras a los dos lados no es el borde de la habitación."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import habitacion as hb

R = np.random.default_rng(0)
C = np.c_[R.uniform(1, 3, 60), R.uniform(-1.5, 1.5, 60), np.full(60, 1.5)]
SOFA = dict(cx=.3, cy=0.0, sx=2.2, sy=1.0, yaw=0.0, z0=0.0, z1=.8)


def plano(x, y0, y1, z0=0.0, z1=2.5, n=2500): return np.c_[x + R.normal(0, .008, n), R.uniform(y0, y1, n), R.uniform(z0, z1, n)], np.tile([1.0, 0, 0], (n, 1))


def test_se_corta_por_la_pared():
    X, N = plano(0.0, -2, 2); q = hb.tras_la_pared(X, N, SOFA, C); assert q and abs(q["sx"] - 1.4) < .05 and abs(q["cx"] - .7) < .03 and q["sy"] == 1.0
    a = np.pi / 2; q = hb.tras_la_pared(X, N, dict(SOFA, sx=1.0, sy=2.2, yaw=a), C); assert q and abs(q["sy"] - 1.4) < .05 and abs(q["cx"] - .7) < .03      # girado, igual


def test_lo_de_encima_no_es_la_pared():
    X, N = plano(0.0, -.5, .5, 1.2, 2.0); assert hb.tras_la_pared(X, N, SOFA, C) is None      # un armario colgado, solo encima del mueble
    X, N = plano(0.0, -2, 2); assert hb.tras_la_pared(X, N, dict(SOFA, z1=2.0), C) is None and hb.tras_la_pared(X, N, dict(SOFA, cx=1.15), C) is None      # alto, o que solo la roza
    c2 = C.copy(); c2[::2, 0] *= -1; assert hb.tras_la_pared(X, N, SOFA, c2) is None      # un tabique
