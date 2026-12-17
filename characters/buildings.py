"""Buildings for video scenes - group 3: HOUSES AND CIVIC BUILDINGS for a village, a town, a city and a castle (50 buildings).

Same Node/Actor vector style as the animals and the people.  Every settlement has its own houses AND the three civic buildings every
scene needs: a HOSPITAL, a SCHOOL and a MARKET.

    VILLAGE  vil01..vil12   cottage, farmhouse, barn, windmill, well, inn, chapel, smithy, SCHOOL, MARKET, HOSPITAL (clinic), stone cottage
    TOWN     twn01..twn13   terrace house, colourful row, timber merchant, bakery, manor, inn, church, town hall, SCHOOL, MARKET HALL,
                            HOSPITAL, town gate, granary
    CITY     cty01..cty13   apartments, brownstones, glass skyscraper, office, art-deco tower, modern villa, shops+flats, station,
                            SCHOOL, MARKET HALL, HOSPITAL, city hall, hotel
    CASTLE   cas01..cas12   keep, gatehouse, round tower, wall tower, curtain wall, great hall, chapel, barracks, stables,
                            INFIRMARY (hospital), SCHOOL (scriptorium), MARKET (bailey)

Scale: PXM = 19 pixels per metre, i.e. exactly 1/10 of the people (humans.PX = 1.9 px/cm).  To put a person in front of a building give the
person an actor zoom of 0.1 (a 1.77 m man is then 34 px next to a 19 px/m house).  Actor.r = half the height; the origin is the middle of the
building and the ground is at -r, like every other actor.  Windows are dark glass by day and glow by night: Building(name, spec, night=True).

    FACTORY['vil01'] ... ['cas12']       humans-style registry:  buildings.build('cty11', night=False)
Animation (animate): chimney smoke, waving flags, windmill sails, clock hands.
"""
import math
import random

import cinema as C
from cinema import Actor, DARK, WHITE

PXM = 19.0

# ------------------------------------------------------------------------------------------------ palette
PLASTER, CREAM, WHITEW = (.94, .89, .78), (.95, .92, .84), (.96, .96, .94)
BRICK, BRICK2, BRICK3 = (.68, .34, .26), (.60, .30, .24), (.74, .45, .32)
STONE, STONED, STONEL = (.64, .62, .60), (.50, .48, .47), (.74, .72, .68)
TIMBER, WOOD, WOODD = (.28, .19, .12), (.56, .38, .22), (.40, .27, .16)
THATCH, SLATE, TILE, TILE2 = (.80, .66, .30), (.36, .40, .46), (.74, .36, .24), (.62, .28, .22)
GLASS, RED, GREEN, GOLD = (.60, .78, .90), (.80, .18, .20), (.35, .58, .32), (.92, .76, .30)
CONC, CONCD = (.78, .78, .76), (.62, .63, .64)


def _mix(a, b, k):
    return tuple(a[i] * (1 - k) + b[i] * k for i in range(3))


def _mul(c, k):
    return tuple(max(0.0, min(1.0, v * k)) for v in c)


def arc(cx, cy, rx, ry, a0, a1, k=14):
    out = []
    for i in range(k + 1):
        a = math.radians(a0 + (a1 - a0) * i / float(k))
        out += [cx + rx * math.cos(a), cy + ry * math.sin(a)]
    return out


