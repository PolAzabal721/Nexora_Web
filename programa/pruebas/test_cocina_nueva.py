"""(26 dic) Lo que enseñó la cocina 42444751: la placa la dibuja la encimera aunque el revisor la dé como aparato, una cocina no es un baño por tener fregadero, el foco de debajo del armario no es una lamparita, y el pie de un taburete."""
import os, sys, types
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import campanas, azulejo_fotos, lamparas_vistas, comprobar, sillas


class T:
    def log(s, *a): pass


def cocina(placas=(), z=0.90): return dict(paredes=[dict(nombre="p", a=[0.0, 0.0], b=[-4.0, 0.0])], encimeras=[dict(pared="p", u0=0.0, u1=4.0, prof=0.6, z=z, placas=[dict(q) for q in placas])], medidas=dict(alto=2.4),
                                             objetos=[dict(id=1, tipo="electrodomestico", estilo="cocina", caja=dict(cx=-1.5, cy=0.3, sx=0.77, sy=0.58, yaw=0.0, z0=0.88, z1=0.95)), dict(id=2, tipo="electrodomestico", estilo="horno", caja=dict(cx=-1.5, cy=0.3, sx=0.6, sy=0.58, yaw=0.0, z0=0.1, z1=0.75)), dict(id=3, tipo="armario", caja=dict(cx=-1.4, cy=0.2, sx=0.8, sy=0.35, yaw=0.0, z0=1.4, z1=2.1))])


def test_la_placa_la_dibuja_la_encimera():
    n = (np.array([0.0, 0.0]) - 0); e = cocina(); w = e["paredes"][0]; _, eu, no, _ = campanas._marco(w); s = 1 if no[1] > 0 else -1      # hacia dentro de la habitación
    for o in e["objetos"]: o["caja"]["cy"] *= s
    assert campanas.placa_del_revisor(T(), e) == 1 and e["objetos"][0].get("en_encimera") and not e["objetos"][1].get("en_encimera") and len(e["encimeras"][0]["placas"]) == 1 and abs(np.mean([e["encimeras"][0]["placas"][0][k] for k in ("u0", "u1")]) - 1.5) < 0.02
    e = cocina([dict(u0=1.2, u1=1.8, d0=0.05, d1=0.55)])
    for o in e["objetos"]: o["caja"]["cy"] *= s
    assert campanas.placa_del_revisor(T(), e) == 1 and len(e["encimeras"][0]["placas"]) == 1                                             # ya la tenía: no se pone otra


def test_una_cocina_no_es_un_bano(monkeypatch=None):
    es = lambda L: any(o["tipo"] in ("inodoro", "banera", "ducha") or o["tipo"] == "lavabo" and o.get("estilo") != "fregadero" for o in L); s = open(azulejo_fotos.__file__, encoding="utf8").read(); assert 'o["tipo"] == "lavabo" and o.get("estilo") != "fregadero"' in s
    assert not es([dict(tipo="lavabo", estilo="fregadero"), dict(tipo="armario")]) and es([dict(tipo="lavabo")]) and es([dict(tipo="inodoro")])


def test_el_foco_de_debajo_del_armario(monkey=None):
    fo = comprobar.fotos; comprobar.fotos = lambda *a, **k: [np.dstack([np.full((40, 40), v, np.uint8) for v in (190, 215, 240)])]
    try:
        e = cocina(); F = [dict(id=9, parece=comprobar.BAJO_MUEBLE[1], caja=dict(cx=-1.2, cy=0.1, sx=0.2, sy=0.2, yaw=0.0, z0=0.9, z1=1.55)), dict(id=10, parece="a mirror", caja=dict(cx=-1.2, cy=0.1, sx=0.2, sy=0.2, yaw=0.0, z0=0.9, z1=1.55)), dict(id=11, parece=comprobar.BAJO_MUEBLE[0], caja=dict(cx=-3.6, cy=0.1, sx=0.2, sy=0.2, yaw=0.0, z0=0.9, z1=1.55))]
        assert lamparas_vistas.bajo_mueble(T(), e, [], F) == 1; q = e["luces_mueble"][0]; assert q["mueble"] == 3 and abs(q["z"] - 1.4) < 1e-6 and -1.8 < q["x"] < -1.0 and q["color"][2] > q["color"][0]      # el que no es un foco, o no tiene un armario encima, no se pone
    finally: comprobar.fotos = fo


