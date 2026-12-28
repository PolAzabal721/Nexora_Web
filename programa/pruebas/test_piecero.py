"""(26 dic) el piecero de la cama: dónde está y cómo de alto es, por la nube, y solo si las fotos lo dicen"""
import os, sys, types
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pieceros, camas


def casa(pie=True, mesa=False):
    """una cama de 1,60 × 2,00 con los pies hacia y0; el piecero, 8 cm más allá de donde acaba la caja"""
    r = np.random.default_rng(0); P = [np.c_[r.uniform(-.8, .8, 4000), r.uniform(-1.0, 1.0, 4000), .60 + r.normal(0, .01, 4000)]]
    if pie: P.append(np.c_[r.uniform(-.85, .85, 700), r.normal(-1.08, .012, 700), r.uniform(.2, .78, 700)])
    if mesa: P.append(np.c_[r.uniform(-.8, .8, 3000), r.uniform(-1.6, -1.05, 3000), .75 + r.normal(0, .006, 3000)])
    o = dict(tipo="cama", caja=dict(cx=0.0, cy=0.0, sx=1.6, sy=2.0, yaw=0.0, z0=0.0, z1=.7), frente="y0", cama=dict(alto_colchon=.60, con_cabecero=True, cabecero=dict(tipo="barrotes", paso=.08), color_cabecero=[60, 60, 50])); X = np.concatenate(P); return o, X, np.full((len(X), 3), 90)


def test_en_la_nube():
    o, X, C = casa(); r = pieceros.en_la_nube(X, *camas.ejes(o), .60); assert r and abs(r["d"] - .08) < .03 and abs(r["alto"] - .77) < .05 and r["cubre"] >= .9
    o, X, C = casa(False); assert pieceros.en_la_nube(X, *camas.ejes(o), .60) is None
    o, X, C = casa(False, True); assert pieceros.en_la_nube(X, *camas.ejes(o), .60) is None      # un escritorio arrimado a los pies no lo es


def test_solo_si_las_fotos_lo_dicen(monkeypatch=None):
    t = types.SimpleNamespace(log=lambda s: None); vieja = pieceros.fotos; pieceros.fotos = lambda *a, **k: [1]
    try:
        o, X, C = casa(); n = lambda D: dict(si=.55, no=.30, otro=.15) if "no" in D else dict(barrotes=.4, madera=.45, metal=.1, tapizado=.05); assert pieceros.poner(t, o, [], X, C, n) and o["cama"]["piecero_visto"]["tipo"] == "barrotes" and abs(o["caja"]["sy"] - 2.08) < .03 and abs(o["caja"]["cy"] + .04) < .02
        o, X, C = casa(); assert not pieceros.poner(t, o, [], X, C, lambda D: dict(si=.10, no=.80, otro=.10)) and "piecero_visto" not in o["cama"] and o["caja"]["sy"] == 2.0
        o, X, C = casa(False); assert not pieceros.poner(t, o, [], X, C, lambda D: dict(si=.50, no=.40, otro=.10))
    finally: pieceros.fotos = vieja


if __name__ == "__main__": [f() for n, f in list(globals().items()) if n.startswith("test_")]; print("bien")
