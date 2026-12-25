"""(25 dic) un dormitorio de noche con bombillas: colchas y mesas blancas que salían marrones, almohadas que eran toallas, espejos redondos, paredes amarillas junto a la lámpara"""
import math
import numpy as np
import pytest


def test_lo_blanco_no_acaba_azul_y_lo_azul_si():
    import luz
    q = np.array([0.79, 1.03, 1.61]); blanco = np.array([[[205, 190, 150]]], np.uint8); s = luz.corregir(blanco, q)[0, 0].astype(int); assert abs(s[2] - s[0]) < 30, s      # una sábana al lado de otra luz: neutra
    azul = np.array([[[70, 95, 140]]], np.uint8); s = luz.corregir(azul, q)[0, 0].astype(int); assert s[2] - s[0] > 90, s
    naranja = np.array([[[200, 130, 70]]], np.uint8); s = luz.corregir(naranja, q)[0, 0].astype(int); assert s[0] > s[2]


def test_el_color_de_cada_punto_sale_de_las_fotos_corregidas(monkeypatch):
    import luz, geometria as g
    class C:
        def __init__(s, k): s.k = k; s.gan = np.ones(3, np.float32)
        def imagen(s): return np.full((20, 20, 3), (200, 198, 195), np.uint8)
        def libre(s): pass
    monkeypatch.setattr(g, "igualar_fotos", lambda cams, X, n=0: None); monkeypatch.setattr(g, "visibles", lambda c, X, margen=0.03, tol=0.06: (np.arange(len(X)) < 700, np.full(len(X), 5.0), np.full(len(X), 5.0), None))
    X = np.random.default_rng(0).random((1000, 3)); v = np.full((1000, 3), (180, 140, 90), np.uint8); n, h = luz.recolorear([C(i) for i in range(6)], X, v); assert h[:700].all() and not h[700:].any(); assert abs(int(n[0, 0]) - int(n[0, 2])) < 12 and (n[900] == v[900]).all()


def test_la_pared_de_la_lampara_es_la_misma_pintura():
    import etapa_detalle as ed
    q = [0.79, 1.03, 1.61]; assert ed.solo_la_bombilla([148, 120, 78], [160, 132, 42], q) and ed.solo_la_bombilla([148, 120, 78], [105, 94, 92], q); assert not ed.solo_la_bombilla([150, 140, 120], [90, 130, 90], q) and not ed.solo_la_bombilla([150, 140, 120], [90, 120, 170], q)
    W = [dict(nombre=f"p{i}", _crudo=c, color_liso=c) for i, c in enumerate(([148, 120, 78], [160, 132, 42], [154, 135, 106]))]; assert ed.repartir_pinturas([dict(w) for w in W], lambda w: 2.0, q) == 1


def test_la_mesa_blanca_se_dibuja_blanca_y_la_de_madera_no():
    import mesas
    class T:
        def log(s, m): pass
    o = dict(nombre="mesa", color=[141, 132, 117], color_tablero=[126, 117, 85], color_patas=[144, 139, 132], tablero_que="blanco", chapa="x", texturas=dict(arriba="a")); m = dict(nombre="mesa", color=[170, 120, 70], color_tablero=[170, 120, 70])
    assert mesas.rematar(T(), [o, m]) == 1 and min(o["color_tablero"]) > 190 and max(o["color_patas"]) - min(o["color_patas"]) < 22 and "chapa" not in o and m["color_tablero"] == [170, 120, 70] and not m.get("sin_tono")


