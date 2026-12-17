"""Street furniture and outdoor props - group 6: 50 ITEMS for a village, a town, a city and a castle, drawn front-on at the same scale as the buildings.

    VILLAGE  svl01..svl12   oak, apple tree, fence, drystone wall + gate, haystack, scarecrow, signpost, MARKET stall, SCHOOL swings,
                            HOSPITAL herb garden, pump and trough, woodpile
    TOWN     stn01..stn13   gas lamp, iron bench, bin, drinking fountain, pillar box, street clock, MARKET parasol stall, tram shelter,
                            SCHOOL railings and crossing sign, HOSPITAL cross lamp and sign, square fountain, bandstand, tree with guard
    CITY     scy01..scy13   street light, traffic light, bus shelter, EV charger, newsstand, hydrant + bollards, bike rack, bench + bin,
                            SCHOOL zone sign, MARKET pop-up tent, HOSPITAL entrance sign + ambulance bay, metro entrance, planter tree
    CASTLE   scs01..scs12   brazier, torch post, banner pole, cistern, archery butts, training dummy, hitching post, pillory, knight statue
                            fountain, MARKET stall, INFIRMARY herb garden, SCHOOL lectern cloister

Scale 19 px/m (= buildings.PXM).  Actor.r = half the height, ground at -r.  Night: streetfurniture.build('stn01', night=True) lights lamps, braziers, torches,
signs.  Animated: flames, flags/banners, swaying trees, swinging swings and dummy, fountain water, pump handle, a traffic light that cycles, clocks.
"""
import math
import random

import cinema as C
from cinema import Actor, DARK, WHITE
import buildings
from buildings import Building, PXM, _mix, _mul, arc
from buildings import (PLASTER, CREAM, WHITEW, BRICK, STONE, STONED, STONEL, TIMBER, WOOD, WOODD, THATCH, SLATE, TILE, GLASS, RED, GREEN, GOLD,
                       CONC, CONCD)

IRONC = (.20, .21, .24)
WATER = (.55, .78, .90)
LEAF = (.34, .56, .30)


import vehicles as _veh


class Furniture(Building):
    shape = _veh.Vehicle.shape
    limb = _veh.Vehicle.limb

    layer = 'bg'

    def __init__(self, name, spec, night=False):
        self.sp, self.night = spec, night
        self.P, self.W, self.H = PXM, float(spec['W']), float(spec['H'])
        self.mid = self.H / 2.0
        self.rng = random.Random(name)
        self.flags, self.puffs, self.rots = [], [], []
        self.sways, self.flames, self.drops, self.cyc, self.swings = [], [], [], [], []
        Actor.__init__(self, name, self.H * PXM / 2.0, z=1)

    def build(self, n):
        self.frame(n)
        n.col((0, 0, 0), .16)
        self.ov(n, 0, .02, self.W * .9, .24)
        self.sp['fn'](self, n, **self.sp['p'])
        n.pop()

    def animate(self, t):
        Building.animate(self, t)
        for R, amp, spd, ph in self.sways + self.swings:
            R.angle = amp * math.sin(t * spd + ph)
        for S, ph in self.flames:
            S.xyz = (1 + .14 * math.sin(t * 11 + ph), 1 + .2 * math.sin(t * 7.3 + ph * 2), 1)
        for T, x0, y0, vx, vy, ph in self.drops:
            tf = 2.0 * vy / 9.8
            u = (t * .7 + ph) % 1.0
            T.xy = (x0 * self.P + vx * tf * u * self.P, y0 * self.P + (vy * tf * u - 4.9 * tf * tf * u * u) * self.P)
        for S, a, b in self.cyc:
            tt = t % 9.0
            S.xyz = (1, 1 if a <= tt < b else 0, 1)

    # ------------------------------------------------------------------ pieces
    def glow(self, n, x, y, r=2.0, c=(1.0, .82, .42)):
        if not self.night:
            return
        for k, a in ((1.0, .035), (.78, .04), (.58, .05), (.38, .06), (.2, .09)):
            n.col(c, a)
            self.ov(n, x, y, r * 2 * k, r * 2 * k)

    def flame(self, n, x, y, s=1.0, glow=True):
        P = self.P
        n.push()
        n.tr(x * P, (y - self.mid) * P)
        S = n.scl(1, 1)
        n.col((1.0, .52, .10))
        n.tri(-.17 * s * P, 0, .17 * s * P, 0, 0, .58 * s * P)
        n.col((1.0, .86, .32))
        n.tri(-.09 * s * P, 0, .09 * s * P, 0, 0, .34 * s * P)
        n.pop()
        self.flames.append((S, self.rng.random() * 6.28))
        if glow:
            self.glow(n, x, y + .3 * s, 2.4 * s)

    def local(self, n, x, y):
        """Open a node at (x, y) metres and return (rotate node, saved mid); draw inside it in local metres, then call endlocal."""
        n.push()
        n.tr(x * self.P, (y - self.mid) * self.P)
        R = n.rot(0)
        m0 = self.mid
        self.mid = 0
        return R, m0

    def endlocal(self, n, m0):
        self.mid = m0
        n.pop()

    def water_drops(self, n, x, y, count=6, spread=1.0, vy=3.2):
        P = self.P
        for i in range(count):
            vx = spread * ((i % 3) - 1) * .5 + (.1 if i % 2 else -.1)
            n.push()
            T = n.tr(x * P, (y - self.mid) * P)
            n.col(WATER, .9)
            n.ell(0, 0, .14 * P, .16 * P)
            n.pop()
            self.drops.append((T, x, y - self.mid, vx, vy, i / float(count)))

    def pole(self, n, x, y0, h, w=.12, c=IRONC):
        self.col(n, c)
        self.box(n, x, y0, w, h)

    def foliage(self, n, x, y, r, c=LEAF, amp=1.0, clusters=None, trunk_top=None):
        """A swaying crown made of leaf clusters (local node at the trunk top)."""
        R, m0 = self.local(n, x, trunk_top if trunk_top is not None else y - r * .6)
        clusters = clusters or [(0, r * .6, r * 2.0, r * 1.5), (-r * .6, r * .3, r * 1.3, r * 1.0), (r * .6, r * .35, r * 1.3, r * 1.0),
                                (0, r * 1.15, r * 1.2, r * .9)]
        for k, (dx, dy, w, h) in enumerate(clusters):
            self.col(n, _mul(c, .82 + .08 * (k % 3)))
            self.ov(n, dx, dy, w, h)
        self.col(n, _mix(c, (1, 1, .6), .35), .4)
        for k, (dx, dy, w, h) in enumerate(clusters):
            self.ov(n, dx - w * .15, dy + h * .18, w * .5, h * .4)
        self.endlocal(n, m0)
        self.sways.append((R, amp, 1.1, self.rng.random() * 6))

    def trunk(self, n, x, h, w0=.8, w1=.45, c=(.38, .27, .18)):
        self.col(n, c)
        self.poly(n, [x - w0 / 2.0 - .25, 0, x - w0 / 2.0, .4, x - w1 / 2.0, h, x + w1 / 2.0, h, x + w0 / 2.0, .4, x + w0 / 2.0 + .25, 0])
        self.col(n, _mul(c, .7), .6)
        for k in range(4):
            self.ln(n, [x - w0 * .25 + k * w0 * .17, .2, x - w1 * .25 + k * w1 * .17, h - .2], 1)

    def slats_bench(self, n, x, w=2.2, h=.5, c=WOOD, back=True, legs=IRONC):
        self.col(n, legs)
        for s in (-1, 1):
            self.box(n, x + s * (w / 2 - .12), 0, .08, h)
            if back:
                self.box(n, x + s * (w / 2 - .12), h, .08, .55)
        self.col(n, c)
        self.box(n, x, h - .02, w, .07)
        self.box(n, x, h + .08, w, .07)
        if back:
            self.box(n, x, h + .35, w, .08)
            self.box(n, x, h + .52, w, .08)

    def hanging_sign(self, n, x, y, w, h, c, icon=None):
        self.col(n, WOODD)
        self.box(n, x, y - h, w, h)
        self.col(n, c)
        self.box(n, x, y - h + .06, w - .12, h - .12)
        if icon:
            self.sign_icon(n, x, y - h / 2.0, icon)

    def brazier_fire(self, n, x, y, s=1.0):
        for dx in (-.2, 0, .2):
            self.flame(n, x + dx * s, y, 1.2 * s, glow=(dx == 0))


# ================================================================================================ VILLAGE
def f_oak(b, n):
    b.trunk(n, 0, 3.6, 1.0, .6)
    b.col(n, (.38, .27, .18))
    b.ln(n, [0, 3.0, -1.6, 4.6], 6)
    b.ln(n, [0, 3.2, 1.7, 4.8], 6)
    b.foliage(n, 0, 6.3, 3.5, LEAF, 1.2, [(0, 2.8, 7.2, 4.8), (-2.4, 1.6, 4.2, 3.4), (2.5, 1.7, 4.4, 3.4), (0, 4.0, 4.2, 3.0), (-1.4, 3.6, 3.4, 2.6),
                                         (1.5, 3.7, 3.6, 2.6)], 3.6)


def f_apple(b, n):
    b.trunk(n, 0, 2.0, .6, .38)
    b.col(n, (.38, .27, .18))
    b.ln(n, [0, 1.7, -.9, 2.5], 4)
    b.ln(n, [0, 1.8, .9, 2.6], 4)
    b.foliage(n, 0, 3.6, 2.2, (.42, .62, .3), 1.5, [(0, 1.4, 4.4, 3.0), (-1.4, .9, 2.8, 2.0), (1.4, .95, 2.9, 2.0), (0, 2.2, 2.6, 1.8)], 2.0)
    P = b.P
    rr = random.Random(3)
    for k in range(10):
        b.col(n, (.85, .15, .12))
        b.ov(n, rr.uniform(-1.8, 1.8), rr.uniform(2.2, 4.3), .26, .26)
    for x in (-1.6, 1.2, 2.0):
        b.col(n, (.85, .15, .12))
        b.ov(n, x, .12, .26, .26)
    b.col(n, (.7, .55, .3))
    b.poly(n, [-2.6, 0, -1.9, 0, -2.0, .5, -2.5, .5])
    b.ln(n, [-2.6, .5, -2.4, .8], 2)
    b.col(n, WOODD)
    b.ln(n, [2.2, 0, 2.6, 3.2], 3)
    b.ln(n, [2.7, 0, 2.7, 3.3], 3) if False else None
    b.ln(n, [3.0, 0, 2.7, 3.2], 3)
    for k in range(6):
        b.ln(n, [2.3 + k * .06, .5 + k * .5, 2.9 - k * .05, .5 + k * .5], 2)


