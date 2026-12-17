"""Real-bird anatomy for the story birds (cinema.py imports this at its very end).

The old chicks were two stacked balls with a blob for a wing.  A real bird has: a teardrop body that tapers into the tail, a
head on a short neck, an eye set on the SIDE of the head, a bill shaped for its life, a wing made of LAYERED feathers (small
coverts, then secondaries, then long primaries), a fanned tail of separate feathers, and thin legs with feathered thighs,
a tarsus and four toes with claws.  birdkit draws those parts; the classes below use them and keep every attribute the
poses animate (wl/wr wings, feet, eyes, mouth, brow, tint), so all cutscene cues work unchanged.
"""
import math

import cinema as C
from cinema import DARK, ORANGE, WHITE

_OldChick = C.Chick                      # the original class (RealChick replaces it in cinema's namespace at the bottom)


# ================================================================================================ the kit
def _mul(c, k):
    return (min(1, c[0] * k), min(1, c[1] * k), min(1, c[2] * k))


def _mix(a, b, t):
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


def feather(n, x0, y0, x1, y1, w0, w1=None):
    """One feather: a tapered blade from its base (x0, y0), width w0, to its tip (x1, y1), width w1."""
    dx, dy = x1 - x0, y1 - y0
    d = math.hypot(dx, dy) or 1.0
    px, py = -dy / d, dx / d
    w1 = w0 * .22 if w1 is None else w1
    mx, my = x0 + dx * .72, y0 + dy * .72                                       # widest a little before the tip, then rounded off
    n.quad(x0 + px * w0 / 2, y0 + py * w0 / 2, mx + px * w0 * .52, my + py * w0 * .52, mx - px * w0 * .52, my - py * w0 * .52,
           x0 - px * w0 / 2, y0 - py * w0 / 2)
    n.quad(mx + px * w0 * .52, my + py * w0 * .52, x1 + px * w1 / 2, y1 + py * w1 / 2, x1 - px * w1 / 2, y1 - py * w1 / 2,
           mx - px * w0 * .52, my - py * w0 * .52)


def covert_row(n, col, edge, pts, w, h):
    """A row of overlapping scale-like covert feathers: a dark rim first, then the lighter feather on top."""
    for x, y in pts:
        n.col(edge)
        n.ell(x, y - h * .04, w * 1.1, h * 1.1)
    for x, y in pts:
        n.col(col)
        n.ell(x, y, w, h)


def folded_wing(n, r, col, tip, L=1.25, spread=1.0):
    """A folded wing hanging from the shoulder (origin), tips pointing down: coverts over secondaries over long primaries."""
    edge, dark = _mul(col, .62), _mul(tip, .9)
    for k in range(6):                                                          # primaries: the longest, at the back
        f = k / 5.0
        n.col(dark if k % 2 else tip)
        feather(n, r * (-.04 - .12 * f), -r * .42, r * (-.26 + .46 * f) * spread, -r * L * (1.0 - .17 * f), r * .17, r * .07)
    for k in range(5):                                                          # secondaries
        f = k / 4.0
        n.col(_mix(col, tip, .5))
        feather(n, r * (-.12 + .24 * f), -r * .28, r * (-.2 + .36 * f), -r * L * .78, r * .2, r * .09)
    covert_row(n, col, edge, [(r * x, -r * .56) for x in (-.26, -.09, .09, .26)], r * .28, r * .34)
    covert_row(n, col, edge, [(r * x, -r * .34) for x in (-.2, 0, .2)], r * .30, r * .34)
    covert_row(n, col, edge, [(r * x, -r * .12) for x in (-.12, .12)], r * .34, r * .34)
    n.col(col)
    n.ell(0, r * .02, r * .6, r * .5)                                           # the wrist / arm


def tail_fan(n, r, base, tips, cols, w=.2):
    """A fan of separate tail feathers from the rump (base) to each tip."""
    for (tx, ty), c in zip(tips, cols):
        n.col(c)
        feather(n, base[0], base[1], tx, ty, r * w, r * w * .5)


def leg_and_foot(n, r, col=(.93, .62, .20), claw=(.30, .22, .16), L=.38):
    """A bird's leg at the foot's origin (ground level): the tarsus rises, four toes spread, each with a claw."""
    n.col(_mul(col, .9))
    n.quad(-r * .045, r * L, r * .045, r * L, r * .035, 0, -r * .035, 0)
    n.col(col)
    n.ell(0, r * .05, r * .13, r * .13)                                          # the heel joint
    for tx, ty, w in ((r * .36, -r * .02, .07), (r * .30, r * .07, .06), (r * .26, -r * .06, .06), (-r * .2, -r * .02, .06)):
        n.col(col)
        feather(n, 0, 0, tx, ty, r * w * 1.3, r * w * .8)
        n.col(claw)
        d = math.hypot(tx, ty) or 1
        n.tri(tx - ty / d * r * .02, ty + tx / d * r * .02, tx + ty / d * r * .02, ty - tx / d * r * .02,
              tx + tx / d * r * .1, ty + ty / d * r * .1 - r * .02)