# ------------------------------------------------------------------------------------------------ the actor and its brushes
class Building(Actor):
    """One building. spec = dict(label, zone, W, H, fn, p, civic). Everything is drawn in metres, y up from the ground, x from the centre."""
    layer = 'bg'

    def __init__(self, name, spec, night=False):
        self.sp, self.night = spec, night
        self.P, self.W, self.H = PXM, float(spec['W']), float(spec['H'])
        self.mid = self.H / 2.0
        self.rng = random.Random(name)
        self.flags, self.puffs, self.rots = [], [], []
        super().__init__(name, self.H * PXM / 2.0, z=1)

    # ---- colour (night darkens and cools everything)
    def tint(self, c):
        return _mix(_mul(c, .62), (.10, .13, .30), .40) if self.night else c

    def col(self, n, c, a=1.0):
        n.col(self.tint(c), a)

    # ---- shapes in metres
    def box(self, n, cx, y, w, h):
        P = self.P
        n.rect((cx - w / 2.0) * P, (y - self.mid) * P, w * P, h * P)

    def ov(self, n, cx, cy, w, h):
        P = self.P
        n.ell(cx * P, (cy - self.mid) * P, w * P, h * P)

    def tri(self, n, x1, y1, x2, y2, x3, y3):
        P, o = self.P, self.mid
        n.tri(x1 * P, (y1 - o) * P, x2 * P, (y2 - o) * P, x3 * P, (y3 - o) * P)

    def poly(self, n, pts):
        P, o = self.P, self.mid
        q = [(pts[i] * P, (pts[i + 1] - o) * P) for i in range(0, len(pts), 2)]
        for i in range(1, len(q) - 1):
            n.tri(q[0][0], q[0][1], q[i][0], q[i][1], q[i + 1][0], q[i + 1][1])

    def ln(self, n, pts, w=1):
        P, o = self.P, self.mid
        out = []
        for i in range(0, len(pts), 2):
            out += [pts[i] * P, (pts[i + 1] - o) * P]
        n.line(out, w)

    def shadow(self, n):
        n.col((0, 0, 0), .16)
        self.ov(n, 0, 0, self.W * .96, .9)

    # ---- walls and their materials
    def wall(self, n, cx, y, w, h, mat='plaster', c=PLASTER):
        self.col(n, c)
        self.box(n, cx, y, w, h)
        x0, x1 = cx - w / 2.0, cx + w / 2.0
        if mat == 'brick':
            self.col(n, _mul(c, .62), .55)
            rows = min(70, int(h / .3))
            for k in range(1, rows):
                yy = y + k * h / float(rows)
                self.ln(n, [x0, yy, x1, yy], 1)
                if k % 2 == 0:
                    xx = x0 + .45
                    while xx < x1:
                        self.ln(n, [xx, yy - h / rows, xx, yy], 1)
                        xx += 1.1
        elif mat == 'stone':
            self.col(n, _mul(c, .66), .6)
            rows = min(40, max(2, int(h / .62)))
            rr = random.Random(int(w * 100 + h * 10))
            for k in range(1, rows):
                yy = y + k * h / float(rows)
                self.ln(n, [x0, yy, x1, yy], 1)
            for k in range(rows):
                yy = y + k * h / float(rows)
                xx = x0 + rr.uniform(.3, 1.2)
                while xx < x1 - .2:
                    self.ln(n, [xx, yy, xx, yy + h / rows], 1)
                    xx += rr.uniform(.9, 1.7)
            self.col(n, _mix(c, (1, 1, 1), .35), .18)
            self.box(n, cx, y + h * .55, w, h * .45)
        elif mat == 'timber':
            self.col(n, TIMBER)
            self.box(n, cx, y, w, .22)
            self.box(n, cx, y + h - .22, w, .22)
            self.box(n, x0 + .12, y + h / 2.0, .24, h) if False else None
            n.rect((x0) * self.P, (y - self.mid) * self.P, .24 * self.P, h * self.P)
            n.rect((x1 - .24) * self.P, (y - self.mid) * self.P, .24 * self.P, h * self.P)
            np_ = max(1, int(w / 1.7))
            for i in range(1, np_):
                xx = x0 + i * w / float(np_)
                n.rect((xx - .09) * self.P, (y - self.mid) * self.P, .18 * self.P, h * self.P)
            for i in range(np_):
                if (i + int(y)) % 2 == 0:
                    xa, xb = x0 + i * w / float(np_), x0 + (i + 1) * w / float(np_)
                    self.ln(n, [xa + .1, y + .2, xb - .1, y + h - .2], 3)
        elif mat == 'plank':
            self.col(n, _mul(c, .78), .7)
            xx = x0 + .35
            while xx < x1:
                self.ln(n, [xx, y, xx, y + h], 1)
                xx += .38
        elif mat == 'concrete':
            self.col(n, _mul(c, .8), .5)
            xx = x0 + 3.0
            while xx < x1 - .5:
                self.ln(n, [xx, y, xx, y + h], 1)
                xx += 3.0
            self.col(n, (1, 1, 1), .10)
            self.box(n, cx - w * .25, y, w * .5, h)
        else:                                                                        # plaster / render
            self.col(n, _mul(c, .88), .35)
            self.box(n, cx, y, w, min(.5, h * .15))
            self.col(n, (1, 1, 1), .10)
            self.box(n, cx - w * .25, y, w * .5, h)

    # ---- windows and doors
    def glass(self, n, cx, y, w, h, arch=False):
        if self.night:
            lit = self.rng.random() < .74
            n.col((1.0, .84, .42) if lit else (.11, .15, .25))
        else:
            n.col(GLASS)
        self.box(n, cx, y, w, h)
        if arch:
            self.poly(n, arc(cx, y + h, w / 2.0, w / 2.0, 0, 180, 10))
        if not self.night:
            n.col((1, 1, 1), .28)
            self.poly(n, [cx - w / 2.0, y + h * .5, cx - w / 2.0, y + h, cx + w * .05, y + h, cx - w / 2.0 + w * .05 + .01, y + h * .5])
            n.col(GLASS, .0)

    def win(self, n, cx, cy, w=.95, h=1.35, kind='plain', shut=None, fr=(.97, .96, .92), sill=True):
        y = cy - h / 2.0
        if kind == 'slit':
            self.col(n, (.12, .12, .15))
            self.box(n, cx, y, .2, h)
            self.col(n, STONEL)
            self.box(n, cx, y - .05, .5, .06)
            return
        if kind == 'round':
            self.col(n, fr)
            self.ov(n, cx, cy, w + .25, w + .25)
            self.glass(n, cx, cy - w / 2.0, w, w)
            n.col((0, 0, 0), 0)
            self.col(n, fr)
            self.ln(n, [cx - w / 2.0, cy, cx + w / 2.0, cy], 2)
            self.ln(n, [cx, cy - w / 2.0, cx, cy + w / 2.0], 2)
            return
        if kind == 'lancet':
            self.col(n, fr)
            self.box(n, cx, y - .08, w + .18, h)
            self.tri(n, cx - w / 2.0 - .09, y + h - .08, cx, y + h + w * 1.0, cx + w / 2.0 + .09, y + h - .08)
            self.glass(n, cx, y, w, h)
            self.col(n, (.28, .38, .62) if not self.night else (.2, .2, .3))
            self.tri(n, cx - w / 2.0, y + h, cx, y + h + w * .88, cx + w / 2.0, y + h)
            self.col(n, fr)
            self.ln(n, [cx, y, cx, y + h + w * .7], 2)
            return
        arch = kind == 'arch'
        if shut:
            self.col(n, shut)
            for s in (-1, 1):
                self.box(n, cx + s * (w / 2.0 + .24), y, .44, h)
                self.col(n, _mul(shut, .8))
                for k in range(1, int(h / .22)):
                    self.ln(n, [cx + s * (w / 2.0 + .04), y + k * .22, cx + s * (w / 2.0 + .44), y + k * .22], 1)
                self.col(n, shut)
        self.col(n, fr)
        self.box(n, cx, y - .08, w + .18, h + .16)
        if arch:
            self.poly(n, arc(cx, y + h + .08, w / 2.0 + .09, w / 2.0 + .09, 0, 180, 10))
        self.glass(n, cx, y, w, h, arch)
        self.col(n, fr)
        self.ln(n, [cx, y, cx, y + h + (w / 2.0 if arch else 0)], 2)
        if not arch:
            self.ln(n, [cx - w / 2.0, y + h * .55, cx + w / 2.0, y + h * .55], 2)
        if sill:
            self.col(n, _mul(fr, .86))
            self.box(n, cx, y - .2, w + .36, .13)

    def door(self, n, cx, y, w=1.1, h=2.2, kind='wood', c=WOODD, fr=None):
        if fr:
            self.col(n, fr)
            self.box(n, cx, y, w + .3, h + .15)
        if kind == 'glass':
            self.col(n, (.3, .32, .36))
            self.box(n, cx, y, w, h)
            n.col((.65, .82, .92) if not self.night else (1, .88, .55))
            self.box(n, cx, y + .05, w - .2, h - .1)
            self.col(n, (.3, .32, .36))
            self.ln(n, [cx, y, cx, y + h], 2)
            return
        arch = kind in ('arch', 'archd')
        self.col(n, c)
        self.box(n, cx, y, w, h)
        if arch:
            self.poly(n, arc(cx, y + h, w / 2.0, w / 2.0 * .95, 0, 180, 10))
        self.col(n, _mul(c, .72))
        if kind == 'archd':
            self.ln(n, [cx, y, cx, y + h + w / 2.0], 2)
        self.ln(n, [cx - w * .24, y + .15, cx - w * .24, y + h - .2], 1)
        self.ln(n, [cx + w * .24, y + .15, cx + w * .24, y + h - .2], 1)
        n.col((.9, .78, .35))
        self.ov(n, cx + w * .32, y + h * .45, .12, .12)

    def steps(self, n, cx, w, k, c=STONEL, h=.2):
        self.col(n, c)
        for i in range(k):
            self.box(n, cx, i * h, w + (k - i) * .5, h)
        self.col(n, _mul(c, .8), .6)
        for i in range(k):
            self.box(n, cx, i * h, w + (k - i) * .5, .03)

    # ---- roofs
    def roof_gable(self, n, cx, y, w, rise, over=.5, c=TILE, rows=None):
        x0, x1 = cx - w / 2.0 - over, cx + w / 2.0 + over
        self.col(n, c)
        self.tri(n, x0, y, x1, y, cx, y + rise)
        self.col(n, _mul(c, .78), .7)
        rows = rows or max(3, int(rise / .38))
        for k in range(1, rows):
            f = k / float(rows)
            hw = (x1 - x0) / 2.0 * (1 - f)
            self.ln(n, [cx - hw, y + rise * f, cx + hw, y + rise * f], 1)
        self.col(n, _mul(c, .62))
        self.ln(n, [x0, y, cx, y + rise, x1, y], 3)
        self.box(n, cx, y - .12, x1 - x0, .16)
        self.col(n, (1, 1, 1), .08)
        self.tri(n, x0, y, cx, y + rise, cx - (cx - x0) * .35, y)

    def roof_hip(self, n, cx, y, w, rise, over=.5, c=SLATE, topw=None):
        topw = w * .35 if topw is None else topw
        x0, x1 = cx - w / 2.0 - over, cx + w / 2.0 + over
        self.col(n, c)
        self.poly(n, [x0, y, x1, y, cx + topw / 2.0, y + rise, cx - topw / 2.0, y + rise])
        self.col(n, _mul(c, .76), .7)
        rows = max(3, int(rise / .4))
        for k in range(1, rows):
            f = k / float(rows)
            hw = (x1 - x0) / 2.0 * (1 - f) + topw / 2.0 * f
            self.ln(n, [cx - hw, y + rise * f, cx + hw, y + rise * f], 1)
        self.col(n, _mul(c, .62))
        self.box(n, cx, y - .12, x1 - x0, .16)
        self.box(n, cx, y + rise - .08, topw, .16)

    def roof_thatch(self, n, cx, y, w, rise, over=.7, c=THATCH):
        x0, x1 = cx - w / 2.0 - over, cx + w / 2.0 + over
        self.col(n, c)
        self.tri(n, x0, y - .25, x1, y - .25, cx, y + rise)
        self.col(n, _mul(c, .82), .6)
        for k in range(1, 14):
            f = k / 14.0
            xx = x0 + (x1 - x0) * f
            self.ln(n, [xx, y - .1, cx + (xx - cx) * .12, y + rise * .96], 1)
        self.col(n, _mix(c, (.45, .32, .12), .35))
        for i in range(int((x1 - x0) / .55)):
            self.ov(n, x0 + .3 + i * .55, y - .25, .7, .55)
        self.col(n, _mix(c, (1, 1, .8), .25), .35)
        self.tri(n, x0, y - .25, cx, y + rise, cx - (cx - x0) * .3, y - .25)

    def roof_cone(self, n, cx, y, w, rise, c=TILE2, over=.3):
        self.col(n, c)
        self.tri(n, cx - w / 2.0 - over, y, cx + w / 2.0 + over, y, cx, y + rise)
        self.col(n, _mul(c, .74), .7)
        rows = max(3, int(rise / .5))
        for k in range(1, rows):
            f = k / float(rows)
            hw = (w / 2.0 + over) * (1 - f)
            self.ln(n, [cx - hw, y + rise * f, cx + hw, y + rise * f], 1)
        self.col(n, (1, 1, 1), .1)
        self.tri(n, cx - w / 2.0 - over, y, cx, y + rise, cx - w * .18, y)

    def spire(self, n, cx, y, w, rise, c=SLATE):
        self.roof_cone(n, cx, y, w, rise, c, over=.12)
        self.col(n, GOLD)
        self.ov(n, cx, y + rise + .1, .45, .45)
        self.ln(n, [cx, y + rise, cx, y + rise + 1.5], 2)
        self.ln(n, [cx - .45, y + rise + 1.05, cx + .45, y + rise + 1.05], 2)

    def dome(self, n, cx, y, r, rh=None, c=(.46, .62, .58)):
        rh = rh or r
        self.col(n, c)
        self.poly(n, arc(cx, y, r, rh, 180, 0, 18))
        self.col(n, _mul(c, .78), .6)
        for k in (-.66, -.33, 0, .33, .66):
            self.ln(n, [cx + r * k, y, cx + r * k * .35, y + rh * .98], 1)
        self.col(n, (1, 1, 1), .14)
        self.poly(n, arc(cx, y, r, rh, 180, 100, 8) + [cx, y])

    def battle(self, n, cx, y, w, h=1.0, c=STONE, m=1.0, g=.7):
        self.col(n, c)
        k = int(w / (m + g))
        x = cx - (k * (m + g) - g) / 2.0
        for i in range(k):
            self.box(n, x + m / 2.0 + i * (m + g), y, m, h)
        self.col(n, _mul(c, .75), .6)
        for i in range(k):
            self.ln(n, [x + i * (m + g), y, x + i * (m + g), y + h], 1)

    def chimney(self, n, x, y0, h, w=.85, c=BRICK2, smoke=True):
        self.col(n, c)
        self.box(n, x, y0, w, h)
        self.col(n, _mul(c, .75))
        self.box(n, x, y0 + h, w + .22, .2)
        self.col(n, _mul(c, .6), .4)
        self.box(n, x + w * .28, y0, w * .44, h)
        if smoke:
            self.smoke(n, x, y0 + h + .2)

    def smoke(self, n, x, y):
        for i in range(3):
            n.push()
            T = n.tr(x * self.P, (y - self.mid) * self.P)
            S = n.scl(1, 1)
            n.col((.86, .86, .88) if not self.night else (.4, .42, .5), .55)
            n.ell(0, 0, .9 * self.P, .8 * self.P)
            n.pop()
            self.puffs.append((T, S, x * self.P, (y - self.mid) * self.P, i / 3.0))

    # ---- symbols and street furniture
    def cross(self, n, cx, cy, s):
        self.col(n, (.55, .55, .55))
        self.box(n, cx, cy - s / 2.0 - .06, s + .12, s + .12)
        self.col(n, WHITEW)
        self.box(n, cx, cy - s / 2.0, s, s)
        self.col(n, (.86, .12, .16))
        self.box(n, cx, cy - s * .12, s * .72, s * .24)
        self.box(n, cx, cy - s * .5 + s * .14 - s * .0, s * .24, s * .72) if False else self.box(n, cx, cy - s * .36, s * .24, s * .72)

    def book(self, n, cx, cy, s):
        self.col(n, (.2, .3, .6))
        self.box(n, cx, cy - s * .42, s * 1.1, s * .84)
        self.col(n, (.97, .96, .9))
        self.poly(n, [cx, cy - s * .36, cx - s * .5, cy - s * .3, cx - s * .5, cy + s * .3, cx, cy + s * .24])
        self.poly(n, [cx, cy - s * .36, cx + s * .5, cy - s * .3, cx + s * .5, cy + s * .3, cx, cy + s * .24])
        self.col(n, (.4, .4, .45))
        self.ln(n, [cx, cy - s * .36, cx, cy + s * .24], 1)

    def flag(self, n, x, y, h, c=RED, w=1.8, fh=1.0):
        self.col(n, (.55, .55, .58))
        self.ln(n, [x, y, x, y + h], 2)
        self.col(n, GOLD)
        self.ov(n, x, y + h + .08, .22, .22)
        n.push()
        n.tr(x * self.P, (y + h - self.mid) * self.P)
        R = n.rot(0)
        S = n.scl(1, 1)
        self.col(n, c)
        n.quad(0, 0, w * self.P, -.1 * self.P, w * self.P, -fh * self.P, 0, -fh * .98 * self.P)
        self.col(n, _mul(c, .8), .6)
        n.quad(w * self.P, -.1 * self.P, w * self.P, -fh * self.P, w * .8 * self.P, -fh * .95 * self.P, w * .8 * self.P, -.08 * self.P)
        n.pop()
        self.flags.append((R, S, self.rng.random() * 6.28))

    def banner(self, n, cx, ytop, w, h, c, emblem=None):
        self.col(n, c)
        self.box(n, cx, ytop - h * .85, w, h * .85)
        self.tri(n, cx - w / 2.0, ytop - h * .85, cx + w / 2.0, ytop - h * .85, cx, ytop - h)
        self.col(n, GOLD)
        self.box(n, cx, ytop - .1, w + .2, .1)
        if emblem == 'cross':
            self.cross(n, cx, ytop - h * .42, w * .55)
        elif emblem == 'book':
            self.book(n, cx, ytop - h * .42, w * .5)
        elif emblem == 'star':
            self.col(n, (1, 1, 1))
            self.ov(n, cx, ytop - h * .4, w * .35, w * .35)

    def clock(self, n, cx, cy, r):
        self.col(n, (.35, .33, .3))
        self.ov(n, cx, cy, r * 2 + .3, r * 2 + .3)
        self.col(n, (.98, .97, .92))
        self.ov(n, cx, cy, r * 2, r * 2)
        self.col(n, (.2, .2, .22))
        for k in range(12):
            a = math.radians(k * 30)
            self.ln(n, [cx + math.sin(a) * r * .82, cy + math.cos(a) * r * .82, cx + math.sin(a) * r * .94, cy + math.cos(a) * r * .94], 1)
        for length, wd, spd in ((r * .52, 3, .05), (r * .78, 2, 1.0)):
            n.push()
            n.tr(cx * self.P, (cy - self.mid) * self.P)
            R = n.rot(0)
            self.col(n, (.15, .15, .18))
            n.line([0, 0, 0, length * self.P], wd)
            n.pop()
            self.rots.append((R, spd * .6))

    def awning(self, n, cx, y, w, h=.9, c1=RED, c2=WHITEW, k=None):
        k = k or max(4, int(w / .55))
        sw = w / float(k)
        x0 = cx - w / 2.0
        for i in range(k):
            self.col(n, c1 if i % 2 == 0 else c2)
            self.poly(n, [x0 + i * sw, y + h, x0 + (i + 1) * sw, y + h, x0 + (i + 1) * sw + .08, y, x0 + i * sw - .08, y])
            self.ov(n, x0 + (i + .5) * sw, y, sw + .02, sw * .7)
        self.col(n, (0, 0, 0), .15)
        self.box(n, cx, y + h - .12, w, .12)

    def crate(self, n, cx, y, w=.9, h=.5, fruit=RED):
        self.col(n, WOOD)
        self.box(n, cx, y, w, h)
        self.col(n, WOODD)
        self.box(n, cx, y + h * .45, w, .05)
        k = max(2, int(w / .26))
        for i in range(k):
            self.col(n, fruit if i % 3 else _mix(fruit, (1, 1, 1), .25))
            self.ov(n, cx - w / 2.0 + (i + .5) * w / k, y + h + .07, w / k * 1.05, w / k * 1.0)

    def barrel(self, n, cx, y, w=.8, h=1.0):
        self.col(n, WOOD)
        self.ov(n, cx, y + h / 2.0, w, h)
        self.col(n, (.3, .3, .32))
        self.box(n, cx, y + h * .25, w * .92, .07)
        self.box(n, cx, y + h * .70, w * .92, .07)

    def stall(self, n, cx, y, w, c1, c2, goods=RED, h=2.7):
        self.col(n, WOODD)
        for s in (-1, 1):
            self.box(n, cx + s * (w / 2.0 - .1), y, .2, h)
        self.col(n, WOOD)
        self.box(n, cx, y, w - .2, .9)
        self.col(n, WOODD)
        self.box(n, cx, y + .88, w, .1)
        self.awning(n, cx, y + h - .1, w + .3, .8, c1, c2)
        k = max(2, int(w / 1.1))
        for i in range(k):
            self.crate(n, cx - w / 2.0 + (i + .5) * w / k, y + .98, w / k * .8, .35, goods if (i % 2) else _mix(goods, (.3, .7, .3), .6))

    def bush(self, n, cx, y, r=.8, c=GREEN):
        self.col(n, _mul(c, .8))
        self.ov(n, cx, y + r * .55, r * 2.1, r * 1.4)
        self.col(n, c)
        self.ov(n, cx - r * .5, y + r * .65, r * 1.3, r * 1.1)
        self.ov(n, cx + r * .5, y + r * .6, r * 1.3, r * 1.1)

    def tree(self, n, cx, y, h=5.0, c=(.34, .56, .30)):
        self.col(n, WOODD)
        self.box(n, cx, y, h * .09, h * .45)
        self.col(n, _mul(c, .85))
        self.ov(n, cx, y + h * .62, h * .62, h * .5)
        self.col(n, c)
        self.ov(n, cx - h * .15, y + h * .68, h * .5, h * .42)
        self.ov(n, cx + h * .16, y + h * .72, h * .45, h * .4)

    def fence(self, n, x0, x1, y=0, h=.9, c=(.96, .94, .88)):
        self.col(n, c)
        x = x0
        while x < x1:
            self.box(n, x, y, .14, h)
            x += .32
        self.box(n, (x0 + x1) / 2.0, y + h * .3, x1 - x0, .08)
        self.box(n, (x0 + x1) / 2.0, y + h * .72, x1 - x0, .08)

    def sign_icon(self, n, cx, cy, kind):
        if kind == 'mug':
            self.col(n, GOLD)
            self.box(n, cx, cy - .3, .5, .6)
            self.ov(n, cx + .32, cy, .3, .36)
            self.col(n, WHITEW)
            self.box(n, cx, cy + .25, .5, .12)
        elif kind == 'bread':
            self.col(n, (.78, .5, .22))
            self.ov(n, cx, cy, .9, .5)
            self.col(n, (.6, .38, .15))
            for k in (-.2, 0, .2):
                self.ln(n, [cx + k, cy - .12, cx + k + .08, cy + .12], 1)
        elif kind == 'hammer':
            self.col(n, (.3, .3, .34))
            self.box(n, cx, cy + .05, .7, .26)
            self.col(n, WOODD)
            self.box(n, cx, cy - .45, .1, .6)
        elif kind == 'book':
            self.book(n, cx, cy, .8)
        elif kind == 'cross':
            self.cross(n, cx, cy, .8)

    def hang_sign(self, n, cx, y, kind, c=(.45, .3, .18)):
        self.col(n, (.2, .2, .22))
        self.ln(n, [cx - 1.1, y, cx + .5, y], 3)
        self.ln(n, [cx - .1, y, cx - .1, y - .3], 1)
        self.ln(n, [cx + .35, y, cx + .35, y - .3], 1)
        self.col(n, c)
        self.box(n, cx + .1, y - 1.1, 1.0, .8)
        self.sign_icon(n, cx + .1, y - .7, kind)

    def ambulance(self, n, cx, y, flip=1):
        P = flip
        self.col(n, WHITEW)
        self.box(n, cx, y + .5, 5.4, 2.0)
        self.box(n, cx + P * 2.4, y + .5, 1.6, 1.4)
        self.col(n, (.7, .85, .95) if not self.night else (.2, .25, .35))
        self.box(n, cx + P * 2.7, y + 1.4, 1.0, .8)
        self.col(n, RED)
        self.box(n, cx - P * .4, y + 1.1, 4.4, .3)
        self.cross(n, cx - P * 1.4, y + 1.75, .5)
        self.col(n, (.1, .1, .12))
        for dx in (-1.6, 1.8):
            self.ov(n, cx + dx, y + .5, .95, .95)
        self.col(n, (.3, .5, 1.0))
        self.box(n, cx, y + 2.55, .8, .22)

    # ---- the generic house: floors of wall + windows + door + roof + chimneys + dormers
    def house(self, n, cx=0.0, y=0.0, w=8.0, floors=2, fh=2.7, mat='plaster', wc=PLASTER, roof='gable', rc=TILE, rise=3.0, over=.5,
              nwin=None, win='plain', shut=None, door='wood', dc=WOODD, dpos=0.0, dwid=1.1, dhgt=2.2, chim=(), jetty=0.0, balcony=False,
              steps=0, dorm=0, mats=None, wcs=None, winw=.95, winh=1.35, base_h=0.0, base_c=STONE, smoke=True, wfr=(.97, .96, .92),
              shopfront=False, trimc=None):
        cur = y + base_h
        if base_h:
            self.wall(n, cx, y, w + .1, base_h, 'stone', base_c)
        fws = []
        for f in range(floors):
            fw = w + 2 * jetty * f
            fy = cur + f * fh
            self.wall(n, cx, fy, fw, fh, mats[f] if mats else mat, wcs[f] if wcs else wc)
            if f > 0 and jetty:
                self.col(n, TIMBER)
                self.box(n, cx, fy - .18, fw + .1, .22)
            fws.append(fw)
        for f in range(floors):
            fw, fy = fws[f], cur + f * fh
            nw = nwin if nwin else max(1, int(fw / 2.4))
            ddx = cx + dpos
            for i in range(nw):
                xx = cx - fw / 2.0 + (i + .5) * fw / nw
                if f == 0 and door and abs(xx - ddx) < dwid / 2.0 + winw / 2.0 + .35:
                    continue
                if f == 0 and shopfront:
                    continue
                wh = winh + (.35 if balcony and f > 0 else 0)
                self.win(n, xx, fy + fh * .56 + (.1 if balcony and f > 0 else 0), winw, wh, win, shut, wfr)
                if balcony and f > 0:
                    self.col(n, CONCD)
                    self.box(n, xx, fy + .02, winw * 1.9, .14)
                    self.col(n, (.25, .27, .3))
                    self.box(n, xx, fy + .55, winw * 1.9, .05)
                    for k in range(5):
                        self.box(n, xx - winw * .85 + k * winw * .425, fy + .14, .04, .42)
        if door:
            self.door(n, cx + dpos, cur + steps * .2, dwid, dhgt, door, dc, fr=trimc)
            if steps:
                self.steps(n, cx + dpos, dwid + .3, steps)
        top = cur + floors * fh
        tw = max(fws)
        if roof == 'gable':
            self.roof_gable(n, cx, top, tw, rise, over, rc)
        elif roof == 'hip':
            self.roof_hip(n, cx, top, tw, rise, over, rc)
        elif roof == 'thatch':
            self.roof_thatch(n, cx, top, tw, rise, over, rc if rc != TILE else THATCH)
        elif roof == 'flat':
            self.col(n, _mul(wc, .8))
            self.box(n, cx, top, tw + .3, .5)
            self.col(n, _mul(wc, .65))
            self.box(n, cx, top + .45, tw + .3, .1)
        elif roof == 'stepped':
            k = 6
            self.col(n, wcs[-1] if wcs else wc)
            for i in range(k):
                ww_ = tw * (1 - i / float(k + 1))
                self.box(n, cx, top + i * rise / k, ww_, rise / k)
                self.col(n, _mul(wc, .7))
                self.box(n, cx, top + (i + 1) * rise / k - .06, ww_ + .12, .1)
                self.col(n, wcs[-1] if wcs else wc)
            self.col(n, _mul(wc, .8))
            self.box(n, cx, top + rise, .5, .5)
        if roof in ('gable', 'hip', 'thatch'):
            half = tw / 2.0 + over
            for dx in chim:
                f = max(0.0, 1 - abs(dx) / half)
                ys = top + (rise * f if roof != 'hip' else min(rise, rise * f * 2.2))
                self.chimney(n, cx + dx, ys - .5, 2.0 if roof != 'thatch' else 2.4, smoke=smoke)
            if dorm:
                for i in range(dorm):
                    dx = (i - (dorm - 1) / 2.0) * tw * (.44 if dorm > 1 else 0)
                    f = max(0.0, 1 - abs(dx) / half)
                    ys = top + rise * f * (1 if roof != 'hip' else 1.0)
                    yb = top + rise * .12
                    self.col(n, _mul(wc, .96))
                    self.box(n, cx + dx, yb, 1.3, 1.1)
                    self.roof_gable(n, cx + dx, yb + 1.1, 1.3, .75, .22, _mul(rc, .9), rows=2)
                    self.win(n, cx + dx, yb + .58, .6, .72, 'plain', None, wfr, sill=False)
        self.top = top + (rise if roof in ('gable', 'hip', 'thatch', 'stepped') else .5)
        return self.top

    def build(self, n):
        self.frame(n)
        self.shadow(n)
        self.sp['fn'](self, n, **self.sp['p'])
        n.pop()

    def animate(self, t):
        for R, S, ph in self.flags:
            R.angle = 7 * math.sin(t * 3.2 + ph)
            S.xyz = (1 + .08 * math.sin(t * 5 + ph), 1, 1)
        for T, S, x0, y0, ph in self.puffs:
            u = ((t * .16) + ph) % 1.0
            T.xy = (x0 + math.sin(u * 7 + ph * 5) * .5 * PXM, y0 + u * 3.6 * PXM)
            s = .45 + u * 1.3
            S.xyz = (s, s, 1)
        for R, spd in self.rots:
            R.angle = -(t * spd * 360.0 / 12.0) % 360.0


