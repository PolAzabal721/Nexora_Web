"""(31 dic) los armarios de puertas de lamas se dibujaban lisos"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import puertas_lamas as pl

PX = 300


class T:
    def __init__(s): s.L = []
    def log(s, m): s.L.append(m)


def _hoja(ancho, alto, dos=False, paso=0.028):
    im = np.full((int(alto * PX), int(ancho * PX), 3), 150, np.uint8); y = np.arange(im.shape[0]) / PX; r = ((y % paso) < 0.4 * paso) & (y > 0.1) & (y < alto - 0.1) & (np.abs(y - alto / 2) > 0.05)
    for a, b in ([(0.06, ancho / 2 - 0.06), (ancho / 2 + 0.06, ancho - 0.06)] if dos else [(0.06, ancho - 0.06)]): im[np.ix_(r, np.arange(int(a * PX), int(b * PX)))] = 70
    return np.clip(im + np.random.RandomState(0).normal(0, 4, im.shape), 0, 255).astype(np.uint8)


def _o(ancho, alto): return dict(id=1, nombre="a", tipo="armario", frente="y0", texturas=dict(y0="f"), caja=dict(sx=ancho, sy=0.5, z0=0, z1=alto), paneles=[dict(u0=0.0, u1=1.0, v0=0.0, v1=1.0, tipo="puerta", cristal=[.1, .1, .1, .1], tiradores=[[.5, .6, True, .1]])])


def test_una_hoja_con_su_travesano():
    o = _o(0.45, 1.6); assert pl.poner(T(), [o], lambda f: _hoja(0.45, 1.6), notas=lambda z: 0.95) == 1
    q = o["paneles"][0]["lamas"]; assert abs(q["paso"] - 0.028) < 0.002 and len(q["v"]) == 2 and 0.05 < q["u"][0] < 0.22 and "cristal" not in o["paneles"][0]


def test_la_ancha_son_dos():
    o = _o(0.85, 1.6); assert pl.poner(T(), [o], lambda f: _hoja(0.85, 1.6, dos=True), notas=lambda z: 0.95) == 2
    a, b = o["paneles"]; assert abs(a["u1"] - 0.5) < 0.03 and a["u1"] == b["u0"] and a["tiradores"][0][0] > 0.8 > b["tiradores"][0][0]


def test_lisa_o_sin_nota_no():
    o = _o(0.45, 1.6); assert not pl.poner(T(), [o], lambda f: np.full((480, 135, 3), 150, np.uint8), notas=lambda z: 0.95) and not pl.poner(T(), [o], lambda f: _hoja(0.45, 1.6), notas=lambda z: 0.3)


def test_las_de_arriba_como_las_demas():
    o = _o(0.85, 2.4); L = dict(paso=0.028, u=[0.15, 0.85], v=[[0.1, 0.9]])
    o["paneles"] = [dict(u0=0.0, u1=0.5, v0=0.0, v1=0.77, tipo="puerta", lamas=L), dict(u0=0.5, u1=1.0, v0=0.0, v1=0.77, tipo="puerta", lamas=L), dict(u0=0.0, u1=1.0, v0=0.77, v1=1.0, tipo="puerta", tiradores=[[0.46, 0.45, False, 0.04], [0.55, 0.45, False, 0.04]])]
    assert pl._las_demas(T(), o, 0.85) == 2 and len(o["paneles"]) == 4 and all(p["lamas"]["paso"] == 0.028 for p in o["paneles"])
    o["paneles"] = [dict(u0=0.0, u1=0.2, v0=0.0, v1=1.0, tipo="puerta", lamas=L), dict(u0=0.2, u1=1.0, v0=0.0, v1=1.0, tipo="puerta")]; assert pl._las_demas(T(), o, 0.85) == 0