# ================================================================================================ the chicks
class RealChick(_OldChick):
    """Piko, Zuzu, Bean, the Elder and the finches as real little songbirds: teardrop body, head on a neck, a conical bill, an
    eye on the side of the head, layered wings, a fanned tail and proper legs.  Same poses and hooks as the old Chick."""

    CREST, BILL, FORK, STREAKS, BARS, MASK = True, 1.0, False, False, False, None      # a finch overrides these

    def wing(self, n, side, col):
        r = self.r
        n.push()
        n.tr(r * (.10 if side > 0 else -.12), r * (.24 if side > 0 else .28))
        w = n.rot(0)
        n.rot(-62)                                                              # a folded wing lies back along the flank
        folded_wing(n, r, col, _mul(self.cols[0], .55 if side > 0 else .45), L=1.12)
        if self.BARS and side > 0:                                              # two pale wing bars across the coverts
            n.col(_mix(self.cols[1], (1, 1, 1), .35), .9)
            for y, wd in ((-.4, .5), (-.6, .46)):
                n.ell(0, r * y, r * wd, r * .09)
        n.pop()
        return w

    def _sil(self, n):
        """The silhouette: rump, breast, neck, head (drawn in the body colour, and again for the cold-tint overlay)."""
        r = self.r
        n.push(); n.tr(-r * .46, -r * .10); n.rot(-8); n.ell(0, 0, r * 1.1, r * .84); n.pop()
        n.push(); n.tr(r * .12, -r * .14); n.rot(16); n.ell(0, 0, r * 1.56, r * 1.36); n.pop()
        n.ell(r * .34, r * .32, r * .7, r * .86)
        n.ell(r * .54, r * .64, r * .88, r * .84)

    def build(self, n):
        r = self.r
        body, belly, acc = self.cols
        dark = _mul(body, .72)
        self.frame(n)
        self.feet = []
        for sd in (-1, 1):
            n.push()
            self.feet.append((n.tr(sd * r * .3, -r * .92), sd))
            leg_and_foot(n, r)
            n.pop()
        tips = ([(-r * 1.86, r * .36), (-r * 1.66, r * .18), (-r * 1.58, r * .02), (-r * 1.68, -r * .16), (-r * 1.84, -r * .32)] if self.FORK
                else [(-r * 1.8, r * .32), (-r * 1.86, r * .12), (-r * 1.84, -r * .08), (-r * 1.74, -r * .26), (-r * 1.58, -r * .42)])
        tail_fan(n, r, (-r * .8, 0), tips, [acc, dark, acc, dark, acc])
        self.wl = self.wing(n, -1, dark)                                          # the far wing
        n.col(body)
        self._sil(n)
        n.col(belly)                                                              # throat, breast and belly
        n.push(); n.tr(r * .2, -r * .3); n.rot(14); n.ell(0, 0, r * 1.0, r * .82); n.pop()
        n.ell(r * .46, r * .0, r * .66, r * .92)
        n.col(_mul(belly, .86), .55)
        for k, (x, y) in enumerate(((.05, -.1), (.3, -.28), (.55, -.2), (.15, -.45), (.42, -.5), (.68, -.1))):   # breast feather scallops
            n.line([r * x, r * y, r * (x + .08), r * (y - .06), r * (x + .17), r * y], 2)
        if self.STREAKS:                                                          # dark streaks down the breast and flank
            n.col(_mul(acc, .85), .8)
            for k, (x, y) in enumerate(((.3, .02), (.5, .1), (.7, 0), (.4, -.28), (.6, -.22), (.2, -.3), (.1, -.1), (.8, -.2))):
                n.line([r * x, r * y, r * (x - .02), r * (y - .22)], 3)
        if self.MASK:                                                             # a rosy face and breast patch (house finch)
            n.col(self.MASK, .9)
            n.ell(r * .7, r * .64, r * .6, r * .52)
            n.ell(r * .56, r * .0, r * .52, r * .56)
        self.tint_c = n.col((.45, .70, 1.0), 0.0, track=False)                     # goes blue with cold ('tint' 0-1)
        self._sil(n)
        if self.CREST:
            n.col(acc)                                                            # the crest: three swept-back feathers
            feather(n, r * .5, r * 1.0, r * .14, r * 1.5, r * .2, r * .05)
            feather(n, r * .58, r * 1.04, r * .44, r * 1.64, r * .22, r * .05)
            feather(n, r * .68, r * 1.0, r * .78, r * 1.52, r * .2, r * .05)
        if self.extra == 'band':                                                  # Zuzu: a green headband with ribbon ends
            n.col((.25, .70, .35))
            n.quad(r * .13, r * .94, r * .95, r * 1.08, r * .93, r * .92, r * .13, r * .8)
            n.tri(r * .14, r * .92, -r * .36, r * 1.04, -r * .08, r * .7)
            n.tri(r * .14, r * .86, -r * .3, r * .62, -r * .02, r * .6)
        if self.extra == 'cap':                                                   # Bean: a tiny blue cap (hawk academy)
            n.col((.25, .45, .85))
            n.ell(r * .5, r * 1.06, r * .94, r * .52)
            n.rect(r * .52, r * .98, r * .6, r * .1)
        self.eyes = []
        for ex, ey, ew, eh in ((.64, .72, .31, .35), (.91, .77, .21, .25)):
            n.push()
            n.tr(r * ex, r * ey)
            es = n.scl(1, 1)
            n.col(DARK, .5)
            n.ell(0, 0, r * ew * 1.2, r * eh * 1.2)                               # eyelid ring
            n.col(WHITE)
            n.ell(0, 0, r * ew, r * eh)
            n.push()
            pt = n.tr(r * .03, 0)
            n.col((.16, .10, .06))
            n.ell(0, 0, r * ew * .6, r * eh * .66)
            n.col(DARK)
            n.ell(0, 0, r * ew * .34, r * eh * .4)
            n.col(WHITE, .9)
            n.ell(r * ew * .1, r * eh * .14, r * ew * .16, r * ew * .16)
            n.pop()
            n.pop()
            self.eyes.append((es, pt))
        self.brow = n.col((.25, .08, .06), 0.0, track=False)                       # angry brows, shown by 'crack'
        n.line([r * .42, r * .98, r * .84, r * .86], max(3, r * .08))
        n.line([r * .84, r * .94, r * 1.05, r * .92], max(3, r * .07))
        bl = .93 + .57 * self.BILL                                                # a short stout seed-eater's bill
        n.col(ORANGE if self.BILL >= 1 else (.93, .78, .62))
        n.tri(r * .93, r * (.84 if self.BILL < 1 else .76), r * bl, r * .52, r * .93, r * .48)
        n.col((.80, .42, .10) if self.BILL >= 1 else (.62, .46, .34))
        n.line([r * .93, r * .5, r * (bl - .04), r * .52], 2)                      # the gape line
        n.col((.55, .28, .08))
        n.ell(r * 1.04, r * .62, r * .05, r * .04)                                 # nostril
        n.push()
        n.tr(r * .93, r * .5)
        self.mouth = n.rot(0)
        n.col((.95, .5, .1))
        n.tri(0, 0, r * (.5 if self.BILL >= 1 else .3), -r * .01, 0, -r * .18)
        n.pop()
        self.wr = self.wing(n, 1, body)                                           # the near wing
        self.extras(n)
        n.pop()

    def extras(self, n):
        pass                                                                      # costumes / props (see cast2.py)

    def animate(self, t):
        _OldChick.animate(self, t)
        p = self.pose
        if p == 'flap':                                                           # a flying finch: wings beat up-and-back / down
            a = 20 - 95 * (.5 + .5 * math.sin(t * 26))
            self.wr.angle, self.wl.angle = a, a * .9
        elif p in ('fall', 'scream', 'dangle', 'freeze'):                         # wings thrown up in alarm
            a = -64 + 18 * math.sin(t * (20 if p != 'dangle' else 6))
            self.wr.angle, self.wl.angle = a, a * .9
        elif p not in ('reach', 'sling'):                                         # both wings move together, side-on
            self.wl.angle = self.wr.angle * .9 - 5



