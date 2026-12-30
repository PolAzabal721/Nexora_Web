import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import frentes


def _armario(n=3, b=.34, t=.06, l=.12):
    R = np.random.default_rng(1); im = np.full((880, 720, 3), 175, np.uint8); P = []
    for i in range(n):
        x0, x1 = i * 720 // n, (i + 1) * 720 // n; an = x1 - x0; z = R.integers(20, 110, (12, 6, 3)).repeat(80, 0).repeat(60, 1); y0, y1, a0, a1 = int(t * 880), int((1 - b) * 880), x0 + int(l * an), x1 - int(l * an); im[y0:y1, a0:a1] = z[:y1 - y0, :a1 - a0]; P.append(dict(u0=i / n, u1=(i + 1) / n, v0=0.0, v1=1.0, tipo="puerta", revuelto=40.0))
    return im, P


SI = lambda F: dict(espejo=.84, vitrina=.01, nada=.15)


def test_espejo_solo_arriba():
    im, P = _armario(); n = frentes.puertas_con_espejo([dict(p) for p in P], im, P, 1.8, 2.2, SI); c = P[1]["cristal"]
    assert n == 3 and abs(c[2] - .34) < .02 and abs(c[3] - .06) < .02 and abs(c[0] - .12) < .03 and all(p["espejo_dentro"] for p in P)


def test_vitrina_y_puerta_lisa_no():
    im, P = _armario(); assert frentes.puertas_con_espejo([dict(p) for p in P], im, P, 1.8, 2.2, lambda F: dict(espejo=.1, vitrina=.8, nada=.1)) == 0 and "espejo_dentro" not in P[0]
    im = np.full((880, 720, 3), 175, np.uint8); assert frentes.puertas_con_espejo([dict(p) for p in P], im, P, 1.8, 2.2, SI) == 0
