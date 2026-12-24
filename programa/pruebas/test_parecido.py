import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "banco"))
import numpy as np
import parecido as pa


def test_mapa_uno_mismo_es_1_y_lo_corrido_un_trozo_tambien():
    r = np.random.default_rng(0); A = r.normal(size=(9, 12, 32)); A /= np.linalg.norm(A, axis=-1, keepdims=True); assert np.allclose(pa.mapa(A, A), 1) and pa.mapa(A, np.roll(A, 1, 1))[:, 2:-2].min() > 0.999


def test_mapa_senala_lo_que_ha_cambiado():
    r = np.random.default_rng(1); A = r.normal(size=(9, 12, 64)); A /= np.linalg.norm(A, axis=-1, keepdims=True); B = A.copy(); B[2:6, 3:8] = r.normal(size=(4, 5, 64)); B /= np.linalg.norm(B, axis=-1, keepdims=True); M = pa.mapa(A, B); assert M[3:5, 4:7].max() < 0.6 and M[7:, 9:].min() > 0.99
