"""(29 dic) una puerta blanca de cuarterones no lleva cristales"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_umbral():
    import puertas as p
    for c, m in ((0.0, 1.0), (0.04, 0.93), (0.09, 0.47)): assert p.ciega(dict(cristal=c, ciega=m, otro=0.0))
    for c, m in ((0.17, 0.83), (0.88, 0.12), (0.09, 0.14)): assert not p.ciega(dict(cristal=c, ciega=m, otro=0.0))      # la de cristal esmerilado de 42444751, una con vidrieras y un hueco sin hoja
    assert not p.ciega(None)
