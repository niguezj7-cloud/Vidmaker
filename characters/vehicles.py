"""Vehicles - group 5: 50 VEHICLES for the village, town, city and castle eras, in side profile (facing right), same scale as the buildings and people.

    VILLAGE  vvv01..vvv12   wheelbarrow, handcart, hay wagon, ox cart, plough, bicycle, old tractor, farm pickup, rowing boat,
                            MARKET donkey cart, AMBULANCE cart, SCHOOL wagon
    TOWN     vtn01..vtn13   stagecoach, carriage, brewer's dray, bakery van, vintage car, motorbike+sidecar, tram, steam train, SCHOOL bus,
                            MARKET truck, AMBULANCE, fire engine, canal barge
    CITY     vcy01..vcy13   sedan, hatchback, SUV, sports car, taxi, delivery van, city bus, SCHOOL bus, MARKET delivery truck, AMBULANCE,
                            fire truck, police car, metro train
    CASTLE   vcs01..vcs12   supply wagon, royal coach, knight on warhorse, battering ram, catapult, trebuchet, siege tower, longship, merchant cog,
                            MARKET cart, INFIRMARY wagon, SCHOLAR'S (school) wagon

Every settlement era has an ambulance, a school vehicle and a market vehicle to match its hospital, school and market.
Scale 19 px/m (= buildings.PXM; people at actor zoom 0.1).  Actor.r = half the height, ground at -r.  Facing right; set actor.sx = -1 to face left.
Poses: 'idle' (still) and 'drive' (wheels turn, horses/oxen walk, oars and ram swing, sirens flash, smoke puffs).  Night: vehicles.build(key, night=True)
darkens the vehicle and turns on headlights, lanterns and siren glow.
"""
import math
import random

import cinema as C
from cinema import Actor, DARK, WHITE
import buildings
from buildings import Building, PXM, _mix, _mul, arc
from buildings import (PLASTER, CREAM, WHITEW, BRICK, STONE, STONED, STONEL, TIMBER, WOOD, WOODD, THATCH, SLATE, TILE, GLASS, RED, GREEN, GOLD,
                       CONC, CONCD)

WOODL = (.74, .56, .36)
SKIN = (.93, .74, .60)
IRON = (.24, .25, .28)
TIRE = (.10, .10, .11)
WINDOW = (.60, .78, .90)
BAY, BLACK, GREY, WHITEH, CHEST, DUN = (.50, .30, .18), (.14, .12, .12), (.55, .55, .56), (.92, .90, .86), (.62, .36, .20), (.62, .52, .40)
ANIMALS = {
    # kind: body_len, body_h, neck (dx,dy), head_len, leg_up, leg_lo, ears, horns, tail
    'horse': dict(bl=2.0, bh=.85, nx=.42, ny=.62, hl=.52, up=.46, lo=.5, ear=.16, horns=False, hump=False, s=1.0),
    'ox': dict(bl=2.1, bh=.95, nx=.46, ny=.12, hl=.5, up=.38, lo=.38, ear=.12, horns=True, hump=True, s=1.0),
    'donkey': dict(bl=1.7, bh=.72, nx=.34, ny=.46, hl=.46, up=.46, lo=.5, ear=.3, horns=False, hump=False, s=1.0),
}


def _pit(p, a, b, c):
    def sgn(p1, p2, p3):
        return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
    d1, d2, d3 = sgn(p, a, b), sgn(p, b, c), sgn(p, c, a)
    neg = d1 < 0 or d2 < 0 or d3 < 0
    pos = d1 > 0 or d2 > 0 or d3 > 0
    return not (neg and pos)


class Vehicle(Building):
    """One vehicle. spec = dict(label, zone, W, H (metres), fn, p, speed, civic)."""
    layer = 'bg'

    def __init__(self, name, spec, night=False):
        self.sp, self.night = spec, night
        self.P, self.W, self.H = PXM, float(spec['W']), float(spec['H'])
        self.mid = self.H / 2.0
        self.rng = random.Random(name)
        self.flags, self.puffs, self.rots = [], [], []
        self.wheels, self.beasts, self.blinks, self.swings = [], [], [], []
        self.speed = float(spec.get('speed', 8.0))
        Actor.__init__(self, name, self.H * PXM / 2.0, z=1)

    def build(self, n):
        self.frame(n)
        n.col((0, 0, 0), .18)
        self.ov(n, 0, .03, self.W * .94, .22)
        self.sp['fn'](self, n, **self.sp['p'])
        n.pop()

    # ------------------------------------------------------------------ geometry helpers
    def shape(self, n, pts):
        """Fill a simple (possibly concave) polygon given as flat metres: ear clipping."""
        P = [(pts[i], pts[i + 1]) for i in range(0, len(pts), 2)]
        if sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) < 0:
            P.reverse()
        idx = list(range(len(P)))
        guard = 0
        while len(idx) > 3 and guard < 400:
            guard += 1
            for k in range(len(idx)):
                i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
                a, b, c = P[i0], P[i1], P[i2]
                if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 1e-9:
                    continue
                if any(_pit(P[j], a, b, c) for j in idx if j not in (i0, i1, i2)):
                    continue
                self.tri(n, a[0], a[1], b[0], b[1], c[0], c[1])
                idx.pop(k)
                break
            else:
                break
        if len(idx) == 3:
            a, b, c = P[idx[0]], P[idx[1]], P[idx[2]]
            self.tri(n, a[0], a[1], b[0], b[1], c[0], c[1])

    def limb(self, n, x0, y0, x1, y1, w0, w1):
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        self.poly(n, [x0 + nx * w0 / 2, y0 + ny * w0 / 2, x1 + nx * w1 / 2, y1 + ny * w1 / 2, x1 - nx * w1 / 2, y1 - ny * w1 / 2, x0 - nx * w0 / 2,
                      y0 - ny * w0 / 2])
        self.ov(n, x0, y0, w0, w0)
        self.ov(n, x1, y1, w1, w1)

    def wheel(self, n, cx, cy, r, kind='car', c=None):
        """kind: car (tyre + rim), spoke (wooden cart wheel), spoke_w (thin wire/bicycle), tractor (big treaded), solid (iron wheel), tram."""
        P = self.P
        n.push()
        n.tr(cx * P, (cy - self.mid) * P)
        R = n.rot(0)
        if kind == 'car':
            self.col(n, TIRE)
            n.ell(0, 0, 2 * r * P, 2 * r * P)
            self.col(n, c or (.78, .8, .84))
            n.ell(0, 0, 1.2 * r * P, 1.2 * r * P)
            self.col(n, (.55, .57, .6))
            n.ell(0, 0, .5 * r * P, .5 * r * P)
            self.col(n, (.35, .36, .4))
            for k in range(5):
                a = math.radians(k * 72)
                n.line([0, 0, math.cos(a) * r * .55 * P, math.sin(a) * r * .55 * P], 3)
        elif kind == 'whitewall':
            self.col(n, TIRE)
            n.ell(0, 0, 2 * r * P, 2 * r * P)
            self.col(n, (.95, .94, .9))
            n.ell(0, 0, 1.5 * r * P, 1.5 * r * P)
            self.col(n, TIRE)
            n.ell(0, 0, 1.25 * r * P, 1.25 * r * P)
            self.col(n, c or (.8, .75, .6))
            n.ell(0, 0, 1.0 * r * P, 1.0 * r * P)
            self.col(n, (.5, .5, .52))
            n.ell(0, 0, .32 * r * P, .32 * r * P)
            self.col(n, (.35, .35, .38))
            for k in range(6):
                a = math.radians(k * 60)
                n.line([0, 0, math.cos(a) * r * .95 * P, math.sin(a) * r * .95 * P], 2)
        elif kind in ('spoke', 'spoke_w'):
            wd = 2 if kind == 'spoke' else 1
            rim = c or (WOODD if kind == 'spoke' else (.7, .72, .76))
            self.col(n, rim)
            n.line([math.cos(math.radians(a)) * r * P if i == 0 else 0 for i, a in enumerate((0,))] + [0, 0], 1) if False else None
            pts = []
            for k in range(33):
                a = math.radians(k * 360 / 32.0)
                pts += [math.cos(a) * r * P, math.sin(a) * r * P]
            n.line(pts, 4 if kind == 'spoke' else 2)
            if kind == 'spoke':
                self.col(n, IRON)
                n.line([math.cos(math.radians(k * 360 / 32.0)) * r * 1.02 * P if i % 2 == 0 else math.sin(math.radians(k * 360 / 32.0)) * r * 1.02 * P
                        for k in range(33) for i in range(2)], 1)
            self.col(n, rim)
            ns = 12 if kind == 'spoke' else 18
            for k in range(ns):
                a = math.radians(k * 360.0 / ns)
                n.line([0, 0, math.cos(a) * r * P, math.sin(a) * r * P], wd)
            self.col(n, IRON)
            n.ell(0, 0, .22 * r * P + 2, .22 * r * P + 2)
            if kind == 'spoke_w':
                self.col(n, TIRE, .0)
        elif kind == 'tractor':
            self.col(n, TIRE)
            n.ell(0, 0, 2 * r * P, 2 * r * P)
            self.col(n, (.2, .2, .22))
            for k in range(18):
                a = math.radians(k * 20)
                n.line([math.cos(a) * r * .8 * P, math.sin(a) * r * .8 * P, math.cos(a + .1) * r * P, math.sin(a + .1) * r * P], 3)
            self.col(n, c or (.8, .2, .15))
            n.ell(0, 0, 1.0 * r * P, 1.0 * r * P)
            self.col(n, (.3, .3, .32))
            n.ell(0, 0, .3 * r * P, .3 * r * P)
        elif kind in ('solid', 'tram'):
            self.col(n, c or IRON)
            n.ell(0, 0, 2 * r * P, 2 * r * P)
            self.col(n, _mul(c or IRON, 1.5))
            n.ell(0, 0, 1.5 * r * P, 1.5 * r * P)
            self.col(n, c or IRON)
            for k in range(8):
                a = math.radians(k * 45)
                n.line([0, 0, math.cos(a) * r * .95 * P, math.sin(a) * r * .95 * P], 3)
            self.col(n, (.7, .7, .74))
            n.ell(r * .55 * P, 0, .14 * r * P + 3, .14 * r * P + 3)
            self.col(n, _mul(c or IRON, .6))
            n.ell(0, 0, .3 * r * P, .3 * r * P)
        n.pop()
        self.wheels.append((R, r))

    def arch(self, n, cx, cy, r, c=(.08, .08, .09)):
        self.col(n, c)
        self.ov(n, cx, cy, 2 * r + .1, 2 * r + .1)

    # ------------------------------------------------------------------ people and lights
    def driver(self, n, x, y, shirt=(.35, .5, .65), hat=None, face=1):
        """A seated person from the side (y = seat height)."""
        self.col(n, shirt)
        self.poly(n, [x - .16 * face, y, x + .1 * face, y, x + .12 * face, y + .52, x - .1 * face, y + .55])
        self.ov(n, x, y + .5, .3, .3)
        self.col(n, SKIN)
        self.ov(n, x + .03 * face, y + .72, .24, .26)
        self.col(n, (.25, .17, .1))
        self.ov(n, x - .03 * face, y + .78, .22, .16)
        if hat == 'straw':
            self.col(n, (.86, .74, .4))
            self.ov(n, x, y + .84, .6, .12)
            self.ov(n, x, y + .9, .26, .16)
        elif hat == 'cap':
            self.col(n, (.2, .22, .3))
            self.ov(n, x, y + .88, .28, .12)
            self.box(n, x + .12 * face, y + .84, .14, .04)
        elif hat == 'top':
            self.col(n, (.12, .12, .14))
            self.box(n, x, y + .86, .24, .26)
            self.ov(n, x, y + .86, .4, .08)
        elif hat == 'helmet':
            self.col(n, (.8, .7, .2))
            self.ov(n, x, y + .86, .3, .2)
        elif hat == 'peaked':
            self.col(n, (.15, .18, .3))
            self.ov(n, x, y + .88, .3, .13)
            self.box(n, x + .13 * face, y + .84, .16, .03)

    def headlight(self, n, x, y, dirn=1, color=(1.0, .95, .75), beam=7.0, r=.16):
        n.col(color)
        self.ov(n, x, y, r * 2, r * 2)
        if self.night:
            n.col((1.0, .95, .7), .16)
            self.poly(n, [x, y + .1, x + dirn * beam, y + 1.0, x + dirn * beam, y - .55, x, y - .1])
            n.col((1.0, .95, .7), .12)
            self.poly(n, [x, y + .06, x + dirn * beam * .55, y + .5, x + dirn * beam * .55, y - .3, x, y - .06])
            n.col((1.0, .95, .7), .2)
            self.ov(n, x, y, r * 5, r * 5)

    def taillight(self, n, x, y, w=.12, h=.2):
        n.col((.95, .15, .12) if not self.night else (1.0, .25, .2))
        self.box(n, x, y, w, h)
        if self.night:
            n.col((1, .2, .15), .25)
            self.ov(n, x, y + h / 2.0, .6, .6)

    def lantern(self, n, x, y, s=1.0):
        self.col(n, (.2, .2, .22))
        self.box(n, x, y, .14 * s, .22 * s)
        n.col((1.0, .85, .4))
        self.box(n, x, y + .02, .1 * s, .16 * s)
        if self.night:
            n.col((1.0, .85, .4), .2)
            self.ov(n, x, y + .1, 1.4 * s, 1.4 * s)

    def siren(self, n, x, y, w=.5):
        P = self.P
        for k, c in enumerate(((1.0, .1, .1), (.2, .4, 1.0))):
            n.push()
            n.tr((x + (k - .5) * w * .5) * P, (y - self.mid) * P)
            S = n.scl(1, 1)
            n.col(c)
            n.ell(0, 0, w * .5 * P, w * .34 * P)
            n.col(c, .30 if self.night else .10)
            n.ell(0, 0, w * (2.4 if self.night else 1.3) * P, w * (2.4 if self.night else 1.3) * P)
            n.pop()
            self.blinks.append((S, k))

    # ------------------------------------------------------------------ animals
    def beast(self, n, x, kind='horse', color=BAY, s=1.0, mane=None, harness=True):
        """A walking horse / ox / donkey in profile, body centre at x, hooves on the ground. Returns (nose x, chest x)."""
        P = self.P
        a = ANIMALS[kind]
        s = s * a['s']
        dark = _mul(color, .62)
        mane = mane or _mul(color, .45)
        bl, bh = a['bl'] * s, a['bh'] * s
        legh = (a['up'] + a['lo']) * s
        by = legh + bh * .38
        n.push()
        n.tr(x * P, 0)
        info = dict(legs=[], tail=None, head=None, kind=kind)
        for hx, front in ((bl * .32, True), (-bl * .34, False)):
            self._leg(n, hx + .12 * s, legh, a, s, dark, front, info, 1)
        self.col(n, color)
        self.ov(n, 0, by, bl, bh)
        self.ov(n, bl * .3, by - .02 * s, bl * .5, bh * 1.08)
        self.ov(n, -bl * .32, by + .02 * s, bl * .46, bh * 1.04)
        if a['hump']:
            self.ov(n, bl * .28, by + bh * .5, bl * .3, bh * .36)
        self.col(n, _mul(color, 1.14), .5)
        self.ov(n, 0, by + bh * .22, bl * .75, bh * .3)
        self.col(n, dark, .35)
        self.ov(n, 0, by - bh * .3, bl * .8, bh * .3)
        for hx, front in ((bl * .32, True), (-bl * .34, False)):
            self._leg(n, hx, legh, a, s, color, front, info, 0)
        # tail
        n.push()
        n.tr(-bl * .5 * P, (by + bh * .25 - self.mid) * P)
        TR = n.rot(0)
        m0 = self.mid
        self.mid = 0
        self.col(n, mane if kind != 'ox' else dark)
        if kind == 'ox':
            self.limb(n, 0, 0, -.12 * s, -.9 * s, .07 * s, .05 * s)
            self.ov(n, -.12 * s, -.98 * s, .18 * s, .3 * s)
        else:
            self.poly(n, [0, 0, -.1 * s, .02, -.3 * s, -.5 * s, -.28 * s, -1.0 * s, -.12 * s, -1.0 * s, -.06 * s, -.4 * s])
        self.mid = m0
        n.pop()
        info['tail'] = TR
        # neck
        hx0, hy0 = bl * .42, by + bh * .32
        hx1, hy1 = hx0 + a['nx'] * s, hy0 + a['ny'] * s
        self.col(n, color)
        self.limb(n, hx0, hy0, hx1, hy1, bh * .72, bh * .38)
        if kind != 'ox':
            self.col(n, mane)
            self.poly(n, [hx0 - .08 * s, hy0 + bh * .32, hx1 - .12 * s, hy1 + .2 * s, hx1 - .02 * s, hy1 + .24 * s, hx0 + .1 * s, hy0 + bh * .38])
        # head (own node, local metres)
        n.push()
        n.tr(hx1 * P, (hy1 - self.mid) * P)
        HR = n.rot(0)
        self.mid = 0
        ang = -42 if kind != 'ox' else -70
        n.push()
        n.rot(ang)
        self.col(n, color)
        self.limb(n, 0, 0, a['hl'] * s, 0, .30 * s, .2 * s)
        self.col(n, _mul(color, 1.25) if kind != 'ox' else (.9, .82, .78), .9)
        self.ov(n, a['hl'] * s, 0, .2 * s, .2 * s)
        self.col(n, DARK)
        self.ov(n, a['hl'] * s + .03 * s, .02 * s, .04 * s, .04 * s)
        self.ov(n, .12 * s, .06 * s, .06 * s, .06 * s)
        n.pop()
        e = a['ear'] * s
        self.col(n, color)
        self.tri(n, -.1 * s, .05 * s, .04 * s, .09 * s, -.12 * s, .08 * s + e)
        if a['horns']:
            self.col(n, (.9, .88, .78))
            self.poly(n, [-.1 * s, .02 * s, -.02 * s, .08 * s, .1 * s, .36 * s, .04 * s, .38 * s])
        self.mid = m0
        n.pop()
        info['head'] = HR
        if harness:
            self.col(n, (.35, .2, .12))
            self.limb(n, hx0 + .05 * s, hy0 - .05 * s, hx0 + .12 * s, by - bh * .48, .16 * s, .16 * s)
            self.col(n, GOLD)
            self.ov(n, hx0 + .1 * s, by + .12 * s, .1 * s, .1 * s)
            self.col(n, (.3, .18, .1))
            self.ln(n, [-bl * .2, by + bh * .44, bl * .35, by + bh * .44], 3)
            self.ln(n, [bl * .35, by + bh * .1, bl * .2, by - bh * .46], 2)
        n.pop()
        self.beasts.append(info)
        return (x + hx1 + a['hl'] * s, x + bl * .5)

    def _leg(self, n, hx, legh, a, s, color, front, info, far):
        P = self.P
        up, lo = a['up'] * s, a['lo'] * s
        m0 = self.mid
        n.push()
        n.tr(hx * P, (legh - m0) * P)
        U = n.rot(0)
        self.mid = 0
        self.col(n, color)
        self.limb(n, 0, 0, 0, -up, .26 * s if front else .3 * s, .13 * s)
        n.push()
        n.tr(0, -up * P)
        L = n.rot(0)
        self.col(n, color)
        self.limb(n, 0, 0, 0, -lo + .1 * s, .12 * s, .09 * s)
        self.col(n, (.16, .13, .12))
        self.box(n, .02 * s, -lo, .2 * s, .11 * s)
        n.pop()
        self.mid = m0
        n.pop()
        info['legs'].append((U, L, front, far))

    def animate(self, t):
        drive = getattr(self, 'pose', 'idle') == 'drive'
        for R, S, ph in self.flags:
            R.angle = 7 * math.sin(t * 3.2 + ph)
            S.xyz = (1 + .08 * math.sin(t * 5 + ph), 1, 1)
        for T, S, x0, y0, ph in self.puffs:
            u = ((t * (.35 if drive else .15)) + ph) % 1.0
            T.xy = (x0 - (u * 2.0 * PXM if drive else 0) + math.sin(u * 7 + ph * 5) * .4 * PXM, y0 + u * 3.0 * PXM)
            sc = .45 + u * 1.3
            S.xyz = (sc, sc, 1)
        for R, spd in self.rots:
            R.angle = (-(t * spd * 30.0) % 360.0) if drive else 0.0
        for R, r in self.wheels:
            R.angle = (-(t * self.speed) / r * 57.2958) % 360.0 if drive else 0.0
        for info in self.beasts:
            om = self.speed * 3.3
            ph = t * om
            for i, (U, L, front, off) in enumerate(info['legs']):
                if drive:
                    q = ph + (0 if front else math.pi) + (math.pi * .5 if off else 0) + (0 if i % 2 == 0 else .0)
                    U.angle = 24 * math.sin(q) * (1 if front else .85)
                    flex = max(0.0, math.sin(q + 1.0))
                    L.angle = (-40 * flex) if front else (34 * flex)
                else:
                    U.angle, L.angle = 0, 0
            info['tail'].angle = (8 * math.sin(t * 2.3) + (6 if drive else 0)) if info['tail'] is not None else 0
            info['head'].angle = (3 * math.sin(ph * 2 + 1) if drive else 2 * math.sin(t * .9))
        for S, k in self.blinks:
            on = (math.sin(t * 11.0) > 0) == (k == 0)
            S.xyz = (1, 1 if on else 0, 1)
        for R, amp, spd, ph in self.swings:
            R.angle = amp * math.sin(t * spd + ph) if drive else amp * .15 * math.sin(t * spd * .4 + ph)

    # ------------------------------------------------------------------ car bodies
    def car_profile(self, L=4.5, gc=.2, bh=.82, rh=1.42, hood=1.1, wind=.85, roof=1.1, rear=.7, trunk=.7, trunk_h=None, nose=.08, tail=.0):
        """Return the body outline and the glass polygon of a side-view car (front at +x)."""
        trunk_h = trunk_h or bh
        x0, x1 = -L / 2.0, L / 2.0
        xw1 = x1 - hood
        xw2 = xw1 - wind
        xr2 = xw2 - roof
        xr1 = xr2 - rear
        body = [x1, gc + .12, x1, bh - .3, x1 - .22 + nose, bh - .08, xw1, bh, xw2, rh, xr2, rh, xr1, trunk_h + .02, x0 + tail, trunk_h - .02,
                x0, trunk_h - .2, x0, gc + .12]
        glass = [xw1 - .02, bh + .05, xw2 + .05, rh - .08, xr2 - .03, rh - .08, xr1 + .03, trunk_h + .06]
        return body, glass, dict(xw1=xw1, xw2=xw2, xr2=xr2, xr1=xr1, x0=x0, x1=x1)

    def car(self, n, L=4.5, color=(.7, .12, .15), wb=2.7, r=.33, kind='sedan', wk='car', wc=None, **kw):
        body, glass, k = self.car_profile(L, **kw)
        gc = kw.get('gc', .2)
        self.col(n, color)
        self.shape(n, body)
        self.col(n, _mul(color, .72), .6)
        self.shape(n, [k['x1'], gc + .12, k['x0'], gc + .12, k['x0'], gc + .34, k['x1'], gc + .34])
        self.col(n, (1, 1, 1), .16)
        self.poly(n, [k['xw1'], kw.get('bh', .82), k['xw2'], kw.get('rh', 1.42), k['xw2'] - .5, kw.get('rh', 1.42) - .02, k['xw1'] - 1.2, kw.get('bh', .82) + .02])
        # glass and pillars
        n.col(self.tint(WINDOW) if not self.night else (.22, .3, .42))
        self.poly(n, glass)
        xm = (k['xw2'] + k['xr2']) / 2.0
        self.col(n, color)
        self.box(n, xm - .1, kw.get('bh', .82) + .04, .09, kw.get('rh', 1.42) - kw.get('bh', .82) - .12)
        # doors, handles, bumpers
        self.col(n, _mul(color, .6), .8)
        self.ln(n, [xm - .06, .35, xm - .06, kw.get('bh', .82)], 1)
        self.ln(n, [k['xw1'] + .1, .34, k['xw1'] + .1, kw.get('bh', .82) - .02], 1)
        self.ln(n, [k['xr1'] + .3, .34, k['xr1'] + .3, kw.get('bh', .82) - .02], 1)
        self.col(n, (.85, .85, .88))
        self.box(n, xm + .35, kw.get('bh', .82) - .14, .22, .04)
        self.col(n, (.16, .16, .18))
        self.box(n, k['x1'] - .04, gc + .1, .2, .22)
        self.box(n, k['x0'] + .04, gc + .1, .2, .22)
        for cx in (wb / 2.0 + .1 + (L / 2.0 - wb / 2.0 - 1.2) * 0, -wb / 2.0 - .1 + 0):
            pass
        fx, rx = k['x1'] - .95, k['x0'] + .95
        for cx in (fx, rx):
            self.arch(n, cx, r + gc - .08, r + .02)
            self.wheel(n, cx, r + gc - .08, r, wk, wc)
        self.headlight(n, k['x1'] - .06, kw.get('bh', .82) - .32)
        self.taillight(n, k['x0'] + .04, kw.get('bh', .82) - .34)
        return k


