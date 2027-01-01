"""(31 dic) el mantel de cuadros con el portátil y los platos encima salía liso"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tableros

PX = 300


def _tela():
    y, x = np.mgrid[0:300, 0:420] / PX; k = 1 + 1.6 * ((x % 0.3) < 0.06) * 1.0; q = 1 + 1.6 * ((y % 0.3) < 0.06) * 1.0; return np.clip(np.stack([np.full(x.shape, 180.0), 30 * k * q, 45 * k * q], -1), 0, 235)


def test_sale_la_tela_de_debajo():
    T = _tela(); im = T.copy(); im[60:160, 60:200] = 40; im[200:270, 260:360] = 240; im = np.clip(im + np.random.RandomState(1).normal(0, 3, im.shape), 0, 255).astype(np.uint8)
    F, m, d = tableros.filas_y_columnas(im, np.ones(im.shape[:2], bool), PX); assert min(d) > 0.11 and np.abs(F[60:160, 60:200].astype(float) - T[60:160, 60:200]).mean() < 25


def test_una_lisa_no_tiene_cuadros():
    im = np.clip(np.full((300, 420, 3), 200.0) + np.random.RandomState(0).normal(0, 5, (300, 420, 3)), 0, 255).astype(np.uint8); assert min(tableros.filas_y_columnas(im, np.ones(im.shape[:2], bool), PX)[2]) < 0.03
