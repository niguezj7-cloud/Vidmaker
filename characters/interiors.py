"""Interiors - group 4: a CUTAWAY ROOM for each of the 50 buildings (village, town, city, castle), same scale as the buildings and the people.

    ivil01..ivil12   ivil = village   itwn01..itwn13 = town   icty01..icty13 = city   icas01..icas12 = castle
    ivilNN is the inside of building vilNN (cottage kitchen, barn, windmill, cellar, inn, chapel, smithy, SCHOOL classroom, MARKET shed,
    clinic, ...), itwnNN of twnNN (townhouse in 3 storeys, row of 3 rooms, bakery, church, town hall, SCHOOL, MARKET HALL, HOSPITAL ward ...)
    and so on - every settlement has a HOSPITAL room, a SCHOOL room and a MARKET room.

A front-view cutaway: back wall, floor, ceiling and two cut side walls, windows with a view and a daylight beam, furniture and props standing on
the floor line.  Scale is 19 px/m (= buildings.PXM, 1/10 of humans.PX): put a person in with actor zoom 0.1 (x the room zoom).  Actor.r is half the
full height; the walking line (floor) is 0.55 m above the bottom of the actor: floor_y = actor.y - r*sy + 0.55*PXM*sy.
Night: interiors.build('icty11', night=True) - cool dark room, windows show the night, lamps/fires/candles glow.  Animated: fire and candle flames,
pendulums, wall-clock hands.
"""
import math
import random

import cinema as C
from cinema import Actor, DARK, WHITE
import buildings
from buildings import Building, PXM, _mix, _mul, arc
from buildings import (PLASTER, CREAM, WHITEW, BRICK, BRICK2, STONE, STONED, STONEL, TIMBER, WOOD, WOODD, THATCH, SLATE, TILE, GLASS, RED, GREEN,
                       GOLD, CONC, CONCD)

WOODL = (.74, .56, .36)
FL = 0.55                                    # the floor slab below the walking line
CEIL = 0.35

STYLES = {
    'rustic': dict(mat='plaster', wall=(.90, .83, .68), beams=True, floor=('wood', (.55, .38, .22), (.46, .31, .18)), edge=(.30, .22, .16), dado=None),
    'stone': dict(mat='stone', wall=(.62, .60, .57), beams=True, floor=('tile', (.52, .50, .48), (.44, .42, .41)), edge=(.28, .27, .27), dado=None),
    'castle': dict(mat='stone', wall=(.58, .56, .53), beams=True, floor=('tile', (.50, .49, .48), (.42, .41, .40)), edge=(.24, .23, .24), dado=None),
    'town': dict(mat='plaster', wall=(.86, .80, .66), beams=False, floor=('wood', (.58, .40, .24), (.48, .33, .20)), edge=(.34, .26, .2),
                 dado=(.45, .32, .22), dh=1.0),
    'brick': dict(mat='brick', wall=(.68, .38, .30), beams=False, floor=('wood', (.50, .36, .22), (.42, .30, .18)), edge=(.30, .22, .18), dado=None),
    'parlour': dict(mat='plaster', wall=(.62, .70, .62), beams=False, floor=('wood', (.50, .34, .20), (.42, .28, .17)), edge=(.30, .22, .18),
                    dado=(.92, .90, .84), dh=1.0),
    'modern': dict(mat='plaster', wall=(.93, .92, .88), beams=False, floor=('wood', (.80, .66, .46), (.74, .60, .42)), edge=(.55, .55, .58), dado=None),
    'cool': dict(mat='plaster', wall=(.86, .90, .94), beams=False, floor=('vinyl', (.74, .78, .80), (.70, .74, .76)), edge=(.5, .52, .56), dado=None),
    'clinic': dict(mat='plaster', wall=(.93, .96, .95), beams=False, floor=('vinyl', (.70, .80, .78), (.66, .76, .74)), edge=(.5, .55, .56),
                   dado=(.62, .80, .76), dh=1.1),
    'school': dict(mat='plaster', wall=(.94, .92, .82), beams=False, floor=('wood', (.62, .46, .28), (.52, .38, .22)), edge=(.35, .28, .22),
                   dado=(.38, .55, .48), dh=1.1),
    'church': dict(mat='stone', wall=(.72, .70, .66), beams=False, floor=('tile', (.60, .58, .55), (.50, .48, .46)), edge=(.30, .29, .29), dado=None),
    'marble': dict(mat='plaster', wall=(.90, .86, .76), beams=False, floor=('tile', (.90, .88, .84), (.62, .60, .58)), edge=(.36, .34, .32),
                   dado=(.55, .30, .26), dh=1.3),
    'office': dict(mat='plaster', wall=(.90, .91, .92), beams=False, floor=('vinyl', (.50, .52, .56), (.46, .48, .52)), edge=(.45, .47, .5), dado=None),
    'hall': dict(mat='concrete', wall=(.80, .78, .72), beams=False, floor=('tile', (.70, .66, .60), (.58, .55, .50)), edge=(.4, .38, .36), dado=None),
    'market': dict(mat='plaster', wall=(.88, .82, .68), beams=True, floor=('tile', (.60, .56, .50), (.52, .48, .43)), edge=(.30, .24, .18), dado=None),
    'barn': dict(mat='plank', wall=(.58, .40, .26), beams=True, floor=('wood', (.46, .34, .22), (.40, .29, .19)), edge=(.28, .2, .14), dado=None),
}