# ================================================================================================ shared drawing helpers
def sack(b, n, x, y, s=1.0, c=(.82, .74, .56)):
    b.col(n, c)
    b.ov(n, x, y + .3 * s, .56 * s, .6 * s)
    b.col(n, _mul(c, .8))
    b.box(n, x, y + .52 * s, .2 * s, .1 * s)


def man(b, n, x, y=0.0, shirt=(.35, .5, .65), pants=(.3, .28, .25), hat=None, walk=0):
    """A standing person (1.75 m) from the side."""
    b.col(n, pants)
    b.limb(n, x, y + .95, x + .12 * walk, y + .05, .17, .13)
    b.limb(n, x, y + .95, x - .12 * walk, y + .05, .17, .13)
    b.col(n, (.2, .15, .1))
    b.ov(n, x + .12 * walk + .06, y + .04, .22, .09)
    b.ov(n, x - .12 * walk + .06, y + .04, .22, .09)
    b.col(n, shirt)
    b.poly(n, [x - .17, y + .9, x + .14, y + .9, x + .16, y + 1.52, x - .14, y + 1.55])
    b.col(n, SKIN)
    b.ov(n, x, y + 1.66, .22, .24)
    b.col(n, (.25, .17, .1))
    b.ov(n, x - .04, y + 1.72, .2, .14)
    if hat == 'straw':
        b.col(n, (.86, .74, .4))
        b.ov(n, x, y + 1.78, .6, .1)
    elif hat == 'cap':
        b.col(n, (.2, .22, .3))
        b.ov(n, x, y + 1.78, .26, .12)
    elif hat == 'helmet':
        b.col(n, (.8, .7, .2))
        b.ov(n, x, y + 1.78, .3, .2)
    b.col(n, shirt)
    b.limb(n, x, y + 1.45, x + .3, y + 1.15, .1, .08)


def kid(b, n, x, y, c, hair=(.25, .17, .1), wave=False):
    b.col(n, c)
    b.poly(n, [x - .14, y, x + .14, y, x + .12, y + .42, x - .12, y + .42])
    b.col(n, SKIN)
    b.ov(n, x, y + .56, .24, .26)
    b.col(n, hair)
    b.ov(n, x - .02, y + .62, .24, .16)
    if wave:
        b.col(n, SKIN)
        b.limb(n, x + .1, y + .36, x + .3, y + .78, .07, .06)


def plank_box(b, n, x0, x1, y0, h, c=WOOD, slat=.3):
    b.col(n, c)
    b.box(n, (x0 + x1) / 2.0, y0, x1 - x0, h)
    b.col(n, _mul(c, .7), .7)
    x = x0 + slat
    while x < x1 - .05:
        b.ln(n, [x, y0, x, y0 + h], 1)
        x += slat
    b.col(n, _mul(c, .62))
    b.box(n, (x0 + x1) / 2.0, y0 + h - .05, x1 - x0, .06)
    b.col(n, _mul(c, 1.15), .5)
    b.box(n, (x0 + x1) / 2.0, y0 + h * .55, x1 - x0, .03)


def cart_bed(b, n, x0, x1, yb, side=.5, c=WOOD):
    b.col(n, _mul(c, .65))
    b.box(n, (x0 + x1) / 2.0, yb - .14, x1 - x0, .16)
    plank_box(b, n, x0, x1, yb, side, c)


def axle_wheels(b, n, specs, kind='spoke'):
    for x, r in specs:
        b.col(n, _mul(IRON, 1.2))
        b.box(n, x, r - .04, .08, .08)
        b.wheel(n, x, r, r, kind)


def shaft(b, n, x_back, y_back, x_front, y_front, c=WOODD):
    b.col(n, c)
    b.ln(n, [x_back, y_back, x_front, y_front], 4)


