# Los dos ajustes de las mesas en las 40 casas del banco, en Colab o Lightning (sin el PC). Cada casa calcula las cuatro
# combinaciones con las MISMAS detecciones, así que la comparación vale casa a casa aunque se repartan entre máquinas.
# Usa el detector de la rama «modelos» (Faster R-CNN): las notas NO se comparan con las del PC (RT-DETRv2).
#   python banco/nube_mesas.py <modelo.pth> <carpeta_salida> [primera] [ultima]     (posiciones de lista.json)
import sys, os, json, subprocess, shutil
AQUI = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.dirname(AQUI)
# 3.ª ronda (13 dic): filtros aún sin barrer contra los armarios y sillas de más (36 y 25) y los que faltan.
COMBIS = [{}, {"min_det_tipo": {"armario": 4}}, {"min_det_tipo": {"silla": 4}}, {"min_det_tipo": {"armario": 2, "mesa": 2}},
          {"nota_min_grupo": 0.2}, {"ruido_confianza": 0.45}, {"ruido_detecciones": 4}, {"poco_visto_frac": 0.5},
          {"poco_visto_silla": 0.4}, {"voto_tipo": {"armario": 0.25}}, {"partir_altos": False}, {"muebles_hasta_pared": False}]


def resumen(salida):
    casas = [json.load(open(os.path.join(salida, f))) for f in sorted(os.listdir(salida)) if f.endswith(".json")]
    buenas = [c for c in casas if c.get("notas") and None not in c["notas"]]
    print(f"casas puntuadas: {len(buenas)} (con error o sin nota: {len(casas) - len(buenas)})")
    for i, c in enumerate(COMBIS):
        if not buenas: break
        media = sum(b["notas"][i] for b in buenas) / len(buenas)
        sube = sum(b["notas"][i] > b["notas"][0] for b in buenas); baja = sum(b["notas"][i] < b["notas"][0] for b in buenas)
        print(f"{media:6.2f}  suben {sube:2d}  bajan {baja:2d}  {json.dumps(c)}")


def main(modelo, salida, primera=0, ultima=40):
    os.makedirs(salida, exist_ok=True)
    tmp = os.path.join(os.path.abspath(salida), "_tmp")
    lista = json.load(open(os.path.join(AQUI, "lista.json")))[int(primera):int(ultima)]
    env = dict(os.environ, COMBIS=json.dumps(COMBIS), RUNNER_TEMP=tmp)
    for n, h in enumerate(lista, 1):
        vid = h["video_id"]; res = os.path.join(salida, f"{vid}.json")
        if not os.path.exists(res):
            with open(os.path.join(salida, f"{vid}.log"), "w") as log:
                subprocess.run([sys.executable, "-u", os.path.join(AQUI, "nube_comparar.py"), vid, h["fold"], salida, os.path.abspath(modelo)],
                               cwd=PROG, env=env, stdout=log, stderr=subprocess.STDOUT)
            shutil.rmtree(os.path.join(tmp, "arkit", vid), ignore_errors=True)   # los datos de Apple ocupan mucho
            shutil.rmtree(os.path.join(PROG, "trabajos", f"arkit-{vid}"), ignore_errors=True)
        r = json.load(open(res)) if os.path.exists(res) else {"error": "no terminó"}
        print(f"[{n}/{len(lista)}] {vid} notas={r.get('notas')} min={r.get('minutos')} {r.get('error', '')}", flush=True)
    resumen(salida)


if __name__ == "__main__":
    main(*sys.argv[1:5])
