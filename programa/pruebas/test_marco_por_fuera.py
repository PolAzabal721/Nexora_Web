import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from scipy import ndimage
import cuadros


def espejo(marco, color, pared=(200, 195, 185), corrido=0.0, px=200, m=0.26, semilla=0):
    """un espejo de 80 × 60 cm con su marco, y el recuadro señalado por el cristal → (imagen con margen, dónde se ve)"""
    r = np.random.default_rng(semilla); W, H = int((0.8 + 2 * m) * px), int((0.6 + 2 * m) * px); I = np.zeros((H, W, 3)) + pared; M = int(m * px); f = int(marco * px); s = int(corrido * px); I[M - f:H - M + f, M - f + s:W - M + f + s] = color; d = ndimage.gaussian_filter(r.normal(0, 1, (H, W, 3)), (12, 12, 0)); d = d / d.std() * 45 + 130; I[M:H - M, M + s:W - M + s] = d[M:H - M, M + s:W - M + s]
    return np.clip(I + r.normal(0, 2, I.shape), 0, 255).astype(np.uint8), np.ones((H, W), bool)


def test_marco_ancho_de_madera():
    I, V = espejo(0.12, (150, 80, 35)); r = cuadros.marco_por_fuera(I, V, 200, 0.26); assert r and abs(r["ancho"] - 0.12) < 0.02 and np.abs(np.array(r["color"]) - (150, 80, 35)).max() < 14 and abs(r["du1"] - 0.12) < 0.02


def test_recuadro_corrido():
    I, V = espejo(0.05, (60, 45, 30), corrido=0.03, semilla=1); r = cuadros.marco_por_fuera(I, V, 200, 0.26); assert r and abs(r["ancho"] - 0.05) < 0.015 and abs(r["du1"] - 0.08) < 0.02 and abs(r["du0"] + 0.02) < 0.02


def test_sin_marco():
    I, V = espejo(0.0, (0, 0, 0), semilla=2); assert cuadros.marco_por_fuera(I, V, 200, 0.26) is None
