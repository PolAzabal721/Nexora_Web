import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import telas_cuadros as cuadros

Y, X = np.mgrid[0:210, 0:480]; R = np.random.default_rng(1)


def test_se_repite():
    im = np.clip(110 + 60 * ((X % 45) < 20)[..., None] + 50 * ((Y % 40) < 18)[..., None] + R.normal(0, 8, (210, 480, 3)), 0, 255); q = cuadros.buscar(im, None, 250); assert q[0] > 0.75 and abs(q[5] - 45) <= 2 and abs(q[6] - 40) <= 2; G, m = cuadros.tejer(im, q, 250); assert G.shape == (512, 512, 3) and abs(m - 0.54) < 0.05 and G.mean(2).std() > 20


def test_lisa_y_rayas(): assert cuadros.buscar(np.clip(120 + R.normal(0, 8, (210, 480, 3)), 0, 255), None, 250)[0] < 0.75; assert cuadros.buscar(np.clip(110 + 60 * ((X % 45) < 20)[..., None] + R.normal(0, 8, (210, 480, 3)), 0, 255), None, 250)[0] < 0.75
