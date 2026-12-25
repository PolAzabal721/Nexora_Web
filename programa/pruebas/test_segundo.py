"""(25 dic) El segundo detector opinando sobre las cajas candidatas del revisor."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "banco", "entreno"))
import numpy as np
import revisor as rv, levantar as lv, segundo


class Cam:
    """una cámara a 1,2 m de alto que mira hacia +y"""
    def __init__(s, x, y): s.R = np.array([[1, 0, 0], [0, 0, -1.0], [0, 1, 0]]); s.C = np.array([x, y, 1.2]); s.t = -s.R @ s.C; s.fx = s.fy = 500.0; s.cx, s.cy, s.w, s.h = 320.0, 240.0, 640, 480; s.k1 = s.k2 = s.p1 = s.p2 = 0.0; s.d = {}; s.nombre = f"{x}"


def caja(tipo, cx, cy, sx, sy, z1): return dict(tipo=tipo, cx=cx, cy=cy, sx=sx, sy=sy, yaw=0.0, z0=0.0, z1=z1, de="V")


def mundo():
    V = rv.Vistas([Cam(-0.3, -2.5), Cam(0.0, -2.6), Cam(0.4, -2.5)]); K = [caja("mesa", 0, 0.5, 1.2, 0.8, 0.75), caja("silla", 0, 0.5, 1.2, 0.8, 0.75), caja("mesa", 0, -9, 1, 1, 0.75)]; Z = {}
    for i in range(3):
        r, _, _ = rv.recuadros(V, rv.bx(K[0])); b = r[i]; Z[i] = dict(giro=0, ve=[["Dining Table", 0.9, float(b[0] / 640), float(b[2] / 640), float(1 - b[3] / 480), float(1 - b[1] / 480)], ["Lamp", 0.8, 0.0, 0.05, 0.9, 1.0]])
    return V, K, ["table", "chair", "table"], Z


def test_dice_que_si_a_la_mesa_y_que_no_a_la_silla():
    V, K, gr, Z = mundo(); T = segundo.rasgos(V, K, gr, Z); N = segundo.RASGOS; assert T.shape == (3, len(N)) and T[0, N.index("d_suya")] > 0.8 and T[0, N.index("d_encaje")] > 0.8 and T[0, N.index("d_parte")] == 1
    assert T[1, N.index("d_suya")] == 0 and T[1, N.index("d_otra")] > 0.8 and (T[2, :-1] == -1).all() and T[2, -1] == 0 and np.isfinite(T).all()      # la de detrás de la cámara no opina, y nunca queda un hueco


def test_lo_tapado_no_cuenta():
    V, K, gr, Z = mundo(); T = segundo.rasgos(V, K, gr, Z, lambda i: np.full((48, 64), 0.8 if i == 0 else 9.0)); assert abs(T[0, -1] - np.log1p(2)) < 1e-9      # en una hay algo delante a 80 cm


def test_el_revisor_lo_usa_y_si_falta_tira_del_de_antes():
    import aprender_revisor as ar
    r = np.random.default_rng(0); nF = len(rv.NOMBRES) + len(rv.RELACION); q = dict(F=r.normal(size=(400, nF)), L=r.normal(size=(400, len(lv.RASGOS))), D=r.normal(size=(400, len(segundo.RASGOS))), S=r.normal(size=(400, len(rv.MIRADA)))); y = (q["D"][:, 0] + q["L"][:, 1] > 0).astype(int)
    X0 = np.concatenate([q["F"], q["L"], q["S"]], 1); X1 = np.concatenate([q["F"], q["L"], q["D"], q["S"]], 1); m0, m1 = ar.aprende(X0, y, 0, 30), ar.aprende(X1, y, 0, 30); n = rv.NOMBRES + rv.RELACION + lv.RASGOS
    an = dict(partes=[ar.a_json([m0])], mirada=True, levantadas=True, rasgos=n + rv.MIRADA); M = json.loads(json.dumps(dict(partes=[ar.a_json([m1])], mirada=True, levantadas=True, ojos=True, rasgos=n + segundo.RASGOS + rv.MIRADA, sin_ojos=an)))
    assert np.allclose(rv.nota_de(M, q), m1.predict_proba(X1)[:, 1], atol=1e-3) and np.allclose(rv.nota_de(M, {k: v for k, v in q.items() if k != "D"}), m0.predict_proba(X0)[:, 1], atol=1e-3)


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f(); print("bien", k)