def f_fence(b, n):
    for k in range(5):
        b.col(n, WOODD)
        b.box(n, -2.7 + k * 1.35, 0, .16, 1.25)
        b.tri(n, -2.78 + k * 1.35, 1.25, -2.62 + k * 1.35, 1.25, -2.7 + k * 1.35, 1.38)
    b.col(n, WOOD)
    b.box(n, 0, .85, 5.6, .13)
    b.box(n, 0, .4, 5.6, .13)
    b.col(n, _mul(WOOD, .7), .6)
    b.ln(n, [-2.7, .98, 2.7, .98], 1)
    b.col(n, (.4, .6, .3))
    for x in (-2.0, -.6, .9, 2.3):
        b.ln(n, [x, 0, x - .1, .3], 2)
        b.ln(n, [x, 0, x + .1, .3], 2)
    b.col(n, (.95, .8, .2))
    b.ov(n, -1.4, .2, .16, .16)
    b.col(n, (.9, .4, .5))
    b.ov(n, 1.6, .22, .16, .16)


def f_wall_gate(b, n):
    b.wall(n, -2.6, 0, 2.4, 1.3, 'stone', (.62, .6, .56))
    b.wall(n, 2.6, 0, 2.4, 1.3, 'stone', (.62, .6, .56))
    for s in (-1, 1):
        b.col(n, (.7, .68, .64))
        for k in range(5):
            b.ov(n, s * (1.6 + k * .5 + (.3 if s < 0 else 0)) * 1 if False else s * (1.5 + k * .5), 1.35, .62, .36)
    b.col(n, STONE)
    for x in (-1.45, 1.45):
        b.box(n, x, 0, .5, 1.7)
        b.ov(n, x, 1.7, .6, .3)
    b.col(n, WOOD)
    b.box(n, 0, .15, 2.5, .1)
    for y in (.3, .6, .9, 1.2):
        b.box(n, 0, y, 2.5, .09)
    b.box(n, -.9, .15, .12, 1.3)
    b.box(n, .9, .15, .12, 1.3)
    b.ln(n, [-1.2, .2, 1.2, 1.3], 3)
    b.bush(n, -4.0, 0, .7)


def f_haystack(b, n):
    b.col(n, (.86, .74, .32))
    b.poly(n, [-1.8, 0, 1.8, 0, 1.4, 1.9, .6, 3.2, 0, 3.7, -.6, 3.2, -1.4, 1.9])
    b.ov(n, 0, .0, 3.6, .5)
    b.col(n, (.7, .58, .22), .8)
    rr = random.Random(5)
    for _ in range(22):
        x = rr.uniform(-1.5, 1.5)
        b.ln(n, [x, rr.uniform(.2, 1.5), x + rr.uniform(-.3, .3), rr.uniform(1.5, 3.2)], 1)
    b.col(n, (1, 1, .8), .22)
    b.poly(n, [-1.8, 0, -1.4, 1.9, -.6, 3.2, -.2, 3.5, -.9, 1.5, -1.2, 0])
    b.col(n, WOODD)
    b.ln(n, [2.0, 0, 2.2, 2.6], 3)
    b.col(n, GREY if False else (.6, .6, .64))
    for x in (2.05, 2.2, 2.35):
        b.ln(n, [x, 2.6, x, 3.0], 1)
    b.col(n, WOODD)
    b.ln(n, [2.05, 2.6, 2.35, 2.6], 2)


def f_scarecrow(b, n):
    b.col(n, WOODD)
    b.box(n, 0, 0, .14, 2.4)
    R, m0 = b.local(n, 0, 1.9)
    b.col(n, WOODD)
    b.ln(n, [-1.0, 0, 1.0, 0], 4)
    b.col(n, (.5, .38, .6))
    b.poly(n, [-.55, .35, .55, .35, .45, -.6, -.45, -.6])
    b.col(n, (.45, .3, .5))
    b.poly(n, [-1.0, .2, -.5, .3, -.5, -.1, -1.0, -.12])
    b.poly(n, [1.0, .2, .5, .3, .5, -.1, 1.0, -.12])
    b.col(n, (.86, .74, .32))
    for dx in (-1.1, 1.1):
        for k in range(3):
            b.ln(n, [dx, -.02, dx + (.12 if dx > 0 else -.12), .12 - k * .08], 1)
    b.col(n, (.9, .8, .55))
    b.ov(n, 0, .62, .46, .46)
    b.col(n, DARK)
    b.ov(n, -.08, .66, .06, .06)
    b.ov(n, .1, .66, .06, .06)
    b.ln(n, [-.1, .52, .1, .52], 1)
    b.col(n, (.86, .74, .4))
    b.ov(n, 0, .84, .9, .14)
    b.ov(n, 0, .95, .4, .26)
    b.endlocal(n, m0)
    b.sways.append((R, 3.0, 1.4, 0))
    b.col(n, (.1, .1, .12))
    b.ov(n, .9, 2.3, .4, .26)
    b.tri(n, 1.1, 2.3, 1.3, 2.4, 1.1, 2.4)
    b.ov(n, 1.12, 2.45, .2, .2)
    b.col(n, (.9, .6, .2))
    b.tri(n, 1.28, 2.45, 1.4, 2.43, 1.28, 2.4)


def f_signpost(b, n):
    b.col(n, WOODD)
    b.box(n, 0, 0, .2, 3.3)
    for i, (y, d, ic) in enumerate(((2.5, 1, 'bread'), (1.8, -1, 'book'), (1.1, 1, 'cross'))):
        b.col(n, WOOD)
        b.poly(n, [0 - d * .1, y, d * 1.75, y, d * 2.05, y + .22, d * 1.75, y + .44, -d * .1, y + .44])
        b.col(n, _mul(WOOD, .65), .7)
        b.ln(n, [d * .1, y + .22, d * 1.4, y + .22], 1)
        b.sign_icon(n, d * 1.05, y + .24, ic)
    b.col(n, (.3, .3, .32))
    b.ov(n, 0, 3.4, .35, .2)
    b.bush(n, .9, 0, .5)


def f_market_stall(b, n):
    b.col(n, WOODD)
    for s in (-1, 1):
        b.box(n, s * 1.9, 0, .12, 2.7)
    b.col(n, WOOD)
    b.box(n, 0, .8, 3.8, .12)
    b.box(n, 0, 0, 3.6, .82)
    b.col(n, _mul(WOOD, .7), .6)
    for k in range(5):
        b.ln(n, [-1.6 + k * .8, 0, -1.6 + k * .8, .8], 1)
    for i, c in enumerate(((.85, .25, .2), (.95, .7, .2), (.45, .7, .3), (.9, .45, .15))):
        b.crate(n, -1.35 + i * .9, .92, .75, .3, c)
    b.awning(n, 0, 2.15, 4.2, .85, (.8, .25, .2), WHITEW, 9)
    b.col(n, (.2, .3, .25))
    b.box(n, -1.2, .12, .9, .6) if False else None
    b.hanging_sign(n, 1.4, 2.1, .9, .6, (.95, .93, .86), 'bread')
    b.scale_pos = None
    b.col(n, (.7, .55, .2))
    b.box(n, 1.1, .92, .05, .35)
    b.ln(n, [.8, 1.3, 1.4, 1.3], 2)
    b.ov(n, .82, 1.15, .28, .08)
    b.ov(n, 1.38, 1.15, .28, .08)
    b.barrel(n, 2.6, 0, .75, .95) if False else None


def f_swings(b, n):
    b.col(n, WOODD)
    b.ln(n, [-2.2, 0, -.2, 3.0], 6)
    b.ln(n, [-2.2, 0, -.9, 3.0], 6) if False else None
    b.ln(n, [2.2, 0, .2, 3.0], 6)
    b.box(n, 0, 3.0, 4.2, .16)
    for x, ph in ((-1.0, 0.0), (1.0, 1.3)):
        R, m0 = b.local(n, x, 3.0)
        b.col(n, (.35, .35, .38))
        b.ln(n, [-.28, 0, -.28, -2.0], 1)
        b.ln(n, [.28, 0, .28, -2.0], 1)
        b.col(n, (.8, .25, .2) if x < 0 else (.2, .45, .75))
        b.box(n, 0, -2.1, .7, .1)
        b.endlocal(n, m0)
        b.swings.append((R, 22, 2.2, ph))
    b.col(n, (.95, .93, .85))
    for k in range(3):
        b.box(n, 3.2, k * .0, .5, .02) if False else None
    for k, y in enumerate((0.0, .5, 1.0)):
        b.box(n, 3.4, y, .5, .02)
    b.col(n, (.2, .45, .75))
    b.poly(n, [-3.4, 0, -2.6, 0, -2.6, 1.2, -3.4, 1.2]) if False else None
    b.ln(n, [-3.2, 0, -3.2, 2.2], 2)
    b.flag(n, -3.2, 2.1, .5, (.2, .45, .75), 1.1, .6)
    b.col(n, (.95, .75, .2))
    b.ov(n, 3.0, .15, .3, .3) if False else None
    b.col(n, (.5, .4, .3), .5)
    b.ov(n, 0, .04, 4.2, .2)


