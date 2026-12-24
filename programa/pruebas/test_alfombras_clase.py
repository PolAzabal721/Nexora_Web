"""(24 dic) De qué es una alfombra y si es redonda."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import alfombras as al


class T:
    def log(s, x): s.x = x


def _o(sx, sy, c, **k): return dict(id=1, tipo="alfombra", nombre="alfombra", color=c, caja=dict(cx=0, cy=0, sx=sx, sy=sy, yaw=0, z0=0, z1=.012), texturas={"arriba": "x.jpg"}, **k)


def test_clase():
    o = _o(1.45, 2.4, [150, 24, 40], irregular=True); assert al._con(T(), o, dict(lisa=.52, peluda=.44, dibujo=.02)) == "peluda" and "arriba" not in o["texturas"]      # de un solo color y desigual de cerca: pelo largo
    o = _o(1.75, 1.25, [183, 168, 155], irregular=False); assert al._con(T(), o, dict(lisa=.59, peluda=.17, dibujo=.13)) == "lisa"
    o = _o(.43, .89, [44, 42, 35]); assert al._con(T(), o, dict(lisa=.31, peluda=.27, oveja=.26)) == "lisa"      # un felpudo oscuro no es una piel de oveja
    o = _o(1.4, 2.0, [150, 90, 80]); assert al._con(T(), o, dict(persa=.8, dibujo=.1, lisa=.1)) == "persa" and "arriba" in o["texturas"]
    o = _o(.7, 1.1, [230, 222, 205]); assert al._con(T(), o, dict(oveja=.7, peluda=.2, lisa=.1)) == "oveja"


def test_redonda():
    y, x = np.mgrid[0:40, 0:40]; r = np.hypot((x + .5) / 20 - 1, (y + .5) / 20 - 1); d = np.where(r < 1, 1.0, -1.0); v = np.ones((40, 40), bool)
    assert al.es_redonda(d, v) and not al.es_redonda(np.ones((40, 40)), v)
    v2 = v.copy(); v2[:, :22] = False; assert al.es_redonda(d, v2)                     # tapada a medias por el sofá: con dos esquinas basta
    assert not al.es_redonda(np.where(x + y < 6, -1.0, 1.0), v)                       # una esquina doblada no la hace redonda
