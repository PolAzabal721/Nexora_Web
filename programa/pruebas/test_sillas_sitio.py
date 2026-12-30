import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import sillas_sitio as ss


class T:
    def log(self, *a): pass


def _mesa(**k): b = dict(cx=0.0, cy=0.0, sx=1.8, sy=0.9, z0=0.0, z1=0.75, yaw=0.0); return dict(tipo="mesa", id=1, caja=b, caja_vista=dict(b), **k)


def _silla(y, vista, yaw=0.0, x=0.3, i=2): b = dict(cx=x, cy=y, sx=0.5, sy=0.5, z0=0.0, z1=0.95, yaw=yaw); return dict(tipo="silla", id=i, caja=b, caja_vista=dict(b, cy=vista))


def test_va_donde_se_vio():
    for v in (0.85, 0.62, 0.38): s = _silla(0.58, v); ss.poner(T(), [_mesa(), s]); assert abs(s["caja"]["cy"] - v) < 0.011


def test_el_respaldo_no_atraviesa_la_mesa():
    m = _mesa(); s = _silla(0.58, 0.10); ss.poner(T(), [m, s]); assert ss._al_canto(m, ss.espalda(s["caja"])[1]).min() >= 0.02 and s["caja"]["cy"] < 0.35
    s = _silla(0.58, 0.30, yaw=math.pi); ss.poner(T(), [m, s]); assert ss.espalda(s["caja"])[0][1] > 0.9      # tenía el respaldo hacia dentro


def test_mesa_redonda_y_taburete():
    m = _mesa(redonda=True); m["caja"].update(sx=1.2, sy=1.2); m["caja_vista"] = dict(m["caja"]); s = _silla(0.75, 0.2, x=0.0); ss.poner(T(), [m, s]); assert ss._al_canto(m, ss.espalda(s["caja"])[1]).min() >= 0.02
    s = _silla(0.75, 0.2, x=0.0); s["caja"]["z1"] = s["caja_vista"]["z1"] = 0.45; ss.poner(T(), [m, s]); assert abs(s["caja"]["cy"] - 0.2) < 0.01


def test_no_se_mete_en_la_pared():
    s = _silla(0.58, 0.95); ss.poner(T(), [_mesa(), s], [[-3.0, 1.0, 3.0, 1.0]]); assert s["caja"]["cy"] + 0.25 <= 1.01


def test_si_la_mesa_se_ha_movido_la_silla_con_ella():
    m = _mesa(); m["caja"]["cx"] = 0.2; s = _silla(0.58, 0.62); ss.poner(T(), [m, s]); assert abs(s["caja"]["cx"] - 0.5) < 0.01
