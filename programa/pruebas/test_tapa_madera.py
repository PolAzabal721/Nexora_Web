import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cocina

T = dict(negra=.05, gris=.08, blanca=.1, beige=.14, madera=.41, color=.22)


def test_laminado_con_veta(): assert cocina.tapa_de_madera(dict(madera=.31, liso=.67, piedra=.01), T, [137, 111, 96])


def test_lisas_no(): assert not cocina.tapa_de_madera(dict(madera=.10, liso=.65, piedra=.25), T, [137, 111, 96]) and not cocina.tapa_de_madera(dict(madera=.31, liso=.67, piedra=.01), T, [140, 139, 136])