def canvas_cover(b, n, x0, x1, y0, h, c=(.93, .91, .82), rise=1.1):
    cx, w = (x0 + x1) / 2.0, x1 - x0
    b.col(n, c)
    b.box(n, cx, y0, w, h)
    b.poly(n, arc(cx, y0 + h, w / 2.0, rise, 0, 180, 18))
    b.col(n, _mul(c, .78), .6)
    for k in range(1, 6):
        xx = x0 + k * w / 6.0
        dy = rise * math.sqrt(max(0.0, 1 - ((xx - cx) / (w / 2.0)) ** 2))
        b.ln(n, [xx, y0, xx, y0 + h + dy], 1)
    b.col(n, (1, 1, 1), .14)
    b.poly(n, arc(cx, y0 + h, w / 2.0, rise, 180, 100, 8) + [cx - w * .4, y0 + h])


# ================================================================================================ VILLAGE
def v_wheelbarrow(b, n):
    b.col(n, (.35, .5, .3))
    b.poly(n, [-.25, .62, .6, .62, .46, .3, -.08, .3])
    b.col(n, (.5, .36, .22))
    b.ov(n, .17, .66, .8, .3)
    b.col(n, WOODD)
    b.ln(n, [-.12, .36, -.9, .6], 4)
    b.ln(n, [-.05, .32, .72, .26], 3)
    b.ln(n, [-.12, .3, -.2, 0], 3)
    b.ln(n, [-.06, .3, .0, 0], 3)
    b.col(n, GREY)
    b.box(n, -.92, .6, .2, .05)
    b.wheel(n, .72, .24, .24, 'spoke_w', (.4, .3, .2))


def v_handcart(b, n):
    cart_bed(b, n, -1.2, 1.0, .62, .45, WOOD)
    sack(b, n, -.5, .84, 1.0)
    sack(b, n, .1, .84, 1.0, (.7, .6, .4))
    b.crate(n, .65, .84, .5, .25, (.85, .3, .2))
    shaft(b, n, 1.0, .72, 1.85, .56)
    shaft(b, n, 1.85, .56, 2.0, .62)
    b.col(n, WOODD)
    b.ln(n, [-1.2, .6, -1.5, .15], 3)
    axle_wheels(b, n, [(-.1, .52)])


def v_hay_wagon(b, n):
    b.col(n, (.86, .74, .32))
    b.ov(n, -2.1, 2.0, 5.6, 2.6)
    b.col(n, (.7, .58, .22), .7)
    for k in range(14):
        xx = -4.6 + k * .4
        b.ln(n, [xx, 1.2 + (k % 3) * .2, xx + .3, 2.4 + (k % 4) * .2], 1)
    cart_bed(b, n, -5.0, .9, .95, .55, WOOD)
    b.col(n, WOODD)
    b.box(n, .2, 1.1, .7, .1)
    b.ln(n, [-3.2, 3.0, -2.6, 1.4], 2)
    b.ln(n, [-3.35, 3.0, -3.05, 3.0], 2)
    b.driver(n, .3, 1.2, (.45, .55, .35), 'straw')
    shaft(b, n, .9, 1.05, 3.9, 1.15)
    b.beast(n, 3.5, 'horse', BAY)
    axle_wheels(b, n, [(-3.6, .8), (-.2, .56)])


def v_ox_cart(b, n):
    cart_bed(b, n, -3.4, -.2, .85, .5, WOOD)
    b.barrel(n, -2.9, 1.0, .8, 1.0)
    b.barrel(n, -2.1, 1.0, .8, 1.0)
    sack(b, n, -1.2, 1.0, 1.1)
    sack(b, n, -.7, 1.0, 1.0, (.7, .6, .4))
    shaft(b, n, -.2, .9, 2.8, 1.3)
    b.driver(n, -.4, 1.05, (.55, .35, .3), 'straw') if False else None
    b.beast(n, 2.6, 'ox', (.5, .38, .28))
    axle_wheels(b, n, [(-1.9, .72)])
    man(b, n, -3.9, 0, (.55, .4, .3), hat='straw', walk=1)


def v_plough(b, n):
    b.col(n, (.42, .3, .2))
    b.ov(n, -3.7, .14, 1.4, .36)
    b.ov(n, -4.6, .1, 1.0, .24)
    b.beast(n, 1.4, 'ox', (.55, .38, .26))
    b.col(n, WOODD)
    b.ln(n, [1.9, 1.35, -2.9, .6], 5)
    b.ln(n, [-2.9, .6, -4.0, 1.5], 4)
    b.ln(n, [-2.9, .6, -3.6, 1.55], 4)
    b.col(n, IRON)
    b.poly(n, [-3.3, .0, -2.5, .12, -2.7, .65, -3.2, .5])
    b.col(n, (.5, .5, .55))
    b.tri(n, -3.6, .0, -2.95, .0, -3.3, .3)
    b.ln(n, [-1.2, .75, -1.2, .0], 3)
    man(b, n, -4.5, 0, (.55, .45, .35), hat='straw', walk=1)
    b.col(n, SKIN)
    b.ln(n, [-4.3, 1.3, -3.9, 1.4], 4)


def v_bicycle(b, n):
    for x in (-.62, .62):
        b.wheel(n, x, .34, .34, 'spoke_w', (.75, .76, .8))
    b.col(n, (.6, .15, .15))
    for pts in ([-.62, .34, -.05, .3], [-.05, .3, -.2, .84], [-.2, .84, .42, .84], [-.05, .3, .38, .72], [-.62, .34, -.2, .84], [.42, .9, .62, .34]):
        b.ln(n, pts, 3)
    b.col(n, (.2, .2, .22))
    b.ln(n, [.42, .9, .38, 1.02, .52, 1.06], 3)
    b.box(n, -.22, .86, .3, .06)
    b.col(n, (.7, .55, .3))
    b.box(n, .62, .78, .26, .2)
    b.col(n, (.3, .3, .34))
    b.ln(n, [-.05, .3, .12, .2], 3)
    b.driver(n, -.14, .88, (.3, .45, .6), 'cap')
    b.col(n, (.3, .28, .25))
    b.ln(n, [-.12, .95, .1, .5, .12, .2], 4)
    b.col(n, (.3, .45, .6))
    b.ln(n, [0, 1.35, .38, 1.1], 3)


def v_tractor(b, n):
    red = (.75, .16, .12)
    b.col(n, (.25, .25, .28))
    b.box(n, .2, .75, 2.6, .25)
    b.col(n, red)
    b.shape(n, [1.9, .8, 1.9, 1.45, 1.6, 1.58, .45, 1.58, .3, 1.15, .3, .8])
    b.col(n, _mul(red, .75))
    b.box(n, 1.88, 1.0, .1, .5)
    b.col(n, (.8, .8, .82))
    for k in range(4):
        b.ln(n, [1.93, 1.05 + k * .12, 1.93, 1.12 + k * .12], 1)
    b.col(n, red)
    b.shape(n, [-.2, .9, -.2, 1.5, -.9, 1.5, -1.3, 1.05, -1.3, .9])
    b.col(n, (.25, .25, .28))
    b.box(n, -.7, 1.12, .8, .12)
    b.ln(n, [-.7, 1.2, -.7, 1.5], 2) if False else None
    b.col(n, (.3, .3, .34))
    b.ln(n, [.15, 1.3, .15, 1.95], 3)
    b.ln(n, [.0, 1.95, .35, 1.95], 3)
    b.driver(n, -.7, 1.24, (.4, .5, .35), 'straw')
    b.col(n, (.2, .2, .22))
    b.ln(n, [.15, 1.0, -.1, 1.5], 4) if False else None
    b.col(n, (.5, .5, .55))
    b.ln(n, [1.35, 1.58, 1.35, 2.3], 5)
    b.smoke(n, 1.35, 2.35)
    b.wheel(n, -1.1, .78, .78, 'tractor', (.75, .2, .15))
    b.wheel(n, 1.45, .42, .42, 'tractor', (.75, .2, .15))
    b.headlight(n, 1.92, 1.25, 1, (1.0, .95, .7), 6.0, .14)


def v_pickup(b, n):
    c = (.35, .5, .38)
    plank_box(b, n, -2.6, -.5, .45, .7, WOODL, .4)
    for x in (-2.0, -1.2):
        b.col(n, (.84, .72, .3))
        b.box(n, x, 1.15, .7, .45)
    b.col(n, c)
    b.shape(n, [2.5, .3, 2.5, .9, 1.7, 1.0, 1.1, 1.0, .75, 1.72, -.35, 1.72, -.45, 1.0, -.45, .3])
    b.col(n, _mul(c, .7))
    b.box(n, 0, .3, 5.0, .18)
    n.col(b.tint(WINDOW))
    b.poly(n, [1.05, 1.1, .8, 1.62, -.3, 1.62, -.38, 1.1])
    b.col(n, c)
    b.box(n, .3, 1.12, .08, .56)
    b.col(n, _mul(c, .6))
    b.ln(n, [.3, .36, .3, 1.0], 1)
    b.ln(n, [1.4, .36, 1.4, 1.0], 1)
    b.col(n, (.7, .7, .72))
    b.box(n, 2.46, .45, .18, .2)
    b.arch(n, 1.7, .4, .42)
    b.arch(n, -1.6, .4, .42)
    b.wheel(n, 1.7, .4, .38, 'car')
    b.wheel(n, -1.6, .4, .38, 'car')
    b.headlight(n, 2.45, .8, 1, (1.0, .95, .75), 6.5, .14)
    b.taillight(n, -2.58, .8)
    b.driver(n, .2, 1.0, (.5, .4, .3), 'straw')


def v_rowboat(b, n):
    b.col(n, (.25, .5, .68), .55)
    b.ov(n, 0, .14, 5.4, .5)
    b.col(n, (.65, .45, .28))
    b.shape(n, [-2.1, .72, -1.8, .3, -1.2, .12, 1.2, .12, 1.9, .34, 2.2, .78, 1.0, .62, -1.0, .62])
    b.col(n, (.45, .3, .18))
    b.ln(n, [-2.1, .72, -1.0, .62, 1.0, .62, 2.2, .78], 3)
    b.col(n, WOODD)
    b.box(n, .0, .4, 1.2, .08)
    b.box(n, -1.0, .38, .5, .06)
    b.driver(n, -.1, .46, (.7, .3, .25), 'straw')
    for x0, ph in ((-.2, 0.0), (.4, 0.4)):
        n.push()
        n.tr(x0 * b.P, (.7 - b.mid) * b.P)
        R = n.rot(0)
        b.col(n, WOODD)
        n.line([-.6 * b.P, .5 * b.P, 1.1 * b.P, -.5 * b.P], 4)
        b.col(n, (.6, .45, .3))
        n.ell(1.15 * b.P, -.55 * b.P, .5 * b.P, .2 * b.P)
        n.pop()
        b.swings.append((R, 14, 3.2, ph))
    b.col(n, (1, 1, 1), .5)
    for x in (-2.5, 2.6):
        b.ln(n, [x, .22, x + .4, .22], 2)


def v_market_cart(b, n):
    cart_bed(b, n, -3.0, .6, .8, .4, WOODL)
    for x in (-2.5, -1.7):
        b.crate(n, x, .94, .75, .3, (.85, .25, .2))
    b.crate(n, -.9, .94, .75, .3, (.95, .7, .2))
    b.crate(n, -.1, .94, .75, .3, (.45, .7, .3))
    b.col(n, WOODD)
    for x in (-2.9, .5):
        b.box(n, x, .94, .1, 1.7)
    b.awning(n, -1.2, 2.5, 3.9, .85, (.8, .25, .2), WHITEW, 8)
    b.hang_basket(n, -2.2, 2.5) if hasattr(b, 'hang_basket') else None
    b.col(n, (.7, .55, .3))
    b.poly(n, [-2.4, 2.45, -2.0, 2.45, -2.05, 2.1, -2.35, 2.1])
    b.col(n, (.95, .9, .6))
    b.ov(n, -.6, 2.3, .22, .3)
    shaft(b, n, .6, .9, 3.0, 1.1)
    b.driver(n, .1, 1.0, (.5, .35, .3), 'straw') if False else None
    b.beast(n, 2.7, 'donkey', (.55, .5, .46))
    axle_wheels(b, n, [(-1.1, .62)])


def v_ambulance_cart(b, n):
    cart_bed(b, n, -4.8, 1.4, .95, .15, WOODL)
    canvas_cover(b, n, -4.7, 1.3, 1.1, 1.0, (.94, .92, .85), 1.0)
    b.cross(n, -1.7, 1.55, 1.1)
    b.col(n, (.4, .3, .2))
    b.ln(n, [-4.7, 1.1, -4.7, 2.1], 3)
    b.col(n, WOODD)
    b.box(n, 1.65, 1.2, .7, .1)
    b.driver(n, 1.8, 1.3, (.25, .35, .5), 'cap')
    b.lantern(n, 1.35, 2.0)
    shaft(b, n, 1.4, 1.05, 4.1, 1.15)
    b.beast(n, 3.8, 'horse', (.85, .83, .78))
    axle_wheels(b, n, [(-3.3, .85), (.3, .6)])


def v_school_wagon(b, n):
    cart_bed(b, n, -4.6, 1.4, .95, .38, (.7, .3, .25))
    for i, c in enumerate(((.3, .5, .7), (.8, .3, .3), (.35, .6, .4), (.9, .7, .25), (.55, .35, .6))):
        kid(b, n, -3.9 + i * .95, 1.25, c, [(.25, .17, .1), (.8, .6, .25), (.1, .08, .08), (.5, .25, .12), (.3, .2, .12)][i], wave=(i % 2 == 0))
    b.col(n, (.7, .3, .25))
    b.box(n, -4.6, 1.3, .12, .3)
    b.ln(n, [-4.5, 1.0, -4.5, 3.2], 2)
    b.col(n, (.2, .4, .75))
    b.poly(n, [-4.5, 3.2, -3.3, 3.0, -3.3, 2.5, -4.5, 2.7])
    b.book(n, -3.9, 2.85, .4)
    b.driver(n, 1.7, 1.3, (.3, .3, .45), 'top')
    b.col(n, WOODD)
    b.box(n, 1.7, 1.2, .8, .1)
    shaft(b, n, 1.4, 1.05, 4.2, 1.15)
    b.beast(n, 3.9, 'horse', CHEST)
    axle_wheels(b, n, [(-3.3, .85), (.3, .6)])


