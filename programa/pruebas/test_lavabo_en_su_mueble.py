"""(29 dic) el mueble que ya estaba debajo del lavabo es el suyo"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_mueble_debajo():
    import banos
    la = dict(tipo="lavabo", caja=dict(cx=0.78, cy=0.05, sx=0.57, sy=0.41, yaw=1.57, z0=0.65, z1=0.83)); m = dict(id=5, tipo="mueble_bajo", caja=dict(cx=0.86, cy=0.06, sx=0.57, sy=0.63, yaw=-1.57, z0=0.28, z1=0.78)); w = dict(id=6, tipo="mueble_bajo", caja=dict(cx=-0.8, cy=0.06, sx=0.57, sy=0.63, yaw=0.0, z0=0.0, z1=0.78))
    assert banos.mueble_debajo(la, [la, w, m]) is m and banos.mueble_debajo(la, [la, w]) is None


def test_la_tapa_no_tapa_el_seno():
    import banos
    class T:
        def log(self, m): pass
    m = dict(id=5, tipo="mueble_bajo", frente="y0", caja=dict(cx=0.0, cy=0.0, sx=0.57, sy=0.45, yaw=0.0, z0=0.28, z1=0.83)); la = dict(id=1, tipo="lavabo", frente="y0", mueble=5, sobre=True, forma_lavabo="recto", caja=dict(cx=0.0, cy=0.0, sx=0.55, sy=0.41, yaw=0.0, z0=0.65, z1=0.83))
    import numpy as np
    banos.sobre_su_mueble(T(), dict(objetos=[la, m]), la, np.zeros((0, 3))); assert m["sin_tapa"] and m["caja"]["z1"] < la["caja"]["z1"] - 0.02
