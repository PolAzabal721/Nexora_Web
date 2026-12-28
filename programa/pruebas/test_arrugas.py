"""(28 dic) las arrugas de la colcha"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "modelos_casa.py")


def _f():
    s = open(RUTA, encoding="utf8").read(); d = dict(np=np)
    for f in ("_ruido", "arrugas"): i = s.index(f"def {f}("); exec(s[i:s.index("\n\n\n", i)], d)
    return d["arrugas"]


def test_sin_escalones_y_de_su_alto():
    """una raya recta partía la cama por el medio (x = 0)"""
    X, Y = np.meshgrid(np.arange(-1.1, 1.1, 0.004), np.arange(-1.1, 1.1, 0.004), indexing="ij")
    for s in range(4):
        h = _f()(X, Y, 1.0, s); assert max(np.abs(np.diff(h, axis=0)).max(), np.abs(np.diff(h, axis=1)).max()) < 0.012 and 0.02 < h.max() - h.min() < 0.16


def test_la_estirada_y_la_revuelta():
    import camas
    assert camas.arrugada(dict(lisa=.67, algo=.31, mucho=.02)) < 0.3 and camas.arrugada(dict(lisa=.13, algo=.46, mucho=.41)) > 0.7


if __name__ == "__main__": test_sin_escalones_y_de_su_alto(); print("bien")
