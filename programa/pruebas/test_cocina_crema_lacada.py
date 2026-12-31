"""(31 dic) una cocina crema lacada salía gris o crema según lo seguro que estuviera el programa de que era lacada (47333040)"""
import os, sys
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [P, os.path.join(P, "banco", "color"), os.path.join(P, "banco")]
import cocina


class T:
    def log(self, *a): pass


def hacer(frente=(205, 192, 167)):
    return [dict(tipo="mueble_bajo", bajo_encimera=True, caja={}, madera=False, acabado="mate", color=[195, 189, 178], color_frente=[195, 189, 178], paneles=[dict(color=[195, 189, 178]), dict()], _sin_lavar=dict(color=list(frente), color_frente=list(frente), color_lados=list(frente), paneles=[list(frente), None])) for _ in range(3)]


def test_si_es_crema_recupera_su_tono():
    O = hacer(); assert cocina.de_color_crema(T(), O, None, None, dict(crema=0.58, blanca=0.2, gris=0.1, madera=0.05)) == 3
    assert all(o["crema"] and o["color_frente"] == [205, 192, 167] and o["paneles"][0]["color"] == [205, 192, 167] for o in O)


def test_si_no_lo_es_se_queda():
    O = hacer(); assert cocina.de_color_crema(T(), O, None, None, dict(crema=0.30, blanca=0.5, gris=0.1, madera=0.05)) == 0 and O[0]["color_frente"] == [195, 189, 178]
    O = hacer((200, 196, 190)); assert cocina.de_color_crema(T(), O, None, None, dict(crema=0.58, blanca=0.2, gris=0.1, madera=0.05)) == 0 and O[0]["color_frente"] == [195, 189, 178]


def test_siempre_las_mismas_fotos():
    import ensayo
    class C:
        def __init__(s, n): s.nombre = n + ".jpg"
    K = [C(f"v00_{k:04d}") for k in range(200)]; assert ensayo.las_mismas("41159856", K, [1])[0] == 4 and ensayo.las_mismas("1", K, [1]) == [1]
