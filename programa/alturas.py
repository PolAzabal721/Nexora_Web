"""(24 dic, Pol: «muebles con la altura mal calculada») La altura de verdad de cada mueble. La caja del detector se lleva también lo que hay encima (la tostadora, los libros, el ramo) y, en lo colgado, el azulejo de debajo.
Contra las medidas de Apple (123 muebles de 33 casas), el 35 % tenía la tapa a más de 12 cm de su sitio y los altos de cocina empezaban 20 cm más abajo de lo que empiezan. Aquí se mide con dos pistas de la nube:
hasta dónde llega su cara de pie (de golpe deja de haber puntos en ese plano) y a qué altura hay una superficie horizontal que cubre su planta. Solo para el dibujo: objetos.json no cambia."""
import math
import numpy as np

PASO = 0.02
DE_COCINA = 0.2          # premio a empezar donde empiezan los altos de cocina
VENTAJA = 0.1            # cuánto tiene que ganar la altura nueva a la que ya había para cambiarla
Z = np.arange(0.2, 2.62, PASO)
TIPOS = ("armario", "mueble_bajo", "estanteria", "electrodomestico", "mesa", "mesita")


def _local(b, X):
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; return c * d[:, 0] + s * d[:, 1], -s * d[:, 0] + c * d[:, 1]


def tapas(b, X, N, cel=0.05, m=0.02):
    """superficies que miran hacia arriba dentro de la planta → [(altura, qué parte de la planta cubre, qué parte de lo que no queda debajo de otra cosa)]"""
    lx, ly = _local(b, X); hx, hy = b["sx"] / 2, b["sy"] / 2; k = (abs(lx) < hx + m) & (abs(ly) < hy + m) & (N[:, 2] > 0.75) & (X[:, 2] > 0.12)
    if k.sum() < 15: return []
    nx, ny = max(2, round(2 * hx / cel)), max(2, round(2 * hy / cel)); c = np.clip(((lx[k] + hx) / (2 * hx) * nx).astype(int), 0, nx - 1) * ny + np.clip(((ly[k] + hy) / (2 * hy) * ny).astype(int), 0, ny - 1); z = X[k, 2]; T = nx * ny; L = []
    for q in np.arange(0.15, z.max() + 0.02, 0.01):
        a = np.unique(c[abs(z - q) < 0.018]); L.append((q, len(a) / T, len(a) / max(1, T - len(np.setdiff1d(c[z > q + 0.05], a)))))
    L = np.array(L); R = []
    for i in range(len(L)):
        if L[i, 1] <= 0.04 or L[i, 1] < L[max(0, i - 4):i + 5, 1].max(): continue
        if R and L[i, 0] - R[-1][0] < 0.045:
            if L[i, 1] > R[-1][1]: R[-1] = tuple(L[i])
        else: R.append(tuple(L[i]))
    return R


def caras(b, X, N, cel=0.05):
    """las caras de pie de la caja (el plano se deja mover ± 14 cm) → [(cuántos puntos, por alturas cada 2 cm qué parte del ancho tiene puntos)]"""
    lx, ly = _local(b, X); hx, hy = b["sx"] / 2, b["sy"] / 2; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); nx, ny = c * N[:, 0] + s * N[:, 1], -s * N[:, 0] + c * N[:, 1]; R = []
    for u, w, nw, hu, hw, sg in ((ly, lx, nx, hy, hx, 1), (ly, lx, nx, hy, hx, -1), (lx, ly, ny, hx, hy, 1), (lx, ly, ny, hx, hy, -1)):
        k = (abs(u) < hu) & (abs(w * sg - hw) < 0.16) & (nw * sg > 0.7) & (X[:, 2] > 0.05)
        if k.sum() < 30: continue
        q = w[k] * sg - hw; h, e = np.histogram(q, np.arange(-0.16, 0.17, 0.02)); i = int(np.convolve(h, [1, 1, 1], "same").argmax()); j = abs(q - (e[i] + e[i + 1]) / 2) < 0.045; n = max(2, round(2 * hu / cel))
        zz = (X[k, 2][j] / PASO).astype(int); uu = np.clip(((u[k][j] + hu) / (2 * hu) * n).astype(int), 0, n - 1); ok = zz < 130; M = np.zeros((130, n), bool); M[zz[ok], uu[ok]] = True; R.append((int(j.sum()), np.array([M[max(0, a - 2):a + 3].any(0).mean() for a in range(130)])))
    return R