# ================================================================================================ VILLAGE
def vil_cottage(b, n):
    b.house(n, w=7, floors=1, fh=2.7, mat='plaster', wc=(.95, .90, .78), roof='thatch', rise=3.3, over=.8, nwin=2, shut=(.35, .55, .40),
            door='wood', dpos=-1.7, dwid=1.0, dhgt=2.0, chim=(2.6,), base_h=.5)
    b.col(n, (.9, .45, .55))
    for x in (1.0, 2.2):
        b.box(n, x, .7, .8, .22)
    b.bush(n, -3.8, 0, .9)
    b.bush(n, 4.3, 0, 1.0)
    b.col(n, (.95, .8, .2))
    for x in (-4.6, -4.3, 4.9):
        b.ov(n, x, .9, .25, .25)


def vil_farmhouse(b, n):
    b.house(n, w=10, floors=2, fh=2.7, mats=['stone', 'plaster'], wcs=[STONE, CREAM], roof='gable', rc=TILE2, rise=3.4, over=.6, nwin=3,
            shut=(.30, .42, .32), door='wood', dpos=0, dwid=1.2, dhgt=2.2, chim=(-3.6, 3.6), steps=1, smoke=True)
    b.col(n, WOODD)
    b.box(n, 0, 2.55, 2.8, .22)
    for s in (-1, 1):
        b.box(n, s * 1.3, .2, .16, 2.4)
    b.bush(n, -5.7, 0, .9)
    b.fence(n, 5.6, 8.0)


def vil_barn(b, n):
    red = (.62, .22, .18)
    b.wall(n, 0, 0, 13, 5.4, 'plank', red)
    b.roof_gable(n, 0, 5.4, 13, 3.4, .6, (.40, .40, .42))
    b.col(n, WHITEW)
    b.box(n, 0, 0, 4.7, 4.3)
    b.col(n, red)
    for s in (-1, 1):
        b.box(n, s * 1.1, .1, 2.1, 4.1)
    b.col(n, WHITEW)
    for s in (-1, 1):
        b.ln(n, [s * 1.1 - 1.0, .3, s * 1.1 + 1.0, 4.0], 3)
        b.ln(n, [s * 1.1 - 1.0, 4.0, s * 1.1 + 1.0, .3], 3)
    b.box(n, 0, 5.4, 1.9, 1.8)
    b.col(n, (.3, .15, .1))
    b.box(n, 0, 5.55, 1.5, 1.5)
    b.col(n, WHITEW)
    b.ln(n, [-.75, 5.55, .75, 7.05], 2)
    b.ln(n, [-.75, 7.05, .75, 5.55], 2)
    b.col(n, WOODD)
    b.box(n, 0, 8.7, 1.8, .18)
    b.ln(n, [0, 8.7, 0, 7.6], 1)
    b.col(n, (.85, .75, .35))
    for i in range(3):
        b.ov(n, 5.2 + i * .9, .55, 1.0, 1.1)
    b.col(n, (.7, .6, .25))
    b.ln(n, [4.8, .55, 5.6, .55], 1)


def vil_windmill(b, n):
    b.col(n, STONE)
    b.poly(n, [-3.0, 0, 3.0, 0, 1.9, 9.5, -1.9, 9.5])
    b.col(n, STONED, .5)
    for k in range(1, 9):
        f = k / 9.0
        hw = 3.0 - 1.1 * f
        b.ln(n, [-hw, 9.5 * f, hw, 9.5 * f], 1)
    b.col(n, (1, 1, 1), .1)
    b.poly(n, [-3.0, 0, -1.9, 9.5, -.6, 9.5, -1.0, 0])
    b.roof_cone(n, 0, 9.5, 4.0, 2.6, (.5, .34, .22), .5)
    b.door(n, 0, 0, 1.2, 2.2, 'arch', WOODD, fr=STONEL)
    b.win(n, 0, 5.2, .8, 1.2, 'arch', (.35, .5, .6))
    b.win(n, 0, 7.6, .6, .9, 'round')
    b.col(n, WOODD)
    b.ov(n, 0, 9.9, 1.0, 1.0)
    n.push()
    n.tr(0, (9.9 - b.mid) * b.P)
    R = n.rot(0)
    for a in (0, 90, 180, 270):
        n.push()
        n.rot(a + 20)
        b.col(n, WOODD)
        n.rect(-.17 * b.P, .5 * b.P, .34 * b.P, 7.2 * b.P)
        b.col(n, (.93, .9, .82))
        n.rect(.2 * b.P, 1.8 * b.P, 1.5 * b.P, 5.4 * b.P)
        b.col(n, WOODD)
        for k in range(1, 5):
            n.rect(.2 * b.P, (1.8 + k * 1.08) * b.P, 1.5 * b.P, .1 * b.P)
        n.rect(.95 * b.P, 1.8 * b.P, .1 * b.P, 5.4 * b.P)
        n.pop()
    n.pop()
    b.rots.append((R, .55))
    b.col(n, (.85, .75, .35))
    for i in range(3):
        b.ov(n, 4.3 + i * .7, .4, .8, .8)


def vil_well(b, n):
    b.col(n, STONE)
    b.box(n, 0, 0, 2.4, 1.0)
    b.ov(n, 0, 1.0, 2.4, .5)
    b.col(n, (.1, .13, .2))
    b.ov(n, 0, 1.02, 1.8, .34)
    b.col(n, STONED, .55)
    for k in range(3):
        b.ln(n, [-1.2, .3 + k * .3, 1.2, .3 + k * .3], 1)
    b.col(n, WOODD)
    for s in (-1, 1):
        b.box(n, s * 1.0, 1.0, .16, 1.7)
    b.box(n, 0, 2.4, 2.4, .16)
    b.roof_gable(n, 0, 2.7, 2.0, .6, .3, TILE2, rows=2)
    b.col(n, (.7, .6, .4))
    b.ln(n, [0, 2.4, 0, 1.4], 1)
    b.col(n, WOOD)
    b.box(n, 0, 1.15, .36, .3)
    b.col(n, (.5, .5, .52), .5)
    for x in (-1.9, 1.7, 2.0):
        b.ov(n, x, .1, .35, .22)
    b.bush(n, -2.3, 0, .6)


def vil_inn(b, n):
    b.house(n, w=11.5, floors=2, fh=3.0, mats=['plaster', 'timber'], wcs=[CREAM, PLASTER], roof='gable', rc=TILE2, rise=3.6, over=.6, nwin=4,
            shut=(.55, .2, .2), door='arch', dpos=1.6, dwid=1.3, dhgt=2.3, chim=(-4.2, 4.0), jetty=.35, steps=0, wfr=(.4, .27, .17))
    b.hang_sign(n, -3.2, 3.2, 'mug')
    b.col(n, (.95, .75, .3), .9)
    b.ov(n, 3.0, 2.4, .35, .5)
    b.barrel(n, -5.3, 0, .8, .95)
    b.barrel(n, -4.5, 0, .8, .95)
    b.col(n, WOOD)
    b.box(n, 5.5, .4, 1.6, .12)
    b.box(n, 4.9, 0, .1, .4)
    b.box(n, 6.1, 0, .1, .4)


def vil_chapel(b, n):
    b.wall(n, 0, 0, 7.5, 6.0, 'stone', STONE)
    b.roof_gable(n, 0, 6.0, 7.5, 3.4, .5, SLATE)
    b.door(n, 0, 0, 1.5, 2.6, 'archd', WOOD, fr=STONEL)
    for s in (-1, 1):
        b.win(n, s * 2.4, 3.4, .8, 1.6, 'lancet', fr=STONEL)
    b.win(n, 0, 6.5, 1.1, 1.1, 'round', fr=STONEL)
    b.col(n, STONE)
    b.box(n, 0, 9.4, 1.7, 1.9)
    b.col(n, (.15, .12, .1))
    b.poly(n, arc(0, 10.0, .45, .55, 0, 180, 8) + [-.45, 9.5, .45, 9.5])
    b.col(n, GOLD)
    b.ov(n, 0, 10.0, .5, .55)
    b.roof_cone(n, 0, 11.3, 1.9, 1.6, SLATE, .1)
    b.col(n, GOLD)
    b.ln(n, [0, 12.9, 0, 14.0], 2)
    b.ln(n, [-.4, 13.6, .4, 13.6], 2)
    b.steps(n, 0, 1.7, 2)
    b.bush(n, -4.4, 0, .8)
    b.bush(n, 4.4, 0, .8)


def vil_smithy(b, n):
    b.wall(n, -2.0, 0, 5.2, 4.0, 'stone', STONE)
    b.col(n, WOODD)
    for x in (-.1, 2.9, 6.2):
        b.box(n, x, 0, .3, 4.0)
    b.box(n, 3.0, 3.85, 7.2, .35)
    b.roof_gable(n, .4, 4.1, 9.6, 1.9, .6, (.45, .35, .3))
    b.chimney(n, -3.6, 4.0, 3.2, 1.0, STONED)
    b.col(n, (.05, .04, .05))
    b.box(n, 4.6, 0, 3.2, 3.8)
    b.col(n, STONED)
    b.box(n, 3.6, 0, 1.8, 1.0)
    b.col(n, (1.0, .52, .12))
    b.ov(n, 3.6, 1.05, 1.5, .5)
    b.col(n, (1.0, .85, .35))
    b.ov(n, 3.6, 1.1, .8, .26)
    b.col(n, (.22, .22, .25))
    b.box(n, 5.6, .0, .8, .7)
    b.box(n, 5.6, .7, 1.3, .22)
    b.door(n, -3.0, 0, 1.2, 2.2, 'wood', WOODD)
    b.win(n, -1.0, 2.3, .8, .9, 'plain', (.3, .3, .3))
    b.hang_sign(n, -.5, 3.4, 'hammer')
    b.col(n, (.3, .3, .32))
    for i in range(3):
        b.ln(n, [6.8 + i * .0, 1.0 + i * .5, 7.5, 1.3 + i * .5], 2)


def vil_school(b, n):
    red, tr = (.66, .25, .2), (.97, .96, .93)
    b.wall(n, 0, 0, 11, 4.6, 'plank', red)
    b.col(n, tr)
    b.box(n, 0, 0, 11.2, .3)
    b.box(n, 0, 4.4, 11.2, .3)
    for s in (-1, 1):
        b.box(n, s * 5.5, 0, .3, 4.7)
    b.roof_gable(n, 0, 4.7, 11, 2.2, .7, (.30, .32, .38))
    for x in (-3.8, -1.7, 3.8, 1.7):
        b.win(n, x, 2.6, 1.0, 1.8, 'plain', None, tr)
    b.door(n, 0, .5, 1.3, 2.4, 'wood', (.3, .45, .32), fr=tr)
    b.steps(n, 0, 1.4, 2)
    b.col(n, WOODD)
    b.box(n, 0, 6.9, 2.0, 1.3)
    b.roof_gable(n, 0, 8.2, 2.0, 1.0, .25, (.30, .32, .38), rows=2)
    b.col(n, GOLD)
    b.ov(n, 0, 7.5, .8, .9)
    b.col(n, (.15, .12, .1))
    b.box(n, 0, 6.9, .9, .1)
    b.col(n, tr)
    b.box(n, 0, 3.8, 1.8, .9)
    b.book(n, 0, 4.25, .6)
    b.flag(n, 6.8, 0, 7.0, (.2, .4, .75))
    b.fence(n, -8.5, -6.0)
    b.col(n, (.95, .75, .3))
    b.ov(n, -7.0, .3, .5, .5)
    b.ov(n, -6.4, .3, .5, .5)
    b.bush(n, 6.4, 0, .7)


