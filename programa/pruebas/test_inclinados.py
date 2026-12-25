import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import inclinados as inc
import orientacion as ori
import patas


class T:
    def log(self, m): pass


def tapa(b, g, sube="y1", n=4000, r=None):
    """los puntos de la tapa de un mueble, inclinada g grados hacia sube, y sus normales"""
    r = r or np.random.default_rng(0); u = r.uniform(-.5, .5, (n, 2)) * [b["sx"], b["sy"]]; d = u[:, 1] if sube == "y1" else -u[:, 1]; t = math.tan(math.radians(g)); z = b["z1"] - t * b["sy"] / 2 + t * d
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); X = np.column_stack([b["cx"] + c * u[:, 0] - s * u[:, 1], b["cy"] + s * u[:, 0] + c * u[:, 1], z + r.normal(0, .004, n)]); k = 1 if sube == "y1" else -1; nl = np.array([0, -math.sin(math.radians(g)) * k, math.cos(math.radians(g))]); N = np.tile([c * nl[0] - s * nl[1], s * nl[0] + c * nl[1], nl[2]], (n, 1)); return X, N + r.normal(0, .02, (n, 3))


def test_la_tapa_inclinada_se_mide_y_la_plana_no():
    b = dict(cx=1.0, cy=2.0, sx=.57, sy=.54, yaw=1.2, z0=0.0, z1=.66); X, N = tapa(b, 12); r = inc.rampa(X, N, b); assert r and r["sube"] == "y1" and abs(r["grados"] - 12) < 1.5 and r["parte"] > .6, r
    X, N = tapa(b, 14, "y0"); assert inc.rampa(X, N, b)["sube"] == "y0"
    X, N = tapa(b, 0); assert inc.rampa(X, N, b) is None


def test_que_es_lo_dicen_las_fotos_y_la_rampa():
    b = dict(cx=0, cy=0, sx=.6, sy=.5, yaw=0, z0=0, z1=.66); d = lambda **k: {**dict(pupitre=0., secreter=0., mesa=0., comoda=0., otro=0.), **k}; r = dict(grados=9.0, parte=.8, z1=.66)
    assert inc.decidir(d(pupitre=.6), r, b) == "pupitre" and inc.decidir(d(pupitre=.6), None, b) is None and inc.decidir(d(mesa=.9), r, b) is None
    c = dict(b, sx=.84, z1=.96); assert inc.decidir(d(secreter=.7), dict(grados=47., parte=1.0, z1=.96), c) == "secreter" and inc.decidir(d(secreter=.7), dict(grados=8., parte=1.0, z1=.96), c) is None


def respaldo(b): h = max(b["sx"], b["sy"]) / 2; return np.array([b["cx"] - math.sin(b["yaw"]) * h * .85, b["cy"] + math.cos(b["yaw"]) * h * .85])


def test_la_silla_sale_de_dentro_de_la_mesa():
    M = dict(tipo="mesa", nombre="mesa", caja=dict(cx=1.03, cy=1.11, sx=.57, sy=.54, yaw=math.pi / 2, z0=.1, z1=.63)); S = dict(tipo="silla", nombre="silla", caja=dict(cx=.89, cy=1.20, sx=.42, sy=.42, yaw=-.9, z0=0., z1=.5)); pared = lambda p: min(1.35 - p[0], 1.47 - p[1])      # la mesa, en el rincón: detrás y a un lado hay pared
    assert ori.meter_bien(T(), [M, S], pared) == 1; b = S["caja"]; r = respaldo(b); assert r[0] < 1.03 - .27 + .03 and abs(r[1] - b["cy"]) < .02 and S["talla"] < .9 and b["z1"] < .75, (b, r)
    assert ori.meter_bien(T(), [M, S], pared) == 0                            # ya está bien: no se toca
    G = dict(tipo="mesa", nombre="mesa", caja=dict(cx=0., cy=0., sx=1.6, sy=.9, yaw=0., z0=0., z1=.75)); S = dict(tipo="silla", nombre="silla", caja=dict(cx=.2, cy=-.62, sx=.45, sy=.45, yaw=math.pi, z0=0., z1=.9)); a = dict(S["caja"]); assert ori.meter_bien(T(), [G, S], lambda p: 2.0) == 0 and S["caja"] == a      # arrimada, con el respaldo fuera


