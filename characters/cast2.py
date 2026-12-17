"""The supporting cast: every recurring character gets a signature look that tells you who they are before they speak.

Built on the real-anatomy birds (birds2.py, bats2.py) through their extras(n) hook, so each costume/prop is drawn in the
creature's own coordinates and moves, flips and animates with it.  cinema.py imports this last.

    Finch Elder ........ round spectacles, bushy white brows, a walking cane
    Hawk Captain ....... a navy officer's cap, a scar through the eye, medals and a gold epaulette
    Captain Heron ...... a red neckerchief (+ his straw hat and punting pole)
    Crane Master ....... a grey robe with a red sash, a long white beard, a bamboo staff
    Owl Court Herald ... a blue tabard with a snowflake crest, a rolled proclamation with a red ribbon
    Owl Queen .......... a necklace of ice crystals (+ her crown and shawl)
    Phoenix Elder ...... glowing eyes, bushy flame brows and a long beard of fire
    Eagle King ......... a gold royal collar with a ruby (+ crown and sash)
    Queen Vesper ....... a glowing echo-stone pendant
    Pelican Captain .... a brass whistle on a gold chain (+ navy cap)
The pigs' individual builds, skins and marks live in pigs2.PIG_TRAITS.
"""
import math

import cinema as C
import birds2 as B
import bats2 as BT
from cinema import DARK, WHITE
from birds2 import feather, _mul, _mix


def _circle(n, cx, cy, rx, ry, w=3, k=24):
    n.line([v for i in range(k + 1) for v in (cx + rx * math.cos(2 * math.pi * i / k), cy + ry * math.sin(2 * math.pi * i / k))], w)


# ------------------------------------------------------------------------------------------------ finch elder
class ElderFinch(B.RealChick):
    CREST = True

    def extras(self, n):
        r = self.r
        n.col((.97, .97, .98))                                                  # bushy white eyebrows
        feather(n, r * .44, r * .94, r * .8, r * 1.1, r * .15, r * .04)
        feather(n, r * .5, r * .98, r * .86, r * 1.0, r * .13, r * .04)
        feather(n, r * .82, r * .98, r * 1.08, r * 1.06, r * .12, r * .04)
        n.col((.97, .97, .98), .7)                                              # white wisps on the crown
        feather(n, r * .46, r * 1.0, r * .2, r * 1.2, r * .1, r * .03)
        n.col((.55, .62, .70), .25)                                             # round spectacles
        n.ell(r * .64, r * .72, r * .44, r * .46)
        n.ell(r * .91, r * .77, r * .32, r * .34)
        n.col((.30, .22, .16))
        _circle(n, r * .64, r * .72, r * .22, r * .23, max(2, r * .05))
        _circle(n, r * .91, r * .77, r * .16, r * .17, max(2, r * .045))
        n.line([r * .84, r * .76, r * .8, r * .78], 2)
        n.line([r * .42, r * .74, r * .1, r * .8], 2)                           # the arm to the ear
        n.col((.46, .31, .17))                                                  # a walking cane
        n.line([r * 1.02, -r * .94, r * .84, r * .1], max(4, r * .11))
        n.line([r * .84, r * .1, r * .92, r * .3, r * 1.06, r * .3, r * 1.12, r * .16], max(4, r * .1))
        n.col((.72, .62, .30))
        n.ell(r * 1.02, -r * .92, r * .12, r * .06)                             # the brass ferrule


# ------------------------------------------------------------------------------------------------ hawk captain
class HawkCaptain(B.RealHawk):
    HELMET = False

    def extras(self, n):
        r = self.r
        n.col((.13, .18, .36))                                                  # a navy officer's peaked cap
        n.ell(r * .94, r * .7, r * .84, r * .34)
        n.quad(r * .66, r * .62, r * 1.34, r * .72, r * 1.46, r * .6, r * .7, r * .52)
        n.col((.10, .14, .28))
        n.rect(r * .54, r * .62, r * .8, r * .1)
        n.col((1, .82, .25))
        n.ell(r * .92, r * .72, r * .2, r * .16)                                # the cap badge
        n.rect(r * .54, r * .66, r * .8, r * .04)
        n.col((.93, .84, .74), .95)                                             # a scar through the eye
        n.line([r * .96, r * .74, r * 1.14, r * .3], 3)
        for k in range(3):
            n.line([r * (1.0 + .05 * k) - r * .05, r * (.6 - .1 * k), r * (1.0 + .05 * k) + r * .05, r * (.6 - .1 * k) + r * .04], 2)
        n.col((1, .82, .25))                                                    # the gold epaulette
        n.ell(r * .18, r * .36, r * .44, r * .16)
        for k, c in enumerate(((.9, .2, .2), (.2, .55, 1), (.3, .85, .4))):     # medals on the chest
            n.col(c)
            n.rect(r * (.34 + .2 * k), -r * .02, r * .09, r * .3)
            n.col((1, .85, .3))
            n.ell(r * (.385 + .2 * k), -r * .06, r * .17, r * .17)


