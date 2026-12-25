"""(24 dic) El murete con su repisa debajo de una ventana."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import muretes as mu


def _nube(fondo, alto=.87, L=3.6, r=np.random.default_rng(0)):
    """pared sur (y = 0, la habitación hacia +y) con la ventana de 0,9 a 2,8 m de alto"""
    f = lambda n, *q: [r.uniform(a, b, n) if b > a else np.full(n, a) + r.normal(0, .006, n) for a, b in q]
    A = np.stack(f(9000, (0, L), (fondo, fondo), (0, alto)), 1); NA = np.tile([0, 1., 0], (9000, 1)); B = np.stack(f(5000, (0, L), (0, max(fondo, .01)), (alto, alto)), 1); NB = np.tile([0, 0, 1.], (5000, 1)); C = np.stack(f(3000, (0, L), (0, 0), (alto, 1.1)), 1); NC = np.tile([0, 1., 0], (3000, 1))
    return np.concatenate([A, B, C]), np.concatenate([NA, NB, NC])


W = dict(nombre="pared_s", a=[3.6, 0], b=[0, 0], ventanas=[dict(u0=.3, u1=1.6, z0=.9, z1=2.8), dict(u0=2.2, u1=3.4, z0=.92, z1=2.8)])


class T:
    def log(s, x): s.x = x


def test_murete():
    X, N = _nube(.42); w = dict(W); assert mu.poner(T(), dict(paredes=[w], objetos=[]), X, N) == 1; q = w["muretes"][0]; assert abs(q["fondo"] - .42) < .03 and abs(q["alto"] - .87) < .02 and q["u0"] == 0 and abs(q["u1"] - 3.6) < 1e-6
    assert mu.delante(w, 1.0) == q["fondo"] and mu.delante(w, 1.0, 1.5) == 0


def test_pared_normal():
    X, N = _nube(0.0); w = dict(W); assert mu.poner(T(), dict(paredes=[w], objetos=[]), X, N) == 0 and "muretes" not in w


def test_un_mueble_no_es_un_murete():
    X, N = _nube(.42); w = dict(W); o = dict(tipo="mueble_bajo", caja=dict(cx=1.8, cy=.21, sx=3.6, sy=.42, yaw=0, z0=0, z1=.87)); assert mu.poner(T(), dict(paredes=[w], objetos=[o]), X, N) == 0


def test_un_radiador_no_es_un_murete(monkeypatch):
    import geometria as g
    monkeypatch.setattr(g, "textura_nitida", lambda *a, **k: (np.zeros((60, 60, 3), np.uint8), 0.9)); q = dict(u0=0.5, u1=2.5, fondo=.15, alto=.73); w = dict(nombre="pared_o", a=[0, 0], b=[0, 3])
    assert mu.de_verdad([1], w, q, lambda F: dict(radiador=.4, murete=.1, mueble=.1, cortina=.4)) == .1 and mu.de_verdad([1], w, q, lambda F: dict(murete=.6 if len(F) == 2 else 0)) == .6
    monkeypatch.setattr(g, "textura_nitida", lambda *a, **k: (np.zeros((60, 60, 3), np.uint8), 0.1)); assert mu.de_verdad([1], w, q, lambda F: {}) is None
