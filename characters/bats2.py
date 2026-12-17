"""Real bats for the story (cinema.py imports this at its very end, after birds2 and pigs2).

The old bat was a teddy bear with two oval paddles.  A bat's wing is a HAND: a thin skin membrane stretched between four very long
finger bones, a forearm and the body, with a scalloped trailing edge, a little thumb claw at the wrist, and veins.  Its body is
furred, its ears are huge, ribbed and rounded, its eyes are small and bright, its nose has a leaf, its mouth has needle fangs, and
its feet are hooked claws it hangs from.  Same hooks as before: wl/wr (wing rotations: spread a=22, fly a=28+-38, hang a=-84 wraps the
wings round the body), so every pose and cue (hang, idle, spread, fly) is unchanged.
"""
import math

import cinema as C
from cinema import DARK, WHITE

_OldBat = C.Bat


def _mul(c, k):
    return (min(1, c[0] * k), min(1, c[1] * k), min(1, c[2] * k))


def _bone(n, pts, w):
    n.line(pts, w)


class RealBat(_OldBat):
    """A bat seen from the front.  queen=True: Queen Vesper - bigger, darker, glowing eyes, a small gold crown."""

    def wing(self, n, side):
        r = self.r
        s = side
        skin = (.26, .16, .38) if self.queen else (.34, .22, .46)
        vein = (.50, .34, .66) if self.queen else (.58, .42, .74)
        bone = (.17, .10, .26)
        n.push()
        n.tr(s * r * .5, r * .5)                                                      # the shoulder
        w = n.rot(0)
        wr = (s * r * 1.45, r * .6)                                                   # the wrist
        tips = [(s * r * 2.6, r * .3), (s * r * 2.7, -r * .36), (s * r * 2.35, -r * .9), (s * r * 1.65, -r * 1.3)]    # the four finger tips
        hip = (s * r * .38, -r * 1.0)
        # the membrane: a fan of skin from the wrist to the finger tips, with scalloped (concave) edges between them
        n.col(skin, .96)
        prev = tips[0]
        for i in range(1, len(tips)):
            mid = ((prev[0] + tips[i][0]) / 2 - s * r * .22, (prev[1] + tips[i][1]) / 2 + r * .1)     # the edge sags inward between fingers
            n.tri(wr[0], wr[1], prev[0], prev[1], mid[0], mid[1])
            n.tri(wr[0], wr[1], mid[0], mid[1], tips[i][0], tips[i][1])
            prev = tips[i]
        mid = ((prev[0] + hip[0]) / 2 - s * r * .1, (prev[1] + hip[1]) / 2 + r * .05)
        n.tri(wr[0], wr[1], prev[0], prev[1], mid[0], mid[1])
        n.tri(wr[0], wr[1], mid[0], mid[1], hip[0], hip[1])
        n.tri(0, 0, wr[0], wr[1], hip[0], hip[1])                                     # the arm-to-hip panel
        n.tri(0, 0, hip[0], hip[1], 0, -r * .9)
        n.col(vein, .5)                                                               # fine veins in the membrane
        for t in tips[1:]:
            n.line([wr[0] * .85 + t[0] * .15, wr[1] * .85 + t[1] * .15, wr[0] * .45 + t[0] * .55, wr[1] * .45 + t[1] * .55], 2)
        n.line([s * r * .6, -r * .5, s * r * 1.2, -r * .35], 2)
        # the bones: arm, then the four long fingers (each a thin line, a joint on the way)
        n.col(bone)
        n.line([0, 0, s * r * .62, r * .2, wr[0], wr[1]], max(3, r * .13))
        for i, t in enumerate(tips):
            kx = wr[0] + (t[0] - wr[0]) * .5
            ky = wr[1] + (t[1] - wr[1]) * .5 + r * .06
            n.line([wr[0], wr[1], kx, ky, t[0], t[1]], max(2, r * .07))
        n.col(_mul(skin, 1.3))
        n.ell(wr[0], wr[1], r * .22, r * .22)                                         # the wrist
        n.col((.85, .82, .78))
        n.tri(wr[0] - s * r * .05, wr[1] + r * .08, wr[0] + s * r * .08, wr[1] + r * .08, wr[0] + s * r * .02, wr[1] + r * .34)    # the thumb claw
        n.pop()
        return w

    def build(self, n):
        r = self.r
        fur = (.28, .17, .42) if self.queen else (.36, .24, .50)
        fur2 = _mul(fur, 1.25)
        belly = (.72, .60, .80)
        self.frame(n)
        for sx in (-1, 1):                                                            # the hooked feet it hangs by
            n.push()
            n.tr(sx * r * .3, -r * .98)
            n.col((.82, .64, .66))
            n.ell(0, r * .06, r * .2, r * .2)
            n.col((.28, .22, .24))
            for k in (-1, 0, 1):
                n.tri(r * (.09 * k) - r * .03, -r * .02, r * (.09 * k) + r * .03, -r * .02, r * (.1 * k), -r * .2)
            n.pop()
        self.wl, self.wr = self.wing(n, -1), self.wing(n, 1)
        n.col(fur)
        n.ell(0, -r * .02, r * 1.4, r * 1.84)                                         # the body
        n.col(belly, .6)
        n.ell(0, -r * .26, r * .86, r * 1.1)
        n.col(fur2, .8)
        for k in range(7):                                                            # fur strokes down the chest
            x = -r * .36 + r * .12 * k
            n.line([x, r * .18, x + r * .02, -r * .5 - abs(k - 3) * r * .05], 2)
        n.col(fur)
        n.ell(0, r * .98, r * 1.46, r * 1.26)                                         # the head
        n.col(fur2, .75)
        n.ell(0, r * .8, r * .86, r * .62)                                            # the muzzle
        for sx in (-1, 1):                                                            # big ribbed ears
            n.col(fur)
            n.tri(sx * r * .84, r * 1.26, sx * r * .92, r * 2.32, sx * r * .16, r * 1.62)
            n.col((.88, .62, .78))
            n.tri(sx * r * .72, r * 1.38, sx * r * .8, r * 2.06, sx * r * .28, r * 1.56)
            n.col(_mul(fur, .55), .7)
            for k in range(3):
                n.line([sx * r * (.74 - .1 * k), r * (1.46 + .12 * k), sx * r * (.46 - .06 * k), r * (1.62 + .05 * k)], 2)
        for ex in (-.34, .34):                                                        # small bright eyes
            n.col(_mul(fur, .45))
            n.ell(r * ex, r * 1.04, r * .42, r * .36)
            if self.queen:
                n.col((1, .95, .5), .4)
                n.ell(r * ex, r * 1.04, r * .66, r * .6)
                n.col((1, .97, .62))
            else:
                n.col(WHITE)
            n.ell(r * ex, r * 1.04, r * .3, r * .3)
            n.col(DARK)
            n.ell(r * ex, r * 1.02, r * .16, r * .22)
            n.col(WHITE, .9)
            n.ell(r * (ex + .04), r * 1.08, r * .05, r * .05)
        n.col((.90, .55, .70))                                                        # the nose leaf
        n.tri(-r * .16, r * .76, r * .16, r * .76, 0, r * .98)
        n.ell(0, r * .72, r * .26, r * .14)
        n.col(_mul(fur, .4))
        n.line([-r * .22, r * .56, 0, r * .6, r * .22, r * .56], 2)                   # the mouth
        n.col(WHITE)
        n.tri(-r * .15, r * .58, -r * .06, r * .58, -r * .1, r * .36)                 # needle fangs
        n.tri(r * .15, r * .58, r * .06, r * .58, r * .1, r * .36)
        if self.queen:
            n.col((1, .85, .3))
            n.rect(-r * .42, r * 1.6, r * .84, r * .1)
            for dx in (-.28, 0, .28):
                n.tri(r * (dx - .12), r * 1.68, r * dx, r * (1.98 - abs(dx) * .5), r * (dx + .12), r * 1.68)
            n.col((.9, .2, .4))
            n.ell(0, r * 1.76, r * .1, r * .1)
        self.extras(n)
        n.pop()

    def extras(self, n):
        pass


C.Bat = RealBat
try:
    import cinema2 as _c2
    _c2.Bat = RealBat
except ImportError:
    pass
