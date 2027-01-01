# (1 ene) la mesa de tablones con nudos y la barnizada: cada una, con su madera
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import mesas


def _mesa(**k): return dict(id=k.pop("id", 1), tipo="mesa", nombre="mesa", caja={}, **k)


T = type("T", (), {"log": lambda s, m: None})()
N = lambda **v: lambda o: dict({k: 0.0 for k in mesas.QUE_MADERA}, **v)


def test_de_tablones():
    o = _mesa(); assert mesas.que_madera(T, [o], [], None, N(tablones=0.81, normal=0.19)) == 1 and o["madera_que"] == "tablones"


def test_con_dudas_se_queda_como_estaba():
    o = _mesa(); mesas.que_madera(T, [o], [], None, N(pulida=0.48, normal=0.40)); assert "madera_que" not in o
    o = _mesa(); mesas.que_madera(T, [o], [], None, N(normal=0.9)); assert "madera_que" not in o


def test_ni_con_mantel_ni_de_cristal_ni_con_su_foto():
    O = [_mesa(tablero_que="mantel"), _mesa(estilo="cristal"), _mesa(tapa_foto=dict(img="x")), _mesa(sin_puntos=True)]; assert mesas.que_madera(T, O, [], None, N(tablones=0.9)) == 0
