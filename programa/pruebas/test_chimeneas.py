"""La chimenea de obra: hueco con su viga y su estufa; la que tiene su marco se queda con su foto."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import chimeneas as ch


class T:
    def __init__(s): s.L = []
    def log(s, m): s.L.append(m)


PX = 160; PARED = np.array([210, 204, 196])


def pared():
    """pared clara de 3 × 2,5 m con un hueco oscuro de 1,1 × 0,85 y una viga de roble de 1,5 × 0,16 a 0,92"""
    im = np.zeros((400, 480, 3), np.uint8) + PARED.astype(np.uint8); im[400 - int(.85 * PX):, int(1.0 * PX):int(2.1 * PX)] = [40, 32, 26]; im[400 - int(1.08 * PX):400 - int(.92 * PX), int(.8 * PX):int(2.3 * PX)] = [150, 100, 52]; return im, np.ones((400, 480), bool)


def puntos(hondo):
    r = np.random.default_rng(0); u, z = r.uniform(1.02, 2.08, 900), r.uniform(.05, .8, 900); return np.c_[u, np.full(900, hondo) + r.normal(0, .02, 900), z]      # la habitación queda en y < 0: detrás de la pared, y > 0


def mira(notas, hondo=.4):
    im, v = pared(); q = dict(u0=1.0, u1=2.1, z0=0.0, z1=.9, textura="x"); t = T(); k = ch.mirar(t, q, im[400 - int(.9 * PX):, int(1.0 * PX):int(2.1 * PX)], im, v, PX, PARED, puntos(hondo), np.array([0.0, 0.0]), np.array([1.0, 0.0]), np.array([0.0, -1.0]), lambda f, tx: [("wood stove", .6, .35, .65, .02, .8)], lambda D: notas[next(iter(D))]); return k, q


def test_estufa_en_su_hueco_con_viga():
    k, q = mira(dict(estufa=dict(estufa=.9, marco=.05, hueco=.05), redonda=dict(redonda=.8, cuadrada=.2), ladrillo=dict(ladrillo=.9, liso=.1)))
    assert k == "estufa" and q["hueco"] and .3 < q["fondo"] <= .5 and q["ladrillo"] and q["estufa"]["forma"] == "redonda" and abs(q["estufa"]["u"] - 1.55) < .03
    v = q["viga"]; assert abs(v["z0"] - .92) < .03 and abs(v["z1"] - 1.08) < .03 and abs(v["u0"] - .8) < .06 and abs(v["u1"] - 2.3) < .06 and v["color"][0] > v["color"][2] + 60


def test_la_de_marco_se_queda_con_su_foto():
    k, q = mira(dict(estufa=dict(estufa=.1, marco=.85, hueco=.05))); assert k is None and "hueco" not in q
    k, q = mira(dict(estufa=dict(estufa=.6, marco=.3, hueco=.1)), hondo=-.01); assert k is None      # ni se mete en el muro ni está claro


def test_el_ladrillo_casa_por_los_lados():
    A, w, h = ch.dibujar_ladrillo((150, 96, 70)); d = lambda x, y: np.abs(x.astype(float) - y).mean(); assert d(A[:, 0], A[:, -1]) < 14 and d(A[0], A[-1]) < 14 and abs(w - .675) < .01 and abs(h - .6) < .01
