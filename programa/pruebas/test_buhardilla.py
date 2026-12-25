"""(25 dic) techos inclinados: una buhardilla a dos aguas con un trozo plano, un techo de un agua y uno plano de siempre"""
import numpy as np
import buhardilla as bu


class T:
    def __init__(s): s.l = []
    def log(s, m): s.l.append(m)


def nube(f, n, w=5.0, d=4.0, k=30000, ruido=0.008, s=0):
    r = np.random.default_rng(s); x, y = r.uniform(0, w, k), r.uniform(0, d, k); P = np.c_[x, y, f(x, y) + r.normal(0, ruido, k)]; N = n(x, y); pa = np.c_[r.uniform(0, w, 9000), np.where(r.random(9000) < .5, 0.0, d), r.uniform(0, 1.0, 9000)]; su = np.c_[r.uniform(0, w, 9000), r.uniform(0, d, 9000), np.zeros(9000)]
    return np.r_[P, pa, su], np.r_[N, np.tile([0, 1.0, 0], (9000, 1)), np.tile([0, 0, 1.0], (9000, 1))]


def escena(w=5.0, d=4.0, H=2.4): e = [(0, 0), (0, d), (w, d), (w, 0)]; return dict(medidas=dict(alto=H), paredes=[dict(nombre=str(i), a=list(e[i]), b=list(e[(i + 1) % 4])) for i in range(4)])


def test_a_dos_aguas_con_un_trozo_plano():
    c = 0.8; h = lambda x, y: np.minimum(np.minimum(1.1 + c * y, 1.1 + c * (4 - y)), 2.4); q = np.hypot(c, 1)
    def n(x, y): a, b = 1.1 + c * y, 1.1 + c * (4 - y); return np.where((np.minimum(a, b) > 2.4)[:, None], [[0, 0, -1.0]], np.where((a < b)[:, None], [[0, c / q, -1 / q]], [[0, -c / q, -1 / q]]))
    X, N = nube(h, n); e, t = escena(), T(); assert bu.poner(t, e, X, N), t.l; ti = e["techo_inclinado"]; assert abs(ti["alto"] - 2.42) < 0.06 and sorted(round(p["grados"]) for p in ti["planos"]) [0] <= 2 and len(ti["planos"]) == 3
    for x, y in ((1.0, 0.3), (2.5, 0.8), (3.3, 2.0), (4.0, 3.5), (0.2, 3.9)): assert abs(bu.alto_en(ti, x, y) - float(h(np.array([x]), np.array([y]))[0])) < 0.06, (x, y, bu.alto_en(ti, x, y))
    assert bu.alto_en(ti, 7.0, 1.0) is None and all(-0.01 < v[0] < 5.06 for v in ti["vs"])


def test_un_agua_hasta_arriba():
    c = 0.4; q = np.hypot(c, 1); X, N = nube(lambda x, y: 2.6 + c * x * 0.7, lambda x, y: np.tile([c * 0.7 / np.hypot(c * .7, 1), 0, -1 / np.hypot(c * .7, 1)], (len(x), 1))); e = escena(H=2.6); assert bu.poner(T(), e, X, N); ti = e["techo_inclinado"]; assert abs(ti["alto"] - (2.6 + c * 5 * 0.7)) < 0.1 and abs(bu.alto_en(ti, 2.5, 2.0) - (2.6 + c * 2.5 * 0.7)) < 0.05


def test_el_plano_se_queda_plano():
    X, N = nube(lambda x, y: 0 * x + 2.5, lambda x, y: np.tile([0, 0, -1.0], (len(x), 1))); e = escena(H=2.5); assert not bu.poner(T(), e, X, N) and "techo_inclinado" not in e


def test_la_raya_entre_dos_aguas_no_hace_dientes():
    """dos aguas y un trozo plano arriba: donde se juntan, la malla es continua (sin paños de pie) aunque el reparto por casillas sea a ojo"""
    P = [dict(n=np.array([0, 0.6, -0.8]), d=-0.8), dict(n=np.array([0, -0.6, -0.8]), d=-0.8 - 0.6 * 4), dict(n=np.array([0, 0, -1.0]), d=-2.2)]; z = [bu.altura(p, 0.0, 1.0) for p in P]
    ny, nx = 80, 60; gy = (np.arange(ny) + 0.5) * 0.05; r = np.random.default_rng(0); Z = np.array([[float(bu.altura(p, 0.0, y)) for y in gy] for p in P]); et = np.repeat(Z.argmin(0)[:, None], nx, 1); lim = np.flatnonzero(np.diff(Z.argmin(0)))
    for l in lim:
        for i in range(nx): et[l - 1:l + 3, i] = r.choice([et[l - 3, i], et[l + 4, i]], 4)      # dientes al azar en la raya
    V, F, M = bu.malla(P, et, 0.0, 0.0); V = np.array(V); pie = [f for f in F if np.ptp(V[f][:, 0]) < 1e-6 or np.ptp(V[f][:, 1]) < 1e-6]; assert not pie, len(pie)
    area = sum(0.5 * abs(np.dot(V[f][:, 0], np.roll(V[f][:, 1], 1)) - np.dot(V[f][:, 1], np.roll(V[f][:, 0], 1))) for f in F); assert abs(area - 12.0) < 0.02      # tapa toda la planta, sin huecos ni dobles
    for f, k in zip(F, M): c = V[f].mean(0); assert abs(c[2] - Z[:, min(79, int(c[1] / 0.05))].min()) < 0.05


def test_un_salto_de_verdad_sigue_teniendo_su_pano():
    P = [dict(n=np.array([0, 0, -1.0]), d=-2.4), dict(n=np.array([0, 0, -1.0]), d=-2.9)]; et = np.zeros((40, 40), int); et[:, 20:] = 1; V, F, M = bu.malla(P, et, 0.0, 0.0); V = np.array(V); assert sum(np.ptp(V[f][:, 0]) < 1e-6 for f in F) >= 1
