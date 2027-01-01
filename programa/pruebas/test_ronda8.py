"""(29 dic) lo que falló en la ronda 8: alfombras de pelo inventadas, un póster como tele, la nevera en dos trozos y el cabecero con ondas"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _T:
    def log(self, m): pass


def test_alfombra_que_no_lo_es():
    import alfombras
    d = dict(dibujo=.05, persa=.02, lisa=.08, peluda=.10, oveja=.0, suelo=.43, plastico=.13, cosas=.24); assert alfombras.segun_arriba(None, d, .96) == "suelo"
    d.update(suelo=.1, peluda=.6); assert alfombras.segun_arriba(None, d, .2) == "peluda"
    assert not alfombras.como_la_moqueta(dict(tipo="alfombra", clase="peluda", color=[160, 153, 139], entera=True), dict(tipo="moqueta", color=[197, 177, 154]))
    m = dict(tipo="moqueta", color=[154, 126, 75]); assert alfombras.como_la_moqueta(dict(tipo="alfombra", clase="peluda", color=[146, 116, 80]), m)
    assert not alfombras.como_la_moqueta(dict(tipo="alfombra", clase="persa", color=[146, 116, 80]), m) and not alfombras.como_la_moqueta(dict(tipo="alfombra", clase="lisa", color=[178, 179, 185]), dict(m, color=[126, 124, 119]))


def test_nevera_partida():
    import cocina
    c = lambda z0, z1, **k: dict(dict(cx=0.0, cy=0.0, sx=.55, sy=.66, yaw=0.0, z0=z0, z1=z1), **k); O = [dict(id=1, tipo="electrodomestico", caja=c(.01, .53)), dict(id=2, tipo="electrodomestico", caja=c(.9, 1.47))]; e = {2: dict(nevera=.94)}
    assert cocina.nevera_partida(_T(), O, e) == 1 and len(O) == 1 and O[0]["caja"]["z0"] == 0 and O[0]["estilo"] == "nevera"
    O = [dict(id=1, tipo="electrodomestico", caja=c(.01, .85)), dict(id=2, tipo="electrodomestico", caja=c(.9, 1.3))]; assert cocina.nevera_partida(_T(), O, {2: dict(horno=.9)}) == 0 and len(O) == 2


def test_borde_del_cabecero():
    import cabeceros
    r = np.random.default_rng(0); x = np.linspace(-.8, .8, 25); assert cabeceros.borde_de_fabrica(list(zip(x, .84 + .025 * np.sin(9 * x)))) is None
    p = cabeceros.borde_de_fabrica(list(zip(x, 1.2 - .3 * (x / .8) ** 2 + r.normal(0, .015, 25)))); assert p and abs(max(z for _, z in p) - 1.2) < .03 and abs(p[0][1] - p[-1][1]) < .01


def test_baldas():
    import baldas
    D = [("shelf", .34, .0, .45, .60, .74), ("shelf", .30, .01, .44, .61, .72), ("shelf", .5, .2, .4, .1, .4), ("shelf", .2, .5, .9, .6, .7)]; C = baldas.candidatas(D, 2.6, 2.6); assert len(C) == 1 and abs(C[0]["u1"] - 1.17) < .01
    r = np.random.default_rng(0); X = np.c_[r.random(400) * 1.17, .05 + r.random(400) * .2, 1.56 + r.random(400) * .1]; f, l = baldas.saliente(X, np.zeros(2), np.array([1., 0]), np.array([0., 1.]), C[0]); assert .15 < f < .27 and l > .9
    assert baldas.vale(dict(C[0], es=.49, fondo=f, llena=l)) and not baldas.vale(dict(C[0], es=.28, fondo=f, llena=l)) and not baldas.vale(dict(C[0], es=.9, fondo=0, llena=0))


def test_misma_pintura_clara():
    import pared_blanco as pb
    W = [dict(nombre=n, a=[0, 0], b=[L, 0], color_liso=c) for n, L, c in (("a", 3, [165, 164, 162]), ("b", 2, [214, 226, 215]), ("c", 1, [165, 164, 162]))]; e = dict(paredes=W, rodapie=None); M = dict(a=[246, 246, 246], b=[241, 245, 246])
    f = lambda e_, c, w: dict(color=M[w["nombre"]], fotos=9, dispersion=.1) if w["nombre"] in M else None
    assert pb.claras(_T(), e, None, f) == 3 and W[0]["color_liso"] == W[1]["color_liso"] == W[2]["color_liso"]
    W[1]["color_liso"] = [214, 226, 215]; M["b"] = [205, 214, 220]; assert pb.claras(_T(), e, None, f) == 0      # la de acento se queda


def test_cocina_de_color():
    import cocina
    K = list(cocina.COLOR_COCINA); o = lambda: dict(tipo="mueble_bajo", bajo_encimera=True, caja=dict(z0=0), color=[1, 1, 1], paneles=[dict(tipo="puerta", color=[175, 174, 155])]); e = dict(encimeras=[1], objetos=[o(), o(), o()]); f = lambda d: (lambda I, D: np.array([[d.get(k, .01) for k in K]]))
    assert not cocina.cocina_de_color(_T(), e, None, None, f({"yellow": .5, "white": .3})) and e["objetos"][0]["paneles"][0]["color"] == [175, 174, 155]
    assert cocina.cocina_de_color(_T(), e, None, None, f({"turquoise blue": .42, "green": .16})); c = e["objetos"][1]["paneles"][0]["color"]; assert c[2] > c[0] + 40


def test_escaleras_de_verdad():
    import segunda_opinion as so, verificador
    K = list(so.SUBE); v = verificador.recortes; verificador.recortes = lambda c, o, X, n=4: [(o["id"], None)]
    try:
        o = lambda i: dict(id=i, tipo="escalera", nombre=str(i), caja=dict(z0=.05, z1=1.18)); O = [o(0), o(1), o(2)]; G = {0: "escalera", 1: "paso", 2: "gato"}
        assert so.escaleras_de_verdad(_T(), O, None, None, lambda F, D: np.array([[.97 if k == G[F[0]] else .005 for k in K]])) == 2 and [q["id"] for q in O] == [0, 2] and O[1]["arbol_gato"] and O[0]["tipo"] == "escalera"
    finally: verificador.recortes = v


def test_armario_partido():
    import cocina
    c = lambda x, z0, z1: dict(cx=x, cy=0.0, sx=.8, sy=.5, yaw=0.0, z0=z0, z1=z1); O = [dict(tipo="armario", seguridad=.36, caja=c(.3, 0, .92)), dict(tipo="armario", seguridad=.9, caja=c(0, 1.21, 2.07))]
    assert cocina.armario_partido(_T(), O) == 1 and len(O) == 1 and O[0]["caja"]["z0"] == 0
    O = [dict(tipo="mueble_bajo", seguridad=.98, caja=c(.2, 0, .73)), dict(tipo="armario", seguridad=.9, caja=c(0, .85, 1.88))]; assert cocina.armario_partido(_T(), O) == 0


def test_sillas_con_aire():
    import sillas
    o = lambda x, y, w=.47, yaw=0.0: dict(tipo="silla", estilo="madera", nombre="s", caja=dict(cx=x, cy=y, sx=w, sy=w, yaw=yaw, z0=0, z1=.9)); O = [o(0, 0), o(.43, 0), o(2, 0)]
    assert sillas.con_aire(_T(), O) == 1; a, b, c = (q["caja"] for q in O); assert b["cx"] - a["cx"] - (a["sx"] + b["sx"]) / 2 >= .055 and a["sx"] >= .39 and a["sy"] == .47 and c["sx"] == .47
    O = [o(0, 0), o(0, .6, yaw=3.1416)]; assert sillas.con_aire(_T(), O) == 0


if __name__ == "__main__":
    for f in [v for k, v in list(globals().items()) if k.startswith("test_")]: f(); print("bien:", f.__name__)


def test_el_sol_en_la_moqueta_no_es_una_alfombra():
    """(1 ene) 48458452"""
    import alfombras
    m = dict(tipo="moqueta", color=[149, 132, 117]); o = dict(tipo="alfombra", clase="lisa", color=[202, 174, 146], caja=dict(sx=2.76, sy=1.96))
    assert alfombras.como_la_moqueta(o, m) and not alfombras.como_la_moqueta(dict(o, entera=True), m) and not alfombras.como_la_moqueta(dict(o, caja=dict(sx=1.6, sy=1.2)), m) and not alfombras.como_la_moqueta(dict(o, color=[190, 120, 90]), m)