class RealFinch(RealChick):
    """A finch: short stout bill, notched tail, two pale wing bars, a streaked breast and a rosy face - no crest."""
    CREST, BILL, FORK, STREAKS, BARS, MASK = False, .62, True, True, True, (.84, .36, .34)


def _real_finch(name, r=26, z=5):
    return RealFinch(name, r, (.72, .52, .32), (.96, .90, .72), (.52, .36, .20), z=z)


# ================================================================================================ raptors
def raised_wing(n, r, col, tip, L=1.9):
    """A spread wing pointing UP from the shoulder (origin): coverts, secondaries, and fingered primaries.  Rotating it by +angle
    sweeps it back (about +115 folds it along the body, +25 is up-and-back, ~+145 is a down-stroke)."""
    dark = _mul(tip, .85)
    top = L * r
    for k in range(7):                                                          # primaries: fingered, fanning from the wrist
        f = k / 6.0
        n.col(dark if k % 2 else tip)
        feather(n, r * (.2 - .12 * f), top * .5, r * (.46 - 1.0 * f), top * (1.0 - .2 * f), r * .21, r * .08)
    for k in range(5):                                                          # secondaries
        f = k / 4.0
        n.col(_mix(col, tip, .55))
        feather(n, r * (-.05 - .1 * f), top * .2, r * (-.45 - .3 * f), top * (.66 - .1 * f), r * .26, r * .1)
    edge = _mul(col, .62)
    for row, y in enumerate((.56, .42, .28)):                                   # coverts
        covert_row(n, col, edge, [(r * (.18 - .2 * i - .05 * row), top * y) for i in range(3)], r * .34, top * .18)
    n.col(col)
    n.ell(r * .06, top * .13, r * .72, top * .46)                               # the arm