def test_de_que_lado_esta_lo_dicen_sus_fotos():
    M = dict(tipo="mesa", nombre="mesa", caja=dict(cx=0., cy=0., sx=.7, sy=.6, yaw=0., z0=0., z1=.74)); A = np.radians(np.arange(0, 360, ori.PASO)); S = dict(tipo="silla", nombre="silla", caja=dict(cx=.03, cy=.02, sx=.45, sy=.45, yaw=0.3, z0=0., z1=.85), rumbos=dict(v=[float(max(0, math.cos(a - math.pi / 2))) for a in A], n=4))      # mira hacia +y
    assert ori.meter_bien(T(), [M, S], lambda p: 2.0) == 1; b = S["caja"]; assert b["cy"] < -.1 and respaldo(b)[1] < b["cy"] and "talla" not in S, b


def test_patas_a_la_sombra():
    assert patas.misma_madera([198, 119, 59], [148, 110, 76]) and not patas.misma_madera([198, 119, 59], [60, 40, 24]) and not patas.misma_madera([198, 119, 59], [186, 186, 188]) and not patas.misma_madera([230, 228, 222], [148, 110, 76])


def test_la_tela_a_rayas_de_un_asiento():
    import telas
    r = np.random.default_rng(0); px = 400; x = np.arange(80) / px; L = []
    for k, (paso, fase, luz) in enumerate(((.088, .0, 1.0), (.092, .02, .7), (.085, .05, .85))):
        raya = (np.sin(2 * np.pi * (x + fase) / paso) > .1)[None, :, None]; z = np.where(raya, np.array([196., 120., 104.]), np.array([206., 184., 142.])) * luz * np.linspace(.8, 1.2, 40)[:, None, None]; L.append(np.clip(z + r.normal(0, 4, (40, 80, 3)), 0, 255).astype(np.uint8))      # rosa y crema, casi igual de claras, con distinta luz
    q = telas.rayada(L, px); assert q and abs(q[0] - .088) < .008 and q[1] == 0 and len(q[2]) >= 2, q
    G, c, an, al = telas.muestra_a_rayas([L[k] for k, _ in q[2]], px, [p for _, p in q[2]], q[1]); g = G.astype(float).mean(0); assert abs(an / 4 - q[0]) < .01 and (g[:, 1] / g[:, 0]).max() - (g[:, 1] / g[:, 0]).min() > .2 and G.astype(float).mean((1, 2)).std() < 6      # las rayas siguen y no hay costura a lo ancho
    lisa = [np.clip(np.array([190., 170., 150.]) * k + r.normal(0, 5, (40, 80, 3)), 0, 255).astype(np.uint8) for k in (.7, .9, 1.0, .8)]; assert telas.rayada(lisa, px) is None


def test_una_mesa_no_se_queda_metida_en_la_pared():
    import etapa_escena as ee
    M = [[0., 0., 4., 0.], [4., 0., 4., 3.], [4., 3., 0., 3.], [0., 3., 0., 0.]]; M = [[c, d, a, b] for a, b, c, d in M]      # cuarto de 4 × 3 m
    o = dict(tipo="mesa", nombre="mesa", caja=dict(cx=3.85, cy=1.5, sx=.57, sy=.54, yaw=0., z0=0., z1=.7)); g = dict(tipo="mesa", nombre="otra", caja=dict(cx=4.4, cy=1.5, sx=.6, sy=.6, yaw=0., z0=0., z1=.7)); l = dict(tipo="mesa", nombre="suelta", caja=dict(cx=2., cy=1.5, sx=1., sy=.6, yaw=0., z0=0., z1=.7)); q = dict(l["caja"])
    n = ee.sacar_de_la_pared(T(), [o, g, l], M, ("mesa",), .45); assert n == 1 and abs(o["caja"]["cx"] + .57 / 2 - 4) < .02 and g["caja"]["cx"] == 4.4 and l["caja"] == q, (n, o["caja"])
