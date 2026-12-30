import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import cajon_obra as co

R = np.random.default_rng(1); W = dict(nombre="p", a=[0, 0], b=[3, 0])      # la habitación, hacia −y


class T: log = staticmethod(lambda *a: None)


def _nube(ancho, fondo, alto):
    u, z = R.uniform(0, 3, 40000), R.uniform(0, 2.4, 40000); d = np.where((abs(u - 1.5) < ancho / 2) & (z < alto), fondo, 0.0); return np.c_[u, -(d + R.normal(0, .005, 40000)), z]


def _o(): return dict(tipo="inodoro", frente="y0", caja=dict(cx=1.5, cy=-.34, sx=.38, sy=.68, yaw=0, z0=0, z1=.72))


def test_cajon():
    w = dict(W); o = _o(); assert co.mirar(T, o, [w], _nube(.95, .22, 1.15), None, .86) == "cajon"; q = w["cajones"][0]; assert abs(q["u1"] - q["u0"] - .95) < .11 and abs(q["fondo"] - .22) < .02 and abs(q["alto"] - 1.15) < .08 and o["estilo"] == "oculta" and abs(o["caja"]["cy"] + .56) < .02


def test_cisterna():
    w = dict(W); o = _o(); assert co.mirar(T, o, [w], _nube(.40, .18, .80), None, .86) == "cisterna" and "estilo" not in o and "cajones" not in w


def test_pared_lisa():
    w = dict(W); o = _o(); assert co.mirar(T, o, [w], _nube(0, 0, 0), None, .82) == "pared" and o["estilo"] == "oculta"; o = _o(); co.mirar(T, o, [w], _nube(0, 0, 0), None, .30); assert "estilo" not in o