class Interior(Building):
    """A cutaway room. spec = dict(label, zone, W, H (inner width/height in metres), fn, p, style)."""
    layer = 'bg'

    def __init__(self, name, spec, night=False):
        self.sp, self.night = spec, night
        self.P, self.W, self.H = PXM, float(spec['W']), float(spec['H'])
        self.mid = (self.H + CEIL - FL) / 2.0
        self.rng = random.Random(name)
        self.flags, self.puffs, self.rots, self.flames, self.pends = [], [], [], [], []
        Actor.__init__(self, name, (self.H + CEIL + FL) * PXM / 2.0, z=1)

    # ---------------------------------------------------------------- the shell
    def shell(self, n, stn, W=None, H=None):
        W, H = W or self.W, H or self.H
        st = STYLES[stn]
        self.wall(n, 0, 0, W, H, st['mat'], st['wall'])
        if st.get('dado'):
            dh = st.get('dh', 1.0)
            self.col(n, st['dado'])
            self.box(n, 0, 0, W, dh)
            self.col(n, _mul(st['dado'], .72))
            self.box(n, 0, dh, W, .09)
            self.col(n, _mul(st['dado'], .85), .6)
            for k in range(int(W / .9)):
                self.box(n, -W / 2.0 + .45 + k * .9, .12, .7, dh - .24) if False else None
        self.col(n, _mul(st['wall'], .72))
        self.box(n, 0, 0, W, .12)
        if st.get('beams'):
            self.col(n, TIMBER)
            self.box(n, 0, H - .3, W, .3)
            kk = max(1, int(W / 2.2))
            for i in range(1, kk):
                x = -W / 2.0 + i * W / kk
                self.tri(n, x - .5, H - .3, x + .5, H - .3, x, H - .9)
        else:
            self.col(n, _mul(st['wall'], .8))
            self.box(n, 0, H - .14, W, .14)
            self.col(n, (1, 1, 1), .25)
            self.box(n, 0, H - .07, W, .04)
        kind, c1, c2 = st['floor']
        self.col(n, c1)
        self.box(n, 0, -FL, W, FL)
        self.col(n, c2, .8)
        if kind == 'wood':
            for i in range(-int(W), int(W) + 1):
                x = i * W / (2.0 * int(W) + 1)
                self.ln(n, [x * .7, 0, x * 1.05, -FL], 1)
            self.ln(n, [-W / 2.0, -FL * .5, W / 2.0, -FL * .5], 1)
        elif kind in ('tile', 'vinyl'):
            k = int(W / .8)
            for r in range(2):
                for i in range(k):
                    if (i + r) % 2 == 0:
                        self.box(n, -W / 2.0 + (i + .5) * W / k, -FL + r * FL / 2.0, W / k, FL / 2.0)
        self.col(n, (0, 0, 0), .18)
        self.box(n, 0, -.05, W, .22)

    def shell_front(self, n, stn, W=None, H=None):
        W, H = W or self.W, H or self.H
        st = STYLES[stn]
        e = st['edge']
        self.col(n, e)
        self.box(n, -W / 2.0 - CEIL / 2.0, -FL, CEIL, H + FL + CEIL)
        self.box(n, W / 2.0 + CEIL / 2.0, -FL, CEIL, H + FL + CEIL)
        self.box(n, 0, H, W + 2 * CEIL, CEIL)
        self.col(n, _mul(e, .7))
        self.box(n, 0, -FL, W + 2 * CEIL, .12)
        self.col(n, _mul(e, 1.35), .5)
        self.box(n, 0, H + CEIL - .06, W + 2 * CEIL, .06)

    def build(self, n):
        self.frame(n)
        self.sp['fn'](self, n, **self.sp['p'])
        n.pop()

    def level(self, n, x0=0.0, y0=0.0):
        n.push()
        n.tr(x0 * self.P, y0 * self.P)

    # ---------------------------------------------------------------- light
    def glow(self, n, x, y, r=2.2):
        if not self.night:
            return
        r *= .55
        top = self.H - .02
        for k, a in ((1.0, .035), (.8, .04), (.6, .05), (.4, .06), (.22, .08)):
            rr = r * k
            yy = min(y, top - rr)
            n.col((1.0, .82, .42), a)
            self.ov(n, x, yy, rr * 2, rr * 2)

    def flame(self, n, x, y, s=1.0, glow=True):
        P = self.P
        n.push()
        T = n.tr(x * P, (y - self.mid) * P)
        S = n.scl(1, 1)
        n.col((1.0, .52, .10))
        n.tri(-.17 * s * P, 0, .17 * s * P, 0, 0, .58 * s * P)
        n.col((1.0, .86, .32))
        n.tri(-.09 * s * P, 0, .09 * s * P, 0, 0, .34 * s * P)
        n.pop()
        self.flames.append((S, self.rng.random() * 6.28))
        if glow:
            self.glow(n, x, y + .3 * s, 2.0 * s)

    def pendulum(self, n, x, y, length, amp=9.0, speed=2.6):
        P = self.P
        n.push()
        n.tr(x * P, (y - self.mid) * P)
        R = n.rot(0)
        self.col(n, (.75, .6, .25))
        n.line([0, 0, 0, -length * P], 2)
        n.ell(0, -length * P, .28 * P, .28 * P)
        n.pop()
        self.pends.append((R, amp, speed))

    def animate(self, t):
        Building.animate(self, t)
        for S, ph in self.flames:
            S.xyz = (1 + .14 * math.sin(t * 11 + ph), 1 + .2 * math.sin(t * 7.3 + ph * 2), 1)
        for R, amp, spd in self.pends:
            R.angle = amp * math.sin(t * spd)

    # ---------------------------------------------------------------- windows with a view
    def iwin(self, n, cx, y, w, h, view='village', curtain=None, shut=None, arch=False, beam=True, bars=False, frame=(.52, .38, .24)):
        self.col(n, frame)
        self.box(n, cx, y - .1, w + .22, h + .2 + (w / 2.0 if arch else 0))
        sky = (.09, .11, .24) if self.night else (.62, .80, .92)
        n.col(sky)
        self.box(n, cx, y, w, h)
        if arch:
            self.poly(n, arc(cx, y + h, w / 2.0, w / 2.0, 0, 180, 10))
        top = y + h
        rr = random.Random(int(cx * 31 + y * 7 + w * 13))
        if self.night:
            n.col((.95, .95, .82))
            self.ov(n, cx - w * .22, top - h * .2, .22, .22)
            n.col((1, 1, 1), .8)
            for _ in range(3):
                self.ov(n, cx + rr.uniform(-w * .4, w * .4), top - rr.uniform(.1, h * .4), .05, .05)
        else:
            n.col((1, 1, 1), .85)
            self.ov(n, cx + w * .12, top - h * .22, w * .32, h * .1)
        gc = (.34, .52, .30) if not self.night else (.08, .16, .14)
        if view in ('village', 'garden', 'castle'):
            n.col(gc)
            self.box(n, cx, y, w, h * .25)
            n.col(_mul(gc, 1.15))
            self.ov(n, cx - w * .2, y + h * .24, w * .7, h * .22) if False else None
            for i in range(2):
                n.col((.28, .46, .26) if not self.night else (.06, .13, .1))
                self.ov(n, cx - w * .25 + i * w * .45, y + h * .32, min(w * .3, .9), min(h * .24, .9))
            n.col((.5, .36, .24) if not self.night else (.1, .08, .06))
            self.box(n, cx - w * .25, y + h * .22, .06, h * .1)
            if view == 'castle':
                n.col((.55, .55, .58) if not self.night else (.12, .12, .16))
                self.box(n, cx + w * .22, y + h * .22, w * .16, h * .34)
                self.tri(n, cx + w * .12, y + h * .56, cx + w * .32, y + h * .56, cx + w * .22, y + h * .75)
            elif view == 'village':
                n.col((.8, .7, .55) if not self.night else (.2, .17, .14))
                self.box(n, cx + w * .22, y + h * .22, w * .22, h * .2)
                n.col((.7, .32, .25) if not self.night else (.16, .09, .08))
                self.tri(n, cx + w * .1, y + h * .42, cx + w * .34, y + h * .42, cx + w * .22, y + h * .58)
        elif view in ('town', 'city'):
            k = 5 if view == 'city' else 4
            for i in range(k):
                bx = cx - w / 2.0 + (i + .5) * w / k
                bh = h * (rr.uniform(.35, .85) if view == 'city' else rr.uniform(.3, .55))
                c = rr.choice([(.55, .6, .68), (.7, .62, .58), (.6, .66, .62)]) if not self.night else (.1, .12, .2)
                n.col(c)
                self.box(n, bx, y, w / k * .86, bh)
                if view == 'town':
                    n.col((.62, .3, .24) if not self.night else (.14, .08, .1))
                    self.tri(n, bx - w / k * .46, y + bh, bx + w / k * .46, y + bh, bx, y + bh + h * .14)
                if self.night:
                    n.col((1, .86, .45))
                    for j in range(int(bh / .45)):
                        if rr.random() < .6:
                            self.box(n, bx + rr.choice([-.12, .12]) * (w / k) * 2, y + .2 + j * .45, .1, .14)
        n.col((1, 1, 1), .16 if not self.night else .07)
        self.poly(n, [cx - w / 2.0, y + h * .35, cx - w / 2.0, y + h, cx - w * .1, y + h, cx - w / 2.0 + w * .2, y + h * .35])
        self.col(n, frame)
        self.ln(n, [cx, y, cx, y + h + (w / 2.0 if arch else 0)], 3)
        if h > 1.0:
            self.ln(n, [cx - w / 2.0, y + h * .5, cx + w / 2.0, y + h * .5], 3)
        if bars:
            n.col((.15, .15, .17))
            for i in range(1, 4):
                self.ln(n, [cx - w / 2.0 + i * w / 4.0, y, cx - w / 2.0 + i * w / 4.0, y + h], 2)
        self.col(n, _mul(frame, .85))
        self.box(n, cx, y - .22, w + .5, .14)
        if shut:
            for s in (-1, 1):
                self.col(n, shut)
                self.box(n, cx + s * (w / 2.0 + .3), y - .05, .55, h + .1)
        if curtain:
            for s in (-1, 1):
                self.col(n, curtain)
                self.poly(n, [cx + s * (w / 2.0 + .25), y + h + .25, cx + s * (w / 2.0 - w * .28), y + h + .25, cx + s * (w / 2.0 - w * .24), y - .1,
                              cx + s * (w / 2.0 + .3), y - .15])
                self.col(n, _mul(curtain, .78), .6)
                for k in range(3):
                    self.ln(n, [cx + s * (w / 2.0 - .05 - k * .15), y + h + .2, cx + s * (w / 2.0 - .04 - k * .15), y - .1], 1)
            self.col(n, (.35, .25, .15))
            self.box(n, cx, y + h + .28, w + .9, .07)
        if beam and not self.night:
            n.col((1.0, .96, .8), .10)
            self.poly(n, [cx - w / 2.0, y, cx + w / 2.0, y, cx + w / 2.0 + w * .9, -.0, cx - w / 2.0 + w * .9, -.0])
            n.col((1.0, .96, .8), .07)
            self.poly(n, [cx - w / 2.0, y, cx + w / 2.0, y, cx + w / 2.0 + w * 1.1, -FL, cx - w / 2.0 + w * 1.1, -FL])

    # ---------------------------------------------------------------- furniture
    def sh(self, n, x, w):
        n.col((0, 0, 0), .16)
        self.ov(n, x, .02, w, .16)

    def table(self, n, x, w=1.6, h=.78, c=WOOD):
        self.sh(n, x, w)
        self.col(n, _mul(c, .8))
        for s in (-1, 1):
            self.box(n, x + s * (w / 2.0 - .1), 0, .09, h)
        self.box(n, x, h - .18, w - .2, .1)
        self.col(n, c)
        self.box(n, x, h - .07, w, .07)
        self.col(n, (1, 1, 1), .12)
        self.box(n, x, h - .03, w, .02)

    def stool(self, n, x, h=.48, c=WOODD):
        self.sh(n, x, .45)
        self.col(n, c)
        for s in (-1, 1):
            self.box(n, x + s * .16, 0, .06, h)
        self.box(n, x, h - .06, .42, .06)

    def chair(self, n, x, flip=1, c=WOOD, h=.92, seat=.46):
        self.sh(n, x, .5)
        self.col(n, _mul(c, .8))
        for s in (-1, 1):
            self.box(n, x + s * .2, 0, .05, seat)
        self.col(n, c)
        self.box(n, x, seat - .05, .46, .06)
        self.box(n, x - flip * .21, seat, .05, h - seat)
        self.box(n, x - flip * .21, h - .12, .05, .1)
        self.col(n, _mul(c, 1.1))
        self.box(n, x - flip * .21, h - .08, .12, .08)

    def bench(self, n, x, w=1.6, h=.46, c=WOOD):
        self.sh(n, x, w)
        self.col(n, _mul(c, .8))
        for s in (-1, 1):
            self.box(n, x + s * (w / 2.0 - .12), 0, .08, h)
        self.col(n, c)
        self.box(n, x, h - .07, w, .07)

    def armchair(self, n, x, flip=1, c=(.62, .22, .22)):
        self.sh(n, x, 1.0)
        self.col(n, _mul(c, .8))
        self.box(n, x, .08, .9, .5)
        self.col(n, c)
        self.box(n, x - flip * .3, .25, .3, .75)
        self.box(n, x, .3, .8, .22)
        for s in (-1, 1):
            self.box(n, x + s * .42, .2, .16, .52)
        self.col(n, (.25, .17, .1))
        for s in (-1, 1):
            self.box(n, x + s * .4, 0, .06, .1)

    def sofa(self, n, x, w=2.0, c=(.35, .45, .58)):
        self.sh(n, x, w)
        self.col(n, _mul(c, .8))
        self.box(n, x, .08, w, .5)
        self.col(n, c)
        self.box(n, x, .5, w - .3, .55)
        for s in (-1, 1):
            self.box(n, x + s * (w / 2.0 - .12), .08, .24, .62)
        self.col(n, _mul(c, 1.12))
        for i in (-1, 1):
            self.box(n, x + i * (w - .5) / 4.0, .5, (w - .5) / 2.0 - .04, .26)
        self.col(n, (.25, .2, .15))
        for s in (-1, 1):
            self.box(n, x + s * (w / 2.0 - .1), 0, .07, .09)

    def bed_rustic(self, n, x, w=2.0, quilt=(.62, .3, .3), flip=1):
        self.sh(n, x, w)
        self.col(n, WOODD)
        self.box(n, x - flip * (w / 2.0 - .05), 0, .1, 1.0)
        self.box(n, x + flip * (w / 2.0 - .05), 0, .1, .6)
        self.box(n, x, .22, w, .24)
        self.col(n, (.95, .93, .88))
        self.box(n, x, .46, w - .15, .14)
        self.ov(n, x - flip * (w / 2.0 - .4), .66, .62, .26)
        self.col(n, quilt)
        self.box(n, x + flip * .25, .46, w * .68, .2)
        self.col(n, _mul(quilt, .8), .7)
        for k in range(4):
            self.box(n, x + flip * (.0 + k * .32) - .1, .46, .14, .2)

    def bunk(self, n, x, w=2.0, c1=(.55, .3, .3), c2=(.3, .4, .55)):
        self.sh(n, x, w)
        self.col(n, WOODD)
        for s in (-1, 1):
            self.box(n, x + s * (w / 2.0 - .05), 0, .1, 1.9)
        for y, c in ((.3, c1), (1.2, c2)):
            self.box(n, x, y, w, .1)
            self.col(n, (.92, .9, .85))
            self.box(n, x, y + .1, w - .12, .12)
            self.col(n, c)
            self.box(n, x + .2, y + .1, w * .66, .18)
            self.col(n, (.95, .93, .88))
            self.ov(n, x - w / 2.0 + .4, y + .3, .5, .2)
            self.col(n, WOODD)
        self.ln(n, [x + w / 2.0 - .1, .3, x + w / 2.0 - .1, 1.2], 3)

    def hospital_bed(self, n, x, w=2.1, flip=1, patient=True, blanket=(.45, .66, .80), raise_head=False):
        self.sh(n, x, w)
        self.col(n, (.7, .72, .76))
        for s in (-1, 1):
            self.box(n, x + s * (w / 2.0 - .06), .0, .05, .35)
            self.ov(n, x + s * (w / 2.0 - .1), .08, .16, .16)
        self.box(n, x, .3, w, .1)
        self.col(n, (.95, .95, .95))
        self.box(n, x, .4, w - .06, .2)
        h0 = x - flip * (w / 2.0 - .02)
        self.col(n, (.62, .66, .7))
        self.box(n, h0, .3, .06, .95)
        self.box(n, x + flip * (w / 2.0 - .02), .3, .06, .7)
        self.col(n, (.98, .98, .98))
        self.ov(n, x - flip * (w / 2.0 - .42), .72, .58, .24)
        if patient:
            self.col(n, (.93, .76, .62))
            self.ov(n, x - flip * (w / 2.0 - .42), .83, .26, .28)
            self.col(n, (.45, .35, .3))
            self.ov(n, x - flip * (w / 2.0 - .42), .93, .27, .14)
            self.col(n, blanket)
            self.box(n, x + flip * .3, .58, w * .66, .2)
            self.ov(n, x + flip * .15, .78, w * .3, .22)
        else:
            self.col(n, blanket)
            self.box(n, x + flip * .15, .58, w * .72, .1)
        self.col(n, (.7, .74, .78))
        self.ln(n, [x - .8, .75, x + .85, .75], 2)

    def iv_stand(self, n, x, h=1.9):
        self.sh(n, x, .6)
        self.col(n, (.72, .74, .78))
        self.box(n, x, .0, .05, h)
        self.ln(n, [x - .3, .05, x + .3, .05], 3)
        self.ln(n, [x - .22, h, x + .22, h], 2)
        self.col(n, (.86, .94, 1.0))
        self.ov(n, x - .18, h - .22, .2, .32)
        self.ov(n, x + .2, h - .22, .2, .32)
        self.col(n, (.7, .74, .8))
        self.ln(n, [x - .18, h - .4, x, 1.2, x + .3, .85], 1)

    def monitor_ecg(self, n, x, y, w=.7):
        self.col(n, (.2, .2, .22))
        self.box(n, x, y, w, w * .72)
        self.col(n, (.05, .12, .08))
        self.box(n, x, y + .05, w - .1, w * .72 - .1)
        n.col((.3, 1.0, .5))
        pts = [x - w * .4, y + w * .36, x - w * .2, y + w * .36, x - w * .12, y + w * .55, x - w * .05, y + w * .18, x + w * .04, y + w * .4,
               x + w * .15, y + w * .36, x + w * .4, y + w * .36]
        self.ln(n, pts, 2)

    def screen_partition(self, n, x, w=1.6, h=1.7, c=(.65, .8, .88)):
        self.col(n, (.7, .72, .76))
        self.box(n, x, 2.1, w, .05)
        self.col(n, c)
        k = int(w / .35)
        for i in range(k):
            self.box(n, x - w / 2.0 + (i + .5) * w / k, .3, w / k - .03, h + .0)
        self.col(n, _mul(c, .8), .6)
        for i in range(k):
            self.ln(n, [x - w / 2.0 + (i + .5) * w / k, .3, x - w / 2.0 + (i + .5) * w / k, h + .3], 1)

    def med_cabinet(self, n, x, w=.9, h=1.7):
        self.sh(n, x, w)
        self.col(n, (.92, .94, .95))
        self.box(n, x, 0, w, h)
        self.col(n, (.7, .74, .78))
        self.ln(n, [x, 0, x, h], 1)
        self.box(n, x, h * .5, w, .03)
        self.col(n, (.5, .55, .6))
        self.box(n, x - .08, h * .45, .03, .2)
        self.box(n, x + .08, h * .45, .03, .2)
        self.cross(n, x, h * .78, .32)

    def tv(self, n, x, y, w=1.1):
        self.col(n, (.1, .1, .12))
        self.box(n, x, y, w, w * .56)
        n.col((.2, .3, .45) if not self.night else (.5, .62, .8))
        self.box(n, x, y + .04, w - .08, w * .56 - .08)
        self.col(n, (.15, .15, .17))
        self.box(n, x, y - .05, .3, .05)

    def desk(self, n, x, w=1.5, c=WOOD):
        self.table(n, x, w, .75, c)
        self.col(n, _mul(c, .85))
        self.box(n, x + w / 2.0 - .42, .1, .4, .58)
        self.col(n, _mul(c, .6))
        for k in range(3):
            self.box(n, x + w / 2.0 - .42, .16 + k * .18, .32, .02)

    def computer(self, n, x, y, flip=1):
        self.col(n, (.15, .15, .17))
        self.box(n, x, y + .08, .44, .3)
        self.box(n, x, y, .1, .1)
        n.col((.42, .62, .85) if not self.night else (.7, .85, 1.0))
        self.box(n, x, y + .11, .38, .24)
        self.col(n, (.25, .25, .28))
        self.box(n, x + flip * .05, y, .34, .03)

    def office_chair(self, n, x, c=(.2, .22, .26)):
        self.sh(n, x, .6)
        self.col(n, (.3, .3, .34))
        self.box(n, x, .1, .05, .35)
        self.ln(n, [x - .28, .06, x + .28, .06], 3)
        self.col(n, c)
        self.box(n, x, .45, .5, .1)
        self.box(n, x, .55, .44, .5)

    def bookshelf(self, n, x, w=1.2, h=2.0, rows=5, c=WOODD):
        self.sh(n, x, w)
        self.col(n, c)
        self.box(n, x, 0, w, h)
        self.col(n, _mul(c, .55))
        self.box(n, x, .08, w - .14, h - .16)
        rr = random.Random(int(x * 10 + w * 3))
        for r in range(rows):
            y = .12 + r * (h - .2) / rows
            xx = x - w / 2.0 + .1
            while xx < x + w / 2.0 - .16:
                bw = rr.uniform(.06, .13)
                bh = rr.uniform(.22, .34) * (h / 2.0) / (rows * .15 + .8) * .8
                self.col(n, rr.choice([(.62, .22, .2), (.2, .3, .55), (.3, .5, .3), (.7, .55, .25), (.45, .3, .5), (.8, .75, .65)]))
                self.box(n, xx + bw / 2, y + .02, bw, min(bh, (h - .2) / rows - .06))
                xx += bw + .005
            self.col(n, c)
            self.box(n, x, y, w - .1, .04)

    def shelf_wall(self, n, x, y, w=1.4, items='jars'):
        self.col(n, WOODD)
        self.box(n, x, y, w, .06)
        for s in (-1, 1):
            self.ln(n, [x + s * (w / 2.0 - .15), y, x + s * (w / 2.0 - .15), y - .25], 2)
        rr = random.Random(int(x * 13 + y * 7))
        k = int(w / .22)
        for i in range(k):
            xx = x - w / 2.0 + .14 + i * (w - .28) / max(1, k - 1)
            if items == 'jars':
                self.col(n, rr.choice([(.8, .55, .2), (.6, .75, .4), (.75, .3, .3), (.85, .85, .7)]))
                self.box(n, xx, y + .06, .13, .22)
                self.col(n, _mul(WOODD, 1.2))
                self.box(n, xx, y + .28, .14, .04)
            elif items == 'crockery':
                self.col(n, rr.choice([(.9, .9, .88), (.35, .5, .7), (.8, .45, .3)]))
                self.ov(n, xx, y + .16, .2, .2) if i % 2 else self.box(n, xx, y + .06, .16, .18)
            elif items == 'books':
                self.col(n, rr.choice([(.62, .22, .2), (.2, .3, .55), (.3, .5, .3), (.7, .55, .25)]))
                self.box(n, xx, y + .06, .1, rr.uniform(.2, .32))
            elif items == 'bottles':
                self.col(n, rr.choice([(.3, .55, .35), (.5, .3, .2), (.8, .75, .5)]))
                self.box(n, xx, y + .06, .1, .26)
                self.box(n, xx, y + .3, .04, .1)

    def dresser(self, n, x, w=1.4, h=1.9, c=WOOD):
        self.sh(n, x, w)
        self.col(n, c)
        self.box(n, x, 0, w, h * .5)
        self.col(n, _mul(c, .75))
        self.box(n, x, h * .5, w - .1, h * .5 - .0)
        self.col(n, _mul(c, 1.1))
        self.box(n, x, h * .5 - .05, w + .06, .06)
        self.col(n, _mul(c, .55))
        self.ln(n, [x, 0, x, h * .5], 1)
        for s in (-1, 1):
            self.box(n, x + s * .12, h * .25, .04, .12)
        self.shelf_wall(n, x, h * .73, w - .2, 'crockery')
        self.shelf_wall(n, x, h * .5 + .08, w - .2, 'crockery')

    def wardrobe(self, n, x, w=1.2, h=2.1, c=WOODD):
        self.sh(n, x, w)
        self.col(n, c)
        self.box(n, x, 0, w, h)
        self.col(n, _mul(c, 1.18))
        self.box(n, x, h, w + .1, .08)
        self.col(n, _mul(c, .7))
        self.ln(n, [x, .05, x, h - .05], 2)
        for s in (-1, 1):
            self.box(n, x + s * .5 * w * .4, h * .5, .12, .04) if False else self.box(n, x + s * .1, h * .5, .04, .16)

    def chest(self, n, x, w=.95, h=.5, c=WOODD):
        self.sh(n, x, w)
        self.col(n, c)
        self.box(n, x, 0, w, h)
        self.poly(n, arc(x, h, w / 2.0, .12, 0, 180, 8))
        self.col(n, (.3, .3, .32))
        self.box(n, x - w * .3, 0, .06, h)
        self.box(n, x + w * .3, 0, .06, h)
        self.col(n, GOLD)
        self.box(n, x, h - .14, .1, .12)

    def counter(self, n, x, w=2.0, h=1.05, c=WOOD, top=None):
        self.sh(n, x, w)
        self.col(n, _mul(c, .85))
        self.box(n, x, 0, w, h - .06)
        self.col(n, _mul(c, .6), .6)
        k = max(2, int(w / .6))
        for i in range(k):
            self.box(n, x - w / 2.0 + (i + .5) * w / k, .1, w / k - .1, h - .26)
        self.col(n, top or _mul(c, 1.15))
        self.box(n, x, h - .08, w + .12, .09)

    def sack(self, n, x, s=1.0, c=(.82, .74, .56)):
        self.col(n, c)
        self.ov(n, x, .3 * s, .56 * s, .6 * s)
        self.col(n, _mul(c, .82))
        self.box(n, x, .5 * s, .2 * s, .12 * s)
        self.col(n, _mul(c, .88), .6)
        self.ln(n, [x - .1 * s, .15 * s, x - .06 * s, .5 * s], 1)

    def hay(self, n, x, w=2.0, h=1.0):
        self.col(n, (.86, .74, .32))
        self.poly(n, [x - w / 2.0, 0, x + w / 2.0, 0, x + w * .3, h * .7, x, h, x - w * .3, h * .75])
        self.col(n, (.7, .58, .22), .8)
        rr = random.Random(int(x * 7 + w))
        for _ in range(14):
            xx = x + rr.uniform(-w * .4, w * .4)
            self.ln(n, [xx, rr.uniform(.05, h * .5), xx + rr.uniform(-.2, .2), rr.uniform(h * .5, h * .9)], 1)

    def bale(self, n, x, y=0, w=.9, h=.5):
        self.col(n, (.84, .72, .3))
        self.box(n, x, y, w, h)
        self.col(n, (.55, .42, .2))
        self.box(n, x - w * .25, y, .04, h)
        self.box(n, x + w * .25, y, .04, h)

    # ---------------------------------------------------------------- fire, light, hanging things
    def fireplace(self, n, x, w=1.9, h=1.55, stone=STONE, up=2.6, fire=True, pot=False):
        self.sh(n, x, w)
        self.wall(n, x, 0, w, h, 'stone', stone)
        self.wall(n, x, h, w * .8, up, 'stone', _mul(stone, .94)) if up else None
        self.col(n, (.07, .05, .05))
        self.box(n, x, .0, w * .62, h * .72)
        self.poly(n, arc(x, h * .72, w * .31, h * .16, 0, 180, 10))
        self.col(n, _mul(stone, .8))
        self.box(n, x, h, w + .2, .14)
        if fire:
            self.col(n, (.35, .22, .12))
            self.ov(n, x - .22, .08, .5, .13)
            self.ov(n, x + .2, .09, .5, .13)
            self.flame(n, x - .12, .1, 1.5)
            self.flame(n, x + .14, .1, 1.2)
        if pot:
            self.col(n, (.2, .2, .22))
            self.ln(n, [x, h * .78, x, h * .52], 2)
            self.ov(n, x, h * .42, .5, .38)
            self.box(n, x, h * .5, .5, .04)

    def stove(self, n, x, w=.8, h=1.0, pipe=True, H=2.6):
        self.sh(n, x, w)
        self.col(n, (.16, .16, .18))
        self.box(n, x, .12, w, h - .12)
        for s in (-1, 1):
            self.box(n, x + s * (w / 2.0 - .08), 0, .06, .14)
        self.col(n, (.3, .3, .34))
        self.box(n, x, h, w + .06, .06)
        self.col(n, (.05, .05, .06))
        self.box(n, x, .3, w * .5, .35)
        n.col((1.0, .55, .15))
        self.box(n, x, .33, w * .42, .08)
        if pipe:
            self.col(n, (.2, .2, .22))
            self.box(n, x + .1, h, .12, H - h)
        self.glow(n, x, .5, 1.6)

    def oven(self, n, x, w=1.9, h=1.6):
        self.sh(n, x, w)
        self.wall(n, x, 0, w, h * .5, 'brick', (.7, .4, .3))
        self.col(n, (.7, .4, .3))
        self.poly(n, arc(x, h * .5, w / 2.0, h * .5, 0, 180, 14))
        self.col(n, _mul((.7, .4, .3), .7), .5)
        for k in range(1, 4):
            self.ln(n, [x - w / 2.0 * (1 - k * .2), h * .5 + (h * .5) * math.sin(math.acos(max(0, 1 - k * .2))) * 0 + 0, x, h * .5 + h * .5 * .2 * k], 1) if False else None
        self.col(n, (.06, .04, .04))
        self.box(n, x, .15, w * .55, h * .36)
        self.poly(n, arc(x, .15 + h * .36, w * .275, h * .2, 0, 180, 10))
        self.flame(n, x - .15, .2, 1.5)
        self.flame(n, x + .2, .2, 1.2)
        self.col(n, (.3, .3, .32))
        self.box(n, x, .12, w * .6, .05)

    def forge(self, n, x, w=2.0):
        self.sh(n, x, w)
        self.wall(n, x, 0, w, .95, 'stone', STONED)
        self.col(n, (.1, .07, .06))
        self.box(n, x, .95, w - .3, .1)
        n.col((1.0, .45, .1))
        self.ov(n, x, 1.0, w * .7, .2)
        n.col((1.0, .8, .3))
        self.ov(n, x, 1.02, w * .4, .1)
        self.glow(n, x, 1.1, 2.4)
        self.wall(n, x, 1.1, w * .55, 1.5, 'stone', STONED)
        self.col(n, (.18, .16, .15))
        self.poly(n, [x - w * .7, 1.7, x + w * .7, 1.7, x + w * .28, 2.8, x - w * .28, 2.8])
        self.col(n, WOODD)
        self.box(n, x + w * .62, .5, .7, .4)
        self.col(n, (.45, .3, .2))
        self.poly(n, [x + w * .62 - .35, .9, x + w * .62 + .35, .9, x + w * .62 + .1, 1.3, x + w * .62 - .1, 1.3])

    def anvil(self, n, x):
        self.sh(n, x, .8)
        self.col(n, WOODD)
        self.box(n, x, 0, .5, .5)
        self.col(n, (.25, .26, .3))
        self.box(n, x, .5, .3, .12)
        self.poly(n, [x - .4, .62, x + .4, .62, x + .3, .8, x - .5, .8])
        self.col(n, (.45, .46, .5), .6)
        self.box(n, x, .78, .8, .03)

    def torch(self, n, x, y):
        self.col(n, (.25, .22, .2))
        self.box(n, x, y - .3, .08, .45)
        self.ln(n, [x - .12, y, x + .12, y], 2)
        self.flame(n, x, y + .02, 1.0)

    def candle(self, n, x, y, h=.3):
        self.col(n, (.95, .92, .82))
        self.box(n, x, y, .07, h)
        self.flame(n, x, y + h, .45)

    def candelabra(self, n, x, y):
        self.col(n, GOLD)
        self.box(n, x, y, .08, .5)
        self.box(n, x, y, .3, .05)
        self.ln(n, [x - .26, y + .42, x - .26, y + .3, x, y + .22, x + .26, y + .3, x + .26, y + .42], 2)
        for dx in (-.26, 0, .26):
            self.candle(n, x + dx, y + (.5 if dx == 0 else .42), .22)

    def chandelier(self, n, x, y, r=.9, bulbs=6):
        self.col(n, (.25, .22, .2))
        self.ln(n, [x, y, x, y + 1.0], 2) if y + 1.0 <= self.H + .1 else None
        self.col(n, GOLD)
        self.ln(n, [x - r, y, x - r * .5, y - .22, x + r * .5, y - .22, x + r, y], 3)
        self.ov(n, x, y - .22, r * 1.1, .12)
        for i in range(bulbs):
            xx = x - r + (i + .5) * 2 * r / bulbs
            self.candle(n, xx, y - .02 + (.1 if 0 < i < bulbs - 1 else 0), .2)

    def lamp_pendant(self, n, x, y, c=(.95, .9, .75)):
        self.col(n, (.3, .3, .32))
        self.ln(n, [x, y, x, self.H], 1)
        self.col(n, c)
        self.poly(n, [x - .3, y, x + .3, y, x + .14, y + .22, x - .14, y + .22])
        n.col((1, .95, .7) if self.night else (1, 1, .9))
        self.box(n, x, y - .03, .3, .04)
        self.glow(n, x, y - .2, 2.6)

    def lamp_floor(self, n, x, h=1.5, c=(.95, .88, .7)):
        self.sh(n, x, .4)
        self.col(n, (.25, .25, .28))
        self.box(n, x, 0, .04, h - .3)
        self.box(n, x, 0, .3, .04)
        self.col(n, c)
        self.poly(n, [x - .22, h - .35, x + .22, h - .35, x + .14, h, x - .14, h])
        self.glow(n, x, h - .2, 2.2)

    def lamp_table(self, n, x, y, c=(.95, .88, .7)):
        self.col(n, (.35, .3, .3))
        self.box(n, x, y, .07, .2)
        self.col(n, c)
        self.poly(n, [x - .14, y + .18, x + .14, y + .18, x + .09, y + .4, x - .09, y + .4])
        self.glow(n, x, y + .3, 1.5)

    def ceiling_lights(self, n, x0, x1, y=None, k=4):
        y = (y or self.H) - .06
        for i in range(k):
            x = x0 + (i + .5) * (x1 - x0) / k
            n.col((.98, .98, .95) if not self.night else (1, .96, .8))
            self.box(n, x, y, .9, .06)
            self.glow(n, x, y - .4, 1.7)

    def hang_pans(self, n, x, y, k=3):
        self.col(n, (.3, .3, .32))
        self.ln(n, [x - .6, y, x + .6, y], 2)
        for i in range(k):
            xx = x - .4 + i * .4
            self.col(n, (.5, .5, .54) if i % 2 else (.7, .45, .25))
            self.ln(n, [xx, y, xx, y - .22], 1)
            self.ov(n, xx, y - .38, .3, .3)

    def hang_herbs(self, n, x, y, k=5, c=(.45, .6, .32)):
        self.col(n, WOODD)
        self.ln(n, [x - k * .12, y, x + k * .12, y], 2)
        for i in range(k):
            xx = x - (k - 1) * .12 + i * .24
            self.col(n, c if i % 2 else _mul(c, .85))
            self.poly(n, [xx - .07, y - .05, xx + .07, y - .05, xx + .04, y - .4, xx - .04, y - .4])

    def hang_food(self, n, x, y, kind='ham'):
        self.col(n, (.25, .2, .15))
        self.ln(n, [x, y, x, y - .25], 1)
        if kind == 'ham':
            self.col(n, (.62, .3, .25))
            self.ov(n, x, y - .5, .34, .5)
        elif kind == 'sausage':
            self.col(n, (.55, .3, .2))
            for i in range(3):
                self.ov(n, x, y - .35 - i * .18, .14, .22)
        elif kind == 'garlic':
            self.col(n, (.95, .93, .85))
            for i in range(3):
                self.ov(n, x + (i - 1) * .1, y - .4 - (i % 2) * .1, .14, .16)
        elif kind == 'basket':
            self.col(n, (.7, .55, .3))
            self.poly(n, [x - .22, y - .35, x + .22, y - .35, x + .16, y - .6, x - .16, y - .6])

    def painting(self, n, x, y, w=.9, h=.7, c=(.4, .55, .45), frame=GOLD):
        self.col(n, frame)
        self.box(n, x, y, w + .12, h + .12)
        self.col(n, c)
        self.box(n, x, y + .06, w, h)
        self.col(n, _mul(c, 1.3))
        self.ov(n, x - w * .15, y + h * .6, w * .4, h * .3)
        self.col(n, _mul(c, .7))
        self.tri(n, x - w * .5, y + .06, x + w * .1, y + .06, x - w * .2, y + h * .5)

    def mirror(self, n, x, y, w=.7, h=1.0):
        self.col(n, GOLD)
        self.box(n, x, y, w + .12, h + .12)
        self.col(n, (.78, .88, .94))
        self.box(n, x, y + .06, w, h)
        self.col(n, (1, 1, 1), .3)
        self.poly(n, [x - w / 2.0, y + h * .3, x - w / 2.0, y + h + .06, x, y + h + .06, x - w / 2.0 + w * .3, y + h * .3])

    def map_wall(self, n, x, y, w=1.2, h=.8):
        self.col(n, (.9, .84, .66))
        self.box(n, x, y, w, h)
        self.col(n, (.5, .66, .4))
        self.ov(n, x - w * .15, y + h * .5, w * .4, h * .4)
        self.col(n, (.55, .72, .85))
        self.ov(n, x + w * .2, y + h * .35, w * .3, h * .3)
        self.col(n, (.5, .35, .2))
        self.ln(n, [x - w * .45, y + h * .15, x - w * .1, y + h * .3, x + w * .3, y + h * .2], 1)
        self.box(n, x, y - .04, w + .1, .05)
        self.box(n, x, y + h, w + .1, .05)

    def globe(self, n, x, y=0.0, on_floor=False):
        if on_floor:
            self.col(n, WOODD)
            self.box(n, x, 0, .05, .7)
            self.ln(n, [x - .22, 0, x + .22, 0], 3)
            y = .7
        self.col(n, (.45, .66, .85))
        self.ov(n, x, y + .24, .44, .44)
        self.col(n, (.5, .66, .4))
        self.ov(n, x - .06, y + .26, .16, .22)
        self.ov(n, x + .1, y + .18, .12, .14)
        self.col(n, WOODD)
        self.ln(n, arc(x, y + .24, .26, .26, 40, 140, 8), 2)

    def blackboard(self, n, x, y, w=2.6, h=1.1, c=(.14, .26, .2), text=True):
        self.col(n, WOODD)
        self.box(n, x, y - .06, w + .14, h + .12)
        self.col(n, c)
        self.box(n, x, y, w, h)
        if text:
            n.col((.95, .95, .92), .8)
            rr = random.Random(int(x * 5 + w))
            for r in range(3):
                yy = y + h - .25 - r * .26
                xx = x - w / 2.0 + .2
                pts = []
                while xx < x - w / 2.0 + rr.uniform(w * .4, w * .85):
                    pts += [xx, yy + rr.uniform(-.04, .06)]
                    xx += .09
                if len(pts) >= 4:
                    self.ln(n, pts, 1)
        self.col(n, WOODD)
        self.box(n, x, y - .1, w, .05)
        self.col(n, WHITEW)
        self.box(n, x - w * .3, y - .06, .1, .03)

    def whiteboard(self, n, x, y, w=2.6, h=1.1):
        self.col(n, (.6, .62, .66))
        self.box(n, x, y - .05, w + .1, h + .1)
        self.col(n, (.97, .97, .96))
        self.box(n, x, y, w, h)
        for i, c in enumerate(((.2, .4, .8), (.8, .25, .25), (.2, .6, .3))):
            n.col(c, .9)
            self.ln(n, [x - w * .4, y + h - .2 - i * .28, x - w * .4 + (.8 + i * .3), y + h - .2 - i * .28 + (.05 if i % 2 else -.04)], 2)

    def wall_clock(self, n, x, y, r=.28):
        self.clock(n, x, y, r)

    def grandfather(self, n, x, h=2.1, c=(.4, .26, .16)):
        self.sh(n, x, .7)
        self.col(n, c)
        self.box(n, x, 0, .6, h)
        self.col(n, _mul(c, 1.2))
        self.box(n, x, h, .7, .1)
        self.col(n, (.98, .96, .88))
        self.ov(n, x, h - .35, .42, .42)
        self.col(n, (.2, .2, .22))
        self.ln(n, [x, h - .35, x, h - .15], 2)
        self.ln(n, [x, h - .35, x + .12, h - .4], 2)
        self.col(n, _mul(c, .7))
        self.box(n, x, .35, .38, 1.1)
        self.pendulum(n, x, 1.35, .85, 6, 3.1)

    def plant(self, n, x, h=1.0, c=(.3, .55, .3)):
        self.col(n, (.7, .4, .3))
        self.poly(n, [x - .18, .32, x + .18, .32, x + .13, 0, x - .13, 0])
        for i in range(5):
            a = math.radians(30 + i * 30)
            self.col(n, _mul(c, .85 + (i % 2) * .25))
            self.ov(n, x + math.cos(a) * .22, .38 + h * .45 + math.sin(a) * h * .3, .26, h * .5)

    def rug(self, n, x, w=2.4, c=(.6, .22, .22)):
        self.col(n, c)
        self.box(n, x, -FL + .05, w, .4)
        self.col(n, _mix(c, (1, 1, 1), .5), .8)
        self.box(n, x, -FL + .12, w - .3, .26)
        self.col(n, c)
        self.box(n, x, -FL + .16, w - .6, .18)
        self.col(n, GOLD, .7)
        for k in range(int(w / .5)):
            self.ov(n, x - w / 2.0 + .35 + k * .5, -FL + .25, .16, .1)

    def runner(self, n, x0, x1, c=(.7, .14, .16)):
        self.col(n, c)
        self.poly(n, [x0, -.03, x1, -.03, x1 + .5, -FL + .02, x0 - .5, -FL + .02])
        self.col(n, GOLD)
        self.ln(n, [x0 - .08, -.04, x0 - .5, -FL + .03], 2)
        self.ln(n, [x1 + .08, -.04, x1 + .5, -FL + .03], 2)

    def column(self, n, x, h=None, w=.55, c=(.88, .86, .8)):
        h = h or self.H
        self.col(n, c)
        self.box(n, x, .0, w, h)
        self.col(n, _mul(c, .78), .5)
        for k in (-1, 0, 1):
            self.ln(n, [x + k * w * .27, .2, x + k * w * .27, h - .2], 1)
        self.col(n, _mul(c, 1.05))
        self.box(n, x, 0, w + .22, .22)
        self.box(n, x, h - .3, w + .26, .3)

    def stairs(self, n, x0, x1, h, up_right=True, rail=True, c=WOOD):
        k = max(4, int(h / .2))
        sw = (x1 - x0) / float(k)
        for i in range(k):
            xx = x0 + i * sw if up_right else x1 - (i + 1) * sw
            self.col(n, _mul(c, .8 + .2 * (i % 2)))
            self.box(n, xx + sw / 2.0, 0, sw, (i + 1) * h / k)
        if rail:
            self.col(n, WOODD)
            if up_right:
                self.ln(n, [x0, 1.0, x1, h + 1.0], 3)
                for i in range(0, k, 2):
                    xx = x0 + i * sw
                    self.ln(n, [xx, i * h / k, xx, i * h / k + 1.0], 1)
            else:
                self.ln(n, [x1, 1.0, x0, h + 1.0], 3)
                for i in range(0, k, 2):
                    xx = x1 - i * sw
                    self.ln(n, [xx, i * h / k, xx, i * h / k + 1.0], 1)

    def ladder(self, n, x, h, c=WOODD):
        self.col(n, c)
        for s in (-1, 1):
            self.box(n, x + s * .2, 0, .06, h)
        for i in range(int(h / .3)):
            self.box(n, x, .2 + i * .3, .4, .04)

    def loft(self, n, x0, x1, y, th=.2):
        self.col(n, WOODD)
        self.box(n, (x0 + x1) / 2.0, y, x1 - x0, th)
        for xx in (x0 + .2, x1 - .2):
            self.box(n, xx, 0, .18, y)

    def barrel_stack(self, n, x, k=2):
        for i in range(k):
            self.barrel(n, x + i * .8, 0, .8, 1.0)
        if k > 1:
            self.barrel(n, x + .4, 1.0, .8, 1.0)

    def pew(self, n, x, w=2.6, c=WOODD):
        self.sh(n, x, w)
        self.col(n, _mul(c, .75))
        for s in (-1, 1):
            self.box(n, x + s * (w / 2.0 - .06), 0, .1, .95)
        self.col(n, c)
        self.box(n, x, .42, w, .07)
        self.box(n, x, .0, w - .2, .12)
        self.box(n, x, .86, w, .09)
        for i in range(int(w / .3)):
            self.box(n, x - w / 2.0 + .2 + i * .3, .5, .07, .36)

    def altar(self, n, x, w=1.8, c=(.95, .94, .9)):
        self.col(n, STONEL)
        self.box(n, x, 0, w, .12)
        self.box(n, x, .12, w - .2, .82)
        self.col(n, c)
        self.box(n, x, .55, w - .1, .5)
        self.col(n, (.6, .12, .16))
        self.box(n, x, .95, w + .1, .1)
        self.col(n, GOLD)
        self.box(n, x, 1.05, .08, .5)
        self.box(n, x, 1.32, .3, .07)
        self.candle(n, x - .6, 1.05, .35)
        self.candle(n, x + .6, 1.05, .35)

    def throne(self, n, x, c=(.6, .12, .16)):
        self.sh(n, x, 1.4)
        self.col(n, GOLD)
        self.box(n, x, .0, 1.0, .5)
        self.box(n, x, .5, .9, 1.9)
        self.poly(n, [x - .45, 2.4, x + .45, 2.4, x + .25, 2.9, x - .25, 2.9])
        self.col(n, c)
        self.box(n, x, .5, .7, .18)
        self.box(n, x, .7, .66, 1.5)
        for s in (-1, 1):
            self.col(n, GOLD)
            self.box(n, x + s * .55, .5, .1, .5)
            self.box(n, x + s * .55, .3, .1, .3)

    def weapon_rack(self, n, x, w=1.6):
        self.col(n, WOODD)
        self.box(n, x, .9, w, .08)
        self.box(n, x, .2, w, .08)
        for s in (-1, 1):
            self.box(n, x + s * w / 2.0, 0, .08, 1.2)
        k = int(w / .25)
        for i in range(k):
            xx = x - w / 2.0 + .18 + i * (w - .36) / max(1, k - 1)
            if i % 2:
                self.col(n, (.6, .6, .64))
                self.box(n, xx, .25, .05, 1.5)
                self.tri(n, xx - .06, 1.75, xx + .06, 1.75, xx, 1.95)
            else:
                self.col(n, (.75, .76, .8))
                self.box(n, xx, .55, .05, 1.0)
                self.col(n, WOODD)
                self.box(n, xx, 1.5, .05, .22)
                self.box(n, xx, 1.5, .26, .04)

    def shield(self, n, x, y, c=(.7, .12, .15), r=.34):
        self.col(n, _mul(c, .7))
        self.poly(n, [x - r - .03, y + r, x + r + .03, y + r, x + r + .03, y, x, y - r * 1.3, x - r - .03, y])
        self.col(n, c)
        self.poly(n, [x - r, y + r - .03, x + r, y + r - .03, x + r, y, x, y - r * 1.2, x - r, y])
        self.col(n, (.95, .95, .9))
        self.box(n, x, y - r * .6, .06, r * 1.8)
        self.box(n, x, y + r * .25, r * 1.5, .06)

    def armor_stand(self, n, x):
        self.sh(n, x, .7)
        self.col(n, WOODD)
        self.box(n, x, 0, .06, 1.2)
        self.ln(n, [x - .3, 0, x + .3, 0], 3)
        self.col(n, (.62, .64, .68))
        self.poly(n, [x - .32, 1.6, x + .32, 1.6, x + .26, 1.0, x - .26, 1.0])
        self.ov(n, x, 1.62, .3, .32)
        self.col(n, (.5, .52, .56))
        self.box(n, x, 1.62, .3, .05)
        for s in (-1, 1):
            self.ov(n, x + s * .34, 1.5, .22, .24)
        self.col(n, (.7, .12, .15))
        self.tri(n, x, 1.9, x - .05, 1.78, x + .05, 1.78)

    def millstone(self, n, x):
        self.sh(n, x, 2.2)
        self.col(n, WOODD)
        self.box(n, x, 0, 2.2, .6)
        self.col(n, (.62, .6, .57))
        self.ov(n, x, .66, 2.0, .32)
        self.box(n, x, .55, 2.0, .12)
        self.col(n, (.72, .7, .66))
        self.ov(n, x, .98, 1.9, .3)
        self.box(n, x, .68, 1.9, .3)
        self.col(n, WOODD)
        self.poly(n, [x - .7, 1.7, x + .7, 1.7, x + .2, 1.05, x - .2, 1.05])
        self.col(n, WOOD)
        self.box(n, x, 1.7, 1.5, .08)

    def gear(self, n, x, y, r=.8, teeth=14, spokes=6, c=WOOD):
        P = self.P
        self.col(n, c)
        self.ov(n, x, y, r * 2, r * 2)
        self.col(n, _mul(c, .6))
        self.ov(n, x, y, r * 1.55, r * 1.55)
        self.col(n, c)
        for i in range(spokes):
            a = math.radians(i * 360 / spokes)
            self.ln(n, [x, y, x + math.cos(a) * r * .78, y + math.sin(a) * r * .78], 5)
        for i in range(teeth):
            a = math.radians(i * 360 / teeth)
            self.ov(n, x + math.cos(a) * r, y + math.sin(a) * r, .2, .2)
        self.col(n, WOODD)
        self.ov(n, x, y, .3, .3)

    def horse(self, n, x, c=(.5, .32, .2), flip=1):
        self.col(n, c)
        self.poly(n, [x - flip * .35, 1.1, x + flip * .1, 1.3, x + flip * .45, 1.55, x + flip * .2, 1.55, x - flip * .25, 1.0])
        self.ov(n, x + flip * .5, 1.45, .5, .3)
        self.poly(n, [x + flip * .35, 1.55, x + flip * .75, 1.4, x + flip * .72, 1.25, x + flip * .4, 1.3])
        self.col(n, _mul(c, .55))
        self.poly(n, [x - flip * .3, 1.12, x + flip * .15, 1.55, x + flip * .12, 1.7, x - flip * .35, 1.3])
        self.tri(n, x + flip * .28, 1.62, x + flip * .38, 1.62, x + flip * .32, 1.82)
        self.col(n, DARK)
        self.ov(n, x + flip * .6, 1.42, .06, .06)
        self.ov(n, x + flip * .78, 1.31, .06, .05)

    def stall_door(self, n, x, w=2.0, h=1.4):
        self.col(n, WOODD)
        for s in (-1, 1):
            self.box(n, x + s * (w / 2.0 - .06), 0, .12, 2.3)
        self.box(n, x, 0, w - .2, .7)
        self.col(n, _mul(WOODD, 1.2))
        self.box(n, x, .7, w - .2, .08)
        self.col(n, _mul(WOODD, .8), .7)
        for k in range(1, 5):
            self.ln(n, [x - w / 2.0 + k * w / 5.0, 0, x - w / 2.0 + k * w / 5.0, .7], 1)

    def saddle(self, n, x, y):
        self.col(n, WOODD)
        self.box(n, x, y - .04, .8, .06)
        self.col(n, (.5, .3, .2))
        self.poly(n, [x - .3, y + .02, x + .3, y + .02, x + .2, y + .22, x - .2, y + .22])
        self.col(n, (.2, .2, .22))
        self.ln(n, [x + .3, y, x + .32, y - .4], 2)
        self.ov(n, x + .32, y - .45, .12, .14)

    def scale_bal(self, n, x, y):
        self.col(n, (.7, .55, .2))
        self.box(n, x, y, .05, .35)
        self.box(n, x, y, .24, .03)
        self.ln(n, [x - .32, y + .38, x + .32, y + .38], 2)
        for s in (-1, 1):
            self.ln(n, [x + s * .3, y + .38, x + s * .3, y + .14], 1)
            self.ov(n, x + s * .3, y + .12, .28, .08)

    def cloth_rolls(self, n, x, y, w=1.2):
        k = int(w / .24)
        cs = [(.7, .2, .22), (.25, .4, .7), (.3, .6, .35), (.9, .75, .3), (.5, .3, .6)]
        for i in range(k):
            xx = x - w / 2.0 + .12 + i * .24
            self.col(n, cs[i % 5])
            self.box(n, xx, y, .2, .5)
            self.ov(n, xx, y + .5, .2, .08)
            self.col(n, _mul(cs[i % 5], .8))
            self.ov(n, xx, y, .2, .08)

    def bread_rack(self, n, x, w=1.2, h=1.6):
        self.col(n, WOODD)
        for s in (-1, 1):
            self.box(n, x + s * w / 2.0, 0, .06, h)
        for r in range(4):
            y = .3 + r * .35
            self.box(n, x, y, w, .04)
            for i in range(int(w / .3)):
                self.col(n, (.78, .5, .22) if (i + r) % 2 else (.68, .42, .18))
                self.ov(n, x - w / 2.0 + .22 + i * .3, y + .12, .24, .14)

    def produce(self, n, x, w=1.0, kind='apples'):
        cs = {'apples': (.85, .2, .2), 'oranges': (.95, .6, .15), 'greens': (.4, .65, .3), 'potato': (.7, .55, .35), 'lemon': (.95, .85, .3)}
        self.crate(n, x, 0, w, .45, cs.get(kind, (.85, .2, .2)))

    def spinning_wheel(self, n, x):
        self.sh(n, x, .9)
        self.col(n, WOOD)
        self.ln(n, arc(x + .15, .55, .4, .4, 0, 360, 20), 3)
        for i in range(8):
            a = math.radians(i * 45)
            self.ln(n, [x + .15, .55, x + .15 + math.cos(a) * .4, .55 + math.sin(a) * .4], 1)
        self.box(n, x - .3, 0, .06, .8)
        self.box(n, x + .15, 0, .06, .55)
        self.ln(n, [x - .3, .8, x - .5, .85], 3)

    def departure_board(self, n, x, y, w=3.0, h=1.1):
        self.col(n, (.1, .1, .12))
        self.box(n, x, y, w, h)
        rr = random.Random(int(x * 3 + w))
        for r in range(5):
            xx = x - w / 2.0 + .15
            n.col((1.0, .75, .2), .95)
            for part in (.5, .9, .5):
                self.box(n, xx + part * .5 / 2.0, y + h - .18 - r * .2, part * .5, .07)
                xx += part * .5 + .15
        n.col((.4, .9, .5))
        self.box(n, x + w / 2.0 - .5, y + h - .18, .3, .07)

    def lockers(self, n, x, w=2.4, h=1.9):
        k = int(w / .4)
        for i in range(k):
            c = [(.25, .45, .6), (.6, .3, .3), (.3, .55, .4)][i % 3] if False else (.3, .5, .62)
            self.col(n, c)
            self.box(n, x - w / 2.0 + (i + .5) * w / k, 0, w / k - .03, h)
            self.col(n, _mul(c, .7))
            for j in range(3):
                self.box(n, x - w / 2.0 + (i + .5) * w / k, h - .3 - j * .06, w / k * .5, .02)
            self.box(n, x - w / 2.0 + (i + .5) * w / k + .08, h * .5, .03, .12)

    def elevator(self, n, x, w=1.6, h=2.4):
        self.col(n, (.55, .57, .6))
        self.box(n, x, 0, w + .3, h + .15)
        for s in (-1, 1):
            self.col(n, (.78, .8, .84) if s < 0 else (.72, .74, .78))
            self.box(n, x + s * w / 4.0, 0, w / 2.0 - .02, h)
        self.col(n, (.3, .3, .34))
        self.ln(n, [x, 0, x, h], 1)
        self.col(n, (.1, .1, .12))
        self.box(n, x, h + .2, .5, .2)
        n.col((1.0, .75, .2))
        self.box(n, x - .08, h + .25, .1, .1)

    def projector_screen(self, n, x, y, w=2.2, h=1.4):
        self.col(n, (.3, .3, .32))
        self.box(n, x, y + h, w + .2, .1)
        self.col(n, (.97, .97, .95))
        self.box(n, x, y, w, h)
        self.col(n, (.4, .55, .8), .5)
        self.box(n, x - w * .15, y + h * .3, w * .55, h * .5)

    def suitcase(self, n, x, c=(.5, .25, .22), flip=1):
        self.col(n, c)
        self.box(n, x, .03, .6, .4)
        self.col(n, _mul(c, .7))
        self.ln(n, [x - .12, .43, x - .12, .52, x + .12, .52, x + .12, .43], 2)
        self.box(n, x, .2, .6, .03)

    def piano(self, n, x, w=1.6):
        self.sh(n, x, w)
        self.col(n, (.14, .12, .13))
        self.box(n, x, .1, w, 1.2)
        self.col(n, (.97, .96, .92))
        self.box(n, x, .72, w - .2, .12)
        self.col(n, (.1, .1, .1))
        for i in range(int((w - .3) / .12)):
            self.box(n, x - w / 2.0 + .2 + i * .12, .78, .05, .06)
        self.col(n, (.2, .18, .18))
        self.box(n, x - w / 2.0 + .1, 0, .1, .14)
        self.box(n, x + w / 2.0 - .1, 0, .1, .14)

    def sink_basin(self, n, x):
        self.col(n, (.92, .94, .95))
        self.box(n, x, .0, .8, .9)
        self.box(n, x, .9, .9, .08)
        self.col(n, (.7, .74, .78))
        self.ov(n, x, 1.0, .7, .14)
        self.box(n, x, 1.0, .06, .3)

    def cauldron(self, n, x, fire=True):
        self.sh(n, x, .9)
        self.col(n, (.2, .2, .22))
        self.ov(n, x, .38, .8, .66)
        self.box(n, x, .5, .8, .08)
        self.col(n, (.35, .6, .35))
        self.ov(n, x, .66, .64, .1)
        if fire:
            self.col(n, (.35, .22, .12))
            self.ov(n, x, .04, .6, .1)
            self.flame(n, x, .04, 1.0)


