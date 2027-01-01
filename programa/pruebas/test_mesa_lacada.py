# (1 ene) 41126494: la mesa oscura y brillante se quedaba con el color del camino de mesa
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tapas


def _con(monkeypatch, c, parte=0.3): monkeypatch.setattr(tapas, "madera_en_la_nube", lambda o, X, C: (c, parte))


def test_el_camino_no_es_la_mesa(monkeypatch):
    _con(monkeypatch, [153, 118, 88]); assert tapas.color_de_madera(dict(color=[1, 1, 1], color_tablero=[90, 63, 49]), None, None, None, True) is None


def test_la_de_pino_que_parecia_de_cristal(monkeypatch):
    _con(monkeypatch, [190, 150, 90]); assert tapas.color_de_madera(dict(color=[1, 1, 1], color_tablero=[200, 204, 204]), None, None, None, True) == [190, 150, 90]
