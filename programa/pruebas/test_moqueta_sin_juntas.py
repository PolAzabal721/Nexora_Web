import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import suelos


def test_moqueta(): f = suelos.es_moqueta_sin_juntas; assert f({"tarima": .31, "moqueta": .16}, {"moqueta": .87}); assert not f({"tarima": .38, "moqueta": .34}, {"moqueta": .75}); assert not f({"tarima": .97, "moqueta": .0}, {"moqueta": .95}); assert not f({"tarima": .3, "moqueta": .2}, None)
