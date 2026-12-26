import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import cortinas


def c(cx, cy, sx, yaw=0.0, z1=2.24, **k): return dict(tipo="cortina", color=[70, 45, 45], caja=dict(cx=cx, cy=cy, sx=sx, sy=0.1, yaw=yaw, z0=0.02, z1=z1), **k)


def test_dos_trozos_delante_de_un_escalon_son_una():
    N = [c(-0.894, 2.2387, 0.438), c(0.93, 2.424, 0.644), c(-0.568, 2.424, 0.213, recogida=dict(z=0.3, ancho=0.18, lado=-1))]; U = cortinas.unir_en_escalon(N); assert len(U) == 1 and len(N) == 2
    b = U[0]["caja"]; assert abs(b["sx"] - 0.651) < 0.01 and abs(b["cx"] + 0.787) < 0.01 and abs(b["cy"] - 2.2387) < 1e-6      # la pared n mira hacia −y: delante es la de y menor


def test_las_dos_de_una_ventana_no_se_juntan():
    N = [c(-0.9, 2.42, 0.4), c(0.9, 2.42, 0.4)]; assert not cortinas.unir_en_escalon(N) and len(N) == 2
    N = [c(-0.9, 2.42, 0.8), c(0.0, 2.24, 0.9)]; assert not cortinas.unir_en_escalon(N)      # dos anchas: son dos de verdad


def test_una_cortina_oscura_no_se_aclara_de_mas():
    import numpy as np
    n = {k: 0.0 for k in cortinas.CLARO}; n.update({"dark brown": 0.5, "burgundy": 0.3, "purple": 0.2}); r = dict(color=[66, 36, 31]); k = cortinas.a_contraluz(np.zeros((10, 10, 3), np.uint8), r, [160, 120, 86], notas=n); assert k < 1.5 and max(r["color"]) < 100
    n = {k: 0.0 for k in cortinas.CLARO}; n.update({"gold": 0.6, "beige": 0.4}); r = dict(color=[110, 85, 50]); k = cortinas.a_contraluz(np.zeros((10, 10, 3), np.uint8), r, [200, 165, 110], notas=n); assert k > 1.7