def acaba(C, zs):
    """cuánto cae de golpe, a cada altura, lo que se ve de la cara de pie (lo de debajo menos lo de encima)"""
    D = np.zeros(len(zs))
    for m, p in C:
        for i, z in enumerate(zs): k = int(round(z / PASO)); D[i] = max(D[i], min(1, m / 120) * (p[max(2, k - 13):max(3, k - 1)].mean() - (p[k + 3:min(k + 13, 124)].mean() if k + 3 < 124 else 0)))
    return D


def empieza(C, zs):
    D = np.zeros(len(zs))
    for m, p in C:
        for i, z in enumerate(zs): k = int(round(z / PASO)); D[i] = max(D[i], min(1, m / 120) * (p[k + 2:min(k + 14, 124)].mean() - p[max(0, k - 13):max(1, k - 2)].mean()))
    return D


def cruce(C, z, sube, m=6):
    """afina a la raya: donde lo que se ve de la cara pasa por la mitad. (El perfil está ensanchado 2 casillas por cada lado: se descuentan)"""
    k = int(round(z / PASO)); best = None
    for n, p in C:
        a, b = p[max(2, k - 13):max(3, k - 2)].mean(), p[min(k + 3, 122):min(k + 13, 124)].mean(); d = (b - a if sube else a - b) * min(1, n / 120)
        if best is None or d > best[0]: best = (d, (a + b) / 2, p)
    if best is None or best[0] < 0.25: return z
    _, me, p = best; L = [i for i in range(max(2, k - m), min(k + m + 1, 123)) if (p[i - 1] < me <= p[i] if sube else p[i] >= me > p[i + 1])]
    if not L: return z
    i = min(L, key=lambda i: abs(i - k)); return (i + 2) * PASO if sube else (i - 1) * PASO


def medir(o, X, N, tope=2.6):
    """→ (dónde empieza, dónde acaba, seguridad de lo segundo); lo que no se ve claro se queda como estaba"""
    b = o["caja"]; z0, z1 = float(b["z0"]), float(b["z1"]); k = (abs(X[:, 0] - b["cx"]) < 0.5 * (b["sx"] + b["sy"]) + 0.2) & (abs(X[:, 1] - b["cy"]) < 0.5 * (b["sx"] + b["sy"]) + 0.2); X, N = X[k], N[k]
    if len(X) < 60: return z0, z1, 0.0
    C = caras(b, X, N); colgado = z0 > 0.6; n0, n1, nota = z0, z1, 0.0
    if colgado:                                                              # lo colgado: dónde empieza su cara, o su fondo visto desde abajo
        zs = np.arange(0.5, 2.2, PASO); lx, ly = _local(b, X); d = (abs(lx) < b["sx"] / 2) & (abs(ly) < b["sy"] / 2) & (N[:, 2] < -0.75); c = np.clip(((lx[d] + b["sx"] / 2) / 0.05).astype(int), 0, 99) * 100 + np.clip(((ly[d] + b["sy"] / 2) / 0.05).astype(int), 0, 99); T = max(2, round(b["sx"] / 0.05)) * max(2, round(b["sy"] / 0.05))
        s = empieza(C, zs) + 2.0 * np.array([len(np.unique(c[abs(X[d, 2] - z) < 0.025])) / T for z in zs]) - 0.3 * abs(zs - z0) + (DE_COCINA * np.exp(-((zs - 1.40) / 0.07) ** 2) if o["tipo"] == "armario" and z1 > 1.85 else 0); s[(zs < z0 - 0.35) | (zs > min(z0 + 0.35, z1 - 0.2))] = -9; i = int(s.argmax())
        if s[i] > 0.15 and s[i] > s[abs(zs - z0) < 0.05].max(initial=-9) + VENTAJA: n0 = float(cruce(C, zs[i], True))
    s = acaba(C, Z); cm = np.zeros(len(Z)); ex = {}
    for z, a, n in tapas(b, X, N):
        for i in np.where(abs(Z - z) < 0.031)[0]:
            if 1.1 * a + 0.5 * n > cm[i]: cm[i] = 1.1 * a + 0.5 * n; ex[i] = z
    if o["tipo"] in ("armario", "electrodomestico") and z0 < 0.3 and 0.97 < z1 < 1.45: s = s + 0.25 * np.exp(-((Z - 0.92) / 0.04) ** 2)      # con cosas encima, casi siempre es un mueble de cocina: su encimera
    s = s + cm - 0.3 * abs(Z - z1); s[(Z < max(n0 + 0.28 if colgado else 0, 0.25 if o["tipo"] in ("mesa", "mesita") else 0.3)) | (Z > z1 + 0.35) | (Z > tope)] = -9; i = int(s.argmax()); nota = float(s[i])
    if nota > 0.2 and nota > s[abs(Z - z1) < 0.05].max(initial=-9) + (VENTAJA if abs(Z[i] - z1) > 0.05 else 0): n1 = float(ex[i] if i in ex else cruce(C, Z[i], False))
    return n0, n1, nota


