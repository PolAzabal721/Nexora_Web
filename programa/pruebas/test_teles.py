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
