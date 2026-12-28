"""(26 dic) la funda de una almohada con dibujo lleva su dibujo; la lisa, no"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import camas


def test_dibujo_o_lisa():
    r = np.random.default_rng(0); yy, xx = np.mgrid[0:60, 0:90]; so = 0.75 + 0.25 * np.sin(xx / 40.0)[..., None]      # la sombra de un pliegue, en todas
    li = np.clip(np.array([205, 90, 60]) * so + r.normal(0, 4, (60, 90, 3)), 0, 255).astype(np.uint8); assert camas.con_dibujo(li) is None
    fl = np.where((((xx // 9) + (yy // 9)) % 2)[..., None] == 0, [210, 50, 30], [235, 180, 60]) * so; z = camas.con_dibujo(np.clip(fl + r.normal(0, 4, fl.shape), 0, 255).astype(np.uint8)); assert z is not None and z.shape == (60, 90, 3)
    ra = np.where(((xx // 6) % 2)[..., None] == 0, [230, 228, 222], [90, 92, 98]) * so; assert camas.con_dibujo(ra.astype(np.uint8)) is not None and camas.con_dibujo(ra.astype(np.uint8), True) is None
    bl = np.clip(np.array([228, 224, 216]) * (0.7 + 0.3 * np.cos(yy / 30.0)[..., None]) + r.normal(0, 3, (60, 90, 3)), 0, 255).astype(np.uint8); assert camas.con_dibujo(bl) is None


if __name__ == "__main__": test_dibujo_o_lisa(); print("bien")