class RealHawk(C.Hawk):
    """A raptor in profile (faces right): feathered 'trousers', yellow legs with talons, a hooked bill under a heavy brow ridge,
    a barred tail, and wings of real layered feathers.  Poses: perch/idle (wings folded), fly (flapping), glide/spread."""
    BODY = (.38, .26, .17)
    BELLY = (.90, .80, .64)
    HEAD = None                  # None = body colour
    TAIL = None
    HELMET = True                # the Hawk Patrol's grey helmet
    KING = False
    ALWAYS_FLY = True            # the old Hawk flapped whatever its pose was

    def __init__(self, name, r=84, z=0, king=False):
        self.king = king or self.KING
        C.Actor.__init__(self, name, r, z)

    def build(self, n):
        r = self.r
        body, belly = self.BODY, self.BELLY
        head = self.HEAD or body
        tail = self.TAIL or _mul(body, .8)
        dk = _mul(body, .68)
        self.frame(n)
        n.col((.97, .75, .2))                                                      # the legs, under everything
        for dx in (-.16, .22):
            n.push()
            n.tr(dx * r, -r * .98)
            leg_and_foot(n, r * .9, (.97, .78, .24), (.2, .16, .14))
            n.pop()
        for i, (tx, ty) in enumerate(((-1.95, .12), (-2.0, -.04), (-1.98, -.2), (-1.9, -.36), (-1.72, -.5))):   # barred tail fan
            n.col(tail if i % 2 else _mul(tail, .85))
            feather(n, -r * .86, -r * .02, r * tx, r * ty, r * .3, r * .17)
            n.col(_mul(tail, .5))
            n.quad(r * (tx * .86 + .1), r * (ty * .8), r * (tx * .86 + .28), r * (ty * .8 + .02), r * (tx * .86 + .28), r * (ty * .8 - .1), r * (tx * .86 + .1), r * (ty * .8 - .12))
        self.wb = self._wing(n, _mul(body, .62), _mul(body, .45), far=True)        # the far wing
        n.col(body)
        n.push(); n.tr(-r * .02, -r * .04); n.rot(14); n.ell(0, 0, r * 2.15, r * 1.08); n.pop()   # the body: breast high, tail low
        n.ell(r * .62, r * .26, r * .66, r * .62)                                  # neck
        n.col(belly)
        n.push(); n.tr(r * .32, -r * .22); n.rot(14); n.ell(0, 0, r * 1.22, r * .74); n.pop()
        n.col(_mul(body, .72), .55)
        for i in range(5):                                                         # barring on the breast
            n.line([r * (-.1 + .2 * i), -r * .02, r * (-.04 + .2 * i), -r * .34], 2)
        n.col(_mix(body, belly, .2))                                               # feathered thigh ('trousers')
        n.ell(r * .0, -r * .5, r * .62, r * .7)
        n.col(_mul(body, .6), .5)
        for i in range(3):
            n.line([-r * .22, -r * (.36 + .12 * i), r * .2, -r * (.36 + .12 * i)], 2)
        n.col(head)
        n.ell(r * .96, r * .44, r * .74, r * .64)                                  # head
        if self.HELMET:
            n.col((.55, .58, .64))
            n.ell(r * .94, r * .64, r * .76, r * .4)
        n.col(_mul(head, .55))
        n.quad(r * .74, r * .62, r * 1.34, r * .56, r * 1.32, r * .5, r * .78, r * .54)   # the heavy brow ridge
        n.col((1, .86, .22))
        n.ell(r * 1.2, r * .46, r * .24, r * .2)                                   # the cere
        n.col((.30, .28, .26))                                                     # hooked bill
        n.tri(r * 1.22, r * .54, r * 1.66, r * .34, r * 1.26, r * .22)
        n.tri(r * 1.52, r * .38, r * 1.66, r * .34, r * 1.55, r * .14)
        n.col((.18, .16, .15))
        n.line([r * 1.26, r * .3, r * 1.58, r * .3], 2)
        n.col((1, .88, .3))
        n.ell(r * 1.04, r * .49, r * .22, r * .22)                                  # the eye: yellow iris
        n.col(DARK)
        n.ell(r * 1.07, r * .49, r * .1, r * .13)
        if self.king:
            n.col((1, .82, .22))
            n.rect(r * .66, r * .68, r * .62, r * .1)
            for i in range(4):
                x = r * (.66 + .205 * i)
                n.tri(x, r * .78, x + r * .1, r * 1.08, x + r * .2, r * .78)
            n.col((.9, .2, .25))
            n.ell(r * .97, r * .73, r * .1, r * .1)
            n.col((.80, .12, .14))
            n.quad(-r * .5, r * .38, -r * .3, r * .48, r * .62, -r * .42, r * .42, -r * .52)       # a red sash
        self.wf = self._wing(n, body, _mul(body, .5), far=False)                    # the near wing
        self.extras(n)
        n.pop()

    def extras(self, n):
        pass

    def _wing(self, n, col, tip, far):
        r = self.r
        n.push()
        n.tr(-r * (.3 if far else .12), r * (.3 if far else .26))
        w = n.rot(0)
        raised_wing(n, r, col, tip, 1.85 if not far else 1.7)
        n.pop()
        return w

    def animate(self, t):
        p = self.pose
        if p == 'fly' or (self.ALWAYS_FLY and p not in ('perch', 'idle', 'spread', 'glide')):
            fl = math.sin(t * 8)
            self.wf.angle, self.wb.angle = 84 + 58 * fl, 72 + 55 * math.sin(t * 8 + .5)
            self.ay, self.arot = 6 * math.sin(t * 4), -6 + 3 * fl
        elif p in ('spread', 'glide'):
            self.wf.angle, self.wb.angle = 46 + 4 * math.sin(t * 9), 38 + 4 * math.sin(t * 9 + 1)
            self.ay = 3 * math.sin(t * 2)
        else:
            self.wf.angle, self.wb.angle, self.ay = 116, 124, 2 * math.sin(t * 1.6)


