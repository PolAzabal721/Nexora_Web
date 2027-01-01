# (1 ene) las vigas oscuras que cuelgan salían blancas: su color, por los puntos que caen dentro
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import vigas

TE = np.array([230, 228, 222.0]); V = lambda: [dict(x0=0, x1=.3, y0=0, y1=4, z0=2.1), dict(x0=2, x1=2.3, y0=0, y1=4, z0=2.2), dict(x0=3, x1=3.1, y0=0, y1=4, z0=2.4)]


def test_cada_una_la_suya():
    r = np.random.default_rng(0); P = lambda n, a, b, z0, z1, c: (np.c_[r.uniform(a, b, n), r.uniform(.2, 3.8, n), r.uniform(z0, z1, n)], np.tile(np.array(c, float), (n, 1)))
    L = [P(3000, 0, 4, 2.48, 2.5, [170, 150, 120]), P(900, .05, .25, 2.1, 2.3, [40, 25, 12]), P(900, 2.05, 2.25, 2.2, 2.4, [165, 150, 118])]; X, C = np.vstack([a for a, _ in L]), np.vstack([b for _, b in L]); v = V()
    S, y = vigas.de_la_nube(v, X, C, 2.5); assert vigas.una_a_una(v, S, y, TE) >= 1; assert v[0]["madera"] and sum(v[0]["color"]) < 200 and not v[1]["madera"] and v[1]["color"] == [230, 228, 222]


def test_sin_puntos_no_opina():
    v = V(); S, y = vigas.de_la_nube(v, np.zeros((10, 3)), np.zeros((10, 3)), 2.5); assert vigas.una_a_una(v, S, y, TE) is None
