"""Habitaciones inventadas para enseñar a quitar la luz. Cada una: superficies de colores AL AZAR (no los típicos), varias fotos, y en cada foto una mezcla de ventana y bombillas, sombras, exposición, balance de blancos y curva del móvil.
Se sabe el color de verdad de cada superficie porque lo hemos puesto nosotros. Nada sale de casas ni de vídeos reales."""
import numpy as np
LUM = np.array([.2126, .7152, .0722])


def colores(r, n):
    """n colores lineales: cualquier tono, de gris a vivo, de negro a blanco"""
    import colorsys
    h, s, v = r.random(n), r.beta(1.0, r.uniform(.8, 2.2), n), r.uniform(0.12, 0.97, n)
    if r.random() < .6:                                                       # una casa con un tono que manda, el que sea (toda de madera, toda azul…): que casi todo tire a un color no quiere decir que sea la luz
        q = r.random(n) < r.uniform(.3, .85); h = np.where(q, (r.random() + r.normal(0, r.uniform(.02, .08), n)) % 1, h)
    c = np.array([colorsys.hsv_to_rgb(*q) for q in zip(h, s, v)]); return np.clip(c, .02, 1) ** 2.2


def luz(r, kelvin):
    """tono de una luz, aproximado, con el verde o el magenta que meten algunas"""
    t = np.log(kelvin / 6500.0); return np.exp(np.array([-0.62 * t, 0.0, 1.05 * t]) + np.array([0, r.normal(0, .04), 0]))


def habitacion(r, smin=8, smax=32):
    S, F = int(r.integers(smin, smax)), int(r.integers(4, 11)); A = colores(r, S); techo = r.random() < .9
    if techo: A[0] = np.clip(r.uniform(.72, .9) * np.exp(r.normal(0, .025, 3)), 0, 1) if r.random() < .88 else A[0]
    ven, bom = luz(r, r.uniform(5000, 9500)), luz(r, r.uniform(2300, 4200)); pb = r.beta(.7, .7); X = np.full((S, F, 3), np.nan)
    w0 = r.beta(1.2, 1.2, S)                                                  # lo cerca que está cada cosa de la ventana
    for f in range(F):
        q = np.clip(pb + r.normal(0, .18), 0, 1); wb = r.uniform(.35, .9); ve = r.random(S) < .5
        if techo: ve[0] = r.random() < .6
        if ve.sum() < 3: ve[r.integers(0, S, 3)] = True
        w = np.clip(w0 + r.normal(0, .15, S), 0, 1)[:, None] * (1 - q); L = w * ven * r.uniform(1, 4) + q * bom + .04
        L = L * np.exp(r.normal(0, .35, (S, 1))); I = A * L; m = I[ve].mean(0); g = (m / (m @ LUM)) ** wb; lz = L[ve].mean(0); gl = (lz / (lz @ LUM)) ** wb; mez = r.random(); I = I / np.exp(mez * np.log(g) + (1 - mez) * np.log(gl))      # el móvil quita parte de la luz, a ojo
        I = I / np.percentile((I[ve] @ LUM), 75) * r.uniform(.22, .6); l = (I @ LUM)[:, None]; I = l + (I - l) * r.uniform(.95, 1.3); I = np.clip(I, 1e-3, None) ** r.uniform(.8, 1.15); I = np.clip(I * np.exp(r.normal(0, .04, I.shape)), 2e-3, 1.0)
        X[ve, f] = I[ve]
    return A, X, techo
