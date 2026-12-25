"""(25 dic) El acumulador eléctrico que parecía una chimenea (41048172)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import etapa_detalle as ed


def test_el_acumulador_no_es_una_chimenea():
    q = dict(u0=0.81, u1=2.25, z0=0.0, z1=0.71); assert ed.chimenea_es_radiador(q, [(0.65, 2.14, 0.01, 0.83, 0.2, "radiador")])
    assert not ed.chimenea_es_radiador(q, [(0.65, 2.14, 0.01, 0.83, 0.2, "mueble_bajo")]) and not ed.chimenea_es_radiador(dict(q, z1=1.25), [(0.65, 2.14, 0.01, 0.83, 0.2, "radiador")])
    assert not ed.chimenea_es_radiador(q, [(2.6, 3.6, 0.01, 0.83, 0.2, "radiador")])
