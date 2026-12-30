"""(30 dic) en la ronda 16 cuatro pasos no hicieron nada porque iban antes de que hubiera encimeras y frentes"""
import os, re
S = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "etapa_detalle.py"), encoding="utf8").read(); S = S[S.index("def ejecutar(t, esc, cams, crudo)"):]


def test_van_despues_de_lo_que_necesitan():
    enc = S.index("cocina.encimeras(") if "cocina.encimeras(" in S else S.index(".encimeras(t, esc")
    pan = max(m.start() for m in re.finditer(r'\["paneles"\] = ', S))
    for k in ("de_color_crema(", "fregaderos(t, esc", "espejados.poner(", "de_malla("): assert S.index(k) > enc and S.index(k) > pan, k
