# Utilidades compartidas del programa "Salón 3D automático" (vídeo -> COLMAP -> Blender -> visor 360)
import json, os, subprocess, sys, time, threading

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "libs"))   # librerías extra instaladas por INSTALAR.bat


def cargar_config():
    ruta = os.path.join(AQUI, "config.json")
    if not os.path.exists(ruta):
        ruta = os.path.join(AQUI, "config.ejemplo.json")
    with open(ruta, encoding="utf8") as f:
        c = json.load(f)
    c.setdefault("trabajos", os.path.join(AQUI, "trabajos"))
    if os.name != "nt" and ":\\" in c["trabajos"]:   # leído desde Linux (pruebas sin Blender): la carpeta de trabajos está al lado
        c["trabajos"] = os.path.join(os.path.dirname(AQUI), os.path.basename(c["trabajos"].replace("\\", "/")))
    os.makedirs(c["trabajos"], exist_ok=True)
    return c


CFG = cargar_config()


# ------------------------------------------------------------------ modelos de mirar fotos sin tarjeta gráfica
def _amx():
    """¿el procesador sabe multiplicar en media precisión de golpe (AMX)? Solo entonces compensa"""
    try:
        import torch
        if hasattr(torch.cpu, "_is_amx_tile_supported"): return bool(torch.cpu._is_amx_tile_supported())
        return "amx_bf16" in open("/proc/cpuinfo").read()
    except Exception: return False


def _entera(r):
    """lo que devuelve el modelo, otra vez en precisión normal"""
    import torch
    if torch.is_tensor(r): return r.float() if r.dtype == torch.bfloat16 else r
    if isinstance(r, dict):
        for k in list(r.keys()):
            v = r[k]; n = _entera(v)
            if n is not v: r[k] = n
        return r
    return type(r)(_entera(v) for v in r) if type(r) in (tuple, list) else r


def acelera(m):
    """(24 dic) sin gráfica y con un procesador que lo permita, GroundingDINO y SAM van más del doble de rápido en media precisión y ven lo mismo (las notas cambian menos de una centésima; al RT-DETR no le compensa)"""
    import torch
    if torch.cuda.is_available() or not CFG.get("media_precision", True) or not _amx(): return m
    f = m.forward

    def g(*a, **k):
        with torch.autocast("cpu", dtype=torch.bfloat16): r = f(*a, **k)
        return _entera(r)
    m.forward = g; return m


class Trabajo:
    """Carpeta de un trabajo: videos/, fotos/, colmap/, medidas.json, objetos.json, escena.json, resultado/ y estado.json"""

    def __init__(self, tid):
        self.id = tid
        self.dir = os.path.join(CFG["trabajos"], tid)
        os.makedirs(self.dir, exist_ok=True)
        self._lock = threading.Lock()

    def ruta(self, *p):
        return os.path.join(self.dir, *p)

    def estado(self):
        try:
            with open(self.ruta("estado.json"), encoding="utf8") as f:
                return json.load(f)
        except Exception:
            return {"id": self.id, "fase": "nuevo", "progreso": 0, "mensajes": [], "peticiones": [], "objetos": []}

    def guardar_estado(self, **cambios):
        with self._lock:
            e = self.estado()
            e.update(cambios)
            e["actualizado"] = time.strftime("%Y-%m-%d %H:%M:%S")
            tmp = self.ruta("estado.json.tmp")
            with open(tmp, "w", encoding="utf8") as f:
                json.dump(e, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.ruta("estado.json"))
            return e

    def mensaje(self, texto):
        e = self.estado()
        e["mensajes"] = (e.get("mensajes") or [])[-60:] + [time.strftime("%H:%M:%S ") + texto]
        self.guardar_estado(mensajes=e["mensajes"])
        self.log(texto)

    def log(self, texto):
        with open(self.ruta("proceso.log"), "a", encoding="utf8") as f:
            f.write(time.strftime("%H:%M:%S ") + texto + "\n")

    def run(self, *args, cwd=None, timeout=None):
        """Lanza un programa y guarda su salida en proceso.log"""
        self.log("$ " + " ".join(str(a) for a in args))
        t = time.time()
        with open(self.ruta("proceso.log"), "a", encoding="utf8") as f:
            r = subprocess.run([str(a) for a in args], stdout=f, stderr=subprocess.STDOUT, cwd=cwd, timeout=timeout,
                               creationflags=0x08000000 if os.name == "nt" else 0)
        self.log(f"-> código {r.returncode} en {time.time() - t:.0f} s")
        return r.returncode

    def leer(self, nombre, defecto=None):
        try:
            with open(self.ruta(nombre), encoding="utf8") as f:
                return json.load(f)
        except Exception:
            return defecto

    def escribir(self, nombre, datos):
        with open(self.ruta(nombre), "w", encoding="utf8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=1)
