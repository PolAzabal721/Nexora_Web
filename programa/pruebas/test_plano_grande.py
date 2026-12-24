"""(24 dic) el suelo de un salón no cabe en una foto: hay que juntarlo con varias"""
import numpy as np
import geometria as g


class Cam:
    """cámara a 1,5 m que mira hacia abajo y ve un trozo de 2 × 2 m"""
    def __init__(s, x, y): s.C = np.array([x, y, 1.5]); s.w = s.h = 300; s._prof = None; s.d = {}
    def imagen(s): return np.full((300, 300, 3), 120, np.uint8)
    def profundidad(s): return None
    def proyectar(s, X): d = X - s.C; return 150 + d[:, 0] * 150, 150 - d[:, 1] * 150, -d[:, 2]
    def libre(s): pass


def test_un_suelo_de_treinta_metros_se_cubre_entre_varias_fotos():
    C = [Cam(x, y) for x in np.arange(1, 6, 1.0) for y in np.arange(1, 5, 1.0)] + [Cam(3, 3)] * 30      # y treinta fotos del mismo sitio
    im, cob = g.textura_nitida(C, np.zeros(3), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), 6.0, 5.0, normal=np.array([0, 0, 1.0]), px_m=30, max_cams=6); assert cob > 0.85


def test_lo_que_tapa_un_mueble_no_cuenta():
    C = [Cam(1, 1)]; caja = dict(cx=1.6, cy=1.0, sx=0.5, sy=1.0, yaw=0.0, z0=0.0, z1=0.9)
    _, a = g.textura_nitida(C, np.zeros(3), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), 2.0, 2.0, normal=np.array([0, 0, 1.0]), px_m=40); _, b = g.textura_nitida(C, np.zeros(3), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), 2.0, 2.0, normal=np.array([0, 0, 1.0]), px_m=40, tapan=[caja]); assert a > 0.8 and 0.5 * a < b < 0.85 * a
