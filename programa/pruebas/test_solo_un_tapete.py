import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import mesas


def test_tapete_o_mantel():
    f = lambda c, e: mesas.solo_un_tapete(dict(cuelga=c, encima=e, desnuda=1 - c - e)); assert f(.14, .73) and f(.17, .61) and not f(.60, .15) and not f(.48, .26) and not f(.44, .25) and not f(.30, .55)