def vil_market(b, n):
    b.col(n, WOODD)
    for x in (-7.2, -2.4, 2.4, 7.2):
        b.box(n, x, 0, .35, 4.0)
    b.box(n, 0, 3.75, 15.4, .35)
    b.roof_hip(n, 0, 4.1, 15.0, 1.4, .8, TILE2, 8.0)
    for x, c1, c2, g in ((-5.0, RED, WHITEW, RED), (0.0, (.2, .45, .75), WHITEW, (.95, .75, .2)), (5.0, (.2, .6, .3), WHITEW, (.9, .45, .15))):
        b.stall(n, x, 0, 4.2, c1, c2, g, 3.5)
    b.barrel(n, -7.8, 0, .9, 1.1)
    b.barrel(n, 7.9, 0, .9, 1.1)
    b.col(n, (.95, .9, .6))
    b.ov(n, -2.5, .4, .8, .7)
    b.ov(n, 2.7, .4, .8, .7)
    b.banner(n, -7.2, 3.6, .6, 1.5, RED)
    b.banner(n, 7.2, 3.6, .6, 1.5, (.2, .45, .75))
    b.col(n, (.4, .4, .42))
    b.box(n, 0, 3.4, 3.0, .12)


def vil_clinic(b, n):
    b.house(n, w=9, floors=1, fh=3.0, mat='plaster', wc=WHITEW, roof='gable', rc=TILE2, rise=3.0, over=.6, nwin=2, shut=(.35, .55, .40),
            door='archd', dpos=0, dwid=1.4, dhgt=2.4, chim=(3.1,), base_h=.4, steps=1)
    b.cross(n, 0, 4.2, 1.6)
    b.col(n, (.45, .62, .35))
    for i in range(6):
        b.box(n, -4.0 + i * .5, 0, .35, .35 + (i % 2) * .15)
    for i in range(6):
        b.box(n, 2.9 + i * .5, 0, .35, .35 + ((i + 1) % 2) * .15)
    b.col(n, (.7, .4, .5))
    for x in (-3.5, -2.5, 3.5):
        b.ov(n, x, .6, .3, .3)
    b.col(n, WOOD)
    b.box(n, -6.0, .5, 1.6, .1)
    b.box(n, -6.6, 0, .1, .5)
    b.box(n, -5.4, 0, .1, .5)
    b.col(n, (.3, .3, .32))
    b.ln(n, [3.9, 2.3, 3.9, 3.0], 2)
    b.col(n, (1, .85, .45))
    b.ov(n, 3.9, 2.1, .35, .5)


def vil_stone_cottage(b, n):
    b.house(n, w=7.5, floors=1, fh=2.8, mat='stone', wc=(.66, .63, .58), roof='gable', rc=SLATE, rise=2.9, over=.5, nwin=2, shut=(.4, .3, .22),
            door='wood', dpos=1.7, dwid=1.0, dhgt=2.0, chim=(-2.8,), dorm=1)
    b.col(n, WOODD)
    for i in range(3):
        b.box(n, -4.7, i * .3, 1.3, .28)
    b.col(n, (.5, .32, .2))
    for i in range(3):
        b.ov(n, -4.3 + (i % 2) * .5, .3 + i * .3, .8, .3)
    b.bush(n, 4.5, 0, .8)


# ================================================================================================ TOWN
def twn_terrace(b, n):
    b.house(n, w=5.4, floors=3, fh=3.0, mat='brick', wc=BRICK, roof='stepped', rise=3.2, nwin=2, door='wood', dpos=-1.4, dwid=1.1, dhgt=2.3,
            steps=3, winw=.9, winh=1.6, wfr=(.97, .96, .92), mats=['brick'] * 3)
    b.col(n, WHITEW)
    for f in (1, 2):
        b.box(n, 0, f * 3.0 + .6 + 3.0 * 0, 5.5, .0)
    b.win(n, 0, 12.4, .9, 1.0, 'arch', None)
    b.col(n, STONEL)
    b.box(n, 0, 9.6, 5.7, .22)
    b.box(n, 0, 6.6, 5.7, .15)
    b.col(n, (.3, .6, .4))
    b.box(n, 1.4, 3.65, 1.2, .3)
    b.ov(n, 1.0, 4.05, .3, .3)
    b.ov(n, 1.8, 4.05, .3, .3)


def twn_row(b, n):
    cols = [((.97, .78, .78), TILE2), ((.78, .88, .96), SLATE), ((.98, .93, .68), TILE2)]
    for i, (c, rc) in enumerate(cols):
        cx = -5.2 + i * 5.2
        b.wall(n, cx, 0, 5.0, 9.4, 'plaster', c)
        b.col(n, (1, 1, 1), .2)
        b.box(n, cx, 4.5, 5.0, .18)
        for f in (0, 1, 2):
            for dx in (-1.1, 1.1):
                if f == 0 and dx < 0 and i != 1:
                    continue
                b.win(n, cx + dx, 1.6 + f * 3.0 + (.2 if f == 0 else 0), .8, 1.4, 'plain', None, WHITEW)
        b.door(n, cx - (1.1 if i != 1 else -1.1), .2, 1.0, 2.2, 'wood', (.35, .3, .45) if i != 1 else (.5, .3, .25), fr=WHITEW)
        b.steps(n, cx - (1.1 if i != 1 else -1.1), 1.0, 1)
        top = 9.4
        if i == 0:
            b.col(n, c)
            b.poly(n, [cx - 2.5, top, cx + 2.5, top, cx + 1.6, top + 1.3, cx + .8, top + 2.0, cx, top + 2.4, cx - .8, top + 2.0, cx - 1.6, top + 1.3])
            b.win(n, cx, top + .5, .6, .8, 'round', None, WHITEW)
        elif i == 1:
            b.roof_gable(n, cx, top, 5.0, 2.6, .2, rc, rows=4)
            b.win(n, cx, top + .6, .6, .9, 'arch', None, WHITEW)
        else:
            b.col(n, c)
            b.poly(n, [cx - 2.5, top, cx + 2.5, top, cx + 2.5, top + .8, cx + 1.2, top + 1.6, cx + .4, top + 2.4, cx - .4, top + 2.4, cx - 1.2, top + 1.6,
                       cx - 2.5, top + .8])
            b.win(n, cx, top + .7, .6, .8, 'plain', None, WHITEW)
        b.col(n, _mul(c, .8))
        b.box(n, cx, top + 2.4, .5, .3)
        b.col(n, WOODD)
        b.ln(n, [cx, top + 2.7, cx, top + 3.0], 2)
    b.col(n, (.3, .6, .4))
    for x in (-6.3, 4.1):
        b.box(n, x, 1.55, 1.2, .25)


def twn_merchant(b, n):
    b.house(n, w=7.0, floors=3, fh=3.2, mats=['stone', 'timber', 'timber'], wcs=[STONE, PLASTER, PLASTER], roof='gable', rc=TILE2, rise=4.4, over=.5,
            nwin=2, door='archd', dpos=-1.4, dwid=1.4, dhgt=2.5, jetty=.4, chim=(2.8,), wfr=(.4, .27, .17), shut=None, winw=1.0, winh=1.5)
    b.col(n, WOODD)
    b.box(n, 0, 12.0, .3, .0)
    b.col(n, TIMBER)
    b.box(n, 0, 11.4, 2.0, .2)
    b.ln(n, [0, 12.5, 0, 11.4], 2)
    b.hang_sign(n, 3.6, 4.3, 'book', (.4, .27, .17))
    b.col(n, WOODD)
    b.box(n, 0, 12.2, 1.2, 1.5)
    b.col(n, (.1, .08, .06))
    b.box(n, 0, 12.4, .8, 1.1)


def twn_bakery(b, n):
    b.wall(n, 0, 0, 7.6, 3.6, 'plaster', (.86, .62, .45))
    b.wall(n, 0, 3.6, 7.6, 3.4, 'plaster', CREAM)
    b.col(n, TIMBER)
    b.box(n, 0, 3.5, 7.8, .24)
    b.glass(n, -1.0, .7, 3.6, 1.8)
    b.col(n, (.35, .25, .15))
    b.box(n, -1.0, .6, 3.8, .18)
    for i in range(5):
        b.col(n, (.78, .5, .22))
        b.ov(n, -2.4 + i * .75, 1.1, .6, .32)
    b.door(n, 2.6, 0, 1.2, 2.3, 'glass', fr=TIMBER)
    b.awning(n, -.2, 2.8, 6.8, .95, (.78, .3, .25), WHITEW, 12)
    b.hang_sign(n, 3.2, 6.1, 'bread', (.55, .38, .22))
    for x in (-2.2, 2.2):
        b.win(n, x, 5.2, 1.0, 1.4, 'plain', (.3, .5, .4))
        b.col(n, (.9, .4, .5))
        b.box(n, x, 4.15, 1.2, .22)
    b.roof_hip(n, 0, 7.0, 7.6, 2.2, .5, TILE2, 3.0)
    b.chimney(n, 2.5, 7.6, 2.4, 1.0, BRICK2)
    b.col(n, (.8, .6, .3))
    b.ov(n, -4.6, .4, .7, .8)
    b.box(n, -4.6, 0, .5, .3)


def twn_manor(b, n):
    b.house(n, w=14, floors=2, fh=3.6, mat='brick', wc=BRICK3, roof='hip', rc=SLATE, rise=3.8, over=.6, nwin=5, door='archd', dpos=0, dwid=1.5,
            dhgt=2.7, chim=(-5.0, 5.0), dorm=2, steps=3, wfr=WHITEW, winw=1.1, winh=1.9, smoke=False)
    b.col(n, WHITEW)
    for s in (-1, 1):
        b.box(n, s * 7.0, 0, .45, 7.2)
    for k in range(7):
        b.box(n, -7.0 + k * .0, 1.0 + k * 1.0, .0, .0)
    b.col(n, STONEL)
    for s in (-1, 1):
        for k in range(4):
            b.box(n, s * 7.0, .1 + k * 1.8, .7, .8)
    for s in (-1, 1):
        b.box(n, s * 1.3, .6, .4, 3.0)
    b.col(n, WHITEW)
    b.box(n, 0, 3.6, 3.6, .3)
    b.tri(n, -2.0, 3.9, 2.0, 3.9, 0, 5.0)
    b.col(n, (.7, .45, .35))
    b.box(n, -4.0, 0, 3.0, .25)
    b.box(n, 4.0, 0, 3.0, .25)
    b.bush(n, -9.0, 0, 1.1)
    b.bush(n, 9.0, 0, 1.1)


def twn_inn(b, n):
    b.house(n, w=12.5, floors=3, fh=3.2, mats=['brick', 'plaster', 'plaster'], wcs=[BRICK2, CREAM, CREAM], roof='gable', rc=TILE2, rise=3.6, over=.6,
            nwin=4, door='double' if False else 'arch', dpos=0, dwid=1.8, dhgt=2.5, chim=(-4.8, 4.6), shut=(.25, .4, .3), winw=1.0, winh=1.5, steps=1)
    b.col(n, (.25, .27, .3))
    b.box(n, 0, 3.95, 5.8, .18)
    for k in range(13):
        b.box(n, -2.8 + k * .46, 4.1, .04, .5)
    b.box(n, 0, 4.6, 5.8, .05)
    b.col(n, CONCD)
    b.box(n, 0, 3.8, 6.0, .16)
    b.hang_sign(n, -4.9, 5.8, 'mug')
    b.col(n, (1, .8, .4))
    for s in (-1, 1):
        b.ov(n, s * 1.7, 2.7, .3, .45)
    b.barrel(n, 5.5, 0, .8, .95)
    b.barrel(n, 6.3, 0, .8, .95)


def twn_church(b, n):
    b.wall(n, 3.0, 0, 9.0, 8.0, 'stone', STONEL)
    b.roof_gable(n, 3.0, 8.0, 9.0, 5.8, .4, SLATE)
    b.win(n, 3.0, 10.4, 1.8, 1.8, 'round', fr=STONED)
    b.col(n, (.5, .35, .55) if not b.night else (.9, .7, .4))
    b.ov(n, 3.0, 10.4, 1.4, 1.4)
    b.door(n, 3.0, 0, 2.2, 3.6, 'archd', WOOD, fr=STONED)
    b.steps(n, 3.0, 2.4, 3)
    for dx in (-2.6, 2.6):
        b.win(n, 3.0 + dx, 4.6, .9, 2.4, 'lancet', fr=STONED)
    b.col(n, STONE)
    for s in (-1, 1):
        b.poly(n, [3.0 + s * 4.5, 0, 3.0 + s * 5.1, 0, 3.0 + s * 4.9, 5.0, 3.0 + s * 4.5, 5.0])
    b.wall(n, -4.3, 0, 5.2, 16.0, 'stone', STONE)
    b.col(n, STONED)
    for y in (6.0, 11.4):
        b.box(n, -4.3, y, 5.4, .22)
    b.win(n, -4.3, 2.4, .8, 2.0, 'lancet', fr=STONED)
    b.clock(n, -4.3, 9.0, 1.0)
    b.col(n, (.12, .1, .1))
    for dx in (-1.1, 0, 1.1):
        b.box(n, -4.3 + dx, 12.4, .6, 2.2)
        b.poly(n, arc(-4.3 + dx, 14.6, .3, .45, 0, 180, 8))
    b.col(n, STONEL)
    b.box(n, -4.3, 16.0, 5.6, .3)
    b.battle(n, -4.3, 16.3, 5.6, .7, STONEL, .8, .55)
    b.spire(n, -4.3, 17.0, 4.4, 9.0, SLATE)
    b.bush(n, 8.9, 0, .8)


