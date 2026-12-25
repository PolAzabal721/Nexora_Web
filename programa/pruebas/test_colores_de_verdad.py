# (25 dic) El color y el material de verdad: la pared junto a lo blanco, la mesa que brilla, las patas de cerca, el armazón de las sillas y el mueble del rincón
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import geometria as g, mesas, pared_blanco, patas_cerca, sillas
from test_menudo import camara, W, H


class T:
    def __init__(self): self.dicho = []
    def log(self, m): self.dicho.append(m)


def test_una_mesa_encerada_no_es_de_cristal():
    o = dict(caja=dict(cx=0.0, cy=0.0, sx=1.8, sy=1.1, yaw=0.3, z0=0.0, z1=0.75)); r = np.random.default_rng(0); c, s = math.cos(0.3), math.sin(0.3); q = np.c_[r.uniform(-.9, .9, 6000), r.uniform(-.55, .55, 6000)]; X = np.c_[c * q[:, 0] - s * q[:, 1], s * q[:, 0] + c * q[:, 1], np.full(6000, 0.75) + r.normal(0, 0.006, 6000)]
    v, n = mesas.tapa_vista(o, X); assert v > 0.9 and n > 5000; v, n = mesas.tapa_vista(o, X[:90]); assert v < 0.3


def _habitacion(pared, blanco, luz=(1.0, 0.86, 0.62), n=12):
    """una pared pintada con un radiador blanco, vista con luz de bombilla"""
    esc = dict(medidas=dict(alto=2.5, caja=dict(x0=-2, x1=2, y0=-2, y1=1)), objetos=[dict(tipo="radiador", caja=dict(cx=0.0, cy=0.95, sx=1.0, sy=0.10, yaw=0.0, z0=0.15, z1=0.75))], paredes=[dict(nombre="pared_n", a=[-2, 1.0], b=[2, 1.0], color_liso=[157, 157, 125], ventanas=[], puertas=[], vanos=[], cuadros=[], chimeneas=[])]); cams = []
    for i in range(n):
        c = camara((-0.9 + 1.8 * i / (n - 1), -1.3, 1.4), (0, 1.0, 0.9), i); yy, xx = np.mgrid[:H, :W]; d = np.stack([(xx + .5 - c.cx) / c.fx, (yy + .5 - c.cy) / c.fy, np.ones(xx.shape)], -1) @ np.asarray(c.R); t = (1.0 - c.C[1]) / np.where(np.abs(d[..., 1]) < 1e-6, 1e-6, d[..., 1]); P = c.C + d * t[..., None]; tr = (0.90 - c.C[1]) / np.where(np.abs(d[..., 1]) < 1e-6, 1e-6, d[..., 1]); Q = c.C + d * tr[..., None]; ra = (np.abs(Q[..., 0]) < 0.5) & (Q[..., 2] > 0.15) & (Q[..., 2] < 0.75); ok = (t > 0) & (P[..., 2] > 0) & (P[..., 2] < 2.5)
        re = np.where(ra[..., None], pared_blanco.lineal(blanco), pared_blanco.lineal(pared)) * np.array(luz) * (0.55 + 0.05 * i); im = np.where((ok | ra)[..., None], pared_blanco.srgb(re), 0).astype(np.uint8); D = np.where(ra, tr, np.where(ok, t, 0)).astype(np.float32); c.imagen = lambda im=im: im; c.profundidad = lambda D=D: D; cams.append(c)
    return esc, cams


def test_la_pared_verde_sale_verde_con_luz_de_bombilla():
    esc, cams = _habitacion((90, 116, 92), (231, 231, 231)); t = T(); assert pared_blanco.aplicar(t, esc, cams) == 1, t.dicho; c = esc["paredes"][0]["color_liso"]; assert np.abs(np.array(c) - (90, 116, 92)).max() < 9, (c, t.dicho)


def test_si_ya_estaba_bien_no_se_toca():
    esc, cams = _habitacion((226, 222, 214), (231, 231, 231)); esc["paredes"][0]["color_liso"] = [226, 220, 212]; assert pared_blanco.aplicar(T(), esc, cams) == 0


