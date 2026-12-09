# Compara varias combinaciones de perillas casa por casa (usa la copia y las cachés del afinador; no mira fotos).
#   python banco/comparar.py [entreno|prueba] -> ver abajo
#   python banco/comparar.py '[{"detector": "gdino"}, {"detector": "ambos", "umbral_owl_nota": 0.42}]'
# Deja banco_pc/comparar.json con la nota de cada casa para cada combinación.
import sys, os, json, time
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(AQUI)); sys.path.insert(0, AQUI)
from afinar import _ini, _una, RAIZ, N_ENTRENO, copiar

if __name__ == "__main__":
    from multiprocessing import Pool
    cfgs = json.loads(sys.argv[1]); copia = os.path.join(RAIZ, "trabajos_afinar")
    lista = json.load(open(os.path.join(AQUI, "lista.json")))
    from comun import CFG
    casas = [h["video_id"] for h in copiar(lista, CFG["trabajos"], copia)]
    if len(sys.argv) > 2: casas = [v for v in casas if (sys.argv[2] == "entreno") == (v in [h["video_id"] for h in lista[:N_ENTRENO]])]
    pool = Pool(max(1, min(16, (os.cpu_count() or 4) - 4)), initializer=_ini, initargs=(copia,))
    res = []
    for c in cfgs:
        notas = pool.map(_una, [(v, c) for v in casas])
        val = [x for x in notas if x is not None]
        res.append(dict(cfg=c, media=round(sum(val) / max(1, len(val)), 2), casas=dict(zip(casas, notas))))
        print(time.strftime("%H:%M:%S"), json.dumps(c), "media", res[-1]["media"], flush=True)
    json.dump(res, open(os.path.join(RAIZ, "comparar.json"), "w"), indent=1)
