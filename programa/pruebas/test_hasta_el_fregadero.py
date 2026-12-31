import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import cocina

G = (np.array([0., 0.]), np.array([1., 0.]), np.array([0., 1.]), 2.01)
lav = lambda u, d=.37: dict(tipo="lavabo", caja=dict(cx=u, cy=d, sx=.51, sy=.53, yaw=0., z0=.73, z1=.92))


def test_sigue(): o = lav(1.68); r = cocina.hasta_el_fregadero([o], *G, .27, 1.53, .6, .92); assert len(r) == 1 and r[0]["u1"] == 2.01 and r[0]["u0"] == .27 and o["estilo"] == "fregadero" and abs(r[0]["mueble"]["caja"]["sx"] - .48) < .01


def test_no_sigue(): assert not cocina.hasta_el_fregadero([lav(.9)], *G, .27, 1.53, .6, .92) and not cocina.hasta_el_fregadero([lav(1.68, 1.4)], *G, .27, 1.53, .6, .92) and not cocina.hasta_el_fregadero([lav(3.0)], G[0], G[1], G[2], 4.0, .27, 1.53, .6, .92)
