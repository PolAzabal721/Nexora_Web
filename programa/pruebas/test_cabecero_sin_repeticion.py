"""(1 ene) un cabecero en el que nada se repite no puede dejar a la cama sin mirar"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import cabeceros


def test_no_se_para():
    for k in range(60):
        r = np.random.default_rng(k); n = int(r.integers(30, 200)); x = np.linspace(0, 1, n); M = np.tile((r.uniform(50, 200) * (x > r.uniform(0.2, 0.8)) + r.uniform(0, 30) * x)[None], (40, 1)); p, m = cabeceros.repeticion(M, 100); assert 0 <= m <= 1 and p >= 0


def test_los_barrotes_siguen_saliendo():
    M = np.full((60, 300), 200.0); M[:, ::12] = 30; p, m = cabeceros.repeticion(M, 100); assert abs(p - 0.12) < 0.01 and m > 0.5


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f()
    print("bien")