class RealEagle(RealHawk):
    """The Eagle Kings' kingdom: brown body, WHITE head and tail, a golden bill, and (king=True) a gold crown and a red sash."""
    HEAD = (.96, .94, .90)
    TAIL = (.96, .94, .90)
    HELMET = False
    ALWAYS_FLY = False

    def __init__(self, name, r=84, king=False, z=7):
        RealHawk.__init__(self, name, r, z, king)

    def build(self, n):
        RealHawk.build(self, n)


# ================================================================================================ the Phoenix
class RealPhoenix(C.Phoenix):
    """The Phoenix Elder: a fire bird in profile (faces right) with an S-curved neck, a crest of flame feathers, layered flame
    wings and three long flowing tail streamers.  Poses: idle (wing folded), fly (flapping), spread."""

    def build(self, n):
        r = self.r
        self.frame(n)
        n.col((1, .6, .2), .14)                                                    # a halo of heat
        n.ell(0, r * .3, r * 3.4, r * 2.6)
        n.col((.85, .6, .25))
        for dx in (-.15, .25):                                                     # legs
            n.push()
            n.tr(r * dx, -r * .95)
            leg_and_foot(n, r * .8, (.95, .66, .22), (.3, .2, .1))
            n.pop()
        self.tails = []
        for k, (c, ln, dy) in enumerate((((1, .30, .08), 2.7, -.22), ((1, .55, .12), 2.4, .06), ((1, .82, .28), 2.1, .3))):
            n.push()
            n.tr(-r * .8, r * dy * .4)
            tl = n.rot(0)
            for j in range(3):                                                     # each streamer is three flaming feathers
                n.col(_mix(c, (1, .95, .55), j * .25))
                feather(n, 0, r * (j - 1) * .12, -r * ln * (1 - .08 * j), r * ((dy - .1) + (j - 1) * .14), r * .3, r * .06)
            n.pop()
            self.tails.append((tl, k))
        n.col((.90, .30, .12))
        n.push(); n.tr(-r * .02, -r * .04); n.rot(16); n.ell(0, 0, r * 2.0, r * 1.2); n.pop()      # body
        n.ell(r * .66, r * .34, r * .62, r * .74)                                  # neck
        n.col((1, .78, .3))
        n.push(); n.tr(r * .3, -r * .22); n.rot(14); n.ell(0, 0, r * 1.2, r * .72); n.pop()
        n.col((1, .62, .2), .7)
        for i in range(5):
            n.line([r * (-.05 + .2 * i), -r * .04, r * (.02 + .2 * i), -r * .3], 2)
        n.col((.90, .30, .12))
        n.ell(r * .98, r * .56, r * .78, r * .66)                                  # head
        for k, c in enumerate(((1, .30, .08), (1, .55, .14), (1, .8, .3), (1, .92, .5))):          # flame crest feathers
            n.col(c)
            feather(n, r * (.74 + .1 * k), r * .84, r * (.4 + .27 * k), r * (1.62 + .1 * (k % 2)), r * .2, r * .04)
        n.col((1, .85, .3))
        n.tri(r * 1.3, r * .64, r * 1.86, r * .46, r * 1.32, r * .42)              # bill
        n.col((.8, .55, .15))
        n.line([r * 1.32, r * .5, r * 1.8, r * .48], 2)
        n.col((1, .9, .5))
        n.ell(r * 1.08, r * .62, r * .26, r * .26)
        n.col(DARK)
        n.ell(r * 1.11, r * .61, r * .12, r * .15)
        n.push()                                                                   # the wing: a spread fan of flame feathers
        n.tr(-r * .14, r * .3)
        self.wing = n.rot(0)
        raised_wing(n, r, (1, .5, .14), (1, .82, .24), 1.9)
        n.pop()
        self.extras(n)
        n.pop()

    def extras(self, n):
        pass

    def animate(self, t):
        p = self.pose
        self.ay = 3 * math.sin(t * 2.0)
        a = 112 + 4 * math.sin(t * 2.0)
        if p == 'fly':
            a, self.ay = 85 + 58 * math.sin(t * 8), 5 * math.sin(t * 4.5)
        elif p == 'spread':
            a = 50 + 6 * math.sin(t * 3)
        self.wing.angle = a
        for tl, k in self.tails:
            tl.angle = 9 * math.sin(t * 4 + k * 1.3)


