import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tapas


def test_madera_oscura_con_el_cielo_reflejado(): c = tapas.color_sin_reflejo([[114, 82, 54]] * 3 + [[190, 216, 232]] * 6 + [[250, 252, 252]] * 2); assert c == [114, 82, 54]


def test_no_se_oscurece_lo_que_es_claro():
    assert tapas.color_sin_reflejo([[86, 90, 85]] * 3 + [[173, 167, 140]] * 7) is None      # escritorio blanco en penumbra
    assert tapas.color_sin_reflejo([[111, 73, 43]] * 3 + [[216, 136, 53]] * 7) is None      # la misma madera, con más luz
    assert tapas.color_sin_reflejo([[114, 82, 54]] * 3 + [[190, 216, 232]] * 3) is None
