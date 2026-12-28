import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import math
import numpy as np
import mesas, sillas, chimeneas


class T:
    def log(self, *a): pass


def test_una_estanteria_no_es_una_mesa():
    o = dict(id=1, nombre="mesa", tipo="mesa", color=[60, 40, 30], color_tablero=[210, 230, 80], caja=dict(cx=0, cy=0, sx=0.88, sy=0.37, yaw=0, z0=0.04, z1=0.89)); O = [o]
    assert mesas.son_muebles(T(), O, None, None, notas=lambda o: dict(mesa=0.13, estanteria=0.76, mueble=0.11)) == 1 and o["tipo"] == "estanteria" and "color_tablero" not in o
    a = dict(id=2, nombre="mesa", tipo="mesa", color=[60, 40, 30], caja=dict(cx=0, cy=0, sx=1.4, sy=0.42, yaw=0, z0=0.04, z1=0.8)); assert mesas.son_muebles(T(), [a], None, None, notas=lambda o: dict(mesa=0.1, estanteria=0.2, mueble=0.7)) == 1 and a["tipo"] == "mueble_bajo"      # un aparador
    e = dict(o, tipo="mesa"); assert mesas.son_muebles(T(), [e], None, None, notas=lambda o: dict(mesa=0.39, estanteria=0.05, mueble=0.56)) == 0 and e["tipo"] == "mesa"      # un escritorio con su cajón
    assert not mesas.es_mueble(0.40, dict(mesa=0.0, estanteria=0.9, mueble=0.1))      # muy baja: mesa de centro


def test_dos_veces_el_mismo_puf():
    b = lambda **k: {**dict(cx=0.0, cy=0.0, sx=0.5, sy=0.5, yaw=0.0, z0=0.0, z1=0.37), **k}
    O = [dict(id=1, tipo="silla", estilo="reposapies", nombre="silla 1", detecciones=9, caja=b()), dict(id=2, tipo="mesita", estilo="puf", nombre="mesita", detecciones=4, caja=b(cx=0.02, cy=0.09, sx=0.44, sy=0.32, z0=0.33, z1=0.34)), dict(id=3, tipo="mesita", estilo="puf", nombre="otro", detecciones=4, caja=b(cx=1.0))]
    assert sillas.pufs_dobles(T(), O) == 1 and [o["id"] for o in O] == [1, 3]


def test_tapizado_hasta_abajo_o_con_patas():
    r = np.random.default_rng(0); b = dict(cx=0.0, cy=0.0, sx=0.5, sy=0.5, yaw=0.3, z0=0.0, z1=0.4); a = r.uniform(-1, 1, 4000); l = r.integers(0, 4, 4000); u, v = np.where(l < 2, np.where(l == 0, -1, 1), a) * 0.25, np.where(l < 2, a, np.where(l == 2, -1, 1)) * 0.25; c, s = math.cos(0.3), math.sin(0.3); P = np.c_[u * c - v * s, u * s + v * c, r.uniform(0.02, 0.4, 4000)]
    assert sillas.hasta_abajo(b, P) > 0.9
    Q = P[(P[:, 2] > 0.25) | (np.abs(np.abs(u) - 0.25) < 0.03) & (np.abs(np.abs(v) - 0.25) < 0.03)]; assert sillas.hasta_abajo(b, Q) < 0.4


def test_mueble_y_hogar_de_la_chimenea():
    q = dict(u0=1.44, u1=2.28, z1=0.92); an, u0, al = 2.24, 0.74, 1.62; D = [("fireplace insert", s, (a - u0) / an, (b - u0) / an, c / al, d / al) for s, a, b, c, d in ((0.52, 1.44, 2.32, 0, 0.93), (0.48, 1.45, 2.31, 0, 0.92), (0.47, 1.2, 2.52, 0, 1.2), (0.39, 1.2, 2.53, 0, 1.2), (0.36, 1.2, 2.52, 0, 1.2), (0.27, 1.2, 2.54, 1.13, 1.21))]
    f, h, r = chimeneas.recuadros(D, u0, an, al, q); assert abs(f[0] - 1.2) < 0.02 and abs(f[3] - 1.2) < 0.02 and abs(h[0] - 1.445) < 0.02 and abs(h[3] - 0.925) < 0.02 and abs(r - 1.13) < 0.02
    assert chimeneas.recuadros(D[:2], u0, an, al, q) is None


def test_el_hogar_con_su_losa_de_piedra():
    q = dict(u0=1.54, u1=2.86, z1=1.34); D = [("x", s, a, b, c, d) for s, a, b, c, d in ((0.5, 1.54, 2.94, 0, 1.33), (0.4, 1.54, 2.94, 0, 1.33), (0.33, 1.54, 2.94, 0, 1.63), (0.33, 1.55, 2.94, 0, 1.62), (0.6, 1.95, 2.55, 0, 0.62), (0.55, 1.95, 2.55, 0, 0.62), (0.35, 1.76, 2.72, 0, 1.05), (0.31, 1.76, 2.72, 0, 1.06))]
    px = 100; I = np.full((250, 450, 3), 90, np.uint8); f = lambda a0, a1, b0, b1, c: I.__setitem__((slice(int(250 - b1 * px), int(250 - b0 * px)), slice(int(a0 * px), int(a1 * px))), c); f(1.54, 2.94, 0, 1.33, (70, 40, 20)); f(1.76, 2.72, 0, 1.05, (190, 180, 165)); f(1.95, 2.55, 0, 0.62, (30, 30, 30))
    m, h, _ = chimeneas.recuadros(D, 0.0, 1.0, 1.0, q, I, px); assert abs(m[3] - 1.33) < 0.02 and abs(h[3] - 1.055) < 0.03 and abs(h[0] - 1.76) < 0.02      # no el arco, ni los candelabros de encima
