import math, types

import numpy as np
from PIL import Image
from etapa_escena import ampliar_cortina, unir_cortinas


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


def pared_clara(tmp_path, desde, hasta, largo=9.0, H=2.5, px=220):
    """Pared de 9 m con una zona clara (la «tela») entre `desde` y `hasta` metros."""
    img = np.full((int(H * px), int(largo * px)), 100, np.uint8)
    img[:, int(desde * px):int(hasta * px)] = 220
    Image.fromarray(img).convert("RGB").save(tmp_path / "pared.png")
    t = types.SimpleNamespace(ruta=lambda *a: str(tmp_path / a[-1]), mensaje=lambda m: None)
    return t, [{"a": [0.0, 0.0], "b": [largo, 0.0], "textura": "pared.png"}]


def test_la_cortina_no_se_estira_a_toda_la_pared(tmp_path):
    t, paredes = pared_clara(tmp_path, 0.5, 8.9)
    o = dict(obj("cortina", 2.0, -0.1, 0.9, 0.3, 0.0), id=1)
    ampliar_cortina(t, o, paredes, 2.5)
    assert o["caja"]["sx"] == 0.9


def test_la_cortina_si_se_amplia_a_su_tela(tmp_path):
    t, paredes = pared_clara(tmp_path, 1.0, 4.0)
    o = dict(obj("cortina", 2.0, -0.1, 0.9, 0.3, 0.0), id=1)
    ampliar_cortina(t, o, paredes, 2.5)
    assert 2.8 < o["caja"]["sx"] < 3.4