def f_herb_garden(b, n):
    for x in (-1.6, 1.0):
        b.col(n, WOODD)
        b.box(n, x, 0, 2.2, .45)
        b.col(n, (.35, .26, .18))
        b.box(n, x, .35, 2.0, .15)
        rr = random.Random(int(x * 10))
        for k in range(10):
            b.col(n, [(.4, .62, .3), (.5, .7, .4), (.3, .55, .35), (.7, .55, .7)][k % 4])
            b.ov(n, x - .9 + k * .2, .62 + rr.uniform(0, .12), .24, .3)
    b.col(n, WOODD)
    b.box(n, 2.4, 0, .16, 3.0)
    b.col(n, WOOD)
    b.box(n, 2.4, 1.9, 1.2, 1.1)
    b.cross(n, 2.4, 2.45, .8)
    b.slats_bench(n, -.3, 1.6, .45, WOODL if False else WOOD, False)
    b.col(n, (.3, .45, .3))
    b.poly(n, [-2.9, 0, -2.5, 0, -2.45, .35, -2.95, .35])
    b.ln(n, [-2.95, .3, -3.3, .45], 2)
    b.col(n, (.8, .9, .95))
    b.ov(n, -2.0, 1.2, .3, .3) if False else None


def f_pump(b, n):
    b.col(n, WOODD)
    b.box(n, -.9, 0, 2.4, .7)
    b.col(n, (.5, .35, .22))
    b.box(n, -.9, 0, 2.4, .08)
    b.col(n, WATER)
    b.box(n, -.9, .55, 2.1, .1)
    b.col(n, WOODD)
    for x in (-2.1, .3):
        b.box(n, x, 0, .14, .8)
    b.col(n, (.2, .3, .24))
    b.box(n, 1.7, 0, .5, .5)
    b.box(n, 1.7, .5, .26, 1.1)
    b.ov(n, 1.7, 1.55, .4, .4)
    b.ln(n, [1.55, .3, 1.0, .1], 4)
    R, m0 = b.local(n, 1.72, 1.45)
    b.col(n, (.15, .2, .17))
    b.ln(n, [-.9, .6, .1, 0], 4)
    b.ov(n, -.95, .62, .18, .18)
    b.endlocal(n, m0)
    b.swings.append((R, 16, 1.6, 0))
    b.col(n, (.6, .6, .64))
    b.poly(n, [2.5, 0, 3.0, 0, 3.05, .5, 2.45, .5])
    b.col(n, WOODD)
    b.ln(n, [2.45, .5, 2.75, .8, 3.05, .5], 1)


def f_woodpile(b, n):
    for r in range(4):
        for c in range(5 - r):
            x = -1.7 + c * .6 + r * .3
            b.col(n, (.5, .35, .22))
            b.ov(n, x, .24 + r * .5, .56, .56)
            b.col(n, (.72, .56, .36))
            b.ov(n, x, .24 + r * .5, .44, .44)
            b.col(n, (.5, .35, .22), .7)
            b.ov(n, x, .24 + r * .5, .2, .2)
    b.col(n, (.55, .4, .26))
    b.box(n, 1.2, 0, .9, .6)
    b.col(n, (.78, .62, .42))
    b.ov(n, 1.2, .6, .9, .3)
    b.col(n, WOODD)
    b.ln(n, [1.35, .72, 1.9, 1.35], 4)
    b.col(n, (.6, .6, .65))
    b.poly(n, [1.7, 1.2, 2.1, 1.4, 1.95, 1.0]) if False else b.poly(n, [1.62, 1.28, 2.0, 1.55, 2.08, 1.2, 1.9, 1.05])
    b.col(n, (.6, .45, .3))
    for x in (2.0, 2.3, 2.5):
        b.ln(n, [x, 0, x + .25, .12], 2)
        b.ln(n, [x + .1, 0, x - .2, .14], 2)


# ================================================================================================ TOWN
def f_gaslamp(b, n):
    b.col(n, IRONC)
    b.box(n, 0, 0, .55, .25)
    b.box(n, 0, .25, .3, .35)
    b.box(n, 0, .6, .14, 3.2)
    b.ov(n, 0, 1.4, .26, .26)
    b.ln(n, [-.5, 2.5, 0, 2.3, .5, 2.5], 2)
    b.col(n, (.7, .7, .74))
    b.box(n, 0, 3.8, .6, .12)
    n.col((1.0, .86, .5) if b.night else (.85, .92, .85), .9)
    b.poly(n, [-.28, 3.92, .28, 3.92, .36, 4.5, -.36, 4.5])
    b.col(n, IRONC)
    b.ln(n, [-.28, 3.92, -.36, 4.5], 2)
    b.ln(n, [.28, 3.92, .36, 4.5], 2)
    b.ln(n, [0, 3.92, 0, 4.5], 1)
    b.poly(n, [-.44, 4.5, .44, 4.5, .1, 4.85, -.1, 4.85])
    b.ov(n, 0, 4.9, .16, .16)
    b.flame(n, 0, 4.0, .55)
    b.col(n, IRONC)
    b.box(n, .38, 3.0, .6, .06)
    b.ln(n, [.0, 3.0, .6, 3.0], 3)


def f_ironbench(b, n):
    b.slats_bench(n, 0, 2.4, .5, (.5, .34, .2), True)
    b.col(n, IRONC)
    for s in (-1, 1):
        b.ln(n, [s * 1.0, .55, s * 1.05, .1], 3)
        b.ov(n, s * 1.05, 1.05, .22, .22)
    b.col(n, (.5, .5, .55), .5)
    b.ov(n, 0, .02, 2.8, .2)


def f_bin(b, n):
    b.col(n, (.2, .3, .24))
    b.shape(n, [-.38, 0, .38, 0, .32, .95, -.32, .95])
    b.col(n, (.14, .22, .17))
    b.box(n, 0, .95, .72, .1)
    b.ov(n, 0, 1.08, .6, .16)
    b.col(n, (.1, .1, .12))
    b.ov(n, 0, 1.0, .46, .1)
    b.col(n, (.85, .75, .3))
    for y in (.2, .7):
        b.box(n, 0, y, .74, .05)
    b.col(n, GOLD)
    b.ov(n, 0, .55, .2, .2)
    b.col(n, (.9, .9, .85))
    b.tri(n, 1.0, 0, 1.2, 0, 1.1, .3)
    b.col(n, (.6, .5, .3))
    b.ov(n, 1.0, .05, .3, .12)


def f_drinking_fountain(b, n):
    b.col(n, STONEL)
    b.box(n, 0, 0, .8, .25)
    b.box(n, 0, .25, .5, 1.0)
    b.ov(n, 0, 1.25, .9, .25)
    b.col(n, STONE)
    b.ov(n, 0, 1.3, .7, .14)
    b.col(n, WATER)
    b.ov(n, 0, 1.31, .55, .1)
    b.col(n, GOLD)
    b.box(n, 0, 1.3, .1, .45)
    b.ov(n, .12, 1.75, .3, .12)
    b.water_drops(n, .22, 1.7, 3, .5, 1.6)
    b.col(n, STONED, .5)
    b.ln(n, [-.2, .3, -.2, 1.2], 1)
    b.col(n, STONEL)
    b.ov(n, -1.2, .12, .8, .22)
    b.col(n, WATER)
    b.ov(n, -1.2, .14, .6, .14)


def f_pillar_box(b, n):
    r = (.75, .1, .1)
    b.col(n, r)
    b.box(n, 0, 0, .8, 1.5)
    b.poly(n, arc(0, 1.5, .4, .3, 0, 180, 12))
    b.col(n, _mul(r, .7))
    b.box(n, 0, 0, .9, .18)
    b.box(n, 0, .98, .88, .05)
    b.col(n, (.1, .1, .12))
    b.box(n, 0, 1.12, .45, .06)
    b.col(n, GOLD)
    b.shape(n, [-.15, .6, -.1, .72, 0, .64, .1, .72, .15, .6])
    b.col(n, (1, 1, 1), .2)
    b.box(n, -.28, .2, .12, 1.4)
    b.col(n, (.9, .9, .85))
    b.box(n, 1.3, .0, .02, .02) if False else None


def f_street_clock(b, n):
    b.col(n, IRONC)
    b.box(n, 0, 0, .7, .3)
    b.box(n, 0, .3, .4, .5)
    b.box(n, 0, .8, .22, 3.4)
    b.ov(n, 0, 1.6, .4, .3)
    b.col(n, GOLD)
    b.box(n, 0, 3.6, .5, .12)
    for dx in (-.65, .65):
        b.col(n, IRONC)
        b.ov(n, dx, 4.2, 1.5, 1.5)
        b.col(n, (.98, .97, .9))
        b.ov(n, dx, 4.2, 1.28, 1.28)
        b.col(n, (.2, .2, .22))
        for k in range(12):
            a = math.radians(k * 30)
            b.ln(n, [dx + math.sin(a) * .5, 4.2 + math.cos(a) * .5, dx + math.sin(a) * .6, 4.2 + math.cos(a) * .6], 1)
        for length, wd, spd in ((.32, 3, .05), (.5, 2, 1.0)):
            n.push()
            n.tr(dx * b.P, (4.2 - b.mid) * b.P)
            R = n.rot(0)
            b.col(n, (.15, .15, .18))
            n.line([0, 0, 0, length * b.P], wd)
            n.pop()
            b.rots.append((R, spd * .6))
    b.col(n, IRONC)
    b.box(n, 0, 4.2, .2, .2)
    b.ov(n, 0, 5.1, .3, .3)
    b.col(n, GOLD)
    b.ov(n, 0, 5.2, .2, .2)
    b.glow(n, 0, 4.2, 2.6)


def f_parasol_stall(b, n):
    b.col(n, WOODD)
    b.box(n, 0, .0, .14, 3.0)
    P = b.P
    for k in range(8):
        b.col(n, (.8, .25, .2) if k % 2 == 0 else WHITEW)
        x0 = -1.9 + k * .475
        b.tri(n, 0, 3.4, x0, 2.55, x0 + .475, 2.55)
        b.ov(n, x0 + .2375, 2.55, .48, .3)
    b.col(n, (.55, .15, .15))
    b.ov(n, 0, 3.42, .22, .22)
    b.col(n, WOOD)
    b.box(n, 0, .5, 3.2, .1)
    b.box(n, -1.4, 0, .1, .55)
    b.box(n, 1.4, 0, .1, .55)
    b.col(n, (.7, .5, .3))
    for i, c in enumerate(((.85, .25, .2), (.95, .7, .2), (.45, .7, .3))):
        b.col(n, (.72, .55, .32))
        b.ov(n, -1.0 + i * 1.0, .72, .8, .3)
        b.col(n, c)
        for k in range(5):
            b.ov(n, -1.25 + i * 1.0 + k * .12, .85 + (k % 2) * .06, .15, .15)
    b.col(n, (.95, .93, .86))
    b.box(n, 1.5, .6, .8, .9)
    b.col(n, (.2, .25, .22))
    b.box(n, 1.5, .62, .7, .8)
    n.col((.95, .95, .9), .8)
    b.ln(n, [1.25, 1.1, 1.8, 1.1], 1)
    b.ln(n, [1.25, .85, 1.6, .85], 1)


