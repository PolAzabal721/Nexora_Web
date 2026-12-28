"""(26 dic) la hoja de una puerta abierta, medida en la nube"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import hojas

W = dict(nombre="pared_n", a=[0.0, 3.0], b=[4.0, 3.0]); Q = dict(u0=1.0, u1=1.8, z1=2.05)


def _plano(o, e, n, largo, z0, z1, paso=0.02):
    a, z = np.meshgrid(np.arange(0, largo, paso), np.arange(z0, z1, paso)); a, z = a.ravel(), z.ravel(); return np.c_[o[0] + a * e[0], o[1] + a * e[1], z], np.tile([*n, 0.0], (len(a), 1))


def _nube(angulo=None, pared=False):
    P = [_plano((0, 3.0), (1, 0), (0, -1), 1.0, 0, 2.5), _plano((1.8, 3.0), (1, 0), (0, -1), 2.2, 0, 2.5), _plano((1.0, 3.0), (1, 0), (0, -1), 0.8, 2.05, 2.5)]
    if angulo is not None:                                                    # la hoja, con sus dos caras: bisagras en el canto derecho
        t = math.radians(angulo); e = np.array([math.cos(t), -math.sin(t)]); n = np.array([math.sin(t), math.cos(t)])      # (hacia dentro es −y)
        P += [_plano(np.array([1.8, 3.0]) + sg * 0.02 * n + 0.01 * e, e, sg * n, 0.78, 0.01, 2.03) for sg in (-1, 1)]
    if pared: P.append(_plano((1.8, 3.0), (0, -1), (-1, 0), 1.5, 0, 2.5))
    r = np.random.default_rng(0); X, N = (np.concatenate(x) for x in zip(*P)); return X + r.normal(0, 0.004, X.shape), N


def test_encuentra_la_hoja_y_la_mide():
    for g in (60, 90, 115):
        r = hojas.buscar(*_nube(g), W, Q, 2.5, [W]); assert r and r["lado"] == "der" and abs(r["angulo"] - g) <= 3 and abs(r["sx"] - 0.78) < 0.06 and hojas.vale(r)[0], (g, r)
        t = math.radians(g); c = np.array([1.8, 3.0]) + 0.40 * np.array([math.cos(t), -math.sin(t)]); assert np.hypot(r["cx"] - c[0], r["cy"] - c[1]) < 0.05, (g, r, c)


def test_una_pared_no_es_una_hoja():
    r = hojas.buscar(*_nube(pared=True), W, Q, 2.5, [W]); assert r is None or not hojas.vale(r)[0], r
    assert hojas.buscar(*_nube(), W, Q, 2.5, [W]) is None


def test_la_puerta_cerrada_que_era_la_hoja_apoyada_sobra():
    class T:
        def log(self, *a): pass
    pe = dict(nombre="pared_e", a=[4.0, 3.0], b=[4.0, 0.0], puertas=[dict(u0=0.1, u1=0.9, z1=2.0), dict(u0=1.6, u1=2.4, z1=2.0)]); e = dict(paredes=[W, pe], objetos=[dict(tipo="puerta", abierta=True, de_paso="pared_n", caja=dict(cx=3.85, cy=2.5, sx=0.8, sy=0.04, yaw=math.pi / 2, z0=0, z1=2.0))])
    assert hojas.repetidas(T(), e) == 1 and [q["u0"] for q in pe["puertas"]] == [1.6]


if __name__ == "__main__":
    for f in [v for k, v in list(globals().items()) if k.startswith("test_")]: f(); print("bien:", f.__name__)