# ---------------------------------------------------------------- a few more props
def _school_desk(self, n, x, flip=1, c=WOOD):
    self.table(n, x, .9, .68, c)
    self.chair(n, x + .02, flip, _mul(c, .9), .72, .4)


def _cross_gold(self, n, x, y, s=.8):
    self.col(n, GOLD)
    self.box(n, x, y, s * .13, s)
    self.box(n, x, y + s * .62, s * .6, s * .13)


def _goods_on_counter(self, n, x, w, y, kinds):
    cs = {'apples': (.85, .2, .2), 'oranges': (.95, .6, .15), 'greens': (.4, .65, .3), 'potato': (.7, .55, .35), 'lemon': (.95, .85, .3),
          'bread': (.78, .5, .22), 'cheese': (.95, .82, .35), 'fish': (.6, .7, .78), 'flowers': (.9, .4, .6)}
    k = max(2, int(w / .75))
    for i in range(k):
        kind = kinds[i % len(kinds)]
        xx = x - w / 2.0 + (i + .5) * w / k
        if kind == 'flowers':
            self.col(n, (.35, .6, .35))
            self.box(n, xx, y, .3, .22)
            for j in range(3):
                self.col(n, [(.9, .4, .6), (.95, .8, .3), (.85, .3, .3)][j])
                self.ov(n, xx + (j - 1) * .1, y + .32 + (j % 2) * .06, .14, .14)
        elif kind == 'cheese':
            self.col(n, cs['cheese'])
            self.ov(n, xx, y + .13, .46, .26)
        elif kind == 'fish':
            self.col(n, (.7, .85, .95))
            self.box(n, xx, y, w / k * .8, .1)
            self.col(n, cs['fish'])
            self.ov(n, xx, y + .17, .4, .14)
        else:
            self.crate(n, xx, y, w / k * .8, .3, cs.get(kind, (.85, .2, .2)))


