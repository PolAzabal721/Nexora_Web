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


def test_una_vitrina_sobre_su_aparador_no_se_corta():
    import etapa_objetos as eo
    r = np.random.default_rng(0); b = dict(cx=0.0, cy=0.0, sx=1.0, sy=.4, yaw=0.0, z0=0.0, z1=1.9); n = 6000; P = np.c_[r.uniform(-.5, .5, n), r.uniform(-.2, .2, n), r.uniform(0, 1.9, n)]; assert eo.dos_cuerpos(P, b, .82)
    Q = P[(P[:, 2] < .82) | (np.abs(P[:, 0] - .2) < .14)]; assert not eo.dos_cuerpos(Q, b, .82)                             # una lámpara alta encima de la cómoda
    assert not eo.dos_cuerpos(P[P[:, 2] < 1.15], dict(b, z1=1.15), .9)                                                       # lo de encima de la encimera


def test_la_altura_medida_tampoco_corta_la_vitrina():
    import alturas
    r = np.random.default_rng(0); b = dict(cx=0.0, cy=0.0, sx=1.0, sy=.4, yaw=0.0, z0=0.0, z1=1.9); n = 9000
    ab = np.c_[r.uniform(-.5, .5, n), np.full(n, -.2) + r.normal(0, .004, n), r.uniform(.05, .82, n)]; ta = np.c_[r.uniform(-.5, .5, n), r.uniform(-.2, .2, n), np.full(n, .82) + r.normal(0, .004, n)]; ar = np.c_[r.uniform(-.48, .48, n), r.uniform(-.02, .12, n), r.uniform(.82, 1.9, n)]
    X = np.r_[ab, ta, ar]; N = np.r_[np.tile([0, -1.0, 0], (n, 1)), np.tile([0, 0, 1.0], (n, 1)), np.tile([0, -1.0, 0], (n, 1))]; T = type("T", (), dict(log=lambda s, m: None))()
    o = dict(tipo="armario", caja=dict(b)); alturas.corregir(T, [o], X, N); assert o["caja"]["z1"] > 1.8 and .7 < o["dos_cuerpos"] < .95
    o = dict(tipo="armario", caja=dict(b)); alturas.corregir(T, [o], np.r_[ab, ta, ar[np.abs(ar[:, 0]) < .1]], np.r_[N[:2 * n], N[2 * n:][np.abs(ar[:, 0]) < .1]]); assert o["caja"]["z1"] < .95      # solo un jarrón alto encima
