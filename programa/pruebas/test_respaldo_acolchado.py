"""(1 ene, Pol) el respaldo tapizado va metido entre los dos largueros: ni los atraviesa ni asoma madera por encima de la tela"""
import math, os, re

AQ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = open(os.path.join(AQ, "modelos_casa.py"), encoding="utf8").read(); i = S.index("def _liston_curvo"); CODE = S[i:S.index("def silla_madera", i)]


class Ob:
    def __init__(s, n, v, f): s.n, s.v, s.f = n, v, f; s.modifiers = s
    def new(s, *a): return type("M", (), {})()


def test_dentro_del_marco():
    G = dict(math=math, malla=lambda n, v, f, m, suave=False, **k: Ob(n, v, f)); exec(CODE, G); w, hs, alto = 0.24, 0.45, 0.41; ly = lambda z: 0.22 + 0.08 * (z - hs) / alto
    P = {p.n[2:]: p for p in G["respaldo_acolchado"]("o", w, ly, hs, alto, None, None)}; P = {k.strip("_"): p for k, p in P.items()}; r = next(p for k, p in P.items() if "resp" in k); c = next(p for k, p in P.items() if "copete" in k)
    assert max(abs(v[0]) for v in r.v) <= w - 0.029 and max(v[2] for v in r.v) < max(v[2] for v in c.v) - 0.03 and max(v[2] for v in c.v) <= hs + alto + 0.02
    for p in P.values(): assert all(0 <= k < len(p.v) for f in p.f for k in f)
    e = {}
    for f in r.f:
        for a, b in zip(f, f[1:] + f[:1]): e[(a, b)] = e.get((a, b), 0) + 1
    assert all(n == 1 and e.get((b, a)) == 1 for (a, b), n in e.items())      # cerrado y con todas las caras hacia fuera


if __name__ == "__main__": test_dentro_del_marco(); print("bien")
