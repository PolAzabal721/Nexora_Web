import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import camas

Q = lambda u, w=.47: dict(u=u, v=0.0, w=w, color=[1, 2, 3])


def test_el_cojin_de_encima_no_es_la_almohada():
    c = dict(bulto=dict(alto=.24, hasta=.5), almohadas=[Q(-.278)]); assert camas.tapadas(c) and c["almohadas"] == [] and len(c["cojines_encima"]) == 1


def test_las_almohadas_a_la_vista_se_quedan():
    for c in (dict(bulto=dict(alto=.2, hasta=.4), almohadas=[Q(-.55, .75), Q(.127, .75)]), dict(almohadas=[Q(-.278)]), dict(bulto=dict(alto=.2, hasta=.4), almohadas=[])): assert not camas.tapadas(c) and "cojines_encima" not in c
