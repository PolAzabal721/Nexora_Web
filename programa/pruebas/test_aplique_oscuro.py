import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
import detalles_pared as dp


def foto(pantalla, pared=(215, 195, 175)):
    I = np.zeros((90, 80, 3), np.uint8) + np.array(pared, np.uint8); I[18:60, 22:58] = pantalla; I[60:72, 37:43] = (120, 120, 120); return I


def test_pantalla_marron():
    c, k = dp.color_de_pantalla(foto((70, 48, 42))); assert max(abs(a - b) for a, b in zip(c, (70, 48, 42))) < 8 and k < 0.62


def test_pantalla_clara_o_nada():
    c, k = dp.color_de_pantalla(foto((250, 240, 220))); assert k > 1.0
    assert dp.color_de_pantalla(np.full((90, 80, 3), 200, np.uint8)) is None
