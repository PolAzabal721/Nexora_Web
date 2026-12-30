"""(24 dic, Pol: «no vaya a ser que se las aprenda de memoria») los grupos de casas no se mezclan"""
import json, os

B = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "banco"); L = lambda f: json.load(open(os.path.join(B, f), encoding="utf8")); V = lambda f: {c["video_id"] for c in L(f)}


def test_ninguna_casa_en_dos_grupos():
    F = ["lista.json", "lista_val.json", "lista_val2.json", "lista_val3.json", "lista_dibujo.json"]
    for i, a in enumerate(F):
        for b in F[i + 1:]: assert not V(a) & V(b), (a, b)
    d = L("lista_dibujo.json"); assert len({c["visit_id"] for c in d}) == len(d)


def test_el_examen_no_se_ha_tocado_y_ninguna_casa_se_dibuja_dos_veces():
    R = L("reparto.json"); ex = V("lista_val.json"); D = [c for r in R["dibujo"]["rondas"] for c in r["casas"]]; g = R["dibujo"]["gastadas_antes_del_plan"]; assert len(D) == len(set(D)) and not set(D) & set(g) and not (set(D) | set(g)) & ex
    for r in R["reglas"].values(): assert not set(r["hecha_con"]) & ex and not set(r["comprobada_en"]) & ex and not set(r["hecha_con"]) & set(r["comprobada_en"])
    orden = [c["video_id"] for c in L("lista_dibujo.json")]; assert D == orden[:len(D)]


def test_solo_se_lanzan_las_casas_de_la_ultima_ronda():
    """(30 dic) el archivo lee TODAS las líneas sin almohadilla: la ronda 13 se llevó también las doce casas de la 12"""
    r = L("reparto.json")["dibujo"]["rondas"][-1]; H = [l.split() for l in open(os.path.join(B, "lanzar_dibujos.txt"), encoding="utf8") if l.strip() and not l.startswith("#")]; assert len(H) == 1 and len(H[0]) == len(set(H[0])) and set(H[0]) <= set(r["casas"] + r["repetidas"])
