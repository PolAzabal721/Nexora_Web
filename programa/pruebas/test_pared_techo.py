import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pared_blanco as pb


class T: log = staticmethod(lambda *a: None)


def _e(c, L=(4.2, 3.5, 3.2, 3.8)): return dict(paredes=[dict(nombre=f"p{i}", a=[0, i], b=[l, i], color_liso=list(c)) for i, l in enumerate(L)])


def test_la_amarilla():
    e = _e([173, 164, 135]); C = dict(p0=[135, 113, 71], p1=[175, 147, 85], p2=[208, 179, 140], p3=[222, 186, 133]); S = pb.por_el_techo(T, e, C, [192, 172, 150], {}); z = S[0][1]; assert 185 < sum(z) / 3 < 210 and z[0] / z[2] > 1.33 and all(w["color_liso"] == z for w in e["paredes"])


def test_no_toca_lo_oscuro_ni_lo_ya_comparado():
    C = {f"p{i}": [113, 117, 80] for i in range(4)}; assert pb.por_el_techo(T, _e([99, 123, 101]), C, [178, 155, 127], {}) == []; C = {f"p{i}": [190, 170, 150] for i in range(4)}; assert pb.por_el_techo(T, _e([150, 148, 146]), C, [192, 172, 150], {"p0": [120, 120, 120]}) == []