# ================================================================================================ heron / crane
class RealHeron(C.Heron):
    """A heron or crane: a dagger bill, an S-curved neck of feathers, long plumes down the back, a layered folded wing and long
    legs with four toes.  Keeps the old poses: stand, pole, laugh, bow, strike."""

    def build(self, n):
        r, c = self.r, self.body
        dk = (c[0] * .7, c[1] * .7, c[2] * .75)
        light = (.90, .93, .97)
        self.frame(n)
        self.legs = []
        for sx in (-.28, .28):                                              # long thin legs with real feet
            n.push()
            lg = n.tr(r * sx, -r * .5)
            n.push()
            n.tr(0, -r * .86)
            leg_and_foot(n, r * .9, (.80, .62, .26), (.25, .2, .15), L=.96)
            n.pop()
            n.pop()
            self.legs.append((lg, sx))
        n.push()                                                            # the punting pole
        self.pole_t = n.tr(r * .5, r * .1)
        self.pole = n.rot(-55)
        self.pole_c = n.col((.45, .30, .16), 0.0, track=False)
        n.rect(-3, -r * 3.0, 6, r * 3.2)
        n.pop()
        crane = self.crown
        tailc = (.12, .12, .16) if crane else dk
        for i, (tx, ty) in enumerate(((-1.55, .5), (-1.5, .28), (-1.38, .08))):   # tail and long back plumes
            n.col(tailc if i != 1 else _mul(tailc, 1.3))
            feather(n, -r * .6, r * .3, r * tx, r * ty - r * .15, r * .28, r * .08)
        n.col(c)
        n.push(); n.tr(-r * .05, 0); n.rot(10); n.ell(0, 0, r * 1.75, r * 1.1); n.pop()     # body
        n.col(light)
        n.ell(r * .6, -r * .1, r * .72, r * .62)                             # chest
        n.col(_mul(c, .9))
        for k in range(5):                                                   # plumes hanging from the chest
            feather(n, r * (.35 + .12 * k), -r * .02, r * (.3 + .1 * k), -r * .62, r * .12, r * .04)
        n.col(c)
        n.line([r * .6, r * .3, r * .95, r * 1.0, r * .6, r * 1.7, r * 1.0, r * 2.2], max(5, r * .2))      # the S-curved neck
        n.col(light, .85)
        n.line([r * .66, r * .34, r * 1.0, r * 1.0, r * .66, r * 1.68], max(2, r * .07))
        n.col(c)
        n.ell(r * 1.05, r * 2.3, r * .62, r * .46)                           # head
        n.col(_mul(c, .6))
        feather(n, r * .8, r * 2.4, r * .1, r * 2.2, r * .1, r * .02)         # the black head plume
        feather(n, r * .84, r * 2.36, r * .16, r * 2.06, r * .1, r * .02)
        n.col((.97, .82, .25))
        n.tri(r * 1.3, r * 2.4, r * 2.35, r * 2.26, r * 1.3, r * 2.2)         # the dagger bill
        n.col((.85, .62, .18))
        n.line([r * 1.3, r * 2.3, r * 2.3, r * 2.26], 2)
        n.col((1, .9, .4))
        n.ell(r * 1.14, r * 2.35, r * .2, r * .2)
        n.col(DARK)
        n.ell(r * 1.17, r * 2.35, r * .09, r * .12)
        if self.hat:
            n.col((.90, .75, .38))                                           # straw hat
            n.ell(r * 1.05, r * 2.62, r * 1.3, r * .26)
            n.ell(r * 1.05, r * 2.74, r * .66, r * .42)
            n.col((.75, .22, .2))
            n.rect(r * .75, r * 2.66, r * .6, r * .08)
        if crane:                                                            # the crane's red crown patch
            n.col((.85, .12, .14))
            n.ell(r * .98, r * 2.52, r * .46, r * .22)
        n.push()                                                             # the folded wing: layered feathers lying back
        n.tr(r * .2, r * .22)
        n.rot(-78)
        folded_wing(n, r, _mul(c, .82) if not crane else light, (.12, .12, .16) if crane else _mul(c, .5), L=1.45, spread=.7)
        n.pop()
        self.extras(n)
        n.pop()

    def extras(self, n):
        pass


