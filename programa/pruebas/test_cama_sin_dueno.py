import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import sin_dueno as sd

R = np.random.default_rng(2); PA = [([0, 3], [4, 3]), ([4, 3], [4, 0]), ([4, 0], [0, 0]), ([0, 0], [0, 3])]; PL = [[0, 0], [4, 0], [4, 3], [0, 3]]


def _g(z0, z1): X = np.c_[R.uniform(2.05, 4, 6000), R.uniform(2.0, 3, 6000), R.uniform(z0, z1, 6000)]; a, b = X.min(0), X.max(0); return dict(X=X, C=X * 0, caja=dict(cx=(a[0] + b[0]) / 2, cy=(a[1] + b[1]) / 2, sx=b[0] - a[0], sy=b[1] - a[1], yaw=0.0, z0=z0, z1=z1))


def test_una_cama_en_el_rincon():
    q = sd.cama(_g(.19, .60), PA, PL); assert q and abs(q["sx"] - 2.0) < .11 and .85 < q["sy"] < 1.25 and abs(q["cx"] - 3) < .15 and abs(q["cy"] - 2.5) < .15


def test_un_techo_inclinado_no(): assert sd.cama(_g(.78, 2.1), PA, PL) is None
