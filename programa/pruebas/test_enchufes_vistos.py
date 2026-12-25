"""Los enchufes y los interruptores que se ven foto a foto: a su pared; el que ya estaba no se repite, detrás de un mueble no va, y lo que de cerca es otra cosa tampoco. Y la butaca de concha."""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
import menudo, paredes_vistas as pv


class T:
    def __init__(s): s.r = []
    def log(s, m): s.r.append(m)


def _g(x, y, z, an=0.15, al=0.09, veces=5, voto=0.7): return dict(X=np.array([x, y, z]), an=an, al=al, votos={"Power outlet": veces}, tipo="Power outlet", veces=veces, vistas=9, voto=voto, L=[])


def _esc(**k): return dict(medidas=dict(alto=2.5), objetos=[], paredes=[dict(nombre="pared_n", a=[0.0, 3.0], b=[4.0, 3.0], **k), dict(nombre="pared_e", a=[4.0, 3.0], b=[4.0, 0.0])])


def _con(G, E, p, tapas=None):
    a = menudo.agrupar; menudo.agrupar = lambda cams, D, clases=None, familias=None: G
    try: return pv.enchufes(T(), E, [], {1: []}, tapas, notas=lambda g: p)
    finally: menudo.agrupar = a


SI = dict(enchufe=0.9, interruptor=0.05, nada=0.05)


def test_van_a_su_pared_y_la_segunda_vez_ya_estan():
    E = _esc(); G = [_g(1.0, 2.97, 0.30), _g(3.96, 1.0, 1.10, an=0.08, al=0.08)]
    assert _con(G, E, SI) == 2 and [round(d["z"], 2) for w in E["paredes"] for d in w["detalles"]] == [0.30, 1.10] and abs(E["paredes"][0]["detalles"][0]["u"] - 1.0) < 0.02 and _con(G, E, SI) == 0


def test_ni_lejos_de_la_pared_ni_detras_de_un_mueble_ni_con_dos_fotos():
    assert _con([_g(1.0, 2.6, 0.30)], _esc(), SI) == 0 and _con([_g(1.0, 2.97, 0.30)], _esc(), SI, dict(pared_n=[(0.5, 1.6, 0.0, 0.8)])) == 0 and _con([_g(1.0, 2.97, 0.30, veces=2)], _esc(), SI) == 0


def test_lo_que_de_cerca_es_otra_cosa_no_se_pone():
    assert _con([_g(1.0, 2.97, 1.0)], _esc(), dict(enchufe=0.2, interruptor=0.1, nada=0.7)) == 0 and _con([_g(1.0, 2.97, 1.0)], _esc(), dict(enchufe=0.40, interruptor=0.38, nada=0.22)) == 0


def test_la_butaca_de_concha_se_elige_si_gana_claro():
    import sofas
    n = {k: 0.02 for k in sofas.SILLON}; assert sofas.clase_sillon({**n, "concha": 0.7}) == "concha" and sofas.clase_sillon({**n, "concha": 0.41, "cubo": 0.40}) is None
