"""(30 dic) lo que hay debajo de los muebles: patas, baldas y travesaños"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _T:
    def log(self, m): pass


def _frente(z0, n=9000):
    r = np.random.default_rng(0); return np.c_[r.uniform(-.75, .75, n), r.normal(-.25, .005, n), r.uniform(z0, .85, n)], np.tile([0, -1.0, 0], (n, 1))


def _mu(**k): return dict(dict(tipo="mueble_bajo", nombre="m", frente="y0", caja=dict(cx=0.0, cy=0.0, sx=1.5, sy=.5, yaw=0.0, z0=0.0, z1=.85)), **k)


NOTA = lambda **k: (lambda o, C, abajo=False: {c: k.get(c, 0.02) for c in C})


def test_aparador_sobre_patas_curvas():
    import debajo as d
    X, N = _frente(.20); o = _mu(); assert abs(d.empieza(o, X, N) - .20) < .035
    assert d.poner(_T(), [o], None, X, N, NOTA(curvas=.4, bola=.52)) == 1 and o["base"]["forma"] == "curvas" and abs(o["base"]["alto"] - .20) < .035


def test_hasta_el_suelo_o_con_una_silla_delante_no():
    import debajo as d
    X, N = _frente(0.0); o = _mu(); assert d.poner(_T(), [o], None, X, N, NOTA(curvas=.9)) == 0
    X, N = _frente(.20); o = _mu(); s = dict(tipo="silla", caja=dict(cx=0.0, cy=-.6, sx=.45, sy=.45, yaw=0.0, z0=0.0, z1=.9)); assert d.poner(_T(), [o, s], None, X, N, NOTA(curvas=.9)) == 0 and "base" not in o


def test_el_aire_entre_las_patas_no_es_un_estante():
    import debajo as d
    X, N = _frente(.25); P = [dict(u0=0, u1=1, v0=.3, v1=1.0, tipo="cajon"), dict(u0=0, u1=1, v0=0.0, v1=.3, tipo="hueco")]; o = _mu(paneles=P); d.poner(_T(), [o], None, X, N, NOTA(torneadas=.8)); assert [p["tipo"] for p in o["paneles"]] == ["cajon"] and o["paneles"][0]["v0"] == 0 and o["paneles"][0]["v1"] == 1


def _mesa(**k): return dict(dict(tipo="mesa", nombre="t", patas_que="madera", patas_forma="cuatro", caja=dict(cx=0.0, cy=0.0, sx=.6, sy=.5, yaw=0.0, z0=0.0, z1=.6)), **k)


def test_balda_y_travesano():
    import debajo as d
    r = np.random.default_rng(0); X = np.c_[r.uniform(-.28, .28, 4000), r.uniform(-.23, .23, 4000), r.normal(.2, .004, 4000)]; N = np.tile([0, 0, 1.0], (4000, 1)); o = _mesa(); d.poner(_T(), [o], None, X, N, NOTA(balda=.8)); assert len(o["baldas"]) == 1 and abs(o["baldas"][0] - .2) < .02
    o = _mesa(); d.poner(_T(), [o], None, X, N, NOTA(nada=.9)); assert "baldas" not in o      # un cajón de plástico
    o = _mesa(); d.poner(_T(), [o], None, X[:5], N[:5], NOTA(torneadas=.8, travesano=.5)); assert o["patas_estilo"] == "torneadas" and o["patas_travesano"] == "todo"


def test_pie_central_de_garras_solo_si_esta_muy_claro():
    import debajo as d
    X = np.zeros((5, 3)); o = _mesa(estilo="patas"); d.poner(_T(), [o], None, X, X, NOTA(garras=.96)); assert o["patas_forma"] == "garras"
    o = _mesa(estilo="patas", patas_que="blancas", color=[100, 50, 30], color_patas=[210, 210, 205]); d.poner(_T(), [o], None, X, X, NOTA(garras=.96)); assert o["patas_que"] == "madera" and o["color_patas"] == [80, 40, 24]
    o = _mesa(estilo="patas"); d.poner(_T(), [o], None, X, X, NOTA(garras=.74)); assert o["patas_forma"] == "cuatro"


def test_las_sillas_del_juego_votan_juntas():
    import debajo as d
    X = np.zeros((5, 3)); S = [dict(tipo="silla", estilo="clasica", nombre=str(i), caja=dict(cx=i, cy=0.0, sx=.5, sy=.5, yaw=0.0, z0=0.0, z1=1.0)) for i in range(3)]; V = {"0": .95, "1": .9, "2": .6}
    d.poner(_T(), S, None, X, X, lambda o, C, abajo=False: {c: V[o["nombre"]] if c == "curvas" else 0.02 for c in C}); assert all(s["patas_estilo"] == "curvas" for s in S)
    S = [dict(s) for s in S]; [s.pop("patas_estilo") for s in S]; V = {"0": .95, "1": .5, "2": .5}; d.poner(_T(), S, None, X, X, lambda o, C, abajo=False: {c: V[o["nombre"]] if c == "curvas" else 0.02 for c in C}); assert not any("patas_estilo" in s for s in S)


def test_las_fotos_con_la_puerta_delante_no_votan():
    """(30 dic) comedor 41392198: dos de cuatro fotos de la mesita enseñaban la puerta cerrada"""
    import debajo as d
    V = dict(a=.8, b=.1); n = lambda f, C: dict(mesa=V[f], mueble=.05, silla=.05, tapado=.9 - V[f]); assert d.se_ve(_mesa(), ["a", "b", "a"], n) == ["a", "a"] and d.se_ve(_mesa(), ["b"], n) == ["b"]


def test_travesanos_en_aspa():
    import debajo as d
    X = np.zeros((5, 3)); o = _mesa(); d.poner(_T(), [o], None, X, X, NOTA(torneadas=.8, travesano=.5, equis=.42, hache=.33)); assert o["patas_travesano"] == "aspa"
