# Afinador automático de las reglas de los muebles (banco de casas, PC de Pol).
# La parte cara (GroundingDINO viendo las fotos) ya está guardada en cada casa (detecciones.pkl); repetir solo las reglas
# (etapa_objetos) y la nota (evaluar) tarda segundos. Así que aquí se prueban muchas combinaciones de «perillas» y se
# queda la que más sube la nota media.
#   python banco/afinar.py [pasadas]
# - Trabaja sobre una COPIA de los trabajos (banco_pc/trabajos_afinar) para no pisar el bucle de rondas.
# - Ajusta con las casas de ENTRENO (las 16 primeras de lista.json) y comprueba con las de PRUEBA (las demás), que el
#   afinador no ha visto: si en prueba no sube, el cambio no vale (se habría «aprendido de memoria» las 16).
# - Método: descenso por coordenadas (cada perilla por turno, se prueba cada valor y se queda el mejor), 2 pasadas.
# - Deja banco_pc/afinar.log y banco_pc/afinar.json (mejor combinación, notas de entreno y prueba antes/después).
import sys, os, json, time, shutil, io, contextlib
AQUI = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.dirname(AQUI)
sys.path.insert(0, PROG); sys.path.insert(0, AQUI)
RAIZ = os.environ.get("BANCO_PC", r"C:\Users\Pol\Videos\pillao-render\banco_pc")
N_ENTRENO = 16

ESPACIO = {   # perilla: valores a probar (el primero es el de ahora)
    "nota_min_grupo": [0.0, 0.3, 0.34, 0.38, 0.42],
    "min_detecciones": [2, 3, 4],
    "union_solape": [0.3, 0.2, 0.4, 0.5],
    "voto_frac": [0.3, 0.2, 0.4, 0.5],
    "min_puntos": [400, 150, 250, 600],
    "ruido_detecciones": [3, 2, 4, 6],
    "ruido_confianza": [0.35, 0.3, 0.4, 0.45],
    "sillas_fuertes": [4, 0, 6, 8],
    "mesa_trozos_hueco": [0.05, 0.0, 0.1, 0.2],
    "ruido_respeta_grandes": [True, False],
    "mesa_trozos_altos": [True, False],
    "partir_altos": [True, False],
    "tele_fina": [True, False],
    "mesa_alta_pequena": [True, False],
    "muebles_hasta_pared": [True, False],
    "mesa_sin_patas": [True, False],
    "armario_bajo_mesita": [True, False],
}


def log(*a):
    l = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a); print(l, flush=True)
    open(os.path.join(RAIZ, "afinar.log"), "a", encoding="utf8").write(l + "\n")


_BASE = {}


def copiar(lista, orig, copia):
    """copia de los trabajos para afinar sin pisar el bucle (sin fotos); trae también las cachés nuevas de los detectores"""
    casas = []
    for h in lista:
        tid = f"arkit-{h['video_id']}"; src = os.path.join(orig, tid)
        if not os.path.exists(os.path.join(src, "detecciones.pkl")): continue   # casa aún sin pasar por una ronda
        dst = os.path.join(copia, tid)
        if not os.path.isdir(dst): shutil.copytree(src, dst, ignore=shutil.ignore_patterns("recortes", "*.jpg", "*.png"))
        for f in os.listdir(src):
            if f.startswith("detecciones") and f.endswith(".pkl") and (not os.path.exists(os.path.join(dst, f))
                    or os.path.getmtime(os.path.join(src, f)) > os.path.getmtime(os.path.join(dst, f))): shutil.copy2(os.path.join(src, f), dst)
        for f in ("medidas.json", "nube.npz", "camaras.json"):   # medidas al día (la regla de paredes cambia la caja)
            if os.path.exists(os.path.join(src, f)) and os.path.getmtime(os.path.join(src, f)) > os.path.getmtime(os.path.join(dst, f)): shutil.copy2(os.path.join(src, f), dst)
        casas.append(h)
    return casas


def _ini(copia):
    from comun import CFG
    CFG["trabajos"] = copia; CFG["recortes"] = False; CFG["sin_detectar"] = True   # el afinador nunca mira fotos
    _BASE.update(CFG)