def f_tram_shelter(b, n):
    b.col(n, (.15, .35, .3))
    for x in (-2.2, 2.2):
        b.box(n, x, 0, .16, 2.9)
    b.box(n, 0, 2.9, 5.0, .14)
    b.ln(n, [-2.6, 3.0, 0, 3.4, 2.6, 3.0], 3)
    b.col(n, (.15, .35, .3))
    b.poly(n, [-2.7, 2.95, 2.7, 2.95, 1.0, 3.4, -1.0, 3.4]) if False else None
    n.col((.7, .86, .9), .55)
    b.box(n, -.4, .6, 3.6, 2.3)
    b.col(n, (.15, .35, .3))
    for x in (-2.0, -.9, .2, 1.3):
        b.box(n, x, .6, .06, 2.3)
    b.box(n, -.4, 2.0, 3.6, .06)
    b.slats_bench(n, -.9, 2.2, .46, (.5, .34, .2), False)
    b.col(n, (.95, .85, .2))
    b.box(n, 2.9, 0, .1, 2.8)
    b.ov(n, 2.9, 3.0, .6, .6)
    b.col(n, (.15, .35, .3))
    b.box(n, 2.9, 3.0, .35, .08)
    b.col(n, (.95, .93, .86))
    b.box(n, 1.3, 1.1, .7, 1.0)
    b.col(n, (.2, .3, .3))
    for k in range(5):
        b.box(n, 1.3, 1.2 + k * .17, .5, .04)
    b.glow(n, 0, 2.7, 2.6)


def f_school_railings(b, n):
    b.col(n, IRONC)
    for x0, x1 in ((-3.0, -.9), (.9, 3.0)):
        b.box(n, (x0 + x1) / 2.0, .3, x1 - x0, .08)
        b.box(n, (x0 + x1) / 2.0, 1.0, x1 - x0, .08)
        x = x0
        while x <= x1 + .01:
            b.box(n, x, 0, .06, 1.3)
            b.tri(n, x - .07, 1.3, x + .07, 1.3, x, 1.5)
            x += .22
    b.col(n, STONE)
    for x in (-.8, .8):
        b.box(n, x, 0, .4, 1.5)
        b.ov(n, x, 1.55, .5, .3)
    b.col(n, IRONC)
    b.ln(n, [-.55, 0, -.55, 1.2], 2)
    b.ln(n, [.55, 0, .55, 1.2], 2)
    b.box(n, 0, 0, 1.1, .05)
    # school crossing sign
    b.col(n, (.3, .3, .34))
    b.box(n, 3.5, 0, .1, 2.8)
    b.col(n, (.98, .82, .12))
    b.tri(n, 2.7, 2.6, 4.3, 2.6, 3.5, 4.1)
    b.col(n, (.1, .1, .12))
    b.tri(n, 2.95, 2.72, 4.05, 2.72, 3.5, 3.85) if False else None
    b.ov(n, 3.3, 3.2, .22, .22)
    b.ov(n, 3.7, 3.2, .22, .22)
    b.box(n, 3.3, 2.75, .14, .35)
    b.box(n, 3.7, 2.75, .14, .35)
    b.book(n, 0, 2.3, .8)
    b.col(n, GOLD)
    b.ov(n, 0, 2.95, .3, .3)


def f_hospital_lamp(b, n):
    b.col(n, IRONC)
    b.box(n, 0, 0, .5, .25)
    b.box(n, 0, .25, .14, 3.5)
    b.ln(n, [0, 3.7, .9, 3.9], 3)
    b.col(n, (.95, .95, .95))
    b.box(n, 1.0, 3.6, .8, .9)
    n.col((1.0, .9, .85) if b.night else (.98, .97, .95))
    b.box(n, 1.0, 3.65, .7, .8)
    b.cross(n, 1.0, 4.0, .6)
    b.glow(n, 1.0, 4.0, 2.4, (1.0, .6, .55))
    b.col(n, (.2, .45, .3))
    b.box(n, -.9, 1.5, 1.3, .8)
    b.col(n, (.95, .95, .95))
    b.box(n, -.9, 1.55, 1.2, .7)
    b.cross(n, -1.2, 1.9, .5)
    b.col(n, (.2, .45, .3))
    b.ln(n, [-.8, 1.9, -.45, 1.9], 3)
    b.tri(n, -.45, 1.75, -.45, 2.05, -.28, 1.9)
    b.col(n, (.95, .8, .1))
    b.box(n, 0, 0, .56, .12) if False else None
    for k in range(4):
        b.col(n, (.95, .8, .1) if k % 2 == 0 else (.15, .15, .17))
        b.box(n, -.24 + k * .16, .0, .16, .25) if False else b.box(n, -.2 + k * .13, 0, .13, .25)


def f_fountain_square(b, n):
    b.col(n, STONE)
    b.ov(n, 0, .5, 5.4, 1.4)
    b.box(n, 0, 0, 5.2, .6)
    b.col(n, STONED, .5)
    for k in range(7):
        b.ln(n, [-2.5 + k * .83, 0, -2.5 + k * .83, .6], 1)
    b.col(n, WATER)
    b.ov(n, 0, .62, 4.8, 1.0)
    b.col(n, (1, 1, 1), .3)
    b.ov(n, -.8, .66, 1.6, .3)
    b.col(n, STONEL)
    b.box(n, 0, .6, .7, 1.8)
    b.ov(n, 0, 2.4, 2.2, .5)
    b.col(n, WATER)
    b.ov(n, 0, 2.45, 1.9, .32)
    b.col(n, STONEL)
    b.box(n, 0, 2.5, .4, 1.1)
    b.ov(n, 0, 3.6, 1.0, .3)
    b.col(n, (.5, .6, .55))
    b.ov(n, 0, 3.9, .36, .4)
    b.box(n, 0, 3.7, .26, .6)
    b.poly(n, [-.3, 3.7, .3, 3.7, .0, 4.3]) if False else None
    b.water_drops(n, 0, 3.75, 7, 2.6, 2.2)
    b.water_drops(n, 0, 2.5, 5, 3.0, 1.7)


def f_bandstand(b, n):
    b.col(n, STONE)
    b.box(n, 0, 0, 7.0, .8)
    b.col(n, STONED)
    b.box(n, 0, .75, 7.2, .12)
    for k in range(9):
        b.col(n, _mul(STONE, .85))
        b.box(n, -3.2 + k * .8, 0, .06, .8)
    b.steps(n, 0, 1.4, 3, STONEL, .26)
    b.col(n, (.25, .45, .35))
    for x in (-3.0, -1.5, 0, 1.5, 3.0):
        b.box(n, x, .87, .16, 2.5)
        b.ov(n, x, 3.4, .28, .16)
    b.col(n, (.2, .38, .3))
    b.box(n, 0, 1.2, 6.3, .1)
    for k in range(13):
        b.box(n, -3.0 + k * .5, 1.3, .04, .5)
    b.box(n, 0, 1.8, 6.3, .06)
    b.col(n, (.2, .38, .3))
    b.poly(n, [-3.8, 3.4, 3.8, 3.4, 2.4, 4.4, -2.4, 4.4])
    b.col(n, (.85, .8, .6))
    for k in range(7):
        b.tri(n, -3.8 + k * 1.09, 3.4, -2.7 + k * 1.09, 3.4, -3.25 + k * 1.09, 3.0)
    b.col(n, (.9, .85, .55))
    b.poly(n, [-2.4, 4.4, 2.4, 4.4, 1.6, 4.9, 0, 5.3, -1.6, 4.9]) if False else b.roof_cone(n, 0, 4.4, 4.0, 1.0, (.25, .45, .35), .1)
    b.flag(n, 0, 5.3, 1.3, (.8, .15, .12), 1.2, .7)
    b.col(n, (.5, .2, .2))
    b.ov(n, -.8, 1.2, .5, .3) if False else None
    b.col(n, (.3, .3, .34))
    for x in (-1.2, 0, 1.2):
        b.ln(n, [x, .9, x, 1.5], 1)
        b.col(n, (.95, .93, .85))
        b.box(n, x, .9, .5, .06)
        b.col(n, (.3, .3, .34))


def f_street_tree(b, n):
    b.trunk(n, 0, 2.4, .5, .34)
    b.col(n, (.38, .27, .18))
    b.ln(n, [0, 2.2, -.9, 3.2], 3)
    b.ln(n, [0, 2.3, .9, 3.3], 3)
    b.foliage(n, 0, 4.4, 2.0, (.4, .62, .3), 1.0, [(0, 1.3, 3.6, 2.8), (-1.0, .8, 2.4, 1.8), (1.0, .85, 2.5, 1.8), (0, 2.1, 2.2, 1.6)], 2.4)
    b.col(n, IRONC)
    b.box(n, 0, 0, 1.4, .1)
    b.ov(n, 0, .02, 1.5, .2)
    for s in (-1, 1):
        b.box(n, s * .6, 0, .05, 1.2)
        b.ov(n, s * .6, 1.25, .12, .12)
    b.ln(n, [-.6, .6, .6, .6], 2)
    b.ln(n, [-.6, 1.1, .6, 1.1], 2)
    b.col(n, (.6, .6, .65), .5)
    b.ov(n, 0, .1, 1.1, .1)


