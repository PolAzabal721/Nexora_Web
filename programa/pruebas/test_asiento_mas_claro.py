import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import telas


def _T(cs, por=3): return [(np.full((40, 40, 3), c, np.uint8), 1.0, 0, i) for i, c in enumerate(cs) for _ in range(por)]


def test_el_asiento_crema_de_las_sillas_de_caoba():
    c = telas.asiento_mas_claro(_T([(194, 148, 97), (203, 151, 98), (188, 144, 95)]), [89, 82, 66]); assert c and abs(c[0] - 194) < 3


def test_no_se_toca():
    T = _T([(194, 148, 97), (203, 151, 98), (188, 144, 95)])
    assert telas.asiento_mas_claro(T, [170, 140, 110]) is None                 # ya iba bien
    assert telas.asiento_mas_claro(T[:6], [89, 82, 66]) is None                # solo dos fotos
    assert telas.asiento_mas_claro(_T([(194, 148, 97), (120, 150, 190), (90, 200, 95)]), [60, 50, 40]) is None      # cada foto dice una cosa


def test_el_granate_no_es_caoba():
    s = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "modelos_mesas.py")).read(); i = s.index("def es_tela_y_no_madera"); D = {}; exec(s[i:s.index("def silla_clasica")], D); f = D["es_tela_y_no_madera"]
    assert f([144, 52, 50], [84, 52, 34]) and f([136, 51, 46], [83, 52, 31]) and f([89, 51, 61], [104, 68, 55])
    assert not f([95, 60, 40], [84, 52, 34]) and not f([76, 46, 30], [84, 52, 34]) and f([191, 146, 96], [81, 48, 32]) and not f([80, 78, 74], [84, 52, 34])
