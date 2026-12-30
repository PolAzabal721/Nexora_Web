"""(29 dic) roble en el salón y gris en la cocina son dos suelos"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_gris_y_madera():
    import etapa_detalle as e
    assert e.dos_de_verdad([132, 135, 125], [210, 160, 111], 0.94, 765)
    for a, b in (([173, 133, 91], [160, 125, 85]), ([217, 216, 171], [198, 141, 105]), ([74, 52, 42], [143, 196, 234]), ([157, 149, 151], [221, 211, 177])): assert not e.dos_de_verdad(a, b, 0.95, 700)


def _planta():
    """cocina gris a la izquierda y arriba, madera en lo demás, y una mancha de reflejo azulado en mitad de la madera"""
    import numpy as np
    r = np.random.default_rng(0); X = np.c_[r.uniform(0, 5, 60000), r.uniform(0, 6, 60000), r.normal(0, .005, 60000)]; X = X[~((X[:, 0] < 2) & (X[:, 1] < 2.6))]; N = np.tile([0, 0, 1.0], (len(X), 1)); C = np.tile([175.0, 110, 60], (len(X), 1)); C[(X[:, 0] < 2)] = [150, 148, 143]; C[(X[:, 0] > 3) & (X[:, 0] < 4) & (X[:, 1] > 3)] = [150, 165, 200]; return X, N, C


def test_la_linea_la_dice_la_nube():
    import suelos as su
    X, N, C = _planta(); pu, z, ac = su.linea_gris_y_madera(X, N, C, dict(x0=0.0, x1=5.0, y0=0.0, y1=6.0)); assert z[0] is None and abs(z[1] - 2.0) < .25 and ac > .95 and pu((None, None, None, 1.5)) < .8
    C[:] = [175, 110, 60]; assert su.linea_gris_y_madera(X, N, C, dict(x0=0.0, x1=5.0, y0=0.0, y1=6.0))[1] is None


def test_el_segundo_suelo_llega_a_la_escena(monkeypatch, tmp_path):
    """(30 dic) decía «son dos suelos» en el diario y salía sin guardarlo"""
    import numpy as np, etapa_detalle as e, suelos as su, materiales as ma
    X, N, C = _planta(); np.savez(tmp_path / "nube.npz", xyz=X, n=N, rgb=C.astype(np.uint8)); B = dict(x0=0.0, x1=5.0, y0=0.0, y1=6.0); h, w = 600, 500; im = np.full((h, w, 3), (175, 110, 60), np.uint8); im[:, :200] = (150, 148, 143)

    class T:
        def ruta(self, *a): return str(tmp_path.joinpath(*a))
        def log(self, *a): pass

    def tex(*a, **k): e.g.ULTIMA_MASCARA = np.ones((h, w), bool); return im, 1.0
    monkeypatch.setattr(e.g, "textura_nitida", tex); monkeypatch.setattr(ma, "suelo_libre", lambda X, B, v, px: v.copy()); monkeypatch.setattr(ma, "al_sol", lambda *a: None)
    monkeypatch.setattr(su, "partir", lambda *a: dict(rect=(None, None, None, 1.5), acierto=.96, trozos=700, distancia=44, salto=52))

    def verdad(t, esc, cams, zona=None, S=None, suf=""):
        S = esc["suelo"] if S is None else S; S["tipo"] = "tarima"; (a, b, c, d), den = zona; S["color"] = ([212, 160, 112] if den else [153, 152, 153]) if b is None else [153, 152, 153] if den else [212, 160, 112]
    monkeypatch.setattr(e, "suelo_de_verdad", verdad); esc = dict(medidas=dict(caja=B), objetos=[], suelo=dict(tipo="tarima", color=[180, 170, 160])); e.suelos_por_zonas(T(), esc, None)
    z = esc["suelo"]["zonas"]; assert len(z) == 1 and abs(z[0]["rect"][1] - 2.0) < .25 and z[0]["color"] == [153, 152, 153] and esc["suelo"]["color"] == [212, 160, 112]
