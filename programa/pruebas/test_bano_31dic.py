import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import banos, segunda_opinion as S


def test_inodoro_o_banera(): f = lambda i, b: S.es_la_banera({}, None, None, dict(inodoro=i, banera=b, otro=0)); assert f(.07, .86) == .86 and f(.16, .31) == 0 and f(.94, 0) == 0


def test_ducha_contra_la_pared():
    P = [[-.73, 2.48], [1.79, 2.48], [1.79, -1.01], [-.73, -1.01]]; W = [dict(nombre=str(i), a=P[i], b=P[(i + 1) % 4]) for i in range(4)]; O = [dict(tipo="silla", caja=dict(cx=-.37, cy=2.12, sx=.51, sy=.51, yaw=0.)), dict(tipo="escalera", caja=dict(cx=-.4, cy=-.4, sx=.9, sy=1.1, yaw=0.))]
    K = [k for k in banos.candidatas_ducha(dict(objetos=O, paredes=W)) if k.get("pared")]; assert any(abs(k["c"][0] + .28) < .1 and abs(k["c"][1] - .9) < .25 for k in K) and all(np.hypot(*(k["c"] - [-.37, 2.12])) > .4 for k in K)
