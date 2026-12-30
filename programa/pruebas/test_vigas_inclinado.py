import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import vigas, chimeneas

P = lambda *v: dict(planos=[dict(grados=g, area=a) for g, a in v])


def test_la_viga_no_es_un_tejado():
    assert vigas.no_es_inclinado(P((10, 2.5), (0.2, 13.9)), lambda: .8); assert not vigas.no_es_inclinado(P((10, 2.5), (0.2, 13.9)), lambda: .2); assert not vigas.no_es_inclinado(P((11, 12.7)), lambda: .9); assert not vigas.no_es_inclinado(P((61, 1.9), (67, 1.2), (1, 13)), lambda: .9)


def test_solo_se_pregunta_donde_se_hunde():
    R = np.random.default_rng(0); u, z = R.uniform(0, 4, 20000), R.uniform(0, 2.4, 20000); A, E, N = np.zeros(2), np.array([1., 0.]), np.array([0., 1.]); d = np.where((u > 1.3) & (u < 2.4) & (z < 1.3), -.5, 0.0); assert chimeneas.hundido(np.c_[u, d, z], A, E, N, 4.0) and not chimeneas.hundido(np.c_[u, 0 * u, z], A, E, N, 4.0)