Interior.school_desk = _school_desk
Interior.cross_gold = _cross_gold
Interior.goods = _goods_on_counter


def room(style):
    def deco(f):
        def g(b, n):
            b.shell(n, style)
            f(b, n)
            b.shell_front(n, style)
        return g
    return deco


def _stall_row(b, n, xs, w, hh, kinds_list, c1c2):
    for i, x in enumerate(xs):
        c1, c2 = c1c2[i % len(c1c2)]
        b.counter(n, x, w, 1.0, WOOD)
        b.goods(n, x, w - .2, 1.08, kinds_list[i % len(kinds_list)])
        b.awning(n, x, hh - 1.2, w + .3, .8, c1, c2, 6)


COLS = [(RED, WHITEW), ((.2, .45, .75), WHITEW), ((.2, .6, .3), WHITEW), ((.9, .55, .15), WHITEW)]


# ================================================================================================ VILLAGE interiors
@room('rustic')
def i_vil_cottage(b, n):
    b.iwin(n, -.1, 1.0, 1.0, 1.1, 'village', shut=(.35, .55, .4))
    b.rug(n, .4, 2.4)
    b.bed_rustic(n, -2.3, 1.9, (.62, .3, .3))
    b.shelf_wall(n, -2.3, 1.7, 1.3, 'crockery')
    b.table(n, .5, 1.1)
    b.candle(n, .5, .78)
    b.stool(n, -.2)
    b.stool(n, 1.2)
    b.fireplace(n, 2.4, 1.6, 1.3, STONE, 1.2, True, True)
    b.hang_herbs(n, .9, 2.55, 5)