# ================================================================================================ CITY
def f_citylight(b, n):
    b.col(n, (.45, .47, .5))
    b.box(n, 0, 0, .4, .3)
    b.box(n, -.9, 0, .22, 7.4)
    b.ln(n, [-.9, 7.2, -.6, 7.8, .3, 7.9, 1.2, 7.7], 6)
    b.col(n, (.3, .32, .35))
    b.box(n, 1.3, 7.55, 1.1, .22)
    n.col((1.0, .95, .75) if b.night else (.9, .92, .95))
    b.box(n, 1.3, 7.5, .9, .07)
    if b.night:
        n.col((1.0, .95, .75), .12)
        b.poly(n, [.9, 7.5, 1.7, 7.5, 3.0, 0, -.4, 0])
        n.col((1.0, .95, .75), .12)
        b.poly(n, [1.0, 7.5, 1.6, 7.5, 2.3, 0, .3, 0])
        b.glow(n, 1.3, 7.3, 2.5)
    b.col(n, (.3, .32, .35))
    b.box(n, -.9, 1.4, .3, .5)
    b.box(n, -.9, .0, .5, .2)


def f_traffic_light(b, n):
    b.col(n, (.2, .22, .25))
    b.box(n, 0, 0, .2, 4.6)
    b.box(n, 0, 0, .5, .25)
    b.col(n, (.12, .12, .14))
    b.box(n, 0, 3.5, .62, 1.5)
    P = b.P
    for k, (c, a, e) in enumerate((((1.0, .15, .1), 0.0, 4.0), ((1.0, .75, .1), 4.0, 5.0), ((.2, .9, .3), 5.0, 9.0))):
        y = 4.55 - k * .46
        b.col(n, _mul(c, .25))
        b.ov(n, 0, y, .42, .42)
        n.push()
        n.tr(0, (y - b.mid) * P)
        S = n.scl(1, 1)
        n.col(c)
        n.ell(0, 0, .42 * P, .42 * P)
        n.col(c, .25)
        n.ell(0, 0, 1.3 * P, 1.3 * P)
        n.pop()
        b.cyc.append((S, a, e))
    b.col(n, (.12, .12, .14))
    b.box(n, .7, 2.2, .4, .75)
    b.col(n, (.3, .3, .34))
    b.ln(n, [.1, 2.9, .5, 2.6], 2)
    b.col(n, (.95, .3, .2))
    b.ov(n, .7, 2.7, .12, .2)
    b.col(n, (.3, .9, .4))
    b.ov(n, .7, 2.4, .12, .2)
    b.col(n, (.95, .75, .1))
    b.box(n, 0, 1.2, .2, .3)
    b.col(n, (.15, .15, .17))
    b.box(n, 0, 1.0, .26, .06)


def f_bus_shelter(b, n):
    b.col(n, (.3, .32, .36))
    for x in (-1.9, 1.9):
        b.box(n, x, 0, .12, 2.6)
    b.box(n, 0, 2.6, 4.2, .16)
    n.col((.7, .86, .9), .45)
    b.box(n, 0, .5, 3.7, 2.1)
    b.col(n, (.3, .32, .36))
    b.box(n, -.6, .5, .05, 2.1)
    b.box(n, .6, .5, .05, 2.1)
    b.col(n, (.2, .5, .7))
    b.box(n, 0, 2.62, 4.2, .08)
    b.col(n, (.95, .95, .92))
    b.box(n, 1.2, .9, 1.0, 1.5)
    b.col(n, (.9, .6, .2))
    b.box(n, 1.2, 1.1, .8, .6)
    b.col(n, (.3, .6, .8))
    b.ov(n, 1.1, 1.4, .4, .3)
    b.slats_bench(n, -.9, 1.7, .5, (.55, .55, .6), False)
    b.col(n, (.3, .32, .36))
    b.box(n, -.9, .0, .05, .5) if False else None
    b.col(n, (.2, .5, .7))
    b.box(n, -2.4, 0, .1, 3.0)
    b.ov(n, -2.4, 3.3, .7, .7)
    b.col(n, WHITEW)
    b.ov(n, -2.4, 3.3, .5, .5)
    b.col(n, (.2, .5, .7))
    b.box(n, -2.4, 3.2, .3, .16)
    b.glow(n, 0, 2.4, 2.4, (.9, .95, 1.0))


def f_ev_charger(b, n):
    for x in (-.45, .45):
        b.col(n, (.88, .9, .92))
        b.shape(n, [x - .26, 0, x + .26, 0, x + .22, 1.55, x - .22, 1.55])
        b.col(n, (.1, .12, .15))
        b.box(n, x, 1.0, .3, .35)
        n.col((.3, .9, .5) if x > 0 else (.95, .75, .2))
        b.box(n, x, 1.05, .22, .1)
        b.col(n, (.2, .7, .4))
        b.box(n, x, 1.5, .4, .12)
        b.col(n, (.15, .15, .17))
        b.ln(n, [x + .2, 1.1, x + .45, .8, x + .35, .4, x + .5, .35], 3)
        b.ov(n, x + .5, .33, .16, .16)
    b.col(n, (.2, .7, .4))
    b.box(n, 0, .0, 1.3, .12)
    b.col(n, (.9, .9, .92))
    b.box(n, 1.0, 0, .08, 1.6)
    b.col(n, (.2, .5, .8))
    b.ov(n, 1.0, 1.9, .55, .55)
    b.col(n, WHITEW)
    b.shape(n, [.95, 1.7, 1.08, 1.7, 1.0, 1.9, 1.12, 1.9, .94, 2.14, 1.0, 1.95, .88, 1.95])
    b.glow(n, 0, 1.0, 1.6, (.4, 1.0, .7))


def f_newsstand(b, n):
    b.col(n, (.2, .4, .5))
    b.box(n, 0, 0, 3.2, 2.2)
    b.col(n, (.15, .3, .38))
    b.box(n, 0, 0, 3.4, .15)
    b.col(n, (.95, .93, .86))
    b.box(n, 0, 1.1, 2.8, 1.0)
    rr = random.Random(9)
    for r in range(2):
        for k in range(8):
            b.col(n, rr.choice([(.8, .2, .2), (.2, .4, .75), (.95, .8, .2), (.3, .65, .4), (.9, .5, .15)]))
            b.box(n, -1.25 + k * .36, 1.2 + r * .45, .3, .38)
    b.col(n, (.3, .3, .34))
    b.box(n, 0, 1.0, 2.9, .08)
    b.awning(n, 0, 2.2, 3.6, .7, (.85, .2, .2), WHITEW, 8)
    b.col(n, (.15, .3, .38))
    b.box(n, 0, 2.9, 3.4, .5)
    b.col(n, (.95, .85, .2))
    b.box(n, 0, 3.0, 2.4, .3)
    b.col(n, (.2, .2, .22))
    for k in range(7):
        b.box(n, -1.0 + k * .33, 3.05, .18, .2)
    b.col(n, (.7, .7, .74))
    b.box(n, 0, .15, 3.0, .7)
    b.col(n, (.55, .55, .6))
    for k in range(10):
        b.ln(n, [-1.4 + k * .3, .2, -1.4 + k * .3, .8], 1)
    b.glow(n, 0, 1.6, 2.4)


def f_hydrant(b, n):
    r = (.85, .12, .1)
    b.col(n, r)
    b.box(n, -1.0, 0, .5, .75)
    b.ov(n, -1.0, .8, .5, .4)
    b.box(n, -1.0, .2, .9, .22)
    b.ov(n, -1.5, .31, .22, .22)
    b.ov(n, -.5, .31, .22, .22)
    b.col(n, _mul(r, .7))
    b.box(n, -1.0, 0, .62, .1)
    b.box(n, -1.0, .6, .6, .08)
    b.col(n, (.85, .85, .88))
    b.ov(n, -1.0, 1.02, .2, .2)
    for x in (.5, 1.2, 1.9):
        b.col(n, (.3, .32, .35))
        b.box(n, x, 0, .26, 1.0)
        b.ov(n, x, 1.0, .26, .2)
        b.col(n, (.98, .82, .1))
        b.box(n, x, .55, .27, .22)
        b.col(n, (.95, .95, .95))
        b.box(n, x, .45, .27, .04)


def f_bike_rack(b, n):
    b.col(n, (.55, .57, .62))
    for k in range(4):
        x = -1.5 + k * 1.0
        b.ln(n, [x - .22, 0, x - .22, .7, x + .22, .7, x + .22, 0], 3)
    for x, c in ((-1.0, (.2, .5, .7)), (1.0, (.85, .25, .2))):
        b.col(n, (.15, .15, .17))
        b.ln(n, arc(x - .62, .35, .35, .35, 0, 360, 18), 2)
        b.ln(n, arc(x + .62, .35, .35, .35, 0, 360, 18), 2)
        b.col(n, c)
        b.ln(n, [x - .62, .35, x - .05, .3], 2)
        b.ln(n, [x - .05, .3, x - .2, .84], 2)
        b.ln(n, [x - .2, .84, x + .42, .84], 2)
        b.ln(n, [x - .05, .3, x + .38, .72], 2)
        b.ln(n, [x - .62, .35, x - .2, .84], 2)
        b.ln(n, [x + .42, .9, x + .62, .35], 2)
        b.col(n, (.15, .15, .17))
        b.box(n, x - .22, .86, .3, .06)
        b.ln(n, [x + .42, .9, x + .4, 1.0, x + .52, 1.04], 2)


def f_bench_bin(b, n):
    b.slats_bench(n, -.5, 2.2, .46, (.62, .46, .3), True, (.35, .37, .4))
    b.col(n, (.3, .34, .38))
    b.box(n, 1.5, 0, .55, 1.0)
    b.col(n, (.2, .22, .25))
    b.ov(n, 1.5, 1.0, .55, .2)
    b.col(n, (.1, .1, .12))
    b.ov(n, 1.5, 1.02, .38, .1)
    b.col(n, (.3, .7, .4))
    b.box(n, 1.5, .5, .57, .16)
    b.col(n, WHITEW)
    b.ov(n, 1.5, .58, .1, .1)
    b.tree(n, -2.0, 0, 2.2) if False else None
    b.col(n, (.45, .65, .35))
    b.ov(n, -1.9, .1, .4, .2)