def twn_hall(b, n):
    b.wall(n, 0, 0, 12, 11.4, 'brick', (.76, .56, .40))
    for s in (-1, 1):
        b.wall(n, s * 8.0, 0, 6.0, 8.0, 'brick', (.76, .56, .40))
        b.roof_hip(n, s * 8.0, 8.0, 6.0, 1.8, .4, SLATE, 2.0)
        for dx in (-1.5, 1.5):
            for f in (0, 1):
                b.win(n, s * 8.0 + dx, 1.8 + f * 3.4, 1.0, 1.6, 'arch', None, WHITEW)
    for f in range(3):
        for dx in (-4.3, -2.2, 2.2, 4.3):
            if f == 0 and abs(dx) < 3:
                continue
            b.win(n, dx, 2.0 + f * 3.4, 1.1, 1.7, 'arch', None, WHITEW)
    b.col(n, WHITEW)
    for k in range(4):
        b.box(n, -1.8 + k * 1.2, 0, .4, 3.8)
    b.box(n, 0, 3.8, 5.2, .35)
    b.tri(n, -2.9, 4.15, 2.9, 4.15, 0, 5.4)
    b.door(n, 0, .6, 1.8, 2.8, 'archd', WOODD)
    b.steps(n, 0, 5.0, 3)
    b.win(n, 0, 6.2, 1.2, 1.7, 'arch', None, WHITEW)
    b.col(n, STONEL)
    b.box(n, 0, 11.4, 12.4, .5)
    b.battle(n, 0, 11.9, 12.2, .7, STONEL, 1.0, .7)
    b.wall(n, 0, 11.9, 4.4, 6.0, 'brick', (.76, .56, .40))
    b.clock(n, 0, 15.0, 1.4)
    b.col(n, STONEL)
    b.box(n, 0, 17.9, 5.0, .4)
    b.roof_hip(n, 0, 18.3, 4.4, 2.8, .3, (.42, .58, .55), .4)
    b.flag(n, 0, 21.1, 2.4, (.2, .4, .75))


def twn_school(b, n):
    b.house(n, w=17, floors=2, fh=4.2, mat='brick', wc=BRICK, roof='hip', rc=SLATE, rise=2.6, over=.6, nwin=6, door='double' if False else 'archd', dpos=0,
            dwid=1.8, dhgt=2.9, steps=3, wfr=WHITEW, winw=1.2, winh=2.2, mats=['brick', 'brick'], base_h=.0)
    b.col(n, WHITEW)
    b.box(n, 0, 4.1, 17.2, .3)
    b.box(n, 0, 0, 17.4, .35)
    b.wall(n, 0, 8.4, 4.4, 2.6, 'brick', BRICK)
    b.roof_hip(n, 0, 11.0, 4.4, 2.2, .3, SLATE, .8)
    b.col(n, WHITEW)
    b.ov(n, 0, 9.6, 1.4, 1.4)
    b.col(n, (.15, .12, .1))
    b.ov(n, 0, 9.6, 1.0, 1.0)
    b.col(n, GOLD)
    b.ov(n, 0, 9.5, .5, .6)
    b.col(n, WHITEW)
    b.box(n, 0, 5.2, 3.4, 1.8)
    b.book(n, 0, 6.1, 1.4)
    b.flag(n, 9.6, 0, 9.0, (.2, .4, .75))
    b.fence(n, -12.5, -9.6, 0, 1.2, (.25, .27, .3))
    b.fence(n, 9.6, 12.5, 0, 1.2, (.25, .27, .3))
    b.tree(n, -10.2, 0, 6.0)
    b.col(n, (.95, .75, .3))
    b.ov(n, -7.0, .25, .5, .5)
    b.ov(n, -6.0, .25, .5, .5)


def twn_market(b, n):
    b.wall(n, 0, 4.2, 22, 5.0, 'plaster', CREAM)
    b.col(n, TIMBER)
    for k in range(12):
        b.box(n, -10.0 + k * 1.82, 4.2, .2, 5.0)
    b.box(n, 0, 4.2, 22.4, .3)
    for dx in (-8.0, -4.0, 4.0, 8.0):
        b.win(n, dx, 6.8, 1.2, 1.6, 'plain', (.3, .5, .4), (.4, .27, .17))
    b.roof_gable(n, 0, 9.2, 22, 3.0, .6, TILE2)
    b.col(n, WOODD)
    b.box(n, 0, 12.0, 1.8, 1.0)
    b.roof_hip(n, 0, 13.0, 1.8, .9, .2, TILE2, .3) if False else b.roof_cone(n, 0, 12.9, 2.0, 1.2, TILE2, .2)
    b.col(n, (.13, .1, .08))
    b.box(n, 0, 4.2, 22, 0.0)
    b.col(n, STONE)
    for k in range(6):
        b.box(n, -9.0 + k * 3.6, 0, .9, 4.2)
    b.col(n, (.12, .1, .09), .85)
    for k in range(5):
        b.box(n, -7.2 + k * 3.6, 0, 2.7, 3.0)
        b.poly(n, arc(-7.2 + k * 3.6, 3.0, 1.35, 1.2, 0, 180, 10))
    for k, (c1, c2, g) in enumerate(((RED, WHITEW, RED), ((.2, .45, .75), WHITEW, (.95, .75, .2)), ((.2, .6, .3), WHITEW, (.9, .45, .15)),
                                     ((.9, .55, .15), WHITEW, (.55, .75, .3)), (RED, WHITEW, (.9, .8, .3)))):
        x = -7.2 + k * 3.6
        b.col(n, WOOD)
        b.box(n, x, 0, 2.3, .8)
        for i in range(3):
            b.crate(n, x - .8 + i * .8, .8, .7, .28, g if i % 2 else _mix(g, (.3, .7, .3), .5))
        b.awning(n, x, 2.1, 2.5, .8, c1, c2, 6)
    b.banner(n, -10.4, 9.0, .8, 2.2, RED)
    b.banner(n, 10.4, 9.0, .8, 2.2, (.2, .45, .75))
    b.crate(n, -12.1, 0, 1.0, .6, (.9, .8, .3))
    b.barrel(n, 12.0, 0, .9, 1.1)


def twn_hospital(b, n):
    wc = (.96, .95, .91)
    b.wall(n, 0, 0, 10, 12.4, 'plaster', wc)
    for s in (-1, 1):
        b.wall(n, s * 9.5, 0, 9, 9.6, 'brick', (.72, .5, .40))
        b.roof_hip(n, s * 9.5, 9.6, 9.0, 1.8, .5, SLATE, 3.0)
        for dx in (-2.6, 0, 2.6):
            for f in range(3):
                b.win(n, s * 9.5 + dx, 1.8 + f * 2.9, 1.1, 1.5, 'plain', None, WHITEW)
    for f in range(3):
        for dx in (-3.2, -1.6, 1.6, 3.2):
            if f == 0 and abs(dx) < 2:
                continue
            b.win(n, dx, 1.8 + f * 3.6, 1.0, 1.7, 'plain', None, WHITEW)
    b.col(n, STONEL)
    b.box(n, 0, 12.4, 10.6, .5)
    b.roof_gable(n, 0, 12.9, 10, 2.4, .4, SLATE)
    b.cross(n, 0, 14.0, 2.0)
    b.col(n, (.35, .38, .42))
    b.box(n, 0, 3.4, 5.0, .25)
    b.col(n, (.86, .12, .16))
    b.box(n, 0, 3.0, 5.0, .4)
    for s in (-1, 1):
        b.col(n, (.5, .5, .52))
        b.box(n, s * 2.2, 0, .2, 3.1)
    b.door(n, 0, 0, 2.6, 2.6, 'glass', fr=(.4, .4, .42))
    b.col(n, (.3, .3, .34))
    b.ov(n, -4.6, 2.5, 1.0, 1.0)
    b.chimney(n, -11.5, 10.0, 2.2, 1.0, BRICK2, smoke=False)
    b.ambulance(n, 17.4, 0, -1) if False else b.ambulance(n, -17.0, 0, -1)


def twn_gate(b, n):
    b.wall(n, 0, 0, 12, 12.0, 'stone', STONE)
    b.col(n, STONE)
    for s in (-1, 1):
        b.box(n, s * 5.0, 12.0, 2.2, 1.6)
    b.box(n, 0, 12.0, 12.4, .6)
    b.battle(n, 0, 12.6, 12.4, 1.1, STONE, 1.3, .8)
    b.col(n, (.1, .09, .1))
    b.box(n, 0, 0, 4.4, 5.4)
    b.poly(n, arc(0, 5.4, 2.2, 2.0, 0, 180, 14))
    b.col(n, WOODD)
    b.box(n, -2.1, 0, .4, 5.4)
    b.box(n, 2.1, 0, .4, 5.4)
    b.col(n, STONEL)
    b.ln(n, arc(0, 5.4, 2.4, 2.2, 0, 180, 14), 5)
    b.win(n, -3.8, 8.2, .3, 1.6, 'slit')
    b.win(n, 3.8, 8.2, .3, 1.6, 'slit')
    b.win(n, 0, 9.6, 1.0, 1.6, 'arch', None, STONEL)
    b.col(n, (.8, .75, .65))
    b.box(n, 0, 12.0, 3.6, .0)
    b.banner(n, -3.8, 12.4, .9, 2.4, RED, 'star')
    b.banner(n, 3.8, 12.4, .9, 2.4, (.2, .45, .75), 'star')
    b.flag(n, 0, 12.6, 3.0, GOLD)
    b.col(n, (.5, .5, .52))
    for i in range(6):
        b.ln(n, [-1.9 + i * .76, 5.0, -1.9 + i * .76, 6.9], 1)
    b.ln(n, [-2, 6.0, 2, 6.0], 1)


def twn_granary(b, n):
    b.house(n, w=13, floors=3, fh=3.4, mat='brick', wc=BRICK2, roof='gable', rc=(.36, .32, .30), rise=4.0, over=.6, nwin=3, win='arch', winw=1.0, winh=1.6,
            door='archd', dpos=-3.6, dwid=2.2, dhgt=3.0, wfr=(.86, .82, .74), mats=['brick'] * 3)
    b.col(n, (.35, .25, .17))
    for f in (1, 2):
        b.box(n, 3.6, f * 3.4 + .5, 2.0, 2.4)
        b.col(n, (.2, .14, .1))
        b.box(n, 3.6, f * 3.4 + .6, 1.7, 2.2)
        b.col(n, (.35, .25, .17))
    b.col(n, WOODD)
    b.box(n, 0, 10.2, 3.0, .24)
    b.ln(n, [0, 10.2, 0, 8.6], 1)
    b.box(n, 0, 8.3, .5, .4)
    b.col(n, (.9, .8, .3))
    for i in range(3):
        b.ov(n, -7.6 + i * .9, .45, .9, .9)
    b.crate(n, 7.4, 0, 1.0, .6, (.9, .8, .3))


# ================================================================================================ CITY
def curtain(b, n, cx, y, w, h, fh=3.8, c=(.34, .54, .72), cell=2.2, lit=.5, frame=(.82, .84, .86)):
    """A glass curtain wall: floors x bays of glass, some glowing at night."""
    b.col(n, frame)
    b.box(n, cx, y, w, h)
    rows, cols = max(1, int(h / fh)), max(2, int(w / cell))
    bw = w / float(cols)
    rr = b.rng
    for r in range(rows):
        for k in range(cols):
            x = cx - w / 2.0 + (k + .5) * bw
            yy = y + r * fh + .45
            if b.night:
                on = rr.random() < lit
                n.col((1.0, .86, .46) if on else (.09, .13, .22))
            else:
                n.col(_mix(c, (.8, .9, .97), rr.random() * .35))
            b.box(n, x, yy, bw - .3, fh - .8)
            if not b.night and rr.random() < .3:
                n.col((1, 1, 1), .22)
                b.box(n, x - bw * .2, yy, bw * .3, fh - .8)


def vil_dummy():
    pass


def cty_apartments(b, n):
    b.wall(n, 0, 0, 22, 28, 'concrete', (.82, .78, .72))
    for f in range(9):
        for k in range(6):
            x = -9.2 + k * 3.7
            b.win(n, x, 2.0 + f * 3.0, 1.6, 1.7, 'plain', None, (.92, .92, .9))
            if (f + k) % 2 == 0:
                b.col(n, CONCD)
                b.box(n, x, f * 3.0 + .75, 2.6, .16)
                b.col(n, (.25, .27, .3))
                b.box(n, x, f * 3.0 + 1.3, 2.6, .05)
                b.col(n, (.7, .5, .35), .9)
                for i in range(4):
                    b.box(n, x - 1.0 + i * .66, f * 3.0 + .9, .05, .4)
    b.col(n, (.55, .6, .65))
    b.box(n, 0, 0, 22.4, 3.4)
    for s in (-1, 1):
        b.col(n, (.3, .45, .6) if not b.night else (1, .86, .46))
        b.box(n, s * 6.6, .5, 4.4, 2.2)
    b.door(n, 0, 0, 2.6, 2.6, 'glass', fr=(.3, .3, .32))
    b.col(n, (.25, .27, .3))
    b.box(n, 0, 2.9, 5.5, .3)
    b.col(n, (.9, .6, .2))
    b.box(n, 0, 3.4, 22.4, .5)
    b.col(n, CONCD)
    b.box(n, 0, 28, 22.6, .6)
    b.col(n, (.45, .5, .55))
    b.box(n, -6.0, 28.6, 3.0, 2.0)
    b.box(n, 6.0, 28.6, 2.0, 1.0)
    b.col(n, (.3, .3, .32))
    b.ln(n, [-6.0, 30.6, -6.0, 31.2], 1)


def cty_brownstones(b, n):
    cols = [(.55, .34, .27), (.62, .42, .32), (.50, .38, .34)]
    for i, c in enumerate(cols):
        cx = -5.3 + i * 5.3
        b.wall(n, cx, 0, 5.2, 14.2, 'stone', c)
        b.col(n, _mul(c, .7))
        b.box(n, cx, 13.4, 5.5, .9)
        b.col(n, _mul(c, .55))
        b.box(n, cx, 14.2, 5.7, .5)
        for f in range(4):
            for dx in (-1.2, 1.2):
                if f == 0 and dx == -1.2:
                    continue
                b.win(n, cx + dx, 2.4 + f * 3.3 + (.4 if f == 0 else 0), .95, 1.9, 'plain', None, (.94, .92, .88))
                b.col(n, _mul(c, .6))
                b.box(n, cx + dx, 3.7 + f * 3.3 + (.4 if f == 0 else 0), 1.4, .22)
        b.door(n, cx - 1.2, 2.0, 1.2, 2.5, 'wood', (.15, .22, .18), fr=(.94, .92, .88))
        b.steps(n, cx - 1.2, 1.5, 10, STONEL, .2)
        b.col(n, (.2, .22, .25))
        b.ln(n, [cx - 2.3, 2.0, cx - 2.3, 3.0], 2)
    b.col(n, (.25, .27, .3))
    for i in range(3):
        b.ln(n, [-7.9 + i * 5.3, 1.9, -7.9 + i * 5.3 + 1.4, 1.9], 1)
    b.tree(n, 9.0, 0, 5.5)


def cty_skyscraper(b, n):
    b.col(n, (.5, .52, .56))
    b.box(n, 0, 0, 25, 8)
    curtain(b, n, 0, 0, 24, 8, 4.0, (.3, .5, .68), 3.0)
    curtain(b, n, 0, 8, 21, 92, 3.8, (.32, .54, .72), 2.2)
    curtain(b, n, 0, 100, 16, 24, 3.8, (.34, .56, .74), 2.2)
    curtain(b, n, 0, 124, 10, 14, 3.8, (.36, .58, .76), 2.2)
    b.col(n, (.45, .48, .52))
    for y, w in ((100, 21.4), (124, 16.4), (138, 10.4)):
        b.box(n, 0, y - .3, w, .6)
    b.col(n, (.3, .32, .36))
    b.box(n, 0, 138, 6.0, 2.0)
    b.ln(n, [0, 140, 0, 156], 3)
    b.col(n, RED)
    b.ov(n, 0, 156.4, .6, .6)
    b.door(n, 0, 0, 4.4, 4.0, 'glass', fr=(.2, .2, .22))
    b.col(n, (.2, .22, .25))
    b.box(n, 0, 4.4, 9, .4)


