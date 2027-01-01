"""(31 dic) un inodoro de cisterna salía empotrado, con su placa en la pared"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import banos


def test_manda_la_de_alrededor_si_es_clara():
    assert banos.quien_manda(0.56, 0.67) < 0.2 and banos.quien_manda(0.19, 0.5) > 0.9 and banos.quien_manda(0.35, 0.6) == 0.6 and banos.quien_manda(None, 0.6) == 0.6
