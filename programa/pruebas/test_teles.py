"""La tele, medida en las fotos: la nube la daba el doble de ancha y corrida; los recuadros del detector dicen dónde está."""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import revisor as rv, teles
from test_revisor import V, vistos


def test_la_tele_vuelve_a_su_sitio():
    b = (.2, .5, 1.0, .08, 0.0, .9, 1.48); D = vistos(b, 15); c = teles.afinar(dict(cx=.55, cy=.5, sx=1.9, sy=.08, yaw=0.0, z0=.7, z1=1.7), V, D)
    assert c and abs(c["cx"] - .2) < .06 and abs(c["cy"] - .5) < 1e-6 and abs(c["sx"] - 1.0) < .1 and abs(c["z0"] - .9) < .05 and abs(c["z1"] - 1.48) < .05


def test_girada_y_con_otra_al_lado():
    a = math.radians(30); b = (.3, .2, .9, .08, a, .8, 1.32); e = (-.7, -.2, .6, .08, a, .75, 1.1); D = vistos(b, 15) + vistos(e, 15); C = [dict(cx=.4, cy=.25, sx=1.3, sy=.08, yaw=a, z0=.7, z1=1.4), dict(cx=-.75, cy=-.2, sx=.7, sy=.08, yaw=a, z0=.7, z1=1.2)]
    L = teles.reparto(V, C, D); r = [teles.afinar(c, V, d) for c, d in zip(C, L)]; assert r[0] and abs(r[0]["sx"] - .9) < .12 and math.hypot(r[0]["cx"] - .3, r[0]["cy"] - .2) < .12 and (r[1] is None or abs(r[1]["sx"] - .6) < .12)


def test_con_pocas_fotos_no_se_toca():
    assert teles.afinar(dict(cx=.55, cy=.5, sx=1.9, sy=.08, yaw=0.0, z0=.7, z1=1.7), V, vistos((.2, .5, 1.0, .08, 0.0, .9, 1.48), 15)[:4]) is None


def test_el_horno_y_su_mueble_caben_juntos():
    G = np.array([[1, 1, 0, 0], [0, 0, 1, 1.0]]); O = np.array([[0, 1.0], [1.0, 0]]); p = np.array([.9, .8])
    assert rv.elegir(dict(G=G, O=O, gr=["cabinet", "electro"]), p) == [0, 1] and rv.elegir(dict(G=G, O=O, gr=["cabinet", "table"]), p) == [0]


class Tr:
    def __init__(s): s.L = []
    def log(s, m): s.L.append(m)


def fotos(b, n, f0=0, s=.8):
    """la misma tele levantada en n fotos, cada una con su error de fondo: 0, 9, 18 cm… (finas: así ya no se pisan)"""
    return [dict(l=rv.TV, s=s, p=.8, f=f0 + i, b=None, caja=(b[0] + .01 * (i % 3), b[1] + .09 * (i % 3 - 1), b[2] + .02 * (i % 2), b[3], b[4], b[5], b[6])) for i in range(n)]


def test_la_misma_tele_vista_en_varias_fotos_es_una():
    import levantar as lv
    b = (.2, .5, 1.0, .06, 0.0, .9, 1.48); T = lv.teles(fotos(b, 6)); assert len(T) == 1 and T[0]["n"] == 6 and abs(T[0]["b"][1] - .5) < .03 and abs(T[0]["b"][2] - 1.0) < .04
    assert len(lv.teles(fotos(b, 6) + fotos((1.6, .5, .6, .06, 0.0, .9, 1.25), 4, 10))) == 2 and lv.teles([]) == []


def test_teles_levantadas_medida_sitio_y_la_que_faltaba():
    b = (.2, .5, 1.0, .06, 0.0, .9, 1.48); t = Tr(); objs = [dict(id=0, tipo="tele", nombre="tele", caja=dict(cx=.45, cy=.45, sx=1.9, sy=.4, yaw=0.0, z0=.7, z1=1.7)), dict(id=1, tipo="electrodomestico", caja=dict(cx=3.0, cy=.5, sx=.6, sy=.6, yaw=0.0, z0=.7, z1=1.4))]
    S = fotos(b, 6) + fotos((-2.0, .5, .6, .06, 0.0, .5, .85), 5, 10) + fotos((3.0, .3, .55, .06, 0.0, .8, 1.3), 5, 20) + fotos((-4.0, .5, .6, .06, 0.0, .5, .85), 1, 30)
    assert teles.levantadas(t, objs, S) == 2 and len(objs) == 3; c = objs[0]["caja"]; assert abs(c["cx"] - .2) < .03 and abs(c["sx"] - 1.0) < .04 and .04 <= c["sy"] <= .08 and abs(c["z1"] - 1.48) < .02 and objs[0]["tele_levantada"] == 6
    assert objs[2]["tipo"] == "tele" and abs(objs[2]["caja"]["cx"] + 2.0) < .03      # la del horno no es una tele, y la vista en una sola foto no basta
    assert teles.medir(t, objs, V, [(f, l, s, q) for f, l, s, q, _ in vistos(b, 15)], None) == 0      # las levantadas ya no se vuelven a medir


def test_la_misma_tele_no_sale_dos_veces():
    """(25 dic) la del detector y la del revisor, una encima de otra"""
    import revisor as rv
    class T:
        def log(s, m): pass
    a = dict(id=1, tipo="tele", seguridad=0.9, caja=dict(cx=0.43, cy=1.26, sx=1.21, sy=0.08, yaw=-0.26, z0=0.39, z1=1.13)); b = dict(id=2, tipo="tele", detecciones=17, caja=dict(cx=0.49, cy=1.22, sx=1.06, sy=0.08, yaw=2.87, z0=0.49, z1=1.13)); c = dict(id=3, tipo="tele", caja=dict(cx=3.0, cy=1.2, sx=1.0, sy=0.08, yaw=0.0, z0=0.5, z1=1.1)); m = dict(id=4, tipo="mesa", caja=dict(cx=0.4, cy=1.2, sx=1.0, sy=0.5, yaw=0.0, z0=0.0, z1=0.4))
    assert [o["id"] for o in rv.sin_teles_dobles(T(), [b, a, c, m])] == [1, 3, 4]
