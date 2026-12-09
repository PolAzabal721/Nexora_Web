# Servidor del PC: recibe los vídeos desde la web, los pone en cola, los procesa uno a uno y sirve los resultados.
# Arranque: ARRANCAR.bat  (o: python servidor.py)
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # el Python portátil no añade la carpeta del script
import os, sys, json, time, uuid, threading, subprocess, re, base64, queue
from aiohttp import web
from comun import CFG, Trabajo, AQUI

COLA = queue.Queue()
EN_MARCHA = {"id": None}
ESTADO_SRV = {"url": CFG.get("url_publica") or "", "arranque": time.strftime("%Y-%m-%d %H:%M")}
CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "content-type, x-pin", "Access-Control-Allow-Methods": "GET, POST, PUT, OPTIONS"}


def pin_ok(req):
    return req.headers.get("x-pin", "") == str(CFG.get("pin", ""))


def j(datos, status=200):
    return web.json_response(datos, status=status, headers=CORS, dumps=lambda d: json.dumps(d, ensure_ascii=False))


@web.middleware
async def cors(req, handler):
    if req.method == "OPTIONS":
        return web.Response(headers=CORS)
    r = await handler(req)
    r.headers.update(CORS)
    return r


async def pagina(req):
    """la página para subir vídeos, servida por el propio PC (no hace falta tocar la web)"""
    return web.FileResponse(os.path.join(AQUI, "pagina_subida.html"))


async def inicio(req):
    if "text/html" in req.headers.get("accept", ""):
        raise web.HTTPFound("/subir")
    return j({"ok": True, "programa": "Salón 3D automático", "en_marcha": EN_MARCHA["id"], "en_cola": COLA.qsize()})


async def crear(req):
    if not pin_ok(req): return j({"error": "código incorrecto"}, 403)
    datos = await req.json() if req.can_read_body else {}
    tid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    t = Trabajo(tid); os.makedirs(t.ruta("videos"), exist_ok=True)
    t.guardar_estado(id=tid, fase="subiendo vídeos", progreso=0, nombre=(datos.get("nombre") or "Habitación")[:60],
                     altura_techo=datos.get("altura_techo"), altura_techo_usuario=bool(datos.get("altura_techo")), mensajes=[], peticiones=[], objetos=[])
    return j({"id": tid})


async def subir(req):
    """PUT /api/trabajos/{id}/videos/{nombre}?parte=k&total=n  (trozos de hasta 20 MB)"""
    if not pin_ok(req): return j({"error": "código incorrecto"}, 403)
    tid = req.match_info["id"]; nombre = re.sub(r"[^\w.\-]", "_", req.match_info["nombre"])[:80]
    t = Trabajo(tid)
    if not os.path.exists(t.ruta("estado.json")): return j({"error": "no existe"}, 404)
    parte = int(req.query.get("parte", 0))
    destino = t.ruta("videos", nombre + ".parte")
    with open(destino, "ab" if parte > 0 else "wb") as f:
        async for trozo in req.content.iter_chunked(1 << 20):
            f.write(trozo)
    if parte + 1 >= int(req.query.get("total", 1)):
        os.replace(destino, t.ruta("videos", nombre))
        t.mensaje(f"Vídeo recibido: {nombre} ({os.path.getsize(t.ruta('videos', nombre)) / 1e6:.0f} MB)")
    return j({"ok": True})


async def empezar(req):
    if not pin_ok(req): return j({"error": "código incorrecto"}, 403)
    tid = req.match_info["id"]; t = Trabajo(tid)
    e = t.estado()
    # si es un trabajo ya hecho al que se añaden vídeos: se rehace desde los fotogramas
    if e.get("fase") in ("terminado", "error"):
        import shutil
        for d in ("fotos", "colmap", "texturas", "mallas", "resultado", "recortes"):
            shutil.rmtree(t.ruta(d), ignore_errors=True)
        for f in ("colmap.json", "medidas.json", "objetos.json", "objetos_idx.npz", "nube.npz", "camaras.json", "escena.json", "revision.json"):
            try: os.remove(t.ruta(f))
            except FileNotFoundError: pass
    t.guardar_estado(fase="en cola", progreso=1, peticiones=[], error=None)
    COLA.put(tid)
    return j({"ok": True, "posicion": COLA.qsize()})


