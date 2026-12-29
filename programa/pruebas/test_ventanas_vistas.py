"""(29 dic) las ventanas foto a foto: el recuadro de cada foto, llevado a su pared"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _T:
    def log(self, m): pass


class _C:
    w, h = 640, 480

    def __init__(self, x): self.C = np.array([x, -3.0, 1.5]); self.d = dict(escala=1.0); self._img = self._prof = None

    def proyectar(self, X): d = X - self.C; z = d[:, 1]; s = np.where(np.abs(z) < 1e-6, 1e-6, z); return 320 + 420 * d[:, 0] / s, 240 - 420 * d[:, 2] / s, z

    def imagen(self): im = np.zeros((480, 640, 3), np.uint8); im[0, 0, 0] = int((self.C[0] + 3) * 40); return im

    def profundidad(self): return None


def test_se_encuentra_donde_esta(monkeypatch):
    import ventanas_vistas as vv, verificador
    monkeypatch.setattr(verificador, "giro", lambda c: 0); W = [dict(nombre="pared_n", a=[-2, 0], b=[2, 0]), dict(nombre="pared_s", a=[2, -4], b=[-2, -4])]; C = [_C(x) for x in np.linspace(-1.5, 1.5, 24)]

    def det(im):
        c = _C(np.asarray(im)[0, 0, 0] / 40 - 3); u, v, _ = c.proyectar(np.array([[-0.5, 0, 0.9], [0.9, 0, 2.1]])); return [(u[0], v[1], u[1], v[0], 0.8)]
    r = vv.buscar(_T(), C, W, 2.5, det); q = r["pared_n"]; assert len(q) == 1 and abs(q[0]["u0"] - 1.5) < 0.16 and abs(q[0]["u1"] - 2.9) < 0.16 and abs(q[0]["z0"] - 0.9) < 0.16 and "pared_s" not in r


def test_no_dobla_ni_tapa_puertas():
    import ventanas_vistas as vv
    v = dict(u0=1.0, u1=1.4, z0=0.9, z1=1.8); q = dict(u0=0.4, u1=2.0, z0=0.8, z1=2.1, fotos=4, voto=0.9, lleno=0.95); r = vv.juntar(_T(), dict(nombre="p"), [dict(v)], [], [q], []); assert len(r) == 1 and r[0]["u1"] - r[0]["u0"] > 1.5
    assert vv.juntar(_T(), dict(nombre="p"), [], [dict(u0=0.5, u1=1.3)], [q], []) == [] and vv.juntar(_T(), dict(nombre="p"), [], [], [dict(q, fotos=0.9)], []) == []


def test_papel_tejido():
    import papel
    r = np.random.default_rng(0); y, x = np.mgrid[0:200, 0:300]; Z = np.repeat((np.sin(x / 7) * np.cos(y / 9))[..., None], 3, 2).astype(np.float32) + r.normal(0, 0.02, (200, 300, 3)).astype(np.float32); li = np.zeros((200, 300), bool); li[:, :190] = True; Z[:, 190:] = 9
    O = papel.tejer(Z, li, 260, 420, 100); assert O.shape == (260, 420, 3) and np.abs(O).max() < 1.3 and abs(O.std() - Z[:, :190].std()) < 0.08 and np.abs(np.diff(O[..., 0], axis=1)).max() < 0.9
    assert papel.tejer(Z, np.zeros((200, 300), bool), 100, 100, 100) is None
