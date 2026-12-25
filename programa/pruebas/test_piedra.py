"""Paredes de piedra: se sabe de dónde a dónde va, la cocina que se ve por el paso no se copia, los huecos se rellenan con piedra y la luz no se queda pintada."""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
import piedra

PX = 100


def _muro(w=4.0, h=2.5, seed=5):
    from scipy import ndimage as nd
    r = np.random.default_rng(seed); H, W = int(h * PX), int(w * PX); I = np.zeros((H, W, 3), np.float32) + np.array([96, 84, 66], np.float32); y = 0
    while y < H:
        a = int(r.uniform(12, 20)); x = -int(r.uniform(0, 20))
        while x < W:
            b = int(r.uniform(16, 40)); c = np.array([150, 128, 98]) * r.uniform(0.75, 1.2); I[max(0, y + 1):y + a - 1, max(0, x + 1):max(0, x + b - 1)] = c; x += b
        y += a
    return np.clip(nd.gaussian_filter(I, (0.6, 0.6, 0)) + r.normal(0, 4, I.shape), 0, 255)


def _n(o): return dict(piedra=0.9 if o == "piedra" else 0.03, ladrillo=0.02, madera=0.01, pintada=0.9 if o == "pintada" else 0.02, azulejo=0.01, papel=0.01, cosa=0.9 if o == "cosa" else 0.02)


def test_de_donde_a_donde_va():
    T = [(x, y) for x in range(0, 370, 30) for y in range(0, 220, 30)]; f = lambda x: "pintada" if x < 95 else "cosa" if 190 <= x < 230 else "piedra"; r = piedra.donde([(x, y, _n(f(x))) for x, y in T], 4.0, 2.5, PX)
    assert r and 0.9 < r[0] < 1.4 and r[1] == 4.0 and r[2] == "piedra" and piedra.donde([(x, y, _n("pintada")) for x, y in T], 4.0, 2.5, PX) is None and piedra.donde([(x, y, _n("cosa")) for x, y in T], 4.0, 2.5, PX) is None


def test_los_huecos_se_rellenan_con_piedra_y_sin_la_luz():
    M = _muro(); I = M * np.linspace(0.45, 1.15, M.shape[1])[None, :, None]; I[60:, 180:270] = (40, 200, 60); V = np.ones(M.shape[:2], bool); V[:90, :60] = False; r = piedra.hacer(np.clip(I, 0, 255).astype(np.uint8), V, 0.0, 4.0, PX, [(1.8, 2.7, 0.0, 1.9)])
    assert r is not None; R = r[0].astype(float); assert R.shape == M.shape and (R[..., 1] - R[..., 0]).max() < 40      # nada del verde de la otra habitación
    a, b = R[:, :80].mean(), R[:, -80:].mean(); assert abs(a - b) < 0.12 * b and R[100:, 190:260].std() > 0.5 * R[:, 290:390].std()


def test_lo_que_no_es_piedra_no_vota():
    S = piedra.de_piedra([(0, 0, _n("piedra")), (30, 0, _n("piedra")), (60, 0, _n("cosa")), (90, 0, _n("cosa"))], (60, 150), PX); assert S[:, :55].all() and not S[:, 95:].any()


def test_en_la_escena_solo_la_que_lo_es():
    import tempfile
    d = tempfile.mkdtemp(); os.makedirs(d + "/texturas")
    class T:
        r = []
        def log(s, m): s.r.append(m)
        def ruta(s, *a): return os.path.join(d, *a)
    M = _muro().astype(np.uint8); L = np.full(M.shape, 220, np.uint8); E = dict(medidas=dict(alto=2.5), objetos=[], paredes=[dict(nombre="pared_n", a=[0, 3], b=[4, 3]), dict(nombre="pared_s", a=[4, 0], b=[0, 0])]); V = np.ones(M.shape[:2], bool)
    assert piedra.poner(T(), E, [], dict(pared_n=(M, V, PX), pared_s=(L, V, PX)), {}, notas=lambda w, u, z: _n("piedra" if w["nombre"] == "pared_n" else "pintada")) == 1
    q = E["paredes"][0]["piedra"]; assert q["u0"] == 0 and q["u1"] == 4 and os.path.exists(d + "/texturas/" + q["img"]) and os.path.exists(d + "/texturas/" + q["relieve"]) and "piedra" not in E["paredes"][1]


def test_el_ladrillo_de_dentro_de_una_chimenea_no_es_la_pared():
    T = [(x, y) for x in range(0, 170, 30) for y in range(0, 220, 30)]; f = lambda x, y: "piedra" if 60 <= x <= 120 and y >= 150 else "cosa" if 60 <= x <= 120 and y < 120 else "pintada"
    assert piedra.donde([(x, y, _n(f(x, y))) for x, y in T], 2.0, 2.5, PX) is None
