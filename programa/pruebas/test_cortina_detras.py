"""(31 dic) una cortina con las fotos hechas desde detrás no existe"""
import os, sys
from types import SimpleNamespace as N
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sitio


class T:
    def log(s, m): pass


def _c(y): return dict(tipo="cortina", nombre="c", caja=dict(cx=0.0, cy=y, sx=3.0, sy=0.06, yaw=0.0, z0=0.0, z1=2.4))


def test_fuera_la_que_tiene_fotos_detras_y_no_la_de_la_ventana():
    C = [N(C=np.array([0.1 * i - 1, 1.12, 1.4])) for i in range(14)] + [N(C=np.array([0.02 * i, -0.5, 1.4])) for i in range(60)]
    O = [_c(1.0), dict(_c(2.0), nombre="ventana")]; assert sitio.desde_detras(T(), O, C) == 1 and O[0]["nombre"] == "ventana"
    O = [_c(1.0)]; assert sitio.desde_detras(T(), O, C[10:]) == 0            # cuatro fotos mal puestas no bastan
