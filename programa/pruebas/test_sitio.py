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
