"""(31 dic) si la web de materiales falla dos veces, se espera y se vuelve a probar; no se rinde para toda la casa"""
import os, sys, time
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import catalogo


def test_reintenta_pasado_un_rato(monkeypatch, tmp_path):
    n = []; monkeypatch.setattr(catalogo.biblioteca, "CARPETA", str(tmp_path)); monkeypatch.setattr(catalogo, "_CAIDA", {"n": 0, "t": 0.0})
    def falla(*a, **k): n.append(1); raise OSError("caída")
    monkeypatch.setattr(catalogo.urllib.request, "urlopen", falla)
    for _ in range(4):
        with pytest.raises(OSError): catalogo._acg("Carpet011")
    assert len(n) == 2                                                        # a la tercera ya no espera
    catalogo._CAIDA["t"] = time.time() - 100
    with pytest.raises(OSError): catalogo._acg("Carpet011")
    assert len(n) == 3


def test_la_moqueta_vista_manda_en_las_zonas():
    s = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "etapa_detalle.py"), encoding="utf8").read()
    assert s.index('if zona and esc["suelo"].get("moqueta_vista")') < s.index("elif su.es_moqueta_sin_juntas(P, q_)")