@room('rustic')
def i_vil_farm(b, n):
    b.dresser(n, -3.2, 1.4, 1.9)
    b.iwin(n, -1.2, 1.1, 1.2, 1.3, 'village', curtain=(.7, .25, .25))
    b.wall_clock(n, -1.2, 2.6, .24)
    b.rug(n, .8, 3.0, (.3, .45, .55))
    b.table(n, .8, 2.4)
    b.bench(n, .8, 2.0, .44)
    b.candle(n, .4, .78)
    b.fireplace(n, 3.1, 2.1, 1.6, STONE, 1.4, True, True)
    b.hang_pans(n, 1.0, 2.7, 3)
    b.sack(n, -3.6, 1.0)
    b.chair(n, -.6, -1)


@room('barn')
def i_vil_barn(b, n):
    b.iwin(n, -5.4, 3.3, .8, .8, 'village', beam=False, frame=WOODD)
    b.loft(n, 1.8, 5.8, 2.7)
    for i in range(3):
        b.bale(n, 3.0 + i * 1.0, 2.9)
    b.bale(n, 3.5, 3.4)
    b.ladder(n, 1.2, 2.9)
    b.hay(n, -4.6, 3.2, 1.7)
    b.bale(n, -2.2, 0)
    b.bale(n, -1.4, 0)
    b.bale(n, -1.8, .5)
    b.col(n, WOODD)
    b.box(n, .2, .6, 2.0, .5)
    b.ov(n, -.5, .45, .95, .9)
    b.ov(n, .9, .45, .95, .9)
    b.col(n, (.3, .22, .15))
    b.ln(n, [-3.2, 3.8, -3.2, 2.2], 2)
    b.ln(n, [-3.5, 2.2, -2.9, 2.2], 2)
    b.torch(n, -.4, 3.2)


@room('stone')
def i_vil_mill(b, n):
    b.iwin(n, 2.0, 2.4, .6, .9, 'village', arch=True, frame=STONEL)
    b.col(n, WOODD)
    b.box(n, -1.2, 0, .3, 7.2)
    b.gear(n, 1.8, 4.3, 1.1, 14, 6)
    b.gear(n, .1, 5.5, .7, 10, 5)
    b.millstone(n, -1.2)
    b.sack(n, 2.3, 1.0)
    b.sack(n, 2.35, 1.0)
    b.sack(n, 2.0, .9)
    b.sack(n, -2.5, 1.0, (.9, .88, .82))
    b.ladder(n, -2.5, 4.0)
    b.loft(n, -3.0, -1.9, 3.8, .2)
    b.torch(n, .8, 2.0)


@room('stone')
def i_vil_cellar(b, n):
    b.iwin(n, -.4, 1.9, .7, .4, 'village', beam=False, bars=True, frame=STONEL)
    b.barrel_stack(n, -2.4, 2)
    b.shelf_wall(n, 1.4, 1.0, 2.2, 'jars')
    b.shelf_wall(n, 1.4, 1.7, 2.2, 'jars')
    b.hang_food(n, .1, 2.8, 'ham')
    b.hang_food(n, .6, 2.8, 'sausage')
    b.hang_food(n, 1.1, 2.8, 'garlic')
    b.sack(n, 2.6, 1.0)
    b.crate(n, -.5, 0, .8, .4, (.85, .6, .2))
    b.torch(n, -1.3, 2.0)


@room('rustic')
def i_vil_inn(b, n):
    b.shelf_wall(n, -3.2, 1.75, 2.8, 'bottles')
    b.shelf_wall(n, -3.2, 2.35, 2.8, 'bottles')
    b.counter(n, -3.2, 3.2, 1.1, WOODD)
    for x in (-4.2, -3.4, -2.6):
        b.col(n, GOLD)
        b.box(n, x, 1.1, .16, .2)
    b.barrel(n, -4.9, 0, .8, 1.0)
    b.iwin(n, .6, 1.3, 1.0, 1.2, 'village', curtain=(.6, .2, .2))
    b.chandelier(n, .4, 3.0, .9, 6)
    b.table(n, -.2, 1.3)
    b.stool(n, -.8)
    b.stool(n, .4)
    b.table(n, 1.9, 1.2)
    b.stool(n, 1.5)
    b.stool(n, 2.3)
    b.fireplace(n, 4.0, 1.7, 1.5, STONE, 1.6, True, True)
    b.rug(n, .5, 3.0, (.45, .25, .2))


@room('church')
def i_vil_chapel(b, n):
    b.iwin(n, -2.8, 1.9, .9, 2.4, 'garden', arch=True, frame=STONEL)
    b.iwin(n, 2.8, 1.9, .9, 2.4, 'garden', arch=True, frame=STONEL)
    b.cross_gold(n, 0, 3.8, 1.3)
    b.runner(n, -.45, .45)
    b.altar(n, 0, 1.8)
    b.candelabra(n, -1.5, 0)
    b.candelabra(n, 1.5, 0)
    for k, dy in enumerate((0, -.12, -.24)):
        b.level(n, 0, dy)
        b.pew(n, -2.4, 2.5)
        b.pew(n, 2.4, 2.5)
        n.pop()
    b.col(n, (.3, .22, .15))
    b.ln(n, [3.5, 6.4, 3.5, 3.0], 2)
    b.col(n, GOLD)
    b.ov(n, 3.5, 2.8, .4, .4)


@room('stone')
def i_vil_smithy(b, n):
    b.forge(n, -2.4, 2.0)
    b.anvil(n, .5)
    b.iwin(n, 2.0, 1.2, 1.0, 1.0, 'village', shut=(.3, .3, .3), frame=WOODD)
    b.barrel(n, 3.1, 0, .85, 1.0)
    b.sack(n, -.6, .8, (.2, .2, .22))
    b.col(n, (.25, .26, .3))
    for i in range(4):
        x = 1.0 + i * .35
        b.ln(n, [x, 2.4, x, 1.8], 2)
        b.box(n, x, 1.65, .12, .2)
    b.col(n, (.5, .5, .55))
    b.ln(n, arc(-0.2, 2.2, .26, .26, -40, 220, 10), 3)
    b.ln(n, arc(.3, 2.2, .26, .26, -40, 220, 10), 3)
    b.col(n, WOODD)
    b.box(n, 3.1, 1.0, .1, .6)


@room('school')
def i_vil_school(b, n):
    b.blackboard(n, -.2, 1.0, 2.8, 1.1)
    b.wall_clock(n, -.2, 2.8, .26)
    b.iwin(n, -3.3, 1.0, 1.1, 1.5, 'village', curtain=(.75, .3, .3), frame=WOODD)
    b.iwin(n, 2.0, 1.0, 1.1, 1.5, 'village', curtain=(.75, .3, .3), frame=WOODD)
    b.stove(n, 3.6, .8, 1.0, True, 3.6)
    b.desk(n, -2.2, 1.4)
    b.globe(n, -1.8, .75)
    for k, x in enumerate((-3.2, -1.6, 0.0, 1.6, 3.0)):
        b.level(n, 0, -.28)
        b.school_desk(n, x)
        n.pop()
    b.col(n, (.5, .35, .2))
    for i in range(6):
        b.ov(n, -4.3 + i * .25, 1.9, .12, .12)


