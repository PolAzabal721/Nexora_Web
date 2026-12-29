# (24 dic) Cabeceros y pieceros de cama según su clase (lo carga constructor_blender.py con exec): de forja con barrotes y bolas, de madera maciza o de barrotes de madera.
# Marco de la cama: x a lo ancho (−W…W), la cabecera en y = +L y los pies en y = −L
def _barrotes(nm, W, y, z0, z1, arco, m, bola, n=None, r=0.0075, poste=0.021):
    """un lado de forja: dos postes con su bola, larguero arriba (recto o en arco), otro abajo y barrotes entre los dos"""
    P = []; zt = z1 - (0.05 if bola else 0.0); zl = z0 + 0.16 * (z1 - z0) if z0 > 0.1 else 0.26
    for s in (-1, 1):
        P += [cil(nm + "_poste", (s * W, y, 0.0), (s * W, y, zt), poste, m, seg=28), torno(nm + "_anillo", [(poste, 0), (poste * 1.45, 0.006), (poste * 1.45, 0.014), (poste, 0.02)], bola or m, c=(s * W, y, zt - 0.035), seg=28)]
        if bola: P += [cil(nm + "_cuello", (s * W, y, zt), (s * W, y, zt + 0.018), poste * 0.6, bola, seg=20), esferas(nm + "_bola", [(s * W, y, zt + 0.018 + poste * 1.35, 1.0)], poste * 1.55, bola, seg=28)]
    zs = lambda x: zt - 0.07 + arco * (1 - (x / W) ** 2); K = 28; P.append(_tubo(nm + "_larguero", [(-W + 2 * W * k / K, y, zs(-W + 2 * W * k / K)) for k in range(K + 1)], 0.0125, bola or m, cerrado=False, seg=14)); P.append(cil(nm + "_larguero2", (-W, y, zl), (W, y, zl), 0.011, m, seg=18)); P.append(cil(nm + "_larguero3", (-W, y, zt - 0.17), (W, y, zt - 0.17), 0.009, m, seg=16)) if arco > 0.03 else None
    P = [p for p in P if p is not None]; n = n or max(5, round(2 * W / 0.125) - 1)
    for k in range(n):
        x = -W + 2 * W * (k + 1) / (n + 1); P.append(cil(nm + "_barrote", (x, y, zl), (x, y, zs(x)), r, m, seg=14)); P.append(torno(nm + "_nudo", [(r, 0), (r * 1.9, 0.008), (r * 1.9, 0.014), (r, 0.022)], bola or m, c=(x, y, (zl + zs(x)) / 2), seg=16))
    return P


def cama_armazon(o, W, L, zc, d, nm):
    """el armazón entero (sin colchón) de una cama de forja o de madera → piezas, o None si es tapizada o canapé"""
    k = d.get("clase"); y1, y0 = L + 0.005, -L - 0.005; hc = max(zc + 0.35, min(1.45, d.get("alto_cabecero", zc + 0.55))); hp = (max(zc + 0.08, d["piecero_visto"]["alto"]) if d.get("piecero_visto") else zc + 0.22) if d.get("con_piecero") else 0
    if k == "metal":
        c = d.get("color_armazon") or (232, 230, 224); cl = sum(c[:3]) / 3; m = mat(nm + "_forja", c, rough=0.36, coat=0.3) if cl > 140 or cl < 70 else mat(nm + "_forja", c, metal=1.0, rough=0.35); bo = mat("laton", (196, 152, 78), metal=1.0, rough=0.18) if d.get("bolas", "laton") == "laton" and (cl > 150 or cl < 70 and d.get("bolas")) else m; P = _barrotes(nm + "_cab", W, y1, 0.0, hc, 0.07, m, bo)
        if hp: P += _barrotes(nm + "_pie", W, y0, 0.0, max(hp, zc + 0.12), 0.05, m, bo)
        else: P += [cil(nm + "_pata", (s * W, y0, 0.0), (s * W, y0, zc - 0.20), 0.018, m, seg=20) for s in (-1, 1)]
        return P + [caja(nm + "_larguero_lado", s * W - 0.012, s * W + 0.012, y0, y1, zc - 0.26, zc - 0.20, m, bev=0.002) for s in (-1, 1)] + [caja(nm + "_somier", -W + 0.02, W - 0.02, y0 + 0.02, y1 - 0.02, zc - 0.245, zc - 0.205, mat("somier", (92, 74, 56), rough=0.8))]
    if k in ("madera", "barrotes"):
        c = d.get("color_armazon") or (150, 104, 64); m = acabado(nm + "_armazon", c); lac = not es_madera(c); P = []; t_ = 0.035
        def lado(n, y, h, zb):
            Q = [caja(n + "_montante", s * W - 0.035, s * W + 0.035, y - t_, y + t_, 0.0, h - 0.006, m, bev=0.006) for s in (-1, 1)] + [caja(n + "_copete", -W - 0.045, W + 0.045, y - t_ - 0.008, y + t_ + 0.008, h - 0.045, h, m, bev=0.008), caja(n + "_bajo", -W + 0.03, W - 0.03, y - 0.014, y + 0.014, zb, zb + 0.11, m, bev=0.004)]
            if k == "madera": Q += [caja(n + "_tablero", -W + 0.03, W - 0.03, y - 0.010, y + 0.010, zb + 0.10, h - 0.04, m)] + [caja(n + "_marco", x - 0.03, x + 0.03, y - 0.018, y + 0.018, zb + 0.10, h - 0.04, m, bev=0.004) for x in ([-W / 3, W / 3] if W > 0.6 else [0.0])]
            else: nb = max(5, round(2 * W / 0.13) - 1); Q += [caja(n + "_barrote", -W + 2 * W * (j + 1) / (nb + 1) - 0.016, -W + 2 * W * (j + 1) / (nb + 1) + 0.016, y - 0.010, y + 0.010, zb + 0.10, h - 0.04, m, bev=0.003) for j in range(nb)]
            return Q
        P += lado(nm + "_cab", y1 + 0.02, hc, zc - 0.22)
        if hp and hp > zc + 0.05: P += lado(nm + "_pie", y0 - 0.02, hp, 0.14)
        else: P += [caja(nm + "_testero", -W, W, y0 - 0.02, y0 + 0.01, 0.16, zc - 0.10, m, bev=0.004)] + [caja(nm + "_pata", s * (W - 0.04) - 0.03, s * (W - 0.04) + 0.03, y0 - 0.02, y0 + 0.04, 0.0, 0.18, m, bev=0.004) for s in (-1, 1)]
        return P + [caja(nm + "_costado", s * W - 0.014, s * W + 0.014, y0, y1, 0.17, zc - 0.09, m, bev=0.004) for s in (-1, 1)]
    return None
