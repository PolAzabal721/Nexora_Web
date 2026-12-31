import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import huecos_cerrados as H, tapas

R = np.random.default_rng(0)


class T: log = staticmethod(lambda *a: None)


def _o(): return dict(tipo="armario", nombre="a", frente="y0", caja=dict(z0=.9, z1=2.2), texturas=dict(y0="f"), paneles=[dict(tipo="hueco", u0=0., u1=.92, v0=.5, v1=1., lleno=True)])


def test_puerta_lisa(): im = np.clip(210 + R.normal(0, 4, (500, 200, 3)), 0, 255).astype(np.uint8); o = _o(); assert H.poner(T, [o], lambda f: im, lambda q: .44, True) == 1 and o["paneles"][0]["tipo"] == "puerta" and o["paneles"][0]["v0"] == 0


def test_balda_llena(): im = R.integers(0, 255, (500, 200, 3)).astype(np.uint8); o = _o(); assert H.poner(T, [o], lambda f: im, lambda q: .44, True) == 0 and o["paneles"][0]["tipo"] == "hueco"


def test_mesa_negra():
    m = dict(tipo="mesa", brilla=True, color=[132, 112, 95], color_tablero=[132, 112, 95], color_patas=[47, 31, 20]); f = lambda o, n: tapas.es_lacada_negra(o, None, None, dict(negra=n)); assert f(m, .51) and not f(m, .3) and not f(dict(m, brilla=False), .9) and not f(dict(m, color_patas=[190, 150, 100]), .9) and not f(dict(m, color_tablero=[217, 214, 210]), .9)
