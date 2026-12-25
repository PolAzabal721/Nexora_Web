"""(25 dic) Sillas pintadas: su color sin el de la luz, y el asiento aparte."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import sillas


def test_menta_vista_con_luz_calida():
    L = np.array([1.12, 0.97, 0.83]); c = sillas.pintura_con_luz([217, 228, 215], L); assert c[1] > c[0] + 10 and c[1] > c[2] + 2 and min(c) > 190      # verde menta, ni gris ni azul
    r = np.random.default_rng(0); A = np.r_[np.tile([188, 186, 168], (300, 1)), np.tile([218, 230, 216], (200, 1))] + r.normal(0, 3, (500, 3)); k = sillas.color_a_la_luz([A, None], [194, 194, 179]); assert abs(k[1] - 230) < 4 and k[1] > k[0] + 8


def test_blanca_se_queda_blanca():
    L = np.array([1.05, 0.99, 0.94]); c = sillas.pintura_con_luz([208, 205, 201], L); assert max(c) - min(c) <= 6


def nube(b, c_as, c_ar, n=200, z=0.45, r=None):
    r = r or np.random.default_rng(1); p = np.c_[b["cx"] + r.uniform(-.1, .1, n), b["cy"] + r.uniform(-.1, .1, n), z + r.normal(0, .01, n)]; q = np.c_[b["cx"] + r.uniform(-.2, .2, n), b["cy"] + r.uniform(.17, .2, n), r.uniform(.8, .95, n)]; return np.r_[p, q], np.r_[np.tile(c_as, (n, 1)), np.tile(c_ar, (n, 1))].astype(float)


def silla(i, x, y, **k): return dict(id=i, tipo="silla", nombre=f"silla {i}", estilo="madera", color=[200, 200, 190], caja=dict(cx=x, cy=y, sx=.45, sy=.45, yaw=0.0, z0=0.0, z1=0.95), **k)


def test_asiento_de_pino_en_silla_pintada():
    a, b = silla(1, 0, 0, lacada=True, _juego=1, color_patas=[194, 194, 179]), silla(2, 2, 0, lacada=True, _juego=1, color_patas=[194, 194, 179]); m = dict(id=3, tipo="mesa", caja=dict(cx=2, cy=.1, sx=1.2, sy=.9, yaw=0, z0=0, z1=.75)); X1, C1 = nube(a["caja"], [210, 166, 122], [194, 194, 179]); X2, C2 = nube(b["caja"], [90, 60, 30], [194, 194, 179])
    R = sillas.asiento_aparte([a, b, m], np.r_[X1, X2], np.r_[C1, C2]); assert R[1][1] == "madera" and a["color_asiento"] == [210, 166, 122] == b["color_asiento"]      # la que está debajo de la mesa no opina


def test_de_madera_entera_no_se_toca_y_la_tapizada_si():
    a = silla(1, 0, 0, color_patas=[134, 95, 45]); X, C = nube(a["caja"], [120, 82, 40], [134, 95, 45]); assert not sillas.asiento_aparte([a], X, C) and "color_asiento" not in a
    a["_p_tela"] = 0.7; X, C = nube(a["caja"], [70, 72, 80], [134, 95, 45]); assert sillas.asiento_aparte([a], X, C)[1][1] == "tela" and a["asiento_que"] == "tela"
def test_subir_el_blanco_no_quita_el_tono():
    import etapa_detalle
    c = etapa_detalle.subir([232, 242, 232], 1.16); assert max(c) <= 248 and c[1] - c[0] >= 8      # antes acababa en (248, 248, 248)
    assert etapa_detalle.subir([200, 180, 160], 1.1) == [220, 198, 176] and etapa_detalle.subir([250, 250, 250], 0.9) == [225, 225, 225]


