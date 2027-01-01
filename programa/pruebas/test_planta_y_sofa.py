"""(1 ene, Pol) el bloque macizo de pared sale de la planta y no se queda suelto; el mirador conserva su otro rincón; el sofá en trozos es uno, y dos asientos con su brazo son dos"""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import habitacion as hb, diagonales as di, enteros as en, sofas

t = types.SimpleNamespace(log=lambda s: None); R = np.random.default_rng(0)


def plano(pared=True):
    n = 120; D = hb.D; Lx, Ly = [0.0, 1.0, 1.8, 6.0], [0.0, 3.0, 3.7, 3.8, 6.0]; ob = np.ones((n, n)); ob[21:35, 61:75] = 0.0; ex, ey = np.zeros((n, n)), np.zeros((n, n))
    if pared: ex[36, 60:76] = ex[20, 60:76] = 1; ey[20:36, 76] = ey[20:36, 60] = 1; ey[0:20, 76] = ey[0:20, 74] = 1
    return dict(M=np.ones((3, 4), bool), ob=ob, lo=np.zeros(2), Lx=Lx, Ly=Ly, ex=ex, ey=ey)


def test_bloque():
    P = hb.bloques(plano()); assert not P["M"][1, 1:3].any() and not P["M"][0, 2] and P["M"][0, 1] and P["M"][1, 0]      # el bloque y el tabique que lo une a la pared
    assert hb.bloques(plano(False))["M"].all()                                  # sin pared a la vista no se sabe
    assert hb.bloques(plano(), [dict(cx=1.4, cy=3.4, sx=0.8, sy=0.8, yaw=0.0)])["M"].all()      # lo que no se ve es un mueble


def test_mirador():
    Q = [(0, 0), (0, 4), (3, 4), (3, 3.5), (3.5, 3.5), (3.5, 0.5), (3, 0.5), (3, 0)]; n = np.array([1, -1]) / 2 ** .5; d = float(np.array([3.5, 0.5]) @ n - 0.1)
    assert (3.0, 3.5) in [tuple(map(float, p)) for p in di.sin_entrante(Q, n, d, (2.3, 3.0))]; assert len(di.sin_entrante(Q, n, d, (2.3, 3.0))) < len(Q)


def asiento(x0, x1, z): k = int(9000 * (x1 - x0)); return np.c_[R.uniform(x0, x1, k), R.uniform(-.5, .5, k), R.normal(z, .01, k)]


def so(i, cx, sx, tipo="sofa", yaw=0.0): return dict(id=i, tipo=tipo, nombre=f"s{i}", caja=dict(cx=cx, cy=0.0, sx=sx, sy=1.0, yaw=yaw, z0=0.0, z1=0.85))


def test_sofa_en_linea():
    X = asiento(0, 3, .46); C = np.full((len(X), 3), 120, np.uint8); f = lambda X, C, O: en.asientos_en_linea(t, O, X, C)
    O = f(X, C, [so(1, 1, 2), so(2, 2.5, 1, "sillon")]); assert len(O) == 1 and abs(O[0]["caja"]["sx"] - 3) < .02
    assert len(f(X, C, [so(1, 1, 2), so(2, 2.5, 1, "sillon", 0.18)])) == 2                       # girados: son dos
    Y = np.r_[asiento(0, 1.8, .46), asiento(1.8, 2.2, .66), asiento(2.2, 3, .46)]; assert len(f(Y, np.full((len(Y), 3), 120, np.uint8), [so(1, 1, 2), so(2, 2.5, 1, "sillon")])) == 2      # con brazo en medio
    C[X[:, 0] > 2] = (150, 30, 30); assert len(f(X, C, [so(1, 1, 2), so(2, 2.5, 1, "sillon")])) == 2


def test_saliente_sin_respaldo():
    X = asiento(0, 1, .55); q = so(1, .5, 1); assert sofas.baja_por_los_bordes(q, X); X[X[:, 0] < .2, 2] += .3; assert not sofas.baja_por_los_bordes(q, X)


def test_sofa_en_ele():
    X = np.r_[asiento(0, 3, .46), np.c_[R.uniform(0, 3, 9000), R.uniform(.35, .5, 9000), R.uniform(.5, .85, 9000)], asiento(0, 1, .46) + [0, -.9, 0]]; q = so(2, .5, 1, "sillon"); q["caja"].update(cy=-.8)
    O = sofas.salientes_pronto(t, [so(1, 1.5, 3), q], X); assert len(O) == 1 and len(O[0]["partes"]) == 2 and abs(O[0]["caja"]["sy"] - 1.8) < .1


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f()
    print("bien")