# ================================================================================================ owls
class RealOwl(C.Owl):
    """An owl seen from the front: a heart-shaped facial disc, forward eyes ringed in dark, a small hooked beak, chevron-barred
    chest, layered folded wings and feathered feet with talons."""

    def wing(self, n, side):
        r = self.r
        n.push()
        n.tr(side * r * .72, r * .36)
        w = n.rot(0)
        n.rot(side * 14)
        n.push()
        n.scl(.8, 1.0)
        folded_wing(n, r, (.80, .82, .88), (.50, .54, .64), L=1.45)
        n.pop()
        n.pop()
        return w

    def build(self, n):
        r = self.r
        self.frame(n)
        for sx in (-.4, .4):                                                 # feathered feet with talons
            n.push()
            n.tr(r * sx, -r * 1.02)
            n.col((.92, .93, .97))
            n.ell(0, r * .05, r * .46, r * .3)
            n.col((.24, .2, .18))
            for k in (-1, 0, 1):
                n.tri(r * (.14 * k) - r * .05, -r * .02, r * (.14 * k) + r * .05, -r * .02, r * (.16 * k), -r * .2)
            n.pop()
        self.wl, self.wr = self.wing(n, -1), self.wing(n, 1)
        n.col((.95, .96, 1.0))
        n.ell(0, 0, r * 1.75, r * 2.05)                                      # body
        n.col((.80, .83, .90), .85)                                          # chevron barring on the breast and belly
        for row, y in enumerate((-.1, -.3, -.5, -.7, -.88)):
            for dx in (-.5, -.25, 0, .25, .5):
                n.line([r * (dx - .1), r * (y + .06), r * dx, r * (y - .02), r * (dx + .1), r * (y + .06)], 2)
        n.col((.97, .98, 1.0))
        n.ell(0, r * .52, r * 1.5, r * .95)                                  # the head
        n.col((.95, .96, 1.0))
        n.tri(-r * .78, r * .8, -r * .66, r * 1.34, -r * .26, r * .98)       # ear tufts
        n.tri(r * .78, r * .8, r * .66, r * 1.34, r * .26, r * .98)
        n.col((.84, .86, .93))                                               # the heart-shaped facial disc and its rim
        n.ell(-r * .36, r * .5, r * .86, r * .86)
        n.ell(r * .36, r * .5, r * .86, r * .86)
        n.tri(-r * .5, r * .22, r * .5, r * .22, 0, -r * .28)
        n.col((.66, .68, .78), .8)
        n.line([-r * .76, r * .8, -r * .8, r * .5, -r * .5, r * .12, 0, -r * .16, r * .5, r * .12, r * .8, r * .5, r * .76, r * .8], 2)
        self.eyes = []
        for ex in (-.4, .4):
            n.push()
            n.tr(r * ex, r * .52)
            es = n.scl(1, 1)
            n.col((.22, .16, .12))
            n.ell(0, 0, r * .66, r * .66)                                    # the dark eye ring
            n.col((1, .80, .22))
            n.ell(0, 0, r * .56, r * .56)
            n.col((1, .93, .55))
            n.ell(0, 0, r * .42, r * .42)
            n.col(DARK)
            n.ell(0, 0, r * .27, r * .27)
            n.col(WHITE, .9)
            n.ell(r * .06, r * .08, r * .1, r * .1)
            n.pop()
            self.eyes.append(es)
        n.col((.98, .82, .35))
        n.tri(-r * .1, r * .42, r * .1, r * .42, 0, r * .1)                   # the small hooked beak
        n.col((.8, .55, .18))
        n.tri(-r * .06, r * .24, r * .06, r * .24, 0, r * .06)
        if self.queen:
            n.col((.45, .70, 1.0), .9)                                       # the blue shawl
            n.ell(0, -r * .02, r * 1.9, r * .5)
            n.col((.85, .96, 1.0))                                           # and the crown of ice
            for dx, h in ((-.5, .5), (-.25, .75), (0, 1.0), (.25, .75), (.5, .5)):
                n.tri(r * (dx - .12), r * 1.02, r * dx, r * (1.02 + h * .6), r * (dx + .12), r * 1.02)
        self.extras(n)
        n.pop()

    def extras(self, n):
        pass

    def animate(self, t):
        a, self.ay = 3 + 2 * math.sin(t * 1.5), 2.5 * math.sin(t * 1.3)
        if self.pose == 'spread':
            a, self.ay = 58 + 8 * math.sin(t * 3), 4 * math.sin(t * 2.4)
        es = .1 if (t % 4.0) < .12 else 1.0
        for e in self.eyes:
            e.xyz = (1, es, 1)
        self.wr.angle, self.wl.angle = a, -a                                  # wings open OUTWARD (right wing turns out to +x)


# ================================================================================================ pelican
try:
    import cinema2 as _c2m
    _OldPelican = _c2m.Pelican
