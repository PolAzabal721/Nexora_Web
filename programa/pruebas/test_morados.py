"""(29 dic) una pared morada con luz cálida no es gris"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_morado_y_gris():
    import etapa_detalle as e
    antes = e.LUZ_TECHO[0]
    try:
        e.LUZ_TECHO[0] = np.array([1.14, 1.0, 0.82]); r, g, b = e.pintura([73, 45, 61]); assert min(r, b) > 1.3 * g
        r, g, b = e.pintura([150, 138, 124]); assert max(r, g, b) - min(r, g, b) < 12
    finally: e.LUZ_TECHO[0] = antes
