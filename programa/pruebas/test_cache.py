import os
from comun import CFG
from etapa_objetos import _grupos


def test_cada_habitacion_guarda_su_cache(tmp_path, monkeypatch):
    import types
    monkeypatch.setitem(CFG, "cache_por_habitacion", True)
    veces = []
    t = types.SimpleNamespace(mensaje=lambda m: None, ruta=lambda *p: str(tmp_path.joinpath(*p)))
    buscar = lambda rutas: veces.append(1) or []
    cache = str(tmp_path / "detecciones.pkl")
    for firma in ("a", "b", "a", "b"):
        assert _grupos(t, cache, firma, [], None, buscar) == []
    assert len(veces) == 1   # (23 dic) otra habitación (otras paredes) repite el reparto de puntos, pero no vuelve a mirar las fotos
    assert len(list(tmp_path.glob("detecciones_*.pkl"))) == 2
