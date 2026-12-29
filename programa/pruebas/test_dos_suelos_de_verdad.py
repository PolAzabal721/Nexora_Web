"""(29 dic) roble en el salón y gris en la cocina son dos suelos"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_gris_y_madera():
    import etapa_detalle as e
    assert e.dos_de_verdad([132, 135, 125], [210, 160, 111], 0.94, 765)
    for a, b in (([173, 133, 91], [160, 125, 85]), ([217, 216, 171], [198, 141, 105]), ([74, 52, 42], [143, 196, 234]), ([157, 149, 151], [221, 211, 177])): assert not e.dos_de_verdad(a, b, 0.95, 700)
