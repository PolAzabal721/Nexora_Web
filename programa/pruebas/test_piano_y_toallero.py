"""(30 dic) el piano de pared y el toallero"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _T:
    def log(self, m): pass


class _C: C = np.array([0.0, 0.0, 1.5])


def test_piano_mira_a_la_sala():
    import segunda_opinion as s
    o = dict(tipo="armario", nombre="a", caja=dict(cx=2.09, cy=-0.3, sx=1.44, sy=0.26, yaw=-math.pi / 2, z0=0.76, z1=1.17)); assert s.piano_de_pared(_T(), [o], [_C()], None, lambda o: dict(piano=0.9, otro=0.1)) == 1
    b = o["caja"]; fr = np.array([math.sin(b["yaw"]), -math.cos(b["yaw"])]); assert o["tipo"] == "piano" and b["z0"] == 0 and fr @ [-1, 0] > 0.99 and abs(b["cx"] + b["sy"] / 2 - 2.22) < 0.01      # la espalda no se mueve


def test_un_aparador_no():
    import segunda_opinion as s
    o = dict(tipo="mueble_bajo", caja=dict(cx=2.0, cy=0.0, sx=1.44, sy=0.4, yaw=0.0, z0=0.0, z1=1.0)); assert s.piano_de_pared(_T(), [o], [_C()], None, lambda o: dict(piano=0.3, otro=0.7)) == 0 and o["tipo"] == "mueble_bajo"


def test_toallero():
    import radiadores as r
    o = dict(nombre="r", color=[238, 237, 233], caja=dict(sx=1.06, sy=0.1, z0=0.45, z1=1.3)); r.toallero(_T(), o, dict(cromado=0.9, blanco=0.1, negro=0.0)); assert max(o["color"]) < 205 and abs(o["caja"]["sx"] - 0.7225) < 1e-6
