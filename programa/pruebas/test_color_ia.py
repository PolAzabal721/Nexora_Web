"""(1 ene) la red que quita la luz: programa/color_ia"""
import os, sys
import numpy as np
P = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "color_ia"); sys.path.insert(0, P)
import red, habitaciones, mirada


def test_acierta_mas_que_la_foto_en_habitaciones_nuevas():
    r = np.random.default_rng(4321); A_, B_ = [], []
    for _ in range(60):
        A, X, te = habitaciones.habitacion(r); v = np.isfinite(X[..., 0]).any(1); te = te and bool(v[0]); A, X = A[v], X[v]; y = mirada._t(A)[:, :2]; c = mirada.rasgos(X, 0 if te else None)[1][:, :2]; A_.append(np.abs(red.tonos(X, 0 if te else None)[:, :2] - y)); B_.append(np.abs(c - y))
    assert np.median(np.concatenate(A_)) < 0.75 * np.median(np.concatenate(B_))


def test_factores_deja_la_claridad_y_respeta_lo_que_no_se_toca():
    r = np.random.default_rng(1); G = {f"k{i}": [f"m{i}"] for i in range(8)}; base = {f"m{i}": np.full(3, .3) for i in range(8)}; C = r.uniform(.05, .6, (8, 3)) * np.array([1.5, 1, .5]); M = np.repeat([f"m{i}" for i in range(8)], 60); I = np.tile(np.repeat([0, 1, 2], 20), 8); R = np.clip(C[np.repeat(np.arange(8), 60)], 0, 1)
    S = red.factores(R, M, I, G, base, no=lambda m: m == "m3"); l = np.array([.2126, .7152, .0722]); assert "k3" not in S and len(S) == 7 and all(abs(float((.3 * s) @ l) - .3) < 1e-4 for s in S.values())
    assert red.factores(R[:60], M[:60], I[:60], {"k0": ["m0"]}, base) == {}
