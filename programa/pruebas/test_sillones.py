"""Una butaca suelta se dibuja con su modelo solo si en las fotos se ve claro."""
import os, sys, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sofas
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_solo_si_se_ve_claro():
    assert sofas.clase_sillon(dict(curvo=.7, cubo=.1, relax=.05)) == "curvo"
    assert sofas.clase_sillon(dict(barril=.27, relax=.20, laminado=.18, cubo=.1)) is None      # un puf con una manta encima
    assert sofas.clase_sillon(dict(curvo=.45, cubo=.42)) is None                               # empatado con el de siempre
    assert sofas.clase_sillon(dict(relax=.92, cubo=.07, curvo=.01)) is None


def test_cada_clase_tiene_su_modelo():
    s = open(os.path.join(AQUI, "modelos_sillones.py"), encoding="utf8").read(); m = set(re.findall(r'"(\w+)": sillon_', s)); assert m == set(sofas.SILLON) - set(sofas.SIN_MODELO)
