"""(26 dic) de qué color es la puerta y su cerco, mirándolos"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import puertas

N = lambda **k: dict(dict(blanca=0.0, crema=0.0, madera=0.0, gris=0.0, negra=0.0, color=0.0), **k)


def test_la_blanca_en_sombra_es_blanca_y_la_de_madera_no():
    assert puertas.pintura(None, [116, 100, 77], N(blanca=.67, crema=.23, madera=.06)) == [235, 233, 228]
    assert puertas.pintura(None, [132, 80, 9], N(blanca=.02, crema=.02, madera=.94)) == [132, 80, 9]
    assert puertas.pintura(None, [44, 32, 15], N(negra=.58, gris=.26, madera=.11)) == [44, 32, 15]
    c = puertas.pintura(None, [205, 174, 140], N(blanca=.2, crema=.72)); assert c[0] > 230 and c[2] < 222      # crema de verdad


def test_el_cerco_blanco_el_de_madera_y_ninguno():
    assert puertas.cerco(None, [149, 132, 116], dict(blanco=.40, madera=.02, oscuro=.14, sin=.44)) == ([238, 237, 233], True)
    assert puertas.cerco(None, [144, 117, 66], dict(blanco=.11, madera=.75, oscuro=.12, sin=.02)) == ([144, 117, 66], True)
    assert puertas.cerco(None, [139, 113, 90], dict(blanco=.09, madera=.01, oscuro=.01, sin=.89))[1] is False      # el paso de piedra


if __name__ == "__main__":
    for f in [v for k, v in list(globals().items()) if k.startswith("test_")]: f(); print("bien:", f.__name__)
