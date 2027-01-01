# (1 ene) el relieve de la piedra y del ladrillo: la junta, siempre al fondo, sea clara u oscura; y un poro no es una junta
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import piedra

PX = 260


def _pared(pieza, junta, poro=None):
    r = np.random.default_rng(0); I = np.full((int(1.2 * PX), int(1.5 * PX), 3), pieza, np.float32); f = int(0.075 * PX); g = max(2, int(0.011 * PX)); a = int(0.22 * PX); J = np.zeros(I.shape[:2], bool)
    for k in range(0, I.shape[0], f):
        J[k:k + g] = True
        for x in range((k // f % 2) * a // 2, I.shape[1], a): J[k:k + f, x:x + g] = True
    I[J] = junta; I += r.normal(0, 4, I.shape); P = None
    if poro: P = (int(3.5 * f), int(2.3 * a)); I[P[0] - 1:P[0] + 2, P[1] - 1:P[1] + 2] = poro
    return np.clip(I, 0, 255).astype(np.uint8), J, P


def test_junta_clara_hundida():
    I, J, _ = _pared(110, 200); Z = piedra.relieve(I, PX); assert Z[J].mean() + 90 < Z[~J].mean()


def test_junta_oscura_hundida():
    I, J, _ = _pared(170, 70); Z = piedra.relieve(I, PX); assert Z[J].mean() + 90 < Z[~J].mean()


def test_un_poro_no_es_junta():
    I, J, P = _pared(170, 70, 80); Z = piedra.relieve(I, PX); assert Z[P[0], P[1]] > 0.6 * Z[~J].mean()


def test_ladrillo_y_cemento_igual_de_claros():
    """(1 ene) 47430949: el cemento gris y el ladrillo rojo, con la misma claridad; se hundían ladrillos enteros"""
    import chimeneas
    I, an, al = chimeneas.dibujar_ladrillo((164, 87, 59)); Z = piedra.relieve(I, I.shape[1] / an, True).astype(float); B = chimeneas.dibujar_ladrillo.relieve > 110
    assert Z[~B].mean() + 90 < Z[B].mean() and np.mean((Z > 128) == B) > 0.85
