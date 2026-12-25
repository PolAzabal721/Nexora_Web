"""La nevera combi vista en dos trozos es una sola."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import neveras as ne


def test_nevera_partida_en_dos():
    """(25 dic, casa 47334395) la de verdad mide 0,63 × 0,57 × 1,75"""
    T = type("T", (), dict(log=lambda s, m: None))(); O = lambda: [dict(id=9, tipo="armario", nombre="mueble alto 4", caja=dict(cx=-1.70, cy=-1.75, sx=.52, sy=.78, yaw=np.pi, z0=0.0, z1=.80)), dict(id=13, tipo="electrodomestico", nombre="e", caja=dict(cx=-1.52, cy=-1.83, sx=.61, sy=.36, yaw=np.pi / 2, z0=.84, z1=1.77)), dict(id=3, tipo="silla", caja=dict(cx=0, cy=0, sx=.5, sy=.5, yaw=0, z0=0, z1=.9))]
    L = O(); assert ne.unir(T, L, {13: dict(nevera=.97)}) == 1 and [o["id"] for o in L] == [13, 3]; b = L[0]["caja"]; assert b["z0"] == 0 and b["z1"] == 1.77 and abs(b["sx"] - .62) < .03 and abs(b["sy"] - .61) < .03
    L = O(); assert ne.unir(T, L, {13: dict(nevera=.3, horno=.6)}) == 0 and len(L) == 3 and L[1]["caja"]["z0"] == .84      # un horno en alto se queda
