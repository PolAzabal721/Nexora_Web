import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cocina


def test_negra():
    assert cocina.es_negra(.82, [251, 234, 215], [[5, 5, 4], [70, 70, 72], [34, 38, 37]]); assert not cocina.es_negra(.82, [251, 234, 215], [[230, 230, 225], [70, 70, 72]]); assert not cocina.es_negra(.28, [86, 86, 84], [[6, 7, 6]]); assert cocina.es_negra(.6, [40, 40, 40], [])
