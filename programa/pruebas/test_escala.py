"""El tamaño real por lo que miden los muebles."""
import os, sys, json, types
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import escala_real as er


def m(tipo, largo, ancho, alto, s=.95): return dict(tipo=tipo, seguridad=s, caja=dict(cx=0, cy=0, sx=largo, sy=ancho, yaw=0.0, z0=0, z1=alto))


CASA = [m("cama", 2.1, 1.5, .57), m("silla", .5, .48, .88), m("silla", .5, .46, .9), m("mesa", 1.4, .8, .75), m("electrodomestico", .6, .6, .85), m("sofa", 1.9, .95, .82)]


def test_una_casa_normal_se_queda_igual():
    k, d, n = er.estimar(CASA, [1.4] * 20 + [1.67] * 5); assert .95 < k < 1.05 and n == 6


def test_una_casa_de_techos_altos_sale_pequena_y_se_corrige():
    f = 1 / 1.3; O = [dict(o, caja={a: (b * f if a != "yaw" else b) for a, b in o["caja"].items()}) for o in CASA]; k, d, n = er.estimar(O, [1.4 * f] * 20 + [1.67 * f] * 5); assert 1.2 < k < 1.36


def test_reescalar_no_mueve_nada_en_las_fotos(tmp_path):
    X = np.random.default_rng(0).uniform(-2, 2, (50, 3)).astype(np.float32); np.savez_compressed(tmp_path / "nube.npz", xyz=X, rgb=np.zeros((50, 3), np.uint8), n=X); R = np.eye(3) * .8; t_ = np.array([.1, .2, 3.0]); D = {"camaras.json": [dict(R=R.tolist(), t=t_.tolist(), C=(-np.linalg.inv(R) @ t_).tolist(), escala=1 / .8)], "medidas.json": dict(alto=2.5, ancho=4.0, fondo=3.0, zf=0.0, escala=1.0, caja=dict(x0=-2, x1=2, y0=-1, y1=2)), "objetos.json": [m("mesa", 1.0, .5, .6)]}
    T = types.SimpleNamespace(ruta=lambda *p: str(tmp_path / os.path.join(*p)), leer=lambda n, d=None: json.loads(json.dumps(D.get(n, d))), escribir=lambda n, d: D.__setitem__(n, json.loads(json.dumps(d))))
    er.reescalar(T, 1.25); X2 = np.load(tmp_path / "nube.npz")["xyz"]; c = D["camaras.json"][0]; assert np.abs((X2 @ np.array(c["R"]).T + c["t"]) - (X @ R.T + t_)).max() < 1e-4 and D["medidas.json"]["alto"] == 3.125 and abs(D["objetos.json"][0]["caja"]["z1"] - .75) < 1e-9


def test_una_puerta_dice_el_tamano():
    """(25 dic) con un techo de 2,78 m todo salía un 10 % pequeño y los muebles no lo aclaraban; una puerta medida a 1,80 m, sí"""
    O = [dict(tipo="mesa", seguridad=.8, caja=dict(sx=1.3, sy=.8, z1=.68, z0=0)), dict(tipo="silla", seguridad=.8, caja=dict(sx=.45, sy=.45, z1=.84, z0=0))]; A = [1.35] * 20
    k0, d0, _ = er.estimar(O, A, 2.5); k1, d1, _ = er.estimar(O, A, 2.5, [(1.80, 1.3)]); assert abs(k1 - 1.111) < .025 and d1 < d0 and abs(k1 - 1.111) < abs(k0 - 1.111)
    k2, _, _ = er.estimar(O, A, 2.5, [(1.2, 1.0)]); assert abs(k2 - k0) < .06                                            # la puerta de un mueble no manda
