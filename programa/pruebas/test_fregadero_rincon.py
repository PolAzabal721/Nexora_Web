import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cocina


class T: log = staticmethod(lambda *a: None)


def test_un_solo_hueco_y_la_otra_encimera_acaba_antes():
    W = dict(s=dict(nombre="s", a=[.73, -1.88], b=[-1.44, -1.88]), o=dict(nombre="o", a=[-1.44, -1.88], b=[-1.44, .95])); s = dict(pared="s", u0=1.07, u1=2.17, prof=.59, huecos=[[1.12, 1.66, .08, .5]]); o = dict(pared="o", u0=0.0, u1=2.15, prof=.63, huecos=[[.05, .6, .1, .52]])
    L = dict(tipo="lavabo", encastrado=True, caja=dict(cx=-1.127, cy=-1.557, yaw=math.pi / 2)); assert cocina.un_hueco(T, [s, o], W, [L]) == 1; assert s["huecos"] == [] and len(o["huecos"]) == 1 and abs(s["u1"] - (2.17 - .63)) < .03 and s["u0"] == 1.07


def test_dos_fregaderos_en_sitios_distintos_no_se_tocan():
    W = dict(s=dict(nombre="s", a=[3, 0], b=[0, 0]), o=dict(nombre="o", a=[0, 0], b=[0, 4])); s = dict(pared="s", u0=0, u1=3, prof=.6, huecos=[[.3, .8, .1, .5]]); o = dict(pared="o", u0=0, u1=4, prof=.6, huecos=[[2, 2.5, .1, .5]])
    assert cocina.un_hueco(T, [s, o], W, [dict(tipo="lavabo", encastrado=True, caja=dict(cx=.3, cy=2.25, yaw=math.pi / 2)), dict(tipo="lavabo", encastrado=True, caja=dict(cx=2.45, cy=.3, yaw=0))]) == 0


def test_se_queda_donde_lo_vio_la_camara():
    W = dict(s=dict(nombre="s", a=[.73, -1.88], b=[-1.44, -1.88]), o=dict(nombre="o", a=[-1.44, -1.88], b=[-1.44, .95])); s = dict(pared="s", u0=1.07, u1=2.17, prof=.59, huecos=[[1.12, 1.66, .08, .5]]); o = dict(pared="o", u0=0.0, u1=2.15, prof=.63, huecos=[[.05, .6, .1, .52]])
    L = dict(tipo="lavabo", encastrado=True, _visto=[-.61, -1.56], caja=dict(cx=-1.127, cy=-1.557, yaw=math.pi / 2)); assert cocina.un_hueco(T, [s, o], W, [L]) == 1; assert o["huecos"] == [] and len(s["huecos"]) == 1 and abs(o["u0"] - .59) < .03 and abs(L["caja"]["cx"] + .66) < .03 and "_visto" not in L


def test_la_encimera_contada_como_armario():
    W = dict(o=dict(a=[-1.44, -1.88], b=[-1.44, .95])); E = [dict(pared="o", u0=0.0, u1=2.15, prof=.63, z=.87)]; b = dict(cx=-1.15, cy=-1.07, z0=.85, z1=.90)
    assert cocina.es_la_encimera(E, W, dict(tipo="armario", caja=b)) and not cocina.es_la_encimera(E, W, dict(tipo="armario", caja=dict(b, z1=1.3))) and not cocina.es_la_encimera(E, W, dict(tipo="electrodomestico", caja=b))


def test_crema():
    m = lambda i, c: dict(id=i, tipo="armario", bajo_encimera=True, caja={}, color_frente=c); O = [m(1, [158, 146, 125]), m(2, [150, 148, 146])]; assert cocina.de_color_crema(T, O, None, None, dict(crema=.53, blanca=.25, madera=.05)) == 1 and O[0]["crema"] and "crema" not in O[1]; assert cocina.de_color_crema(T, O, None, None, dict(crema=.56, madera=.26)) == 0


def test_el_seno_cabe_en_su_mueble_y_la_repisa_no_lo_pisa():
    v = dict(u0=.35, u1=1.5, z0=.825, z1=2.2, repisa=.184); w = dict(nombre="s", a=[.73, -1.88], b=[-1.44, -1.88], ventanas=[v]); h = [1.12, 1.66, .083, .5]; L = dict(tipo="lavabo", encastrado=True, estilo="fregadero", caja=dict(cx=-.66, cy=-1.588, sx=.54, sy=.42, yaw=math.pi)); M = dict(tipo="armario", bajo_encimera=True, caja=dict(cx=-.59, cy=-1.6, sx=.52, sy=.57, yaw=math.pi))
    e = dict(paredes=[w], encimeras=[dict(pared="s", u0=1.07, u1=2.17, prof=.59, z=.87, huecos=[h])], objetos=[L, M]); assert cocina.fregaderos(T, e, None, None, dict(acero=.01, crema=.96)) == 1; assert L["seno"] == "crema" and abs(L["caja"]["sx"] - .46) < .01 and h[0] > 1.06 + .02 and v["repisa"] < h[2] and v["z0"] > .87
