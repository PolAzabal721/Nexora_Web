"""Cajas por votación: un mueble tapado por delante tiene caja aunque el punto de la nube de su centro sea el de otra cosa."""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import revisor as rv, votar as vo
from test_revisor import V, vistos
B = dict(x0=-2, x1=2, y0=-2, y1=2)


def test_la_silla_detras_de_la_pantalla():
    b = (.4, -.3, .52, .5, 0.0, 0.0, .86); D = [(f, l, s, r, np.array([5.0, 5.0, 1.0])) for f, l, s, r, _ in vistos(b, 13)]      # el punto de la nube, lejos: es el de lo que hay delante
    assert rv.cajas(V, D, B, "chair") == []
    E = vo.votar(V, D, B, "chair"); assert len(E) == 1 and math.hypot(E[0]["b"][0] - .4, E[0]["b"][1] + .3) < .08 and E[0]["n"] >= 10


def test_dos_sillas_y_una_tele():
    A = [(-.5, 0, .5, .5, 0.0, 0.0, .85), (.5, .2, .5, .5, 0.0, 0.0, .85)]; E = vo.votar(V, sum([vistos(b, 13) for b in A], []), B, "chair"); assert sorted(round(e["b"][0], 1) for e in E[:2]) == [-.5, .5]
    t = (0.0, .6, 1.0, .08, 0.0, .8, 1.4); E = vo.votar(V, vistos(t, 15), B, "tv"); assert E and math.hypot(E[0]["b"][0], E[0]["b"][1] - .6) < .15 and abs(E[0]["b"][6] - 1.4) < .12


def test_los_recuadros_de_golpe_son_los_mismos():
    H = np.array([[.3, -.2, 1.2, .6, 0, 0, .8], [-.5, .4, .4, .4, 0, 1.0, 1.6]]); R, fr, ok = vo.recuadros_todos(V, H)
    for i, h in enumerate(H): r, f, o = rv.recuadros(V, tuple(h)); assert np.abs(r - R[:, i]).max() < .05 and np.abs(f - fr[:, i]).max() < 1e-3 and (o == ok[:, i]).all()


def test_relacion_y_modelo_guardado():
    K = [dict(tipo="armario", cx=0, cy=0, sx=2.0, sy=.6, yaw=0, z0=0, z1=.9, de="P"), dict(tipo="armario", cx=-.5, cy=0, sx=.8, sy=.5, yaw=0, z0=0, z1=.9, de="V")]; G = np.array([[.9, .8, .7], [0, .5, 0]]); O = np.array([[0, 1.0], [1.0, 0]])
    E = rv.relacion(K, ["cabinet", "cabinet"], G, O); n = rv.RELACION; assert E.shape == (2, len(n)) and E[1, n.index("dentro_de")] == 1 and E[0, n.index("tiene_dentro")] == 1 and E[1, 0] == 1 and E[1, n.index("propio")] == 0 and E[1, n.index("pisadas_mejores")] == 1
    m = rv.modelo(); r = dict(F=np.random.default_rng(0).random((4, len(rv.NOMBRES) + len(n))), S=np.random.default_rng(1).random((4, len(rv.MIRADA)))); p = rv.nota_de(m, r); assert p.shape == (4,) and (p >= 0).all() and rv.nota_de(m, dict(r, S=None)).shape == (4,)


def test_desgirar_deshace_el_giro():
    import verificador as ve
    b = (100, 50, 300, 210)
    for k in range(4): W, H = (640, 480) if k % 2 == 0 else (480, 640); q = ve.girar_caja(b, 640, 480, k); assert np.allclose(rv.desgirar(q, W, H, k), b)
