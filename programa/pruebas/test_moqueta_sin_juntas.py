import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import suelos


def test_moqueta(): f = suelos.es_moqueta_sin_juntas; assert f({"tarima": .31, "moqueta": .16}, {"moqueta": .87}); assert not f({"tarima": .38, "moqueta": .34}, {"moqueta": .75}); assert not f({"tarima": .97, "moqueta": .0}, {"moqueta": .95}); assert not f({"tarima": .3, "moqueta": .2}, None)


def test_rayas_de_aspiradora():
    """(1 ene) 45663007: moqueta beis con rayas flojas y torcidas (9 cm a 13°, 0,12); con ellas, la nota de «tarima» se multiplicaba por cuatro y salía de tablas"""
    tb = dict(ancho=.09, giro=13.0, fuerza=.12); assert not suelos.tablas_creibles(tb, {"tarima": .47, "espiga": .02, "moqueta": .19, "baldosa": .24}); assert suelos.tablas_creibles(dict(tb, fuerza=.22, giro=45.0), {"tarima": .3})
    assert suelos.es_moqueta_sin_juntas({"tarima": .47, "moqueta": .19}, {"moqueta": .84})
