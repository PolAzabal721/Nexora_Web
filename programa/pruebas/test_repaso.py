import os, sys, math
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "banco")]
import json
import repaso as rp


def c(cx, cy, sx, sy, z0=0.0, z1=0.9, yaw=0.0): return dict(cx=cx, cy=cy, sx=sx, sy=sy, yaw=yaw, z0=z0, z1=z1)


def test_un_sofa_del_reves_y_un_mueble_alto_de_mas_se_ven():
    gt = [dict(tipo="sofa", caja=c(0, 0, 2.0, 0.9, z1=0.8), frente=[0, -1]), dict(tipo="cabinet", caja=c(3, 0, 1.2, 0.5, z1=0.8), frente=[0, -1]), dict(tipo="chair", caja=c(0, 3, 0.5, 0.5), frente=[1, 0])]
    O = [dict(id=1, tipo="sofa", respaldo=-1, caja=c(0.05, 0, 2.0, 0.9, z1=0.82)), dict(id=2, tipo="armario", frente="y0", caja=c(3, 0, 1.2, 0.5, z1=1.1)), dict(id=3, tipo="mesa", caja=c(6, 6, 1, 1))]
    F, so = rp.comparar(gt, O); r = rp.resumen(F, so, 0); json.dumps(F)
    assert F[0]["giro"] == 180 and F[1]["giro"] == 0 and abs(F[1]["alto"] - 0.3) < 1e-6 and "es" not in F[2] and len(so) == 1 and r["mira_bien"] == 50 and r["puestos"] == 2 and r["alto_bien"] == 50
    O[0]["respaldo"] = 1; assert rp.comparar(gt, O)[0][0]["giro"] == 0


def test_girado_90_no_cambia_el_tamano():
    gt = [dict(tipo="table", caja=c(0, 0, 1.6, 0.8, z1=0.75), frente=None)]; F, _ = rp.comparar(gt, [dict(id=1, tipo="mesa", caja=c(0, 0, 0.8, 1.6, z1=0.75, yaw=math.pi / 2))]); assert F[0]["mide"][:2] == [1.6, 0.8] and F[0]["pisan"] > 0.95 and "giro" not in F[0]
