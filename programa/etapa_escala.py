# Escala de la habitación con muebles de medida conocida (cuando el cliente NO ha dicho la altura del techo).
# El programa pone la escala suponiendo un techo de 2,50 m; si la casa tiene 2,40 o 2,70 todo sale un 4–8 % mal,
# y si el techo no se ve en el vídeo el error puede ser mucho mayor. Las mesas de comedor y de escritorio miden casi
# siempre 0,72–0,78 m de alto: si las hay, dicen cuánto mide de verdad el techo.
import numpy as np

ALTO_MESA = 0.75


def factor(objetos):
    """factor por el que habría que multiplicar todas las medidas (None si no hay con qué medirlo)"""
    hs = []
    for o in objetos:
        b = o["caja"]; larg = max(b["sx"], b["sy"]); corto = min(b["sx"], b["sy"]); alto = b["z1"] - max(0.0, b["z0"])
        if o["tipo"] == "mesa" and larg > 0.9 and corto > 0.5 and 0.45 < alto < 1.1:
            hs.append(alto)
    if not hs: return None, 0
    f = ALTO_MESA / float(np.median(hs))
    return f, len(hs)


def ejecutar(t, objetos):
    """Si hace falta, corrige la altura del techo supuesta y devuelve True para volver a medir."""
    from comun import CFG
    if not CFG.get("escala_por_mesas", False):   # APAGADO: probado en el banco (ronda 3) y empeoraba 3 de 4 casas (ver bitácora)
        return False
    e = t.estado()
    if e.get("altura_techo_usuario"):   # la puso el cliente: manda
        return False
    f, n = factor(objetos)
    if f is None: return False
    H = float(e.get("altura_techo") or 2.5)
    nuevo = float(np.clip(H * f, 2.2, 3.2))
    if abs(nuevo / H - 1) < 0.03: return False
    t.guardar_estado(altura_techo=round(nuevo, 3), escala_por=f"{n} mesa(s)")
    t.mensaje(f"Altura del techo corregida con {n} mesa(s): {H:.2f} → {nuevo:.2f} m")
    return True
