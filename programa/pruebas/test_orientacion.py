import math, numpy as np
import orientacion as ori


def _mira(a, n=1.5):
    """rumbos de un mueble que en las fotos se ve mirando hacia a (grados)"""
    A = np.arange(0, 360, ori.PASO); d = np.abs((A - a + 180) % 360 - 180); return dict(v=[float(x) for x in np.where(d <= 25, n, -0.8)], n=5)


def _dif(a, b): return abs((math.degrees(a - b) + 180) % 360 - 180)


def _silla(cx, cy, yaw, **k): b = dict(cx=cx, cy=cy, sx=0.45, sy=0.45, yaw=yaw, z0=0.0, z1=0.9); return dict(id=k.pop("id", 1), tipo="silla", caja=dict(b), caja_vista=dict(k.pop("vista", b)), **k)


MESA = dict(id=9, tipo="mesa", caja=dict(cx=0.0, cy=0.0, sx=1.6, sy=0.9, yaw=0.0, z0=0.0, z1=0.75))


class T:
    def __init__(s): s.L = []
    def log(s, x): s.L.append(x)


def test_cada_foto_se_pasa_al_mundo():
    # dos fotos desde sitios distintos: en una se le ve de frente y en la otra por un lado; las dos dicen lo mismo
    P = [np.full(360, 1e-4), np.full(360, 1e-4)]; P[0][0] = 1; P[1][90] = 1
    v = ori.al_mundo([p / p.sum() for p in P], [math.radians(30), math.radians(120)]); a, _ = ori.rumbo(v); assert _dif(a, math.radians(30)) < 6


def test_apoyo_entre_dos_rumbos():
    v = np.zeros(72); v[0] = 1; assert abs(ori.apoyo(v, math.radians(2.5)) - 0.5) < 1e-6 and abs(ori.apoyo(v, math.radians(357.5)) - 0.5) < 1e-6


def test_la_isla_mira_a_la_cocina_y_no_a_la_pared_mas_lejana():
    b = dict(cx=0.0, cy=0.0, sx=1.2, sy=0.7, yaw=0.0, z0=0.0, z1=0.9); pared = lambda p: min(1.5 + p[0], 3.0 - p[0], 2.0 + p[1], 2.5 - p[1])      # suelta en medio de la sala
    assert ori.cara(b, pared, _mira(90)["v"])[0] == "y1" and ori.cara(b, pared, _mira(270)["v"])[0] == "y0"


def test_un_armario_pegado_a_la_pared_no_se_gira_por_poco():
    b = dict(cx=0.0, cy=0.3, sx=1.2, sy=0.6, yaw=0.0, z0=0.0, z1=2.0); pared = lambda p: max(0.0, p[1])      # la pared está en y = 0, detrás
    assert ori.cara(b, pared, np.zeros(72))[0] == "y1" and ori.cara(b, pared, _mira(0, 0.4)["v"])[0] == "y1"


def test_silla_de_la_mesa_se_queda_mirandola():
    o = _silla(0.4, -0.55, math.pi, rumbos=_mira(80)); t = T(); ori.sillas_de_verdad(t, [o, MESA], [MESA]); assert o["caja"]["yaw"] == math.pi      # mira hacia +y, a la mesa; las fotos dicen casi lo mismo


def test_silla_girada_de_verdad_se_gira():
    o = _silla(0.4, -0.7, math.pi, rumbos=_mira(270)); t = T(); m, g_ = ori.sillas_de_verdad(t, [o, MESA], [MESA]); assert g_ == 1 and _dif(o["caja"]["yaw"] - math.pi / 2, math.radians(270)) < 10


def test_silla_bien_medida_vuelve_a_su_sitio_sin_meterse_en_la_mesa():
    v = dict(cx=0.55, cy=-0.95, sx=0.45, sy=0.45, yaw=0.0, z0=0.0, z1=0.9); o = _silla(0.0, -0.55, math.pi, vista=v, levantado=5, levantado_acuerdo=0.7); ori.sillas_de_verdad(T(), [o, MESA], [MESA]); assert (o["caja"]["cx"], o["caja"]["cy"]) == (0.55, -0.95)
    v = dict(v, cy=-0.3); o = _silla(0.0, -0.55, math.pi, vista=v, levantado=5, levantado_acuerdo=0.7); ori.sillas_de_verdad(T(), [o, MESA], [MESA]); assert o["caja"]["cy"] < -0.5
    o = _silla(0.0, -0.55, math.pi, vista=dict(v, cy=-0.95), levantado=1); ori.sillas_de_verdad(T(), [o, MESA], [MESA]); assert o["caja"]["cx"] == 0.0      # medida con una foto: como estaba


def test_silueta_solo_lo_del_mueble():
    import geometria as g
    c = g.Camara(dict(R=[[1, 0, 0], [0, 0, -1], [0, 1, 0]], t=[0, 1.0, 0], C=[0, 0, 1.0], w=400, h=300, fx=300, fy=300, cx=200, cy=150, dist=[0, 0, 0, 0], nombre="x"), "")
    D = np.full((300, 400), 4.0, np.float32); D[100:250, 150:250] = 2.0; c._prof = D      # algo a 2 m delante de una pared a 4 m
    b = dict(cx=0.0, cy=2.2, sx=1.0, sy=0.6, yaw=0.0, z0=0.0, z1=1.4); m = ori.silueta(c, b, (100, 50, 300, 280)); f = 160 / 230; h, w = m.shape
    assert m[int(100 * f), int(100 * f)] and not m[int(100 * f), int(20 * f)] and not m[5, w // 2]


def test_sofa_del_reves_se_da_la_vuelta():
    import sofas
    o = dict(id=1, tipo="sofa", nombre="sofá", respaldo=1, caja=dict(cx=0.0, cy=0.0, sx=2.0, sy=0.9, yaw=0.0, z0=0.0, z1=0.85), rumbos=_mira(90)); sofas.segun_fotos(T(), o, np.zeros((0, 3))); assert o["respaldo"] == -1      # mira hacia +y: el respaldo, en −y
    o = dict(id=1, tipo="sillon", nombre="sillón", respaldo=1, caja=dict(cx=0.0, cy=0.0, sx=0.85, sy=0.8, yaw=0.0, z0=0.0, z1=0.85), rumbos=_mira(0)); sofas.segun_fotos(T(), o, np.zeros((0, 3))); assert _dif(o["caja"]["yaw"] - math.pi / 2, 0.0) < 1 and o["caja"]["sx"] == 0.8 and o["respaldo"] == 1
