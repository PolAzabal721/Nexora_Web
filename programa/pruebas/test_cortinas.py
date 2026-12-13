import math
from etapa_escena import unir_cortinas


def obj(tipo, cx, cy, sx, sy, yaw):
    return {"tipo": tipo, "caja": {"cx": cx, "cy": cy, "sx": sx, "sy": sy, "yaw": yaw}}


def test_quita_las_cortinas_repetidas_y_deja_las_de_otras_paredes():
    a = obj("cortina", 1.88, 0.22, 8.09, 0.06, math.pi / 2)
    b = obj("cortina", 1.96, 0.36, 8.4, 0.06, math.pi / 2)   # la misma tela
    trozo = obj("cortina", 1.9, 2.0, 0.88, 0.31, math.pi / 2)  # un trozo dentro de ella
    otra = obj("cortina", 1.03, -6.34, 0.58, 0.19, 0.0)       # otra pared
    mesa = obj("mesa", 1.9, 0.3, 2.0, 1.0, 0.0)
    objs = [a, b, trozo, otra, mesa]
    assert unir_cortinas(objs) == 2
    assert objs == [b, otra, mesa]
