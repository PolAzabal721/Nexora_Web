import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import aguas, pared_blanco as pb


class T:
    def log(self, *a): pass


def _casa(c=(230, 225, 211)): return dict(paredes=[dict(nombre=f"p{i}", a=[0, 0], b=[3, 0], color_liso=list(c)) for i in range(5)], objetos=[])


def _dice(cs): return lambda esc, cams, w: (lambda k: dict(color=cs[k], fotos=5, dispersion=.2, blanco=[200] * 3) if k < len(cs) else None)(int(w["nombre"][1]))


def test_el_dormitorio_verde_azulado():
    E = _casa(); assert pb.no_tan_clara(T(), E, [], _dice([[120, 143, 135], [172, 180, 164], [122, 144, 145]])) == 5 and E["paredes"][4]["color_liso"] == [122, 144, 145]


def test_una_casa_clara_no_se_toca():
    for D in ([[191, 190, 177], [211, 201, 190], [208, 200, 189]], [[120, 143, 135], [122, 144, 145]], [[120, 143, 135], [122, 144, 145], [226, 220, 215]]):
        E = _casa(); assert pb.no_tan_clara(T(), E, [], _dice(D)) == 0 and E["paredes"][0]["color_liso"] == [230, 225, 211]


def test_el_cabecero_no_es_pared():
    E = dict(paredes=[dict(nombre="n", a=[0.0, 0.0], b=[4.0, 0.0])], objetos=[dict(tipo="cama", frente="y0", caja=dict(cx=2.0, cy=-1.0, sx=1.5, sy=2.0, z0=0, z1=.6, yaw=0.0), cama=dict(con_cabecero=True, alto_cabecero=1.5))])
    li = np.ones((250, 400), bool); n = aguas.sin_cabeceros(E, {"n": (None, li, 100)})
    assert n == 1 and not li[120:, 140:260].any() and li[:80].all() and li[:, :100].all()


def test_pared_negra_satinada():
    E = _casa((130, 131, 129)); r = dict(color=[95, 95, 103], bajo=[50, 57, 67], fotos=19, dispersion=.89, blanco=[187] * 3); f = lambda e, c, w: r if w["nombre"] == "p2" else None
    assert pb.oscura_con_brillo(T(), E, [], f) == ["p2"] and E["paredes"][2]["color_liso"] == [50, 57, 67] and E["paredes"][0]["color_liso"] == [130, 131, 129]
    for k in (dict(dispersion=.3), dict(fotos=6), dict(bajo=[92, 89, 67]), dict(color=[193, 195, 205])): E = _casa((130, 131, 129)); assert pb.oscura_con_brillo(T(), E, [], lambda e, c, w: dict(r, **k)) == []
