"""El suelo, comparado con su rodapié blanco: una moqueta que en las fotos sale naranja por la bombilla vuelve a su color; con un rodapié de madera o casi sin ver, no se toca."""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
import suelo_blanco as sb


class T:
    def __init__(s): s.r = []
    def log(s, m): s.r.append(m)


def _con(r):
    a = sb.medir; sb.medir = lambda esc, cams: r; return a


BIEN = dict(color=[188, 169, 157], fotos=44, tramos=13, dispersion=0.24, blanco=[169, 146, 113])


def test_la_moqueta_naranja_vuelve_a_beis():
    a = _con(BIEN)
    try: E = dict(suelo=dict(tipo="moqueta", color=[177, 133, 94]), rodapie=dict(color=[227, 224, 219])); n = sb.aplicar(T(), E, []); assert n and abs(n[0] - 184) < 5 and 150 < n[1] < 165 and 128 < n[2] < 145 and E["suelo"]["color"] == n
    finally: sb.medir = a


def test_sin_rodapie_blanco_o_visto_en_pocas_fotos_no_se_toca():
    a = _con(BIEN)
    try: assert sb.aplicar(T(), dict(suelo=dict(color=[177, 133, 94]), rodapie=dict(color=[135, 101, 60])), []) is None and sb.aplicar(T(), dict(suelo=dict(color=[177, 133, 94], pieza=dict(img="x.png")), rodapie=dict(color=[227, 224, 219])), []) is None
    finally: sb.medir = a
    a = _con(dict(BIEN, fotos=4))
    try: assert sb.aplicar(T(), dict(suelo=dict(color=[177, 133, 94]), rodapie=dict(color=[227, 224, 219])), []) is None
    finally: sb.medir = a


def test_las_juntas_suben_o_bajan_con_la_baldosa():
    import etapa_detalle as ed
    a = _con(BIEN); p = ed.pintar_suelo; V = []; ed.pintar_suelo = lambda t, S, suf="": V.append(S["color"])
    try: E = dict(suelo=dict(tipo="baldosa", color=[177, 133, 94], baldosa=dict(junta=[150, 120, 90])), rodapie=dict(color=[227, 224, 219])); sb.aplicar(T(), E, []); assert V and E["suelo"]["baldosa"]["junta"][2] > 115
    finally: sb.medir = a; ed.pintar_suelo = p