def test_las_sillas_pintadas_se_ven_por_encima_de_la_mesa():
    r = np.random.default_rng(1); mesa = dict(tipo="mesa", caja=dict(cx=0.0, cy=0.0, sx=1.8, sy=0.9, yaw=0.0, z0=0.0, z1=0.76)); S = [dict(id=i, tipo="silla", nombre=f"silla {i}", estilo="madera", _juego=0, patas_que="blancas", color=[213, 136, 76], caja=dict(cx=x, cy=0.7, sx=0.45, sy=0.45, yaw=0.0, z0=0.0, z1=0.95)) for i, x in enumerate((-0.5, 0.5))]; X, C = [], []
    for o in S:
        b = o["caja"]; n = 700; X.append(np.c_[r.uniform(b["cx"] - .2, b["cx"] + .2, n), np.full(n, b["cy"] + .2), r.uniform(0.80, 0.94, n)]); C.append(np.clip(r.normal((186, 200, 188), 8, (n, 3)), 0, 255)); X.append(np.c_[r.uniform(b["cx"] - .2, b["cx"] + .2, 3 * n), r.uniform(.5, .9, 3 * n), r.uniform(0.40, 0.76, 3 * n)]); C.append(np.clip(r.normal((205, 130, 70), 8, (3 * n, 3)), 0, 255))      # abajo, la mesa de pino
    assert sillas.color_de_la_madera(T(), [mesa] + S, np.concatenate(X), np.concatenate(C)) == 2; assert all(o.get("lacada") and o["color"][1] > 185 and max(o["color"]) - min(o["color"]) < 30 for o in S), [o["color"] for o in S]


def test_las_de_caoba_siguen_siendo_de_madera():
    r = np.random.default_rng(1); o = dict(id=1, tipo="silla", nombre="silla", estilo="clasica", color=[140, 53, 51], color_patas=[120, 56, 35], caja=dict(cx=0.0, cy=0.7, sx=0.45, sy=0.45, yaw=0.0, z0=0.0, z1=0.95)); X = np.c_[r.uniform(-.2, .2, 900), np.full(900, .9), r.uniform(.7, .94, 900)]; C = np.clip(r.normal((84, 50, 32), 7, (900, 3)), 0, 255); sillas.color_de_la_madera(T(), [o], X, C); assert not o.get("lacada") and abs(o["color_patas"][0] - 84) < 6 and o["color"] == [140, 53, 51]      # el asiento tapizado no cambia


def test_donde_estan_las_patas():
    r = np.random.default_rng(2); o = dict(caja=dict(cx=1.0, cy=2.0, sx=1.4, sy=0.8, yaw=0.5, z0=0.0, z1=0.75)); c, s = math.cos(.5), math.sin(.5); P = [(sx * .64, sy * .34) for sx in (-1, 1) for sy in (-1, 1)]; X = np.concatenate([np.c_[1 + c * x - s * y + r.normal(0, .012, 120), 2 + s * x + c * y + r.normal(0, .012, 120), r.uniform(.02, .7, 120)] for x, y in P]); D = patas_cerca.donde(o, X); assert len(D) == 4; assert all(min(math.hypot(a - (1 + c * x - s * y), b - (2 + s * x + c * y)) for x, y in P) < 0.03 for a, b in D)


def test_el_mueble_del_rincon_es_de_la_pared_de_detras():
    import cocina
    paredes = [dict(nombre="pared_o2", a=[-1.41, 0.21], b=[-1.41, 1.76]), dict(nombre="pared_n", a=[-1.41, 1.76], b=[1.25, 1.76])]; o = dict(tipo="armario", caja=dict(cx=-1.02, cy=1.45, sx=0.61, sy=0.78, yaw=math.pi / 2, z0=0.0, z1=0.87))
    assert not cocina.es_suya(o, paredes[0], paredes, None, frente="x0") and cocina.es_suya(o, paredes[1], paredes, None, frente="x0"); assert cocina.es_suya(o, paredes[0], paredes, None, frente="y0")
