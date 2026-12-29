"""(29 dic) armario de hojas azules con listones de pino"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _frente(liston, sombra=False):
    I = np.zeros((600, 500, 3), np.uint8); I[:] = (68, 81, 118) if not sombra else (150, 140, 120); r = np.random.default_rng(0)      # 1,00 × 1,20 m a 5 px/cm
    for a in (0, 235): I[:, a:a + 15] = I[:, a + 250:a + 265] = liston
    I[:15] = I[-15:] = liston; return np.clip(I + r.normal(0, 3, I.shape), 0, 255).astype(np.uint8)


P = [dict(u0=0.0, u1=0.5, v0=0.0, v1=1.0, tipo="puerta", tiradores=[[0.85, 0.5, False, 0.04]]), dict(u0=0.5, u1=1.0, v0=0.0, v1=1.0, tipo="puerta", tiradores=[[0.15, 0.5, False, 0.04]])]


def test_listones_de_pino():
    import dos_tonos
    I = _frente((190, 140, 90)); I[290:310, 205:222] = I[290:310, 280:297] = (190, 140, 90); m = dos_tonos.medir(I, P, 1.0, 1.2); assert m and np.abs(np.array(m["color"]) - (190, 140, 90)).max() < 12 and m["pomo"]
    assert all(abs(v - 0.03) < 0.008 for l in m["listones"] for v in l), m
    o = dict(tipo="armario", color=[68, 81, 118], caja=dict(z0=0.0), dos_tonos=m); dos_tonos.cuerpos([o]); assert o["color_lados"] == o["color_tapa"] == m["color"]


def test_una_junta_oscura_no_es_un_liston():
    import dos_tonos
    assert dos_tonos.medir(_frente((60, 56, 48), True), P, 1.0, 1.2) is None and dos_tonos.medir(_frente((68, 81, 118)), P, 1.0, 1.2) is None
