"""(30 dic) el lavabo de 48018616 salía macizo y con el jabón flotando encima del seno"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_sin_fondo_que_lo_cruce():
    s = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "modelos_aseo.py"), encoding="utf8").read(); l = next(l for l in s.split("\n") if '_de_anillos(nm + "_seno", R' in l); assert "alto > hondo" in l and re.search(r"; ym = ", l) and "#" not in l.split("; ym = ")[0]


def test_el_jabon_en_la_repisa():
    import cosas
    o = dict(tipo="lavabo", sobre=True, frente="y0", caja=dict(cx=0.0, cy=0.0, sx=.6, sy=.5, yaw=0.0, z0=.63, z1=.785)); C = [dict(x=.05, y=-.05, z=.752, an=.08), dict(x=.06, y=.02, z=.752, an=.08), dict(x=1.0, y=0.0, z=.75, an=.1)]
    assert cosas.al_borde(C, [o]) == 2 and all(abs(c["y"] - .195) < .01 and c["z"] == .785 for c in C[:2]) and abs(C[0]["x"] - C[1]["x"]) > .08 and C[2]["x"] == 1.0
