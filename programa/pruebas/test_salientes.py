"""(24 dic) Salientes de la planta que son muebles: buscarlos y pasar la pared por detrás."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import salientes as sa


def _w(V): return sa.nombrar([dict(a=list(map(float, p)), b=list(map(float, q))) for p, q in zip(V, V[1:] + V[:1])])


def _area(W): return 0.5 * abs(sum(w["a"][0] * w["b"][1] - w["b"][0] * w["a"][1] for w in W))


# en sentido horario visto desde arriba: una habitación de 4 × 5 con una columna de 0,5 × 0,9 en la pared oeste (sube por x = 0)
PILAR = [(0, 0), (0, 2), (.5, 2), (.5, 2.9), (0, 2.9), (0, 5), (4, 5), (4, 0)]
RINCON = [(0, 0), (0, 3.9), (.6, 3.9), (.6, 5), (4, 5), (4, 0)]


def test_pilar():
    W = _w(PILAR); S = sa.buscar(W); assert len(S) == 1 and S[0]["k"] == 3 and abs(S[0]["fondo"] - .5) < 1e-6
    b = sa.caja_de(W, S[0]); assert abs(b["cx"] - .25) < 1e-6 and abs(b["cy"] - 2.45) < 1e-6 and abs(b["sx"] - .9) < 1e-6
    Q = sa.quitar(W, S[0]); assert len(Q) == 4 and abs(_area(Q) - 20) < 1e-6
    Q = sa.quitar(W, S[0], .12, .9); assert len(Q) == 8 and abs(_area(Q) - (20 - .5 * .12)) < 1e-6      # queda el trozo de muro de 12 cm
    Q = sa.quitar(W, S[0], 0, .7); assert len(Q) == 8 and abs(_area(Q) - (20 - .5 * .2)) < 1e-6


def test_rincon():
    W = _w(RINCON); S = sa.buscar(W); assert len(S) == 1 and S[0]["k"] == 2 and abs(S[0]["fondo"] - .6) < 1e-6
    b = sa.caja_de(W, S[0]); assert abs(b["cx"] - .3) < 1e-6 and abs(b["cy"] - 4.45) < 1e-6
    Q = sa.quitar(W, S[0]); assert len(Q) == 4 and abs(_area(Q) - 20) < 1e-6
    W = _w([(0, 1.1), (0, 5), (4, 5), (4, 0), (.6, 0), (.6, 1.1)]); S = sa.buscar(W); assert len(S) == 1; b = sa.caja_de(W, S[0]); assert abs(b["cx"] - .3) < 1e-6 and abs(b["cy"] - .55) < 1e-6
    Q = sa.quitar(W, S[0]); assert len(Q) == 4 and abs(_area(Q) - 20) < 1e-6


def test_lo_que_no_es():
    assert not sa.buscar(_w([(0, 0), (0, 5), (4, 5), (4, 0)]))
    assert not any(q["k"] == 3 for q in sa.buscar(_w([(0, 0), (0, 2), (-.5, 2), (-.5, 2.9), (0, 2.9), (0, 5), (4, 5), (4, 0)])))      # un entrante no es un pilar
    assert not sa.buscar(_w([(0, 0), (0, 3), (2, 3), (2, 5), (4, 5), (4, 0)]))                               # habitación en L


def test_desplazada():
    """la pared sigue 10 cm más atrás después de la columna"""
    W = _w([(0, 0), (0, 2), (.5, 2), (.5, 2.9), (-.1, 2.9), (-.1, 5), (4, 5), (4, 0)]); S = sa.buscar(W); assert len(S) == 1; Q = sa.quitar(W, S[0]); assert abs(_area(Q) - (20 + .1 * 3)) < 1e-6 and len(Q) == 6


def test_altura():
    """un armario de 2,24 m con la pared del fondo por encima; otro que llega al techo"""
    r = np.random.default_rng(0); W = _w(PILAR); s = sa.buscar(W)[0]; H = 2.8
    fr = np.c_[np.full(6000, .5) + r.normal(0, .01, 6000), r.uniform(2.05, 2.85, 6000), r.uniform(0, 2.24, 6000)]; ta = np.c_[r.uniform(0, .5, 1500), r.uniform(2.05, 2.85, 1500), np.full(1500, 2.24) + r.normal(0, .005, 1500)]; pa = np.c_[r.normal(0, .01, 900), r.uniform(2.05, 2.85, 900), r.uniform(2.24, 2.8, 900)]
    assert abs(sa.altura(np.concatenate([fr, ta, pa]), W, s, 0, .9, H) - 2.24) < .03
    fr[:, 2] = r.uniform(0, 2.8, 6000); assert sa.altura(fr, W, s, 0, .9, H) == H


def test_poco_hondo(monkeypatch):
    """(31 dic) una rodaja de 30 cm de fondo no es un armario; si toca al armario de al lado, la pared pasa por detrás y no se inventa otro. Uno de 50 cm, sí"""
    class T:
        def log(self, *a): pass
    monkeypatch.setattr(sa, "trozo_de_mueble", lambda c, W, s: (0.0, sa._e(W[s["frente"]])[1], [200, 200, 200])); monkeypatch.setattr(sa, "que_es", lambda *a: (0.95, "", None, 0, dict(puerta=0, otro=0, armario=1, pared=0))); monkeypatch.setattr(sa, "altura", lambda *a: 2.2); X = np.zeros((0, 3))
    W, N = sa.tratar(T(), _w(PILAR), [], [], X, 2.5); assert len(N) == 1 and len(W) == 4
    fino = [(x if x != .5 else .3, y) for x, y in PILAR]; W, N = sa.tratar(T(), _w(fino), [], [], X, 2.5); assert not N and len(W) == 8
    a = dict(id=0, tipo="armario", nombre="armario 1", caja=dict(cx=.3, cy=1.6, sx=1.2, sy=.6, yaw=np.pi / 2, z0=0, z1=2.1)); W, N = sa.tratar(T(), _w(fino), [a], [], X, 2.5); assert not N and len(W) == 4
