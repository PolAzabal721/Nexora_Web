"""(26 dic) cada lámpara, encendida o apagada como en las fotos"""
import os, sys, types
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image
import lamparas_vistas as lv

t = types.SimpleNamespace(log=lambda s: None)
foto = lambda v: Image.fromarray(np.full((60, 60, 3), v, np.uint8))


def test_encendida_y_apagada():
    O = [dict(tipo="lampara_pie", nombre="a", caja={}), dict(tipo="lampara_techo", nombre="b", caja={}), dict(tipo="lampara_pie", nombre="c", caja={}), dict(tipo="mesa", nombre="m", caja={}), dict(tipo="lampara_pie", nombre="d", caja={})]; no = {"a": .8, "b": .2, "c": .3}
    F = {"a": [foto(120)], "b": [foto(120)] * 2, "c": [foto(250)], "d": []}; n = lv.encender(t, O, [], lambda f, D: np.array([[no[ahora[0]], .1, .1]] * len(f)), lambda o: (ahora.__setitem__(0, o["nombre"]), F[o["nombre"]])[1])
    assert n == 1 and O[0]["encendida"] and not O[1]["encendida"] and O[2]["encendida"] and "encendida" not in O[3] and "encendida" not in O[4]      # la quemada, encendida; la que no se ve, como siempre


ahora = [None]
if __name__ == "__main__": test_encendida_y_apagada(); print("bien")
