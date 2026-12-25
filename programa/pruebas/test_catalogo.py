"""Si la web de un material no responde, vale el siguiente que más se parece: el suelo no se queda sin hacer."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import catalogo, suelos


def test_si_no_responde_vale_el_siguiente(monkeypatch):
    def material(i, vertical=False):
        if i != "c": raise OSError("no contesta")
        return dict(color="c.jpg", m=1.0)
    monkeypatch.setattr(catalogo, "material", material); L = {k: dict(fuente="acg") for k in "abc"}; monkeypatch.setattr(catalogo, "lista", lambda: L)
    assert catalogo.primero([("a", .9), ("b", .8), ("c", .7)])[0] == "c" and catalogo.primero([("a", .9), ("b", .8)]) is None and catalogo.primero([]) is None


def test_una_baldosa_apenas_jaspeada():
    r = np.random.default_rng(0); d = np.clip(180 + r.normal(0, 25, (300, 300, 1)).repeat(3, 2), 0, 255).astype(np.uint8); g = lambda f: suelos.pintar_baldosa(.4, .4, [216, 193, 162], [200, 180, 150], d, fuerza=f)[0][20:140, 20:140, 0].astype(float).std()
    assert 1 < g(.2) < .4 * g(1.0)


def test_una_moqueta_lisa_no_sale_a_nubes():
    from scipy import ndimage
    r = np.random.default_rng(0); n = 512; pelo = r.normal(0, 30, (n, n)); nube = ndimage.gaussian_filter(r.normal(0, 1, (n, n)), 40, mode="wrap"); nube *= 12 / nube.std(); a = np.clip(150 + pelo + nube, 0, 255).astype(np.uint8)[..., None].repeat(3, 2)
    gordo = lambda z: ndimage.gaussian_filter(np.asarray(z)[..., 0].astype(float), 30, mode="wrap").std(); fino = lambda z: (np.asarray(z)[..., 0] - ndimage.gaussian_filter(np.asarray(z)[..., 0].astype(float), 4, mode="wrap")).std(); b = catalogo.pareja(a)
    assert gordo(b) < 0.25 * gordo(a) and fino(b) > 0.9 * fino(a) and abs(b.mean() - a.mean()) < 2