# ------------------------------------------------------------------------------------------------ herons
class CaptainHeron(B.RealHeron):
    def extras(self, n):
        r = self.r
        n.col((.82, .16, .16))                                                  # a red neckerchief
        n.ell(r * .92, r * .96, r * .34, r * .2)
        n.tri(r * .8, r * .9, r * 1.04, r * .9, r * .94, r * .56)
        n.col((.95, .8, .8), .7)
        n.ell(r * .88, r * .98, r * .06, r * .05)


class CraneMaster(B.RealHeron):
    def extras(self, n):
        r = self.r
        n.col((.30, .34, .42))                                                  # a grey robe over the body
        n.quad(r * .12, r * .44, r * .78, r * .38, r * .98, -r * .56, -r * .86, -r * .58)
        n.col((.40, .44, .54))
        n.quad(r * .22, r * .4, r * .62, r * .36, r * .42, -r * .56, -r * .3, -r * .56)
        n.col((.94, .92, .88))
        n.line([r * .12, r * .44, r * .44, r * .08, r * .78, r * .38], max(3, r * .08))        # the white collar
        n.col((.78, .12, .14))                                                  # the red sash and its knot
        n.quad(-r * .84, -r * .16, r * .96, -r * .08, r * .96, -r * .28, -r * .84, -r * .34)
        n.tri(r * .76, -r * .12, r * 1.08, -r * .02, r * .96, -r * .42)
        n.col((.97, .97, 1.0))                                                  # a long white beard of feathers
        feather(n, r * 1.0, r * 2.16, r * .96, r * 1.52, r * .16, r * .04)
        feather(n, r * 1.08, r * 2.14, r * 1.12, r * 1.4, r * .16, r * .04)
        feather(n, r * 1.16, r * 2.14, r * 1.28, r * 1.56, r * .14, r * .04)
        n.col((.95, .95, .97))                                                  # bushy brows
        feather(n, r * 1.0, r * 2.46, r * 1.3, r * 2.58, r * .12, r * .03)
        n.col((.40, .55, .26))                                                  # a bamboo staff
        n.line([r * 1.5, -r * 1.34, r * 1.12, r * 1.4], max(4, r * .1))
        n.col((.28, .40, .18))
        for k in range(5):
            t = k / 4.0
            n.ell(r * (1.5 - .38 * t), r * (-1.34 + 2.74 * t), r * .13, r * .06)


# ------------------------------------------------------------------------------------------------ owls
class HeraldOwl(B.RealOwl):
    def extras(self, n):
        r = self.r
        n.col((.22, .40, .78))                                                  # a blue tabard with white trim
        n.quad(-r * .56, r * .08, r * .56, r * .08, r * .46, -r * .92, -r * .46, -r * .92)
        n.col((.96, .96, 1.0))
        n.line([-r * .56, r * .08, -r * .46, -r * .92], 3)
        n.line([r * .56, r * .08, r * .46, -r * .92], 3)
        n.line([-r * .46, -r * .92, r * .46, -r * .92], 3)
        for a in (0, 60, 120):                                                  # the snowflake crest
            ang = math.radians(a)
            n.line([-math.cos(ang) * r * .22, -r * .38 - math.sin(ang) * r * .22, math.cos(ang) * r * .22, -r * .38 + math.sin(ang) * r * .22], 3)
        n.col((.96, .92, .8))                                                   # a rolled proclamation with a red ribbon
        n.push()
        n.tr(r * .86, -r * .46)
        n.rot(-14)
        n.rect(-r * .1, -r * .46, r * .2, r * .92)
        n.col((.82, .72, .5))
        n.ell(0, r * .46, r * .2, r * .1)
        n.ell(0, -r * .46, r * .2, r * .1)
        n.col((.8, .12, .14))
        n.rect(-r * .11, -r * .06, r * .22, r * .1)
        n.pop()


