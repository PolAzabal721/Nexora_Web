# (1 ene) la escalera del pasillo, vista por la puerta, cruzaba la cocina entera
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from etapa_objetos import escalera_de_aire

B = dict(cx=0.0, cy=0.0, sx=3.2, sy=0.7, yaw=0.0, z0=0.0, z1=2.8); r = np.random.default_rng(0)
CAJA = np.c_[r.uniform(-2, 2, 90000), r.uniform(-1, 1, 90000), np.where(r.random(90000) < .5, r.uniform(0, .05, 90000), r.uniform(0, 2.5, 90000))]


def _hueco(X): zs = (X[:, 0] + 1.6) / 3.2 * 2.8; return X[(np.abs(X[:, 1]) > .35) | (np.abs(X[:, 2] - zs) > .2)]


def test_se_ve_a_traves(): assert escalera_de_aire(_hueco(CAJA), B, 2.5)


def test_la_de_verdad_se_queda():
    x = r.uniform(-1.6, 1.6, 20000); E = np.c_[x, r.uniform(-.35, .35, 20000), np.floor((x + 1.6) / .229) * .2 + .2]; assert not escalera_de_aire(np.vstack([E, _hueco(CAJA)]), B, 2.5)


def test_si_no_se_ha_mirado_no_opina(): assert not escalera_de_aire(CAJA[CAJA[:, 2] < .3], B, 2.5)
