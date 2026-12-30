import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import vigas

R = np.random.default_rng(0)


def _techo(vig=(), cada=None, baja=.04, nx=125, ny=100):
    A = np.full((nx, ny), 2.50) + R.normal(0, .004, (nx, ny))
    if cada:
        for u in np.arange(.2, nx * vigas.P, cada): i = int(u / vigas.P); A[i:i + 3] -= baja
    for j, w, z in vig: A[:, j:j + w] = z
    A[R.random((nx, ny)) < .3] = np.nan; return A


def test_la_viga_grande():
    A = _techo([(40, 6, 2.27)]); G = vigas.grandes(A.T); G_ = vigas.grandes(A); assert not G_ and len(G) == 1 and abs((G[0][0] + G[0][1]) / 2 - 43) < 1.5 and abs(G[0][4] - 2.27) < .01 and G[0][3] - G[0][2] > 110


def test_viguetas_a_la_misma_distancia():
    q = vigas.viguetas(_techo(cada=.40)); assert q and abs(q["cada"] - .40) < .02
    assert vigas.viguetas(_techo()) is None


def test_se_recortan_a_la_planta():
    r = vigas._recortar((0.0, 0.2, -3, 3), [(-1, 1, -1, 1), (-1, 1, 1, 2)]); assert r == [(0.0, 0.2, -1, 2)]