# ================================================================================================ TOWN
def t_stagecoach(b, n):
    c = (.55, .13, .16)
    b.col(n, (.3, .22, .15))
    b.box(n, -2.2, 1.05, 6.2, .22)
    b.col(n, c)
    b.shape(n, [-5.0, 1.1, -5.2, 2.7, -4.8, 3.0, .6, 3.0, 1.2, 2.7, 1.1, 1.1])
    b.col(n, _mul(c, .7))
    b.box(n, -2.1, 1.1, 6.4, .2)
    b.col(n, GOLD)
    b.ln(n, [-5.0, 2.0, 1.1, 2.0], 2)
    for x in (-3.6, -1.6, .35):
        b.col(n, (.2, .12, .1))
        b.ov(n, x, 2.4, .9, 1.0)
        n.col(b.tint(WINDOW) if not b.night else (.25, .3, .42))
        b.ov(n, x, 2.4, .72, .82)
    b.col(n, GOLD)
    b.ln(n, [-2.6, 1.15, -2.6, 2.9], 2)
    b.col(n, (.35, .25, .18))
    b.box(n, -2.2, 3.0, 5.6, .14)
    for i, (x, w, h) in enumerate(((-4.1, 1.1, .7), (-2.7, 1.4, .8), (-1.0, 1.0, .6))):
        b.col(n, [(.4, .28, .18), (.5, .3, .2), (.3, .35, .45)][i])
        b.box(n, x, 3.12, w, h)
        b.col(n, GOLD)
        b.box(n, x, 3.12 + h * .45, w, .05)
    b.col(n, (.3, .22, .15))
    b.ln(n, [-4.9, 3.85, 0.4, 3.85], 1)
    b.col(n, WOODD)
    b.box(n, 1.5, 2.1, 1.2, .1)
    b.box(n, 1.9, 1.3, .1, .8)
    b.driver(n, 1.5, 2.2, (.3, .3, .35), 'top')
    b.col(n, (.3, .2, .12))
    b.ln(n, [1.75, 2.9, 3.3, 3.6], 1)
    b.lantern(n, 1.2, 3.0)
    shaft(b, n, 1.2, 1.2, 5.6, 1.15)
    b.beast(n, 7.4, 'horse', BAY)
    b.beast(n, 5.2, 'horse', BLACK)
    axle_wheels(b, n, [(-3.6, .95), (-.1, .7)])


def t_carriage(b, n):
    c = (.14, .14, .18)
    b.col(n, c)
    b.shape(n, [-2.8, 1.0, -2.9, 2.2, -2.4, 2.6, .9, 2.6, 1.3, 2.2, 1.3, 1.0])
    b.col(n, GOLD)
    b.ln(n, [-2.8, 1.5, 1.3, 1.5], 2)
    n.col(b.tint(WINDOW) if not b.night else (.25, .3, .42))
    b.shape(n, [-1.8, 1.7, -1.8, 2.4, -.3, 2.4, -.3, 1.7])
    b.col(n, GOLD)
    b.box(n, -1.05, 1.7, .08, .7)
    b.lantern(n, 1.4, 2.0)
    b.lantern(n, -2.9, 2.0)
    b.col(n, (.3, .2, .15))
    b.box(n, 1.7, 1.35, .9, .1)
    b.driver(n, 1.8, 1.45, (.3, .3, .35), 'top')
    shaft(b, n, 1.3, 1.2, 4.1, 1.15)
    b.beast(n, 3.9, 'horse', CHEST)
    axle_wheels(b, n, [(-1.9, .85), (.4, .62)])


def t_dray(b, n):
    cart_bed(b, n, -4.4, 1.0, .85, .3, (.55, .3, .22))
    for x in (-3.5, -2.5, -1.5, -.5):
        b.barrel(n, x, 1.15, .9, 1.05)
    for x in (-3.0, -2.0, -1.0):
        b.barrel(n, x, 2.2, .9, 1.05)
    b.col(n, (.4, .3, .2))
    b.ln(n, [-4.0, 1.2, -4.0, 3.2], 1)
    b.ln(n, [.4, 1.2, .4, 3.2], 1)
    b.driver(n, 1.3, 1.25, (.5, .4, .3), 'cap')
    b.col(n, WOODD)
    b.box(n, 1.3, 1.15, .8, .1)
    shaft(b, n, 1.0, 1.0, 3.7, 1.1)
    b.beast(n, 3.5, 'horse', CHEST, 1.1)
    axle_wheels(b, n, [(-3.0, .72), (-.4, .6)])


def t_bakery_van(b, n):
    c = (.95, .9, .75)
    b.col(n, (.12, .12, .14))
    b.arch(n, 1.6, .4, .5)
    b.arch(n, -1.7, .4, .5)
    b.col(n, c)
    b.shape(n, [2.6, .45, 2.6, 1.0, 2.0, 1.12, 1.5, 1.12, 1.4, 2.3, -2.6, 2.3, -2.6, .45])
    b.col(n, (.75, .2, .15))
    b.box(n, -.7, 1.2, 4.1, .35)
    n.col(b.tint(WINDOW) if not b.night else (.22, .3, .42))
    b.poly(n, [1.4, 1.35, 1.35, 2.15, .6, 2.15, .6, 1.35])
    b.col(n, (.78, .5, .22))
    b.ov(n, -1.2, 1.85, 1.3, .7)
    b.col(n, (.6, .38, .15))
    for k in (-.3, 0, .3):
        b.ln(n, [-1.2 + k, 1.65, -1.2 + k + .08, 2.05], 2)
    b.col(n, (.1, .1, .12))
    b.box(n, 2.45, .5, .3, .25)
    b.col(n, (.12, .12, .14))
    b.ov(n, 1.6, .75, 1.3, .4)
    b.ov(n, -1.7, .75, 1.3, .4)
    b.wheel(n, 1.6, .45, .42, 'whitewall')
    b.wheel(n, -1.7, .45, .42, 'whitewall')
    b.headlight(n, 2.55, .95, 1, (1.0, .95, .75), 6.0, .17)
    b.taillight(n, -2.62, .9)
    b.driver(n, .5, .95, (.9, .9, .88), 'cap')


def t_vintage_car(b, n):
    c = (.12, .35, .3)
    k = b.car(n, 4.8, c, 2.8, .36, wk='whitewall', wc=(.8, .76, .6), gc=.28, bh=1.0, rh=1.72, hood=1.55, wind=.3, roof=1.0, rear=.3, trunk_h=.95)
    b.col(n, (.1, .1, .12))
    b.shape(n, [2.35, .38, 2.35, .62, 1.7, .78, 1.3, .66, 1.2, .38])
    b.shape(n, [-1.2, .38, -1.2, .66, -1.7, .78, -2.4, .62, -2.4, .38])
    b.col(n, (.2, .2, .22))
    b.box(n, 0, .34, 2.4, .1)
    b.col(n, (.85, .85, .88))
    b.box(n, 2.42, .6, .12, .6)
    b.ln(n, [2.4, .7, 2.4, 1.1], 2)
    b.col(n, (.7, .7, .72))
    b.ov(n, 2.38, 1.45, .12, .12) if False else None
    b.wheel(n, 1.5, .36, .34, 'whitewall', (.8, .76, .6)) if False else None
    b.driver(n, .05, 1.0, (.6, .5, .4), 'top')


def t_motorbike(b, n):
    for x in (-.9, .85):
        b.wheel(n, x, .34, .34, 'car', (.75, .76, .8))
    b.col(n, (.2, .2, .24))
    b.limb(n, .85, .34, .55, .95, .1, .1)
    b.limb(n, -.9, .34, -.2, .55, .1, .1)
    b.col(n, (.55, .12, .12))
    b.shape(n, [-.55, .6, -.55, .95, .25, 1.0, .4, .85, .3, .55])
    b.col(n, (.3, .3, .34))
    b.box(n, -.1, .35, .6, .45)
    b.col(n, (.18, .18, .2))
    b.box(n, -.75, .95, .7, .12)
    b.col(n, (.2, .2, .22))
    b.ln(n, [.5, 1.05, .6, 1.2, .72, 1.18], 3)
    b.driver(n, -.55, 1.0, (.3, .3, .3), 'helmet')
    b.headlight(n, .9, .95, 1, (1.0, .95, .75), 6, .12)
    b.col(n, (.35, .5, .35))
    b.shape(n, [-.35, .38, -.45, .75, .25, .95, 1.2, .85, 1.35, .6, 1.0, .35])
    b.col(n, _mul((.35, .5, .35), .7))
    b.ln(n, [-.35, .6, 1.3, .62], 1)
    b.driver(n, .45, .58, (.7, .4, .3), 'cap') if False else None
    b.wheel(n, .45, .3, .3, 'car', (.75, .76, .8))


def t_tram(b, n):
    c = (.2, .5, .38)
    b.col(n, (.15, .15, .18))
    b.box(n, 0, .45, 10.6, .2)
    b.col(n, c)
    b.shape(n, [-5.3, .55, -5.3, 3.0, -4.7, 3.55, 4.7, 3.55, 5.3, 3.0, 5.3, .55])
    b.col(n, CREAM)
    b.box(n, 0, 1.5, 10.6, 1.9)
    for k in range(6):
        x = -4.0 + k * 1.6
        n.col(b.tint(WINDOW) if not b.night else (1.0, .86, .5))
        b.box(n, x, 1.9, 1.15, 1.2)
        b.col(n, c)
        b.box(n, x + .62, 1.9, .06, 1.2)
        if k in (0, 2, 3, 5):
            b.col(n, (.25, .22, .2))
            b.ov(n, x, 2.5, .26, .3)
            b.col(n, [(.7, .3, .25), (.3, .4, .6), (.5, .5, .3), (.6, .35, .5)][k % 4])
            b.ov(n, x, 2.3, .34, .22)
    b.col(n, _mul(c, .7))
    b.box(n, 0, 3.15, 10.6, .25)
    b.col(n, (.95, .8, .2))
    b.box(n, 4.1, 3.2, 1.2, .3)
    b.col(n, (.2, .2, .22))
    b.box(n, 0, 3.55, 9.6, .12)
    b.ln(n, [-3.0, 3.6, -1.3, 4.9], 3)
    b.ln(n, [-6.2, 4.95, 6.2, 4.95], 1)
    b.col(n, (.15, .15, .15))
    b.ov(n, -1.3, 4.9, .3, .14)
    b.headlight(n, 5.28, 1.0, 1, (1.0, .95, .75), 6, .15)
    b.taillight(n, -5.3, 1.0)
    for x in (-3.6, 3.6):
        b.wheel(n, x, .45, .45, 'tram')
    b.col(n, _mul(c, .6))
    b.box(n, 0, .55, 10.8, .35)


def t_steam_train(b, n):
    blk, red = (.12, .12, .14), (.62, .12, .14)
    # coach
    b.col(n, (.45, .15, .15))
    b.box(n, -9.3, .8, 7.0, 2.4)
    b.col(n, (.9, .8, .55))
    b.box(n, -9.3, 1.8, 7.0, .2)
    for k in range(5):
        n.col(b.tint(WINDOW) if not b.night else (1.0, .86, .5))
        b.box(n, -11.9 + k * 1.3, 2.1, .9, .85)
    b.col(n, (.25, .2, .18))
    b.box(n, -9.3, 3.2, 7.2, .22)
    for x in (-11.4, -7.2):
        b.wheel(n, x, .5, .5, 'solid')
    # tender
    b.col(n, blk)
    b.box(n, -3.1, .85, 4.2, 1.6)
    b.col(n, (.2, .2, .22))
    b.ov(n, -3.1, 2.4, 3.6, .8)
    b.col(n, (.07, .07, .08))
    for k in range(8):
        b.ov(n, -4.5 + k * .4, 2.55 + (k % 2) * .1, .4, .3)
    for x in (-4.4, -2.0):
        b.wheel(n, x, .5, .5, 'solid')
    # cab
    b.col(n, blk)
    b.box(n, .8, .9, 2.4, 2.1)
    b.col(n, red)
    b.box(n, .8, 3.0, 2.8, .2)
    n.col(b.tint(WINDOW) if not b.night else (1.0, .6, .25))
    b.box(n, 1.1, 1.9, .9, .8)
    b.driver(n, .6, 1.2, (.2, .2, .25), 'cap')
    # boiler
    b.col(n, blk)
    b.box(n, 5.0, 1.55, 6.3, 1.55)
    b.ov(n, 8.1, 2.3, 1.6, 1.6)
    b.col(n, red)
    b.box(n, 5.0, 2.4, 6.3, .12)
    b.col(n, GOLD)
    b.box(n, 5.0, 1.55, 6.3, .08)
    b.ov(n, 4.2, 3.2, .8, .6)
    b.col(n, blk)
    b.box(n, 6.9, 3.1, .55, 1.0)
    b.shape(n, [6.5, 4.1, 7.85, 4.1, 7.6, 3.8, 6.75, 3.8])
    b.smoke(n, 7.2, 4.2)
    b.col(n, red)
    b.tri(n, 8.7, .45, 8.7, 1.6, 9.5, .45)
    b.col(n, blk)
    b.box(n, 8.6, .8, .9, .5)
    b.col(n, (.95, .9, .7))
    b.ov(n, 8.9, 2.3, .3, .3)
    b.headlight(n, 8.95, 2.3, 1, (1.0, .95, .7), 8, .16)
    b.col(n, (.2, .2, .22))
    b.box(n, 5.2, .98, 5.4, .14)
    for x in (3.9, 5.5, 7.1):
        b.wheel(n, x, .9, .9, 'solid', blk)
    b.wheel(n, 8.8, .45, .45, 'solid', blk)
    b.col(n, (.7, .7, .74))
    b.ln(n, [3.9, 1.35, 7.1, 1.35], 3) if False else None