def test_el_pie_del_taburete():
    import plantas, verificador; g = (verificador.recortes, plantas._por_foto, verificador._siglip); verificador.recortes = lambda cams, o, X, n=4, **k: [("foto",)] * 2; verificador._siglip = lambda: None
    try:
        for v, r in ((0.95, "columna"), (0.02, "patas"), (0.5, None)):
            plantas._por_foto = lambda M, I, Q, v=v: np.tile([v, 1 - v], (len(I), 1)); assert sillas.pie_del_taburete([dict(caja=dict(cx=0, cy=0, sx=0.4, sy=0.4, yaw=0, z0=0, z1=1.0))], [], None)[0] == r
    finally: verificador.recortes, plantas._por_foto, verificador._siglip = g


if __name__ == "__main__": [f() for n, f in list(globals().items()) if n.startswith("test_")]; print("bien")


def test_la_cocina_exenta_llega_al_suelo():
    """(26 dic) de la cocina de 48018188 solo se medía lo de arriba, de 0,66 a 0,86: salía una losa en el aire"""
    import types, cocina
    t = types.SimpleNamespace(log=lambda s: None); ap = lambda z0=.66, z1=.86: dict(id=4, tipo="electrodomestico", nombre="e", caja=dict(cx=0.0, cy=0.0, sx=.64, sy=.62, yaw=0.0, z0=z0, z1=z1)); mu = lambda x, z1=.82: dict(id=5, tipo="mueble_bajo", nombre="m", caja=dict(cx=x, cy=0.0, sx=.70, sy=.60, yaw=0.0, z0=0.0, z1=z1))
    O = [ap(), mu(.70)]; assert cocina.hasta_el_suelo(t, O) == 1 and O[0]["caja"]["z0"] == 0.0
    O = [ap(), mu(0.05)]; assert cocina.hasta_el_suelo(t, O) == 0                   # la placa encima de su mueble se queda donde está
    O = [ap(1.3, 1.7)]; assert cocina.hasta_el_suelo(t, O) == 0                     # un microondas colgado, también


def test_fregadero_de_dos_senos_algo_borroso():
    """(26 dic) desde arriba se quedaba en 0,44: con lo que dicen las fotos sueltas, se pone; si tampoco ahí, no"""
    import numpy as np, cocina
    im = np.full((236, 576, 3), 120, np.uint8); v = np.ones((236, 576), bool); D = {"kitchen sink. stainless steel sink.": [("stainless steel sink", .35, 0.0, .56, .0, .86)], "double bowl sink.": [("double bowl sink", .42, 0.0, .56, 0.02, .86)], "sink with drainer.": []}; cj = lambda f, x: D[x[0]]; A = (np.array([0.0, 0.0]), np.array([1.0, 0.0]), np.array([0.0, 1.0]), .82, 2.26, .59, .85)
    def no(p1, p2, dos=.8):
        N = iter([p1, p2]); return lambda F, Q: dict(dos=dos, uno=1 - dos) if "dos" in Q else dict(fregadero=next(N), placa=0.0, nada=0.0)
    q = cocina.fregadero_en(im, v, [], *A, cj, no(.44, .85), lambda q: [1, 2]); assert q and q["dos"] and abs(q["a1"] - q["a0"] - .806) < .02 and q["fotos"] == .85
    assert cocina.fregadero_en(im, v, [], *A, cj, no(.44, .20), lambda q: [1, 2]) is None and cocina.fregadero_en(im, v, [], *A, cj, no(.44, .0), lambda q: []) is None
