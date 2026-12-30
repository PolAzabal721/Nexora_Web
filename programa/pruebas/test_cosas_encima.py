"""(30 dic) lo que se apoya encima de un armario no es armario"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _crece(monkeypatch, nota):
    import frentes as f, geometria as g
    im = np.full((700, 300, 3), 120, np.uint8)
    def tex(*a, **k): g.ULTIMA_MASCARA = np.ones(im.shape[:2], bool); return im, 1.0
    monkeypatch.setattr(g, "textura_nitida", tex); monkeypatch.setattr(f, "cosas_encima", lambda i, notas=None: nota)
    class T: log = staticmethod(lambda *a: None)
    o = dict(tipo="armario", nombre="a", caja=dict(cx=0.0, cy=0.0, sx=1.0, sy=.5, yaw=0.0, z0=0.0, z1=1.6)); f.crecer(T(), o, None, "y0", 2.6, [o], lambda i: [("open shelf", .5, 0.0, 1.0, 1.6 / 2.45, 2.2 / 2.45)]); return o["caja"]["z1"]


def test_las_mochilas_no_alargan_el_armario(monkeypatch):
    assert _crece(monkeypatch, 0.98) == 1.6 and _crece(monkeypatch, 0.37) > 2.1


def test_un_trozo_minimo_no_se_mira():
    import frentes as f
    assert f.cosas_encima(np.zeros((5, 200, 3), np.uint8)) == 0.0 and f.cosas_encima(np.zeros((50, 200, 3), np.uint8), lambda F: dict(encima=.8)) == .8


def test_una_puerta_azul_lisa_no_es_un_espejo():
    import frentes as f
    r = np.random.default_rng(0); I = np.clip(np.full((600, 400, 3), (48, 52, 110), float) + r.normal(0, 6, (600, 400, 3)), 0, 255); I[:, 195:201] = (200, 170, 110); I = I.astype(np.uint8); E = [(0.0, 1.0, 0.0, 1.0)]; assert f.liso_de_color(I, E)
    J = I.copy(); J[:200] = (190, 185, 170); J[200:380, :200] = (120, 90, 60); J[380:] = (150, 130, 110); assert not f.liso_de_color(J, E) and not f.liso_de_color(np.full((600, 400, 3), 205, np.uint8), E)