def t_school_bus(b, n):
    y = (.95, .72, .12)
    b.shape(n, [4.5, .55, 4.5, 1.05, 3.9, 1.3, 3.3, 1.3, 3.1, 1.5, 3.1, 2.9, -4.5, 2.9, -4.5, .55]) if False else None
    b.col(n, y)
    b.shape(n, [4.5, .5, 4.5, 1.15, 3.7, 1.25, 3.3, 1.45, 3.2, 2.95, -4.5, 2.95, -4.5, .5])
    b.col(n, (.1, .1, .12))
    b.box(n, -.5, 1.2, 7.4, .08)
    b.box(n, -.5, 1.95, 7.4, .06)
    b.box(n, -.5, .5, 9.0, .16)
    for k in range(6):
        x = -3.6 + k * 1.2
        n.col(b.tint(WINDOW) if not b.night else (1.0, .86, .5))
        b.box(n, x, 1.55, .9, .9)
        b.col(n, [(.25, .17, .1), (.8, .6, .25), (.1, .08, .08), (.5, .25, .12)][k % 4])
        b.ov(n, x, 2.1, .3, .3)
        b.col(n, SKIN)
        b.ov(n, x, 1.95, .26, .28) if False else None
    n.col(b.tint(WINDOW) if not b.night else (1.0, .86, .5))
    b.poly(n, [3.7, 1.55, 3.4, 2.7, 3.2, 2.7, 3.2, 1.55])
    b.col(n, (.1, .1, .12))
    b.box(n, 3.55, .55, .5, 1.0) if False else None
    b.col(n, (.8, .15, .12))
    b.ln(n, [3.5, 2.0, 3.9, 2.0, 3.9, 1.6], 1) if False else None
    b.poly(n, [3.4, 1.35, 3.1, 1.35, 3.1, 2.7, 3.4, 2.7]) if False else None
    b.col(n, (.8, .15, .12))
    b.ov(n, -1.2, 3.1, .35, .15) if False else None
    b.col(n, (.8, .15, .12))
    # stop sign arm
    b.ln(n, [2.7, 2.2, 2.7, 2.6], 1)
    for x in (4.45,):
        pass
    b.col(n, (.12, .12, .14))
    b.ov(n, 3.1, .65, 1.3, .4)
    b.ov(n, -2.8, .65, 1.3, .4)
    b.wheel(n, 3.1, .45, .45, 'whitewall')
    b.wheel(n, -2.8, .45, .45, 'whitewall')
    b.headlight(n, 4.45, .85, 1, (1.0, .95, .75), 6.5, .17)
    b.taillight(n, -4.52, 1.0)
    b.col(n, (.85, .15, .12))
    b.shape(n, [2.2, 2.2, 2.5, 2.2, 2.7, 2.4, 2.7, 2.7, 2.5, 2.9, 2.2, 2.9, 2.0, 2.7, 2.0, 2.4]) if False else None
    b.driver(n, 3.1 - .2, 1.15, (.3, .3, .4), 'cap') if False else None
    b.col(n, (.9, .9, .9))
    b.ov(n, -3.9, 2.4, .4, .3) if False else None
    b.col(n, (.2, .4, .75))
    b.poly(n, [-4.4, 2.95, -3.2, 2.95, -3.2, 3.4, -4.4, 3.4]) if False else None
    b.book(n, -3.9, 2.45, .0) if False else None


def t_market_truck(b, n):
    c = (.25, .45, .3)
    plank_box(b, n, -3.6, .6, .7, .95, WOODL, .4)
    for i, x in enumerate((-3.1, -2.4, -1.7, -1.0, -.3)):
        b.crate(n, x, 1.66, .65, .28, [(.85, .25, .2), (.95, .7, .2), (.45, .7, .3), (.9, .45, .15), (.85, .25, .2)][i])
    for x in (-3.4, .45):
        b.col(n, WOODD)
        b.box(n, x, 1.65, .1, 1.5)
    b.awning(n, -1.5, 2.95, 4.5, .85, (.8, .25, .2), WHITEW, 9)
    b.col(n, c)
    b.shape(n, [3.5, .5, 3.5, 1.2, 2.6, 1.35, 1.8, 1.35, 1.6, 2.6, .8, 2.7, .8, .5])
    b.col(n, _mul(c, .7))
    b.box(n, 2.2, .5, 2.6, .2)
    n.col(b.tint(WINDOW) if not b.night else (.22, .3, .42))
    b.poly(n, [1.7, 1.5, 1.52, 2.45, .95, 2.5, .95, 1.5])
    b.driver(n, 1.25, 1.2, (.6, .4, .3), 'cap')
    b.col(n, (.12, .12, .14))
    b.ov(n, 2.6, .6, 1.3, .5)
    b.ov(n, -2.4, .6, 1.3, .5)
    b.wheel(n, 2.6, .5, .5, 'whitewall')
    b.wheel(n, -2.4, .5, .5, 'whitewall')
    b.headlight(n, 3.45, 1.0, 1, (1.0, .95, .75), 6.5, .17)
    b.taillight(n, -3.62, 1.0)


def t_ambulance(b, n):
    c = (.95, .93, .86)
    b.col(n, c)
    b.shape(n, [3.0, .5, 3.0, 1.1, 2.3, 1.25, 1.85, 1.25, 1.7, 2.4, -3.0, 2.4, -3.0, .5])
    b.col(n, (.72, .14, .14))
    b.box(n, -.5, 1.0, 6.2, .3)
    b.cross(n, -.8, 1.75, .9)
    n.col(b.tint(WINDOW) if not b.night else (.22, .3, .42))
    b.poly(n, [1.7, 1.4, 1.6, 2.2, 1.0, 2.2, 1.0, 1.4])
    b.poly(n, [-1.9, 1.7, -1.9, 2.2, -2.5, 2.2, -2.5, 1.7])
    b.col(n, GOLD)
    b.ov(n, .4, 2.5, .4, .28)
    b.col(n, (.12, .12, .14))
    b.ov(n, 1.9, .7, 1.3, .4)
    b.ov(n, -1.9, .7, 1.3, .4)
    b.wheel(n, 1.9, .45, .42, 'whitewall')
    b.wheel(n, -1.9, .45, .42, 'whitewall')
    b.headlight(n, 2.95, .95, 1, (1.0, .95, .75), 6.5, .17)
    b.taillight(n, -3.02, 1.1)
    b.driver(n, 1.3, 1.1, (.9, .9, .9), 'peaked')


def t_fire_engine(b, n):
    r = (.75, .12, .12)
    b.col(n, r)
    b.shape(n, [3.8, .55, 3.8, 1.35, 3.0, 1.5, 2.0, 1.5, 1.9, 2.5, 1.0, 2.5, 1.0, 1.9, -3.8, 1.9, -3.8, .55])
    b.col(n, GOLD)
    b.box(n, 0, 1.2, 7.4, .08)
    b.col(n, (.3, .3, .34))
    b.ln(n, [-3.6, 2.6, 1.4, 2.6], 3)
    b.ln(n, [-3.6, 2.9, 1.4, 2.9], 3)
    for k in range(18):
        b.ln(n, [-3.5 + k * .3, 2.6, -3.5 + k * .3, 2.9], 1)
    b.ln(n, [-3.6, 1.9, -3.6, 2.6], 2)
    b.ln(n, [1.4, 1.9, 1.4, 2.6], 2)
    b.col(n, (.4, .3, .2))
    b.ov(n, -3.0, 1.55, 1.0, 1.0)
    b.col(n, (.7, .7, .74))
    b.ov(n, -3.0, 1.55, .6, .6)
    b.col(n, GOLD)
    b.ov(n, 1.7, 2.7, .4, .4)
    b.col(n, (.12, .12, .14))
    b.ov(n, 2.9, .75, 1.4, .5)
    b.ov(n, -2.2, .75, 1.4, .5)
    b.wheel(n, 2.9, .55, .5, 'whitewall')
    b.wheel(n, -2.2, .55, .5, 'whitewall')
    b.headlight(n, 3.75, 1.1, 1, (1.0, .95, .75), 6.5, .18)
    b.driver(n, 1.5, 1.5, (.2, .2, .25), 'helmet')
    b.driver(n, -.4, 1.9, (.2, .2, .25), 'helmet')
    b.driver(n, -1.4, 1.9, (.2, .2, .25), 'helmet')


def t_barge(b, n):
    b.col(n, (.2, .45, .62), .55)
    b.ov(n, 0, .12, 16.0, .55)
    b.col(n, (.14, .22, .3))
    b.shape(n, [-7.2, .75, -6.9, .22, -6.0, .16, 6.2, .16, 7.1, .5, 7.3, .85, 6.0, .72, -6.0, .72])
    b.col(n, (.75, .2, .15))
    b.box(n, 0, .5, 14.0, .1)
    b.col(n, GOLD)
    b.box(n, 0, .64, 14.0, .05)
    b.col(n, (.2, .35, .3))
    b.box(n, -4.8, .75, 4.0, 1.5)
    b.col(n, (.7, .2, .15))
    b.box(n, -4.8, 2.25, 4.4, .22)
    for x in (-5.8, -4.8, -3.8):
        n.col(b.tint(WINDOW) if not b.night else (1.0, .86, .5))
        b.box(n, x, 1.3, .6, .6)
    b.col(n, (.15, .15, .17))
    b.box(n, -3.4, 2.4, .35, 1.2)
    b.shape(n, [-3.65, 3.6, -3.15, 3.6, -3.25, 3.3, -3.55, 3.3])
    b.smoke(n, -3.4, 3.7)
    b.col(n, (.25, .3, .22))
    b.shape(n, [-1.4, .75, 4.0, .75, 3.6, 1.3, -1.0, 1.3])
    b.col(n, (.3, .22, .15))
    b.ln(n, [-7.0, .85, -7.9, .6], 4) if False else None
    b.col(n, WOODD)
    b.ln(n, [-7.1, 1.4, -7.2, .8], 4)
    man(b, n, -6.5, .75, (.35, .3, .5), hat='cap')


# ================================================================================================ CITY
def occupant(b, n, x, y, hair=(.2, .14, .1), s=1.0):
    b.col(n, (.2, .22, .3))
    b.ov(n, x - .1 * s, y - .32 * s, .42 * s, .5 * s)
    b.col(n, (.9, .72, .58))
    b.ov(n, x, y, .24 * s, .27 * s)
    b.col(n, hair)
    b.ov(n, x - .04 * s, y + .06 * s, .24 * s, .17 * s)


def c_sedan(b, n):
    k = b.car(n, 4.7, (.2, .38, .62), 2.8, .34, gc=.2, bh=.86, rh=1.46, hood=1.2, wind=.85, roof=1.15, rear=.75)
    occupant(b, n, k['xw2'] - .12, 1.16)


def c_hatch(b, n):
    k = b.car(n, 3.9, (.75, .18, .16), 2.4, .32, gc=.2, bh=.82, rh=1.5, hood=.95, wind=.75, roof=.95, rear=1.0, trunk_h=.9)
    occupant(b, n, k['xw2'] - .1, 1.18)


def c_suv(b, n):
    k = b.car(n, 4.7, (.25, .3, .28), 2.9, .43, gc=.3, bh=1.05, rh=1.78, hood=1.1, wind=.7, roof=1.7, rear=.45, trunk_h=1.15)
    b.col(n, (.2, .2, .22))
    b.ln(n, [k['xw2'] - .3, 1.82, k['xr2'] + .2, 1.82], 2)
    b.ln(n, [k['xw2'] - .3, 1.88, k['xr2'] + .2, 1.88], 2)
    occupant(b, n, k['xw2'] - .1, 1.34)


def c_sports(b, n):
    k = b.car(n, 4.4, (.9, .75, .1), 2.6, .31, gc=.14, bh=.64, rh=1.1, hood=1.55, wind=1.0, roof=.75, rear=.65, trunk_h=.7)
    b.col(n, (.1, .1, .12))
    b.shape(n, [k['x0'], .78, k['x0'] - .1, .9, k['x0'] + .05, .95, k['x0'] + .6, .9, k['x0'] + .5, .78])
    occupant(b, n, k['xw2'] - .05, .85, s=.9)


def c_taxi(b, n):
    k = b.car(n, 4.7, (.95, .78, .1), 2.8, .34, gc=.2, bh=.86, rh=1.46, hood=1.2, wind=.85, roof=1.15, rear=.75)
    b.col(n, (.12, .12, .14))
    for i in range(10):
        if i % 2 == 0:
            b.box(n, -1.5 + i * .3, .62, .15, .12)
    b.col(n, (.95, .95, .9))
    b.box(n, k['xw2'] - .55, 1.5, .7, .2)
    b.col(n, (.2, .2, .22))
    b.ov(n, k['xw2'] - .55, 1.62, .5, .08)
    occupant(b, n, k['xw2'] - .1, 1.16)


def c_van(b, n):
    wh = (.94, .94, .92)
    b.col(n, wh)
    b.box(n, -.9, .55, 4.4, 2.3)
    b.shape(n, [2.7, .35, 2.7, .95, 2.35, 1.15, 1.75, 1.95, 1.5, 2.3, 1.3, 2.3, 1.3, .35])
    n.col(b.tint(WINDOW) if not b.night else (.22, .3, .42))
    b.poly(n, [2.3, 1.2, 1.7, 1.95, 1.45, 2.15, 1.45, 1.2])
    b.col(n, (.3, .55, .38))
    b.box(n, -.9, 1.15, 4.4, .45)
    b.col(n, (.95, .78, .2))
    b.box(n, -1.5, 1.9, .9, .6)
    b.col(n, (.7, .5, .3))
    b.box(n, -1.5, 1.9, .5, .4)
    b.col(n, (.7, .7, .72))
    b.ln(n, [-.3, .6, -.3, 2.7], 1)
    b.col(n, (.16, .16, .18))
    b.box(n, 2.62, .4, .2, .22)
    b.box(n, -3.05, .4, .2, .22)
    b.arch(n, 1.9, .44, .45)
    b.arch(n, -1.9, .44, .45)
    b.wheel(n, 1.9, .42, .4, 'car')
    b.wheel(n, -1.9, .42, .4, 'car')
    b.headlight(n, 2.68, .85, 1, (1.0, .95, .75), 6.5, .14)
    b.taillight(n, -3.08, .9)
    occupant(b, n, 1.75, 1.7)


def c_bus(b, n):
    c = (.9, .9, .92)
    b.col(n, c)
    b.shape(n, [6.1, .5, 6.1, 2.9, 5.7, 3.25, -5.9, 3.25, -6.1, 3.0, -6.1, .5])
    b.col(n, (.2, .45, .75))
    b.box(n, 0, .75, 12.2, .45)
    b.col(n, (.12, .14, .18))
    b.box(n, -.2, 1.4, 11.0, 1.35)
    n.col(b.tint(WINDOW) if not b.night else (1.0, .86, .5))
    b.box(n, -.2, 1.45, 10.8, 1.25)
    b.col(n, c)
    for k in range(10):
        b.box(n, -5.3 + k * 1.2, 1.45, .1, 1.25)
    for x in (4.0, -2.0):
        b.col(n, (.2, .45, .75))
        b.box(n, x, .55, 1.3, 2.3)
        n.col(b.tint(WINDOW) if not b.night else (1.0, .86, .5))
        b.box(n, x - .3, .7, .55, 2.0)
        b.box(n, x + .3, .7, .55, 2.0)
    for i, x in enumerate((-4.6, -3.3, -.7, .6, 2.0, 5.2)):
        b.col(n, [(.25, .17, .1), (.5, .25, .12), (.1, .08, .08)][i % 3])
        b.ov(n, x, 2.4, .3, .32)
    b.col(n, (1.0, .7, .1))
    b.box(n, 5.3, 2.95, 1.4, .3)
    b.col(n, (.12, .12, .14))
    b.ov(n, 3.8, .55, 1.4, .5)
    b.ov(n, -3.6, .55, 1.4, .5)
    b.wheel(n, 3.8, .52, .5, 'car')
    b.wheel(n, -3.6, .52, .5, 'car')
    b.headlight(n, 6.08, .95, 1, (1.0, .95, .75), 7.5, .14)
    b.taillight(n, -6.12, 1.0)
    b.col(n, (.2, .22, .26))
    b.box(n, 6.18, 1.9, .1, .4)


