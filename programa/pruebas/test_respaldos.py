"""(30 dic) ocho sillas de piel negra metidas debajo de una mesa de roble salían beige (47204522)"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _foto(c=(30, 26, 20)):
    I = np.full((400, 300, 3), (190, 140, 80), np.uint8); I[60:180, 90:210] = c; return Image.fromarray(I)


D = lambda f, t: [("chair back", .6, 90 / 300, 210 / 300, 1 - 180 / 400, 1 - 60 / 400)]


class T: log = staticmethod(lambda *a: None)


def test_manda_el_respaldo_y_no_la_mesa():
    import respaldos as r
    O = [dict(tipo="silla", estilo="alta", color=[140, 111, 84]) for _ in range(4)]; assert r.poner(T(), O, None, None, D, lambda o: [_foto(), _foto((44, 40, 36))]) == 4 and max(O[0]["color"]) < 50
    O = [dict(tipo="silla", estilo="concha", color=[140, 111, 84]) for _ in range(4)]; assert r.poner(T(), O, None, None, D, lambda o: [_foto()]) == 0


def test_con_barrotes_o_sin_acuerdo_no_se_toca():
    import respaldos as r
    a = np.asarray(_foto()).copy(); a[60:180, 90:210][:, np.arange(120) % 12 < 6] = 230; assert r.muestras(Image.fromarray(a), D) == []
    C = iter([(200, 30, 30), (30, 200, 30), (30, 30, 200), (240, 240, 240), (20, 20, 20), (200, 200, 30)] * 2); O = [dict(tipo="silla", estilo="alta", color=[140, 111, 84]) for _ in range(3)]; assert r.poner(T(), O, None, None, D, lambda o: [_foto(next(C)), _foto(next(C))]) == 0


def test_el_travertino_no_se_vuelve_gris():
    import suelo_blanco as s
    c = s.sin_enfriar([170, 161, 149], [221, 235, 236], 7); assert c[0] > c[1] > c[2] and sum(c) > 600
    assert s.sin_enfriar([170, 161, 149], [221, 235, 236], 25) == [221, 235, 236] and s.sin_enfriar([196, 158, 126], [181, 149, 121], 7) == [181, 149, 121]
