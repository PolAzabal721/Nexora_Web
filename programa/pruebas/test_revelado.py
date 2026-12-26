"""revelado.py se carga dentro de Blender con exec: aquí se comprueba la cuenta de la exposición, que no necesita Blender"""
import os

s = open(os.path.join(os.path.dirname(__file__), "..", "revelado.py"), encoding="utf8").read(); d = {}; exec(s[s.index("LUZ_MOVIL"):s.index("def como_el_movil(")], d); paso = d["_paso_del_movil"]; sale = d["_sale"]
media = lambda L, e: sum(min(1.0, sale(x * 2 ** e)) for x in L) / len(L)


def test_un_rincon_oscuro_sale_claro_y_una_pared_blanca_no_se_quema():
    oscuro, blanco = [0.03 + 0.001 * k for k in range(100)], [0.8 + 0.002 * k for k in range(100)]; a, b = paso(oscuro, 0.0), paso(blanco, 0.0)
    assert a > 0.8 and b < -0.8 and 0.20 < media(oscuro, a) < 0.30 and 0.27 < media(blanco, b) < 0.36      # y aun así lo claro queda algo más claro que lo oscuro
    assert media(blanco, b) > media(oscuro, a)


def test_lo_que_ya_esta_bien_no_cambia():
    L = [0.28] * 50; assert abs(paso(L, 0.0)) < 0.02 and paso([], -1.3) == -1.3