except ImportError:                                                                # (cinema2 not loaded: nothing to replace)
    _OldPelican = None

if _OldPelican is not None:
    class RealPelican(_OldPelican):
        """A pelican in profile (faces right): a long deep body, a big folded wing of layered feathers with dark primaries, a short
        fanned tail, strong legs with webbed feet, a long bill with a stretchy pouch.  Poses as before: idle, open, fly, dive."""

        def build(self, n):
            r = self.r
            self.frame(n)
            for dx in (-.18, .2):                                                    # legs with big webbed feet
                n.push()
                n.tr(r * dx, -r * 1.0)
                leg_and_foot(n, r * .8, (1, .62, .2), (.3, .22, .14), L=.55)
                n.col((1, .66, .24))
                n.tri(-r * .1, 0, r * .42, -r * .02, r * .12, r * .1)
                n.pop()
            for i, (tx, ty) in enumerate(((-1.6, .06), (-1.62, -.12), (-1.5, -.28))):    # short fanned tail
                n.col((.86, .84, .80) if i % 2 else (.78, .76, .72))
                feather(n, -r * .8, r * .0, r * tx, r * ty, r * .3, r * .15)
            n.col((.97, .95, .90))
            n.push(); n.tr(0, -r * .06); n.rot(8); n.ell(0, 0, r * 2.1, r * 1.3); n.pop()      # the deep body
            n.col((.90, .88, .82))
            n.ell(r * .12, -r * .3, r * 1.5, r * .78)
            n.push()                                                                 # the wing: layered feathers, dark primaries
            n.tr(r * .02, r * .24)
            self.wing = n.rot(-6)
            n.rot(-72)
            folded_wing(n, r, (.84, .84, .82), (.28, .30, .36), L=1.7, spread=.8)
            n.pop()
            n.col((.97, .95, .90))
            n.ell(r * .55, r * .5, r * .55, r * 1.0)                                 # neck
            n.ell(r * .74, r * 1.0, r * .8, r * .66)                                 # head
            n.col((1, .88, .3))
            n.ell(r * .86, r * 1.08, r * .22, r * .22)
            n.col(DARK)
            n.ell(r * .89, r * 1.08, r * .1, r * .12)
            n.col((1, .72, .2))                                                      # upper bill
            n.quad(r * 1.0, r * 1.1, r * 2.35, r * .94, r * 2.3, r * .84, r * 1.0, r * .9)
            n.col((.95, .55, .15))
            n.tri(r * 2.2, r * .96, r * 2.42, r * .86, r * 2.22, r * .8)             # the hook at the tip
            n.push()                                                                 # lower bill + pouch hinge on the jaw
            n.tr(r * 1.0, r * .9)
            self.jaw = n.rot(0)
            n.col((1, .70, .2))
            n.quad(0, 0, r * 1.3, -r * .02, r * 1.28, -r * .1, 0, -r * .12)
            n.push()
            n.tr(r * .62, -r * .06)
            self.pouch = n.scl(1, 1)
            n.col((1, .80, .5))
            n.ell(0, -r * .17, r * 1.2, r * .36)
            n.col((.95, .62, .35), .6)
            n.line([-r * .5, -r * .17, 0, -r * .3, r * .5, -r * .17], 2)
            n.pop()
            n.pop()
            if self.captain:
                n.col((.14, .20, .42))
                n.ell(r * .72, r * 1.34, r * .86, r * .3)
                n.rect(r * .3, r * 1.3, r * .84, r * .1)
                n.col((.10, .14, .30))
                n.quad(r * .95, r * 1.32, r * 1.36, r * 1.25, r * 1.34, r * 1.2, r * .95, r * 1.24)
                n.col((1, .82, .25))
                n.rect(r * .3, r * 1.3, r * .84, r * .05)
                n.ell(r * .72, r * 1.38, r * .16, r * .12)
            self.extras(n)
            n.pop()

        def extras(self, n):
            pass

        def animate(self, t):
            _OldPelican.animate(self, t)
            if self.pose == 'fly':                                               # beat the wing up-and-back / down
                self.wing.angle = 18 - 100 * (.5 + .5 * math.sin(t * 6))
            elif self.pose == 'dive':
                self.wing.angle = -50
            else:
                self.wing.angle = -4 + 3 * math.sin(t * 2)


# ================================================================================================ install
C.Chick, C.Hawk, C.Phoenix, C.Heron, C.Owl, C._finch = RealChick, RealHawk, RealPhoenix, RealHeron, RealOwl, _real_finch
try:                                                                              # the new regions' birds (cinema2.py)
    import cinema2 as _c2
    _c2.Eagle, _c2.Phoenix, _c2.Heron, _c2.Owl, _c2._finch = RealEagle, RealPhoenix, RealHeron, RealOwl, _real_finch
    _c2.Hawk = RealHawk
    if _OldPelican is not None:
        _c2.Pelican = RealPelican
except ImportError:
    pass
