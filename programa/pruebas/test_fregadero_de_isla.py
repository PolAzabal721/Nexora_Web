import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cocina


class T: log = staticmethod(lambda *a: None)


M = lambda i, cx, cy, sx, sy, yaw=0.0: dict(id=i, tipo="mueble_bajo", nombre="m", isla=dict(color=[1, 2, 3]), color=[5, 5, 5], caja=dict(cx=cx, cy=cy, sx=sx, sy=sy, yaw=yaw, z0=0., z1=.88)); L = lambda x, y: dict(id=9, tipo="lavabo", caja=dict(cx=x, cy=y, sx=.6, sy=.5, yaw=0., z0=.75, z1=.92))


def test_dentro(): o = L(.4, .05); assert cocina.fregadero_de_isla(T, [M(1, 0, 0, 2.0, .8), o]) == 1 and o["encastrado"] and o["mueble"] == 1 and abs(o["caja"]["cx"] - .4) < .02 and o["caja"]["z1"] == .88


def test_entre_dos(): O = [M(1, 0, 1.47, .46, .54), M(2, 0, 2.46, .5, .54), L(.05, 1.93)]; assert cocina.fregadero_de_isla(T, O) == 1 and len(O) == 4 and abs(O[3]["caja"]["sy"] - .45) < .02


def test_bano_o_lejos(): assert cocina.fregadero_de_isla(T, [M(1, 0, 0, 2.0, .8), L(.4, 0), dict(tipo="inodoro")]) == 0 and cocina.fregadero_de_isla(T, [M(1, 0, 0, 2.0, .8), L(2.4, 0)]) == 0
