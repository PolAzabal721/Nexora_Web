"""(29 dic) cada cosa donde la vio la cámara: cortinas abiertas, un armario corrido y el espejo que se comía la pared"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _T:
    def log(self, m): pass


def _mira(P, n=6):
    """líneas de vista desde n sitios, a 3 m por delante, hasta los puntos P"""
    C, X, N = [], [], []
    for i in range(n): c = np.array([-1 + 0.4 * i, -3.0, 1.4]); C.append(np.repeat(c[None], len(P), 0)); X.append(P); N.append(np.full(len(P), i))
    return np.concatenate(C), np.concatenate(X), np.concatenate(N)


def _plano(y, x0, x1, z0=0.1, z1=2.2, paso=0.06): x, z = np.meshgrid(np.arange(x0, x1, paso), np.arange(z0, z1, paso)); return np.stack([x.ravel(), np.full(x.size, y), z.ravel()], 1)


def test_cortina_abierta():
    import sitio
    o = dict(id=3, tipo="cortina", nombre="cortina", caja=dict(cx=0.0, cy=0.0, sx=2.4, sy=0.06, yaw=0.0, z0=0.0, z1=2.3)); R = _mira(np.concatenate([_plano(0, -1.2, -0.7), _plano(0, 0.8, 1.2), _plano(1.2, -1.4, 1.6)]))
    k = (np.abs(R[0][:, 0] + (R[1][:, 0] - R[0][:, 0]) * 3 / (R[1][:, 1] + 3)) < 0.72) | (R[1][:, 1] < 0.5); R = tuple(z[k] for z in R)      # lo del fondo solo se ve por el hueco
    r = sitio.cortinas(_T(), [o], R); assert len(r) == 2 and len({q["id"] for q in r}) == 2; a, b = sorted(r, key=lambda q: q["caja"]["cx"]); assert a["caja"]["cx"] < -0.8 and b["caja"]["cx"] > 0.8 and max(a["caja"]["sx"], b["caja"]["sx"]) < 0.7
    R = _mira(_plano(0, -1.2, 1.2)); assert sitio.cortinas(_T(), [o], R) == [o]      # cerrada: se queda
    R = _mira(_plano(0.2, -1.2, 1.2)); assert sitio.cortinas(_T(), [o], R) == [o]    # un palmo más atrás: no es un hueco


def test_armario_a_su_sitio():
    import sitio
    o = dict(id=1, tipo="armario", frente="y0", caja=dict(cx=0.0, cy=0.0, sx=1.0, sy=0.4, yaw=0.0, z0=0.2, z1=2.0)); R = _mira(_plano(0.5, -1.5, 1.5)); sitio.a_su_sitio(_T(), [o], R); assert abs(o["caja"]["cy"] - 0.7) < 0.03 and abs(o["caja"]["cx"]) < 1e-6
    o = dict(id=1, tipo="armario", frente="y0", caja=dict(cx=0.0, cy=0.0, sx=1.0, sy=0.4, yaw=0.0, z0=0.2, z1=2.0)); sitio.a_su_sitio(_T(), [o], _mira(_plano(-0.2, -1.5, 1.5))); assert o["caja"]["cy"] == 0.0
    o = dict(id=1, tipo="armario", frente="y0", caja=dict(cx=0.0, cy=0.5, sx=1.0, sy=0.4, yaw=0.0, z0=0.2, z1=2.0)); sitio.a_su_sitio(_T(), [o], _mira(_plano(1.0, -1.5, 1.5)), [dict(eje=1, d=0.3)]); assert o["caja"]["cy"] == 0.5      # de puertas de espejo


def test_espejo_por_tramos():
    import espejos_grandes as eg
    r = np.random.default_rng(0); U = np.concatenate([r.uniform(-2.8, 0.4, 6000), r.uniform(0.5, 1.1, 1500)]); pa = np.concatenate([r.random(6000) < 0.15, r.random(1500) < 0.95]); T = eg.tramos(U, pa); assert len(T) == 1 and 0.35 < T[0][0] < 0.65 and 1.0 < T[0][1] < 1.35
    U = r.uniform(-1.8, 0.1, 4000); T = eg.tramos(U, r.random(4000) < 0.85); assert len(T) == 1 and T[0][1] - T[0][0] > 1.8


def test_pared_blanca_como_su_rodapie():
    import pared_blanco as pb
    W = lambda c: [dict(nombre="a", a=[0, 0], b=[4, 0], color_liso=list(c)), dict(nombre="b", a=[4, 0], b=[4, 3], color_liso=list(c))]; m = lambda v: (lambda e, c, w: dict(color=[v] * 3, fotos=12, dispersion=0.15, blanco=[160, 140, 110])); O = lambda: [dict(tipo="mueble_bajo", madera=False, color=[110, 110, 100], color_frente=[110, 110, 100]), dict(tipo="mueble_bajo", madera=True, color=[110, 80, 50])]
    e = dict(paredes=W((165, 164, 162)), objetos=O()); k = pb.blanca_como_su_rodapie(_T(), e, [], m(238)); assert 1.3 < k < 1.45 and min(e["paredes"][0]["color_liso"]) > 215 and e["objetos"][0]["color"][0] > 145 and e["objetos"][1]["color"] == [110, 80, 50]
    e = dict(paredes=W((165, 164, 162)), objetos=O()); assert pb.blanca_como_su_rodapie(_T(), e, [], m(195)) == 1.0      # más oscura que su rodapié: es gris
    e = dict(paredes=W((187, 170, 153)), objetos=O()); assert pb.blanca_como_su_rodapie(_T(), e, [], m(238)) == 1.0      # beis, y el rodapié no se sabe


def test_paso_por_donde_se_ve():
    import sitio
    W = [dict(nombre="pared_n", a=(-2, 0), b=(2, 0))]; P = np.concatenate([_plano(0, -2, 0.6), _plano(0, 1.4, 2), _plano(1.6, 0.2, 2.6), np.array([[x, y, 0.0] for x in np.arange(0.3, 2.3, 0.06) for y in np.arange(0.55, 1.6, 0.06)])]); C, X, N = _mira(P); t = -C[:, 1] / (X[:, 1] - C[:, 1] + 1e-9); u = C[:, 0] + (X[:, 0] - C[:, 0]) * np.minimum(t, 1); z = C[:, 2] + (X[:, 2] - C[:, 2]) * np.minimum(t, 1)
    k = (X[:, 1] < 0.5) | ((u > 0.6) & (u < 1.4) & (z < 2.05)); R = (C[k], X[k], N[k]); VA = {}; assert sitio.pasos(_T(), VA, W, R, 2.5) == 1; q = VA["pared_n"][0]; assert 2.5 < q["u0"] < 2.75 and 3.25 < q["u1"] < 3.5
    assert sitio.pasos(_T(), VA, W, R, 2.5) == 0 and sitio.pasos(_T(), {}, W, R, 2.5, [dict(eje=1, d=0.0)]) == 0      # ya está; es un espejo


def test_visillo_y_no_cortina():
    import cortinas
    N = [dict(color=[221, 190, 155], opaca=True, _tela=dict(clase="visillo", notas=dict(visillo=0.75))), dict(color=[120, 40, 40], opaca=True, _tela=dict(clase="lisa", notas=dict(visillo=0.1)))]
    assert cortinas.visillos(_T(), N) == 1 and N[0]["visillo"] and not N[0]["opaca"] and min(N[0]["color"]) > 205 and N[1]["opaca"] and "visillo" not in N[1]


def test_puerta_que_es_el_frente():
    import sitio
    es = dict(id=1, tipo="estanteria", caja=dict(cx=-0.95, cy=0.3, sx=0.8, sy=0.32, yaw=1.57, z0=0.1, z1=2.1)); pu = lambda x, yaw: dict(id=0, tipo="puerta", caja=dict(cx=x, cy=0.25, sx=0.77, sy=0.05, yaw=yaw, z0=0.0, z1=2.1))
    assert sitio.puertas_de_mueble(_T(), [pu(-0.80, 1.6), es]) == [es] and len(sitio.puertas_de_mueble(_T(), [pu(-0.80, 0.6), es])) == 2 and len(sitio.puertas_de_mueble(_T(), [pu(0.2, 1.6), es])) == 2


def test_sofa_largo_y_brazo_que_no_esta():
    import sitio
    o = dict(id=0, tipo="sofa", frente="y0", caja=dict(cx=0.0, cy=0.5, sx=2.4, sy=0.9, yaw=0.0, z0=0.0, z1=0.85)); fondo = _plano(1.6, -2.5, 2.5, 0.0, 1.2, 0.04); suelo = np.array([[x, y, 0.0] for x in np.arange(0.85, 1.6, 0.04) for y in np.arange(0.1, 1.6, 0.04)]); cara = _plano(0.06, -1.2, 0.8, 0.0, 0.6, 0.04)
    R = _mira(np.concatenate([cara, suelo, fondo]), 9); t = (0.06 - R[0][:, 1]) / (R[1][:, 1] - R[0][:, 1]); u = R[0][:, 0] + (R[1][:, 0] - R[0][:, 0]) * t; k = (R[1][:, 1] < 0.08) | (u > 0.8); R = tuple(z[k] for z in R)
    assert sitio.largo_de_sofa(_T(), [o], R) == 1 and abs(o["caja"]["sx"] - 2.0) < 0.12 and o["caja"]["cx"] < -0.13
    o = dict(id=0, tipo="sofa", frente="y0", caja=dict(cx=-0.2, cy=0.5, sx=2.0, sy=0.9, yaw=0.0, z0=0.0, z1=0.85)); assert sitio.largo_de_sofa(_T(), [o], _mira(cara, 9)) == 0 and sitio.brazos(_T(), [o], _mira(cara, 9)) == 0 and "sin_brazo" not in o
