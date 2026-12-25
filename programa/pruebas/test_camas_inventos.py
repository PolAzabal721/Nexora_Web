"""(25 dic) Una cama con las almohadas debajo de la colcha salía con brazos de sofá y un cabecero que no tenía, y una colcha blanca al sol, a manchas."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import camas, plantas, etapa_detalle as ed

T = type("T", (), dict(log=lambda s, m: None))()


def cama(**k): return dict(id=0, tipo="cama", cama=dict(costado_n=dict(hasta=.9), costado_p=dict(hasta=.4), con_cabecero=True, alto_cabecero=.88, **k))


def test_brazos_y_cabecero_solo_si_se_ven(monkeypatch):
    p = dict(brazos=.01, si=.04); monkeypatch.setattr(plantas, "_notas", lambda M, F, D: {k: p.get(k, 0) for k in D})
    o = cama(clase="divan"); camas.sin_inventos(T, o, None, []); assert "costado_n" not in o["cama"] and "costado_p" not in o["cama"] and o["cama"]["con_cabecero"] is False
    p.update(brazos=.43, si=.23); o = cama(); camas.sin_inventos(T, o, None, []); assert o["cama"]["costado_n"] and o["cama"]["con_cabecero"]
    p.update(brazos=0, si=0); o = cama(clase="sofa_cama"); camas.sin_inventos(T, o, None, []); assert o["cama"]["costado_n"]      # un sofá cama los tiene


def test_almohadas_debajo_de_la_colcha():
    r = np.random.default_rng(0); n = 9000; u, v = r.uniform(-1, 1, n), r.uniform(-.75, .75, n); z = np.where(u < -.5, .74, .53) + r.normal(0, .01, n); X = np.c_[u, v, z]; N = np.tile([0, 0, 1.0], (n, 1)); C = np.full((n, 3), 220)
    b = dict(cx=0.0, cy=0.0, sx=2.0, sy=1.5, yaw=0.0, z0=0.0, z1=.75); B = dict(x0=-1.05, x1=4, y0=-3, y1=3); fr, d = ed.detalle_cama(dict(caja=b), X, N, C, B); assert fr == "x1" and .15 < d["bulto"]["alto"] < .25 and .4 < d["bulto"]["hasta"] < .6
    X[:, 2] = .53 + r.normal(0, .01, n); assert "bulto" not in ed.detalle_cama(dict(caja=b), X, N, C, B)[1]


def test_colcha_quemada():
    im = np.full((400, 300, 3), 255, np.uint8); ok = np.ones((400, 300), bool); assert camas.quemada(im, ok) == 1 and camas.colcha_limpia(im, ok, 300) is None
    im = np.clip(200 + np.random.default_rng(0).normal(0, 6, (400, 300, 3)), 0, 255).astype(np.uint8); assert camas.quemada(im, ok) < .01 and camas.colcha_limpia(im, ok, 300) is not None