async def lista(req):
    if not pin_ok(req): return j({"error": "código incorrecto"}, 403)
    out = []
    for tid in sorted(os.listdir(CFG["trabajos"]), reverse=True)[:40]:
        e = Trabajo(tid).estado()
        out.append({k: e.get(k) for k in ("id", "nombre", "fase", "progreso", "actualizado", "error")})
    return j(out)


async def ver(req):
    t = Trabajo(req.match_info["id"])
    if not os.path.exists(t.ruta("estado.json")): return j({"error": "no existe"}, 404)
    return j(t.estado())


def trabajador():
    while True:
        tid = COLA.get(); EN_MARCHA["id"] = tid
        try:
            subprocess.run([sys.executable, os.path.join(AQUI, "tuberia.py"), tid], cwd=AQUI)
        finally:
            EN_MARCHA["id"] = None


def tunel():
    """túnel gratuito de Cloudflare: da una dirección https pública que apunta a este PC"""
    exe = os.path.join(AQUI, "cloudflared.exe")
    if CFG.get("url_publica") or not os.path.exists(exe):
        return
    p = subprocess.Popen([exe, "tunnel", "--no-autoupdate", "--url", f"http://localhost:{CFG['puerto']}"], stderr=subprocess.PIPE, text=True,
                         creationflags=0x08000000 if os.name == "nt" else 0)
    for linea in p.stderr:
        m = re.search(r"https://[\w\-]+\.trycloudflare\.com", linea)
        if m:
            ESTADO_SRV["url"] = m.group(0); print("Dirección pública:", ESTADO_SRV["url"]); publicar_url(ESTADO_SRV["url"])
            break
    for _ in p.stderr:   # seguir leyendo para que no se bloquee
        pass


def publicar_url(url):
    """escribe la dirección del túnel en la web (subir-video/servidor.json) para que la página sepa dónde enviar"""
    tok = CFG.get("github_token"); repo = CFG.get("github_repo", "PolAzabal721/Nexora_Web"); ruta = "subir-video/servidor.json"
    rama = CFG.get("github_rama", "subir-video")   # nunca en main: la web publicada no se toca sin permiso
    if not tok:
        return
    import urllib.request
    h = {"Authorization": "Bearer " + tok, "Accept": "application/vnd.github+json", "User-Agent": "salon3d"}
    sha = None
    try:
        r = urllib.request.urlopen(urllib.request.Request(f"https://api.github.com/repos/{repo}/contents/{ruta}?ref={rama}", headers=h))
        sha = json.load(r).get("sha")
    except Exception:
        pass
    cuerpo = {"message": "servidor salon3d: nueva dirección", "branch": rama,
              "content": base64.b64encode(json.dumps({"url": url, "desde": time.strftime("%Y-%m-%d %H:%M")}).encode()).decode()}
    if sha: cuerpo["sha"] = sha
    try:
        urllib.request.urlopen(urllib.request.Request(f"https://api.github.com/repos/{repo}/contents/{ruta}", data=json.dumps(cuerpo).encode(), headers=h, method="PUT"))
        print("Dirección publicada en la web")
    except Exception as e:
        print("No pude publicar la dirección:", e)


async def info(req):
    return j(ESTADO_SRV)


def app():
    a = web.Application(middlewares=[cors], client_max_size=64 * 1024 * 1024)
    a.add_routes([web.get("/", inicio), web.get("/subir", pagina), web.get("/api/servidor", info), web.post("/api/trabajos", crear), web.get("/api/trabajos", lista),
                  web.get("/api/trabajos/{id}", ver), web.put("/api/trabajos/{id}/videos/{nombre}", subir),
                  web.post("/api/trabajos/{id}/empezar", empezar)])
    a.router.add_static("/trabajos/", CFG["trabajos"], show_index=False)
    return a


if __name__ == "__main__":
    # retomar trabajos que se quedaron a medias si se apagó el PC
    for tid in sorted(os.listdir(CFG["trabajos"])):
        if tid.startswith("prueba"): continue
        if Trabajo(tid).estado().get("fase") not in (None, "terminado", "error", "subiendo vídeos", "nuevo"):
            COLA.put(tid)
    threading.Thread(target=trabajador, daemon=True).start()
    threading.Thread(target=tunel, daemon=True).start()
    print(f"Servidor en http://localhost:{CFG['puerto']}/subir")
    web.run_app(app(), port=CFG["puerto"], print=None)
