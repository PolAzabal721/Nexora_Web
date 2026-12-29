"""(29 dic) paredes en diagonal: se corta la esquina que no existe y se deja en paz la que sí"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
Q = [(0.0, 3.0), (4.0, 3.0), (4.0, 0.0), (0.0, 0.0)]; CAM = np.array([[1 + 0.05 * i, 1.8] for i in range(20)])


def _muro(a, b, n=9000):
    r = np.random.default_rng(1); a, b = np.array(a, float), np.array(b, float); t = r.random(n); e = (b - a) / np.hypot(*(b - a)); P = np.c_[a + (b - a) * t[:, None], r.uniform(0.0, 2.5, n)]; P[:, :2] += r.normal(0, 0.008, (n, 1)) * [-e[1], e[0]]; return P, np.tile([-e[1], e[0], 0.0], (n, 1))


def _casa(L): Z = [_muro(a, b) for a, b in L]; return np.concatenate([z[0] for z in Z]), np.concatenate([z[1] for z in Z])


def test_corta_el_chaflan():
    import diagonales as di, habitacion as hb
    X, N = _casa([((0, 3), (4, 3)), ((4, 3), (4, 1.5)), ((4, 1.5), (2.5, 0)), ((2.5, 0), (0, 0)), ((0, 0), (0, 3))]); R = di.planta(Q, X, N, 2.5, CAM); assert R and len(R) == 5 and abs(abs(di.area(R)) - (12 - 1.125)) < 0.12
    W = hb.muros_de(R); assert len(W) == 5 and len({w["nombre"] for w in W}) == 5 and sum(w["torcida"] for w in W) == 1


def test_deja_la_esquina_que_se_ve():
    import diagonales as di
    X, N = _casa([((0, 3), (4, 3)), ((4, 3), (4, 0)), ((4, 0), (0, 0)), ((0, 0), (0, 3)), ((4, 1.5), (2.5, 0))]); assert di.planta(Q, X, N, 2.5, CAM) is None      # un armario puesto en la esquina, en diagonal
    X, N = _casa([((0, 3), (4, 3)), ((4, 3), (4, 0)), ((4, 0), (0, 0)), ((0, 0), (0, 3))]); assert di.planta(Q, X, N, 2.5, CAM) is None


def test_rellena_el_escalon():
    import diagonales as di
    P = [(0.0, 3.0), (4.0, 3.0), (4.0, 1.4), (1.6, 1.4), (1.6, 0.0), (0.0, 0.0)]; X, N = _casa([((0, 3), (4, 3)), ((4, 3), (4, 2.4)), ((4, 2.4), (1.6, 0)), ((1.6, 0), (0, 0)), ((0, 0), (0, 3))]); g = np.stack(np.meshgrid(np.arange(0, 4, 0.05), np.arange(0, 3, 0.05)), -1).reshape(-1, 2); g = g[g[:, 0] - g[:, 1] < 1.55]; X = np.concatenate([X, np.c_[g, np.zeros(len(g))]]); N = np.concatenate([N, np.tile([0, 0, 1.0], (len(g), 1))])
    R = di.planta(P, X, N, 2.5, CAM); assert R and abs(abs(di.area(R)) - (12 - 2.88)) < 0.25


def test_ni_inodoro_en_el_salon():
    import segunda_opinion as so
    assert so.inodoros(None, dict(objetos=[dict(tipo="sofa")], paredes=[]), [], D={}) == 0


def test_estanteria_ordenada():
    import frentes
    c = lambda a, b, d, e, t="hueco": dict(u0=a, u1=b, v0=d, v1=e, tipo=t)
    P = [c(0, .3, .5, 1), c(0, .3, 0, .5), c(.3, .5, .8, 1), c(.3, .62, .5, .8), c(.5, .62, .8, 1), c(.32, .62, .22, .5, "puerta"), c(.3, .62, 0, .22), c(.62, 1, .5, 1), c(.62, 1, 0, .5)]
    Q = frentes.estanteria_ordenada(P, 1.2, 1.3); assert sorted({round(p["u0"], 2) for p in Q}) == [0, 0.3, 0.62] and [p["tipo"] for p in Q].count("puerta") == 1 and abs(sum((p["u1"] - p["u0"]) * (p["v1"] - p["v0"]) for p in Q) - 1) < 1e-6
    P = [c(0, 1, i / 8, (i + 1) / 8) for i in (0, 1, 2, 5, 6, 7)] + [c(0, 1, 3 / 8, 5 / 8)]; assert len(frentes.estanteria_ordenada(P, 0.8, 2.2)) == 8
    P = [c(0, 1, 0, .5, "puerta"), c(0, 1, .5, 1)]; assert frentes.estanteria_ordenada(P, 1, 1) is P
