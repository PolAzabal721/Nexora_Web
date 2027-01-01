"""(1 ene, Pol: «es como que duplica sillas») Una silla de ruedas que se mueve mientras se graba sale dos veces: la buena y su fantasma, pegada a ella. En la nube la buena tiene todos los puntos y el fantasma, cuatro sueltos y el suelo a la vista.
Aquí se quitan dos cosas: la silla pegada a otra con menos de una quinta parte de sus puntos, y la silla o mesita cuyo sitio está vacío, con el suelo bien visto debajo.
En las 134 casas con nube de las rondas: 7 fuera, las 7 sobraban según Apple, y ninguna de las 326 buenas."""
import math
import numpy as np


def mirar(X, b):
    """→ (parte de la planta con algo encima, puntos de suelo por m² entre 400, puntos del mueble por m²)"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); q = X[:, :2] - [b["cx"], b["cy"]]; u, v = q @ [c, s], q @ [-s, c]; en = (np.abs(u) < b["sx"] / 2) & (np.abs(v) < b["sy"] / 2); z = X[:, 2]; A = b["sx"] * b["sy"]
    cu = en & (z > 0.2) & (z < b["z1"] + 0.05); G = np.histogram2d(u[cu] / b["sx"], v[cu] / b["sy"], 10, [[-0.5, 0.5]] * 2)[0]; return float((G >= 2).mean()), float((en & (z < 0.06)).sum() / A / 400), float(cu.sum() / A)


def quitar(t, objs, X, lejos=0.9, parte=0.18):
    """→ los objetos, sin los fantasmas"""
    S = [(o, *mirar(X, o["caja"])) for o in objs if o["tipo"] in ("silla", "mesita")]; fuera = []
    for o, lleno, suelo, n in S:
        b = o["caja"]; v = [m for q, _, _, m in S if q is not o and q["tipo"] == o["tipo"] == "silla" and math.hypot(q["caja"]["cx"] - b["cx"], q["caja"]["cy"] - b["cy"]) < lejos]
        if v and suelo > 3 and n < parte * max(v): por = f"pegada a otra silla y con {n / max(v):.0%} de sus puntos: es la misma, movida"
        elif lleno < 0.15 and suelo > 8: por = f"en su sitio no hay nada ({lleno:.0%} de la planta) y se ve el suelo"
        else: continue
        fuera.append(o); t.log(f"{o.get('nombre')} fuera: {por}")
    return [o for o in objs if not any(o is f for f in fuera)]
