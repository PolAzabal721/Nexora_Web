import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pared_blanco as pb


class T: log = staticmethod(lambda *a: None)


def _e(c, L=(4.2, 3.5, 3.2, 3.8)): return dict(paredes=[dict(nombre=f"p{i}", a=[0, i], b=[l, i], color_liso=list(c)) for i, l in enumerate(L)])


def test_la_amarilla():
    e = _e([173, 164, 135]); C = dict(p0=[135, 113, 71], p1=[175, 147, 85], p2=[208, 179, 140], p3=[222, 186, 133]); S = pb.por_el_techo(T, e, C, [192, 172, 150], {}); z = S[0][1]; assert 185 < sum(z) / 3 < 210 and z[0] / z[2] > 1.33 and all(w["color_liso"] == z for w in e["paredes"])


def test_no_toca_lo_oscuro_ni_lo_ya_comparado():
    C = {f"p{i}": [113, 117, 80] for i in range(4)}; assert pb.por_el_techo(T, _e([99, 123, 101]), C, [178, 155, 127], {}) == []; C = {f"p{i}": [190, 170, 150] for i in range(4)}; assert pb.por_el_techo(T, _e([150, 148, 146]), C, [192, 172, 150], {"p0": [120, 120, 120]}) == []


def test_manda_la_mejor_iluminada():
    """(31 dic) lo medido de verdad en 47334597: dos paredes en sombra dejaban la cocina amarilla en verdoso oscuro"""
    C = dict(p0=[178, 149, 87], p1=[219, 187, 148], p2=[216, 179, 117], p3=[130, 107, 64]); e = _e([178, 168, 135], (4.5, 2.0, 2.6, 4.5)); assert pb.por_el_techo(T, e, C, [192, 172, 153], {}) == []
    z = pb.por_el_techo(T, e, C, [192, 172, 153], {}, mejor=True)[0][1]; print(z); assert 185 < sum(z) / 3 < 225 and 1.2 < z[0] / z[2] < 1.7


def test_mejor_iluminada_no_aclara_una_oscura():
    C = {f"p{i}": [113, 117, 80] for i in range(4)}; assert pb.por_el_techo(T, _e([99, 123, 101]), C, [178, 155, 127], {}, mejor=True) == []


def test_dos_pinturas_contra_el_mismo_rodapie():
    """(1 ene) 40958748: una oscura entre las claras dejaba en gris las blancas"""
    import etapa_detalle as ed, pared_blanco as pb
    class T:
        def log(self, *a): pass
    c = [182, 179, 170]; W = [dict(nombre=n, color_liso=list(c)) for n in "abcd"]
    Z = [dict(pared="a", largo=0.9, claro=1.04), dict(pared="b", largo=0.3, claro=1.1), dict(pared="c", largo=0.96, claro=3.5), dict(pared="d", largo=0.26, claro=8.7)]
    R = ed.paredes_por_rodapie(W, Z); assert R and min(W[0]["color_liso"]) > 205 and W[2].get("_otra_pintura") and W[3].get("_otra_pintura") and not W[0].get("_otra_pintura")
    W[2]["color_liso"] = [50, 54, 58]; assert pb.las_otras_oscuras(T(), dict(paredes=W), ["c"]) == ["d"] and W[3]["color_liso"] == [50, 54, 58] and not any("_otra_pintura" in w for w in W)


def test_una_sola_pared_oscura_no_manda():
    """(1 ene) 47430402: cinco paredes sin ver cogían el marrón de una en sombra"""
    import etapa_detalle as ed
    W = [dict(nombre="e", _crudo=[93, 67, 40], color_liso=[76, 66, 57], l=2.5), dict(nombre="n", _crudo=[172, 150, 122], color_liso=[1, 1, 1], l=0.9), dict(nombre="o", _crudo=[176, 155, 126], color_liso=[1, 1, 1], l=0.8), dict(nombre="s", color_liso=[1, 1, 1], l=1.5)]
    ed.repartir_pinturas(W, lambda w: w["l"]); assert min(W[3]["_crudo"]) > 110 and max(W[0]["_crudo"]) < 100
    W = [dict(nombre="e", _crudo=[93, 67, 40], color_liso=[1, 1, 1], l=2.5), dict(nombre="e2", _crudo=[95, 68, 41], color_liso=[1, 1, 1], l=1.5), dict(nombre="n", _crudo=[172, 150, 122], color_liso=[1, 1, 1], l=1.9), dict(nombre="o", _crudo=[176, 155, 126], color_liso=[1, 1, 1], l=1.2), dict(nombre="s", color_liso=[1, 1, 1], l=1.5)]
    ed.repartir_pinturas(W, lambda w: w["l"]); assert max(W[4]["_crudo"]) < 110      # dos oscuras y más largas: sí