@room('market')
def i_vil_market(b, n):
    _stall_row(b, n, (-3.6, .2, 3.9), 3.0, 4.2, [['apples', 'greens', 'lemon'], ['potato', 'oranges'], ['greens', 'apples']], COLS)
    b.scale_bal(n, -2.5, 1.08)
    b.hang_food(n, -4.3, 2.6, 'garlic')
    b.hang_food(n, 1.2, 2.6, 'basket')
    b.barrel(n, -5.4, 0, .8, 1.0)
    b.sack(n, 5.4, 1.0)
    b.sack(n, 5.0, .9)
    b.lamp_pendant(n, .2, 3.4)


@room('clinic')
def i_vil_clinic(b, n):
    b.iwin(n, .6, 1.2, 1.0, 1.1, 'garden', curtain=(.7, .85, .8), frame=(.9, .9, .88))
    b.hospital_bed(n, -2.2, 1.9, 1, True, (.9, .92, .96))
    b.cross(n, -2.2, 2.2, .7)
    b.shelf_wall(n, 2.2, 1.7, 1.8, 'jars')
    b.shelf_wall(n, 2.2, 1.1, 1.8, 'jars')
    b.table(n, 1.0, 1.0)
    b.col(n, WHITEW)
    b.ov(n, .7, .85, .3, .12)
    b.ov(n, 1.3, .85, .26, .1)
    b.hang_herbs(n, -.2, 2.7, 5)
    b.chair(n, 3.0, -1)
    b.candle(n, 1.0, .78)
    b.stool(n, -.9)


@room('stone')
def i_vil_stone(b, n):
    b.fireplace(n, -2.4, 1.7, 1.3, STONE, 1.2, True, True)
    b.iwin(n, 2.4, 1.0, .9, 1.1, 'village', shut=(.4, .3, .22))
    b.rug(n, .3, 2.0)
    b.table(n, .3, 1.1)
    b.chair(n, -.4, 1)
    b.chair(n, 1.0, -1)
    b.spinning_wheel(n, 1.6)
    b.shelf_wall(n, .3, 1.9, 1.4, 'crockery')
    b.chest(n, 3.1, .8)
    b.hang_herbs(n, -.9, 2.5, 4)
    b.candle(n, .3, .78)


# ================================================================================================ TOWN interiors
def i_twn_terrace(b, n):
    W = b.W
    for lv in (0, 1, 2):
        y0 = lv * 2.9
        b.level(n, 0, y0)
        b.shell(n, 'town', W, 2.6)
        if lv == 0:
            b.fireplace(n, -1.6, 1.4, 1.2, (.55, .35, .3), 1.4, True, False)
            b.sofa(n, .5, 1.7, (.5, .3, .3))
            b.table(n, .5, .9, .4)
            b.lamp_floor(n, -.5, 1.4)
            b.painting(n, 0.5, 1.5, .8, .6)
            b.stairs(n, 1.4, 2.5, 2.9, True)
        elif lv == 1:
            b.bed_rustic(n, -1.2, 2.0, (.3, .4, .6))
            b.iwin(n, .6, .9, .8, 1.2, 'town', curtain=(.6, .3, .3))
            b.stairs(n, 1.4, 2.5, 2.9, True)
            b.table(n, -2.1, .5, .55)
            b.lamp_table(n, -2.1, .58)
        else:
            b.desk(n, -1.2, 1.3)
            b.chair(n, -1.2, 1)
            b.bookshelf(n, 1.2, 1.1, 2.0, 5)
            b.iwin(n, -.0, 1.0, .7, .9, 'town', arch=True)
            b.lamp_table(n, -.8, .78)
            b.col(n, (.5, .35, .25), .5)
            b.tri(n, -2.6, 2.6, -1.4, 2.6, -2.6, 1.7)
        b.shell_front(n, 'town', W, 2.6)
        n.pop()


def i_twn_row(b, n):
    sp = 5.35
    for i in range(3):
        b.level(n, (i - 1) * sp, 0)
        b.shell(n, 'town', 5.0, 2.7)
        if i == 0:                                   # kitchen
            b.stove(n, -1.6, .8, 1.0, True, 2.7)
            b.table(n, .6, 1.2)
            b.chair(n, -.2, 1)
            b.chair(n, 1.4, -1)
            b.shelf_wall(n, -1.6, 1.8, 1.4, 'crockery')
            b.iwin(n, .8, 1.2, .9, 1.0, 'town', curtain=(.9, .6, .6))
            b.hang_pans(n, -1.6, 2.5, 2)
        elif i == 1:                                 # living room
            b.sofa(n, -.6, 1.9, (.35, .5, .45))
            b.lamp_floor(n, 1.5, 1.5)
            b.bookshelf(n, 2.0, 1.0, 1.9, 5)
            b.iwin(n, -.6, 1.1, 1.1, 1.1, 'town', curtain=(.6, .55, .3))
            b.rug(n, -.6, 2.2, (.3, .4, .55))
            b.plant(n, -2.2, .9)
        else:                                        # bedroom
            b.bed_rustic(n, -1.1, 2.0, (.6, .35, .5))
            b.wardrobe(n, 1.7, 1.1, 2.1)
            b.iwin(n, .4, 1.1, .8, 1.1, 'town', curtain=(.85, .8, .6))
            b.painting(n, -1.1, 1.6, .7, .5)
            b.lamp_table(n, -2.3, .5)
            b.table(n, -2.3, .5, .5)
        b.shell_front(n, 'town', 5.0, 2.7)
        n.pop()


@room('town')
def i_twn_merchant(b, n):
    b.iwin(n, .6, 1.4, 1.2, 1.4, 'town', curtain=(.5, .2, .25))
    for y in (.6, 1.3, 2.0):
        b.shelf_wall(n, -2.6, y, 1.6, 'jars') if y == 2.0 else None
        b.col(n, WOODD)
        b.box(n, -2.6, y - .02, 1.6, .06)
        b.cloth_rolls(n, -2.6, y + .04, 1.4)
    b.counter(n, -.6, 2.6, 1.05, WOODD)
    b.scale_bal(n, -1.4, 1.1)
    b.crate(n, .3, 1.1, .6, .25, (.9, .8, .3))
    b.desk(n, 2.7, 1.3)
    b.col(n, (.85, .8, .7))
    b.box(n, 2.7, .8, .5, .06)
    b.chest(n, 1.8, .85, .5)
    b.lamp_pendant(n, .6, 2.6)
    b.candle(n, 2.4, .82)


@room('town')
def i_twn_bakery(b, n):
    b.oven(n, -2.8, 1.9, 1.7)
    b.iwin(n, -.4, 1.5, 1.0, 1.0, 'town', curtain=(.8, .3, .3))
    b.table(n, -.6, 2.0)
    for x in (-1.1, -.5, .1):
        b.col(n, (.95, .9, .78))
        b.ov(n, x, .9, .5, .2)
    b.col(n, (.7, .45, .2))
    b.box(n, .4, .79, .5, .06)
    b.bread_rack(n, 1.6, 1.2, 1.7)
    b.counter(n, 3.2, 1.7, 1.05, WOOD)
    for x in (2.8, 3.2, 3.6):
        b.col(n, (.78, .5, .22))
        b.ov(n, x, 1.17, .34, .2)
    b.sack(n, 2.2, .9, (.95, .94, .9))
    b.hang_pans(n, 0, 2.7, 3)
    b.lamp_pendant(n, 2.4, 2.8)


@room('marble')
def i_twn_manor(b, n):
    b.iwin(n, -2.0, 1.0, 1.1, 2.4, 'garden', curtain=(.5, .2, .25), arch=True, frame=WOODD)
    b.iwin(n, 3.2, 1.0, 1.1, 2.4, 'garden', curtain=(.5, .2, .25), arch=True, frame=WOODD)
    b.grandfather(n, -3.7)
    b.painting(n, -.4, 2.0, 1.4, 1.0)
    b.rug(n, -.5, 3.2)
    b.table(n, -.8, 1.4, .85)
    b.plant(n, -4.1, 1.0)
    b.stairs(n, 1.0, 3.8, 2.4, True, True, WOODD)
    b.chandelier(n, -.5, 4.2, 1.1, 8)
    b.col(n, (.55, .12, .16))
    b.poly(n, [1.0, 0, 1.4, 0, 1.4, .16, 1.0, .0])


@room('town')
def i_twn_inn(b, n):
    b.fireplace(n, -4.2, 2.2, 1.7, STONE, 1.8, True, True)
    b.iwin(n, 0, 1.4, 1.1, 1.3, 'town', curtain=(.6, .2, .2))
    b.rug(n, 0, 4.4, (.4, .22, .2))
    for x in (-1.5, 1.4):
        b.table(n, x, 1.3)
        b.stool(n, x - .6)
        b.stool(n, x + .6)
        b.col(n, GOLD)
        b.box(n, x - .3, .78, .12, .16)
        b.box(n, x + .3, .78, .12, .16)
    b.chandelier(n, 0, 3.3, 1.0, 6)
    b.shelf_wall(n, 4.0, 1.85, 2.6, 'bottles')
    b.shelf_wall(n, 4.0, 2.5, 2.6, 'bottles')
    b.counter(n, 4.0, 3.0, 1.1, WOODD)
    b.barrel(n, 2.7, 0, .8, 1.0)
    b.lamp_pendant(n, 4.0, 2.8)


@room('church')
def i_twn_church(b, n):
    for x in (-3.2, 3.2):
        b.iwin(n, x, 2.6, 1.3, 3.6, 'garden', arch=True, frame=STONEL, beam=True)
        b.col(n, (.8, .2, .3), .35)
        b.box(n, x, 3.4, 1.3, 1.0)
        b.col(n, (.2, .4, .8), .35)
        b.box(n, x, 5.4, 1.3, .9)
    b.col(n, (.45, .3, .5))
    b.ov(n, 0, 6.6, 1.9, 1.9)
    b.col(n, (.85, .6, .25))
    b.ov(n, 0, 6.6, .6, .6)
    b.col(n, STONEL)
    for k in range(8):
        a = math.radians(k * 45 + 22)
        b.ln(n, [0, 6.6, math.cos(a) * .95, 6.6 + math.sin(a) * .95], 2)
    b.cross_gold(n, 0, 4.2, 1.5)
    b.runner(n, -.5, .5)
    b.altar(n, 0, 2.0)
    b.candelabra(n, -1.6, 0)
    b.candelabra(n, 1.6, 0)
    for k in range(4):
        b.level(n, 0, -.1 * k)
        b.pew(n, -2.6, 2.7)
        b.pew(n, 2.6, 2.7)
        n.pop()
    for i, h in enumerate((2.0, 2.6, 3.2, 2.6, 2.0)):
        b.col(n, GOLD)
        b.box(n, 3.4 + i * .28, 0, .22, h)
    b.chandelier(n, -1.2, 7.8, 1.0, 6)
    b.chandelier(n, 1.2, 7.8, 1.0, 6)


@room('marble')
def i_twn_hall(b, n):
    b.iwin(n, -4.4, 1.0, 1.2, 2.4, 'town', curtain=(.2, .3, .55), arch=True, frame=WOODD)
    b.iwin(n, 4.4, 1.0, 1.2, 2.4, 'town', curtain=(.2, .3, .55), arch=True, frame=WOODD)
    b.banner(n, -1.9, 4.3, 1.0, 2.7, (.2, .4, .75), 'star')
    b.banner(n, 1.9, 4.3, 1.0, 2.7, RED, 'star')
    b.painting(n, 0, 2.5, 1.3, 1.5)
    b.wall_clock(n, 0, 4.0, .35)
    b.rug(n, 0, 6.0, (.45, .15, .2))
    b.table(n, 0, 5.0, .78, WOODD)
    for x in (-2.0, -.7, .7, 2.0):
        b.chair(n, x, 1 if x < 0 else -1, (.35, .22, .14))
    b.chair(n, 0, 1, (.35, .15, .12), 1.3, .5)
    b.chandelier(n, 0, 3.9, 1.3, 8)


@room('school')
def i_twn_school(b, n):
    b.blackboard(n, -1.8, 1.0, 3.2, 1.1)
    b.map_wall(n, 2.0, 1.4, 1.5, 1.0)
    b.wall_clock(n, .2, 2.9, .3)
    b.iwin(n, 4.0, 1.0, 1.1, 1.7, 'town', curtain=(.75, .3, .3), frame=WOODD)
    b.bookshelf(n, -4.4, 1.0, 1.9, 5)
    b.desk(n, -2.2, 1.5)
    b.globe(n, -1.8, .75)
    for row, dy in enumerate((-.25, -.55)):
        for x in (-3.4, -1.9, -.4, 1.1, 2.6):
            b.level(n, 0, dy)
            b.school_desk(n, x)
            n.pop()
    b.lamp_pendant(n, -1.0, 3.0)
    b.lamp_pendant(n, 2.0, 3.0)


@room('market')
def i_twn_market(b, n):
    _stall_row(b, n, (-6.4, -3.2, 0, 3.2, 6.4), 2.8, 5.5,
               [['apples', 'greens'], ['bread', 'cheese'], ['oranges', 'lemon'], ['potato', 'greens'], ['fish']], COLS)
    for x in (-4.8, -1.6, 1.6, 4.8):
        b.lamp_pendant(n, x, 4.5)
    b.hang_food(n, -6.4, 3.6, 'ham')
    b.hang_food(n, 3.2, 3.6, 'sausage')
    b.sack(n, -7.4, 1.0)
    b.barrel(n, 7.5, 0, .8, 1.0)
    b.banner(n, -7.6, 5.2, .8, 2.0, RED)
    b.banner(n, 7.6, 5.2, .8, 2.0, (.2, .45, .75))


@room('clinic')
def i_twn_ward(b, n):
    for x in (-3.5, 2.5):
        b.iwin(n, x, 1.3, 1.2, 1.5, 'town', curtain=(.8, .9, .9), frame=(.9, .9, .88))
    for i, x in enumerate((-5.0, -2.0, 1.0, 4.0)):
        b.hospital_bed(n, x, 2.1, 1, i != 2)
        b.monitor_ecg(n, x, 1.7)
    for x in (-3.5, -.5, 2.5):
        b.screen_partition(n, x, .8, 1.2)
    b.iv_stand(n, -3.7)
    b.iv_stand(n, 2.2)
    b.med_cabinet(n, 6.0, .9, 1.7)
    b.cross(n, 0, 2.6, .7)
    b.wall_clock(n, -6.2, 2.6, .26)
    b.ceiling_lights(n, -6.5, 6.5, None, 4)


