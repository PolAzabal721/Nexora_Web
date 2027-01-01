"""(1 ene, Pol) el mueble de la tele, en tres trozos, sale entero; el sofá de al lado, la cocina y dos muebles separados no se tocan"""
import copy, os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import enteros, teles

t = types.SimpleNamespace(log=lambda s: None); R = np.random.default_rng(0)


def tapa(x0, x1, z=0.57, n=900): k = int(n * (x1 - x0) * 10); return np.c_[R.uniform(x0, x1, k), R.uniform(-0.3, 0.3, k), R.normal(z, 0.008, k)]


def mu(i, cx, sx, z1=0.57, tipo="mueble_bajo", sy=0.6, yaw=0.0): return dict(id=i, tipo=tipo, nombre=f"m{i}", caja=dict(cx=cx, cy=0.0, sx=sx, sy=sy, yaw=yaw, z0=0.0, z1=z1))


def test_tres_trozos_son_uno():
    X = tapa(0, 2.05); C = np.full((len(X), 3), (160, 92, 46), np.uint8); O = enteros.poner(t, [mu(1, 0.35, 0.7), mu(2, 1.7, 0.7, 0.59)], X, C); assert len(O) == 1 and abs(O[0]["caja"]["sx"] - 2.05) < 0.08 and abs(O[0]["caja"]["cx"] - 1.025) < 0.05
    O = enteros.poner(t, [mu(1, 0.35, 0.7, yaw=np.pi), mu(2, 1.7, 0.7)], X, C); assert len(O) == 1 and abs(O[0]["caja"]["sx"] - 2.05) < 0.08 and abs(O[0]["caja"]["cx"] - 1.025) < 0.05


def test_lo_que_no_es_suyo():
    X = np.r_[tapa(0, 0.9), tapa(0.9, 1.8)]; C = np.full((len(X), 3), (48, 22, 8), np.uint8); C[len(X) // 2:] = (150, 116, 62); O = enteros.poner(t, [mu(1, 0.45, 0.9)], X, C); assert O[0]["caja"]["sx"] == 0.9      # otro color
    X = np.r_[tapa(0, 0.7), tapa(1.3, 2.0)]; O = enteros.poner(t, [mu(1, 0.35, 0.7), mu(2, 1.65, 0.7)], X); assert len(O) == 2 and O[0]["caja"]["sx"] == 0.7      # con hueco de verdad
    X = tapa(0, 2.0); O = enteros.poner(t, [mu(1, 0.35, 0.7), mu(2, 1.5, 1.0, 1.9, "armario")], X); assert len(O) == 2 and O[0]["caja"]["cx"] + O[0]["caja"]["sx"] / 2 <= 1.01      # hasta el armario, no más
    X = tapa(0, 2.0); O = enteros.poner(t, [mu(1, 0.35, 0.7), dict(mu(3, 3, 0.6), tipo="electrodomestico", estilo="horno")], X); assert O[0]["caja"]["sx"] == 0.7      # cocina


def test_el_armario_alto_por_su_frente():
    k = 30000; X = np.c_[R.uniform(0, 2.0, k), np.full(k, -0.3), R.uniform(0, 2.2, k)]; N = np.tile([0.0, -1.0, 0.0], (k, 1)); C = np.full((k, 3), 200, np.uint8); O = enteros.poner(t, [mu(1, 0.5, 1.0, 2.2, "armario")], X, C, N); assert abs(O[0]["caja"]["sx"] - 2.0) < 0.08
    C[X[:, 0] > 1.0] = (90, 50, 30); O = enteros.poner(t, [mu(1, 0.5, 1.0, 2.2, "armario")], X, C, N); assert O[0]["caja"]["sx"] == 1.0      # otro color: otro armario


def test_dos_fotos_no_encogen_la_tele():
    import levantar
    for n, sale in ((2, 1.19), (8, 0.6)):
        levantar.teles = lambda S: [dict(n=n, peso=1.0, acuerdo=.57, s=.6, b=(0.1, 0, 0.60, 0.08, 0, 0.59, 1.08))]; o = dict(tipo="tele", caja=dict(cx=0, cy=0, sx=1.19, sy=0.08, yaw=0, z0=0.67, z1=1.4)); teles.levantadas(t, [o], []); assert abs(o["caja"]["sx"] - sale) < 1e-6


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f()
    print("bien")
