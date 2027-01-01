"""(31 dic) las cosas de encima de los armarios altos, la nevera, la lavadora y el borde de la bañera se veían y se tiraban"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cosas


def _o(id, tipo, z1, z0=0.0, sx=0.8, sy=0.5, **k): return dict(id=id, tipo=tipo, caja=dict(cx=1.0, cy=1.0, sx=sx, sy=sy, yaw=0.0, z0=z0, z1=z1), **k)


def _esc(*O): return dict(objetos=list(O), medidas=dict(alto=2.6, caja=dict(x0=0, x1=4, y0=0, y1=4)), paredes=[], encimeras=[])


def test_los_altos_tambien_sostienen():
    S = {s["de"]: s for s in cosas.apoyos(_esc(_o(1, "armario", 2.0), _o(2, "electrodomestico", 1.9, estilo="nevera"), _o(3, "banera", 0.58), _o(4, "armario", 2.55), _o(5, "radiador", 0.7), _o(6, "electrodomestico", 0.85, estilo="lavadora", bajo_encimera=True), _o(7, "armario", 1.2)))}
    assert set(S) == {1, 2, 3, 7, "suelo"}                                      # ni el que toca el techo, ni el radiador, ni la lavadora de debajo de la encimera
    assert "marco" not in S[1]["solo"] and "peluche" in S[1]["solo"] and S[3]["solo"] == cosas.EN_LA_BANERA and "solo" not in S[7]


def test_en_la_banera_al_borde():
    S = cosas.otros_apoyos(_esc(_o(3, "banera", 0.58, sx=1.6, sy=0.8))); C = [dict(apoyo=0, tipo="bote", u=u, v=v, an=0.07, al=0.2, fo=0.06, veces=5, voto=1.0) for u, v in ((0.3, 0.25), (0.33, 0.27), (-0.7, 0.0))]
    out = cosas.colocar(C, S); assert len(out) == 3
    for q in out: assert min(0.8 - abs(q["u"]), 0.4 - abs(q["v"])) < 0.05 and abs(q["u"]) <= 0.8 and abs(q["v"]) <= 0.4
    assert all(abs(a["u"] - b["u"]) + abs(a["v"] - b["v"]) > 0.03 for i, a in enumerate(out) for b in out[:i])