def test_el_aro_de_un_espejo_redondo():
    import cuadros
    px, m, R, an = 500, 0.07, 0.30, 0.05; n = int(2 * (R + m) * px); yy, xx = np.mgrid[0:n, 0:n]; d = np.hypot(xx - n / 2, yy - n / 2) / px; im = np.full((n, n, 3), (210, 205, 190), np.uint8); im[d < R] = (160, 100, 50); im[d < R - an] = (120, 125, 130); im[: n // 5][d[: n // 5] < R - an] = (240, 240, 235)
    a = cuadros.aro(im, px, m); assert a and abs(a["ancho"] - an) < 0.013 and abs(a["r"] - R) < 0.013 and np.abs(np.array(a["color"]) - (160, 100, 50)).max() < 12, a
    assert cuadros.aro(np.full((n, n, 3), 200, np.uint8), px, m) is None


def test_unas_toallas_no_son_almohadas(monkeypatch):
    import camas
    from PIL import Image
    class Cam:
        R = np.array([[1.0, 0, 0], [0, -1, 0], [0, 0, -1]]); C = np.array([0.0, 0, 3.0]); t = np.array([0.0, 0, 3.0]); cx = cy = 300.0; fx = fy = 400.0; w = h = 600; nombre = "a.png"; dir_fotos = ""; _prof = None
        def proyectar(s, X): Y = X @ s.R.T + s.t; return 400 * Y[:, 0] / Y[:, 2] + 300, 400 * Y[:, 1] / Y[:, 2] + 300, Y[:, 2]
        def profundidad(s): return None
        def libre(s): pass
    monkeypatch.setattr(camas, "mejores_vistas", lambda *a, **k: [0]); monkeypatch.setattr(camas.ve, "giro", lambda c: 0); monkeypatch.setattr(camas.Image, "open", lambda f: Image.new("RGB", (600, 600), (200, 200, 200)))
    o = dict(caja=dict(cx=0, cy=0, sx=2.0, sy=1.4, yaw=0, z0=0, z1=0.6), frente="x1", cama=dict(alto_colchon=0.5))
    def det(f, tx): return [("pillow", 0.6, 0.02, 0.27, 0.3, 0.7), ("pillow", 0.7, 0.72, 0.97, 0.3, 0.7)]
    quien = iter([dict(almohada=.8, cojin=.05, toalla=.05, ropa=.05, cama=.03, otro=.02), dict(almohada=.1, cojin=.05, toalla=.75, ropa=.05, cama=.03, otro=.02)]); r = camas.almohadas(o, [Cam()], det, 0.5, None, lambda F, Q: next(quien) if "toalla" in Q else dict(blanca=.9, color=.05, dibujo=.05)); assert r and r[0]["blanca"]; assert r is not None and len(r) == 1 and len(camas.almohadas.fuera) == 1 and camas.almohadas.fuera[0]["que"] in ("toalla", "almohada")


def test_una_ventana_alta_de_noche_no_desaparece():
    import etapa_detalle as ed
    r = lambda u0, u1, z0, z1, v: dict(u0=u0, u1=u1, z0=z0, z1=z1, voto=v, lleno=1.0); h = dict(ventana=[r(.01, .61, .15, 1.98, .30)], puerta=[r(.84, 1.45, .15, 2.04, .31), r(0, .64, .11, 2.03, .30)], cuadro=[], espejo=[])
    ven, pue, cua = ed.elegir_huecos({k: [dict(q) for q in v] for k, v in h.items()}, 1.46, 2.37, []); assert not ven and not pue      # la duda de siempre: ninguna
    v, p = ed.aclarar_huecos(h, ven, pue, cua, 1.46, 2.37, lambda q: dict(ventana=.7, puerta=.2, espejo=.05, cuadro=0, otro=.05)); assert len(v) == 2 and not p and all(q["u1"] - q["u0"] > .5 for q in v)
    v, p = ed.aclarar_huecos(h, ven, pue, cua, 1.46, 2.37, lambda q: dict(ventana=.2, puerta=.7, espejo=.05, cuadro=0, otro=.05)); assert not v and not p
    v, p = ed.aclarar_huecos(dict(ventana=[], puerta=[]), [r(.05, .8, 0.0, 2.2, .31)], [], [], 1.2, 2.4, lambda q: dict(ventana=.1, puerta=.71, espejo=.1, cuadro=0, otro=.05)); assert not v and len(p) == 1 and p[0]["z1"] < 2.16


def test_madera_creible_y_pantalla_crema():
    import luz
    from colores_vistos import lab
    c = luz.madera_creible([167, 97, 2]); L = lab(np.array(c, float)); assert math.hypot(L[1], L[2]) < 42 and c[2] > 35 and c[0] > c[1] > c[2]; assert luz.madera_creible([190, 150, 110]) == [190, 150, 110]
    class T:
        def log(s, m): pass
    O = [dict(tipo="armario", color=[167, 97, 2], paneles=[dict(color=[174, 99, 6])]), dict(tipo="sofa", color=[200, 60, 5]), dict(tipo="cama", cama=dict(color_base=[133, 71, 4], color_colcha=[200, 90, 5]))]; assert luz.maderas(T(), O) == 3 and O[1]["color"] == [200, 60, 5] and O[2]["cama"]["color_colcha"] == [200, 90, 5]


def test_madera_creible_y_pantalla_crema():
    import luz
    from colores_vistos import lab
    c = luz.madera_creible([167, 97, 2]); L = lab(np.array(c, float)); assert math.hypot(L[1], L[2]) < 42 and c[2] > 35 and c[0] > c[1] > c[2]; assert luz.madera_creible([190, 150, 110]) == [190, 150, 110]
    class T:
        def log(s, m): pass
    O = [dict(tipo="armario", color=[167, 97, 2], paneles=[dict(color=[174, 99, 6])]), dict(tipo="sofa", color=[200, 60, 5]), dict(tipo="cama", cama=dict(color_base=[133, 71, 4], color_colcha=[200, 90, 5]))]; assert luz.maderas(T(), O) == 3 and O[1]["color"] == [200, 60, 5] and O[2]["cama"]["color_colcha"] == [200, 90, 5]
