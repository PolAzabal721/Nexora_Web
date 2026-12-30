"""(30 dic) parquet de cuadros"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _chapa(tmp_path):
    r = np.random.default_rng(1); f = np.repeat(r.normal(0, 9, (400, 1)), 400, 1) + r.normal(0, 3, (400, 400)); p = str(tmp_path / "c.png"); Image.fromarray(np.uint8(np.clip(np.array([190, 140, 80]) + f[..., None], 0, 255))).save(p); return dict(color=p, m=1.0, veta="h")


def test_se_pinta_casa_por_los_lados_y_se_vuelve_a_medir(tmp_path):
    import damero as d
    T, N, M = d.pintar(.15, .10, _chapa(tmp_path)); assert abs(M - 14 * .15) < .01 and T.shape == N.shape; px = T.shape[0] / M; m = d.medir(T, np.ones(T.shape[:2], bool), px); assert m and abs(m["lado"] - .15) < .006 and min(m["giro"], 90 - m["giro"]) < 3, m
    g = np.asarray(Image.fromarray(np.tile(T, (2, 2, 1))).rotate(45, resample=Image.BICUBIC)); k = g.shape[0] // 4; g = np.ascontiguousarray(g[k:-k, k:-k]); m = d.medir(g, np.ones(g.shape[:2], bool), px); assert m and abs(m["lado"] - .15) < .006 and abs(m["giro"] - 45) < 3, m


def test_unas_tablas_no_son_damero():
    import damero as d
    r = np.random.default_rng(0); I = np.repeat(np.repeat(r.normal(140, 14, (40, 1)), 20, 0), 800, 1) + r.normal(0, 4, (800, 800)); I = np.uint8(np.clip(np.stack([I] * 3, -1), 0, 255)); m = d.medir(I, np.ones((800, 800), bool), 300); assert m is None or m["fuerza"] < .12, m
    assert d.es([1], lambda F: dict(damero=.46, espiga=.36, tablas=.02, otro=.1))[0] is False and d.es([1], lambda F: dict(damero=.65, espiga=.08, tablas=.12, otro=.1))[0]


def test_el_parquet_miel_de_noche():
    import suelo_blanco as s
    S = dict(tipo="tarima", color=[95, 74, 49]); r = dict(color=[167, 117, 36], fotos=15, tramos=5, dispersion=.67); assert s.madera_a_oscuras(S, r)
    assert not s.madera_a_oscuras(dict(S, color=[150, 105, 60]), r) and not s.madera_a_oscuras(dict(S, tipo="baldosa"), r) and not s.madera_a_oscuras(S, dict(r, color=[200, 198, 196])) and not s.madera_a_oscuras(S, dict(r, fotos=4))