def _una(args):
    """una casa con una combinación de perillas -> nota (en un proceso aparte: las 16 casas van a la vez)"""
    vid, cfg = args
    from comun import CFG, Trabajo
    import etapa_objetos, evaluar
    CFG.clear(); CFG.update(_BASE); CFG.update(cfg); tid = f"arkit-{vid}"   # cada prueba parte de la config de siempre
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            etapa_objetos.ejecutar(Trabajo(tid))
            return evaluar.ejecutar(tid, os.path.join(RAIZ, "arkit", vid)).get("nota")   # None: la casa no puntúa
    except Exception as e:
        return 0


def main(pasadas=2):
    from comun import CFG
    from multiprocessing import Pool
    lista = json.load(open(os.path.join(AQUI, "lista.json")))
    orig, copia = CFG["trabajos"], os.path.join(RAIZ, "trabajos_afinar")
    casas = copiar(lista, orig, copia)
    entreno = [h for h in casas if h in lista[:N_ENTRENO]]; prueba = [h for h in casas if h not in lista[:N_ENTRENO]]
    log(f"afinador: {len(entreno)} casas de entreno, {len(prueba)} de prueba, {len(ESPACIO)} perillas")
    # el segundo detector (OWLv2) entra como perilla si todas las casas tienen ya su caché (banco/owl_precalcular.py)
    if all(os.path.exists(os.path.join(copia, f"arkit-{h['video_id']}", "detecciones_owl.pkl")) for h in casas):
        ESPACIO["detector"] = ["gdino", "ambos", "owlv2"]
        ESPACIO["umbral_owl_nota"] = [0.0, 0.36, 0.42]
    base = {k: CFG.get(k, v[0]) for k, v in ESPACIO.items()}
    cache = {}
    pool = Pool(max(1, min(16, (os.cpu_count() or 4) - 4)), initializer=_ini, initargs=(copia,))

    def nota(cfg, grupo):
        falta = [h["video_id"] for h in grupo if (h["video_id"], tuple(sorted(cfg.items()))) not in cache]
        for vid, n_ in zip(falta, pool.map(_una, [(v, cfg) for v in falta])): cache[(vid, tuple(sorted(cfg.items())))] = n_
        tot = [cache[(h["video_id"], tuple(sorted(cfg.items())))] for h in grupo]
        tot = [x for x in tot if x is not None]
        return round(sum(tot) / max(1, len(tot)), 2)

    t0 = time.time()
    mejor = dict(base); m_nota = nota(mejor, entreno)
    log(f"de partida: entreno {m_nota}  ({round(time.time() - t0)} s por combinación)")
    orden = sorted(ESPACIO, key=lambda k: k != "detector")   # lo que más cambia, primero
    for p in range(pasadas):
        for k in orden:
            vals = ESPACIO[k]
            for v in vals:
                if v == mejor[k]: continue
                prueba_cfg = dict(mejor, **{k: v}); n_ = nota(prueba_cfg, entreno)
                if n_ > m_nota + 0.05:
                    log(f"  mejora: {k} {mejor[k]} -> {v}: entreno {m_nota} -> {n_}"); mejor, m_nota = prueba_cfg, n_
            json.dump(dict(mejor=mejor, entreno=m_nota), open(os.path.join(RAIZ, "afinar.json"), "w"), indent=1)
        log(f"fin pasada {p + 1}: entreno {m_nota}")
    res = dict(base=base, mejor=mejor, cambios={k: [base[k], v] for k, v in mejor.items() if v != base[k]},
               entreno=[nota(base, entreno), m_nota], prueba=[nota(base, prueba), nota(mejor, prueba)] if prueba else None,
               por_casa={h["video_id"]: [nota(base, [h]), nota(mejor, [h])] for h in casas})
    json.dump(res, open(os.path.join(RAIZ, "afinar.json"), "w"), indent=1)
    log(f"AFINADO: entreno {res['entreno'][0]} -> {res['entreno'][1]}; prueba {res['prueba']}; cambios {res['cambios']}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2)
