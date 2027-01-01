import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ducha_alicatada as D

B = dict(cx=-.49, cy=-.93, sx=.9, sy=.76, yaw=0.0)


def test_tramo(): q = D.tramo(dict(a=[1.55, -1.31], b=[-.94, -1.31]), B); assert q and abs(q[1] - 2.49) < .05 and abs(q[1] - q[0] - .92) < .08; assert D.tramo(dict(a=[-.94, -1.31], b=[-.94, 1.16]), B) and D.tramo(dict(a=[1.55, 1.16], b=[1.55, -1.31]), B) is None and D.tramo(dict(a=[-.94, 1.16], b=[1.55, 1.16]), B) is None
