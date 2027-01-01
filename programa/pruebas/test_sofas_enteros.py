"""(1 ene) el sofá cortado por la mitad sale entero; no se come la pared, ni el sofá de otro color, ni al que ya lleva saliente"""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import enteros

t = types.SimpleNamespace(log=lambda s: None); R = np.random.default_rng(0)


def nube(x0, x1, z=0.45, n=4000): k = int(n * (x1 - x0)); return np.c_[R.uniform(x0, x1, k), R.uniform(-0.5, 0.5, k), R.normal(z, 0.01, k)]


def so(cx, sx, **k): return dict(dict(id=1, tipo="sofa", nombre="sofá", caja=dict(cx=cx, cy=0.0, sx=sx, sy=1.0, yaw=0.0, z0=0.0, z1=0.85)), **k)


def largo(X, C, O): enteros.sofas(t, O, X, C); return O[0]["caja"]["sx"]


def test_entero():
    X = nube(0, 2.8); C = np.full((len(X), 3), 120, np.uint8); assert abs(largo(X, C, [so(0.65, 1.3)]) - 2.8) < 0.1
    puf = dict(id=2, tipo="sillon", nombre="puf", caja=dict(cx=2.0, cy=-0.8, sx=0.8, sy=0.8, yaw=0.0, z0=0.0, z1=0.45)); assert abs(largo(X, C, [so(0.65, 1.3), puf]) - 2.8) < 0.1      # le roza por delante
    k = 9000; P = np.c_[R.uniform(0, 2.8, k), R.uniform(0.44, 0.5, k), R.uniform(0, 2.4, k)]; C2 = np.full((len(X) + k, 3), 120, np.uint8); assert abs(largo(np.r_[X, P], C2, [so(0.65, 1.3)]) - 2.8) < 0.1      # la pared de detrás no lo corta


def test_lo_que_no_es_suyo():
    X = nube(0, 2.8); C = np.full((len(X), 3), 120, np.uint8); C[X[:, 0] > 1.3] = (150, 30, 30); assert largo(X, C, [so(0.65, 1.3)]) == 1.3      # otro color
    C[:] = 120; assert largo(X, C, [so(0.65, 1.3, partes=[[0, 1, 0, 1], [1, 2, 0, 1]])]) == 1.3
    k = 20000; P = np.c_[R.uniform(1.8, 2.0, k), R.uniform(-0.5, 0.5, k), R.uniform(0, 2.4, k)]; C2 = np.full((len(X) + k, 3), 120, np.uint8); assert largo(np.r_[X, P], C2, [so(0.65, 1.3)]) < 1.95      # un muro atravesado sí


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f()
    print("bien")
