# el parche repetido del suelo no debe llevar manchas grandes de luz
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from etapa_escena import parece_madera, parche_suelo, sin_manchas


def test_quita_el_degradado_y_deja_las_juntas():
    p = np.tile(np.linspace(80, 180, 132)[None, :, None], (132, 1, 3))   # mancha de luz de lado a lado
    p[::22] -= 40                                                          # juntas finas
    q = sin_manchas(p, 132 / 8)
    col = q.mean((0, 2))
    assert col[20:-20].std() < 0.1 * p.mean((0, 2))[20:-20].std()
    assert q[22].mean() < q[11].mean() - 25                                # la junta sigue ahí
    assert abs(q.mean() - p.mean()) < 3


def test_el_parche_es_del_color_del_suelo_y_no_la_mancha_mas_lisa():
    rng = np.random.default_rng(0)
    img = np.clip(rng.normal(0, 12, (660, 660, 1)) + np.array([140, 110, 80]), 0, 255).astype(np.uint8)
    img[:200, :200] = (110, 125, 150)   # mancha azulada y lisa
    p = parche_suelo(img, np.ones((660, 660), bool), [], 0.0, 0.0, 220)
    r, g_, b = p.reshape(-1, 3).mean(0)
    assert r > b + 30


def test_tarima_solo_si_no_parece_baldosa():
    assert parece_madera((140, 110, 80))        # roble
    assert parece_madera((95, 88, 80))          # tarima gris oscura
    assert not parece_madera((215, 212, 205))   # baldosa clara
    assert not parece_madera((110, 125, 150))   # azulado