def c_school_bus(b, n):
    y = (.98, .75, .08)
    b.col(n, y)
    b.shape(n, [5.5, .5, 5.5, 1.2, 4.5, 1.3, 3.9, 1.4, 3.8, 3.1, 3.4, 3.2, -5.4, 3.2, -5.5, 3.0, -5.5, .5])
    b.col(n, (.1, .1, .12))
    b.box(n, -.8, 1.15, 8.4, .08)
    b.box(n, -.8, 2.15, 8.4, .06)
    b.box(n, -.8, .5, 10.8, .18)
    for k in range(7):
        x = -4.6 + k * 1.15
        n.col(b.tint(WINDOW) if not b.night else (1.0, .86, .5))
        b.box(n, x, 1.7, .9, .95)
        b.col(n, [(.25, .17, .1), (.8, .6, .25), (.1, .08, .08), (.5, .25, .12)][k % 4])
        b.ov(n, x, 2.3, .3, .32)
    b.col(n, y)
    b.box(n, 3.7, 1.7, .1, .95)
    n.col(b.tint(WINDOW) if not b.night else (1.0, .86, .5))
    b.poly(n, [3.65, 1.4, 3.65, 2.9, 3.0, 2.9, 3.0, 1.4]) if False else None
    b.box(n, 2.95, 1.7, .55, 1.15)
    occupant(b, n, 2.9, 2.35, s=.9)
    b.col(n, (.85, .12, .1))
    b.shape(n, [2.2, 1.75, 2.4, 1.75, 2.62, 1.97, 2.62, 2.2, 2.4, 2.42, 2.2, 2.42, 2.0, 2.2, 2.0, 1.97]) if False else None
    b.col(n, (.9, .15, .12))
    pts = []
    for i in range(8):
        a = math.radians(22.5 + i * 45)
        pts += [-.9 + math.cos(a) * .3, 1.75 + math.sin(a) * .3]
    b.poly(n, [4.5, 3.0, 4.5, 3.0, 4.5, 3.0]) if False else None
    b.col(n, (.9, .15, .12))
    b.poly(n, pts)
    b.col(n, (1, 1, 1))
    b.ov(n, -.9, 1.75, .26, .12)
    for dx, c in ((-5.3, (1.0, .5, .1)), (-5.0, (.9, .15, .12)), (3.6, (1.0, .5, .1))):
        b.col(n, c)
        b.ov(n, dx, 3.3, .22, .16)
    b.col(n, (.12, .12, .14))
    b.ov(n, 4.4, .6, 1.4, .5)
    b.ov(n, -3.3, .6, 1.4, .5)
    b.wheel(n, 4.4, .52, .5, 'car')
    b.wheel(n, -3.3, .52, .5, 'car')
    b.headlight(n, 5.45, .85, 1, (1.0, .95, .75), 7.5, .14)
    b.taillight(n, -5.52, 1.0)


def c_market_truck(b, n):
    b.col(n, (.95, .95, .93))
    b.box(n, -1.3, .75, 5.6, 2.55)
    b.col(n, (.3, .6, .35))
    b.box(n, -1.3, 1.1, 5.6, .35)
    b.col(n, (.85, .15, .12))
    b.ov(n, -2.4, 2.2, .8, .8)
    b.col(n, (.3, .6, .35))
    b.tri(n, -2.4, 2.58, -2.25, 2.75, -2.55, 2.75)
    b.col(n, (.95, .7, .15))
    b.ov(n, -.8, 2.1, .7, .7)
    b.col(n, (.45, .7, .3))
    b.ov(n, .1, 2.2, .5, .75)
    b.col(n, (.8, .8, .82))
    b.ln(n, [1.55, .8, 1.55, 3.25], 1)
    c = (.3, .6, .35)
    b.col(n, c)
    b.shape(n, [4.2, .5, 4.2, 1.3, 3.8, 1.5, 3.2, 2.35, 2.9, 2.75, 1.7, 2.75, 1.7, .5])
    n.col(b.tint(WINDOW) if not b.night else (.22, .3, .42))
    b.poly(n, [3.6, 1.6, 3.15, 2.35, 2.85, 2.55, 2.0, 2.55, 2.0, 1.6])
    b.col(n, (.16, .16, .18))
    b.box(n, 4.12, .52, .2, .24)
    b.col(n, (.12, .12, .14))
    b.ov(n, 3.1, .62, 1.5, .55)
    b.ov(n, -2.4, .62, 1.5, .55)
    b.ov(n, -3.3, .62, 1.5, .55)
    for x in (3.1, -2.4, -3.3):
        b.wheel(n, x, .52, .5, 'car')
    b.headlight(n, 4.18, .98, 1, (1.0, .95, .75), 7.5, .15)
    b.taillight(n, -4.12, 1.0)
    occupant(b, n, 2.5, 2.1)


def c_ambulance(b, n):
    b.col(n, WHITEW)
    b.box(n, -.9, .55, 4.4, 2.15)
    b.shape(n, [2.8, .35, 2.8, .95, 2.4, 1.15, 1.8, 1.9, 1.5, 2.25, 1.3, 2.25, 1.3, .35])
    for i in range(10):
        b.col(n, (.95, .75, .1) if i % 2 == 0 else (.8, .15, .12))
        b.box(n, -2.9 + i * .44, 1.1, .44, .3)
        b.col(n, (.95, .75, .1) if i % 2 else (.8, .15, .12))
        b.box(n, -2.9 + i * .44, 1.4, .44, .3)
    n.col(b.tint(WINDOW) if not b.night else (.22, .3, .42))
    b.poly(n, [2.35, 1.2, 1.75, 1.85, 1.5, 2.05, 1.5, 1.2])
    b.cross(n, -.8, 2.2, .7)
    b.col(n, (.7, .7, .72))
    b.ln(n, [-.1, .6, -.1, 2.6], 1)
    b.col(n, (.2, .22, .26))
    b.box(n, .6, 2.7, 1.6, .15)
    b.siren(n, .6, 2.9, .9)
    b.siren(n, 1.6, 2.9, .9) if False else None
    b.col(n, (.16, .16, .18))
    b.box(n, 2.72, .4, .2, .22)
    b.box(n, -3.15, .4, .2, .22)
    b.arch(n, 1.9, .44, .45)
    b.arch(n, -1.9, .44, .45)
    b.wheel(n, 1.9, .42, .4, 'car')
    b.wheel(n, -1.9, .42, .4, 'car')
    b.headlight(n, 2.78, .85, 1, (1.0, .95, .75), 7.0, .14)
    b.taillight(n, -3.18, .9)
    occupant(b, n, 1.75, 1.6)


def c_fire_truck(b, n):
    r = (.78, .1, .1)
    b.col(n, r)
    b.shape(n, [4.9, .5, 4.9, 1.4, 4.4, 1.55, 3.9, 2.9, 3.6, 3.15, 2.4, 3.15, 2.4, 1.9, -4.9, 1.9, -4.9, .5])
    b.col(n, (.9, .9, .9))
    b.box(n, -1.2, 1.15, 7.4, .12)
    b.col(n, (.95, .75, .1))
    b.box(n, -1.2, 1.05, 7.4, .06)
    n.col(b.tint(WINDOW) if not b.night else (.22, .3, .42))
    b.poly(n, [4.2, 1.8, 3.85, 2.8, 3.55, 3.0, 2.7, 3.0, 2.7, 1.8])
    b.col(n, (.6, .6, .64))
    b.box(n, -1.2, 2.0, 5.0, .08) if False else None
    for dy in (2.15, 2.5):
        b.ln(n, [-4.6, dy + .5, 2.2, dy + .5], 3)
    for k in range(24):
        b.ln(n, [-4.5 + k * .3, 2.65, -4.5 + k * .3, 3.0], 1)
    b.col(n, (.8, .8, .82))
    b.ov(n, -3.6, 1.45, .9, .9)
    b.col(n, (.2, .2, .22))
    b.ov(n, -3.6, 1.45, .5, .5)
    b.col(n, (.7, .7, .72))
    for x in (-1.6, -.4, .8):
        b.box(n, x, 1.3, .5, .6) if False else b.box(n, x, 1.3, .5, .5)
    b.siren(n, 3.4, 3.3, .9)
    b.col(n, (.12, .12, .14))
    for x in (3.4, -1.9, -3.4):
        b.ov(n, x, .62, 1.5, .55)
        b.wheel(n, x, .55, .52, 'car')
    b.headlight(n, 4.85, 1.0, 1, (1.0, .95, .75), 7.5, .16)
    b.taillight(n, -4.92, 1.0)
    occupant(b, n, 3.2, 2.15)


def c_police(b, n):
    k = b.car(n, 4.7, (.15, .22, .5), 2.8, .34, gc=.2, bh=.86, rh=1.46, hood=1.2, wind=.85, roof=1.15, rear=.75)
    b.col(n, (.95, .95, .95))
    b.shape(n, [k['xw1'] - .05, .36, k['xw1'] - .05, .84, k['xr1'] + .25, .84, k['xr1'] + .25, .36])
    b.col(n, (.1, .2, .45))
    b.ln(n, [k['x0'] + .1, .55, k['x1'] - .1, .55], 3)
    b.col(n, (.95, .8, .2))
    b.ov(n, (k['xw1'] + k['xr1']) / 2, .62, .32, .3)
    b.col(n, (.2, .2, .22))
    b.box(n, (k['xw2'] + k['xr2']) / 2, 1.5, 1.2, .1)
    b.siren(n, (k['xw2'] + k['xr2']) / 2, 1.62, .8)
    occupant(b, n, k['xw2'] - .12, 1.16)


def c_metro(b, n):
    c = (.82, .85, .9)
    for off in (-5.6, 5.6):
        b.col(n, c)
        b.box(n, off, .6, 10.6, 2.7)
    b.col(n, c)
    b.shape(n, [11.3, .6, 11.3, 2.4, 10.4, 3.3, 10.2, 3.3, 10.2, .6])
    for off in (-5.6, 5.6):
        b.col(n, (.2, .35, .6))
        b.box(n, off, 1.0, 10.6, .3)
        b.col(n, (.15, .17, .2))
        b.box(n, off, 1.7, 9.8, 1.2)
        for k in range(7):
            x = off - 4.2 + k * 1.4
            n.col(b.tint(WINDOW) if not b.night else (1.0, .86, .5))
            b.box(n, x, 1.78, 1.1, 1.05)
        for x in (off - 2.0, off + 2.0):
            b.col(n, (.2, .35, .6))
            b.box(n, x, .75, 1.2, 2.2)
            n.col(b.tint(WINDOW) if not b.night else (1.0, .86, .5))
            b.box(n, x, .85, 1.0, 2.0)
            b.col(n, (.2, .35, .6))
            b.box(n, x, .85, .06, 2.0)
        for i, x in enumerate((off - 3.5, off - .2, off + 3.4)):
            b.col(n, [(.25, .17, .1), (.8, .6, .25), (.5, .25, .12)][i % 3])
            b.ov(n, x, 2.5, .3, .32)
        for x in (off - 3.6, off + 3.6):
            b.col(n, (.15, .15, .17))
            b.box(n, x, .4, 1.8, .3)
            b.wheel(n, x - .4, .42, .4, 'solid')
            b.wheel(n, x + .4, .42, .4, 'solid')
    b.col(n, (.15, .15, .17))
    b.box(n, 0, 1.0, .5, 1.9)
    b.headlight(n, 11.2, 1.2, 1, (1.0, .95, .75), 8.0, .16)
    b.col(n, (.95, .75, .1))
    b.box(n, 10.9, 3.0, .6, .25)
    b.col(n, (.3, .3, .34))
    b.box(n, 0, .3, 23.0, .1)


# ================================================================================================ CASTLE
def k_supply(b, n):
    b.col(n, (.7, .2, .2))
    b.ln(n, [-6.3, 1.0, -6.3, 3.6], 2)
    b.flag(n, -6.3, 3.5, 0.9, (.7, .12, .15), 1.5, .8) if False else None
    cart_bed(b, n, -6.2, 1.0, 1.0, .35, WOODL)
    canvas_cover(b, n, -5.2, .9, 1.35, 1.0, (.78, .68, .48), 1.2)
    b.barrel(n, -5.8, 1.14, .7, .9) if False else None
    b.barrel(n, -5.75, 1.14, .75, .85)
    sack(b, n, -6.0, 2.0, .9)
    b.col(n, WOODD)
    b.box(n, 1.4, 1.3, .8, .1)
    b.driver(n, 1.5, 1.4, (.5, .3, .3), 'cap')
    b.lantern(n, 1.05, 2.4)
    shaft(b, n, 1.0, 1.15, 4.2, 1.2)
    b.beast(n, 3.9, 'horse', BAY)
    shaft(b, n, 4.2, 1.2, 7.1, 1.2)
    b.beast(n, 6.8, 'horse', DUN)
    axle_wheels(b, n, [(-4.4, .92), (-.1, .66)])
    b.flag(n, -6.4, 1.0, 3.0, (.7, .12, .15), 1.5, .8)


