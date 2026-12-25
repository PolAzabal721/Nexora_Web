"""(25 dic) Estores y persianas: qué recuadros pueden ser uno, hasta dónde baja la tela, su color de verdad y cada cuánto va una lama"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import estores

V = dict(u0=1.0, u1=2.2, z0=0.9, z1=2.1)                                      # una ventana de 1,20 × 1,20


def _d(et, s, u0, u1, z0, z1, an=1.5, al=1.75):
    """un recuadro en metros de la pared, como lo daría el detector sobre la ventana enderezada (de 0,85 a 2,35 y de 0,90 a 2,65)"""
    return (et, s, (u0 - 0.85) / an, (u1 - 0.85) / an, (z0 - 0.9) / al, (z1 - 0.9) / al)


def _c(D): return estores.candidatos(D, 1.5, 1.75, V, 0.85, 0.9, 2.65)


def test_uno_que_cuelga_de_lo_alto():
    r = _c([_d("window blind", .5, 1.0, 2.2, 1.6, 2.12), _d("roller blind", .4, 1.02, 2.2, 1.61, 2.12), _d("curtain", .55, 1.0, 2.2, 1.6, 2.12)]); assert len(r) == 1 and abs(r[0]["z0"] - 1.6) < 0.02 and r[0]["veces"] == 3


def test_lo_que_se_ve_por_el_cristal_no_es_un_estor():
    assert not _c([_d("venetian blinds", .5, 1.1, 1.7, 1.0, 1.4)])              # la valla del jardín, a media ventana
    assert not _c([_d("roman shade", .5, 0.9, 2.3, 2.35, 2.5)])                 # una tira de pared por encima
    assert not _c([_d("window blind", .5, 1.0, 1.15, 1.2, 2.1)])                # demasiado estrecho


def test_una_cortina_no_es_un_estor():
    assert not _c([_d("curtain", .74, 1.0, 1.4, 0.95, 2.1), _d("roller blind", .43, 1.0, 1.4, 0.96, 2.1)])
    assert _c([_d("curtain", .56, 1.0, 1.6, 1.5, 2.1), _d("roman shade", .49, 1.0, 1.6, 1.5, 2.1)])      # uno recogido, ancho: aunque también lo llame cortina


def _ventana(tela=(120, 90, 60), pared=(150, 145, 138), baja=1.6, px=300):
    """la pared, la calle por el cristal y un estor de 2,12 a «baja»"""
    h, w = int(1.75 * px), int(1.5 * px); im = np.zeros((h, w, 3), np.uint8) + np.array(pared, np.uint8); r = np.random.default_rng(0); f = lambda z: int((2.65 - z) * px); c = lambda u: int((u - 0.85) * px)
    im[f(2.1):f(0.9), c(1.0):c(2.2)] = r.integers(120, 255, (f(0.9) - f(2.1), c(2.2) - c(1.0), 3)); im[f(2.12):f(baja), c(1.0):c(2.2)] = tela; return im


def test_hasta_donde_baja():
    im = _ventana(); q = dict(u0=1.0, u1=2.2, z0=1.0, z1=2.12); assert abs(estores.hasta_donde(im, q, 0.85, 2.65, 300) - 1.6) < 0.05      # el recuadro cogía también el cristal
    q = dict(u0=1.0, u1=2.2, z0=1.6, z1=2.12); assert abs(estores.hasta_donde(im, q, 0.85, 2.65, 300) - 1.6) < 0.03


def test_los_pliegues_de_abajo_son_tela():
    im = _ventana(); f = lambda z: int((2.65 - z) * 300)
    for z in (1.72, 1.69, 1.66): im[f(z):f(z) + 4, 45:405] = (60, 45, 30)
    assert abs(estores.hasta_donde(im, dict(u0=1.0, u1=2.2, z0=1.6, z1=2.12), 0.85, 2.65, 300) - 1.6) < 0.03


def test_color_con_la_luz_de_la_habitacion():
    q = dict(u0=1.0, u1=2.2, z0=1.6, z1=2.12); im = _ventana(); c = estores.color(im, q, 0.85, 2.65, 300, V, (150, 145, 138)); assert np.abs(np.array(c) - (120, 90, 60)).max() < 4
    c = estores.color((im * 0.7).astype(np.uint8), q, 0.85, 2.65, 300, V, (150, 145, 138)); assert np.abs(np.array(c) - (120, 90, 60)).max() < 6      # la pared de al lado, a contraluz, sale oscura: la tela también


def test_persiana_blanca_a_contraluz_es_blanca():
    im = _ventana(tela=(128, 130, 132)); assert min(estores.color(im, dict(u0=1.0, u1=2.2, z0=1.6, z1=2.12), 0.85, 2.65, 300, V, None, "veneciana")) > 225
    im = _ventana(tela=(120, 78, 44)); c = estores.color(im, dict(u0=1.0, u1=2.2, z0=1.6, z1=2.12), 0.85, 2.65, 300, V, None, "veneciana"); assert c[0] > c[2] + 40      # la de madera sigue siendo de madera


def test_cada_cuanto_va_una_lama():
    z = np.arange(360) / 300
    for p in (0.025, 0.05): im = np.repeat(np.repeat((128 + 60 * (np.sin(2 * np.pi * z / p) > 0.2)).astype(np.uint8)[:, None, None], 200, 1), 3, 2); r = estores.paso_de_lamas(im, 300); assert r and abs(r[0] - p) < 0.003
    assert estores.paso_de_lamas(np.random.default_rng(1).integers(0, 255, (360, 200, 3)).astype(np.uint8), 300) is None or estores.paso_de_lamas(np.random.default_rng(1).integers(0, 255, (360, 200, 3)).astype(np.uint8), 300)[1] < 6


def test_la_cortina_inventada_se_quita():
    """el estor que el detector llamó cortina: ya no salen dos cortinas hasta el suelo"""
    import etapa_detalle as ed
    class T:
        def log(self, m): pass
    v = dict(u0=1.0, u1=2.2, z0=0.0, z1=2.0); esc = dict(medidas=dict(alto=2.5), paredes=[dict(nombre="pared_n", a=[0, 3], b=[4, 3], ventanas=[v])], objetos=[dict(id=0, tipo="cortina", nombre="cortina", color=[90, 90, 90], caja=dict(cx=1.6, cy=2.9, sx=0.6, sy=0.1, yaw=0.0, z0=0.1, z1=2.1))])
    import copy
    e = copy.deepcopy(esc); ed.cortinas_en_su_ventana(T(), e); assert sum(o["tipo"] == "cortina" for o in e["objetos"]) == 2
    e = copy.deepcopy(esc); e["paredes"][0]["ventanas"][0]["estor"] = True; ed.cortinas_en_su_ventana(T(), e); assert not e["objetos"]
