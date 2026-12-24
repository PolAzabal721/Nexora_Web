import os, sys, math
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import habitacion as hb, etapa_detalle as ed, patas, pieles, plantas, geometria as g


# ---------------------------------------------------------------- la planta de la habitación
def _pared(a, b, H=2.5, paso=0.04, grueso=0.0, r=np.random.default_rng(0)):
    """puntos de una pared vertical de a a b (con la nube más o menos gorda)"""
    a, b = np.array(a, float), np.array(b, float); L = np.hypot(*(b - a)); e = (b - a) / L; n = np.array([e[1], -e[0]]); u, z = np.meshgrid(np.arange(0, L, paso), np.arange(0.05, H, paso)); u, z = u.ravel(), z.ravel(); d = r.normal(0, 0.006, len(u)) + r.uniform(-grueso, grueso, len(u))
    P = np.c_[a[0] + e[0] * u + n[0] * d, a[1] + e[1] * u + n[1] * d, z]; return P, np.tile([n[0], n[1], 0.0], (len(P), 1))


def _P(tramos, B, H=2.5, grueso=0.0):
    X, N = zip(*[_pared(a, b, H, grueso=grueso) for a, b in tramos]); X, N = np.concatenate(X), np.concatenate(N); lo = np.array([B["x0"] - .35, B["y0"] - .35]); hi = np.array([B["x1"] + .35, B["y1"] + .35]); forma = tuple(np.ceil((hi - lo) / hb.D).astype(int)); return X, N, lo, forma


def test_una_pared_gorda_es_una_sola_linea():
    B = dict(x0=0, x1=4, y0=0, y1=3); X, N, lo, f = _P([((0, 0), (4, 0)), ((0, 3), (4, 3)), ((0, 0), (0, 3)), ((4, 0), (4, 3))], B, grueso=0.10); V, P = hb.pared_vista(X, N, 1, lo, f, 2.5); L = [round(q[0], 1) for q in hb.lineas(V, P, 1, lo)]
    assert len(L) == 2 and abs(L[0]) < 0.11 and abs(L[1] - 3) < 0.11, L


def test_un_entrante_junto_a_la_chimenea_si_son_dos_lineas():
    B = dict(x0=0, x1=4, y0=0, y1=3); X, N, lo, f = _P([((0, 0), (4, 0)), ((0, 3), (2, 3)), ((2, 2.68), (4, 2.68))], B); V, P = hb.pared_vista(X, N, 1, lo, f, 2.5); L = [q[0] for q in hb.lineas(V, P, 1, lo)]
    assert len(L) == 3 and any(abs(y - 2.68) < 0.06 for y in L) and any(abs(y - 3) < 0.06 for y in L), L


def test_cada_pared_va_a_donde_estan_sus_puntos():
    W = [dict(a=[0.0, 3.0], b=[4.0, 3.0], L=4.0, o="n"), dict(a=[4.0, 3.0], b=[4.0, 0.0], L=3.0, o="e"), dict(a=[4.0, 0.0], b=[0.0, 0.0], L=4.0, o="s"), dict(a=[0.0, 0.0], b=[0.0, 3.0], L=3.0, o="o")]
    X = [_pared((0, 3.07), (4, 3.07))[0], _pared((4, 0), (4, 0.01))[0], _pared((0, 0), (4, 0))[0]]; hb._a_su_sitio(dict(Py=np.concatenate(X), Px=np.zeros((0, 3))), W)
    assert abs(W[0]["a"][1] - 3.07) < 0.012 and abs(W[1]["a"][1] - 3.07) < 0.012 and abs(W[3]["b"][1] - 3.07) < 0.012 and abs(W[2]["a"][1]) < 0.012 and abs(W[1]["L"] - 3.07) < 0.03, W


# ---------------------------------------------------------------- colores
def test_el_color_de_la_mesa_no_es_el_del_portatil():
    r = np.random.default_rng(0); im = np.zeros((90, 180, 3), np.uint8); im[:] = [200, 140, 80]; im = np.clip(im + r.normal(0, 14, im.shape) * np.array([1, .8, .6]), 0, 255).astype(np.uint8); im[12:70, 40:110] = [24, 24, 26]; im[20:60, 120:165] = [28, 27, 28]; v = np.ones(im.shape[:2], bool)
    c = ed.color_con_trastos(im, v, 160); assert c[0] > 170 and c[0] - c[2] > 80, c


def test_una_mesa_negra_sigue_siendo_negra():
    im = np.full((90, 180, 3), 26, np.uint8); im[30:55, 60:110] = [230, 228, 224]; c = ed.color_con_trastos(im, np.ones(im.shape[:2], bool), 160); assert max(c) < 40, c


class _Cam:
    """cámara de mentira que mira hacia abajo una superficie con un brillo que se mueve con ella"""
    def __init__(s, x, brillo): s.C = np.array([x, 0.0, 2.0]); s.x, s.b, s.gan, s._prof, s.d = x, brillo, 1.0, None, {}
    def libre(s): pass


def test_la_piel_sin_brillos(monkeypatch):
    cams = [_Cam(x, 150) for x in np.linspace(-1, 1, 12)]; P = np.c_[np.random.default_rng(0).uniform(-1, 1, (300, 2)), np.full(300, 0.5)]
    monkeypatch.setattr(g, "visibles", lambda c, X, *a: (np.ones(len(X), bool), X[:, 0], X[:, 1], np.ones(len(X)))); monkeypatch.setattr(_Cam, "imagen", lambda s: s, raising=False)
    monkeypatch.setattr(g, "muestrear", lambda c, u, v: np.array([[46, 36, 32]], np.float32) + (np.abs(u - c.x) < 0.45)[:, None] * c.b)
    c, k = pieles.sin_brillo(cams, P); assert np.abs(np.array(c) - [46, 36, 32]).max() <= 2, c


def test_las_patas_dudosas_no_se_tocan(monkeypatch):
    class T:
        def log(s, *a): pass
    o = dict(id=1, tipo="mesa", nombre="mesa 1", color=[200, 150, 100], color_patas=[120, 110, 90], estilo="escritorio", caja=dict(z1=0.74)); s = dict(id=2, tipo="silla", color=[90, 60, 40], color_patas=[80, 50, 30], caja=dict(z1=0.9))
    monkeypatch.setattr(patas, "mirar", lambda *a, **k: {1: dict(que=dict(blancas=.3, madera=.28, negras=.2, metal=.12, sin=.1), forma=dict(cuatro=1.0)), 2: dict(que=dict(blancas=.6, madera=.3, negras=0, metal=0, sin=.1))}); patas.poner(T(), [o, s], None, None)
    assert "patas_que" not in o and o["estilo"] == "escritorio" and "patas_que" not in s
    monkeypatch.setattr(patas, "mirar", lambda *a, **k: {1: dict(que=dict(blancas=.05, madera=.05, negras=.08, metal=.8, sin=.02), forma=dict(te=.88, cuatro=.05, paneles=.02))}); patas.poner(T(), [o], None, None)
    assert o["patas_que"] == "metal" and o["patas_forma"] == "te" and "estilo" not in o and o["color_patas"][0] > 170


def test_el_verde_de_las_hojas():
    from PIL import Image
    im = np.full((96, 96, 3), [214, 206, 192], np.uint8); im[20:60, 25:70] = [70, 118, 52]; im[62:90, 35:60] = [190, 100, 66]; c, f = plantas.color_hojas(Image.fromarray(im)); assert c is not None and np.abs(np.array(c) - [70, 118, 52]).max() < 6, c