def corregir(t, objs, X, N, H=2.6, minimo=0.03):
    """pone en cada mueble la altura medida y lo apunta en el registro"""
    if N is None or len(X) == 0: return 0
    i = np.random.default_rng(0).permutation(len(X))[:120000]; X, N = np.asarray(X[i], float), np.asarray(N[i], float); n = 0; L = []
    for o in objs:
        if o["tipo"] not in TIPOS or o.get("altura_medida"): continue
        b = o["caja"]; a, z, s = medir(o, X, N, H - 0.02); o["altura_medida"] = round(s, 2)
        if z < b["z1"] - 0.5 and o["tipo"] in ("armario", "mueble_bajo", "estanteria"):      # (25 dic) una vitrina encima de su aparador: la repisa del de abajo parece la tapa, pero el mueble sigue
            if not o.get("dos_cuerpos"):
                from etapa_objetos import dos_cuerpos
                lx, ly = _local(b, X); q = (abs(lx) < b["sx"] / 2 - 0.05) & (abs(ly) < b["sy"] / 2 - 0.05) & (X[:, 2] > 0.05) & (X[:, 2] < b["z1"] + 0.02)
                if q.sum() > 200 and dos_cuerpos(X[q], b, z): o["dos_cuerpos"] = round(z, 2)
            if o.get("dos_cuerpos"): z = b["z1"]
        if o["tipo"] == "estanteria" and 0.2 < a < 1.05 and z - a > 1.0 and not o.get("balda"): a = 0.0      # (25 dic) una estantería de más de un metro de alto no cuelga: la tapa por abajo el sillón de delante
        if o["tipo"] == "mesa" and z < 0.62 <= b["z1"] < 0.92:                # (25 dic) una mesa de comer de cristal: la nube no ve el tablero, sino las patas y el suelo, y se quedaba de mesita. Solo baja si a esa altura hay de verdad un tablero, y nunca con sus sillas alrededor
            c_, s_ = math.cos(b["yaw"]), math.sin(b["yaw"]); cerca = sum(1 for q in objs if q["tipo"] == "silla" and max(abs(c_ * (q["caja"]["cx"] - b["cx"]) + s_ * (q["caja"]["cy"] - b["cy"])) - b["sx"] / 2, abs(-s_ * (q["caja"]["cx"] - b["cx"]) + c_ * (q["caja"]["cy"] - b["cy"])) - b["sy"] / 2) < 0.55)
            if cerca >= 2 or not any(abs(q[0] - z) < 0.04 and q[1] > 0.45 for q in tapas(b, X, N)): z = b["z1"]
        if z - a < 0.20 and o["tipo"] in ("armario", "mueble_bajo", "mesita", "electrodomestico") and z < 0.80: a = 0.0      # (29 dic) su tapa está por debajo (o a ras) de donde decían que empezaba: lo que estaba mal era eso, y salía un mueble plano, o del revés
        if abs(a - b["z0"]) < minimo and abs(z - b["z1"]) < minimo: continue
        L.append(f"{o.get('nombre') or o['tipo']}: {b['z0']:.2f}–{b['z1']:.2f} → {a:.2f}–{z:.2f}"); b["z0"], b["z1"] = a, z; n += 1
    if L: t.log("alturas medidas: " + "; ".join(L))
    return n
