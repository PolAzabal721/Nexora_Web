# (24 dic, Pol: «no lo vayas a hacer todo el rato con las mismas casas») Casas NUEVAS para las rondas de dibujo: una por vivienda, de viviendas que no están en ningún otro grupo del banco (ni enseñar, ni medir, ni examen).
# Se usan de seis en seis, en el orden de la lista, y una vez mirada una casa queda gastada (banco/reparto.json).
#   python banco/elegir_dibujo.py <metadata.csv> [cuántas] [mas]  → banco/lista_dibujo.json   (mas: se añaden al final otras tantas, de viviendas que tampoco están ya en ella; el orden de las que hay no se toca)
import sys, os, json, csv, random, urllib.request
AQUI = os.path.dirname(os.path.abspath(__file__)); URL = "https://docs-assets.developer.apple.com/ml-research/datasets/arkitscenes/v1/raw"
CUPO = dict(salon=0.34, cocina=0.24, dormitorio=0.22, comedor=0.12, bano=0.08)


def clase(L):
    if "bed" in L: return "dormitorio"
    if {"stove", "oven", "refrigerator", "dishwasher"} & set(L) and L.count("cabinet") >= 3: return "cocina"
    if "sofa" in L: return "salon"
    if {"toilet", "bathtub"} & set(L): return "bano"
    if "table" in L and L.count("chair") >= 2: return "comedor"
    return None


def main(meta, n=60, mas=False):
    F_ = os.path.join(AQUI, "lista_dibujo.json"); antes = json.load(open(F_)) if mas else []
    R = [r for r in csv.DictReader(open(meta)) if r["is_in_threedod"] == "True" and r["visit_id"] not in ("NA", "", None)]; V = {r["video_id"]: r["visit_id"] for r in R}; ya = set()
    for f in ("lista.json", "lista_val.json", "lista_val2.json", "lista_val3.json"): ya |= {V.get(c["video_id"]) for c in json.load(open(os.path.join(AQUI, f)))}
    ya |= {q["visit_id"] for q in antes} | {V.get(q["video_id"]) for q in antes}; P = {}
    for r in R:
        if r["visit_id"] not in ya: P.setdefault(r["visit_id"], []).append(r)
    az = random.Random(2412 + len(antes)); K = sorted(P); az.shuffle(K); falta = {k: round(v * n) for k, v in CUPO.items()}; L = []
    for k in K:
        if not any(v > 0 for v in falta.values()): break
        r = az.choice(sorted(P[k], key=lambda r: r["video_id"]))
        try: la = [d["label"] for d in json.load(urllib.request.urlopen(f"{URL}/{r['fold']}/{r['video_id']}/{r['video_id']}_3dod_annotation.json", timeout=30))["data"]]
        except Exception: continue
        c = clase(la)
        if c is None or falta[c] <= 0 or len(la) < (3 if c == "bano" else 6): continue
        try: urllib.request.urlopen(urllib.request.Request(f"{URL}/{r['fold']}/{r['video_id']}/vga_wide.zip", method="HEAD"), timeout=30)
        except Exception: continue
        falta[c] -= 1; L.append(dict(video_id=r["video_id"], visit_id=k, clase=c, fold=r["fold"], muebles=len(la)))
    # en cada ronda de seis, clases distintas
    G = {}; [G.setdefault(q["clase"], []).append(q) for q in L]; S = []
    while any(G.values()): S += [G[c].pop(0) for c in sorted(G, key=lambda c: -len(G[c])) if G[c]]
    json.dump(antes + S, open(F_, "w"), indent=0); print(len(P), "viviendas sin estrenar;", len(S), "elegidas", {c: sum(q["clase"] == c for q in S) for c in CUPO})


if __name__ == "__main__": main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 60, "mas" in sys.argv)
