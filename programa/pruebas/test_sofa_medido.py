"""(29 dic) la altura del asiento y de los brazos, medida en la nube"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _T:
    def log(self, m): pass


def _sofa(br, fr="y0", manta=False):
    r = np.random.default_rng(0); n = 30000; u, v = r.uniform(-1, 1, n), r.uniform(-0.45, 0.45, n); z = np.where(np.abs(u) > 0.82, br, 0.44) + r.normal(0, 0.004, n); z = np.where(v > 0.2, 0.85, z)
    if manta: z = np.where((u > 0.82) & (v < 0.2), br + 0.2, z)
    if fr == "y1": u, v = -u, -v
    return np.c_[u, v, z], dict(tipo="sofa", frente=fr, caja=dict(cx=0.0, cy=0.0, sx=2.0, sy=0.9, yaw=0.0, z0=0.0, z1=0.85))


def test_brazos_bajos():
    import sofa_medido as s
    for fr in ("y0", "y1"):
        X, o = _sofa(0.56, fr); assert s.poner(_T(), [o], X) == 1; assert abs(o["sofa"]["alto_asiento"] - 0.44) < 0.02 and abs(o["sofa"]["alto_brazo"] - 0.56) < 0.025
        b = s.medir(X, o["caja"], fr)["brazos"]; assert set(b) == {-1, 1} and all(abs(w - 0.18) < 0.06 for _, w in b.values())


def test_una_manta_en_un_brazo():
    import sofa_medido as s
    X, o = _sofa(0.56, manta=True); s.poner(_T(), [o], X); assert abs(o["sofa"]["alto_brazo"] - 0.56) < 0.025


def test_sin_puntos_no_se_toca():
    import sofa_medido as s
    X, o = _sofa(0.56); assert s.poner(_T(), [o], X[:20]) == 0 and "sofa" not in o
