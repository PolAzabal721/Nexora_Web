"""(30 dic) la tela de las cortinas que solo encontró el detector de muebles"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _T:
    def __init__(self, d): self.d = str(d)
    def log(self, m): pass
    def ruta(self, *a): return os.path.join(self.d, a[-1])


class _C: C = np.array([0.0, 0.0, 1.5])


def _o(n, x): return dict(tipo="cortina", nombre=n, color=[98, 88, 80], texturas={}, caja=dict(cx=x, cy=2.0, sx=0.5, sy=0.1, yaw=0.0, z0=0.02, z1=2.0))


def test_la_pareja_lleva_la_misma(tmp_path):
    import cortinas
    r = dict(clase="estampada", notas=dict(estampada=0.9), color=[170, 120, 110], cubre=0.8, foto=np.zeros((40, 30, 3), np.uint8) + 120, trozo=[0.0, 0.1, 0.4, 0.6]); a, b = _o("cortina", -1.0), _o("cortina (pareja)", 1.0); assert cortinas.tela_de_las_sueltas(_T(tmp_path), [a, b], [_C()], lambda o: r if o is a else None) == 2
    assert a["texturas"]["tela_cortina"] == b["texturas"]["tela_cortina"] and a["color"] == [170, 120, 110] == b["color"] and "_tela" not in a


def test_si_ahi_no_hay_tela_se_queda(tmp_path):
    import cortinas
    a = _o("cortina", 0.0); assert cortinas.tela_de_las_sueltas(_T(tmp_path), [a], [_C()], lambda o: dict(clase="otro", notas=dict(otro=0.9), color=[1, 2, 3], cubre=0.5)) == 0 and a["color"] == [98, 88, 80]
