"""Lo que falló en el dormitorio 47115379: el armario de espejo que hacía de otra habitación, el cabecero de canales, las patas de las mesillas y los pomos negros."""
import math, os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
import bases, cabeceros, frentes
import espejos_grandes as eg


def _cuarto(espejo, semilla=0):
    """un cuarto de 4 × 3,2 m con muebles; con espejo, lo de delante doblado por y = 1,6 entre x = −1 y 1"""
    r = np.random.default_rng(semilla); u = lambda a, b, n: r.uniform(a, b, n); P = [np.c_[u(-2, 2, 9000), np.full(9000, -1.6), u(0, 2.5, 9000)], np.c_[np.full(8000, -2.0), u(-1.6, 1.6, 8000), u(0, 2.5, 8000)], np.c_[np.full(8000, 2.0), u(-1.6, 1.6, 8000), u(0, 2.5, 8000)]]
    for cx, cy, sx, sy, h in ((-1.2, -0.6, 1.0, 1.6, 0.6), (0.4, -1.2, 0.5, 0.4, 1.1), (0.9, 0.2, 0.6, 0.6, 0.9), (-0.2, 0.7, 0.4, 0.5, 0.45), (0.1, -0.3, 0.3, 0.3, 1.4)):
        for x0, y0, dx, dy in ((cx - sx / 2, cy - sy / 2, sx, 0), (cx - sx / 2, cy + sy / 2, sx, 0), (cx - sx / 2, cy - sy / 2, 0, sy), (cx + sx / 2, cy - sy / 2, 0, sy)): t = u(0, 1, 2600); P.append(np.c_[x0 + dx * t, y0 + dy * t, u(0, h, 2600)])
        P.append(np.c_[u(cx - sx / 2, cx + sx / 2, 2600), u(cy - sy / 2, cy + sy / 2, 2600), np.full(2600, h)])
    X = np.concatenate(P)
    if espejo: V = X.copy(); V[:, 1] = 3.2 - V[:, 1]; V = V[np.abs(V[:, 0]) < 1.1]; X = np.concatenate([X, V])
    X = X + r.normal(0, 0.006, X.shape); return X, np.full((len(X), 3), 150, np.uint8)


def test_el_espejo_se_nota_en_la_nube_y_sin_espejo_no_hay_nada():
    O = np.array([[0.0, 0.0, 1.5], [1.0, -0.5, 1.5]]); X, C = _cuarto(True); S = [q for q in eg.buscar(X, C, 2.5, O) if q["capas"] >= 7 and q["capa"] <= 0.65]
    assert S and S[0]["eje"] == 1 and abs(S[0]["d"] - 1.6) < 0.06 and S[0]["lado"] == -1 and S[0]["u0"] < -0.6 and S[0]["u1"] > 0.6
    X, C = _cuarto(False); assert not [q for q in eg.buscar(X, C, 2.5, O) if q["eje"] == 1 and abs(q["d"] - 1.6) < 0.2 and q["capas"] >= 7]


def test_lo_de_dentro_del_espejo_no_existe_pero_el_armario_si():
    E = [dict(eje=1, d=1.96, lado=-1, u0=-1.8, u1=0.1, z0=0.1, z1=2.1)]; b = lambda cx, cy, sx, sy, z1: dict(cx=cx, cy=cy, sx=sx, sy=sy, yaw=0.0, z0=0.0, z1=z1)
    assert eg.dentro(E, b(-1.86, 2.9, 0.45, 0.5, 0.65)) and not eg.dentro(E, b(-0.8, 2.2, 2.1, 0.55, 2.4)) and not eg.dentro(E, b(-1.8, 0.95, 0.5, 0.45, 0.65))


def test_los_canales_del_cabecero_se_cuentan():
    px = 300; W, H = int(1.6 * px), int(0.4 * px); M = np.full((H, W), 90.0) + np.random.default_rng(0).normal(0, 3, (H, W)); p = 0.158 * px
    for k in range(1, 10): x = int(k * p); M[:, x - 1:x + 1] -= 35
    paso, se = cabeceros.repeticion(M, px); assert abs(paso - 0.158) < 0.004 and se > 0.4
    assert cabeceros.repeticion(np.random.default_rng(1).normal(90, 6, (H, W)), px)[1] < 0.3


def test_el_borde_en_arco():
    px = 300; h, w = 300, 480; y, x = np.mgrid[:h, :w]; M = (h - y) < 90 + 100 * np.sin(np.pi * x / w); c = cabeceros.contorno(M, px, 0.0, w / px); a = np.array([q[1] for q in c]); assert a.argmax() in range(10, 15) and abs(a.max() - 190 / 300) < 0.03 and a[0] < 0.36


def _h(f, n=48): return np.array([f((i + 0.5) / n) for i in range(n)], float)


def test_patas_pies_recortados_y_hasta_el_suelo():
    q = bases.leer(_h(lambda u: 0.0 if min(u, 1 - u) < 0.09 else 0.13), 0.55, 120); assert q["tipo"] == "patas" and abs(q["alto"] - 0.13) < 0.01 and 0.03 < q["pie"] < 0.07
    q = bases.leer(_h(lambda u: 0.0 if min(u, 1 - u) < 0.08 else 0.11 * min(1.0, 0.4 + 5 * (min(u, 1 - u) - 0.08))), 1.2, 90); assert q["tipo"] == "patines" and len(q["perfil"]) > 10 and q["perfil"][0][1] == 0.0 == q["perfil"][-1][1]
    assert bases.leer(_h(lambda u: 0.004), 1.0)["tipo"] == "suelo" and bases.leer(_h(lambda u: 0.004), 1.0, claro=False) is None


def test_lo_que_no_se_ve_claro_no_se_inventa():
    assert bases.leer(_h(lambda u: 0.12), 1.0, 90) is None                    # ni una punta llega al suelo
    assert bases.leer(_h(lambda u: 0.0 if min(u, 1 - u) < 0.09 else 0.13), 0.55, 8) is None      # debajo no cambia el color: es el propio mueble
    assert bases.leer(_h(lambda u: 0.25 * u), 1.0, 90) is None                # un lado no se parece al otro


def test_pomos_negros_blancos_y_de_laton():
    def foto(c, hoja): I = np.full((240, 200, 3), hoja, np.uint8); I[60:72, 94:106] = c; return I
    T = [dict(u=0.25, v=0.6 - 66 / 400, an=0.030, al=0.030)]; f = lambda c, hoja, panel=None: frentes.tono_del_tirador(foto(c, hoja), T, 0.5, 0.6, panel or hoja)[0]
    assert f((30, 32, 32), (190, 188, 180), (230, 228, 220)) == "negro" and f((150, 150, 150), (200, 198, 192)) == "acero" and f((198, 196, 190), (200, 198, 192)) == "igual" and f((190, 150, 80), (200, 198, 192)) == "laton"