@room('stone')
def i_twn_gate(b, n):
    b.weapon_rack(n, -2.4, 1.4)
    b.table(n, .4, 1.3)
    b.stool(n, -.1)
    b.stool(n, .9)
    b.candle(n, .4, .78)
    b.bunk(n, 2.7, 1.9)
    b.win(n, -.6, 2.0, .3, 1.2, 'slit')
    b.torch(n, -1.0, 2.2)
    b.col(n, (.2, .2, .22))
    for i in range(3):
        b.ln(n, [1.0 + i * .22, 2.7, 1.0 + i * .22, 2.45], 1)
        b.ov(n, 1.0 + i * .22, 2.38, .12, .12)
    b.barrel(n, -3.0, 0, .7, .9)


@room('barn')
def i_twn_granary(b, n):
    b.iwin(n, -.6, 2.4, .8, .8, 'town', beam=False, frame=WOODD)
    b.loft(n, -4.2, -1.4, 2.8)
    for x in (-3.6, -3.0, -2.4, -1.9):
        b.col(n, (.82, .74, .56))
        b.ov(n, x, 3.3, .55, .6)
    for x in (1.2, 1.8, 2.4):
        b.sack(n, x, 1.0)
    for x in (1.5, 2.1):
        b.sack(n, x, 1.0) if False else None
        b.col(n, (.82, .74, .56))
        b.ov(n, x, 1.05, .55, .6)
    b.sack(n, 1.8, 1.0)
    b.ladder(n, -.7, 3.0)
    b.col(n, (.3, .22, .15))
    b.ln(n, [2.6, 4.4, 2.6, 2.4], 2)
    b.ln(n, [2.4, 2.4, 2.8, 2.4], 2)
    b.scale_bal(n, 3.6, .0)
    b.crate(n, -3.3, 0, 1.0, .5, (.9, .8, .3))
    b.crate(n, -2.3, 0, 1.0, .5, (.7, .55, .35))
    b.torch(n, .9, 2.0)


# ================================================================================================ CITY interiors
@room('modern')
def i_cty_flat(b, n):
    b.iwin(n, .2, .8, 1.8, 1.6, 'city', curtain=(.82, .8, .72), frame=(.9, .9, .88))
    b.rug(n, -2.4, 2.6, (.35, .45, .6))
    b.sofa(n, -2.4, 2.2, (.4, .48, .56))
    b.table(n, -2.4, 1.0, .42, (.85, .8, .7))
    b.painting(n, -2.4, 1.6, 1.0, .7, (.55, .5, .7), (.9, .9, .9))
    b.counter(n, 2.6, 1.6, .55, WOODL)
    b.tv(n, 2.6, .62, 1.1)
    b.plant(n, 3.7, 1.0)
    b.lamp_floor(n, -3.8, 1.5)


@room('parlour')
def i_cty_brown(b, n):
    b.fireplace(n, -2.2, 2.0, 1.4, (.32, .28, .28), 0, True, False)
    b.mirror(n, -2.2, 1.7, .9, 1.2)
    b.iwin(n, .8, 1.0, 1.2, 2.2, 'city', curtain=(.5, .18, .24), frame=(.94, .92, .88))
    b.rug(n, 0, 4.0, (.5, .2, .25))
    b.armchair(n, -.6, 1, (.5, .2, .22))
    b.piano(n, 2.4, 1.6)
    b.chandelier(n, .2, 3.2, .9, 6)
    b.bookshelf(n, 3.1, .8, 2.0, 5) if False else None
    b.plant(n, -3.1, 1.0)


@room('office')
def i_cty_office(b, n):
    b.iwin(n, 0, .8, 8.0, 1.9, 'city', beam=False, frame=(.7, .72, .76))
    for x in (-4.5, -1.5, 1.5, 4.5):
        b.desk(n, x, 1.4, (.78, .78, .8))
        b.computer(n, x - .3, .82)
        b.office_chair(n, x)
    b.plant(n, 6.3, 1.1)
    b.plant(n, -6.3, 1.1)
    b.wall_clock(n, -6.2, 2.6, .24)
    b.ceiling_lights(n, -6.5, 6.5, None, 5)
    b.whiteboard(n, 5.8, 1.2, 1.2, .8) if False else None


@room('office')
def i_cty_lobby(b, n):
    b.painting(n, -1.0, 2.4, 2.4, 1.0, (.3, .45, .6), (.8, .8, .84))
    b.elevator(n, 3.0, 1.5, 2.4)
    b.elevator(n, 4.4, 1.2, 2.4) if False else None
    b.counter(n, -1.0, 3.4, 1.1, (.3, .32, .36), (.82, .82, .84))
    b.computer(n, -1.8, 1.16)
    b.col(n, GOLD)
    b.ov(n, -1.0, 2.0, .9, .9)
    b.sofa(n, -4.0, 1.6, (.28, .3, .34))
    b.plant(n, -4.7, 1.2)
    b.plant(n, 4.5, 1.2)
    b.ceiling_lights(n, -4.5, 4.5, None, 4)


@room('marble')
def i_cty_deco(b, n):
    for x in (-4.8, -2.0, 2.0, 4.8):
        b.column(n, x, 6.5, .6, (.9, .86, .78))
    b.elevator(n, 0, 1.8, 2.7)
    b.col(n, GOLD)
    b.box(n, 0, 2.95, 2.2, .18)
    b.painting(n, 0, 4.0, 3.0, 1.3, (.6, .5, .3), GOLD)
    b.runner(n, -.9, .9)
    b.plant(n, -3.4, 1.2)
    b.plant(n, 3.4, 1.2)
    b.chandelier(n, -3.4, 5.8, 1.4, 8)
    b.chandelier(n, 3.4, 5.8, 1.4, 8)


@room('modern')
def i_cty_villa(b, n):
    b.iwin(n, -3.0, .8, 3.0, 1.9, 'garden', beam=True, frame=(.9, .9, .88))
    b.rug(n, -3.0, 3.2, (.55, .5, .42))
    b.sofa(n, -3.0, 2.4, (.7, .66, .6))
    b.table(n, -3.0, 1.1, .4, (.3, .25, .2))
    b.counter(n, 2.3, 2.6, 1.0, (.9, .9, .9), (.3, .3, .32))
    for x in (1.4, 2.3, 3.2):
        b.stool(n, x, .7, (.3, .3, .32))
    b.lamp_pendant(n, 1.8, 2.2)
    b.lamp_pendant(n, 2.8, 2.2)
    b.plant(n, -4.6, 1.2)
    b.painting(n, .3, 1.5, 1.0, .8, (.4, .55, .6), (.9, .9, .9))


@room('modern')
def i_cty_shop(b, n):
    for y in (.8, 1.45, 2.1):
        b.shelf_wall(n, -2.8, y, 2.2, 'jars')
        b.shelf_wall(n, -.2, y, 1.8, 'bottles')
    b.counter(n, 2.0, 2.4, 1.05, (.5, .4, .3), (.85, .85, .85))
    b.computer(n, 1.5, 1.1)
    b.produce(n, 3.3, 1.0, 'apples') if False else None
    b.goods(n, 2.6, 1.0, 1.1, ['lemon'])
    b.hang_food(n, .8, 3.0, 'basket')
    b.lamp_pendant(n, -1.4, 2.8)
    b.lamp_pendant(n, 2.0, 2.8)


@room('hall')
def i_cty_station(b, n):
    b.iwin(n, -6.5, 2.4, 2.2, 3.4, 'city', arch=True, frame=(.22, .24, .28), beam=True)
    b.iwin(n, 6.5, 2.4, 2.2, 3.4, 'city', arch=True, frame=(.22, .24, .28), beam=True)
    b.departure_board(n, 0, 4.6, 4.0, 1.4)
    b.clock(n, 0, 7.6, .65)
    for x in (-3.2, 3.2):
        b.column(n, x, 9.0, .6, (.28, .3, .34))
    b.counter(n, -8.4, 3.2, 1.2, (.5, .4, .3), (.85, .8, .7))
    b.counter(n, 8.4, 3.2, 1.2, (.5, .4, .3), (.85, .8, .7))
    for x in (-6.2, -.0, 6.2):
        b.bench(n, x, 2.4, .46, (.55, .4, .25))
    b.suitcase(n, -1.4)
    b.suitcase(n, 4.8, (.25, .35, .5))
    b.lamp_pendant(n, -6.5, 6.2)
    b.lamp_pendant(n, 6.5, 6.2)
    b.plant(n, -4.4, 1.2)
    b.plant(n, 4.4, 1.2)


@room('school')
def i_cty_school(b, n):
    b.whiteboard(n, -1.8, 1.0, 3.0, 1.2)
    b.projector_screen(n, 1.4, 1.0, 1.8, 1.3)
    b.iwin(n, 3.9, 1.0, 1.2, 1.7, 'city', curtain=(.7, .75, .85), frame=(.9, .9, .88))
    b.wall_clock(n, -.2, 2.8, .26)
    b.desk(n, -.8, 1.4, (.8, .75, .65))
    b.computer(n, -1.1, .82)
    for dy in (-.3, -.6):
        for x in (-3.6, -2.1, -.6, .9, 2.4):
            b.level(n, 0, dy)
            b.school_desk(n, x, 1, (.7, .6, .45))
            n.pop()
    b.ceiling_lights(n, -4.5, 4.5, None, 3)
    b.plant(n, -4.5, 1.0)


@room('market')
def i_cty_market(b, n):
    b.col(n, (.22, .26, .3))
    b.box(n, 0, 6.9, 19.6, .12)
    for k in range(-4, 5):
        x = k * 2.2
        b.ln(n, [x, 6.9, x, 8.0], 2)
        b.ln(n, [x - 1.1, 6.9, x, 8.0, x + 1.1, 6.9], 2)
    b.col(n, (.6, .8, .9) if not b.night else (.12, .18, .32), .7)
    b.poly(n, [-6.0, 8.0, 6.0, 8.0, 4.0, 7.2, -4.0, 7.2])
    _stall_row(b, n, (-8.0, -4.8, -1.6, 1.6, 4.8, 8.0), 2.8, 6.0,
               [['apples', 'oranges'], ['fish'], ['bread', 'cheese'], ['flowers'], ['greens', 'potato'], ['lemon', 'apples']], COLS)
    for x in (-6.4, -3.2, 0, 3.2, 6.4):
        b.lamp_pendant(n, x, 5.2)
    b.banner(n, -9.4, 7.4, .9, 2.2, RED)
    b.banner(n, 9.4, 7.4, .9, 2.2, (.2, .45, .75))
    b.hang_food(n, -4.8, 4.0, 'garlic')
    b.hang_food(n, 4.8, 4.0, 'ham')


@room('clinic')
def i_cty_hospital(b, n):
    b.iwin(n, .8, 1.3, 1.4, 1.5, 'city', curtain=(.7, .85, .9), frame=(.9, .9, .88))
    b.hospital_bed(n, -2.0, 2.2, 1, True, (.55, .75, .88))
    b.monitor_ecg(n, -2.0, 1.75, .8)
    b.iv_stand(n, -3.5)
    b.screen_partition(n, -.5, 1.2, 1.6)
    b.tv(n, 2.2, 1.7, .9)
    b.sink_basin(n, 2.8)
    b.med_cabinet(n, 3.9, .8, 1.7)
    b.chair(n, -.4, -1, (.3, .55, .6))
    b.cross(n, -2.0, 2.6, .6)
    b.ceiling_lights(n, -3.5, 3.5, None, 3)


@room('marble')
def i_cty_council(b, n):
    for x in (-6.0, 6.0):
        b.iwin(n, x, 1.3, 1.1, 3.0, 'city', arch=True, curtain=(.5, .18, .24), frame=(.9, .88, .82))
    b.col(n, GOLD)
    b.ov(n, 0, 3.6, 1.6, 1.6)
    b.col(n, (.2, .3, .55))
    b.ov(n, 0, 3.6, 1.2, 1.2)
    b.banner(n, -2.0, 4.6, 1.0, 2.8, (.2, .4, .75), 'star')
    b.banner(n, 2.0, 4.6, 1.0, 2.8, RED, 'star')
    b.runner(n, -.8, .8)
    b.counter(n, 0, 2.4, 1.1, (.35, .22, .14), (.5, .32, .2))
    for k, dy in enumerate((-.25, -.55, -.85)):
        b.level(n, 0, dy)
        b.pew(n, -3.9, 4.0, (.35, .22, .14))
        b.pew(n, 3.9, 4.0, (.35, .22, .14))
        n.pop()
    b.chandelier(n, 0, 4.5, 1.6, 10)


@room('modern')
def i_cty_hotel(b, n):
    b.iwin(n, -1.1, 1.1, 1.6, 1.4, 'city', curtain=(.78, .72, .6), frame=(.9, .9, .88))
    b.bed_rustic(n, -1.1, 2.3, (.9, .88, .84))
    b.col(n, (.5, .3, .25))
    b.box(n, -1.1, .46, 2.3, .06)
    b.table(n, -2.7, .5, .55, WOODL)
    b.lamp_table(n, -2.7, .58)
    b.table(n, .5, .5, .55, WOODL)
    b.lamp_table(n, .5, .58)
    b.tv(n, 2.3, 1.1, .9)
    b.desk(n, 2.3, 1.2, WOODL)
    b.chair(n, 2.3, 1, (.3, .3, .34))
    b.suitcase(n, 1.4)
    b.painting(n, -1.1, 2.1, .9, .5, (.5, .6, .7), (.9, .9, .9))


# ================================================================================================ CASTLE interiors
@room('castle')
def i_cas_throne(b, n):
    for x in (-4.9, 4.9):
        b.column(n, x, 7.0, .8, (.62, .6, .57))
    b.runner(n, -.5, .5)
    b.col(n, STONEL)
    b.box(n, 0, 0, 3.6, .35)
    b.level(n, 0, .35)
    b.throne(n, 0)
    n.pop()
    b.shield(n, 0, 5.2, (.7, .12, .15), .62)
    for x, c in ((-3.5, RED), (-2.1, (.2, .4, .75)), (2.1, (.2, .4, .75)), (3.5, RED)):
        b.banner(n, x, 6.2, 1.2, 3.4, c)
    b.torch(n, -3.0, 2.4)
    b.torch(n, 3.0, 2.4)
    b.chandelier(n, -1.6, 6.4, 1.1, 8)
    b.chandelier(n, 1.6, 6.4, 1.1, 8)
    b.armor_stand(n, -5.4)
    b.armor_stand(n, 5.4)


@room('castle')
def i_cas_guard(b, n):
    b.weapon_rack(n, -2.7, 1.4)
    b.gear(n, .9, 2.1, .95, 12, 8, WOOD)
    b.col(n, (.3, .3, .34))
    b.ln(n, [.9, 1.2, .9, 0], 2)
    b.ln(n, [1.4, 1.5, 1.4, 0], 2)
    b.win(n, -.8, 2.0, .3, 1.3, 'slit')
    b.table(n, -1.2, 1.2)
    b.stool(n, -1.7)
    b.stool(n, -.7)
    b.candle(n, -1.2, .78)
    b.bunk(n, 2.7, 1.9)
    b.torch(n, .1, 2.6)


