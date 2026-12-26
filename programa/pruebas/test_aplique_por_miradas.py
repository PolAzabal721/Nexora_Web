import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
import comprobar

SALA = [dict(nombre="pared_n", a=[-2, 2], b=[2, 2]), dict(nombre="pared_e", a=[2, 2], b=[2, -2]), dict(nombre="pared_s", a=[2, -2], b=[-2, -2]), dict(nombre="pared_o", a=[-2, -2], b=[-2, 2])]


def mira(c, p): c, p = np.array(c, float), np.array(p, float); return c.tolist(), ((p - c) / np.linalg.norm(p - c)).tolist()


def test_las_miradas_tocan_su_pared():
    L = [-1.93, 0.6, 1.8]; M = [mira(c, L) for c in ((1.0, -0.4, 1.4), (1.1, -0.3, 1.45), (0.9, -0.6, 1.4))]; r = comprobar.donde_tocan(M, SALA, 2.5); assert r and r[0]["nombre"] == "pared_o" and abs(r[1] - 2.6) < 0.1 and abs(r[2] - 1.8) < 0.08


def test_cada_una_a_su_pared_no_dice_nada():
    M = [mira((0, 0, 1.4), (-1.9, 0.6, 1.8)), mira((0, 0, 1.4), (1.9, 0.6, 1.8)), mira((0, 0, 1.4), (0.3, 1.9, 1.8))]; assert comprobar.donde_tocan(M, SALA, 2.5) is None and comprobar.donde_tocan([], SALA, 2.5) is None
