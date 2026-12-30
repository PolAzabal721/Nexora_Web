import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sillas, suelos


class T: log = staticmethod(lambda *a: None)


def test_silla_alta():
    N = {id(sillas.ALTA_DE): dict(madera=.95, forrada=.02, plastico=0, metal=.03), id(sillas.ALTA_RESPALDO): dict(aspa=.79, tablas=.05, barrotes=.03, cerrado=.13), id(sillas.ALTA_COJIN): dict(cojin=.8, sin=.2)}; o = {}
    assert sillas.alta_de_madera(T, [o], None, None, lambda D: N[id(D)]) == "aspa" and o == dict(alta_madera="aspa", cojin_atado=True); q = {}; assert sillas.alta_de_madera(T, [q], None, None, lambda D: dict(madera=.07, forrada=.45)) is None and q == {}


def test_baldosa_con_rayas(): assert suelos.es_baldosa_aunque_rayas(dict(baldosa=.72, tarima=.11)) and not suelos.es_baldosa_aunque_rayas(dict(baldosa=.27, tarima=.22)) and not suelos.es_baldosa_aunque_rayas(dict(baldosa=.45, tarima=.30))
