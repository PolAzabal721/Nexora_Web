# (1 ene) el camino de mesa: una tira de otro color a lo largo de la tapa, y que en las fotos lo parezca
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import mesas

B = dict(cx=1.0, cy=2.0, sx=1.8, sy=0.9, yaw=0.4, z0=0.0, z1=0.75); T = type("T", (), {"log": lambda s, m: None})()


def _nube(tira):
    r = np.random.default_rng(0); u, v = r.uniform(-.9, .9, 20000), r.uniform(-.45, .45, 20000); C = np.tile([90, 63, 49], (20000, 1)).astype(float)
    if tira: C[np.abs(v) < .2] = [200, 180, 150]
    c, s = np.cos(.4), np.sin(.4); return np.c_[1 + u * c - v * s, 2 + u * s + v * c, r.normal(.75, .004, 20000)], np.clip(C + r.normal(0, 5, C.shape), 0, 255)


def _mesa(): return dict(id=1, tipo="mesa", nombre="mesa", caja=dict(B), color=[90, 63, 49], color_tablero=[90, 63, 49])


def test_lo_ve():
    o = _mesa(); assert mesas.camino_de_mesa(T, [o], None, *_nube(True), notas=lambda o: dict(camino=.8)) == 1
    q = o["camino"]; assert q["eje"] == 0 and abs(q["a"] + .2) < .05 and abs(q["b"] - .2) < .05 and sum(q["color"]) > 400


def test_sin_tira_o_sin_parecerlo_no_hay_camino():
    assert mesas.camino_de_mesa(T, [_mesa()], None, *_nube(False), notas=lambda o: dict(camino=.9)) == 0
    assert mesas.camino_de_mesa(T, [_mesa()], None, *_nube(True), notas=lambda o: dict(camino=.05)) == 0