def f_school_zone(b, n):
    b.col(n, (.3, .32, .35))
    b.box(n, -.6, 0, .12, 3.2)
    b.col(n, (.7, .9, .2))
    b.shape(n, [-1.4, 2.2, -1.4, 3.2, -.6, 3.45, .2, 3.2, .2, 2.2, -.6, 1.95])
    b.col(n, (.1, .1, .12))
    b.ov(n, -.8, 2.95, .2, .2)
    b.ov(n, -.4, 2.9, .18, .18)
    b.box(n, -.8, 2.35, .12, .45)
    b.box(n, -.4, 2.35, .1, .4)
    b.col(n, (.95, .95, .95))
    b.box(n, -.6, .9, 1.0, .9)
    b.col(n, WHITEW)
    b.ov(n, -.6, 1.35, .75, .75)
    b.col(n, (.85, .12, .1))
    b.ln(n, arc(-.6, 1.35, .35, .35, 0, 360, 20), 4)
    b.col(n, (.1, .1, .12))
    b.box(n, -.7, 1.2, .08, .3)
    b.box(n, -.5, 1.2, .08, .3)
    b.box(n, -.6, 1.5, .24, .08)
    P = b.P
    for k, dx in enumerate((-.3, .3)):
        n.push()
        n.tr((.1 + dx * .9) * P, (3.65 - b.mid) * P)
        S = n.scl(1, 1)
        n.col((1.0, .75, .1))
        n.ell(0, 0, .3 * P, .3 * P)
        n.col((1.0, .75, .1), .3)
        n.ell(0, 0, 1.0 * P, 1.0 * P)
        n.pop()
        b.cyc.append((S, 0.0 if k == 0 else 4.5, 4.5 if k == 0 else 9.0))
    b.col(n, (.3, .32, .35))
    b.box(n, .1, 3.45, 1.0, .1)
    b.col(n, (.98, .82, .1))
    for k in range(5):
        b.col(n, (.98, .82, .1) if k % 2 == 0 else (.15, .15, .17))
        b.box(n, 1.5, k * .3, .26, .3)
    b.col(n, (.3, .32, .36))
    b.box(n, 1.5, 1.5, .26, .06)
    b.col(n, (.55, .57, .62))
    b.box(n, 1.5, 1.5, .0, .0)


def f_market_tent(b, n):
    P = b.P
    b.col(n, (.9, .9, .92))
    for x in (-1.6, 1.6):
        b.box(n, x, 0, .08, 2.6)
    b.col(n, WHITEW)
    b.shape(n, [-2.0, 2.4, -1.5, 3.0, 1.5, 3.0, 2.0, 2.4])
    b.col(n, (.2, .6, .35))
    for k in range(8):
        if k % 2 == 0:
            b.box(n, -1.75 + k * .5, 2.4, .5, .25)
    b.ln(n, [-2.0, 2.4, -1.5, 3.0, 1.5, 3.0, 2.0, 2.4], 2) if False else None
    b.col(n, (.9, .93, .9))
    b.box(n, 0, 2.55, 4.0, .05)
    for i in range(7):
        b.col(n, [(.85, .25, .2), (.95, .7, .2), (.3, .6, .8)][i % 3])
        b.tri(n, -1.8 + i * .6, 2.4, -1.5 + i * .6, 2.4, -1.65 + i * .6, 2.1) if False else b.tri(n, -1.8 + i * .6, 2.38, -1.5 + i * .6, 2.38, -1.65 + i * .6, 2.1)
    b.col(n, (.9, .85, .7))
    b.box(n, 0, .0, 3.2, .85)
    b.col(n, (.95, .93, .86))
    b.box(n, 0, .8, 3.4, .08)
    for i, c in enumerate(((.85, .25, .2), (.95, .7, .2), (.45, .7, .3), (.9, .45, .15))):
        b.crate(n, -1.2 + i * .8, .88, .7, .28, c)
    b.col(n, (.2, .6, .35))
    b.box(n, 0, .55, 3.2, .1)
    b.col(n, (.95, .93, .86))
    b.box(n, 2.4, 0, .06, 1.6)
    b.ov(n, 2.4, 1.9, .55, .4)
    b.col(n, (.3, .7, .35))
    b.ov(n, 2.4, 1.9, .3, .25)


def f_hospital_sign(b, n):
    b.col(n, (.15, .35, .6))
    b.box(n, -1.5, 0, .2, 4.0)
    b.box(n, -1.5, 3.9, 1.4, .2) if False else None
    b.col(n, (.12, .3, .55))
    b.box(n, -.3, 2.1, 2.4, 1.9)
    b.col(n, WHITEW)
    b.box(n, -.3, 2.2, 2.2, 1.7)
    b.col(n, (.12, .3, .55))
    b.box(n, -.9, 2.6, .18, .9)
    b.box(n, -.5, 2.6, .18, .9)
    b.box(n, -.7, 2.95, .4, .16)
    b.cross(n, .45, 3.05, .75)
    b.col(n, (.12, .3, .55))
    b.box(n, -.3, 2.3, 1.9, .1)
    b.col(n, (.8, .12, .1))
    b.box(n, .5, 0, .1, 2.0)
    b.col(n, (.85, .12, .1))
    b.poly(n, [.2, 1.3, 1.5, 1.3, 1.5, 2.1, .2, 2.1]) if False else None
    b.col(n, (.85, .1, .1))
    b.box(n, 2.0, 1.5, 1.6, .55)
    b.col(n, (.95, .95, .95))
    b.ov(n, 1.6, 1.78, .2, .2) if False else None
    b.box(n, 2.0, 1.72, 1.0, .1)
    b.col(n, (.95, .8, .1))
    for k in range(6):
        b.col(n, (.95, .8, .1) if k % 2 == 0 else (.15, .15, .17))
        b.box(n, 1.2 + k * .22, 1.5, .22, .08)
    b.col(n, (.3, .3, .34))
    b.box(n, 2.0, 0, .1, 1.5)
    b.col(n, (.15, .35, .6))
    b.box(n, 2.9, 0, .8, .5) if False else None
    b.col(n, (.9, .9, .92))
    b.ov(n, -2.2, .6, .9, .9) if False else None
    b.col(n, (.55, .55, .6))
    b.ln(n, [-2.7, .3, -2.4, 1.0, -2.0, 1.0], 3)
    b.ln(n, [-2.4, 1.0, -2.2, .1], 3) if False else None
    b.ov(n, -2.6, .3, .6, .6) if False else None
    b.col(n, (.2, .5, .8))
    b.ln(n, arc(-2.5, .4, .4, .4, 0, 360, 16), 2)
    b.ln(n, arc(-2.1, .4, .4, .4, 0, 360, 16), 2) if False else None
    b.glow(n, -.3, 3.0, 3.0, (.8, .9, 1.0))


def f_metro_entrance(b, n):
    b.col(n, (.25, .27, .3))
    for x in (-1.9, 1.9):
        b.box(n, x, 0, .12, 2.7)
    b.box(n, 0, 2.7, 4.2, .12)
    n.col((.7, .86, .9), .5)
    b.poly(n, [-2.1, 2.7, 2.1, 2.7, 1.5, 3.4, -1.5, 3.4])
    b.col(n, (.25, .27, .3))
    b.ln(n, [-2.1, 2.7, -1.5, 3.4], 2)
    b.ln(n, [2.1, 2.7, 1.5, 3.4], 2)
    b.ln(n, [-1.5, 3.4, 1.5, 3.4], 2)
    b.ln(n, [0, 2.7, 0, 3.4], 1)
    b.col(n, (.1, .12, .15))
    b.box(n, 0, .0, 3.6, 2.5)
    for k in range(9):
        b.col(n, (.5, .52, .56) if k % 2 == 0 else (.4, .42, .46))
        b.box(n, 0, 2.2 - k * .24, 3.4 - k * .22, .24)
    b.col(n, (.7, .72, .76))
    for s in (-1, 1):
        b.ln(n, [s * 1.7, 2.4, s * 1.1, .2], 3)
    b.col(n, (.9, .15, .15))
    b.ov(n, 0, 3.8, 1.0, 1.0)
    b.col(n, WHITEW)
    b.shape(n, [-.28, 3.5, -.28, 4.1, -.1, 4.1, 0, 3.8, .1, 4.1, .28, 4.1, .28, 3.5, .14, 3.5, .14, 3.9, 0, 3.6, -.14, 3.9, -.14, 3.5])
    b.col(n, (.25, .27, .3))
    b.box(n, 0, 3.4, .12, .0) if False else None
    b.glow(n, 0, 3.8, 2.2, (1.0, .6, .6))
    b.glow(n, 0, 1.2, 2.4, (.9, .95, 1.0))


def f_planter_tree(b, n):
    b.col(n, (.55, .57, .6))
    b.box(n, 0, 0, 3.6, .9)
    b.col(n, (.4, .26, .18))
    b.box(n, 0, .75, 3.4, .15)
    b.trunk(n, 0, 3.0, .38, .26)
    b.foliage(n, 0, 5.4, 1.8, (.35, .6, .35), 1.0, [(0, 1.2, 3.2, 2.5), (-.9, .7, 2.2, 1.6), (.9, .75, 2.3, 1.6), (0, 1.9, 2.0, 1.4)], 3.0)
    for k in range(7):
        b.col(n, [(.9, .4, .5), (.95, .8, .2), (.7, .4, .8)][k % 3])
        b.ov(n, -1.4 + k * .46, .98, .22, .22)
    b.col(n, (.3, .6, .35))
    for k in range(7):
        b.ln(n, [-1.4 + k * .46, .9, -1.4 + k * .46, .98], 2)
    b.slats_bench(n, 2.6, 1.0, .46, (.6, .45, .3), False, (.35, .37, .4)) if False else None


# ================================================================================================ CASTLE
def f_brazier(b, n):
    b.col(n, IRONC)
    b.ln(n, [-.5, 0, -.2, 1.0], 4)
    b.ln(n, [.5, 0, .2, 1.0], 4)
    b.ln(n, [0, 0, 0, 1.0], 3)
    b.poly(n, [-.6, 1.3, .6, 1.3, .35, 1.0, -.35, 1.0])
    b.ov(n, 0, 1.3, 1.2, .24)
    b.col(n, (.1, .05, .04))
    b.ov(n, 0, 1.32, 1.0, .16)
    b.col(n, (.95, .4, .1))
    b.ov(n, 0, 1.36, .8, .12)
    b.brazier_fire(n, 0, 1.38, 1.2)
    b.col(n, IRONC)
    b.ln(n, [-.45, .5, .45, .5], 2)