class QueenOwl(B.RealOwl):
    def extras(self, n):
        r = self.r
        for k in range(7):                                                      # a necklace of ice crystals
            a = math.pi * (.15 + .7 * k / 6.0)
            x, y = r * .62 * math.cos(a) * -1, -r * .12 - r * .34 * math.sin(a)
            n.col((.75, .92, 1.0), .95)
            n.tri(x - r * .07, y, x + r * .07, y, x, y - r * (.18 if k == 3 else .12))
        n.col((.9, .98, 1.0), .8)
        n.ell(0, -r * .42, r * .12, r * .12)


# ------------------------------------------------------------------------------------------------ phoenix elder
class PhoenixElder(B.RealPhoenix):
    def extras(self, n):
        r = self.r
        n.col((1, .9, .4), .35)                                                 # eyes that glow
        n.ell(r * 1.08, r * .62, r * .6, r * .6)
        n.col((1, .96, .8))                                                     # bushy brows of white-gold flame
        feather(n, r * .94, r * .78, r * 1.26, r * .98, r * .16, r * .04)
        feather(n, r * .86, r * .76, r * 1.1, r * 1.04, r * .14, r * .04)
        for k, c in enumerate(((1, .35, .1), (1, .6, .18), (1, .85, .4))):       # a long beard of fire
            n.col(c)
            feather(n, r * (1.14 + .1 * k), r * .26, r * (1.0 + .2 * k), -r * (.46 + .12 * k), r * .2, r * .04)


# ------------------------------------------------------------------------------------------------ royalty
class EagleKing(B.RealEagle):
    def extras(self, n):
        r = self.r
        n.col((1, .82, .22))                                                    # a gold royal collar with a ruby
        n.line([r * .46, r * .1, r * .66, -r * .08, r * .92, r * .02], max(4, r * .1))
        n.col((.9, .15, .2))
        n.ell(r * .68, -r * .06, r * .16, r * .16)


class VesperQueen(BT.RealBat):
    def extras(self, n):
        r = self.r
        n.col((.7, 1, 1), .3)                                                   # a glowing echo-stone pendant
        n.ell(0, r * .22, r * .56, r * .7)
        n.col((.4, 1, 1))
        n.tri(-r * .12, r * .22, r * .12, r * .22, 0, r * .52)
        n.tri(-r * .12, r * .22, r * .12, r * .22, 0, -r * .1)
        n.col((.9, 1, 1), .9)
        n.tri(-r * .05, r * .24, r * .02, r * .24, -r * .02, r * .4)
        n.col((.85, .72, .4))
        n.line([-r * .38, r * .62, 0, r * .52, r * .38, r * .62], 2)


# ------------------------------------------------------------------------------------------------ register
C.FACTORY.update({
    'elder': lambda: ElderFinch('elder', 36, (.62, .60, .58), (.92, .90, .86), (.45, .43, .42), z=4),
    'hawkc': lambda: HawkCaptain('hawkc', 84, z=8),
    'heron': lambda: CaptainHeron('heron', 46, z=5),
    'crane': lambda: CraneMaster('crane', 50, (.95, .95, .97), z=5, hat=False, crown=True),
    'herald': lambda: HeraldOwl('herald', 46, z=5),
    'queen': lambda: QueenOwl('queen', 62, True, z=5),
    'phoenix': lambda: PhoenixElder('phoenix', 56, z=5),
    'ekking': lambda: EagleKing('ekking', 84, True, z=7),
    'vesper': lambda: VesperQueen('vesper', 60, True, z=6),
})
try:
    import cinema2 as _c2

    class PelicanCaptain(_c2.Pelican):
        def extras(self, n):
            r = self.r
            n.col((.9, .72, .25))                                               # a brass whistle on a gold chain
            n.line([r * .46, r * .46, r * .62, r * .16, r * .86, r * .42], 2)
            n.rect(r * .6, r * .1, r * .26, r * .12)
            n.col((.7, .55, .18))
            n.ell(r * .84, r * .16, r * .1, r * .1)

    C.FACTORY['pelcap'] = lambda: PelicanCaptain('pelcap', 62, True, z=6)
except ImportError:
    pass
