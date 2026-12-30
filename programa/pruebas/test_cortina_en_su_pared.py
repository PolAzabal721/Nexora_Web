"""(30 dic) 41392198: las cortinas de flores cuelgan por delante del hueco de la ventana y parecían dos trozos de pared"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _paredes(ventana=True):
    P = [("e2", 2.13, 1.24, 2.13, .61), ("n2", 2.13, .61, 2.44, .61), ("e", 2.44, .61, 2.44, -1.63), ("s2", 2.44, -1.63, 2.14, -1.63), ("e3", 2.14, -1.63, 2.14, -2.06), ("s", 2.14, -2.06, -1.35, -2.06), ("o", -1.35, -2.06, -1.35, 1.24)]
    W = [dict(nombre=n, a=[a, b], b=[c, d]) for n, a, b, c, d in P]; W[0]["_cortina"] = dict(u0=.05, u1=.58, z0=0.0, z1=2.2); W[2]["ventanas"] = [dict(u0=.05, u1=2.19)] if ventana else []; return W


def test_la_vista_y_su_pareja():
    import cortinas as c
    S = c.en_su_pared(_paredes(), 2.4); assert set(S) == {"e2", "e3"} and S["e3"][0]["pareja"] and abs(S["e2"][0]["u1"] - .63) < .01 and set(c.en_su_pared(_paredes(False), 2.4)) == {"e2"}


def test_sin_cortina_nada():
    import cortinas as c
    W = _paredes(); W[0].pop("_cortina"); assert c.en_su_pared(W, 2.4) == {}


def test_la_cristalera_que_es_tela_no_se_pierde():
    import cristaleras as k
    w = dict(nombre="p"); n = {x: .01 for x in ("cristalera", "paso", "puerta", "ventana", "pared", "mueble", "espejo", "cortina")}; n["cortina"] = .97; v, p = k.aclarar(w, [dict(u0=0.0, u1=.5, z0=0.0, z1=2.2)], [], lambda q: (n, .3), lambda *a: None)
    assert not v and not p and w["_cortina"]["z1"] == 2.2