def f_torch_post(b, n):
    b.col(n, WOODD)
    b.box(n, 0, 0, .18, 2.2)
    b.col(n, IRONC)
    b.box(n, 0, 1.8, .34, .1)
    b.box(n, 0, 2.2, .24, .2)
    b.col(n, (.3, .22, .16))
    b.poly(n, [-.1, 2.4, .1, 2.4, .14, 2.8, -.14, 2.8])
    b.flame(n, 0, 2.8, 1.3)
    b.col(n, STONED)
    b.ov(n, 0, .06, .6, .16)


def f_banner_pole(b, n):
    b.col(n, WOODD)
    b.box(n, 0, 0, .18, 5.6)
    b.col(n, GOLD)
    b.ov(n, 0, 5.7, .3, .3)
    b.col(n, STONE)
    b.box(n, 0, 0, .8, .3)
    P = b.P
    R, m0 = b.local(n, 0, 5.2)
    S = n.scl(1, 1)
    b.col(n, (.7, .12, .15))
    b.shape(n, [.1, 0, 1.5, -.1, 1.5, -2.8, .8, -2.4, .1, -2.8])
    b.col(n, GOLD)
    b.box(n, .8, -1.0, .06, 1.2)
    b.box(n, .8, -.6, .9, .06) if False else b.box(n, .8, -1.0, .8, .06)
    b.col(n, WHITEW)
    b.ov(n, .8, -1.5, .5, .5)
    b.col(n, (.7, .12, .15))
    b.ov(n, .8, -1.5, .3, .3)
    b.endlocal(n, m0)
    b.flags.append((R, S, 1.0))


def f_cistern(b, n):
    b.wall(n, 0, 0, 2.6, .9, 'stone', (.62, .6, .56))
    b.col(n, STONEL)
    b.ov(n, 0, .9, 2.8, .45)
    b.col(n, (.1, .13, .2))
    b.ov(n, 0, .92, 2.0, .3)
    b.col(n, WATER, .5)
    b.ov(n, -.2, .94, 1.2, .14)
    b.col(n, WOODD)
    for s in (-1, 1):
        b.box(n, s * 1.15, .9, .16, 1.5)
    b.box(n, 0, 2.2, 2.6, .16)
    b.col(n, (.5, .35, .22))
    b.ov(n, 0, 1.8, .3, .3)
    b.box(n, 0, 1.65, .8, .3) if False else None
    b.col(n, (.7, .55, .3))
    b.ln(n, [0, 1.8, 0, 1.1], 1)
    b.col(n, WOOD)
    b.box(n, 0, .8, .45, .3)
    b.ln(n, [1.15, 1.9, 1.5, 1.9, 1.5, 1.6], 3)
    b.roof_gable(n, 0, 2.3, 2.6, .6, .3, (.5, .3, .22), rows=2)
    b.col(n, (.6, .45, .3))
    b.ov(n, 1.9, .2, .5, .3)


def f_archery(b, n):
    b.col(n, WOODD)
    b.ln(n, [-.9, 0, -.4, 1.9], 5)
    b.ln(n, [.9, 0, .4, 1.9], 5)
    b.ln(n, [-.7, .6, .7, .6], 3)
    b.col(n, (.86, .74, .32))
    b.ov(n, 0, 1.55, 1.9, 1.9)
    b.col(n, (.95, .95, .92))
    b.ov(n, 0, 1.55, 1.5, 1.5)
    for r, c in ((1.2, (.1, .1, .12)), (.9, (.2, .4, .75)), (.6, (.85, .15, .12)), (.3, (.95, .8, .2))):
        b.col(n, c)
        b.ov(n, 0, 1.55, r, r)
    b.col(n, (.45, .3, .2))
    for dx, dy in ((.1, .1), (-.3, .3), (.35, -.25), (0, -.6)):
        b.ln(n, [dx, 1.55 + dy, dx - .35, 1.55 + dy - .08], 2)
        b.col(n, (.9, .9, .9))
        b.tri(n, dx - .35, 1.55 + dy - .04, dx - .35, 1.55 + dy - .12, dx - .5, 1.55 + dy - .08)
        b.col(n, (.45, .3, .2))
    b.col(n, WOODD)
    b.ln(n, [2.0, 0, 2.0, 1.6], 3)
    b.ln(n, [1.5, 0, 1.5, 1.6], 3) if False else None
    b.col(n, (.35, .25, .15))
    b.ln(n, arc(2.45, .9, .2, .9, -80, 80, 10), 3)
    b.ln(n, [2.3, .0, 2.3, 1.8], 1) if False else None
    b.col(n, WOODD)
    b.box(n, 2.45, 0, .08, .5)


def f_dummy(b, n):
    b.col(n, WOODD)
    b.box(n, 0, 0, .3, 2.4)
    b.box(n, 0, 0, 1.2, .2)
    R, m0 = b.local(n, 0, 1.9)
    b.col(n, WOOD)
    b.ln(n, [-1.2, 0, 1.2, 0], 5)
    b.col(n, (.55, .57, .62))
    b.shape(n, [-1.55, .5, -.9, .5, -.9, -.7, -1.2, -.95, -1.55, -.7])
    b.col(n, (.7, .12, .15))
    b.box(n, -1.22, -.2, .06, .6)
    b.box(n, -1.22, -.2, .6, .06)
    b.col(n, (.55, .4, .28))
    b.ln(n, [1.0, 0, 1.0, -.6], 2)
    b.ov(n, 1.0, -.95, .7, .7)
    b.col(n, (.45, .32, .2))
    b.ln(n, [.8, -.8, 1.2, -1.1], 1)
    b.endlocal(n, m0)
    b.swings.append((R, 18, 1.9, 0))
    b.col(n, (.7, .55, .3))
    b.ov(n, 0, 2.5, .7, .6)
    b.col(n, (.45, .3, .2))
    b.shape(n, [-.3, 2.2, .3, 2.2, .35, 2.45, -.35, 2.45])
    b.col(n, (.5, .5, .55))
    b.ln(n, [.0, 1.9, .0, 2.4], 1)


def f_hitching(b, n):
    b.col(n, WOODD)
    for x in (-1.4, 1.4):
        b.box(n, x, 0, .2, 1.3)
    b.box(n, 0, 1.0, 3.2, .16)
    b.box(n, 0, .55, 3.2, .1)
    b.col(n, IRONC)
    for x in (-.8, .2, 1.0):
        b.ov(n, x, .95, .22, .22)
    b.col(n, (.45, .3, .2))
    b.ln(n, [-.8, .95, -.9, .5], 2)
    b.col(n, (.5, .33, .22))
    b.box(n, 2.9, 0, 2.2, .6) if False else None
    b.col(n, WOODD)
    b.box(n, 2.2, 0, 1.6, .7) if False else None
    b.col(n, WOOD)
    b.box(n, -.2, 0, .0, .0)


def f_pillory(b, n):
    b.col(n, WOODD)
    for x in (-.9, .9):
        b.box(n, x, 0, .24, 1.7)
    b.col(n, WOOD)
    b.box(n, 0, 1.0, 2.0, .22)
    b.box(n, 0, .78, 2.0, .22)
    b.col(n, (.1, .08, .06))
    b.ov(n, 0, 1.0, .5, .3)
    b.ov(n, -.6, .98, .3, .22)
    b.ov(n, .6, .98, .3, .22)
    b.col(n, (.5, .5, .55))
    b.ov(n, 1.0, 1.55, .18, .18)
    b.box(n, 0, 0, 2.4, .12)
    b.col(n, WOODD)
    b.box(n, 0, 1.72, 2.0, .1)
    b.col(n, (.5, .35, .22))
    b.ov(n, 1.9, .2, .5, .35)
    b.col(n, (.8, .7, .3))
    b.ov(n, 2.1, .12, .2, .2)


def f_knight_fountain(b, n):
    b.col(n, STONE)
    b.box(n, 0, 0, 3.4, .5)
    b.col(n, WATER)
    b.ov(n, 0, .52, 3.0, .6)
    b.col(n, STONEL)
    b.box(n, 0, .5, 1.3, 1.2)
    b.col(n, STONED)
    b.box(n, 0, 1.7, 1.5, .18)
    steel = (.62, .64, .68)
    b.col(n, steel)
    b.poly(n, [-.3, 1.9, .3, 1.9, .26, 2.5, -.26, 2.5])
    b.poly(n, [-.3, 2.5, .3, 2.5, .34, 3.2, -.34, 3.2])
    b.ov(n, 0, 3.55, .5, .55)
    b.col(n, (.3, .3, .34))
    b.box(n, .08, 3.55, .24, .06)
    b.col(n, (.7, .12, .15))
    b.poly(n, [-.1, 3.8, -.4, 4.2, -.3, 3.7])
    b.col(n, steel)
    b.ln(n, [.3, 3.0, .9, 3.6], 5)
    b.ln(n, [.9, 3.6, .9, 4.4], 2)
    b.col(n, (.55, .57, .62))
    b.shape(n, [-.7, 3.0, -.35, 3.0, -.35, 2.3, -.5, 2.1, -.7, 2.3])
    b.col(n, WATER)
    b.box(n, -1.0, .52, .0, .0)
    b.water_drops(n, -1.2, 1.5, 4, 1.2, 1.8)
    b.water_drops(n, 1.2, 1.5, 4, 1.2, 1.8)
    b.col(n, STONEL)
    for s in (-1, 1):
        b.ov(n, s * 1.2, 1.4, .3, .3)
        b.box(n, s * 1.2, .5, .2, .8)


