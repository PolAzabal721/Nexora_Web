import os, re, math, random


def test_ondas_desiguales():
    s = open(os.path.join(os.path.dirname(__file__), "..", "modelos_casa.py"), encoding="utf8").read(); i = s.index("def ondas_visillo("); j = s.index("\n\n\n", i); d = dict(math=math); exec(s[i:j], d); W = d["ondas_visillo"](2.4, random.Random(3)); a = [w[1] for w in W]
    assert abs(sum(a) - 2.4) < 0.2 and max(a) > 1.8 * min(a) and max(w[2] for w in W) > 2 * min(w[2] for w in W) and all(w[2] < 0.05 for w in W)
