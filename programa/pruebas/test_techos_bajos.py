"""El dintel de un paso abierto y el falso techo de la cocina se dibujan a su altura; el fondo de un armario colgado, cuatro puntos sueltos y el dintel de una puerta (que ya lo lleva su pared) no son un techo."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import techos_bajos as tb

R = np.random.default_rng(0); H = 2.5
MU = [(0, 0, 6, 0), (6, 0, 6, 4), (6, 4, 0, 4), (0, 4, 0, 0)]


def plano(x0, x1, y0, y1, z, d=3000, r=.006): n = int(d * (x1 - x0) * (y1 - y0)); return np.c_[R.uniform(x0, x1, n), R.uniform(y0, y1, n), z + R.normal(0, r, n)], np.tile([0, 0, -1.0], (n, 1))


def nube(*L): return np.concatenate([q[0] for q in L]), np.concatenate([q[1] for q in L])


def test_dintel_y_cocina():
    X, N = nube(plano(0, 3, 0, 4, H), plano(3, 3.4, 0, 4, 2.1), plano(3.4, 6, 0.3, 4, 2.35)); L = tb.buscar(X, N, H, tb.planta_a_rects(MU), [], MU); assert len(L) == 2
    c, d = sorted(L, key=lambda r: r["x0"], reverse=True); assert abs(c["z"] - 2.35) < .01 and abs(c["x1"] - 6) < .06 and c["y0"] < .06 and abs(d["z"] - 2.1) < .01 and abs(d["x0"] - 3) < .08 and abs(d["x1"] - 3.4) < .08      # la cocina llega hasta su pared, aunque no se viera el último palmo
    esc = dict(techos_bajos=L, medidas=dict(alto=H), objetos=[dict(tipo="lampara_techo", caja=dict(cx=5, cy=2, z0=2.43, z1=2.5)), dict(tipo="armario", caja=dict(cx=5.5, cy=1, z0=0, z1=2.45)), dict(tipo="lampara_techo", caja=dict(cx=1, cy=2, z0=2.43, z1=2.5))])
    T = type("T", (), dict(log=lambda s, m: None))(); tb.acomodar(T, esc); o = esc["objetos"]; assert abs(o[0]["caja"]["z1"] - c["z"]) < 1e-6 and o[0]["caja"]["z0"] < o[0]["caja"]["z1"] and o[1]["caja"]["z1"] < 2.35 and o[2]["caja"]["z1"] == 2.5 and tb.alto_en(esc, 1, 1) == H


def test_lo_que_no_es_un_techo():
    te = plano(0, 6, 0, 4, H)
    assert tb.buscar(*nube(te, plano(2, 4, 0, .4, 2.1)), H, tb.planta_a_rects(MU), [], MU) == []      # si el techo se ve entero, no hay nada delante
    te = plano(0, 6, .4, 4, H); a = plano(2, 4, 0, .4, 2.1); assert len(tb.buscar(*nube(te, a), H, tb.planta_a_rects(MU), [], MU)) == 1
    assert tb.buscar(*nube(te, a), H, tb.planta_a_rects(MU), [dict(cx=3, cy=.2, sx=2, sy=.4, yaw=0.0, z0=2.1, z1=2.4)], MU) == []      # el fondo de un armario
    assert tb.buscar(*nube(te, plano(2, 4, 0, .4, 2.1, d=120)), H, tb.planta_a_rects(MU), [], MU) == []      # cuatro puntos
    te = plano(0, 2.9, 0, 4, H), plano(3.1, 6, 0, 4, H); mu = [(0, 0, 3, 0), (3, 0, 3, 4), (3, 4, 0, 4), (0, 4, 0, 0)]; assert tb.buscar(*nube(*te, plano(2.9, 3.1, 1, 2, 2.05)), H, [(0, 3.2, 0, 4)], [], mu) == []      # el de una puerta


def test_una_arana_en_medio_del_salon_no_es_una_viga():
    """(25 dic) la lámpara de brazos tapa el techo y da puntos planos a 2,35: no toca ninguna pared"""
    te = plano(0, 6, 0, 1.6, H), plano(0, 6, 2.2, 4, H), plano(0, 2.4, 1.6, 2.2, H), plano(3.3, 6, 1.6, 2.2, H); a = plano(2.4, 3.3, 1.6, 2.2, 2.35); assert tb.buscar(*nube(*te, a), H, tb.planta_a_rects(MU), [], MU) == []