def f_castle_market(b, n):
    b.col(n, WOODD)
    for s in (-1, 1):
        b.box(n, s * 2.0, 0, .14, 2.8)
    b.col(n, WOOD)
    b.box(n, 0, .85, 4.0, .12)
    b.box(n, 0, 0, 3.8, .87)
    b.col(n, _mul(WOOD, .7), .6)
    for k in range(5):
        b.ln(n, [-1.7 + k * .85, 0, -1.7 + k * .85, .85], 1)
    for i, c in enumerate(((.85, .25, .2), (.95, .7, .2), (.45, .7, .3), (.9, .45, .15))):
        b.crate(n, -1.4 + i * .95, .97, .78, .3, c)
    b.awning(n, 0, 2.2, 4.5, .9, (.7, .12, .15), GOLD, 9)
    b.hang_food(n, -1.5, 2.2, 'ham') if False else None
    b.col(n, (.55, .35, .25))
    for x, k in ((-1.4, 'ham'), (-.5, 'sausage'), (.6, 'garlic'), (1.5, 'ham')):
        b.col(n, (.25, .2, .15))
        b.ln(n, [x, 2.2, x, 1.95], 1)
        b.col(n, (.62, .3, .25) if k == 'ham' else ((.55, .3, .2) if k == 'sausage' else (.95, .93, .85)))
        b.ov(n, x, 1.75, .3, .45)
    b.banner(n, 2.6, 3.8, .7, 1.8, (.2, .35, .7), 'star')
    b.ln(n, [2.6, 3.8, 2.6, 0], 2) if False else None
    b.col(n, WOODD)
    b.ln(n, [2.6, 0, 2.6, 3.9], 2)
    b.barrel(n, -2.8, 0, .75, .95)


def f_infirmary_garden(b, n):
    for x in (-1.6, 1.0):
        b.col(n, WOODD)
        b.box(n, x, 0, 2.2, .45)
        b.col(n, (.35, .26, .18))
        b.box(n, x, .35, 2.0, .15)
        for k in range(10):
            b.col(n, [(.4, .62, .3), (.5, .7, .4), (.3, .55, .35), (.7, .55, .7)][k % 4])
            b.ov(n, x - .9 + k * .2, .62 + (k % 3) * .05, .24, .32)
    b.col(n, WOODD)
    b.box(n, 2.3, 0, .14, 3.4)
    b.col(n, WHITEW)
    b.poly(n, [2.3, 3.4, 3.4, 3.4, 3.4, 1.4, 2.85, 1.0, 2.3, 1.4]) if False else None
    b.banner(n, 2.3, 3.7, 1.1, 2.6, WHITEW, 'cross')
    b.col(n, (.3, .3, .34))
    b.ov(n, -2.9, .35, .6, .5)
    b.col(n, (.55, .55, .6))
    b.ov(n, -2.9, .6, .5, .12)
    b.col(n, WOODD)
    b.ln(n, [-3.3, 0, -2.5, 0], 1) if False else None
    for k in range(4):
        b.col(n, (.45, .62, .35))
        b.ln(n, [-3.0 + k * .1, 0, -3.0 + k * .12, .5], 2) if False else None
    b.col(n, (.95, .93, .85))
    b.hang_herbs(n, -.3, 3.0, 4) if hasattr(b, 'hang_herbs') else None
    b.col(n, WOODD)
    b.ln(n, [-2.0, 3.0, 1.4, 3.0], 2)
    for k in range(6):
        b.col(n, (.45, .6, .32) if k % 2 else (.55, .5, .3))
        b.poly(n, [-1.9 + k * .55, 3.0, -1.75 + k * .55, 3.0, -1.78 + k * .55, 2.5, -1.88 + k * .55, 2.5])
    b.ln(n, [-2.0, 0, -2.0, 3.0], 3)
    b.ln(n, [1.4, 0, 1.4, 3.0], 3) if False else None
    b.col(n, WOODD)
    b.ln(n, [1.4, 0, 1.4, 3.0], 3)


def f_cloister(b, n):
    b.col(n, STONE)
    b.box(n, -1.6, 0, 1.0, 1.1)
    b.ov(n, -1.6, 1.1, 1.3, .22)
    b.col(n, WOODD)
    b.shape(n, [-1.9, 1.2, -1.3, 1.2, -1.2, 1.55, -2.0, 1.55])
    b.col(n, (.95, .9, .75))
    b.shape(n, [-1.85, 1.28, -1.3, 1.28, -1.2, 1.5, -1.95, 1.5])
    b.col(n, (.3, .22, .15))
    for k in range(3):
        b.ln(n, [-1.8 + k * .0, 1.34 + k * .06, -1.3, 1.34 + k * .06], 1)
    b.col(n, STONEL)
    b.slats_bench(n, .6, 2.0, .46, STONEL, False, STONEL)
    b.col(n, STONE)
    b.box(n, .6, 0, 2.0, .46)
    b.col(n, STONEL)
    b.box(n, .6, .42, 2.2, .1)
    b.col(n, STONE)
    b.box(n, 2.6, 0, .6, .9)
    b.ov(n, 2.6, .95, .9, .22)
    b.col(n, (.7, .62, .35))
    b.ov(n, 2.6, 1.0, .75, .14)
    b.col(n, (.2, .2, .22))
    b.tri(n, 2.6, 1.0, 2.9, 1.1, 2.6, 1.55)
    b.col(n, GOLD)
    b.ln(n, arc(2.6, 1.0, .3, .3, 0, 180, 8), 1)
    b.col(n, (.2, .3, .6))
    b.book(n, .6, 1.0, .5)
    b.col(n, (.95, .9, .75))
    b.box(n, -.4, .5, .5, .06)
    b.col(n, WOODD)
    b.box(n, .6, 1.4, .0, .0)


# ================================================================================================ the catalogue
FSPECS = []
_FZ = {'svl': 'village', 'stn': 'town', 'scy': 'city', 'scs': 'castle'}


def F(z, label, W, H, fn, civic='prop'):
    k = len([s for s in FSPECS if s['zone'] == z]) + 1
    FSPECS.append(dict(key='%s%02d' % (z, k), zone=z, zname=_FZ[z], label=label, W=W, H=H, fn=fn, p={}, civic=civic))


F('svl', 'Oak tree', 9.0, 10.0, f_oak, 'tree')
F('svl', 'Apple tree', 7.0, 6.2, f_apple, 'tree')
F('svl', 'Wooden fence', 6.2, 1.5, f_fence)
F('svl', 'Drystone wall with gate', 8.4, 1.9, f_wall_gate)
F('svl', 'Haystack', 5.0, 4.0, f_haystack)
F('svl', 'Scarecrow', 3.4, 3.0, f_scarecrow)
F('svl', 'Signpost', 4.4, 3.6, f_signpost)
F('svl', 'Village MARKET stall', 5.2, 3.2, f_market_stall, 'market')
F('svl', 'Village SCHOOL swings', 8.0, 3.4, f_swings, 'school')
F('svl', 'Village HOSPITAL herb garden and sign', 7.4, 3.2, f_herb_garden, 'hospital')
F('svl', 'Pump and trough', 6.0, 2.2, f_pump)
F('svl', 'Woodpile and chopping block', 5.2, 1.8, f_woodpile)
F('stn', 'Gas street lamp', 1.6, 5.1, f_gaslamp, 'light')
F('stn', 'Cast-iron bench', 3.0, 1.3, f_ironbench)
F('stn', 'Litter bin', 2.0, 1.2, f_bin)
F('stn', 'Drinking fountain', 3.4, 2.0, f_drinking_fountain)
F('stn', 'Pillar box', 1.6, 2.0, f_pillar_box)
F('stn', 'Street clock', 3.2, 5.6, f_street_clock)
F('stn', 'Town MARKET parasol stall', 4.2, 3.6, f_parasol_stall, 'market')
F('stn', 'Tram stop shelter', 6.4, 3.6, f_tram_shelter)
F('stn', 'Town SCHOOL railings and crossing sign', 8.2, 4.4, f_school_railings, 'school')
F('stn', 'Town HOSPITAL cross lamp and sign', 5.0, 4.8, f_hospital_lamp, 'hospital')
F('stn', 'Town square fountain', 5.8, 4.5, f_fountain_square)
F('stn', 'Bandstand', 8.2, 6.0, f_bandstand)
F('stn', 'Street tree with iron guard', 4.2, 6.6, f_street_tree, 'tree')
F('scy', 'Street light', 4.6, 8.4, f_citylight, 'light')
F('scy', 'Traffic light', 2.4, 5.4, f_traffic_light)
F('scy', 'Bus shelter', 5.8, 4.0, f_bus_shelter)
F('scy', 'EV charging post', 3.0, 2.6, f_ev_charger)
F('scy', 'Newsstand kiosk', 4.2, 3.6, f_newsstand)
F('scy', 'Hydrant and bollards', 4.4, 1.3, f_hydrant)
F('scy', 'Bike rack with bikes', 4.2, 1.6, f_bike_rack)
F('scy', 'Park bench and bin', 4.2, 1.5, f_bench_bin)
F('scy', 'City SCHOOL zone sign', 3.8, 4.0, f_school_zone, 'school')
F('scy', 'City MARKET pop-up tent', 5.6, 3.6, f_market_tent, 'market')
F('scy', 'City HOSPITAL sign and ambulance bay', 7.8, 4.4, f_hospital_sign, 'hospital')
F('scy', 'Metro entrance', 4.6, 4.8, f_metro_entrance)
F('scy', 'Planter tree', 4.0, 7.2, f_planter_tree, 'tree')
F('scs', 'Brazier', 1.8, 2.6, f_brazier, 'light')
F('scs', 'Torch post', 1.2, 3.4, f_torch_post, 'light')
F('scs', 'Banner pole', 2.4, 6.1, f_banner_pole)
F('scs', 'Courtyard cistern', 4.4, 3.0, f_cistern)
F('scs', 'Archery target', 4.4, 2.8, f_archery)
F('scs', 'Training dummy', 4.0, 3.0, f_dummy)
F('scs', 'Hitching post', 3.6, 1.5, f_hitching)
F('scs', 'Pillory', 3.4, 2.0, f_pillory)
F('scs', 'Knight statue fountain', 4.2, 4.8, f_knight_fountain)
F('scs', 'Castle MARKET stall', 5.4, 4.2, f_castle_market, 'market')
F('scs', 'Castle INFIRMARY herb garden', 6.4, 4.0, f_infirmary_garden, 'hospital')
F('scs', 'Castle SCHOOL cloister lectern', 5.6, 2.2, f_cloister, 'school')
assert len(FSPECS) == 50, len(FSPECS)


def build(key, night=False):
    sp = next(s for s in FSPECS if s['key'] == key)
    return Furniture(sp['key'], sp, night)


for _s in FSPECS:
    C.FACTORY[_s['key']] = (lambda s=_s: Furniture(s['key'], s))
