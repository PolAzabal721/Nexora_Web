# Orden de trabajo completo de un vídeo: python tuberia.py <id_trabajo>
# Cada etapa deja su resultado en la carpeta del trabajo; si se corta, al relanzar sigue donde iba.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # el Python portátil no añade la carpeta del script
import os, sys, traceback, time
from comun import CFG, Trabajo, AQUI
import etapa_fotos, etapa_colmap, etapa_medidas, etapa_objetos, etapa_escena, etapa_revision, etapa_visor, etapa_fichas, etapa_escala, escala_real


def ruta_blender():
    """La versión de la Microsoft Store (WindowsApps) no deja lanzarse desde otro programa: se usa una copia normal"""
    b = CFG["blender"]
    if "WindowsApps" in b:
        copia = os.path.join(os.path.dirname(AQUI), "herramientas", "blender_copia", "blender.exe")
        if not os.path.exists(copia):
            import shutil
            try: shutil.copytree(os.path.dirname(b), os.path.dirname(copia), dirs_exist_ok=True)
            except Exception as e:
                raise RuntimeError("Blender de la Microsoft Store no se puede lanzar desde aquí. Instala Blender normal (blender.org, gratis) "
                                   "o copia su carpeta y pon la ruta en config.json → blender") from e
        return copia
    return b


def blender(t, modo):
    r = t.run(ruta_blender(), "-b", "-P", os.path.join(AQUI, "constructor_blender.py"), "--", t.dir, modo)
    if r != 0:
        raise RuntimeError(f"Blender falló ({modo}); mira proceso.log")


def hecho(t, archivo):
    return os.path.exists(t.ruta(archivo))


def procesar(tid):
    t = Trabajo(tid)
    try:
        t.guardar_estado(fase="fotogramas", progreso=5, error=None)
        if not os.path.isdir(t.ruta("fotos")) or not os.listdir(t.ruta("fotos")):
            etapa_fotos.ejecutar(t)
        t.guardar_estado(fase="cámaras y profundidad (COLMAP)", progreso=12)
        if not hecho(t, "colmap.json"):
            etapa_colmap.ejecutar(t)
        t.guardar_estado(fase="medidas de la habitación", progreso=45)
        if not hecho(t, "medidas.json"):
            etapa_medidas.ejecutar(t)
        t.guardar_estado(fase="buscando muebles", progreso=52)
        if not hecho(t, "objetos.json"):
            obj = etapa_objetos.ejecutar(t)
            if etapa_escala.ejecutar(t, obj):   # la altura del techo supuesta no cuadraba con las mesas: volver a medir
                etapa_medidas.ejecutar(t); etapa_objetos.ejecutar(t)
            try: escala_real.corregir(t)                                      # (24 dic) el tamaño de verdad, por lo que miden los muebles
            except Exception as e_: t.log(f"tamaño real: {e_}")
        t.guardar_estado(fase="texturas reales", progreso=60)
        if not hecho(t, "escena.json"):
            etapa_escena.ejecutar(t)
        rondas = int(CFG.get("revision_intentos", 3))
        for r in range(rondas):
            t.guardar_estado(fase=f"Blender y revisión mueble a mueble ({r + 1}/{rondas})", progreso=65 + r * 6)
            blender(t, "solo_escena")
            cambios = etapa_revision.ejecutar(t, r)
            if cambios == 0:
                break
        # fichas foto-vs-modelo mueble a mueble: corrige luz y color de cada mueble y mira si llega al listón del salón hecho a mano
        for r in range(int(CFG.get("rondas_fichas", 3))):
            t.guardar_estado(fase=f"comparando cada mueble con su foto ({r + 1})", progreso=80 + r)
            blender(t, "fichas"); etapa_fichas.ejecutar(t)
            cal = t.estado().get("calidad") or {}
            if cal.get("aprobado"): break
        cal = t.estado().get("calidad") or {}
        if cal and not cal.get("aprobado"):
            t.mensaje("Aún no llegan al listón: " + ", ".join(cal.get("faltan", [])))
        t.guardar_estado(fase="render 360 final", progreso=85)
        blender(t, "todo")
        t.guardar_estado(fase="preparando el visor", progreso=95)
        etapa_visor.ejecutar(t)
        e = t.estado()
        t.guardar_estado(fase="terminado", progreso=100, terminado=time.strftime("%Y-%m-%d %H:%M"),
                         visor=f"resultado/visor/index.html", hay_peticiones=bool(e.get("peticiones")))
        t.mensaje("¡Terminado!" + (" Mira abajo lo que falta grabar para mejorarlo." if e.get("peticiones") else ""))
    except Exception as ex:
        t.log(traceback.format_exc())
        t.guardar_estado(fase="error", error=str(ex))
        t.mensaje("Error: " + str(ex))


if __name__ == "__main__":
    procesar(sys.argv[1])
