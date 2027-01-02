"""(1 ene 2027) solo vídeo: la nota de las posiciones y la elección de fotogramas"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "banco", "solo_video"))
import posiciones as P


def test_encaja_girado_y_a_otro_tamano_sin_que_manden_los_locos():
    r = np.random.default_rng(0); A = r.normal(size=(60, 3)) * [3, 2, .3]; a = .7; Q = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); B = (A - [1, 2, 3]) @ Q / 2.5; B[:6] += 4
    e, s = P.encajar(B, A); assert abs(s - 2.5) < .01 and np.median(e) < 1e-3 and (e[:6] > 1).all()


def test_escoge_la_menos_movida():
    assert P.escoger([1, 5, 2, 9, 1, 1, 3], 3) == [1, 3, 6]
    i = np.tile([[0, 255], [255, 0]], (20, 20)); assert P.nitidez(i) > P.nitidez(i * .2 + 90)


def test_recorrido(tmp_path):
    f = tmp_path / "t"; f.write_text("1.0 0 0 1.5707963 1 0 0\n2.0 0 0 0 1 2 3\n"); T, C = P.recorrido(f); assert np.allclose(C, [[0, 1, 0], [-1, -2, -3]], atol=1e-5) and T[1] == 2


def test_eje_ida_y_vuelta():
    import preparar as Q, desde_arkit as da
    for a in ([.3, -.2, 1.1], [0, 0, 0], [1, 2, .5]): R = da.rodrigues(np.array(a, float)); assert np.allclose(da.rodrigues(Q.a_eje(R)), R, atol=1e-6)


def test_las_distancias_se_ajustan_a_los_puntos_sin_los_locos():
    import preparar as Q
    r = np.random.default_rng(0); Z = np.full((100, 140), 3.0); uu = np.arange(140) / 140 - .5; D = (Z * 1.2 * np.exp(.1 * uu)).astype(np.float32); u, v = r.random(300), r.random(300); z = np.full(300, 3.0); z[:30] *= 2
    E, a, b, n = Q.ajustar(D, u, v, z); assert n == 300 and a > .1 and b < .01 and np.abs(E / 3 - 1).max() < .02
    assert Q.ajustar(D, u[:5], v[:5], z[:5])[1] is None


def test_los_cantos_fuera():
    import preparar as Q
    D = np.full((20, 20), 3.0); D[:, 10:] = 2.0; m = Q.bordes(D); assert m[:, 9:11].all() and m.sum() == 40


def test_tres_trozos_con_sus_ejes_se_cosen_en_uno():
    """la cámara da una vuelta; cada trozo, girado y a otro tamaño; el modelo de distancias, con los suyos y algo de error"""
    import preparar as Q, desde_arkit as da
    r = np.random.default_rng(3); C = {}; w, h = 64, 48; f = 50.0
    for i in range(0, 120, 2):
        a = i / 120 * 5; c = np.array([2 * np.cos(a), 2 * np.sin(a), 1.4]); R = np.array([[-np.sin(a), np.cos(a), 0], [0, 0, -1], [-np.cos(a), -np.sin(a), 0]]); uv = r.random((60, 2)) * [w, h]; C[i] = dict(R=R, t=-R @ c, uv=uv, z=2 + uv[:, 0] / w)
    gira = lambda: da.rodrigues(r.normal(size=3)); T = [(1.0, np.eye(3), np.zeros(3)), (3.1, gira(), r.normal(size=3)), (.4, gira(), r.normal(size=3))]; M = [Q.mover(T[0], {i: C[i] for i in C if i < 60}), Q.mover(T[1], {i: C[i] for i in C if 60 <= i < 96}), Q.mover(T[2], {i: C[i] for i in C if i >= 96})]
    def mirar(J):
        Y = Q.mover((r.uniform(.5, 2), gira(), r.normal(size=3)), {i: C[i] for i in J}); k = Y[J[0]]["z"][0] / C[J[0]]["z"][0]; E = [np.vstack([np.c_[Y[i]["R"], Y[i]["t"]], [0, 0, 0, 1]]) for i in J]; return E, [np.tile(k * (2 + (np.arange(w) + .5) / w), (h, 1)) for _ in J]
    X, n = Q.coser(M, (w, h), mirar); assert n == 3 and len(X) == len(C)
    I = sorted(C); e, s = P.encajar(np.array([-X[i]["R"].T @ X[i]["t"] for i in I]), np.array([-C[i]["R"].T @ C[i]["t"] for i in I])); assert np.median(e) < .02 and e.max() < .08
    assert np.abs(X[118]["z"] / C[118]["z"] - 1).max() < .03


def test_las_normales_vacias_no_hacen_de_vertical():
    import etapa_medidas as em, desde_arkit as da
    r = np.random.default_rng(0); n = 4000; P_ = np.c_[r.random((n, 2)) * 4, np.zeros(n)]; N = np.tile([0, 0, 1.0], (n, 1)); N[::9] = 0; w = n // 3; P_[:w] = np.c_[r.random(w) * 4, np.zeros(w), r.random(w) * 2.4]; N[:w] = [0, 1, 0]; N[:w:9] = 0
    im = [dict(R=np.array([[-np.sin(a), np.cos(a), 0], [0, 0, -1], [-np.cos(a), -np.sin(a), 0]]), C=np.array([2, 2, 1.4])) for a in np.linspace(0, 5, 30)]; assert em.vertical(P_, N, im)[2] > .99
    v = np.ones((5, 5), bool); v[2, 2] = False; assert da.entero(v).sum() == 20


def test_se_une_por_los_puntos_y_no_con_un_papel_que_se_repite():
    import unir as U, desde_arkit as da
    r = np.random.default_rng(1); X = r.random((200, 3)) * [4, 3, 2.5]; Q = da.rodrigues(np.array([.4, -1, .2])); B = (X - [1, 2, 0]) @ Q / 1.7 + r.normal(0, .002, X.shape); B[:90] = r.random((90, 3)) * 3; par = np.arange(200) % 8; tol = np.full(200, .05)
    T, m = U.consenso(X, B, par, tol); assert abs(T[0] - 1.7) < .02 and m[90:].mean() > .9 and m[:90].mean() < .1
    R_ = np.where(np.arange(200)[:, None] % 2, X + [.8, 0, 0], X); assert U.consenso(R_, (X - [1, 2, 0]) @ Q / 1.7, np.arange(200) // 10 * 2 + np.arange(200) % 2, tol) is None
    assert U.consenso(X[:20], X[:20], par[:20], tol[:20]) is None


def test_el_bulto_que_es_pared_se_vuelve_tabique():
    import sin_dueno as s
    r = np.random.default_rng(0); H = 2.34; n = 900; A = np.c_[-1.3 + r.random(n) * .9, r.normal(-.4, .01, n), .2 + r.random(n) * 1.95]; B = np.c_[r.normal(-1.3, .01, n), -.4 - r.random(n) * .7, .2 + r.random(n) * 1.95]; C = [[0, 2, 1.4], [-2, 2, 1.4], [-2.5, 1, 1.4]]
    T = s.tabiques(np.r_[A, B], H, C); assert len(T) == 2 and all(t["z0"] == 0 and t["z1"] == H for t in T)
    a = min(T, key=lambda t: abs(math.sin(t["yaw"]))); assert abs(a["cy"] + .44) < .02 and abs(a["sx"] - .87) < .06
    assert not s.tabiques(A[A[:, 2] < 1.1], H, C) and not s.tabiques(A, H, C, [([-3, -.3], [2, -.3])]) and len(s.tabiques(A, H, C, [([-3, 1.5], [2, 1.5])])) == 1


def test_el_tabique_pegado_a_la_nevera_se_mide_con_todos_los_puntos():
    """(2 ene) 42444474: la nevera se llevaba los puntos que tenía a 13 cm y del bloque quedaba una esquina"""
    import sin_dueno as s
    r = np.random.default_rng(0); H = 2.34; n = 2500; A = np.c_[-2 + r.random(n) * .9, r.normal(-.4, .01, n), .2 + r.random(n) * 1.95]; C = [[0, 2, 1.4], [-2, 2, 1.4]]; X = A[(A[:, 0] > -1.4) & (A[:, 2] > 1.5)]
    assert not s.tabiques(X, H, C); T = s.tabiques(X, H, C, todo=A); assert len(T) == 1 and abs(T[0]["sx"] - .9) < .06 and abs(T[0]["cx"] + 1.55) < .04


def test_un_trozo_a_kilometros_no_se_pega():
    import preparar as Q
    X = {i: dict(R=np.eye(3), t=np.array([-.1 * i, 0, 0]), uv=np.zeros((3, 2)), z=np.array([2, 2.5, 3.0])) for i in range(12)}
    assert Q.creible((1.2, np.eye(3), np.array([3.0, 0, 0])), X, X) and not Q.creible((900.0, np.eye(3), np.zeros(3)), X, X) and not Q.creible((1.0, np.eye(3), np.array([2000.0, 0, 0])), X, X)


def test_el_tabique_que_no_se_ve_hasta_el_techo():
    import sin_dueno as s
    r = np.random.default_rng(0); H = 2.34; n = 3000; A = np.c_[-2.6 + r.random(n) * 1.4, r.normal(-.4, .01, n), .41 + r.random(n) * 1.42]; C = [[0, 2, 1.4], [-2, 2, 1.4]]
    T = s.tabiques(A, H, C, todo=A); assert len(T) == 1 and T[0]["z1"] == H and 1.75 < T[0]["visto"] < 1.84 and not s.tabiques(A[A[:, 2] < 1.3], H, C, todo=A[A[:, 2] < 1.3])


def test_los_cortes_se_miran_enteros():
    import preparar as Q
    C = Q.cortes([list(range(0, 300, 3)), list(range(330, 600, 3))], 600); assert C[0] == 297 - 18 and C[-1] == 330 + 18 and len(C) == C[-1] - C[0] + 1
    assert Q.cortes([list(range(0, 600, 3))], 600) == [] and len(Q.cortes([list(range(0, 300, 3)), list(range(330, 600, 3))], 600, tope=20)) == 0


def test_las_fotos_disparadas_fuera():
    import preparar as Q
    X = lambda x: dict(R=np.eye(3), t=-np.array(x, float), uv=np.zeros((3, 2)), z=np.array([2.0, 2, 2])); L = {i: X([.03 * i, 0, 1.4]) for i in range(60)}; assert Q.saltos(L) == []
    M = {**L, **{i: X([25 + .03 * i, 0, 1.4]) for i in range(30, 38)}}; assert sorted(Q.saltos(M)) == list(range(30, 38)) and Q.saltos({**L, 20: X([.9, .2, 1.4])}) == []


def test_la_pared_sigue_detras_de_la_nevera():
    import sin_dueno as s
    P_ = [dict(nombre="n2", a=[-3.17, -.48], b=[-2.2, -.48]), dict(nombre="o", a=[-2.2, -.48], b=[-2.2, 4.5])]; m = lambda cx, sx, z1: dict(tipo="armario", caja=dict(cx=cx, cy=-.78, sx=sx, sy=.6, yaw=0.0, z0=0.0, z1=z1))
    S = s.sigue_detras(P_, [m(-2.28, .8, .88), m(-1.56, .61, 2.06)]); assert len(S) == 1 and S[0][0]["nombre"] == "n2" and abs(S[0][2][0] + 1.255) < .01 and S[0][3][1] > .9
    assert not s.sigue_detras(P_, [m(-2.28, .8, .88), m(-1.56, .61, .9)]) and not s.sigue_detras(P_, [m(-1.0, .61, 2.06)])
