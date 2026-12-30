import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sillas


class T:
    def log(self, *a): pass


def _s(cx, z1, **k): return dict(tipo="silla", nombre="s", caja=dict(cx=cx, cy=0.0, sx=.3, sy=.3, z0=0.0, z1=z1, yaw=0.0), **k)


def test_otro_taburete_igual():
    h = _s(0.0, .44, estilo="taburete", _baja=True, asiento="madera"); a, b, c = _s(1.0, .45), _s(1.0, .85), _s(4.0, .45); assert sillas.como_su_hermano(T(), [h, a, b, c]) == 1 and a["estilo"] == "taburete" and a["asiento"] == "madera" and "estilo" not in b and "estilo" not in c
