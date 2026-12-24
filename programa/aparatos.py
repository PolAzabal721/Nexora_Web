"""(24 dic) Qué aparato es el de la encimera y de qué está hecho por fuera: una exprés, una de cápsulas y una de filtro no se parecen en nada, y el acero junto a una bombilla sale marrón en las fotos."""
import numpy as np
from PIL import Image

CLASE = {"cafetera": {"expres": ["an espresso machine with a portafilter", "a semi-automatic espresso coffee machine"], "capsulas": ["a capsule coffee machine", "a small Nespresso coffee maker"], "filtro": ["a drip coffee maker with a glass carafe", "a filter coffee machine with a glass jug"], "italiana": ["a stovetop moka pot"]},
         "tostadora": {"tostadora": ["a toaster", "a toaster with slots on top"], "otra": ["a kettle", "a box", "a bread bin"]},
         "microondas": {"mandos": ["a microwave oven with two round knobs"], "teclas": ["a microwave oven with a digital keypad"], "otra": ["a cardboard box", "a television", "a printer"]},
         "altavoz": {"redondo": ["a cylindrical smart speaker covered in fabric", "a round wireless speaker"], "barra": ["a soundbar"], "caja": ["a rectangular bookshelf speaker", "a wooden box loudspeaker"], "otra": ["a cardboard box", "a kitchen container", "a trash can"]},
         "impresora": {"impresora": ["a printer", "a multifunction inkjet printer with scanner"], "otra": ["a cardboard box", "a microwave oven", "a stereo"]}}
ACABADO = {"acero": ["a stainless steel kitchen appliance", "a brushed metal appliance"], "negro": ["a black plastic appliance", "a glossy black appliance"], "blanco": ["a white plastic appliance"], "color": ["a red kitchen appliance", "a pastel coloured retro kitchen appliance"]}


def reconocer(tipo, fotos):
    """→ (clase, voto, acabado, voto) o None si no se ve claro (se queda la caja con su foto)"""
    import verificador, plantas
    if tipo not in CLASE: return None
    I = [Image.fromarray(np.ascontiguousarray(f)).convert("RGB") for f in fotos][:4]; I = [i for i in I if min(i.size) >= 24]
    if not I: return None
    M = verificador._siglip(); e = plantas._notas(M, I, CLASE[tipo]); k = max(e, key=e.get)
    if k == "otra" or e[k] < (0.45 if len(CLASE[tipo]) > 2 else 0.6): return None
    a = plantas._notas(M, I, ACABADO); q = max(a, key=a.get); return k, round(e[k], 2), q if a[q] > 0.45 else None, round(a[q], 2)
