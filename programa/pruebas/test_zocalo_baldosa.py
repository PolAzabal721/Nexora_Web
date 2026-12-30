import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import suelo_blanco as sb

S = dict(tipo="pieza", baldosa={}, color=[164, 153, 137]); S["baldosa"] = dict(an=.5); Z = [dict(color=[97, 81, 60], largo=.99, tinte=1.55)]


def test_de_la_misma_piedra(): assert sb.zocalo_de_baldosa(Z, S, [[164, 153, 137], [133, 113, 84]])


def test_otros_no():
    assert not sb.zocalo_de_baldosa([dict(color=[182, 175, 130], largo=.9, tinte=.32)], S, [[193, 184, 165]]); assert not sb.zocalo_de_baldosa(Z, dict(S, tipo="tarima"), [[133, 113, 84]]); assert not sb.zocalo_de_baldosa(Z, S, [[147, 151, 143]]); assert not sb.zocalo_de_baldosa([dict(color=[114, 78, 43], largo=.8, tinte=1.86)], S, [[173, 178, 177]])


def test_el_tono_lo_da_el_zocalo():
    c = sb.tono_por_su_zocalo(Z, [170, 161, 149], [246, 246, 246]); assert abs(c[0] / c[2] - 1.55) < .03 and abs(.3 * c[0] + .59 * c[1] + .11 * c[2] - 162) < 2; assert sb.tono_por_su_zocalo(Z, [170, 161, 149], [94, 91, 85]) == [170, 161, 149]
