"""(31 dic) Maneras de poner el color de las paredes, para probarlas en ensayo.py. Cada una recibe la escena y lo que se midió en las fotos: {paredes: {nombre: [r, g, b]}, techo: [r, g, b] o None}"""
import numpy as np


def _con_tono(c, q, tope=250):
    """la claridad de c con el tono q (en logaritmo, sin claridad)"""
    c = np.array(c, float); n = np.exp(q - q.mean()); n = n * (c @ [0.3, 0.59, 0.11]) / (n @ [0.3, 0.59, 0.11]); n = n * min(1.0, tope / n.max()); return [int(round(v)) for v in n]


def _tono(c): x = np.log(np.maximum(np.array(c, float), 6)); return x - x.mean()


def _pared_de_foto(e, crudo, quita):
    """el tono que tiene en las fotos, quitándole esa parte de lo que tiñe el techo blanco"""
    te = crudo.get("techo"); L = _tono(te) if te and min(te) > 80 else np.zeros(3)
    if np.ptp(L) > 0.42: L = L * 0.42 / np.ptp(L)
    for w in e["paredes"]:
        c = (crudo.get("paredes") or {}).get(w["nombre"])
        if not c or not w.get("color_liso") or any(w.get(k) for k in ("papel", "alicatado", "piedra", "ladrillo")): continue
        w["color_liso"] = _con_tono(w["color_liso"], _tono(c) - quita * L)
    return e


def pared_foto_33(e, crudo): return _pared_de_foto(e, crudo, 0.33)
def pared_foto_70(e, crudo): return _pared_de_foto(e, crudo, 0.70)


def techo_mejor(e, crudo):
    """la claridad y el tono de las paredes que nadie ha comparado con nada, por la pared mejor iluminada contra el techo"""
    import pared_blanco

    class T: log = staticmethod(lambda x: print("   ", x, flush=True))
    pared_blanco.por_el_techo(T, e, crudo.get("paredes") or {}, crudo.get("techo"), crudo.get("antes") or {}, mejor=True); return e
