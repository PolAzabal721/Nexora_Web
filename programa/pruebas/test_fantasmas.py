"""(1 ene) la silla movida sale una vez; dos sillas de verdad juntas se quedan, y la que no se ve bien también"""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import fantasmas

t = types.SimpleNamespace(log=lambda s: None); R = np.random.default_rng(0)


def si(i, cx, tipo="silla"): return dict(id=i, tipo=tipo, nombre=f"{tipo} {i}", caja=dict(cx=cx, cy=0.0, sx=0.5, sy=0.5, yaw=0.0, z0=0.0, z1=0.9))


def pu(cx, n, z0=0.25, z1=0.9): return np.c_[R.uniform(cx - 0.25, cx + 0.25, n), R.uniform(-0.25, 0.25, n), R.uniform(z0, z1, n)]


def quedan(X, O): return [o["id"] for o in fantasmas.quitar(t, O, X)]


def test_fantasma():
    suelo = np.r_[pu(0, 3000, 0, 0.03), pu(0.5, 3000, 0, 0.03)]; O = [si(1, 0), si(2, 0.5)]
    assert quedan(np.r_[suelo, pu(0, 8000), pu(0.5, 800)], O) == [1]; assert quedan(np.r_[suelo, pu(0, 8000), pu(0.5, 5000)], O) == [1, 2]      # dos de verdad
    assert quedan(np.r_[pu(0, 8000), pu(0.5, 800)], O) == [1, 2]                # poco vista y sin suelo a la vista: no se sabe
    assert quedan(suelo, [si(3, 0, "mesita")]) == [] and quedan(suelo[:0], [si(3, 0)]) == [3]


if __name__ == "__main__": test_fantasma(); print("bien")
