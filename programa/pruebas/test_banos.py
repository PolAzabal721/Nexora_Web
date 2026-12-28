"""(25 dic) El baño: por dónde se mira cada pieza, en qué lado tiene la pared y el rincón de la ducha de cristales"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from PIL import Image
import banos

PA = [dict(nombre=str(i), a=list(a), b=list(b)) for i, (a, b) in enumerate((((0, 0), (0, 2.0)), ((0, 2.0), (2.4, 2.0)), ((2.4, 2.0), (2.4, 0)), ((2.4, 0), (0, 0))))]      # 2,4 × 2,0 m, en sentido horario (la habitación, a la derecha de cada pared)


class T:
    def __init__(s): s.l = []
    def log(s, m): s.l.append(m)
    def ruta(s, *a): return "/tmp/" + "_".join(a)


def _banera(**k): return dict(id=1, tipo="banera", color=[235, 235, 232], caja=dict(dict(cx=2.02, cy=1.0, sx=0.72, sy=1.7, yaw=0.0, z0=0.0, z1=0.56), **k))


def test_la_banera_se_mira_por_el_lado_que_no_tiene_pared():
    o = _banera(); fr, D = banos.frente_de(o, PA); assert fr == "x0" and D["x1"] < 0.03 and D["x0"] > 1.5 and D["y0"] < 0.2 and D["y1"] < 0.2
    c, ex, ey, W, F = banos.marco(o, fr); assert abs(W - 0.85) < 1e-6 and abs(F - 0.36) < 1e-6 and ey @ [1, 0] > 0.99 and abs(abs(ex @ [0, 1]) - 1) < 1e-6      # la pared, detrás
    assert banos.frente_de(_banera(cx=0.40), PA)[0] == "x1"


def test_el_plano_de_delante():
    o = _banera(); b = banos.delante(o, "x0", 0.5, 1.9); assert abs(b["cx"] - (2.02 - 0.36)) < 1e-6 and abs(b["sx"] - 1.7) < 1e-6 and abs(abs(math.sin(b["yaw"])) - 1) < 1e-6


def test_rincones_y_medidas():
    E = banos.esquinas_libres(PA); assert len(E) == 4
    for v, e, f, L, M in E: p = v + 0.3 * e + 0.3 * f; assert 0 < p[0] < 2.4 and 0 < p[1] < 2.0      # hacia dentro
    K = banos.candidatas_ducha(dict(paredes=PA, objetos=[_banera()])); assert K and all(not (k["c"][0] > 1.8) for k in K)      # donde está la bañera no cabe


class _Cam:
    w, h, fx, fy, cx, cy, d, nombre = 640, 480, 420.0, 420.0, 320.0, 240.0, dict(escala=1.0), "x.png"

    def __init__(s, C, mira):
        s.C = np.array(C, float); f = np.array(mira, float) - s.C; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); s.R = np.array([r, np.cross(f, r), f]); s.t = -s.R @ s.C; s.dir_fotos = s.dir_crudas = "/tmp"

    def proyectar(s, X): q = np.asarray(X, float) @ s.R.T + s.t; z = np.maximum(q[:, 2], 1e-6); return s.fx * q[:, 0] / z + s.cx, s.fy * q[:, 1] / z + s.cy, q[:, 2]

    def libre(s): pass


def test_la_ducha_de_cristales_en_su_rincon(monkeypatch):
    Image.new("RGB", (640, 480), (200, 200, 200)).save("/tmp/x.png"); ver = dict(cx=0.45, cy=1.55, sx=0.90, sy=0.90); cams = [_Cam((1.9, 0.3, 1.5), (0.4, 1.6, 0.9)), _Cam((2.0, 0.8, 1.4), (0.4, 1.6, 0.9)), _Cam((1.5, 0.2, 1.6), (0.5, 1.6, 0.9))]; vez = [0]
    P = np.array([[ver["cx"] + a * 0.45, ver["cy"] + b * 0.45, z] for a in (-1, 1) for b in (-1, 1) for z in (0.0, 1.95)])
    def det(f, textos): c = cams[vez[0] % 3]; vez[0] += 1; u, v, _ = c.proyectar(P); a, b, x, y = max(0, u.min()) / 640, min(640, u.max()) / 640, max(0, v.min()) / 480, min(480, v.max()) / 480; return [("glass shower enclosure", 0.6, a, b, 1 - y, 1 - x)]
    monkeypatch.setattr(banos.ve, "giro", lambda c: 0); monkeypatch.setattr(banos.ve, "girar_caja", lambda q, w, h, k: q); monkeypatch.setattr(banos, "_notas", lambda F, Q: dict(ducha=0.9, otra=0.05, no=0.05))
    t = T(); o = banos.buscar_ducha(t, dict(paredes=PA, objetos=[dict(id=5, tipo="inodoro", caja=dict(cx=1.6, cy=1.7, sx=0.38, sy=0.68, yaw=0.0, z0=0, z1=0.8))]), cams, det); assert o, t.l
    b = o["caja"]; assert math.hypot(b["cx"] - 0.45, b["cy"] - 1.55) < 0.12 and abs(b["sx"] - 0.9) < 0.15 and abs(b["sy"] - 0.9) < 0.15 and o["estilo"] == "ducha" and len(o["lados"]) == 1, (b, t.l)
    c, ex, ey, W, F = banos.marco(o); de = c - ey * (F + 0.2); la = c + ex * o["lados"][0] * (W + 0.2); assert 0 < de[0] < 2.4 and 0 < de[1] < 2.0 and 0 < la[0] < 2.4 and 0 < la[1] < 2.0      # los cristales, por los lados que dan a la habitación


def test_clase_de_lavabo(monkeypatch):
    N = iter([dict(pedestal=.3, colgado=.7, mueble=0), dict(pedestal=.75, colgado=.2, mueble=.05), dict(pedestal=.75, colgado=.2, mueble=.05), dict(pedestal=.5, colgado=.49, mueble=.01)]); monkeypatch.setattr(banos, "_notas", lambda F, Q: next(N)); assert banos.clase_lavabo([1], 1200)[0] == "pedestal"
    N = iter([dict(pedestal=0, colgado=.9, mueble=0), dict(pedestal=.5, colgado=.45, mueble=.05), dict(pedestal=.64, colgado=.3, mueble=.05), dict(pedestal=.1, colgado=.88, mueble=.01)]); k = banos.clase_lavabo([1], 5); assert k[0] == "colgado" and k[1]


def test_el_faldon_blanco_en_penumbra_es_blanco():
    assert min(banos.al_blanco([164, 165, 155], [172, 171, 164])) > 215 and banos.al_blanco([90, 60, 40], [230, 230, 228])[2] < 60


def test_tapa_del_inodoro():
    import banos
    assert banos.tapa_abierta(0.38, 0.60, 0.21) and banos.tapa_abierta(0.64, 0.90, None) and not banos.tapa_abierta(0.35, 0.60, 0.02) and not banos.tapa_abierta(0.44, 0.56, 0.11) and not banos.tapa_abierta(0.41, 0.75, None)


def _taza(abierta):
    r = np.random.default_rng(1); n = 4000; u, v = r.uniform(-.17, .17, n), r.uniform(0.02, 0.46, n); z = np.full(n, 0.43); de = (u / 0.115) ** 2 + ((v - 0.24) / 0.16) ** 2 < 1
    if abierta: z[de] = 0.20
    return np.c_[u, v - 0.34, z + r.normal(0, .006, n)]


def test_hondo_de_la_taza():
    import banos
    o = dict(tipo="inodoro", frente="y0", caja=dict(cx=0, cy=0, sx=.38, sy=.68, yaw=0, z0=0, z1=.8)); assert banos.hondo_taza(_taza(True), o, "y0") > 0.18 and abs(banos.hondo_taza(_taza(False), o, "y0")) < 0.03 and banos.hondo_taza(_taza(True)[:20], o, "y0") is None


class _T:
    def log(s, m): pass


def test_la_loza_tapa_su_mueble():
    import banos
    m = dict(id=2, tipo="mueble_bajo", frente="y0", caja=dict(cx=1.0, cy=2.0, sx=.45, sy=.31, yaw=0, z0=0, z1=.75)); o = dict(id=5, tipo="lavabo", mueble=2, sobre=True, forma_lavabo="redondo", frente="y0", caja=dict(cx=1, cy=1.9, sx=.4, sy=.3, yaw=0, z0=.65, z1=.96)); r = np.random.default_rng(0); X = np.c_[r.uniform(.78, 1.22, 900), r.uniform(1.75, 2.15, 900), 0.86 + r.normal(0, .004, 900)]
    banos.sobre_su_mueble(_T(), dict(objetos=[m, o]), o, X); b = o["caja"]; assert b["sx"] > .45 and b["sy"] > .31 and abs(b["z1"] - .86) < .015 and m["caja"]["z1"] < b["z1"] - 0.08 and abs(b["cy"] + b["sy"] / 2 - (2.0 + .155)) < 1e-6      # pegada a la pared por detrás, y con la barriga por delante


def test_el_mueble_del_lavabo_llega_al_suelo():
    """(26 dic) solo se midió la parte de arriba del mueble: salía como una tabla dentro del seno"""
    m = dict(id=3, tipo="mueble_bajo", frente="y0", caja=dict(cx=0.6, cy=1.77, sx=0.6, sy=0.46, yaw=0.0, z0=0.62, z1=0.84)); o = dict(id=4, tipo="lavabo", mueble=3, forma_lavabo="recto", caja=dict(cx=0.6, cy=1.77, sx=0.58, sy=0.44, yaw=0.0, z0=0.75, z1=0.88)); t = T(); banos.sobre_su_mueble(t, dict(objetos=[m, o]), o, np.zeros((0, 3))); assert m["caja"]["z0"] == 0.0 and m["sin_tapa"] and o["caja"]["z1"] > m["caja"]["z1"]
    m["caja"].update(z0=0.30, z1=0.84); banos.sobre_su_mueble(t, dict(objetos=[m, o]), o, np.zeros((0, 3))); assert m["caja"]["z0"] == 0.30      # uno colgado de verdad se queda colgado
