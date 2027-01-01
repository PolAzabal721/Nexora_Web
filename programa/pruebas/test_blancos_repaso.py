# (1 ene) la cómoda blanca que salía de roble porque no tenía pared al lado
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import blancos

T = type("T", (), {"log": lambda s, m: None})()
M = lambda **k: dict(dict(id=1, tipo="armario", nombre="cómoda", color=[202, 192, 155], color_frente=[241, 194, 151], color_lados=[241, 194, 151], color_tapa=[241, 194, 151], madera=True), **k)


def test_blanca_con_luz_de_bombilla():
    o = M(); assert blancos.repaso(T, dict(objetos=[o]), notas=lambda o: dict(pintado=.92, madera=.08, gris=0)) == 1
    c = o["color_frente"]; assert not o["madera"] and min(c) > 190 and max(c) - min(c) < 35 and o["color_lados"] == c and o["color_tapa"] == c


def test_la_de_madera_ni_se_toca():
    o = M(); assert blancos.repaso(T, dict(objetos=[o]), notas=lambda o: dict(pintado=.45, madera=.50, gris=.05)) == 0 and o["madera"]
    o = M(_claro=[1, 1, 1]); assert blancos.repaso(T, dict(objetos=[o]), notas=lambda o: dict(pintado=.99, madera=0, gris=0)) == 0
