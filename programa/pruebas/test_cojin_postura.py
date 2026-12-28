"""(26 dic) Un cojín puesto de pico mide lo que mide, no lo que su recuadro, y sale ladeado; el que está delante, delante; y al hincharlo no le salen orejas."""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cojines


def puntas(an, al, gi, cx=0.4, cz=0.7):
    """las cuatro puntas en el plano del sofá (u, z), como las da esquinas(): las dos de arriba, izquierda y derecha, y las dos de abajo, derecha e izquierda"""
    t = math.radians(gi); P = np.array([[-an / 2, al / 2], [an / 2, al / 2], [an / 2, -al / 2], [-an / 2, -al / 2]]) @ np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]]); s = P[np.argsort(-P[:, 1])]; ar, ab = s[:2][np.argsort(s[:2, 0])], s[2:][np.argsort(s[2:, 0])]; return np.array([ar[0], ar[1], ab[1], ab[0]]) + [cx, cz]


def test_de_pico_mide_lo_suyo():
    H = np.array([[0.004, 0, 0.1], [0, -0.004, 1.2], [0, 0, 1.0]]); I = np.linalg.inv(H)      # la foto, con la z hacia arriba y la v hacia abajo
    for an, al, gi in ((0.45, 0.45, 0), (0.45, 0.45, 35), (0.45, 0.45, -28), (0.55, 0.34, 12), (0.55, 0.34, -8)):
        P = puntas(an, al, gi); Q = np.c_[P, np.ones(4)] @ I.T; Q = Q[:, :2] / Q[:, 2:]; r = cojines.postura(Q, H); assert r and abs(r[0] - an) < 0.01 and abs(r[1] - al) < 0.01 and abs(r[2] - gi) < 1.0, (an, al, gi, r)
    assert cojines.postura(np.array([[0, 0], [400, 0], [400, 20], [0, 20.0]]), H) is None                                                # una tira no es un cojín


def test_visto_desde_el_otro_lado():
    H = np.array([[-0.004, 0, 1.0], [0, -0.004, 1.2], [0, 0, 1.0]]); I = np.linalg.inv(H); P = puntas(0.45, 0.45, 20); Q = np.c_[P, np.ones(4)] @ I.T; Q = Q[:, :2]; s = Q[np.argsort(Q[:, 1])]; ar, ab = s[:2][np.argsort(s[:2, 0])], s[2:][np.argsort(s[2:, 0])]; r = cojines.postura(np.array([ar[0], ar[1], ab[1], ab[0]]), H); assert abs(r[2] - 20) < 1 and abs(r[0] - 0.45) < 0.01      # el sofá, con el respaldo al otro lado: el eje va al revés que la foto


def test_el_de_delante_delante():
    L = [dict(u=-0.6, w=0.45), dict(u=-0.4, w=0.40), dict(u=0.5, w=0.45), dict(u=-0.2, w=0.40)]; cojines.capas(L, [-0.20, -0.05, -0.20, 0.08]); assert [q["capa"] for q in L] == [0, 1, 0, 2]


if __name__ == "__main__": [f() for n, f in list(globals().items()) if n.startswith("test_")]; print("bien")
