"""(1 ene, Pol) el agujero del techo, la escalera que baja con su cristal y el mirador de lados inclinados; y que no se inventan"""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import huecos as q, miradores as mi

R = np.random.default_rng(0); MU = [(0, 0, 0, 4), (0, 4, 5, 4), (5, 4, 5, 0), (5, 0, 0, 0)]; t = types.SimpleNamespace(log=lambda s: None)


def llano(x0, x1, y0, y1, z, nz, d=900): n = int(d * (x1 - x0) * (y1 - y0)); return np.c_[R.uniform(x0, x1, n), R.uniform(y0, y1, n), R.normal(z, .008, n)], np.tile([0, 0, nz], (n, 1))


def pared(a, b, z0, z1, d=900): a, b = np.array(a, float), np.array(b, float); L = np.hypot(*(b - a)); n = int(d * L * (z1 - z0)); e = (b - a) / L; return np.c_[a + (b - a) * R.random((n, 1)), R.uniform(z0, z1, n)], np.tile([-e[1], e[0], 0], (n, 1))


def junta(*L): return np.concatenate([l[0] for l in L]).astype(float), np.concatenate([l[1] for l in L]).astype(float)


def sin(P, x0, x1, y0, y1): X, N = P; k = ~((X[:, 0] > x0) & (X[:, 0] < x1) & (X[:, 1] > y0) & (X[:, 1] < y1)); return X[k], N[k]


def casa(X, N, **k): return q.poner(t, dict(medidas=dict(alto=2.5, caja=dict(muros=MU)), paredes=[]), X, N, mirar=lambda l: k.get("v", dict(cristal=.9, barrotes=0., nada=.1)))


def test_techo():
    te = sin(llano(0, 5, 0, 4, 2.5, -1), 2, 3, 1.5, 2.5); su = llano(0, 5, 0, 4, 0, 1); caja = [pared(a, b, 2.5, 3.1) for a, b in (((2, 1.5), (3, 1.5)), ((3, 1.5), (3, 2.5)), ((3, 2.5), (2, 2.5)), ((2, 2.5), (2, 1.5)))]
    T = casa(*junta(te, su, *caja))["ventanas_techo"]; assert len(T) == 1 and abs(T[0]["x0"] - 2) < .15 and abs(T[0]["y1"] - 2.5) < .25
    assert "ventanas_techo" not in casa(*junta(te, su, llano(2, 3, 1.5, 2.5, 2.9, -1)))      # un escalón del techo, sin paredes que suban
    assert "ventanas_techo" not in casa(*junta(te, su))                       # un trozo de techo sin grabar


def test_escalera():
    su = sin(llano(0, 5, 0, 4, 0, 1), 1, 3.4, 1.5, 2.4); es = [llano(3.4 - .22 * (i + 1), 3.4 - .22 * i, 1.5, 2.4, -.2 * (i + 1), 1, 2500) for i in range(4)]
    h = casa(*junta(su, llano(0, 5, 0, 4, 2.5, -1), *es))["hueco_escalera"]; assert h["sentido"] == -1 and h["eje"] == 0 and abs(h["x1"] - 3.4) < .1 and abs(h["x0"] - 1) < .25 and abs(h["tabica"] - .2) < .03 and len(h["barandillas"]) >= 2
    assert not casa(*junta(su, *es), v=dict(cristal=.1, barrotes=.1, nada=.8))["hueco_escalera"]["barandillas"]
    assert "hueco_escalera" not in casa(*junta(su, *es[:2])) and "hueco_escalera" not in casa(*junta(su))      # un cambio de nivel, o suelo sin grabar


def test_mirador():
    Q = [(0, 0), (0, 4), (5, 4), (5, 3.2), (5.5, 3.2), (5.5, .8), (5, .8), (5, 0)]; L = lambda *p: [pared(a, b, .6, 2.1, 1500) for a, b in zip(p, p[1:])]; b = [(0, 0), (0, 4), (5, 4), (5, 3.2)]; c = [(5, .8), (5, 0), (0, 0)]
    Z = mi.planta(Q, *junta(*L(*b, (5.6, 2.6), (5.6, 1.4), *c)), 2.5); assert Z and abs(Z[4][1] - 2.6) < .12 and abs(Z[5][1] - 1.4) < .12 and abs(Z[4][0] - 5.6) < .06
    assert mi.planta(Q, *junta(*L(*b, (5.5, 3.2), (5.5, .8), *c)), 2.5) is None      # una ventana en caja se queda en caja


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f()
    print("bien")