@room('castle')
def i_cas_study(b, n):
    b.iwin(n, .2, 1.4, .9, 1.4, 'castle', arch=True, frame=STONEL)
    b.rug(n, .2, 2.6, (.25, .3, .55))
    b.desk(n, -1.6, 1.8, WOODD)
    b.candle(n, -2.0, .78)
    b.col(n, (.7, .6, .4))
    b.box(n, -1.2, .78, .4, .06)
    b.chair(n, -1.6, -1, WOODD)
    b.bookshelf(n, 2.0, 1.5, 2.8, 7)
    b.globe(n, -2.7, 0, True)
    b.map_wall(n, -.8, 2.2, 1.2, .8)
    b.col(n, WOODD)
    b.ln(n, [.9, 0, 1.0, .8, 1.1, 0], 2)
    b.ln(n, [1.0, .8, 1.5, 1.4], 4)
    b.col(n, GOLD)
    b.ln(n, [1.5, 1.4, 1.62, 1.5], 3)
    b.chandelier(n, .0, 3.2, .7, 4)


@room('castle')
def i_cas_post(b, n):
    b.weapon_rack(n, -2.0, 1.6)
    b.win(n, .2, 1.6, .3, 1.5, 'slit')
    b.win(n, -.5, 1.6, .3, 1.5, 'slit') if False else None
    b.barrel(n, 1.5, 0, .85, 1.0)
    b.col(n, (.55, .4, .25))
    for dx in (-.2, 0, .2):
        b.ln(n, [1.5 + dx, 1.0, 1.5 + dx * 1.5, 1.5], 1)
        b.col(n, (.85, .85, .88))
        b.tri(n, 1.5 + dx * 1.5 - .04, 1.5, 1.5 + dx * 1.5 + .04, 1.5, 1.5 + dx * 1.5, 1.65)
        b.col(n, (.55, .4, .25))
    b.ladder(n, 2.5, 3.0)
    b.torch(n, -.5, 2.4)
    b.shield(n, -2.0, 2.7, (.2, .4, .75), .3)
    b.sack(n, .6, .8, (.55, .5, .4))


@room('castle')
def i_cas_armoury(b, n):
    b.armor_stand(n, -4.0)
    b.armor_stand(n, -2.7)
    b.weapon_rack(n, -.5, 1.8)
    for x, c in ((1.8, (.7, .12, .15)), (2.7, (.2, .4, .75)), (3.6, (.3, .55, .3))):
        b.shield(n, x, 2.4, c, .38)
    b.anvil(n, 3.6)
    b.chest(n, 1.8, 1.0)
    b.torch(n, -1.6, 2.6)
    b.torch(n, 1.2, 2.9)
    b.banner(n, .6, 3.5, 1.0, 2.2, (.7, .12, .15))


@room('castle')
def i_cas_hall(b, n):
    b.fireplace(n, -5.4, 2.8, 2.2, STONE, 2.4, True, False)
    b.col(n, (.8, .75, .65))
    for s in (-1, 1):
        b.ln(n, [-5.4 + s * .4, 4.6, -5.4 + s * 1.0, 5.4, -5.4 + s * 1.4, 5.2], 2)
    for x in (-2.2, 2.2, 5.2):
        b.iwin(n, x, 1.6, 1.1, 2.6, 'castle', arch=True, frame=STONEL)
    b.col(n, STONEL)
    b.box(n, 1.0, 0, 6.5, .3)
    b.table(n, 1.0, 6.4, .9, WOODD)
    b.bench(n, 1.0, 6.0, .5, WOODD)
    for x in (-1.2, .0, 1.2, 2.4, 3.2):
        b.col(n, GOLD)
        b.ov(n, x, .98, .12, .16)
    b.chandelier(n, -1.2, 5.7, 1.2, 8)
    b.chandelier(n, 2.8, 5.7, 1.2, 8)
    for x, c in ((-3.2, RED), (.4, (.2, .4, .75)), (4.0, RED)):
        b.banner(n, x, 6.4, 1.1, 3.0, c)
    b.torch(n, -3.0, 2.6)


@room('church')
def i_cas_chapel(b, n):
    b.iwin(n, 0, 2.2, 1.6, 3.2, 'castle', arch=True, frame=STONEL)
    b.col(n, (.8, .2, .3), .38)
    b.box(n, 0, 2.6, 1.6, .9)
    b.col(n, (.2, .4, .8), .38)
    b.box(n, 0, 4.4, 1.6, .9)
    b.col(n, (.9, .75, .2), .3)
    b.box(n, 0, 3.5, 1.6, .9)
    b.runner(n, -.45, .45)
    b.altar(n, 0, 1.8)
    b.candelabra(n, -1.5, 0)
    b.candelabra(n, 1.5, 0)
    for dy in (0, -.14, -.28):
        b.level(n, 0, dy)
        b.pew(n, -2.2, 2.2)
        b.pew(n, 2.2, 2.2)
        n.pop()
    b.banner(n, -3.0, 5.8, 1.0, 2.6, (.5, .15, .3))
    b.banner(n, 3.0, 5.8, 1.0, 2.6, (.2, .3, .6))
    b.chandelier(n, 0, 6.0, 1.0, 6)


@room('castle')
def i_cas_barracks(b, n):
    for x in (-4.0, -1.8, .4):
        b.bunk(n, x, 1.9, (.55, .3, .3), (.3, .4, .55))
    b.fireplace(n, 3.2, 1.9, 1.4, STONE, 1.6, True, True)
    b.weapon_rack(n, 4.9, 1.0)
    b.torch(n, 1.7, 2.3)
    b.chest(n, -2.9, .7) if False else None
    b.shield(n, -4.4, 2.5, (.7, .12, .15), .32)


@room('barn')
def i_cas_stables(b, n):
    for x, c in ((-4.0, (.5, .32, .2)), (-1.0, (.2, .15, .12)), (2.0, (.85, .8, .72))):
        b.horse(n, x, c, 1)
        b.stall_door(n, x, 2.4)
    b.bale(n, -3.4, 0, .8, .4)
    b.bale(n, -.4, 0, .8, .4)
    b.col(n, (.3, .45, .6))
    b.box(n, 4.7, .0, 1.6, .5)
    b.col(n, (.55, .75, .9))
    b.box(n, 4.7, .42, 1.4, .06)
    b.saddle(n, 5.4, 1.5)
    b.col(n, WOODD)
    b.box(n, 5.0, 1.45, 1.6, .06)
    b.col(n, (.3, .22, .15))
    b.ln(n, [3.8, 3.2, 3.8, 1.8], 2)
    b.ln(n, [3.55, 1.8, 4.05, 1.8], 2)
    b.torch(n, .5, 2.8)
    b.iwin(n, -2.4, 3.0, .8, .6, 'castle', beam=False, frame=WOODD)


@room('castle')
def i_cas_infirmary(b, n):
    b.iwin(n, 1.0, 1.4, 1.0, 1.2, 'castle', curtain=(.8, .85, .8), frame=STONEL)
    for x in (-4.0, -1.5):
        b.bed_rustic(n, x, 2.0, (.92, .92, .88))
    b.banner(n, -2.7, 3.3, 1.1, 2.6, WHITEW, 'cross')
    b.hang_herbs(n, -.1, 3.0, 6)
    b.hang_herbs(n, 3.0, 3.0, 5, (.55, .5, .3))
    b.table(n, .4, 1.3)
    b.col(n, WHITEW)
    b.ov(n, .1, .88, .34, .14)
    b.ov(n, .7, .86, .28, .12)
    b.cauldron(n, 2.5, True)
    b.shelf_wall(n, 4.3, 1.8, 1.6, 'jars')
    b.shelf_wall(n, 4.3, 1.2, 1.6, 'jars')
    b.candle(n, 0.4, .78)
    b.torch(n, -5.0, 2.4)


@room('castle')
def i_cas_school(b, n):
    b.iwin(n, 0, 1.4, 1.0, 1.8, 'castle', arch=True, frame=STONEL)
    for x in (-3.0, -.8, 1.4):
        b.desk(n, x, 1.4, WOODD)
        b.col(n, (.92, .88, .75))
        b.box(n, x - .2, .8, .6, .04)
        b.candle(n, x + .4, .78, .22)
        b.chair(n, x, 1, WOODD)
    b.bookshelf(n, 4.0, 1.4, 3.0, 7)
    b.bookshelf(n, -4.0, 1.4, 3.0, 7)
    b.globe(n, 2.8, 0, True)
    b.banner(n, -2.0, 3.4, .9, 2.0, (.2, .3, .6), 'book')
    b.chandelier(n, 0, 3.4, 1.0, 6)
    b.torch(n, -2.6, 2.4) if False else None


@room('market')
def i_cas_market(b, n):
    for x in (-5.5, -2.7, 0, 2.7, 5.5):
        b.col(n, (.26, .22, .2))
        b.box(n, x, 0, .2, 4.0)
    b.col(n, WOODD)
    b.box(n, 0, 3.8, 14.2, .3)
    _stall_row(b, n, (-5.5, -2.8, 0, 2.8, 5.5), 2.5, 4.6,
               [['apples', 'greens'], ['bread', 'cheese'], ['fish'], ['potato', 'oranges'], ['flowers']],
               [((.7, .12, .15), WHITEW), ((.2, .4, .75), WHITEW), ((.9, .75, .2), WHITEW), ((.3, .55, .3), WHITEW)])
    b.hang_food(n, -5.5, 3.6, 'ham')
    b.hang_food(n, 0, 3.6, 'sausage')
    b.hang_food(n, 5.5, 3.6, 'garlic')
    for x in (-4.1, -1.4, 1.4, 4.1):
        b.torch(n, x, 2.6)
    b.barrel(n, -6.6, 0, .8, 1.0)
    b.barrel(n, 6.6, 0, .8, 1.0)


# ================================================================================================ the catalogue
ISPECS = []
_IZ = {'vil': 'village', 'twn': 'town', 'cty': 'city', 'cas': 'castle'}


def I(z, label, W, H, fn, civic='room'):
    k = len([s for s in ISPECS if s['zone'] == z]) + 1
    ISPECS.append(dict(key='i%s%02d' % (z, k), building='%s%02d' % (z, k), zone=z, zname=_IZ[z], label=label, W=W, H=H, fn=fn, p={}, civic=civic))


I('vil', 'Cottage: kitchen and bedroom', 6.5, 2.7, i_vil_cottage)
I('vil', 'Farmhouse kitchen', 8.0, 3.0, i_vil_farm)
I('vil', 'Barn with hayloft', 12.0, 6.0, i_vil_barn)
I('vil', 'Windmill: millstones and gears', 6.0, 7.8, i_vil_mill)
I('vil', 'Village cellar (well house store)', 6.0, 3.0, i_vil_cellar)
I('vil', 'Inn: tavern room', 10.0, 3.4, i_vil_inn)
I('vil', 'Chapel', 8.0, 6.5, i_vil_chapel)
I('vil', 'Smithy', 8.0, 3.2, i_vil_smithy)
I('vil', 'Village SCHOOL classroom', 9.0, 3.6, i_vil_school, 'school')
I('vil', 'Village MARKET shed', 12.0, 4.2, i_vil_market, 'market')
I('vil', 'Village HOSPITAL (clinic room)', 7.0, 3.0, i_vil_clinic, 'hospital')
I('vil', 'Stone cottage living room', 6.5, 2.7, i_vil_stone)
I('twn', 'Terraced townhouse: three floors', 5.2, 8.4, i_twn_terrace)
I('twn', 'Townhouse row: kitchen, living room, bedroom', 16.05, 2.7, i_twn_row)
I('twn', 'Merchant house: trading room', 7.0, 3.2, i_twn_merchant)
I('twn', 'Bakery: oven and shop', 7.5, 3.2, i_twn_bakery, 'shop')
I('twn', 'Manor: grand hall', 9.0, 4.6, i_twn_manor)
I('twn', 'Town inn: common room', 11.0, 3.6, i_twn_inn)
I('twn', 'Church nave', 9.0, 9.0, i_twn_church, 'church')
I('twn', 'Town hall: council chamber', 12.0, 4.5, i_twn_hall, 'civic')
I('twn', 'Town SCHOOL classroom', 10.0, 3.6, i_twn_school, 'school')
I('twn', 'Town MARKET HALL interior', 16.0, 5.5, i_twn_market, 'market')
I('twn', 'Town HOSPITAL ward', 14.0, 3.2, i_twn_ward, 'hospital')
I('twn', 'Town gate: guardroom', 7.0, 3.4, i_twn_gate)
I('twn', 'Granary: storehouse', 9.0, 4.4, i_twn_granary)
I('cty', 'Apartment: living room', 8.0, 2.8, i_cty_flat)
I('cty', 'Brownstone: parlour', 7.0, 3.6, i_cty_brown)
I('cty', 'Skyscraper: open-plan office', 14.0, 3.2, i_cty_office)
I('cty', 'Office building: reception lobby', 10.0, 4.0, i_cty_lobby)
I('cty', 'Art-deco tower: grand lobby', 11.0, 6.5, i_cty_deco)
I('cty', 'Modern villa: open living space', 10.0, 3.0, i_cty_villa)
I('cty', 'Shop interior', 8.0, 3.2, i_cty_shop, 'shop')
I('cty', 'Railway station concourse', 20.0, 9.0, i_cty_station, 'station')
I('cty', 'City SCHOOL classroom', 10.0, 3.2, i_cty_school, 'school')
I('cty', 'City MARKET HALL interior', 20.0, 8.0, i_cty_market, 'market')
I('cty', 'City HOSPITAL patient room', 9.0, 3.2, i_cty_hospital, 'hospital')
I('cty', 'City hall: council chamber', 14.0, 5.0, i_cty_council, 'civic')
I('cty', 'Hotel room', 6.0, 2.8, i_cty_hotel)
I('cas', 'Keep: throne room', 12.0, 7.0, i_cas_throne)
I('cas', 'Gatehouse: guardroom and winch', 7.0, 3.4, i_cas_guard)
I('cas', 'Round tower: study', 6.0, 3.4, i_cas_study)
I('cas', 'Wall tower: archers post', 6.0, 3.2, i_cas_post)
I('cas', 'Curtain wall: armoury', 10.0, 3.6, i_cas_armoury)
I('cas', 'Great hall: banquet', 14.0, 6.5, i_cas_hall)
I('cas', 'Castle chapel', 8.0, 6.5, i_cas_chapel, 'church')
I('cas', 'Barracks', 11.0, 3.2, i_cas_barracks)
I('cas', 'Stables', 12.0, 4.0, i_cas_stables)
I('cas', 'Castle INFIRMARY (hospital)', 11.0, 3.4, i_cas_infirmary, 'hospital')
I('cas', 'Castle SCHOOL (scriptorium)', 9.0, 3.6, i_cas_school, 'school')
I('cas', 'Castle MARKET (arcade)', 14.0, 4.6, i_cas_market, 'market')
assert len(ISPECS) == 50, len(ISPECS)


def build(key, night=False):
    sp = next(s for s in ISPECS if s['key'] == key)
    return Interior(sp['key'], sp, night)


for _s in ISPECS:
    C.FACTORY[_s['key']] = (lambda s=_s: Interior(s['key'], s))