def k_royal_coach(b, n):
    r, g = (.55, .08, .15), GOLD
    b.col(n, g)
    b.box(n, -.5, 1.0, 6.2, .25)
    b.col(n, r)
    b.shape(n, [-3.1, 1.2, -3.5, 2.0, -3.2, 3.0, -2.4, 3.4, 1.4, 3.4, 2.0, 3.0, 2.1, 1.2])
    b.col(n, g)
    b.ln(n, [-3.1, 1.5, 2.1, 1.5], 3)
    b.ln(n, [-3.3, 2.9, 1.95, 2.9], 2)
    for x in (-1.9, .2):
        b.col(n, g)
        b.ov(n, x, 2.2, 1.3, 1.3)
        n.col(b.tint(WINDOW) if not b.night else (.25, .3, .42))
        b.ov(n, x, 2.2, 1.1, 1.1)
        b.col(n, (.6, .12, .2), .8)
        b.poly(n, [x - .55, 2.8, x - .1, 2.8, x - .3, 1.6, x - .55, 1.7])
    b.col(n, g)
    b.shape(n, [-1.4, 3.4, -1.1, 3.9, -.7, 3.65, -.4, 4.1, -.1, 3.65, .3, 3.9, .6, 3.4])
    b.lantern(n, 2.2, 2.4)
    b.lantern(n, -3.5, 2.4)
    b.col(n, WOODD)
    b.box(n, 2.9, 2.0, 1.3, .12)
    b.box(n, 2.8, 1.2, .12, .8)
    b.driver(n, 3.0, 2.12, (.55, .08, .15), 'top')
    man(b, n, -3.9, .95, (.55, .08, .15), (.15, .1, .1), 'cap')
    shaft(b, n, 2.1, 1.2, 5.5, 1.15, g)
    b.beast(n, 7.3, 'horse', (.95, .94, .92), 1.05, (.85, .85, .85))
    b.beast(n, 4.8, 'horse', (.9, .9, .88), 1.05, (.8, .8, .8))
    axle_wheels(b, n, [(-2.2, 1.0), (.9, .72)])


def k_knight(b, n):
    s = 1.1
    b.beast(n, 0, 'horse', (.78, .78, .82), s, (.7, .7, .74), harness=False)
    by = 1.41
    b.col(n, (.7, .12, .15))
    b.poly(n, [-1.15, by + .42, 1.0, by + .42, 1.1, by - .5, -1.2, by - .5])
    b.col(n, WHITEW)
    b.box(n, -.05, by - .5, 2.3, .18)
    for i in range(7):
        b.tri(n, -1.15 + i * .33, by - .5, -.95 + i * .33, by - .5, -1.05 + i * .33, by - .75)
    b.col(n, (.55, .57, .62))
    b.limb(n, .0, by + .5, .15, by - .15, .26, .2)
    b.col(n, (.4, .42, .46))
    b.ov(n, .2, by - .22, .3, .12)
    b.col(n, (.62, .64, .68))
    b.poly(n, [-.22, by + .5, .22, by + .5, .26, by + 1.25, -.2, by + 1.25])
    b.col(n, (.7, .12, .15))
    b.poly(n, [-.2, by + .5, .22, by + .5, .22, by + .7, -.2, by + .7])
    b.col(n, (.7, .72, .76))
    b.ov(n, .03, by + 1.45, .34, .4)
    b.col(n, (.2, .2, .22))
    b.box(n, .12, by + 1.43, .2, .04)
    b.col(n, (.7, .12, .15))
    b.shape(n, [-.1, by + 1.62, -.4, by + 1.9, -.7, by + 1.75, -.3, by + 1.55])
    b.col(n, (.85, .85, .88))
    b.ln(n, [-.3, by + .6, 2.9, by + 1.7], 4)
    b.col(n, (.7, .12, .15))
    b.shape(n, [2.9, by + 1.7, 3.55, by + 1.55, 3.4, by + 1.85, 3.55, by + 2.0]) if False else b.poly(n, [2.7, by + 1.65, 3.4, by + 1.5, 3.2, by + 1.8, 3.4, by + 2.0])
    b.col(n, (.2, .35, .7))
    b.poly(n, [.3, by + 1.1, .75, by + 1.1, .75, by + .6, .52, by + .35, .3, by + .6])
    b.col(n, WHITEW)
    b.box(n, .52, by + .45, .07, .6)
    b.box(n, .52, by + .85, .35, .07)
    b.limb(n, .1, by + 1.05, .45, by + .85, .12, .1)


def k_ram(b, n):
    b.col(n, WOODD)
    b.box(n, 0, .7, 8.0, .35)
    b.col(n, (.3, .22, .15))
    for x in (-3.8, -1.3, 1.3, 3.8):
        b.box(n, x, 1.0, .25, 2.2)
    b.col(n, (.55, .4, .28))
    b.shape(n, [-4.5, 3.0, 0, 4.3, 4.5, 3.0, 4.2, 2.8, 0, 4.0, -4.2, 2.8])
    b.col(n, (.5, .37, .25))
    b.tri(n, -4.5, 3.0, 0, 4.3, 4.5, 3.0)
    b.col(n, (.42, .3, .2), .8)
    for k in range(1, 7):
        f = k / 7.0
        b.ln(n, [-4.5 + 9.0 * f, 3.0, 0 + (-4.5 + 9.0 * f) * 0, 3.0 + 1.3 * (1 - abs(f - .5) * 2)], 1) if False else None
    b.col(n, (.3, .22, .15))
    b.ln(n, [-4.5, 3.0, 0, 4.3, 4.5, 3.0], 4)
    b.col(n, (.7, .7, .74))
    for k in range(8):
        b.ov(n, -3.5 + k * 1.0, 3.2 + .8 * (1 - abs(k - 3.5) / 3.5) * .6, .12, .12)
    for i, c in enumerate(((.7, .12, .15), (.2, .35, .7), (.9, .75, .2), (.3, .55, .3))):
        x = -3.0 + i * 2.0
        b.col(n, c)
        b.poly(n, [x - .45, 1.9, x + .45, 1.9, x + .45, 1.2, x, .95, x - .45, 1.2])
        b.col(n, WHITEW)
        b.box(n, x, 1.1, .08, .7)
    # the ram, hanging from the roof beam
    P = b.P
    n.push()
    n.tr(0, (2.9 - b.mid) * P)
    R = n.rot(0)
    m0 = b.mid
    b.mid = 0
    b.col(n, (.3, .3, .32))
    b.ln(n, [-1.4, 0, -1.4, -1.5], 2)
    b.ln(n, [1.4, 0, 1.4, -1.5], 2)
    b.col(n, (.45, .3, .2))
    b.box(n, .15, -1.9, 5.4, .55)
    b.col(n, (.62, .45, .3))
    b.box(n, .15, -1.5, 5.4, .12)
    b.col(n, (.5, .52, .56))
    b.shape(n, [2.85, -1.9, 3.5, -1.75, 3.5, -1.55, 2.85, -1.35])
    b.mid = m0
    n.pop()
    b.swings.append((R, 9, 2.2, 0))
    b.col(n, (.2, .2, .22))
    b.ov(n, -3.0, .6, 1.3, .4) if False else None
    b.wheel(n, -3.0, .6, .6, 'solid', (.35, .25, .15))
    b.wheel(n, 3.0, .6, .6, 'solid', (.35, .25, .15))


def k_catapult(b, n):
    b.col(n, WOODD)
    b.box(n, 0, .95, 6.4, .3)
    b.box(n, 0, 1.25, 5.0, .22)
    b.col(n, WOOD)
    for s in (-1, 1):
        b.ln(n, [s * .1 - .5, 1.3, s * .5 + .0, 3.1], 6) if False else None
    b.ln(n, [-1.2, 1.3, -.2, 3.3], 6)
    b.ln(n, [1.2, 1.3, .2, 3.3], 6)
    b.ln(n, [-.7, 2.2, .7, 2.2], 3)
    b.col(n, IRON)
    b.ov(n, 0, 3.3, .3, .3)
    P = b.P
    n.push()
    n.tr(0, (3.3 - b.mid) * P)
    R = n.rot(0)
    m0 = b.mid
    b.mid = 0
    b.col(n, (.5, .36, .22))
    b.limb(n, 1.1, -.5, -2.4, 1.4, .22, .16)
    b.col(n, (.35, .25, .15))
    b.ov(n, -2.55, 1.5, .55, .35)
    b.col(n, (.6, .6, .62))
    b.ov(n, -2.55, 1.75, .5, .5)
    b.col(n, (.3, .22, .15))
    b.ln(n, [1.1, -.5, 1.4, -1.2], 3)
    b.ov(n, 1.4, -1.3, .3, .3)
    b.mid = m0
    n.pop()
    b.swings.append((R, 30, 1.6, 0))
    b.col(n, (.5, .36, .22))
    b.ov(n, -2.4, 1.5, .5, .5) if False else None
    b.wheel(n, -2.3, .55, .55, 'solid', (.35, .25, .15))
    b.wheel(n, 2.3, .55, .55, 'solid', (.35, .25, .15))
    b.col(n, (.3, .22, .15))
    b.ov(n, 2.9, 1.5, .5, .5) if False else None


def k_trebuchet(b, n):
    b.col(n, WOODD)
    b.box(n, 0, .3, 12.0, .35)
    b.box(n, -2.4, .65, .6, .5)
    b.box(n, 2.4, .65, .6, .5)
    b.col(n, WOOD)
    b.ln(n, [-3.6, .8, -.3, 7.4], 8)
    b.ln(n, [3.6, .8, .3, 7.4], 8)
    b.ln(n, [-2.6, 3.0, 2.6, 3.0], 4)
    b.ln(n, [-1.6, 5.2, 1.6, 5.2], 4)
    b.col(n, IRON)
    b.ov(n, 0, 7.2, .4, .4)
    P = b.P
    n.push()
    n.tr(0, (7.2 - b.mid) * P)
    R = n.rot(0)
    m0 = b.mid
    b.mid = 0
    b.col(n, (.5, .36, .22))
    b.limb(n, -4.6, -3.0, 1.2, .9, .35, .22)
    b.col(n, (.3, .3, .32))
    b.ln(n, [1.2, .9, 1.2, -.4], 2)
    b.ov(n, 1.2, -.5, .4, .4) if False else None
    b.col(n, (.35, .3, .28))
    b.box(n, 1.2, -1.9, 1.5, 1.5)
    b.col(n, (.55, .55, .58))
    b.box(n, 1.2, -1.9, 1.5, .1)
    b.col(n, (.2, .2, .22))
    b.ln(n, [-4.6, -3.0, -5.2, -4.4], 2)
    b.col(n, (.6, .6, .62))
    b.ov(n, -5.3, -4.6, .55, .55)
    b.mid = m0
    n.pop()
    b.swings.append((R, 10, 1.2, 0))
    b.col(n, (.6, .6, .62))
    b.ov(n, -5.2, .5, .5, .5) if False else None


def k_siege_tower(b, n):
    b.col(n, WOODD)
    b.box(n, 0, 1.0, 6.4, .3)
    for lv in range(4):
        y = 1.3 + lv * 3.0
        b.col(n, (.5, .36, .24))
        b.box(n, 0, y, 6.0, 3.0)
        b.col(n, (.55, .4, .28), .9)
        b.box(n, 0, y + .15, 5.6, 2.7)
        b.col(n, (.3, .22, .15))
        b.box(n, 0, y, 6.2, .28)
        b.ln(n, [-3.0, y, 0, y + 3.0], 3) if False else None
        b.ln(n, [-2.8, y + .3, 2.8, y + 2.8], 3)
        b.ln(n, [2.8, y + .3, -2.8, y + 2.8], 3)
        b.win(n, -1.0, y + 1.5, .3, 1.0, 'slit')
        b.win(n, 1.0, y + 1.5, .3, 1.0, 'slit')
    b.col(n, (.3, .22, .15))
    b.box(n, 0, 13.3, 6.3, .3)
    b.battle(n, 0, 13.6, 6.0, .8, (.45, .33, .22), .9, .6)
    b.col(n, (.5, .36, .22))
    b.poly(n, [3.0, 13.4, 5.6, 12.7, 5.6, 12.45, 3.0, 12.7])
    b.col(n, (.3, .22, .15))
    b.ln(n, [3.0, 13.5, 5.6, 12.9], 1)
    b.ln(n, [-3.0, 1.3, -3.4, 12.7], 1) if False else None
    for k in range(10):
        b.ln(n, [-3.05, 1.5 + k * 1.2, -3.35, 1.5 + k * 1.2], 2)
    for x, c in ((-1.4, (.7, .12, .15)), (1.4, (.2, .35, .7))):
        b.col(n, c)
        b.poly(n, [x - .2, 12.9, x + .2, 12.9, x + .2, 14.7, x - .2, 14.7]) if False else None
    b.flag(n, 0, 14.2, 1.4, (.7, .12, .15), 1.4, .8)
    for x in (-1.6, 0, 1.6):
        b.col(n, (.7, .7, .74))
        b.ov(n, x, 14.1, .3, .3)
    b.wheel(n, -2.2, .7, .7, 'solid', (.35, .25, .15))
    b.wheel(n, 2.2, .7, .7, 'solid', (.35, .25, .15))


def k_longship(b, n):
    hull = (.45, .28, .16)
    b.col(n, hull)
    b.shape(n, [-9.4, 2.4, -9.0, 1.4, -7.5, .55, -4.0, .22, 4.0, .22, 7.5, .6, 9.0, 1.5, 9.7, 3.0, 9.4, 3.3, 8.7, 2.0, 6.0, 1.45, -6.0, 1.4, -8.7, 2.1, -9.1, 3.1])
    b.col(n, _mul(hull, .7))
    for k in range(3):
        b.ln(n, [-8.2 + k * .6, .8 + k * .3, 8.2 - k * .5, .8 + k * .3], 1)
    b.col(n, (.55, .38, .22))
    b.shape(n, [9.0, 1.5, 9.7, 3.0, 9.6, 5.0, 9.2, 5.4, 9.7, 5.6, 10.1, 5.2, 9.9, 4.4, 10.2, 3.2, 9.7, 1.6])
    b.col(n, (.8, .15, .1))
    b.ov(n, 9.95, 5.3, .26, .22)
    b.col(n, DARK)
    b.ov(n, 9.9, 5.35, .08, .08)
    b.col(n, hull)
    b.poly(n, [-9.0, 1.6, -9.7, 3.4, -9.5, 4.4, -9.0, 3.2])
    for k in range(14):
        b.col(n, [(.75, .15, .12), (.95, .8, .2), (.95, .95, .9), (.2, .35, .65)][k % 4])
        b.ov(n, -7.4 + k * 1.15, 1.5, .85, .85)
        b.col(n, IRON)
        b.ov(n, -7.4 + k * 1.15, 1.5, .2, .2)
    b.col(n, WOODD)
    b.box(n, 0, 1.4, .3, 8.0)
    b.ln(n, [-3.8, 8.2, 3.8, 8.2], 4)
    for k in range(6):
        b.col(n, (.8, .15, .12) if k % 2 == 0 else (.95, .93, .88))
        b.poly(n, [-3.6 + k * 1.2, 8.1, -2.4 + k * 1.2, 8.1, -2.5 + k * 1.2, 4.0, -3.5 + k * 1.2, 4.0])
    b.col(n, (.3, .22, .15))
    b.ln(n, [0, 9.4, -9.2, 3.2], 1)
    b.ln(n, [0, 9.4, 9.5, 3.4], 1)
    b.ln(n, [-3.5, 4.0, -8.0, 1.6], 1)
    b.ln(n, [3.5, 4.0, 8.0, 1.6], 1)
    b.flag(n, 0, 9.3, .7, (.8, .15, .12), 1.6, .8)
    for i, x in enumerate((-5.6, -3.2, -.8, 1.6, 4.0, 6.4)):
        P = b.P
        n.push()
        n.tr(x * P, (1.6 - b.mid) * P)
        R = n.rot(0)
        b.col(n, WOOD)
        n.line([-.7 * P, .8 * P, 1.2 * P, -1.2 * P], 4)
        b.col(n, (.6, .45, .3))
        n.ell(1.3 * P, -1.3 * P, .6 * P, .2 * P)
        n.pop()
        b.swings.append((R, 12, 2.4, i * .5))
        b.col(n, [(.4, .3, .2), (.8, .6, .3)][i % 2])
        b.ov(n, x - .5, 1.95, .34, .36)
    b.col(n, (.2, .45, .62), .6)
    for k in range(10):
        b.ov(n, -9 + k * 2.0, .3, 2.2, .55)
    b.col(n, (.9, .95, 1.0), .5)
    for k in range(10):
        b.ln(n, [-9.6 + k * 2.0, .45, -8.8 + k * 2.0, .45], 1)