def cty_office(b, n):
    b.col(n, CONC)
    b.box(n, 0, 0, 30, 46)
    rows = 11
    for r in range(rows):
        y = 3.2 + r * 3.8
        if b.night:
            n.col((1.0, .86, .46) if b.rng.random() < .5 else (.09, .13, .22))
        else:
            n.col((.34, .55, .72))
        b.box(n, 0, y, 28.4, 2.2)
        b.col(n, (.3, .32, .36), .6)
        for k in range(1, 12):
            b.ln(n, [-14.2 + k * 2.37, y, -14.2 + k * 2.37, y + 2.2], 1)
    b.col(n, CONCD)
    b.box(n, 0, 46, 30.4, .5)
    b.col(n, CONC)
    b.box(n, 0, 46.5, 18, 5)
    curtain(b, n, 0, 46.5, 17, 4.6, 4.6, (.34, .55, .72), 2.2)
    b.col(n, (.5, .52, .56))
    b.box(n, -9, 51.5, 3, 1.5)
    b.box(n, 8, 51.5, 4, 2.0)
    b.ln(n, [10.0, 53.5, 10.0, 55.5], 2)
    b.col(n, (.3, .32, .36))
    b.box(n, 0, 0, 30, 3.0)
    for k in range(5):
        b.col(n, (.3, .5, .68) if not b.night else (1, .86, .46))
        b.box(n, -10 + k * 5, .4, 3.8, 2.2)
    b.door(n, 0, 0, 3.0, 2.8, 'glass', fr=(.25, .25, .27))


def cty_deco(b, n):
    cream, gold = (.88, .82, .68), (.9, .74, .3)
    tiers = [(0, 28, 26), (28, 28, 20), (56, 22, 14), (78, 12, 8)]
    for y, h, w in tiers:
        b.col(n, cream)
        b.box(n, 0, y, w, h)
        b.col(n, (.2, .3, .42) if not b.night else (.1, .14, .24))
        k = int(w / 2.2)
        for i in range(k):
            x = -w / 2.0 + (i + .5) * w / k
            b.box(n, x, y + 1.0, w / k * .46, h - 2.0)
            if b.night:
                n.col((1.0, .86, .46) if b.rng.random() < .55 else (.1, .14, .24))
                b.box(n, x, y + 1.0, w / k * .46, h - 2.0)
        b.col(n, cream)
        for i in range(k + 1):
            b.box(n, -w / 2.0 + i * w / k, y, .6, h)
        b.col(n, gold)
        b.box(n, 0, y + h - .6, w + .5, .6)
        b.box(n, 0, y + h, w - 1.0, .35)
    b.col(n, cream)
    b.poly(n, [-3.6, 90, 3.6, 90, 1.6, 100, -1.6, 100])
    b.col(n, gold)
    b.ln(n, [0, 100, 0, 112], 3)
    b.poly(n, [-1.1, 94, 1.1, 94, 0, 99])
    b.col(n, gold)
    b.box(n, 0, 0, 10, 8)
    b.col(n, (.15, .12, .1))
    b.box(n, 0, 0, 4.0, 5.0)
    b.poly(n, arc(0, 5.0, 2.0, 1.4, 0, 180, 8))
    b.col(n, gold)
    for i in range(3):
        b.ln(n, [-2.0 + i * 2.0, 0, -2.0 + i * 2.0, 6.0], 1)
    b.flag(n, 0, 112, 5.0, RED, 2.4, 1.2)


def cty_villa(b, n):
    b.wall(n, -1.0, 0, 13, 3.6, 'plaster', WHITEW)
    b.col(n, (.55, .4, .28))
    b.box(n, 2.0, 3.6, 14, 3.4)
    b.col(n, (.78, .58, .4), .6)
    for k in range(28):
        b.ln(n, [-4.8 + k * .5, 3.6, -4.8 + k * .5, 7.0], 1)
    b.col(n, (.92, .92, .9))
    b.box(n, 2.0, 7.0, 15.0, .35)
    b.box(n, -1.0, 3.5, 13.4, .2)
    b.glass(n, -3.5, .3, 6.4, 3.0)
    b.col(n, (.2, .2, .22))
    for k in range(1, 4):
        b.box(n, -6.7 + k * 1.6, .3, .1, 3.0)
    b.glass(n, 3.0, 4.2, 6.0, 2.2)
    b.col(n, (.2, .2, .22))
    b.box(n, 3.0, 4.2, .1, 2.2)
    b.col(n, (.6, .62, .65))
    b.box(n, 6.6, 0, 4.4, 3.2)
    b.col(n, (.45, .47, .5), .6)
    for k in range(1, 8):
        b.ln(n, [4.4, k * .4, 8.8, k * .4], 1)
    b.door(n, -.3, 0, 1.2, 2.4, 'wood', (.4, .28, .2))
    b.col(n, (.5, .5, .52))
    b.box(n, -.3, -.0, 1.8, .0)
    b.bush(n, -8.2, 0, 1.0)
    b.bush(n, 9.6, 0, 1.0)
    b.tree(n, 11.3, 0, 6.0)
    b.col(n, (.55, .6, .65))
    b.box(n, -2, 0, 8, .1)


def cty_shops(b, n):
    b.wall(n, 0, 4.2, 18, 15.2, 'brick', BRICK2)
    b.col(n, (.9, .88, .82))
    for f in range(4):
        b.box(n, 0, 4.2 + f * 3.8, 18.2, .25)
    for f in range(4):
        for k in range(4):
            x = -6.75 + k * 4.5
            b.win(n, x, 6.4 + f * 3.8, 1.4, 1.9, 'plain', None, (.94, .92, .88))
            if f < 3 and f % 2 == 0:
                b.col(n, (.25, .27, .3))
                b.box(n, x, 4.9 + f * 3.8, 2.2, .05)
    b.col(n, (.2, .2, .22))
    b.box(n, 0, 0, 18, 4.2)
    shop = [((.8, .25, .22), 'bread'), ((.2, .5, .7), 'book'), ((.2, .6, .35), 'mug')]
    for i, (c, ic) in enumerate(shop):
        x = -6.0 + i * 6.0
        b.glass(n, x, .3, 4.0, 2.6)
        b.col(n, (.2, .2, .22))
        b.box(n, x + 1.4, 0, 1.0, 2.5)
        b.awning(n, x, 2.9, 5.0, .9, c, WHITEW, 10)
        b.col(n, c)
        b.box(n, x, 3.9, 4.6, .55)
        b.sign_icon(n, x, 4.15, ic) if False else None
    b.col(n, CONCD)
    b.box(n, 0, 19.4, 18.6, .9)
    b.col(n, _mul(CONCD, .8))
    b.box(n, 0, 20.3, 18.9, .25)
    b.col(n, (.5, .5, .55))
    b.box(n, -5.5, 20.5, 3.5, 1.8)
    b.box(n, 5.0, 20.5, 2.0, 1.0)


def cty_station(b, n):
    st = (.74, .68, .58)
    b.wall(n, 0, 0, 50, 14, 'stone', st)
    for s in (-1, 1):
        b.wall(n, s * 16.5, 0, 17, 14, 'stone', _mul(st, .94))
        for k in range(3):
            b.win(n, s * (11.5 + k * 5.0), 6.2, 2.0, 3.6, 'arch', None, (.92, .9, .85))
            b.win(n, s * (11.5 + k * 5.0), 1.4, 1.6, 2.4, 'arch', (.3, .3, .34) if False else None, (.92, .9, .85))
        b.col(n, st)
        b.box(n, s * 16.5, 14, 17.4, .8)
        b.battle(n, s * 16.5, 14.8, 17.2, .9, st, 1.2, .8)
    b.col(n, st)
    b.box(n, 0, 0, 16.4, 20)
    b.col(n, (.45, .5, .58) if not b.night else (.09, .13, .22))
    b.box(n, 0, 0, 12.8, 13)
    b.poly(n, arc(0, 13, 6.4, 6.0, 0, 180, 18))
    curtain(b, n, 0, 0.0, 12.0, 13.0, 3.2, (.46, .62, .78), 1.6, .5) if False else None
    b.col(n, (.25, .27, .3))
    for k in range(-5, 6):
        b.ln(n, [k * 1.2, 0, k * 1.2 * .94, 13 + 5.8 * math.sqrt(max(0, 1 - (k * 1.2 / 6.4) ** 2)) - .5], 1)
    b.ln(n, [-6.4, 6.6, 6.4, 6.6], 1)
    b.ln(n, [-6.4, 10.0, 6.4, 10.0], 1)
    b.col(n, st)
    b.poly(n, arc(0, 13, 7.6, 7.0, 0, 180, 18) + [0, 13]) if False else None
    b.ln(n, arc(0, 13, 6.6, 6.2, 0, 180, 18), 6)
    b.clock(n, 0, 21.0, 1.5)
    b.col(n, st)
    b.box(n, 0, 19.0, 3.8, 3.8)
    b.clock(n, 0, 21.0, 1.5)
    b.roof_hip(n, 0, 22.9, 3.8, 2.0, .3, SLATE, 1.0)
    b.col(n, (.3, .32, .36))
    b.box(n, 0, 0, 51, .8)
    b.col(n, (.8, .8, .78))
    b.box(n, 0, 3.6, 16, .22)
    b.flag(n, 0, 24.9, 3.0, (.2, .4, .75))


def cty_school(b, n):
    b.wall(n, -4.0, 0, 24, 13.0, 'brick', BRICK3)
    b.col(n, WHITEW)
    for f in range(3):
        b.box(n, -4.0, f * 4.3, 24.2, .22)
    for f in range(3):
        for k in range(7):
            x = -13.2 + k * 3.7
            if f == 0 and abs(x + 4.0) < 3.2:
                continue
            b.glass(n, x, f * 4.3 + .8, 2.4, 2.4)
            b.col(n, WHITEW)
            b.ln(n, [x, f * 4.3 + .8, x, f * 4.3 + 3.2], 2)
            b.ln(n, [x - 1.2, f * 4.3 + 2.0, x + 1.2, f * 4.3 + 2.0], 2)
    b.col(n, CONCD)
    b.box(n, -4.0, 13.0, 24.6, .6)
    b.wall(n, -4.0, 13.6, 24, .8, 'plaster', (.9, .9, .88))
    b.wall(n, 14.0, 0, 12, 9.0, 'concrete', (.86, .84, .8))
    b.col(n, (.55, .6, .65))
    b.poly(n, [8.0, 9.0, 20.0, 9.0, 18.0, 11.0, 10.0, 11.0])
    for k in range(4):
        b.glass(n, 10.0 + k * 2.6, 3.0, 2.0, 2.4)
    b.door(n, -4.0, 0, 3.0, 2.6, 'glass', fr=(.3, .3, .32))
    b.col(n, (.2, .4, .7))
    b.box(n, -4.0, 2.9, 7.0, .4)
    b.col(n, WHITEW)
    b.box(n, -4.0, 14.4, 6.0, 2.4)
    b.book(n, -4.0, 15.6, 1.8)
    b.flag(n, -14.6, 0, 16.0, (.2, .4, .75), 2.4, 1.3)
    b.col(n, (.3, .5, .3))
    b.box(n, 22.0, 0, 3.0, .6)
    b.fence(n, -17.5, -15.2, 0, 1.4, (.3, .32, .36))
    b.tree(n, 19.5, 0, 6.5)


def cty_market(b, n):
    st = (.80, .74, .62)
    b.wall(n, 0, 0, 40, 10.5, 'stone', st)
    b.col(n, (.26, .3, .34))
    b.poly(n, arc(0, 10.5, 20.0, 9.0, 0, 180, 24) if False else [-20, 10.5, 20, 10.5, 18, 15.5, 10, 18.5, 0, 19.4, -10, 18.5, -18, 15.5])
    b.col(n, (.6, .8, .88) if not b.night else (.35, .45, .6))
    b.poly(n, [-18.4, 10.7, 18.4, 10.7, 16.8, 15.2, 9.6, 17.9, 0, 18.7, -9.6, 17.9, -16.8, 15.2])
    b.col(n, (.2, .24, .28))
    for k in range(-8, 9):
        b.ln(n, [k * 2.2, 10.6, k * 2.2 * .85, 14.5 + 4.2 * (1 - abs(k) / 9.0)], 1)
    b.ln(n, [-18.8, 10.7, -17.0, 15.4, -9.8, 18.0, 0, 18.9, 9.8, 18.0, 17.0, 15.4, 18.8, 10.7], 3)
    b.col(n, st)
    b.box(n, 0, 10.5, 40.8, .6)
    b.col(n, (.12, .1, .09))
    b.box(n, 0, 0, 7.4, 6.6)
    b.poly(n, arc(0, 6.6, 3.7, 3.0, 0, 180, 12))
    b.col(n, (.95, .88, .6))
    for k in range(3):
        b.ov(n, -1.4 + k * 1.4, 1.6, 1.0, .9)
    b.col(n, STONEL)
    b.ln(n, arc(0, 6.6, 4.1, 3.4, 0, 180, 12), 5)
    for s in (-1, 1):
        for k in range(3):
            b.col(n, (.12, .1, .09), .9)
            b.box(n, s * (9.5 + k * 3.6), 0, 2.4, 3.6)
            b.poly(n, arc(s * (9.5 + k * 3.6), 3.6, 1.2, 1.1, 0, 180, 8))
            b.col(n, STONEL)
            b.ln(n, arc(s * (9.5 + k * 3.6), 3.6, 1.4, 1.3, 0, 180, 8), 3)
    for k, (c1, g) in enumerate(((RED, RED), ((.2, .45, .75), (.95, .75, .2)), ((.2, .6, .3), (.9, .45, .15)), ((.9, .55, .15), (.55, .75, .3)))):
        x = -15.0 + k * 10.0
        if abs(x) < 4:
            continue
        b.col(n, WOOD)
        b.box(n, x, 0, 2.4, .8)
        for i in range(3):
            b.crate(n, x - .8 + i * .8, .8, .7, .28, g if i % 2 else _mix(g, (.3, .7, .3), .5))
        b.awning(n, x, 2.2, 2.7, .8, c1, WHITEW, 6)
    b.col(n, (.7, .2, .2))
    b.box(n, 0, 11.0, 12, 1.8)
    b.col(n, (.95, .9, .6))
    for k in range(5):
        b.ov(n, -4.0 + k * 2.0, 11.9, 1.2, 1.2)
    b.banner(n, -19.0, 10.4, .9, 2.8, RED)
    b.banner(n, 19.0, 10.4, .9, 2.8, (.2, .45, .75))
    b.flag(n, 0, 19.4, 2.6, GOLD)


