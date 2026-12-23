import os, sys, math, numpy as np, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import verificador as ve


def test_decidir_solo_quita_por_motivos_claros():
    assert ve.decidir(0.05, dict(puerta=.8, pared=.1), .12) == "puerta"; assert ve.decidir(0.05, dict(puerta=.1, lavabo=.8), .12) is None; assert ve.decidir(0.4, dict(puerta=.6, pared=0), .12) is None


def test_hoja_de_puerta_con_su_angulo():
    r = np.random.default_rng(0); u, z = r.uniform(-.4, .4, 3000), r.uniform(.05, 2.03, 3000); a = math.radians(35); P = np.c_[1 + u * math.cos(a) + r.normal(0, .006, 3000), 2 + u * math.sin(a) + r.normal(0, .006, 3000), z]
    P = np.r_[P, np.c_[r.uniform(.4, 1.6, 600), r.uniform(1.6, 2.4, 600), r.uniform(0, 2, 600)]]; b = ve.hoja_de_puerta(P, 2.5)
    assert abs((b["yaw"] - a + math.pi / 2) % math.pi - math.pi / 2) < math.radians(3) and b["sx"] == pytest.approx(.8, abs=.08) and b["z1"] == pytest.approx(2.07, abs=.06)


def test_un_armario_con_fondo_no_es_una_hoja():
    r = np.random.default_rng(0); n = 1500; P = np.r_[np.c_[r.uniform(0, 1.6, n), np.zeros(n), r.uniform(0, 2, n)], np.c_[np.zeros(n), r.uniform(0, .6, n), r.uniform(0, 2, n)], np.c_[np.full(n, 1.6), r.uniform(0, .6, n), r.uniform(0, 2, n)]]
    assert ve.hoja_de_puerta(P, 2.5) is None


def test_silla_que_es_un_inodoro(monkeypatch):
    class T: log = staticmethod(lambda *a: None)
    caja = dict(cx=0, cy=0, sx=.4, sy=.6, yaw=0, z0=0, z1=.8); O = [dict(id=i, tipo="silla", nombre=f"silla {i}", caja=dict(caja), idx=[]) for i in range(4)]; R = {0: (.6, .1, "a cabinet", .1), 1: (.02, .0, "a toilet", .97), 2: (.02, .93, "a cabinet", .02), 3: (.01, .1, "a bed", .77)}
    monkeypatch.setattr(ve, "recortes", lambda cams, o, X, *a: [o["id"]]); monkeypatch.setattr(ve, "es_asiento", lambda f: R[f[0]])
    q = ve.quitar_falsos(T, O, None, None, 2.5); assert [(o["id"], o["tipo"]) for o in q] == [(0, "silla"), (1, "inodoro"), (2, "silla")]     # la que está junto a la mesa se queda; la que era una cama, fuera