def k_cog(b, n):
    hull = (.42, .28, .18)
    b.col(n, hull)
    b.shape(n, [-8.0, 3.2, -7.6, 1.2, -5.0, .4, 5.0, .4, 7.8, 1.2, 8.2, 3.4, 7.2, 3.3, 7.0, 3.6, 6.0, 3.6, -5.6, 3.6, -6.0, 5.0, -7.4, 5.0, -7.6, 3.4])
    b.col(n, _mul(hull, .7))
    for k in range(4):
        b.ln(n, [-7.4 + k * .3, .9 + k * .65, 7.8 - k * .3, .9 + k * .65], 1)
    b.col(n, (.55, .4, .26))
    b.box(n, 7.0, 3.6, 2.6, 1.3)
    b.box(n, -6.7, 5.0, 2.6, 1.2)
    b.col(n, (.3, .22, .15))
    b.battle(n, 7.0, 4.9, 2.6, .5, (.55, .4, .26), .5, .4)
    b.battle(n, -6.7, 6.2, 2.6, .5, (.55, .4, .26), .5, .4)
    for k in range(9):
        b.col(n, [(.75, .15, .12), (.95, .8, .2), (.95, .95, .9)][k % 3])
        b.ov(n, -4.6 + k * 1.1, 3.4, .8, .8)
    b.col(n, WOODD)
    b.box(n, 1.0, 3.6, .4, 8.4)
    b.box(n, 1.0, 11.6, 1.6, .6)
    b.col(n, (.95, .93, .88))
    b.poly(n, [-3.8, 11.3, 5.8, 11.3, 5.4, 5.2, -3.4, 5.2])
    b.col(n, (.8, .12, .12))
    b.box(n, 1.0, 6.2, 8.4, .0) if False else None
    b.box(n, 1.0, 7.4, .9, 3.2)
    b.box(n, 1.0, 8.4, 3.4, .9)
    b.col(n, (.3, .22, .15))
    b.ln(n, [-3.8, 11.3, 5.8, 11.3], 3)
    b.ln(n, [1.0, 12.4, -7.0, 6.2], 1)
    b.ln(n, [1.0, 12.4, 7.0, 4.9], 1)
    b.ln(n, [1.0, 12.4, 1.0, 13.6], 2)
    b.flag(n, 1.0, 12.2, 1.4, (.2, .35, .7), 1.8, .9)
    b.col(n, IRON)
    b.ov(n, -6.0, 3.0, .35, .5) if False else None
    b.col(n, (.2, .45, .62), .6)
    for k in range(9):
        b.ov(n, -8.0 + k * 2.0, .3, 2.2, .55)


def k_market_cart(b, n):
    cart_bed(b, n, -3.2, .6, .85, .4, (.6, .3, .22))
    for x, c in ((-2.6, (.85, .25, .2)), (-1.8, (.95, .7, .2)), (-.9, (.45, .7, .3)), (-.1, (.9, .45, .15))):
        b.crate(n, x, 1.0, .75, .3, c)
    b.col(n, WOODD)
    for x in (-3.1, .5):
        b.box(n, x, 1.0, .1, 1.8)
    b.awning(n, -1.3, 2.6, 4.1, .85, (.7, .12, .15), GOLD, 8)
    b.banner(n, -3.4, 3.8, .8, 1.8, (.2, .35, .7), 'star')
    b.hang_food(n, -2.0, 2.65, 'sausage') if hasattr(b, 'hang_food') else None
    shaft(b, n, .6, .95, 3.2, 1.1)
    b.beast(n, 2.9, 'donkey', (.5, .46, .42))
    axle_wheels(b, n, [(-1.2, .65)])
    man(b, n, -4.2, 0, (.6, .3, .3), hat='cap', walk=1)


def k_infirmary_wagon(b, n):
    cart_bed(b, n, -5.2, 1.4, .95, .15, WOODL)
    canvas_cover(b, n, -5.1, 1.3, 1.1, 1.0, (.94, .92, .85), 1.1)
    b.cross(n, -1.9, 1.6, 1.2)
    for k in range(5):
        b.col(n, [(.45, .6, .32), (.55, .5, .3), (.35, .55, .4)][k % 3])
        b.poly(n, [-4.7 + k * .5, 1.1, -4.5 + k * .5, 1.1, -4.55 + k * .5, .5, -4.65 + k * .5, .5]) if False else None
        b.poly(n, [-4.6 + k * .45, 1.1, -4.4 + k * .45, 1.1, -4.45 + k * .45, .55, -4.55 + k * .45, .55])
    b.col(n, WOODD)
    b.box(n, 1.65, 1.2, .7, .1)
    b.driver(n, 1.8, 1.3, (.85, .85, .8), 'cap')
    b.lantern(n, 1.35, 2.0)
    shaft(b, n, 1.4, 1.05, 4.3, 1.15)
    b.beast(n, 4.0, 'horse', (.78, .78, .8), 1.0, (.55, .55, .58))
    axle_wheels(b, n, [(-3.7, .85), (.3, .6)])


def k_scholar_wagon(b, n):
    cart_bed(b, n, -5.0, 1.4, .95, .15, WOODL)
    b.col(n, (.5, .36, .24))
    b.box(n, -1.8, 1.1, 6.2, 2.1)
    b.col(n, (.14, .1, .08))
    b.box(n, -2.4, 1.3, 3.8, 1.6)
    for r in range(3):
        b.col(n, WOODD)
        b.box(n, -2.4, 1.3 + r * .55, 3.8, .06)
        rr = random.Random(r + 5)
        xx = -4.2
        while xx < -.7:
            bw = rr.uniform(.12, .22)
            b.col(n, rr.choice([(.62, .22, .2), (.2, .3, .55), (.3, .5, .3), (.7, .55, .25), (.8, .75, .65)]))
            b.box(n, xx + bw / 2, 1.36 + r * .55, bw, .42)
            xx += bw + .02
    b.col(n, WOODD)
    b.shape(n, [-5.2, 3.2, -1.8, 4.5, 1.6, 3.2])
    b.col(n, (.4, .3, .2))
    b.roof_gable(n, -1.8, 3.2, 6.2, 1.3, .4, (.4, .3, .22)) if False else None
    b.col(n, (.9, .85, .7))
    for x in (-3.4, -1.2, .6):
        b.ov(n, x, 4.0, .5, .25)
    b.col(n, (.95, .93, .86))
    b.box(n, .7, 1.4, 1.0, .6)
    b.book(n, .7, 2.0, .5)
    b.banner(n, -5.1, 4.5, .9, 2.0, (.2, .3, .6), 'book')
    b.col(n, WOODD)
    b.box(n, 2.0, 1.2, .8, .1)
    b.driver(n, 2.0, 1.3, (.25, .3, .5), 'top')
    shaft(b, n, 1.4, 1.05, 4.4, 1.15)
    b.beast(n, 4.1, 'horse', CHEST)
    axle_wheels(b, n, [(-3.8, .85), (.3, .6)])


# ================================================================================================ the catalogue
VSPECS = []
_VZ = {'vvv': 'village', 'vtn': 'town', 'vcy': 'city', 'vcs': 'castle'}


def V(z, label, W, H, fn, civic='vehicle', speed=3.0):
    k = len([s for s in VSPECS if s['zone'] == z]) + 1
    VSPECS.append(dict(key='%s%02d' % (z, k), zone=z, zname=_VZ[z], label=label, W=W, H=H, fn=fn, p={}, civic=civic, speed=speed))


V('vvv', 'Wheelbarrow', 2.2, 1.1, v_wheelbarrow, 'hand', 1.0)
V('vvv', 'Handcart', 4.2, 1.6, v_handcart, 'hand', 1.3)
V('vvv', 'Hay wagon with horse', 11.2, 3.8, v_hay_wagon, 'farm', 2.0)
V('vvv', 'Ox cart', 9.2, 2.8, v_ox_cart, 'farm', 1.6)
V('vvv', 'Plough with ox', 8.2, 2.6, v_plough, 'farm', 1.4)
V('vvv', 'Bicycle', 2.2, 1.6, v_bicycle, 'bike', 3.0)
V('vvv', 'Old tractor', 4.4, 3.0, v_tractor, 'farm', 3.0)
V('vvv', 'Farm pickup', 5.6, 2.2, v_pickup, 'truck', 4.0)
V('vvv', 'Rowing boat', 5.8, 2.0, v_rowboat, 'boat', 1.0)
V('vvv', 'Village MARKET donkey cart', 8.4, 3.5, v_market_cart, 'market', 1.8)
V('vvv', 'Village AMBULANCE cart', 10.4, 3.5, v_ambulance_cart, 'hospital', 2.0)
V('vvv', 'Village SCHOOL wagon', 10.6, 3.6, v_school_wagon, 'school', 2.0)
V('vtn', 'Stagecoach', 15.4, 4.4, t_stagecoach, 'carriage', 2.6)
V('vtn', 'Carriage', 9.2, 3.2, t_carriage, 'carriage', 2.4)
V('vtn', "Brewer's dray", 10.2, 3.4, t_dray, 'cargo', 1.8)
V('vtn', 'Bakery van', 6.0, 2.6, t_bakery_van, 'van', 4.0)
V('vtn', 'Vintage car', 5.2, 2.0, t_vintage_car, 'car', 4.5)
V('vtn', 'Motorbike with sidecar', 3.8, 1.6, t_motorbike, 'bike', 4.0)
V('vtn', 'Tram', 12.0, 5.2, t_tram, 'rail', 3.5)
V('vtn', 'Steam train', 24.0, 4.8, t_steam_train, 'rail', 4.0)
V('vtn', 'Town SCHOOL bus', 9.6, 3.4, t_school_bus, 'school', 4.0)
V('vtn', 'Town MARKET truck', 8.4, 3.6, t_market_truck, 'market', 4.0)
V('vtn', 'Town AMBULANCE', 6.6, 2.8, t_ambulance, 'hospital', 4.5)
V('vtn', 'Fire engine', 8.6, 3.6, t_fire_engine, 'fire', 4.5)
V('vtn', 'Canal barge', 16.2, 4.0, t_barge, 'boat', 0.8)
V('vcy', 'Sedan', 5.0, 1.8, c_sedan, 'car', 5.0)
V('vcy', 'Hatchback', 4.2, 1.8, c_hatch, 'car', 5.0)
V('vcy', 'SUV', 5.0, 2.0, c_suv, 'car', 5.0)
V('vcy', 'Sports car', 4.6, 1.4, c_sports, 'car', 5.5)
V('vcy', 'Taxi', 5.0, 2.0, c_taxi, 'car', 5.0)
V('vcy', 'Delivery van', 6.2, 2.9, c_van, 'van', 5.0)
V('vcy', 'City bus', 12.8, 3.5, c_bus, 'bus', 4.5)
V('vcy', 'City SCHOOL bus', 11.4, 3.5, c_school_bus, 'school', 4.5)
V('vcy', 'City MARKET delivery truck', 9.2, 3.6, c_market_truck, 'market', 4.5)
V('vcy', 'City AMBULANCE', 6.6, 3.2, c_ambulance, 'hospital', 5.0)
V('vcy', 'Fire truck', 10.4, 3.8, c_fire_truck, 'fire', 4.5)
V('vcy', 'Police car', 5.0, 2.0, c_police, 'police', 5.5)
V('vcy', 'Metro train', 23.4, 3.8, c_metro, 'rail', 5.0)
V('vcs', 'Supply wagon', 16.0, 4.6, k_supply, 'cargo', 2.0)
V('vcs', 'Royal coach', 13.6, 4.4, k_royal_coach, 'carriage', 2.4)
V('vcs', 'Knight on warhorse', 6.0, 4.0, k_knight, 'mount', 2.4)
V('vcs', 'Battering ram', 9.6, 4.6, k_ram, 'siege', 1.0)
V('vcs', 'Catapult', 7.0, 4.8, k_catapult, 'siege', 1.0)
V('vcs', 'Trebuchet', 12.6, 10.4, k_trebuchet, 'siege', 1.0)
V('vcs', 'Siege tower', 9.4, 15.4, k_siege_tower, 'siege', 1.0)
V('vcs', 'Longship', 21.6, 10.0, k_longship, 'boat', 1.0)
V('vcs', 'Merchant cog', 18.4, 14.0, k_cog, 'boat', 1.0)
V('vcs', 'Castle MARKET cart', 9.0, 4.0, k_market_cart, 'market', 1.8)
V('vcs', 'Castle INFIRMARY wagon', 11.2, 3.8, k_infirmary_wagon, 'hospital', 2.0)
V('vcs', "Scholars' (school) wagon", 11.0, 4.7, k_scholar_wagon, 'school', 2.0)
assert len(VSPECS) == 50, len(VSPECS)


def build(key, night=False):
    sp = next(s for s in VSPECS if s['key'] == key)
    return Vehicle(sp['key'], sp, night)


for _s in VSPECS:
    C.FACTORY[_s['key']] = (lambda s=_s: Vehicle(s['key'], s))