def cty_hospital(b, n):
    wc = (.95, .95, .93)
    for s in (-1, 1):
        curtain(b, n, s * 16.0, 0, 14, 20, 3.6, (.45, .62, .75), 2.0, .35, (.92, .93, .94))
        b.col(n, CONCD)
        b.box(n, s * 16.0, 20, 14.4, .7)
    b.wall(n, 0, 0, 18, 46, 'concrete', wc)
    for f in range(12):
        for k in range(6):
            x = -7.5 + k * 3.0
            b.win(n, x, 2.2 + f * 3.7 + (1.3 if f == 0 else 0), 1.3, 1.6, 'plain', None, (.85, .88, .9), sill=False)
    b.col(n, wc)
    b.box(n, 0, 46, 18.6, .8)
    b.box(n, 0, 46.8, 8, 3.0)
    b.col(n, (.5, .52, .56))
    b.box(n, 3.0, 49.8, 3.0, 1.0)
    b.cross(n, 0, 40.2, 5.0)
    b.col(n, (.86, .12, .16))
    b.box(n, 0, 41.8, 18.2, .0)
    b.col(n, (.4, .42, .46))
    b.box(n, 0, 0, 20, 4.4)
    b.door(n, 0, 0, 5.2, 3.2, 'glass', fr=(.3, .3, .32))
    b.col(n, (.86, .12, .16))
    b.box(n, 0, 3.6, 11, .5)
    b.col(n, (.8, .82, .85))
    b.box(n, 0, 4.1, 11.6, .25)
    b.col(n, (.5, .56, .6))
    b.box(n, -16, 20.7, 12, .4)
    b.col(n, (.25, .3, .36))
    b.ov(n, 16.0, 21.4, 8.0, 1.6)
    b.col(n, (.95, .95, .95))
    b.ln(n, [14.0, 21.1, 14.0, 21.7], 3)
    b.ln(n, [18.0, 21.1, 18.0, 21.7], 3)
    b.ln(n, [14.0, 21.4, 18.0, 21.4], 3)
    b.ambulance(n, -22.5 + 0, 0, 1) if False else None
    b.ambulance(n, -18.0, 0, 1)
    b.ambulance(n, 18.5, 0, -1)


def cty_cityhall(b, n):
    st = (.88, .86, .80)
    b.wall(n, 0, 3.0, 36, 15.0, 'plaster', st)
    b.col(n, STONEL)
    b.box(n, 0, 0, 38, .6)
    b.col(n, _mul(st, .86))
    b.box(n, 0, 3.0, 38, .3)
    for f in range(2):
        for k in range(8):
            x = -15.5 + k * 4.4
            if abs(x) < 5.5:
                continue
            b.win(n, x, 7.0 + f * 5.4, 1.5, 2.6, 'arch', None, WHITEW)
    b.col(n, WHITEW)
    for k in range(8):
        b.box(n, -7.0 + k * 2.0, 3.0, .9, 11.0)
    b.box(n, 0, 14.0, 17.0, .9)
    b.tri(n, -8.8, 14.9, 8.8, 14.9, 0, 19.2)
    b.col(n, STONEL)
    b.tri(n, -7.4, 15.2, 7.4, 15.2, 0, 18.4)
    b.col(n, _mul(st, .8))
    b.ov(n, 0, 16.0, 2.2, 2.2)
    b.door(n, 0, 3.0, 2.6, 4.6, 'archd', WOODD)
    b.steps(n, 0, 16.0, 15, STONEL, .2)
    b.col(n, st)
    b.box(n, 0, 18.0, 12, 5.4)
    for k in range(6):
        b.col(n, WHITEW)
        b.box(n, -5.0 + k * 2.0, 18.0, .5, 5.4)
        b.win(n, -4.0 + k * 2.0, 20.0, .8, 1.8, 'arch', None, WHITEW) if k < 5 else None
    b.col(n, STONEL)
    b.box(n, 0, 23.4, 13, .6)
    b.dome(n, 0, 24.0, 6.0, 6.6, (.45, .66, .6))
    b.col(n, WHITEW)
    b.box(n, 0, 30.4, 2.2, 2.4)
    b.roof_cone(n, 0, 32.8, 2.4, 2.4, (.45, .66, .6), .1)
    b.flag(n, 0, 35.0, 3.0, (.2, .4, .75))
    b.fence(n, -20, -16, 0, 1.2, (.3, .32, .36)) if False else None


def cty_hotel(b, n):
    b.wall(n, 0, 0, 22, 46, 'concrete', (.88, .84, .78))
    for f in range(13):
        for k in range(5):
            x = -8.8 + k * 4.4
            if f == 0:
                continue
            b.col(n, _mul((.78, .72, .66), 1))
            b.box(n, x, 3.2 + (f - 1) * 3.3, 3.2, 3.1)
            b.glass(n, x, 3.4 + (f - 1) * 3.3, 2.6, 2.4)
            b.col(n, (.35, .3, .28))
            b.box(n, x, 3.2 + (f - 1) * 3.3, 3.4, .14)
    b.col(n, (.25, .3, .4))
    b.box(n, 0, 0, 26, 7.0)
    for k in range(4):
        b.col(n, (1, .86, .46) if b.night else (.6, .78, .9))
        b.box(n, -10.0 + k * 6.6, 1.0, 4.0, 3.2) if abs(-10.0 + k * 6.6) > 2.5 else None
    b.door(n, 0, 0, 3.0, 3.0, 'glass', fr=(.9, .85, .7))
    b.col(n, (.55, .15, .2))
    b.box(n, 0, 3.6, 9.0, .6)
    b.col(n, GOLD)
    b.box(n, 0, 4.2, 9.2, .15)
    for s in (-1, 1):
        b.col(n, GOLD)
        b.box(n, s * 3.8, 0, .35, 3.6)
    b.col(n, (.2, .22, .3))
    b.box(n, 0, 7.0, 26.4, .5)
    b.col(n, (.72, .15, .2))
    b.box(n, 0, 46, 22.6, .8)
    b.box(n, 0, 46.8, 14, 2.4)
    b.col(n, (1, .95, .8))
    for k in range(5):
        b.ov(n, -5.0 + k * 2.5, 48.0, 1.5, 1.5)
    b.col(n, (.4, .42, .46))
    b.ln(n, [8.0, 49.2, 8.0, 52.0], 2)


# ================================================================================================ CASTLE
def cas_keep(b, n):
    st = (.62, .60, .57)
    b.wall(n, 0, 0, 19, 30, 'stone', st)
    for s in (-1, 1):
        b.wall(n, s * 9.6, 0, 4.4, 34, 'stone', _mul(st, .94))
        b.col(n, STONED)
        b.box(n, s * 9.6, 34, 5.0, .7)
        b.battle(n, s * 9.6, 34.7, 5.0, 1.1, STONED, 1.1, .8)
    b.col(n, STONED)
    b.box(n, 0, 30, 20.4, .8)
    b.battle(n, 0, 30.8, 19.0, 1.4, st, 1.5, 1.0)
    b.col(n, st)
    b.box(n, 0, 32.2, 15.5, .0)
    for k in range(3):
        b.win(n, -5 + k * 5, 24, .4, 3.0, 'slit')
    for k in range(2):
        b.win(n, -3.5 + k * 7.0, 15.5, 1.4, 2.6, 'arch', None, STONEL)
    for s in (-1, 1):
        b.win(n, s * 9.6, 20.0, .4, 2.4, 'slit')
        b.win(n, s * 9.6, 27.0, .4, 2.4, 'slit')
    b.col(n, STONED)
    b.box(n, 0, 9.0, 19.4, .35)
    b.door(n, 0, 5.0, 2.8, 4.2, 'archd', WOODD, fr=STONEL)
    b.col(n, WOODD)
    b.poly(n, [-1.6, 5.0, 1.6, 5.0, 2.4, 0, -2.4, 0]) if False else None
    for i in range(10):
        b.col(n, STONEL if i % 2 == 0 else _mul(STONEL, .9))
        b.box(n, 0, 4.6 - i * .5, 3.6 + i * .5, .5)
    b.flag(n, 0, 32.2, 6.0, (.7, .12, .15), 2.6, 1.4)
    b.banner(n, -5.0, 14.0, 1.0, 3.0, (.7, .12, .15))
    b.banner(n, 5.0, 14.0, 1.0, 3.0, (.7, .12, .15))


def cas_gatehouse(b, n):
    st = (.62, .60, .57)
    b.wall(n, 0, 0, 13, 14, 'stone', st)
    for s in (-1, 1):
        cx = s * 9.0
        b.col(n, st)
        b.box(n, cx, 0, 8, 21)
        b.col(n, (1, 1, 1), .1)
        b.box(n, cx - 2.2 * s, 0, 2.0, 21)
        b.col(n, STONED, .6)
        for k in range(1, 9):
            b.ln(n, [cx - 4, k * 2.3, cx + 4, k * 2.3], 1)
        b.col(n, STONED)
        b.box(n, cx, 21, 8.8, .7)
        b.roof_cone(n, cx, 21.7, 8.4, 6.0, (.62, .24, .22), .5)
        b.win(n, cx, 13, .4, 2.6, 'slit')
        b.win(n, cx, 8.0, .4, 2.6, 'slit')
        b.win(n, cx, 17.5, .9, 1.4, 'arch', None, STONEL)
        b.flag(n, cx, 27.7, 2.4, (.7, .12, .15), 1.7, .9)
    b.col(n, STONED)
    b.box(n, 0, 14, 13.4, .7)
    b.battle(n, 0, 14.7, 13.0, 1.3, st, 1.4, 1.0)
    b.col(n, (.07, .06, .07))
    b.box(n, 0, 0, 5.2, 7.0)
    b.poly(n, arc(0, 7.0, 2.6, 2.4, 0, 180, 14))
    b.col(n, (.3, .3, .34))
    for i in range(8):
        b.ln(n, [-2.4 + i * .68, 0, -2.4 + i * .68, 8.6 if abs(-2.4 + i * .68) < 1.6 else 7.4], 2)
    for j in range(1, 7):
        b.ln(n, [-2.5, j * 1.1, 2.5, j * 1.1], 2)
    b.col(n, STONEL)
    b.ln(n, arc(0, 7.0, 2.8, 2.6, 0, 180, 14), 5)
    b.col(n, WOOD)
    b.poly(n, [-2.6, 0, 2.6, 0, 3.3, -1.1, -3.3, -1.1]) if False else None
    b.banner(n, 0, 13.4, 1.4, 3.2, (.7, .12, .15), 'star')


def cas_round_tower(b, n):
    st = (.62, .60, .57)
    b.col(n, st)
    b.box(n, 0, 0, 9, 22)
    for k, (dx, a) in enumerate(((-3.2, .16), (-1.6, .08), (2.2, -.1), (3.6, -.2))):
        b.col(n, (0, 0, 0) if a < 0 else (1, 1, 1), abs(a))
        b.box(n, dx, 0, 1.6 if k != 3 else 1.2, 22)
    b.col(n, STONED, .55)
    for k in range(1, 12):
        b.ln(n, [-4.5, k * 1.8, 4.5, k * 1.8], 1)
    b.col(n, STONED)
    b.box(n, 0, 22, 10.2, .8)
    b.box(n, 0, 22.8, 9.2, 1.2) if False else None
    b.roof_cone(n, 0, 22.8, 9.8, 7.0, (.62, .24, .22), .3)
    b.win(n, 0, 6, .4, 2.6, 'slit')
    b.win(n, 0, 11, .9, 1.5, 'arch', None, STONEL)
    b.win(n, 0, 16.5, .4, 2.4, 'slit')
    b.door(n, 0, 0, 1.4, 2.4, 'archd', WOODD, fr=STONEL)
    b.col(n, GOLD)
    b.ln(n, [0, 29.8, 0, 31.0], 2)
    b.flag(n, 0, 29.8, 3.0, (.2, .4, .75), 2.0, 1.0)
    b.col(n, (.3, .6, .3), .6)
    b.bush(n, -4.4, 0, .7)


def cas_wall_tower(b, n):
    st = (.62, .60, .57)
    b.wall(n, 0, 0, 8.4, 17, 'stone', st)
    b.col(n, STONED)
    b.box(n, 0, 17, 9.4, .8)
    b.col(n, WOODD)
    b.box(n, 0, 17.8, 9.6, 3.2)
    b.col(n, (.3, .22, .15))
    for k in range(5):
        b.box(n, -3.6 + k * 1.8, 18.2, .9, 1.9)
    b.col(n, WOODD)
    b.ln(n, [-4.9, 17.8, 0, 21.0, 4.9, 17.8], 3)
    b.roof_gable(n, 0, 21.0, 9.2, 2.0, .6, (.45, .35, .3)) if False else b.roof_hip(n, 0, 21.0, 9.2, 2.0, .6, (.45, .3, .22), 2.5)
    b.win(n, 0, 5.0, .4, 2.6, 'slit')
    b.win(n, 0, 10.5, .4, 2.6, 'slit')
    b.win(n, -2.4, 13.5, .4, 2.2, 'slit')
    b.win(n, 2.4, 13.5, .4, 2.2, 'slit')
    b.door(n, 0, 0, 1.3, 2.3, 'archd', WOODD, fr=STONEL)
    b.col(n, (.2, .2, .22))
    b.ln(n, [-2.6, 8.0, -2.6, 9.4], 2)
    b.col(n, (1, .7, .25))
    b.ov(n, -2.6, 9.7, .35, .55)
    b.flag(n, 0, 23.0, 3.2, (.7, .12, .15), 1.8, .9)


def cas_curtain_wall(b, n):
    st = (.64, .62, .59)
    b.wall(n, 0, 0, 30, 10.0, 'stone', st)
    b.col(n, STONED)
    b.box(n, 0, 10.0, 30.4, .6)
    b.battle(n, 0, 10.6, 30.4, 1.6, st, 1.8, 1.0)
    for k in range(5):
        x = -12.0 + k * 6.0
        b.col(n, STONED)
        b.poly(n, [x - 1.0, 0, x + 1.0, 0, x + .5, 7.5, x - .5, 7.5]) if False else None
        b.win(n, x + 3.0, 6.0, .4, 2.4, 'slit') if k < 4 else None
    b.col(n, st)
    for k in range(4):
        x = -9.0 + k * 6.0
        b.box(n, x, 0, 1.4, 8.4)
        b.col(n, STONED)
        b.box(n, x, 8.4, 1.6, .35)
        b.col(n, st)
    b.col(n, (.1, .08, .06))
    b.col(n, (.2, .2, .22))
    for x in (-6.0, 6.0):
        b.ln(n, [x, 6.8, x, 7.6], 2)
        b.col(n, (1, .7, .25))
        b.ov(n, x, 7.9, .35, .55)
        b.col(n, (.2, .2, .22))
    b.col(n, (.3, .6, .3), .8)
    b.bush(n, -14.0, 0, .7)
    b.bush(n, 14.0, 0, .7)
    b.banner(n, 0, 9.8, 1.2, 3.2, (.7, .12, .15))


