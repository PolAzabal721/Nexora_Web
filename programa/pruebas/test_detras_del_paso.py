"""(26 dic) la habitación que se ve por una puerta abierta: dónde está su fondo, sus lados, y que no se meta en la de delante"""
import os, sys, types
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pasos

A, EU, NOR = np.array([0.0, 0.0]), np.array([1.0, 0.0]), np.array([0.0, -1.0])      # la pared, en y = 0; la habitación, en y < 0; lo de detrás, en y > 0
Q = dict(u0=1.0, u1=1.8, z1=2.05)


def nube(fondo=2.6, izq=0.6, hoja=True, mueble=False):
    r = np.random.default_rng(0); P, N = [], []
    def pon(p, n): P.append(p); N.append(np.tile(np.array(n, float), (len(p), 1)))
    pon(np.c_[r.uniform(izq, 2.6, 3000), np.full(3000, fondo) + r.normal(0, .02, 3000), r.uniform(0, 2.4, 3000)], (0, -1, 0)); pon(np.c_[r.uniform(izq, 2.4, 2000), r.uniform(.2, fondo, 2000), r.normal(0, .01, 2000)], (0, 0, 1)); pon(np.c_[np.full(1500, izq) + r.normal(0, .015, 1500), r.uniform(.2, fondo, 1500), r.uniform(0, 2.4, 1500)], (1, 0, 0))
    if hoja: pon(np.c_[np.full(1500, 1.82), r.uniform(.05, .8, 1500), r.uniform(0, 2.0, 1500)], (1, 0, 0))      # la hoja, abierta hacia el otro lado
    if mueble: pon(np.c_[r.uniform(1.2, 1.6, 900), np.full(900, 1.2), r.uniform(.3, .9, 900)], (0, -1, 0))
    return np.concatenate(P), np.concatenate(N)


def test_el_fondo_y_los_lados():
    for mu in (False, True):
        X, N = nube(mueble=mu); c = pasos.medir(X, N, A, EU, NOR, Q, 2.6); assert abs(c["D"] - 2.6) < .08 and abs(c["ua"] - .6) < .06 and c["lados"] == (True, False) and c["ub"] > 2.6      # la hoja abierta no es una pared
    assert pasos.medir(X[:100], N[:100], A, EU, NOR, Q, 2.6) is None


def test_no_se_mete_en_la_casa():
    c = dict(D=2.6, ua=.2, ub=3.0, H=2.6); ele = [[0, 0], [4, 0], [4, -4], [0, -4]]; assert pasos.sin_pisar(c, Q, A, EU, NOR, ele) == c
    ele = [[-3, -4], [4, -4], [4, 0], [2.4, 0], [2.4, 3], [6, 3], [6, 5], [-3, 5], [-3, 1.5], [0.0, 1.5], [0.0, 0], [-3, 0]]; r = pasos.sin_pisar(dict(c, D=2.6), Q, A, EU, NOR, ele); assert r is None or (r["ub"] <= 2.45 and r["D"] <= 3.0)


def test_por_donde_se_pasa():
    """la pared se vio de 0 a 1,2 y de 1,9 a 3; el hueco estaba apuntado diez centímetros a la izquierda"""
    class C:
        def __init__(s, x): s.C = np.array([x, -2.0, 1.5]); s.w, s.h = 192, 256; s.fx = s.fy = 200.0; s.cx, s.cy = 96.0, 128.0; s.d = dict(escala=1.0); s._prof = None
        def proyectar(s, X): d = np.asarray(X) - s.C; z = d[:, 1]; return s.fx * d[:, 0] / z + s.cx, s.cy - s.fy * d[:, 2] / z, z
        def profundidad(s): v, u = np.mgrid[0:256, 0:192]; x = s.C[0] + (u + .5 - s.cx) / s.fx * 2.0; return np.where((x > 1.2) & (x < 1.9), 4.5, 2.0)
    f = pasos.afinar(dict(u0=1.1, u1=1.8, z1=2.05), [C(x) for x in (1.0, 1.5, 2.0, 1.3)], A, EU, NOR, 3.0); assert f and abs(f[0] - 1.2) < .04 and abs(f[1] - 1.9) < .04 and f[2]


if __name__ == "__main__": [f() for n, f in list(globals().items()) if n.startswith("test_")]; print("bien")
