# el parche repetido del suelo no debe llevar manchas grandes de luz
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from etapa_escena import sin_manchas


def test_quita_el_degradado_y_deja_las_juntas():
    p = np.tile(np.linspace(80, 180, 132)[None, :, None], (132, 1, 3))   # mancha de luz de lado a lado
    p[::22] -= 40                                                          # juntas finas
    q = sin_manchas(p, 132 / 8)
    col = q.mean((0, 2))
    assert col[20:-20].std() < 0.1 * p.mean((0, 2))[20:-20].std()
    assert q[22].mean() < q[11].mean() - 25                                # la junta sigue ahí
    assert abs(q.mean() - p.mean()) < 3