def cas_great_hall(b, n):
    st = (.66, .63, .58)
    b.wall(n, 0, 0, 26, 9.5, 'stone', st)
    b.roof_gable(n, 0, 9.5, 26, 7.0, .8, (.34, .38, .44))
    b.col(n, WOODD)
    b.box(n, 0, 15.0, 3.2, 1.6)
    b.roof_gable(n, 0, 16.4, 3.2, 1.4, .3, (.34, .38, .44), rows=2)
    for k in range(5):
        x = -10.0 + k * 5.0
        if abs(x) < 3:
            continue
        b.win(n, x, 5.4, 1.5, 4.0, 'lancet', fr=STONEL)
    b.col(n, st)
    b.door(n, 0, 1.0, 3.4, 4.4, 'archd', WOODD, fr=STONEL)
    b.steps(n, 0, 3.6, 5, STONEL, .2)
    b.chimney(n, -9.0, 12.5, 4.0, 1.4, STONED)
    b.col(n, STONED)
    for s in (-1, 1):
        b.box(n, s * 13.0, 0, 1.2, 9.5)
    b.banner(n, -3.0, 9.0, 1.0, 3.0, (.7, .12, .15))
    b.banner(n, 3.0, 9.0, 1.0, 3.0, (.7, .12, .15))
    b.col(n, (.4, .27, .17))
    b.ln(n, [-12.0, .9, -10.0, .9], 2)
    b.flag(n, 0, 17.8, 2.5, GOLD, 1.8, .9)


def cas_chapel(b, n):
    st = (.68, .66, .62)
    b.wall(n, 0, 0, 9, 10.0, 'stone', st)
    b.roof_gable(n, 0, 10.0, 9, 7.2, .5, (.34, .38, .44))
    b.win(n, 0, 12.6, 1.8, 1.8, 'round', fr=STONEL)
    b.col(n, (.5, .35, .55) if not b.night else (.95, .75, .4))
    b.ov(n, 0, 12.6, 1.35, 1.35)
    b.door(n, 0, 0, 2.2, 3.8, 'archd', WOOD, fr=STONEL)
    for s in (-1, 1):
        b.win(n, s * 3.1, 6.0, .9, 3.0, 'lancet', fr=STONEL)
        b.col(n, st)
        b.poly(n, [s * 4.5, 0, s * 5.6, 0, s * 5.1, 7.5, s * 4.5, 8.0])
    b.col(n, st)
    b.box(n, 0, 17.0, 1.8, 2.2)
    b.col(n, (.13, .1, .1))
    b.poly(n, arc(0, 18.2, .5, .7, 0, 180, 8) + [-.5, 17.5, .5, 17.5])
    b.col(n, GOLD)
    b.ov(n, 0, 18.2, .55, .6)
    b.spire(n, 0, 19.2, 2.0, 4.0, (.34, .38, .44))
    b.steps(n, 0, 2.4, 2)


def cas_barracks(b, n):
    st = (.64, .62, .58)
    b.house(n, w=22, floors=2, fh=3.6, mats=['stone', 'timber'], wcs=[st, PLASTER], roof='gable', rc=TILE2, rise=3.2, over=.6, nwin=6, win='slit' if False else 'plain',
            shut=(.3, .25, .2), door='arch', dpos=0, dwid=1.8, dhgt=2.8, chim=(-7.5, 7.0), winw=.8, winh=1.2, wfr=(.4, .27, .17), steps=1)
    b.banner(n, -5.0, 6.8, .9, 2.4, (.7, .12, .15))
    b.banner(n, 5.0, 6.8, .9, 2.4, (.7, .12, .15))
    b.col(n, WOODD)
    b.box(n, 9.6, 0, 2.6, .35)
    for k in range(5):
        b.ln(n, [8.6 + k * .5, .35, 8.4 + k * .5 + .3, 3.4], 2)
    b.col(n, (.7, .7, .74))
    for k in range(5):
        b.tri(n, 8.3 + k * .5 + .1, 3.4, 8.5 + k * .5 + .1, 3.4, 8.4 + k * .5 + .3, 4.0)


def cas_stables(b, n):
    b.wall(n, 0, 0, 19, 3.2, 'stone', (.62, .6, .56))
    b.wall(n, 0, 3.2, 19, 2.6, 'timber', PLASTER)
    b.roof_gable(n, 0, 5.8, 19, 3.0, .6, THATCH if False else TILE2)
    for k in range(4):
        x = -6.6 + k * 4.4
        b.col(n, WOODD)
        b.box(n, x, 0, 2.6, 2.8)
        b.col(n, (.25, .17, .1))
        b.box(n, x, .1, 2.2, 1.3)
        b.col(n, [(.5, .32, .2), (.2, .15, .12), (.85, .8, .72), (.55, .38, .25)][k])
        b.ov(n, x, 1.7, .9, 1.2)
        b.ov(n, x, 1.05, 1.0, .9)
        b.ov(n, x, 2.0, .7, .5)
        b.col(n, DARK)
        b.ov(n, x - .22, 1.75, .12, .12)
        b.ov(n, x + .22, 1.75, .12, .12)
    for k in range(3):
        b.win(n, -4.4 + k * 4.4, 4.5, 1.0, 1.0, 'plain', None, (.4, .27, .17), sill=False)
    b.col(n, (.85, .72, .3))
    for i in range(3):
        b.ov(n, 8.8 + i * 0, .45 + i * .75, 1.4, .8)
    b.col(n, WOODD)
    b.box(n, 0, 7.0, 1.3, 1.0)
    b.barrel(n, -9.2, 0, .8, .95) if False else b.barrel(n, -10.4, 0, .8, .95)


def cas_infirmary(b, n):
    b.house(n, w=15, floors=2, fh=3.2, mats=['stone', 'plaster'], wcs=[(.66, .63, .58), WHITEW], roof='gable', rc=TILE2, rise=3.6, over=.6, nwin=4,
            shut=(.3, .45, .35), door='archd', dpos=0, dwid=1.6, dhgt=2.6, chim=(-5.0, 5.0), winw=.9, winh=1.4, steps=1, wfr=(.4, .27, .17))
    b.cross(n, 0, 6.1, 1.6)
    b.banner(n, -5.8, 6.2, 1.2, 3.2, WHITEW, 'cross')
    b.banner(n, 5.8, 6.2, 1.2, 3.2, WHITEW, 'cross')
    b.col(n, (.4, .27, .17))
    for x0, x1 in ((-8.9, -5.2), (5.2, 8.9)):
        b.box(n, (x0 + x1) / 2, .0, x1 - x0, .3)
    b.col(n, (.45, .62, .35))
    for i in range(7):
        b.box(n, -8.8 + i * .55, .3, .4, .35 + (i % 2) * .2)
        b.box(n, 5.2 + i * .55, .3, .4, .35 + ((i + 1) % 2) * .2)
    b.col(n, (.7, .4, .5))
    for x in (-8.0, -7.0, 6.5):
        b.ov(n, x, .9, .3, .3)


def cas_school(b, n):
    st = (.66, .63, .58)
    b.wall(n, -1.5, 0, 12, 10.0, 'stone', st)
    b.roof_gable(n, -1.5, 10.0, 12, 3.4, .5, (.34, .38, .44))
    for s in (-1, 1):
        for f in range(2):
            b.win(n, -1.5 + s * 3.5, 3.0 + f * 3.6, 1.2, 2.2, 'lancet' if f else 'arch', fr=STONEL)
    b.win(n, -1.5, 8.6, 1.6, 1.6, 'round', fr=STONEL)
    b.door(n, -1.5, 0, 2.2, 3.4, 'archd', WOODD, fr=STONEL)
    b.steps(n, -1.5, 2.6, 2)
    b.wall(n, 6.2, 0, 4.4, 16.0, 'stone', _mul(st, .94))
    b.col(n, STONED)
    b.box(n, 6.2, 16.0, 5.0, .6)
    b.roof_cone(n, 6.2, 16.6, 5.0, 3.0, (.34, .38, .44), .3)
    b.win(n, 6.2, 5.0, .4, 2.4, 'slit')
    b.win(n, 6.2, 9.0, .9, 1.4, 'arch', None, STONEL)
    b.col(n, (.13, .1, .1))
    b.box(n, 6.2, 12.2, 1.4, 2.4)
    b.poly(n, arc(6.2, 14.6, .7, .8, 0, 180, 8))
    b.col(n, GOLD)
    b.ov(n, 6.2, 13.2, .7, .8)
    b.banner(n, -1.5, 13.2, 1.8, 3.2, (.2, .3, .6), 'book')
    b.flag(n, 6.2, 19.6, 2.0, (.2, .4, .75), 1.5, .8)
    b.col(n, (.4, .27, .17))
    b.box(n, -7.6, 0, 1.6, .5)
    b.col(n, (.95, .93, .86))
    b.box(n, -7.6, .5, 1.2, .1)


def cas_market(b, n):
    st = (.64, .62, .59)
    b.wall(n, 0, 0, 30, 5.0, 'stone', st)
    b.col(n, STONED)
    b.box(n, 0, 5.0, 30.4, .5)
    b.battle(n, 0, 5.5, 30.4, 1.0, st, 1.5, 1.0)
    b.col(n, (.18, .14, .1))
    b.box(n, 0, 0, 30, 3.6)
    for k in range(6):
        x = -12.5 + k * 5.0
        c1 = [RED, (.2, .45, .75), (.2, .6, .3), (.9, .55, .15), (.5, .25, .6), RED][k]
        g = [(.9, .3, .25), (.95, .75, .2), (.55, .75, .3), (.9, .45, .15), (.8, .6, .3), (.9, .8, .3)][k]
        b.stall(n, x, 0, 4.1, c1, WHITEW, g, 3.4)
        b.banner(n, x + 2.5, 8.2, .6, 1.8, c1) if k % 2 == 0 else None
    b.col(n, (.55, .4, .3))
    for x in (-8.5, 1.8, 11.0):
        b.ln(n, [x, 3.3, x, 2.5], 2)
        b.ov(n, x, 2.2, .5, .8)
    b.barrel(n, -14.9, 0, .8, 1.0)
    b.barrel(n, 14.9, 0, .8, 1.0)
    b.flag(n, -14.5, 6.5, 3.0, (.7, .12, .15), 1.8, .9)
    b.flag(n, 14.5, 6.5, 3.0, (.2, .4, .75), 1.8, .9)


# ================================================================================================ the catalogue
SPECS = []
_Z = {'vil': 'village', 'twn': 'town', 'cty': 'city', 'cas': 'castle'}


def B(z, label, W, H, fn, civic='house', **p):
    k = len([s for s in SPECS if s['zone'] == z]) + 1
    SPECS.append(dict(key='%s%02d' % (z, k), zone=z, zname=_Z[z], label=label, W=W, H=H, fn=fn, p=p, civic=civic))


B('vil', 'Thatched cottage', 11, 8.2, vil_cottage)
B('vil', 'Farmhouse', 14, 10.5, vil_farmhouse)
B('vil', 'Barn', 14, 9.2, vil_barn, 'farm')
B('vil', 'Windmill', 16, 17.2, vil_windmill, 'mill')
B('vil', 'Village well', 6, 3.6, vil_well, 'well')
B('vil', 'Village inn', 15, 10.8, vil_inn, 'inn')
B('vil', 'Chapel', 11, 14.4, vil_chapel, 'church')
B('vil', 'Smithy', 14, 6.5, vil_smithy, 'workshop')
B('vil', 'Village SCHOOL', 20, 9.8, vil_school, 'school')
B('vil', 'Village MARKET', 17, 6.6, vil_market, 'market')
B('vil', 'Village HOSPITAL (clinic)', 14, 7.6, vil_clinic, 'hospital')
B('vil', 'Stone cottage', 12, 7.4, vil_stone_cottage)
B('twn', 'Terraced townhouse', 8, 16.0, twn_terrace)
B('twn', 'Colourful townhouse row', 16, 13.6, twn_row)
B('twn', 'Half-timbered merchant house', 10, 14.6, twn_merchant)
B('twn', 'Bakery', 10, 10.8, twn_bakery, 'shop')
B('twn', 'Georgian manor house', 20, 13.5, twn_manor)
B('twn', 'Town inn', 16, 13.6, twn_inn, 'inn')
B('twn', 'Parish church', 16, 28.5, twn_church, 'church')
B('twn', 'Town hall', 21, 24.0, twn_hall, 'civic')
B('twn', 'Town SCHOOL', 22, 14.0, twn_school, 'school')
B('twn', 'Town MARKET HALL', 28, 14.5, twn_market, 'market')
B('twn', 'Town HOSPITAL', 40, 16.0, twn_hospital, 'hospital')
B('twn', 'Town gate', 14, 15.0, twn_gate, 'gate')
B('twn', 'Granary / warehouse', 16, 14.0, twn_granary, 'warehouse')
B('cty', 'Apartment block', 24, 32.0, cty_apartments)
B('cty', 'Brownstone row', 17, 15.4, cty_brownstones)
B('cty', 'Glass skyscraper', 26, 157.0, cty_skyscraper, 'office')
B('cty', 'Office building', 32, 56.0, cty_office, 'office')
B('cty', 'Art-deco tower', 27, 113.0, cty_deco, 'office')
B('cty', 'Modern villa', 24, 8.0, cty_villa)
B('cty', 'Shops and flats', 20, 23.0, cty_shops, 'shop')
B('cty', 'Railway station', 52, 29.0, cty_station, 'station')
B('cty', 'City SCHOOL', 40, 18.0, cty_school, 'school')
B('cty', 'City MARKET HALL', 42, 21.0, cty_market, 'market')
B('cty', 'City HOSPITAL', 50, 52.0, cty_hospital, 'hospital')
B('cty', 'City hall', 38, 39.0, cty_cityhall, 'civic')
B('cty', 'Hotel', 27, 53.0, cty_hotel, 'hotel')
B('cas', 'Keep', 22, 39.0, cas_keep)
B('cas', 'Gatehouse', 28, 31.0, cas_gatehouse, 'gate')
B('cas', 'Round tower', 11, 32.0, cas_round_tower, 'tower')
B('cas', 'Wall tower', 10, 26.5, cas_wall_tower, 'tower')
B('cas', 'Curtain wall', 31, 14.0, cas_curtain_wall, 'wall')
B('cas', 'Great hall', 27, 19.0, cas_great_hall, 'hall')
B('cas', 'Castle chapel', 12, 24.0, cas_chapel, 'church')
B('cas', 'Barracks', 24, 11.5, cas_barracks)
B('cas', 'Stables', 22, 9.0, cas_stables, 'stables')
B('cas', 'Castle INFIRMARY (hospital)', 20, 13.0, cas_infirmary, 'hospital')
B('cas', 'Castle SCHOOL (scriptorium)', 20, 21.0, cas_school, 'school')
B('cas', 'Castle MARKET (bailey)', 32, 10.0, cas_market, 'market')
assert len(SPECS) == 50, len(SPECS)


def build(key, night=False):
    sp = next(s for s in SPECS if s['key'] == key)
    return Building(sp['key'], sp, night)


for _s in SPECS:
    C.FACTORY[_s['key']] = (lambda s=_s: Building(s['key'], s))
