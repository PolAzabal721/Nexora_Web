import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R, os.path.join(R, "banco")]
import numpy as np
import desde_arkit as da


def _t(P): return [(100 + 0.1 * k, np.eye(3), -np.array([x, 0.0, 1.5])) for k, x in enumerate(P)]


def test_se_queda_el_tramo_largo():
    P = [0.02 * k for k in range(50)] + [3 + 0.02 * k for k in range(200)]; a, b, n = da.tramo_bueno(_t(P)); assert n == 1 and abs(a - 105.0) < 1e-6 and abs(b - 124.9) < 1e-6


def test_andar_deprisa_no_es_un_salto():
    a, b, n = da.tramo_bueno(_t([0.30 * k for k in range(100)])); assert n == 0 and a == 100 and abs(b - 109.9) < 1e-6
