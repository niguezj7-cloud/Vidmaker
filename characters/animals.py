"""Animals - group 7: 50 ANIMALS in side profile (facing right) with walk / hop / waddle / flap cycles.

    FARM      afm01..afm12   cow, bull, sheep, lamb, goat, pig, horse, donkey, hen, rooster, duck, goose
    PETS      apt01..apt13   labrador, German shepherd, puppy, terrier, cat, kitten, rabbit, guinea pig, mouse, pigeon, sparrow, parrot, goldfish bowl
    WOODLAND  awl01..awl13   stag, doe, wolf, fox, brown bear, boar, hare, squirrel, badger, hedgehog, raccoon, owl, eagle
    EXOTIC    aex01..aex12   elephant, giraffe, lion, zebra, camel, tiger, kangaroo, penguin, crocodile, hippo, gorilla, polar bear

Same scale as everything else: 19 px/m (= buildings.PXM, people at actor zoom 0.1).  Actor.r = half the height; ground at -r; facing right (actor.sx = -1 to
face left).  Poses: 'idle' (breathing, tail, ears, blinking head) and 'walk' (the gait of the species: trot, hop, waddle, knuckle-walk, flapping flight, swimming).
Night: animals.build(key, night=True) darkens them.  The quadruped generator (Creature.quad) and the bird generator (Creature.bird) take plain dicts, so a new
animal is ~12 lines.
"""
import math
import random

import cinema as C
from cinema import Actor, DARK, WHITE
import buildings
import vehicles
from buildings import Building, PXM, _mix, _mul, arc
from vehicles import Vehicle

PINK, CREAMC = (.93, .70, .68), (.95, .92, .84)


def ell_poly(cx, cy, rx, ry, rot=0.0, k=26):
    out = []
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for i in range(k):
        a = 2 * math.pi * i / k
        x, y = rx * math.cos(a), ry * math.sin(a)
        out += [cx + x * c - y * s, cy + x * s + y * c]
    return out


class Creature(Vehicle):
    layer = 'bg'

    def __init__(self, name, spec, night=False):
        self.sp, self.night = spec, night
        self.P, self.W, self.H = PXM, float(spec['W']), float(spec['H'])
        self.mid = self.H / 2.0
        self.rng = random.Random(name)
        self.flags, self.puffs, self.rots = [], [], []
        self.wheels, self.beasts, self.blinks, self.swings = [], [], [], []
        self.legs, self.tails, self.heads, self.flaps, self.sways, self.fish = [], [], [], [], [], []
        self.bodyT = None
        self.speed = float(spec.get('speed', 1.0))
        self.gait = spec.get('gait', 'trot')
        self.hopH = float(spec.get('hop', .0))
        Actor.__init__(self, name, self.H * PXM / 2.0, z=1)

    def build(self, n):
        self.frame(n)
        n.col((0, 0, 0), .16)
        self.ov(n, 0, .02, self.W * .9, .16 + self.W * .03)
        n.push()
        self.bodyT = n.tr(0, 0)
        self.sp['fn'](self, n, **self.sp['p'])
        n.pop()
        n.pop()

    # ------------------------------------------------------------------ local frames
    def local(self, n, x, y):
        n.push()
        n.tr(x * self.P, (y - self.mid) * self.P)
        R = n.rot(0)
        m0 = self.mid
        self.mid = 0
        return R, m0

    def endlocal(self, n, m0):
        self.mid = m0
        n.pop()

    def poly_e(self, n, cx, cy, rx, ry, rot=0.0):
        self.poly(n, ell_poly(cx, cy, rx, ry, rot))

    # ------------------------------------------------------------------ animation
    def animate(self, t):
        walk = getattr(self, 'pose', 'idle') == 'walk'
        om = self.speed * 3.2
        ph = t * om
        for R, S, ph0 in self.flags:
            R.angle = 7 * math.sin(t * 3.2 + ph0)
        for T, S, x0, y0, ph0 in self.puffs:
            u = ((t * .15) + ph0) % 1.0
            T.xy = (x0, y0 + u * 2.5 * PXM)
            S.xyz = (.4 + u, .4 + u, 1)
        for (U, L, front, off, kind, amp) in self.legs:
            if not walk:
                U.angle, L.angle = 0, 0
                continue
            if self.gait == 'hop':
                q = ph * 1.0
                f = max(0.0, math.sin(q))
                U.angle = (-30 * f + 8) if front else (35 * f - 10)
                L.angle = (50 * f) if front else (-65 * f)
            elif self.gait == 'waddle':
                q = ph + (math.pi if off else 0)
                U.angle = amp * math.sin(q)
                L.angle = 0
            else:
                q = ph + (0 if (front == bool(off)) else math.pi)
                U.angle = amp * math.sin(q) * (1 if front else .85)
                flex = max(0.0, math.sin(q + 1.0))
                if kind == 'foreleg':
                    L.angle = -38 * flex
                else:
                    L.angle = 34 * flex
        for R, a, spd, p0 in self.tails:
            R.angle = a * math.sin(t * spd + p0) * (1.5 if walk else 1.0)
        for R, a in self.heads:
            R.angle = (3.5 * math.sin(ph * (1.0 if self.gait != 'waddle' else .5) + 1) if walk else a * math.sin(t * .8))
        for R, amp, spd, p0 in self.flaps:
            R.angle = amp * math.sin(t * spd + p0)
        for R, amp, spd, p0 in self.sways:
            R.angle = amp * math.sin(t * spd + p0) * (1 if walk else .3)
        if self.bodyT is not None:
            if self.gait == 'hop' and walk:
                self.bodyT.xy = (0, abs(math.sin(ph)) * self.hopH * PXM)
            elif self.gait == 'fly':
                self.bodyT.xy = (0, (math.sin(t * 5) * .12 + .0) * PXM)
            elif self.gait == 'swim':
                self.bodyT.xy = (0, 0)
            elif walk:
                self.bodyT.xy = (0, abs(math.sin(ph)) * .025 * PXM * (1 + self.W * .2))
            else:
                self.bodyT.xy = (0, math.sin(t * 1.9) * .006 * PXM * (1 + self.W))
        for R, x0, y0, a, spd, p0 in self.fish:
            R.xy = (x0 + a * math.sin(t * spd + p0) * PXM, y0 + .06 * math.sin(t * spd * 2) * PXM)

    # ------------------------------------------------------------------ leg
    def _leg(self, n, x, ytop, up, lo, w0, w1, foot, color, front, off, amp, fwid, claw_c=(.2, .17, .15), band=None):
        P = self.P
        m0 = self.mid
        n.push()
        n.tr(x * P, (ytop - m0) * P)
        U = n.rot(0)
        self.mid = 0
        self.col(n, color)
        self.limb(n, 0, 0, 0, -up, w0, w1)
        if band:
            self.col(n, band, .85)
            for k in range(1, 4):
                self.box(n, 0, -up * k / 4.0, w0 * .95, .035)
        n.push()
        n.tr(0, -up * P)
        L = n.rot(0)
        self.col(n, color)
        self.limb(n, 0, 0, 0, -lo + .04, w1, w1 * .75)
        if band:
            self.col(n, band, .85)
            for k in range(1, 4):
                self.box(n, 0, -lo * k / 4.0, w1 * .95, .03)
        if foot == 'hoof':
            self.col(n, (.16, .13, .12))
            self.box(n, w1 * .08, -lo, w1 * 1.1, w1 * .8)
        elif foot == 'paw':
            self.col(n, _mul(color, .9))
            self.ov(n, w1 * .35, -lo + w1 * .35, w1 * 1.9, w1 * .8)
            self.col(n, claw_c)
            for k in range(3):
                self.ov(n, w1 * .95 + k * 0, -lo + w1 * .2 + (k - 1) * .0, .01, .01)
        elif foot == 'foot':
            self.col(n, _mul(color, .8))
            self.ov(n, 0, -lo + w1 * .25, w1 * 1.4, w1 * .6)
            self.col(n, (.85, .82, .74))
            for k in (-1, 0, 1):
                self.ov(n, k * w1 * .38, -lo + w1 * .1, w1 * .28, w1 * .26)
        elif foot == 'claw':
            self.col(n, _mul(color, .85))
            self.ov(n, w1 * .3, -lo + w1 * .2, w1 * 1.7, w1 * .5)
        elif foot == 'cloven':
            self.col(n, (.2, .17, .15))
            self.box(n, w1 * .1, -lo, w1 * 1.0, w1 * .7)
            self.col(n, (.1, .09, .09))
            self.ln(n, [w1 * .1, -lo, w1 * .1, -lo + w1 * .6], 1)
        self.mid = m0
        n.pop()
        n.pop()
        self.legs.append((U, L, front, off, 'foreleg' if front else 'hindleg', amp))

    # ------------------------------------------------------------------ the quadruped generator
    def quad(self, n, **q):
        P = self.P
        d = dict(bl=1.4, bh=.6, leg=.5, fw=.14, hw=.16, color=(.6, .4, .3), belly=None, dark=None, legcolor=None, foot='hoof', neck=[(.3, .3)],
                 nw=None, head=None, ear=None, tail=None, chest=1.0, rump=1.0, pre=None, body=None, headx=None, post=None, amp=24, band=None,
                 eye=(.62, .3), snout='taper', ang=-30, hl=.35, hw0=.25, hw1=.16, nose=(.12, .09, .09), ratio=.5, sx=0.0, bellydrop=0.0, jaw=None, hcolor=None, ncolor=None, neckx=None)
        d.update(q)
        bl, bh = d['bl'], d['bh']
        by = d['leg'] + bh * .38
        color = d['color']
        legc = d['legcolor'] or d['dark'] or _mul(color, .78)
        far = _mul(legc, .72)
        ptop = by - bh * .38
        up_f = ptop * d['ratio']
        lo_f = ptop - up_f
        self.col(n, color)
        ctx = dict(by=by, bl=bl, bh=bh, ptop=ptop)
        # far legs
        for xx, front, fw in ((bl * .32, True, d['fw']), (-bl * .34, False, d['hw'])):
            self._leg(n, xx + .1 * bl * .2, ptop, up_f, lo_f, fw, fw * .55, d['foot'], far, front, 1, d['amp'], fw, band=d['band'])
        # tail first (behind the body)
        tl = d['tail']
        tailR = None
        if tl:
            tailR = self._tail(n, -bl * .48, by + bh * .22, tl, color, d, ctx)
        if d['pre']:
            d['pre'](self, n, ctx)
        # body
        self.col(n, color)
        self.ov(n, 0, by, bl, bh)
        self.ov(n, bl * .3, by - .02, bl * .5, bh * 1.08 * d['chest'])
        self.ov(n, -bl * .32, by + .02, bl * .46, bh * 1.04 * d['rump'])
        if d['belly']:
            self.col(n, d['belly'])
            self.poly(n, ell_poly(0, by - bh * .3, bl * .42, bh * .2))
            self.ov(n, bl * .08, by - bh * .32, bl * .55, bh * .3) if False else None
        self.col(n, _mix(color, (1, 1, 1), .3), .35)
        self.ov(n, 0, by + bh * .22, bl * .72, bh * .28)
        self.col(n, _mul(color, .75), .3)
        self.ov(n, 0, by - bh * .3, bl * .78, bh * .26)
        if d['body']:
            d['body'](self, n, ctx)
        # near legs
        for xx, front, fw in ((bl * .32, True, d['fw']), (-bl * .34, False, d['hw'])):
            self._leg(n, xx, ptop, up_f, lo_f, fw, fw * .55, d['foot'], legc, front, 0, d['amp'], fw, band=d['band'])
        if d['post']:
            d['post'](self, n, ctx)
        # neck
        jx, jy = bl * .40 + d['sx'], by + bh * .2
        wd = d['nw'] or (bh * .62, bh * .36)
        pts = [(jx, jy)]
        for (dx, dy) in d['neck']:
            pts.append((pts[-1][0] + dx, pts[-1][1] + dy))
        self.col(n, d['ncolor'] or color)
        k = len(pts) - 1
        for i in range(k):
            w0 = wd[0] + (wd[1] - wd[0]) * i / float(k)
            w1 = wd[0] + (wd[1] - wd[0]) * (i + 1) / float(k)
            self.limb(n, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w0, w1)
        hx, hy = pts[-1]
        ctx.update(hx=hx, hy=hy, neckpts=pts)
        if d['neckx']:
            d['neckx'](self, n, ctx)
        # head
        R, m0 = self.local(n, hx, hy)
        n.push()
        n.rot(d['ang'])
        hl, w0h, w1h = d['hl'], d['hw0'], d['hw1']
        dk = d['dark'] or _mul(color, .8)
        hc = d['hcolor'] or color
        self.col(n, hc)
        self.limb(n, 0, 0, hl, 0, w0h, w1h)
        sn = d['snout']
        if sn == 'round':
            self.ov(n, hl, 0, w1h * 1.1, w1h * 1.1)
            self.col(n, hc)
        elif sn == 'flat':
            self.col(n, _mul(color, 1.08))
            self.ov(n, hl, -w1h * .05, w1h * .6, w1h * 1.5)
            self.col(n, d['nose'])
            self.ov(n, hl + w1h * .22, -w1h * .1, w1h * .16, w1h * .22)
        elif sn == 'box':
            self.col(n, _mul(color, 1.05))
            self.ov(n, hl, -w1h * .1, w1h * 1.15, w1h * 1.3)
        elif sn == 'croc':
            self.col(n, _mul(color, .82))
            self.limb(n, 0, -w0h * .22, hl, -w1h * .25, w0h * .5, w1h * .5)
            self.col(n, (.95, .93, .85))
            for i in range(10):
                xx = hl * .1 + i * hl * .085
                self.tri(n, xx, -w1h * .02, xx + .03, -w1h * .02, xx + .015, -w1h * .11) if False else None
        if sn in ('taper', 'round', 'box'):
            self.col(n, d['nose'])
            self.ov(n, hl + w1h * (.2 if sn != 'box' else .45), w1h * .1, w1h * .3, w1h * .26)
        if d['belly'] and sn in ('taper', 'round', 'box'):
            self.col(n, d['belly'])
            self.limb(n, hl * .15, -w0h * .25, hl * .95, -w1h * .3, w0h * .38, w1h * .36)
        if d['jaw']:
            d['jaw'](self, n, ctx)
        # eye
        self.col(n, (.98, .97, .92))
        self.ov(n, hl * d['eye'][0], w0h * d['eye'][1], .075, .075) if False else None
        self.col(n, DARK)
        self.ov(n, hl * d['eye'][0], w0h * d['eye'][1], .05, .05)
        self.col(n, (1, 1, 1), .9)
        self.ov(n, hl * d['eye'][0] + .012, w0h * d['eye'][1] + .015, .015, .015)
        e = d['ear']
        if e:
            self._ear(n, e, hc, hl, w0h)
        if d['headx']:
            d['headx'](self, n, ctx)
        n.pop()
        self.endlocal(n, m0)
        self.heads.append((R, 2.0))
        if tailR is not None:
            pass
        return ctx

    def _ear(self, n, e, color, hl, w0h):
        kind, l = e[0], e[1]
        c = e[2] if len(e) > 2 else _mul(color, .85)
        ox = hl * (e[3] if len(e) > 3 else .08)
        self.col(n, c)
        if kind == 'point':
            self.tri(n, ox - l * .35, w0h * .38, ox + l * .3, w0h * .38, ox - l * .1, w0h * .38 + l)
            self.col(n, (.9, .6, .6), .6)
            self.tri(n, ox - l * .2, w0h * .42, ox + l * .15, w0h * .42, ox - l * .05, w0h * .38 + l * .75)
        elif kind == 'round':
            self.ov(n, ox, w0h * .5 + l * .3, l * .8, l)
        elif kind == 'long':
            self.limb(n, ox, w0h * .35, ox - l * .5, w0h * .35 + l, l * .32, l * .24)
            self.col(n, (.92, .65, .68), .8)
            self.limb(n, ox, w0h * .4, ox - l * .5, w0h * .35 + l * .9, l * .14, l * .12)
        elif kind == 'floppy':
            self.poly(n, [ox - l * .25, w0h * .4, ox + l * .3, w0h * .4, ox + l * .45, -w0h * .6, ox - l * .05, -w0h * .9 - l * .2])
        elif kind == 'side':
            self.limb(n, ox, w0h * .2, ox - l * .6, w0h * .2 - l * .3, l * .45, l * .3)

    def _tail(self, n, x, y, spec, color, d, ctx):
        kind, l = spec[0], spec[1]
        c = spec[2] if len(spec) > 2 else color
        R, m0 = self.local(n, x, y)
        self.col(n, c)
        if kind == 'horse':
            self.poly(n, [0, 0, -.1 * l, .02, -.3 * l, -.5 * l, -.28 * l, -l, -.12 * l, -l, -.05 * l, -.4 * l])
        elif kind == 'cow':
            self.limb(n, 0, 0, -.08, -l, .06, .04)
            self.col(n, _mul(c, .5))
            self.ov(n, -.1, -l - .08, .14, .3)
        elif kind == 'dog':
            self.limb(n, 0, 0, -l * .8, l * .6, .12, .06)
        elif kind == 'cat':
            self.limb(n, 0, 0, -l * .3, l * .5, .06, .05)
            self.limb(n, -l * .3, l * .5, -l * .1, l * .95, .05, .04)
        elif kind == 'pig':
            self.ln(n, [0, 0, -.1, .08, -.18, .02, -.12, -.08, -.04, -.04], 2)
        elif kind == 'short':
            self.ov(n, -l * .4, 0, l, l * .8)
        elif kind == 'bushy':
            self.poly(n, ell_poly(-l * .3, l * .4, l * .5, l * .55, 20))
            self.col(n, _mix(c, (1, 1, 1), .3), .5)
            self.poly(n, ell_poly(-l * .25, l * .55, l * .25, l * .3, 20))
        elif kind == 'fox':
            self.poly(n, ell_poly(-l * .5, -l * .05, l * .6, l * .3, -10))
            self.col(n, (.97, .95, .92))
            self.poly(n, ell_poly(-l * .98, -l * .12, l * .22, l * .22, -10))
        elif kind == 'croc':
            self.poly(n, [0, .2, -l, .02, -l, -.02, 0, -.25])
            self.col(n, _mul(c, .7))
            for k in range(8):
                xx = -.1 - k * l / 8.5
                self.tri(n, xx, .18 - k * .02, xx - .12, .2 - k * .02, xx - .06, .3 - k * .03)
        elif kind == 'lion':
            self.limb(n, 0, 0, -.08, -l, .07, .05)
            self.col(n, (.35, .25, .12))
            self.ov(n, -.1, -l - .1, .2, .34)
        elif kind == 'ring':
            for k in range(6):
                self.col(n, (.75, .72, .68) if k % 2 == 0 else (.18, .16, .16))
                self.limb(n, -k * l / 6.5 * .8, -k * l / 6.5 * .1, -(k + 1) * l / 6.5 * .8, -(k + 1) * l / 6.5 * .1 - .02, .2, .2)
        elif kind == 'stag':
            self.poly(n, [0, 0, -.12, .02, -.22, -.18, -.06, -.2])
            self.col(n, (.97, .95, .92))
            self.poly(n, ell_poly(-.08, -.12, .1, .14))
        elif kind == 'elephant':
            self.limb(n, 0, 0, -.1, -l, .08, .05)
            self.col(n, (.3, .28, .28))
            self.ov(n, -.1, -l - .08, .12, .24)
        elif kind == 'polar':
            self.ov(n, -.05, .0, .2, .16)
        elif kind == 'thin':
            self.ln(n, [0, 0, -l * .4, .05, -l * .7, -.02, -l, .04], 2)
        self.endlocal(n, m0)
        self.tails.append((R, 7.0, 2.3, self.rng.random() * 6))
        return R


class _Dummy:
    angle = 0.0


# ================================================================================================ birds and special creatures
def _bird(self, n, **q):
    P = self.P
    d = dict(bl=.5, bh=.32, legh=.28, tilt=12, color=(.6, .4, .3), belly=None, wing=None, head=.13, neck=(.1, .18), beak=(.09, .04), beakc=(.9, .65, .15),
             tail=(.25, .15), tailc=None, comb=None, wattle=False, crest=None, foot='toes', legc=(.85, .6, .2), legw=.03, amp=26, eyec=DARK, eyesz=.025,
             flap=5, perch=False, fly=False, tailup=False, cheek=None, web=False)
    d.update(q)
    bl, bh, legh = d['bl'], d['bh'], d['legh']
    by = legh + bh * .52
    color = d['color']
    wingc = d['wing'] or _mul(color, .8)
    # far leg + near leg
    for off in ((1, 0) if not d['fly'] else ()):
        lc = _mul(d['legc'], .75) if off else d['legc']
        n.push()
        n.tr(bl * (.02 if off else -.02) * P, (legh + bh * .15 - self.mid) * P)
        U = n.rot(0)
        m0 = self.mid
        self.mid = 0
        self.col(n, lc)
        L = d['legh'] + bh * .15
        self.limb(n, 0, 0, 0, -L + .02, d['legw'], d['legw'] * .8)
        if d['web']:
            self.poly(n, [-.02, -L + .01, .13, -L + .01, .02, -L + .05])
        else:
            for dx in (.0, .06, .11):
                self.ln(n, [0, -L + .02, dx + .04, -L], 1)
            self.ln(n, [0, -L + .02, -.04, -L], 1)
        self.mid = m0
        n.pop()
        self.legs.append((U, _Dummy(), True, off, 'foreleg', d['amp']))
    # tail
    tl, tw = d['tail']
    tc = d['tailc'] or wingc
    self.col(n, tc)
    ty = by + bh * (.18 if not d['tailup'] else .3)
    if d['tailup']:
        self.poly(n, [-bl * .42, by, -bl * .45 - tl * .4, ty + tl * .8, -bl * .45 - tl * .1, ty + tl * .95, -bl * .3, by + bh * .3])
    else:
        self.poly(n, [-bl * .4, by + bh * .15, -bl * .45 - tl, by - tl * .15, -bl * .45 - tl * .9, by - tl * .42 - tw * .2, -bl * .3, by - bh * .1])
    # body
    self.col(n, color)
    self.poly_e(n, 0, by, bl / 2.0, bh / 2.0, d['tilt'] * .6)
    if d['belly']:
        self.col(n, d['belly'])
        self.poly_e(n, bl * .08, by - bh * .17, bl * .36, bh * .24, d['tilt'] * .6)
    self.col(n, _mix(color, (1, 1, 1), .25), .3)
    self.poly_e(n, 0, by + bh * .18, bl * .32, bh * .16, d['tilt'] * .6)
    # neck + head
    nx, ny = d['neck']
    sx, sy = bl * .34, by + bh * .18
    hx, hy = sx + nx, sy + ny
    self.col(n, d['cheek'] or color)
    self.limb(n, sx, sy, hx, hy, bh * .55, d['head'] * .9)
    self.col(n, color)
    self.ov(n, hx, hy, d['head'] * 1.15, d['head'] * 1.05)
    bl_, bw = d['beak']
    self.col(n, d['beakc'])
    if d.get('hook'):
        self.poly(n, [hx + d['head'] * .35, hy + bw * .9, hx + d['head'] * .35 + bl_, hy + bw * .1, hx + d['head'] * .35 + bl_ * .75, hy - bw * 1.3, hx + d['head'] * .35 + bl_ * .15, hy - bw * .2])
    else:
        self.tri(n, hx + d['head'] * .4, hy + bw * .7, hx + d['head'] * .4, hy - bw * .7, hx + d['head'] * .4 + bl_, hy - bw * .1)
    if d['comb']:
        self.col(n, (.85, .1, .12))
        for k in range(3):
            self.ov(n, hx - d['head'] * .25 + k * d['head'] * .3, hy + d['head'] * .55 + (.03 if k == 1 else 0), d['head'] * .3, d['head'] * .42)
        if d['wattle']:
            self.ov(n, hx + d['head'] * .35, hy - d['head'] * .55, d['head'] * .3, d['head'] * .5)
    if d['crest']:
        self.col(n, d['crest'])
        self.poly(n, [hx - d['head'] * .3, hy + d['head'] * .4, hx - d['head'] * 1.0, hy + d['head'] * 1.1, hx - d['head'] * .55, hy + d['head'] * .3])
    self.col(n, (.98, .97, .92))
    self.ov(n, hx + d['head'] * .22, hy + d['head'] * .12, d['eyesz'] * 2.4, d['eyesz'] * 2.4)
    self.col(n, d['eyec'])
    self.ov(n, hx + d['head'] * .26, hy + d['head'] * .12, d['eyesz'] * 1.6, d['eyesz'] * 1.6)
    # wing (a node that flaps)
    wx, wy = bl * .1, by + bh * .12
    R, m0 = self.local(n, wx, wy)
    self.col(n, wingc)
    if d['fly']:
        self.poly(n, [0, 0, -.5, 1.0, -1.2, 1.5, -1.9, 1.3, -1.5, .5, -.9, .1])
        self.col(n, _mul(wingc, .75), .8)
        for k in range(5):
            self.ln(n, [-.5 - k * .25, .5 + k * .1, -.7 - k * .3, 1.4], 1)
    else:
        self.poly_e(n, -bl * .2, -bh * .08, bl * .3, bh * .26, 12)
        self.col(n, _mul(wingc, .75), .7)
        for k in range(3):
            self.ln(n, [-bl * .4 + k * .05, -bh * .18 - k * .05, -bl * .1, -bh * .1 - k * .03], 1)
    self.endlocal(n, m0)
    self.flaps.append((R, d['flap'] if not d['fly'] else 38, 3.4 if not d['fly'] else 9.0, 0.0))
    return d


def _bird_perch(self, n, y):
    self.col(n, (.4, .28, .18))
    self.limb(n, -.6, y - .03, .6, y - .03, .07, .06)
    self.col(n, (.35, .6, .3))
    self.ov(n, .5, y + .05, .16, .08)


Creature.bird = _bird
Creature.perch = _bird_perch


def _penguin(self, n):
    P = self.P
    R, m0 = self.local(n, 0, 0)
    self.col(n, (.12, .12, .16))
    self.poly(n, [-.35, .3, -.38, .7, -.28, 1.1, -.1, 1.25, .1, 1.25, .28, 1.1, .38, .7, .35, .3, .2, .12, -.2, .12])
    self.mid = m0 - 0
    self.mid = 0
    # (drawn in a local frame whose origin is the ground; see below)
    self.endlocal(n, m0)
    self.sways.append((R, 6.0, 3.3, 0))


# the penguin is drawn directly (below) with a swaying body node pivoting at the feet
def penguin(b, n):
    P = b.P
    for off, x in ((1, .08), (0, -.1)):
        n.push()
        n.tr(x * P, (.1 - b.mid) * P)
        U = n.rot(0)
        m0 = b.mid
        b.mid = 0
        b.col(n, (.95, .6, .15) if not off else (.8, .5, .12))
        b.poly(n, [-.05, 0, .16, 0, .24, -.1, .02, -.1, -.14, -.1])
        b.ov(n, .05, -.07, .3, .08)
        b.mid = m0
        n.pop()
        b.legs.append((U, _Dummy(), True, off, 'foreleg', 18))
    R, m0 = b.local(n, 0, .1)
    b.col(n, (.1, .1, .14))
    b.poly(n, [-.34, 0, -.4, .55, -.3, 1.0, -.12, 1.2, .12, 1.2, .3, 1.0, .4, .55, .34, 0])
    b.col(n, (.97, .97, .96))
    b.poly(n, [-.12, .02, -.28, .5, -.18, .95, .04, 1.12, .22, .95, .26, .5, .14, .02])
    b.col(n, (.98, .82, .2))
    b.poly(n, [-.2, 1.02, .04, 1.1, .2, 1.0, .12, .88, -.1, .9])
    b.col(n, (.1, .1, .14))
    b.ov(n, .05, 1.18, .34, .34)
    b.col(n, (.95, .6, .15))
    b.tri(n, .18, 1.2, .18, 1.12, .42, 1.14)
    b.col(n, (.98, .97, .92))
    b.ov(n, .12, 1.22, .08, .08)
    b.col(n, DARK)
    b.ov(n, .14, 1.22, .05, .05)
    b.col(n, (.1, .1, .14))
    b.poly(n, [-.4, .5, -.4, .6, -.6, .4, -.5, .25])
    R2, m1 = b.local(n, .0, .8)
    b.col(n, (.08, .08, .12))
    b.poly(n, [0, 0, .1, -.1, .18, -.45, .02, -.5, -.08, -.2])
    b.endlocal(n, m1)
    b.flaps.append((R2, 14, 3.3, 0))
    b.endlocal(n, m0)
    b.sways.append((R, 5.0, 3.3, 0))


def goldfish_bowl(b, n):
    P = b.P
    b.col(n, (.7, .85, .95), .35)
    b.ov(n, 0, .75, 1.05, 1.0)
    b.col(n, (.45, .72, .9), .5)
    b.poly(n, ell_poly(0, .62, .48, .38))
    b.col(n, (.8, .7, .5))
    b.ov(n, 0, .12, .8, .15)
    for x in (-.2, .0, .22, .12):
        b.col(n, (.55, .5, .4))
        b.ov(n, x, .13, .1, .07)
    b.col(n, (.25, .6, .35))
    for x, h in ((-.3, .5), (.3, .6)):
        b.poly(n, [x - .03, .2, x + .03, .2, x + .1, .2 + h * .6, x, .2 + h, x - .1, .2 + h * .6])
    b.col(n, (.9, .9, .95), .5)
    b.ov(n, 0, 1.27, .6, .1)
    b.col(n, (1, 1, 1), .3)
    b.poly(n, [-.4, .7, -.35, 1.05, -.2, 1.2, -.3, .95])
    # the fish
    n.push()
    T = n.tr(0, (.65 - b.mid) * P)
    m0 = b.mid
    b.mid = 0
    b.col(n, (.98, .5, .12))
    b.poly(n, ell_poly(0, 0, .13, .08))
    b.col(n, (.98, .62, .2))
    b.poly(n, [-.1, 0, -.26, .1, -.22, 0, -.26, -.1])
    b.poly(n, [-.02, .06, .04, .16, .08, .05])
    b.col(n, (.98, .97, .92))
    b.ov(n, .08, .02, .035, .035)
    b.col(n, DARK)
    b.ov(n, .09, .02, .02, .02)
    b.mid = m0
    n.pop()
    b.fish.append((T, 0.0, (.65 - b.mid) * P, .22, 1.4, 0))
    for i, (x, y) in enumerate(((.15, .85), (.2, 1.0), (-.1, .95))):
        n.push()
        T2 = n.tr(x * P, (y - b.mid) * P)
        n.col((.95, .98, 1), .6)
        n.ell(0, 0, .06 * P, .06 * P)
        n.pop()
        b.fish.append((T2, x * P / P, (y - b.mid) * P, .03, 2.0, i))


def kangaroo(b, n):
    P = b.P
    br = (.72, .5, .32)
    # tail
    b.col(n, br)
    b.poly(n, [-.3, .5, -1.5, .06, -1.55, .0, -.4, .25])
    b.poly(n, [-.2, .75, -.4, .3, -1.5, .1, -1.5, .02, -.5, .1])
    # far hind leg
    for off, c in ((1, _mul(br, .78)), (0, br)):
        n.push()
        n.tr(-.1 * P, (.78 - b.mid) * P)
        U = n.rot(0)
        m0 = b.mid
        b.mid = 0
        b.col(n, c)
        b.poly(n, ell_poly(0, -.15, .24, .4, 12))
        n.push()
        n.tr(.05 * P, -.45 * P)
        L = n.rot(0)
        b.col(n, c)
        b.limb(n, 0, 0, -.25, -.4, .14, .1)
        b.limb(n, -.25, -.4, .2, -.52, .1, .08)
        b.col(n, (.25, .2, .17))
        b.ov(n, .28, -.55, .22, .1)
        n.pop()
        b.mid = m0
        n.pop()
        b.legs.append((U, L, False, off, 'hindleg', 30))
    b.col(n, br)
    b.poly(n, ell_poly(.0, 1.2, .38, .66, -18))
    b.col(n, (.92, .82, .66))
    b.poly(n, ell_poly(.1, 1.1, .22, .44, -18))
    b.col(n, br)
    b.limb(n, .18, 1.65, .32, 2.0, .26, .2)
    R, m0 = b.local(n, .38, 2.05)
    b.col(n, br)
    b.poly(n, ell_poly(.14, 0, .24, .15, -14))
    b.limb(n, .2, -.02, .5, -.1, .17, .11)
    b.col(n, DARK)
    b.ov(n, .56, -.1, .07, .06)
    b.ov(n, .17, .04, .04, .04)
    b.col(n, br)
    b.limb(n, .0, .08, -.08, .5, .1, .06)
    b.limb(n, .08, .1, .0, .52, .1, .06)
    b.col(n, (.95, .75, .72), .7)
    b.limb(n, .08, .1, .0, .45, .04, .03)
    b.endlocal(n, m0)
    b.heads.append((R, 2.0))
    b.col(n, br)
    b.limb(n, .38, 1.45, .62, 1.18, .12, .09)
    b.limb(n, .62, 1.18, .72, 1.1, .08, .06)


def croc_hook(b, n, ctx):
    b.col(n, (.2, .35, .22))
    for k in range(9):
        x = -ctx['bl'] * .42 + k * ctx['bl'] * .1
        b.tri(n, x - .08, ctx['by'] + ctx['bh'] * .46, x + .08, ctx['by'] + ctx['bh'] * .46, x, ctx['by'] + ctx['bh'] * .46 + .1)


# ---- hooks (body patterns and head extras)
def H_patches(color, patches):
    def f(b, n, ctx):
        b.col(n, color)
        for (x, y, rx, ry, rot) in patches:
            b.poly(n, ell_poly(x * ctx['bl'], ctx['by'] + y * ctx['bh'], rx * ctx['bl'], ry * ctx['bh'], rot))
    return f


def H_stripes(color, k=12, slant=.12, wide=.035, legs=False):
    def f(b, n, ctx):
        b.col(n, color)
        bl, bh, by = ctx['bl'], ctx['bh'], ctx['by']
        for i in range(k):
            x = -bl * .42 + i * bl * .84 / (k - 1)
            e = math.sqrt(max(0.02, 1 - (x / (bl * .5)) ** 2))
            top, bot = by + bh * .46 * e, by - bh * .46 * e
            b.poly(n, [x - wide, top, x + wide, top, x + wide + slant, bot, x - wide + slant, bot])
    return f


def H_spots(color, k=22, seed=1, rmin=.05, rmax=.11, rect=False):
    def f(b, n, ctx):
        rr = random.Random(seed)
        b.col(n, color)
        bl, bh, by = ctx['bl'], ctx['bh'], ctx['by']
        for _ in range(k):
            a = rr.uniform(0, 2 * math.pi)
            r = math.sqrt(rr.uniform(0, 1)) * .8
            x, y = math.cos(a) * r * bl * .46, by + math.sin(a) * r * bh * .44
            s = rr.uniform(rmin, rmax)
            b.poly(n, ell_poly(x, y, s * 1.2, s, rr.uniform(0, 90)))
    return f


def H_wool(color=(.96, .95, .92)):
    def f(b, n, ctx):
        bl, bh, by = ctx['bl'], ctx['bh'], ctx['by']
        rr = random.Random(4)
        for layer, sh in ((0, .85), (1, 1.0)):
            b.col(n, _mul(color, sh))
            for i in range(20):
                a = i * 2 * math.pi / 20
                x, y = math.cos(a) * bl * .46, by + math.sin(a) * bh * .5
                b.ov(n, x, y, bh * .52, bh * .5)
            for i in range(6):
                b.ov(n, -bl * .35 + i * bl * .14, by + rr.uniform(-.1, .1) * bh, bh * .6, bh * .6)
        b.col(n, _mix(color, (1, 1, 1), .5), .5)
        for i in range(8):
            b.ov(n, -bl * .35 + i * bl * .1, by + bh * .34, bh * .26, bh * .22)
        # wool on the neck
        for dx, dy in ((.0, .0), (.1, .1), (.18, .18)):
            b.ov(n, bl * .46 + dx, by + bh * .2 + dy, bh * .5, bh * .5)
    return f


def H_udder(b, n, ctx):
    b.col(n, PINK)
    b.ov(n, -ctx['bl'] * .28, ctx['by'] - ctx['bh'] * .5, ctx['bl'] * .2, ctx['bh'] * .22)
    for dx in (-.04, .06):
        b.col(n, (.9, .6, .6))
        b.ov(n, -ctx['bl'] * .28 + dx, ctx['by'] - ctx['bh'] * .62, .04, .1)


def H_hump(size=1.0, color=None, x=.18):
    def f(b, n, ctx):
        c = color
        b.col(n, c or (.35, .24, .17))
        b.poly(n, ell_poly(ctx['bl'] * x, ctx['by'] + ctx['bh'] * .46, ctx['bl'] * .26 * size, ctx['bh'] * .32 * size))
    return f


def H_camel_humps(b, n, ctx):
    for x in (.12, -.2):
        b.col(n, (.74, .58, .34))
        b.poly(n, ell_poly(ctx['bl'] * x, ctx['by'] + ctx['bh'] * .55, ctx['bl'] * .22, ctx['bh'] * .42))
        b.col(n, (.85, .7, .45), .5)
        b.poly(n, ell_poly(ctx['bl'] * x - .05, ctx['by'] + ctx['bh'] * .7, ctx['bl'] * .12, ctx['bh'] * .2))


def H_spines(color=(.28, .22, .18), light=(.7, .6, .45)):
    def f(b, n, ctx):
        bl, bh, by = ctx['bl'], ctx['bh'], ctx['by']
        for lay, c in ((0, color), (1, light)):
            b.col(n, c)
            for i in range(14):
                a = math.radians(170 - i * 11.5)
                x, y = math.cos(a) * bl * .5, by + math.sin(a) * bh * .5
                b.tri(n, x - .03, y - .02, x + .03, y + .0, x + math.cos(a) * .09 - .04 + lay * .0, y + math.sin(a) * .09 + .03)
    return f


def H_saddle(color):
    def f(b, n, ctx):
        bl, bh, by = ctx['bl'], ctx['bh'], ctx['by']
        b.col(n, color)
        b.poly(n, [-bl * .4, by + bh * .44, bl * .25, by + bh * .46, bl * .15, by + bh * .1, -bl * .15, by - bh * .05, -bl * .42, by + bh * .05])
    return f


def H_mane_neck(color):
    def f(b, n, ctx):
        pts = ctx['neckpts']
        b.col(n, color)
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            b.poly(n, [x0 - .14, y0 + .18, x1 - .12, y1 + .1, x1 - .0, y1 + .12, x0 + .02, y0 + .2])
    return f


def X_horns(kind='cow', color=(.92, .9, .82)):
    def f(b, n, ctx):
        b.col(n, color)
        if kind == 'cow':
            b.poly(n, [.08, .13, .16, .13, .2, .34, .14, .36])
        elif kind == 'bull':
            b.poly(n, [.06, .17, .17, .17, .32, .38, .22, .46, .12, .3])
        elif kind == 'goat':
            b.ln(n, [.08, .1, -.02, .3, -.12, .42, -.24, .45], 4)
        elif kind == 'ossicone':
            b.col(n, (.8, .62, .3))
            b.limb(n, .1, .1, .06, .32, .05, .04)
            b.limb(n, .02, .1, -.04, .3, .05, .04)
            b.col(n, (.3, .22, .15))
            b.ov(n, .06, .34, .08, .08)
            b.ov(n, -.04, .32, .08, .08)
    return f


def X_antlers(b, n, ctx):
    b.col(n, (.82, .74, .56))
    for dx in (0.0, .05):
        b.ln(n, [.1 + dx, .1, .06 + dx, .35, -.02 + dx, .6, .02 + dx, .88], 4)
        b.ln(n, [.06 + dx, .35, .2 + dx, .52, .24 + dx, .7], 3)
        b.ln(n, [.0 + dx, .6, -.14 + dx, .72, -.16 + dx, .92], 3)
        b.ln(n, [.02 + dx, .88, .12 + dx, 1.0], 2)


def X_lionmane(b, n, ctx):
    b.col(n, (.45, .3, .15))
    b.poly(n, ell_poly(-.08, -.02, .42, .52))
    b.col(n, (.55, .38, .18))
    b.poly(n, ell_poly(-.05, 0, .32, .4))
    b.col(n, (.35, .22, .1), .6)
    for k in range(10):
        a = k * 36
        b.ln(n, [-.08 + math.cos(math.radians(a)) * .3, -.02 + math.sin(math.radians(a)) * .36, -.08 + math.cos(math.radians(a)) * .46,
                 -.02 + math.sin(math.radians(a)) * .56], 2)


def X_trunk(b, n, ctx):
    g = (.5, .5, .54)
    pts = [(.8, .0, .5), (1.05, -.35, .42), (1.15, -.8, .34), (1.05, -1.25, .26), (.85, -1.5, .2), (.62, -1.55, .16)]
    b.col(n, g)
    for i in range(len(pts) - 1):
        b.limb(n, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], pts[i][2], pts[i + 1][2])
    b.col(n, _mul(g, .7), .6)
    for i in range(1, len(pts) - 1):
        b.ln(n, [pts[i][0] - pts[i][2] * .4, pts[i][1], pts[i][0] + pts[i][2] * .4, pts[i][1]], 1)
    b.col(n, (.93, .9, .8))
    b.poly(n, [.85, -.25, 1.05, -.5, 1.4, -.9, 1.2, -1.0, .95, -.7, .8, -.4])
    R, m0 = b.local(n, .1, .2)
    b.col(n, (.52, .5, .53))
    b.poly(n, ell_poly(-.15, -.3, .46, .68, 12))
    b.col(n, (.85, .62, .62), .6)
    b.poly(n, ell_poly(-.12, -.32, .3, .5, 12))
    b.endlocal(n, m0)
    b.flaps.append((R, 9, 2.1, 0))


def X_tusks(b, n, ctx):
    b.col(n, (.95, .93, .86))
    b.limb(n, .3, -.12, .42, -.3, .06, .05)
    b.poly(n, [.4, -.28, .48, -.2, .42, -.05, .36, -.1])


def X_mask(b, n, ctx):
    b.col(n, (.12, .1, .1))
    b.poly(n, ell_poly(.14, .04, .12, .08, -10))
    b.col(n, (.95, .95, .92))
    b.ov(n, .28, .0, .06, .06)


def X_badger(b, n, ctx):
    b.col(n, (.95, .95, .93))
    b.poly(n, [0, .12, .32, .02, .32, -.04, 0, .0])
    b.col(n, (.12, .1, .1))
    b.poly(n, [0, .08, .3, .0, .3, -.03, 0, .02]) if False else None


def X_beard(b, n, ctx):
    b.col(n, (.88, .86, .8))
    b.poly(n, [.26, -.1, .22, -.26, .3, -.1])


def X_croc_teeth(b, n, ctx):
    pass


# ================================================================================================ the animals
def both(*fs):
    def f(b, n, ctx):
        for g in fs:
            g(b, n, ctx)
    return f


def a_quad(b, n, **q):
    b.quad(n, **q)


def a_bird(b, n, **q):
    if q.get('perch'):
        b.perch(n, q.get('legh', .28))
    b.bird(n, **q)


def a_penguin(b, n):
    penguin(b, n)


def a_goldfish(b, n):
    goldfish_bowl(b, n)


def a_kangaroo(b, n):
    kangaroo(b, n)


WHITEC = (.96, .95, .93)
Q = {}
Q['cow'] = dict(bl=1.9, bh=.85, leg=.78, fw=.17, hw=.19, color=WHITEC, legcolor=(.9, .89, .86), neck=[(.3, -.12)], nw=(.62, .42), ang=-72, hl=.5, hw0=.36, hw1=.26,
                snout='box', nose=(.93, .7, .68), ear=('side', .22, (.2, .17, .15), .1), tail=('cow', 1.0, WHITEC), foot='cloven', eye=(.55, .35),
                body=both(H_patches((.14, .12, .12), [(-.15, .15, .2, .2, 20), (.2, .1, .14, .18, -10), (-.38, -.1, .12, .15, 0), (.05, -.2, .1, .1, 30)]), H_udder),
                headx=X_horns('cow'))
Q['bull'] = dict(bl=2.1, bh=1.0, leg=.8, fw=.2, hw=.21, color=(.26, .18, .14), neck=[(.35, -.08)], nw=(.85, .62), ang=-68, hl=.5, hw0=.42, hw1=.3, snout='box',
                 nose=(.6, .4, .38), ear=('side', .22, (.22, .15, .12), .1), tail=('cow', 1.0, (.26, .18, .14)), foot='cloven', body=H_hump(1.1, (.26, .18, .14)), headx=X_horns('bull'))
Q['sheep'] = dict(bl=1.0, bh=.62, leg=.44, fw=.085, hw=.09, color=(.96, .95, .92), legcolor=(.2, .17, .15), neck=[(.12, .15)], nw=(.3, .2), ncolor=(.96, .95, .92), hcolor=(.18, .15, .14),
                  ang=-28, hl=.26, hw0=.19, hw1=.12, snout='round', ear=('side', .16, (.18, .15, .14), .08), tail=('short', .14, (.96, .95, .92)), foot='cloven', body=H_wool())
Q['lamb'] = dict(bl=.55, bh=.34, leg=.3, fw=.06, hw=.06, color=(.97, .96, .93), legcolor=(.2, .17, .15), neck=[(.08, .1)], nw=(.18, .13), ncolor=(.97, .96, .93), hcolor=(.2, .17, .15),
                 ang=-25, hl=.16, hw0=.12, hw1=.08, snout='round', ear=('side', .11, (.2, .17, .15), .08), tail=('short', .1, (.97, .96, .93)), foot='cloven', body=H_wool(), speed=1.6)
Q['goat'] = dict(bl=1.0, bh=.5, leg=.52, fw=.08, hw=.09, color=(.9, .87, .8), legcolor=(.78, .74, .66), neck=[(.2, .22)], nw=(.3, .18), ang=-30, hl=.26, hw0=.16, hw1=.1,
                 snout='taper', ear=('side', .16, (.85, .8, .72), .08), tail=('short', .16, (.9, .87, .8)), foot='cloven', headx=both(X_horns('goat', (.4, .35, .3)), X_beard),
                 body=H_patches((.55, .42, .3), [(-.1, .15, .22, .16, 15), (.25, .05, .12, .12, 0)]))
Q['pig'] = dict(bl=1.3, bh=.72, leg=.24, fw=.12, hw=.13, color=PINK, legcolor=(.9, .66, .64), neck=[(.15, -.02)], nw=(.55, .5), ang=-18, hl=.34, hw0=.36, hw1=.26, snout='flat',
                nose=(.85, .5, .5), ear=('floppy', .22, (.9, .62, .6), .12), tail=('pig', .2, PINK), foot='cloven', eye=(.5, .3))
Q['horse'] = dict(bl=2.0, bh=.85, leg=.95, fw=.16, hw=.17, color=(.5, .3, .18), legcolor=(.4, .24, .15), neck=[(.4, .55)], nw=(.6, .3), ang=-42, hl=.55, hw0=.28, hw1=.17, snout='taper',
                  ear=('point', .17, (.45, .27, .16), .02), tail=('horse', 1.0, (.16, .1, .08)), foot='hoof', neckx=H_mane_neck((.16, .1, .08)), eye=(.6, .35), speed=1.5)
Q['donkey'] = dict(bl=1.5, bh=.7, leg=.75, fw=.12, hw=.13, color=(.6, .58, .56), legcolor=(.52, .5, .48), belly=(.88, .85, .8), neck=[(.28, .38)], nw=(.46, .26), ang=-35, hl=.42, hw0=.24, hw1=.16,
                   ear=('long', .36, (.55, .53, .5), .0), tail=('cow', .8, (.45, .43, .42)), foot='hoof', neckx=H_mane_neck((.4, .38, .36)), nose=(.95, .9, .85), speed=1.3)
B = {}
B['hen'] = dict(bl=.5, bh=.38, legh=.26, tilt=8, color=(.72, .4, .2), belly=(.8, .5, .3), wing=(.6, .32, .16), head=.11, neck=(.1, .18), beak=(.07, .035), comb=True, wattle=True, tail=(.2, .12), tailup=True, amp=30)
B['rooster'] = dict(bl=.6, bh=.42, legh=.34, tilt=15, color=(.7, .28, .12), belly=(.4, .2, .1), wing=(.8, .5, .15), head=.12, neck=(.13, .24), beak=(.08, .04), comb=True, wattle=True,
                    tail=(.5, .2), tailc=(.1, .35, .3), tailup=True, amp=30)
B['duck'] = dict(bl=.55, bh=.34, legh=.14, tilt=8, color=WHITEC, wing=(.88, .87, .84), head=.11, neck=(.1, .14), beak=(.1, .04), beakc=(.95, .6, .15), tail=(.16, .1), web=True, legc=(.95, .6, .15), amp=26)
B['goose'] = dict(bl=.75, bh=.45, legh=.22, tilt=10, color=WHITEC, wing=(.9, .89, .86), head=.1, neck=(.2, .42), beak=(.12, .045), beakc=(.95, .6, .15), tail=(.2, .12), web=True, legc=(.95, .6, .15), amp=26)
Q['labrador'] = dict(bl=.78, bh=.32, leg=.3, fw=.075, hw=.085, color=(.88, .74, .45), legcolor=(.82, .68, .4), neck=[(.12, .18)], nw=(.22, .15), ang=-14, hl=.25, hw0=.17, hw1=.11, snout='round', nose=(.15, .1, .1),
                     ear=('floppy', .14, (.78, .62, .35), .08), tail=('dog', .38, (.85, .7, .42)), foot='paw', speed=1.5, amp=28)
Q['shepherd'] = dict(bl=.88, bh=.34, leg=.34, fw=.075, hw=.085, color=(.78, .56, .3), legcolor=(.7, .5, .27), neck=[(.14, .2)], nw=(.24, .16), ang=-14, hl=.28, hw0=.18, hw1=.1, snout='taper',
                     nose=(.1, .08, .08), ear=('point', .13, (.2, .14, .1), .1), tail=('dog', .4, (.25, .17, .1)), foot='paw', body=H_saddle((.2, .14, .1)), hcolor=(.7, .5, .28), speed=1.5, amp=28)
Q['puppy'] = dict(bl=.4, bh=.2, leg=.14, fw=.06, hw=.065, color=(.9, .78, .55), legcolor=(.85, .72, .5), neck=[(.07, .1)], nw=(.17, .12), ang=-10, hl=.14, hw0=.14, hw1=.1, snout='round', nose=(.15, .1, .1),
                  ear=('floppy', .1, (.7, .5, .3), .1), tail=('dog', .18, (.88, .75, .5)), foot='paw', speed=1.2, amp=30)
Q['terrier'] = dict(bl=.5, bh=.24, leg=.22, fw=.055, hw=.06, color=(.96, .95, .93), legcolor=(.92, .9, .87), neck=[(.09, .13)], nw=(.17, .12), ang=-12, hl=.17, hw0=.12, hw1=.08, snout='taper', nose=(.1, .08, .08),
                    ear=('floppy', .1, (.55, .38, .22), .1), tail=('dog', .2, (.96, .95, .93)), foot='paw', body=H_patches((.55, .38, .22), [(-.2, .15, .18, .2, 0)]), speed=1.4, amp=30)
Q['cat'] = dict(bl=.5, bh=.2, leg=.17, fw=.045, hw=.05, color=(.72, .5, .28), legcolor=(.66, .45, .25), belly=(.95, .9, .8), neck=[(.07, .1)], nw=(.14, .1), ang=-8, hl=.13, hw0=.12, hw1=.09, snout='round',
                nose=(.9, .55, .55), ear=('point', .08, (.68, .46, .26), .03), tail=('cat', .5, (.68, .46, .26)), foot='paw', body=H_stripes((.3, .2, .1), 9, .05, .02), speed=1.2, amp=26)
Q['kitten'] = dict(bl=.28, bh=.13, leg=.1, fw=.032, hw=.035, color=(.93, .93, .9), legcolor=(.9, .9, .87), neck=[(.05, .07)], nw=(.1, .08), ang=-5, hl=.09, hw0=.09, hw1=.07, snout='round', nose=(.9, .55, .55),
                   ear=('point', .06, (.9, .9, .86), .03), tail=('cat', .25, (.92, .92, .88)), foot='paw', body=H_patches((.55, .42, .3), [(-.15, .15, .2, .25, 10)]), speed=1.3, amp=28)
Q['rabbit'] = dict(bl=.4, bh=.24, leg=.12, fw=.05, hw=.11, color=(.7, .62, .52), legcolor=(.62, .55, .46), belly=(.93, .9, .85), neck=[(.05, .07)], nw=(.17, .12), ang=-12, hl=.12, hw0=.12, hw1=.08,
                   snout='round', nose=(.9, .6, .6), ear=('long', .24, (.64, .56, .47), .02), tail=('short', .07, (.97, .96, .94)), foot='paw', speed=1.5)
Q['guinea'] = dict(bl=.3, bh=.2, leg=.07, fw=.04, hw=.045, color=(.86, .62, .36), legcolor=(.82, .58, .33), neck=[(.04, .02)], nw=(.17, .14), ang=-8, hl=.09, hw0=.14, hw1=.11, snout='round',
                   nose=(.9, .6, .6), ear=('round', .04, (.7, .5, .3), .05), foot='paw', body=H_patches((.97, .95, .92), [(.2, .1, .25, .35, 0)]), speed=1.0)
Q['mouse'] = dict(bl=.1, bh=.055, leg=.03, fw=.018, hw=.02, color=(.62, .6, .6), legcolor=(.58, .56, .56), neck=[(.02, .02)], nw=(.05, .04), ang=-6, hl=.045, hw0=.04, hw1=.02, snout='taper', nose=(.9, .6, .6),
                  ear=('round', .028, (.9, .68, .68), .05), tail=('thin', .12, (.85, .7, .7)), foot='paw', speed=3.5, amp=34)
B['pigeon'] = dict(bl=.34, bh=.22, legh=.1, tilt=12, color=(.6, .62, .68), belly=(.7, .7, .75), wing=(.48, .5, .56), head=.06, neck=(.05, .08), beak=(.04, .016), beakc=(.7, .6, .5), tail=(.12, .08),
                   cheek=(.35, .6, .5), legc=(.85, .35, .4), legw=.018, amp=34, eyec=(.9, .4, .1))
B['sparrow'] = dict(bl=.17, bh=.11, legh=.05, tilt=14, color=(.62, .45, .3), belly=(.82, .75, .65), wing=(.5, .34, .2), head=.04, neck=(.03, .05), beak=(.025, .012), beakc=(.55, .5, .4), tail=(.07, .05),
                    legc=(.75, .6, .5), legw=.01, amp=34)
B['parrot'] = dict(bl=.3, bh=.25, legh=.2, tilt=95, color=(.2, .65, .3), belly=(.6, .85, .35), wing=(.2, .4, .75), head=.07, neck=(.03, .12), beak=(.06, .04), beakc=(.9, .85, .8), tail=(.4, .06),
                   tailc=(.85, .15, .15), crest=(.9, .2, .2), perch=True, hook=True, legc=(.55, .5, .45), legw=.02, flap=3)
Q['stag'] = dict(bl=1.6, bh=.6, leg=.82, fw=.1, hw=.11, color=(.55, .38, .24), legcolor=(.45, .31, .2), belly=(.88, .82, .7), neck=[(.28, .45)], nw=(.4, .24), ang=-38, hl=.42, hw0=.2, hw1=.12,
                 ear=('point', .15, (.5, .34, .22), .0), tail=('stag', 1, (.5, .34, .22)), foot='cloven', headx=X_antlers, nose=(.12, .09, .09), speed=1.5)
Q['doe'] = dict(bl=1.3, bh=.5, leg=.7, fw=.08, hw=.09, color=(.6, .42, .27), legcolor=(.5, .35, .22), belly=(.9, .85, .75), neck=[(.22, .38)], nw=(.32, .2), ang=-38, hl=.36, hw0=.16, hw1=.1,
                ear=('point', .14, (.55, .38, .24), .0), tail=('stag', 1, (.55, .38, .24)), foot='cloven', body=H_spots((.95, .92, .85), 10, 3, .02, .035), speed=1.4)
Q['wolf'] = dict(bl=1.0, bh=.4, leg=.5, fw=.09, hw=.1, color=(.55, .55, .57), legcolor=(.48, .48, .5), belly=(.85, .85, .83), neck=[(.18, .14)], nw=(.3, .2), ang=-16, hl=.32, hw0=.2, hw1=.1, snout='taper',
                 nose=(.08, .08, .08), ear=('point', .12, (.45, .45, .47), .1), tail=('fox', .5, (.5, .5, .52)), foot='paw', speed=2.2, amp=30)
Q['fox'] = dict(bl=.7, bh=.28, leg=.3, fw=.06, hw=.065, color=(.85, .4, .12), legcolor=(.2, .12, .1), belly=(.97, .95, .92), neck=[(.1, .12)], nw=(.2, .14), ang=-14, hl=.22, hw0=.14, hw1=.07, snout='taper',
                nose=(.08, .08, .08), ear=('point', .1, (.2, .12, .1), .1), tail=('fox', .45, (.85, .4, .12)), foot='paw', speed=2.0, amp=30)
Q['bear'] = dict(bl=1.6, bh=.85, leg=.45, fw=.2, hw=.22, color=(.35, .24, .16), legcolor=(.3, .2, .13), neck=[(.2, .02)], nw=(.75, .55), ang=-12, hl=.4, hw0=.4, hw1=.22, snout='taper', nose=(.08, .07, .07),
                 ear=('round', .1, (.3, .2, .13), .1), tail=('polar', .1, (.35, .24, .16)), foot='claw', body=H_hump(.9, (.35, .24, .16), .25), speed=1.2, amp=20, hcolor=(.4, .28, .19))
Q['boar'] = dict(bl=1.2, bh=.62, leg=.36, fw=.1, hw=.11, color=(.3, .24, .2), legcolor=(.24, .19, .16), neck=[(.2, .02)], nw=(.5, .4), ang=-22, hl=.42, hw0=.3, hw1=.16, snout='taper', nose=(.1, .08, .08),
                 ear=('point', .1, (.25, .2, .17), .08), tail=('short', .16, (.25, .2, .17)), foot='cloven', headx=X_tusks, body=H_stripes((.2, .16, .13), 10, .03, .012), speed=1.8)
Q['hare'] = dict(bl=.6, bh=.3, leg=.2, fw=.06, hw=.14, color=(.66, .56, .4), legcolor=(.6, .5, .36), belly=(.93, .9, .85), neck=[(.07, .09)], nw=(.2, .14), ang=-14, hl=.16, hw0=.14, hw1=.09,
                 snout='round', nose=(.9, .6, .6), ear=('long', .32, (.6, .5, .36), .02), tail=('short', .08, (.97, .96, .94)), foot='paw', speed=1.5)
Q['squirrel'] = dict(bl=.24, bh=.12, leg=.07, fw=.03, hw=.05, color=(.65, .35, .18), legcolor=(.58, .3, .15), belly=(.93, .88, .8), neck=[(.04, .05)], nw=(.1, .08), ang=-12, hl=.07, hw0=.08, hw1=.05,
                     snout='round', nose=(.1, .08, .08), ear=('point', .04, (.6, .32, .16), .05), tail=('bushy', .28, (.7, .4, .2)), foot='paw', speed=1.5)
Q['badger'] = dict(bl=.8, bh=.36, leg=.17, fw=.08, hw=.085, color=(.5, .5, .52), legcolor=(.2, .18, .18), neck=[(.1, .0)], nw=(.34, .26), ang=-10, hl=.28, hw0=.2, hw1=.08, snout='taper', nose=(.08, .08, .08),
                   ear=('round', .05, (.2, .18, .18), .08), tail=('short', .14, (.5, .5, .52)), foot='claw', headx=X_badger, hcolor=(.45, .45, .48), speed=1.0, body=H_saddle((.4, .4, .42)))
Q['hedgehog'] = dict(bl=.26, bh=.16, leg=.05, fw=.03, hw=.03, color=(.55, .45, .35), legcolor=(.8, .7, .6), neck=[(.04, .0)], nw=(.1, .08), ang=-8, hl=.1, hw0=.08, hw1=.035, snout='taper', nose=(.1, .08, .08),
                     ear=('round', .025, (.7, .6, .5), .05), foot='paw', body=H_spines(), hcolor=(.85, .75, .65), speed=1.0)
Q['raccoon'] = dict(bl=.7, bh=.3, leg=.2, fw=.07, hw=.08, color=(.55, .54, .52), legcolor=(.3, .28, .28), belly=(.7, .68, .64), neck=[(.1, .05)], nw=(.25, .2), ang=-12, hl=.2, hw0=.16, hw1=.07, snout='taper',
                    nose=(.08, .08, .08), ear=('round', .06, (.4, .38, .36), .08), tail=('ring', .4, (.55, .54, .52)), foot='paw', headx=X_mask, speed=1.0, hcolor=(.8, .78, .75))
B['owl'] = dict(bl=.42, bh=.36, legh=.2, tilt=100, color=(.55, .42, .3), belly=(.85, .78, .65), wing=(.45, .34, .24), head=.14, neck=(.02, .13), beak=(.05, .035), beakc=(.9, .75, .3), tail=(.12, .08),
                crest=(.45, .34, .25), perch=True, hook=True, eyec=(.9, .7, .1), eyesz=.05, legc=(.7, .6, .45), flap=2)
B['eagle'] = dict(bl=.8, bh=.35, legh=1.5, tilt=-5, color=(.35, .25, .18), belly=(.9, .88, .85), wing=(.3, .21, .15), head=.1, neck=(.14, .08), beak=(.1, .06), beakc=(.95, .8, .2), tail=(.35, .2), fly=True, hook=True,
                  cheek=(.97, .96, .94), eyec=(.9, .6, .1))
Q['elephant'] = dict(bl=3.0, bh=1.7, leg=1.3, fw=.55, hw=.55, color=(.56, .56, .6), legcolor=(.52, .52, .56), neck=[(.45, -.05)], nw=(1.5, 1.15), ang=-18, hl=.8, hw0=.95, hw1=.5, snout='round',
                     nose=(.45, .45, .48), ear=None, tail=('elephant', .9, (.5, .5, .54)), foot='foot', headx=both(X_trunk, X_tusks), speed=1.0, amp=14, eye=(.45, .3))
Q['giraffe'] = dict(bl=1.8, bh=.8, leg=1.85, fw=.14, hw=.15, color=(.92, .74, .38), legcolor=(.95, .88, .7), neck=[(.1, .85), (.12, .9)], nw=(.38, .2), ang=-14, hl=.42, hw0=.22, hw1=.14, snout='taper',
                    nose=(.3, .2, .15), ear=('point', .12, (.8, .6, .3), .02), tail=('cow', 1.0, (.92, .74, .38)), foot='cloven', headx=X_horns('ossicone'), body=H_spots((.55, .33, .15), 26, 2, .07, .12),
                    ncolor=(.92, .74, .38), speed=1.4, ratio=.5, amp=18)
Q['lion'] = dict(bl=1.5, bh=.62, leg=.62, fw=.14, hw=.15, color=(.82, .62, .32), legcolor=(.76, .56, .28), belly=(.92, .8, .55), neck=[(.2, .12)], nw=(.6, .5), ang=-14, hl=.4, hw0=.36, hw1=.22, snout='taper',
                 nose=(.35, .2, .15), ear=('round', .1, (.7, .5, .25), .12), tail=('lion', .75, (.8, .6, .3)), foot='paw', headx=X_lionmane, speed=1.5, amp=24)
Q['zebra'] = dict(bl=1.8, bh=.78, leg=.88, fw=.13, hw=.14, color=WHITEC, legcolor=WHITEC, neck=[(.35, .5)], nw=(.52, .28), ang=-40, hl=.5, hw0=.26, hw1=.17, ear=('point', .15, (.15, .13, .13), .02),
                  tail=('horse', .9, (.12, .1, .1)), foot='hoof', body=H_stripes((.12, .1, .1), 14, .16, .04), neckx=H_mane_neck((.12, .1, .1)), band=(.12, .1, .1), hcolor=(.9, .88, .85),
                  nose=(.25, .2, .2), speed=1.6)
Q['camel'] = dict(bl=1.9, bh=.85, leg=1.1, fw=.14, hw=.15, color=(.78, .62, .38), legcolor=(.72, .56, .34), neck=[(.28, .22), (.22, .38), (.22, .12)], nw=(.4, .22), ang=-14, hl=.4, hw0=.22, hw1=.15,
                  snout='taper', nose=(.3, .2, .15), ear=('round', .06, (.7, .55, .33), .02), tail=('short', .35, (.75, .58, .34)), foot='claw', body=H_camel_humps, speed=1.2, amp=20)
Q['tiger'] = dict(bl=1.7, bh=.64, leg=.6, fw=.15, hw=.16, color=(.92, .55, .14), legcolor=(.9, .52, .12), belly=(.97, .92, .82), neck=[(.2, .1)], nw=(.55, .45), ang=-14, hl=.38, hw0=.34, hw1=.2,
                  snout='taper', nose=(.9, .55, .55), ear=('round', .1, (.85, .5, .12), .12), tail=('lion', .85, (.9, .52, .12)), foot='paw', body=H_stripes((.12, .1, .1), 13, .12, .03), speed=1.5, amp=24)
Q['crocodile'] = dict(bl=2.4, bh=.46, leg=.16, fw=.14, hw=.15, color=(.3, .42, .26), legcolor=(.26, .36, .22), belly=(.8, .78, .55), neck=[(.15, -.02)], nw=(.4, .36), ang=0, hl=1.05, hw0=.38, hw1=.2,
                      snout='croc', nose=(.1, .08, .08), ear=None, tail=('croc', 1.9, (.3, .42, .26)), foot='claw', body=croc_hook, speed=.8, amp=14, eye=(.25, .4))
Q['hippo'] = dict(bl=2.3, bh=1.3, leg=.35, fw=.36, hw=.38, color=(.56, .43, .46), legcolor=(.5, .38, .41), belly=(.8, .62, .6), neck=[(.35, -.05)], nw=(1.05, .95), ang=-8, hl=.85, hw0=.85, hw1=.72, snout='box',
                  nose=(.45, .34, .36), ear=('round', .12, (.5, .38, .41), .02), tail=('short', .2, (.5, .38, .41)), foot='claw', speed=.8, amp=12, eye=(.3, .5))
Q['gorilla'] = dict(bl=1.2, bh=.95, leg=.68, fw=.3, hw=.28, color=(.2, .2, .22), legcolor=(.17, .17, .19), neck=[(.2, -.05)], nw=(.75, .6), ang=-20, hl=.4, hw0=.42, hw1=.3, snout='box',
                    nose=(.1, .1, .1), ear=('round', .06, (.17, .17, .19), .02), hcolor=(.2, .2, .22), foot='claw', body=H_saddle((.5, .5, .52)), speed=.9, amp=20, eye=(.5, .5), sx=.1, ratio=.55,
                    chest=1.25)
Q['polar'] = dict(bl=1.9, bh=.9, leg=.5, fw=.22, hw=.24, color=(.96, .95, .9), legcolor=(.94, .93, .88), neck=[(.28, .03)], nw=(.8, .55), ang=-10, hl=.5, hw0=.4, hw1=.2, snout='taper', nose=(.08, .08, .08),
                  ear=('round', .09, (.93, .92, .87), .1), tail=('polar', .1, (.96, .95, .9)), foot='claw', speed=1.1, amp=20)

ASPECS = []
_AZ = {'afm': 'farm', 'apt': 'pets and town', 'awl': 'woodland', 'aex': 'exotic and zoo'}


def A(z, label, W, H, kind, name, speed=None, gait='trot', hop=0.0, **extra):
    k = len([s for s in ASPECS if s['zone'] == z]) + 1
    if kind == 'quad':
        p = dict(Q[name])
        fn = a_quad
    elif kind == 'bird':
        p = dict(B[name])
        fn = a_bird
    else:
        p = {}
        fn = {'penguin': a_penguin, 'goldfish': a_goldfish, 'kangaroo': a_kangaroo}[name]
    sp_ = speed if speed is not None else p.pop('speed', 1.2)
    p.pop('speed', None)
    ASPECS.append(dict(key='%s%02d' % (z, k), zone=z, zname=_AZ[z], label=label, W=W, H=H, fn=fn, p=p, speed=sp_, gait=gait, hop=hop, kind=kind))


A('afm', 'Cow', 3.5, 1.9, 'quad', 'cow', 1.0)
A('afm', 'Bull', 3.8, 2.0, 'quad', 'bull', 1.0)
A('afm', 'Sheep', 2.0, 1.3, 'quad', 'sheep', 1.3)
A('afm', 'Lamb', 1.2, .85, 'quad', 'lamb', 1.6)
A('afm', 'Goat', 2.0, 1.4, 'quad', 'goat', 1.4)
A('afm', 'Pig', 2.3, 1.1, 'quad', 'pig', 1.3)
A('afm', 'Horse', 3.5, 2.5, 'quad', 'horse', 1.5)
A('afm', 'Donkey', 2.8, 1.9, 'quad', 'donkey', 1.3)
A('afm', 'Hen', 1.1, .85, 'bird', 'hen', 1.8, 'waddle')
A('afm', 'Rooster', 1.3, 1.1, 'bird', 'rooster', 1.8, 'waddle')
A('afm', 'Duck', 1.1, .7, 'bird', 'duck', 1.6, 'waddle')
A('afm', 'Goose', 1.5, 1.2, 'bird', 'goose', 1.6, 'waddle')
A('apt', 'Labrador', 1.6, .85, 'quad', 'labrador', 1.5)
A('apt', 'German shepherd', 1.8, 1.0, 'quad', 'shepherd', 1.5)
A('apt', 'Puppy', .9, .5, 'quad', 'puppy', 1.8)
A('apt', 'Terrier', 1.1, .65, 'quad', 'terrier', 1.8)
A('apt', 'Cat', 1.2, .6, 'quad', 'cat', 1.4)
A('apt', 'Kitten', .7, .4, 'quad', 'kitten', 1.8)
A('apt', 'Rabbit', .9, .65, 'quad', 'rabbit', 1.2, 'hop', .12)
A('apt', 'Guinea pig', .5, .3, 'quad', 'guinea', 1.5)
A('apt', 'Mouse', .35, .15, 'quad', 'mouse', 3.0)
A('apt', 'Pigeon', .75, .5, 'bird', 'pigeon', 2.2, 'waddle')
A('apt', 'Sparrow', .4, .28, 'bird', 'sparrow', 2.6, 'waddle')
A('apt', 'Parrot on a perch', 1.4, 1.0, 'bird', 'parrot', 1.0, 'perch')
A('apt', 'Goldfish in a bowl', 1.4, 1.4, 'special', 'goldfish', 1.0, 'swim')
A('awl', 'Stag', 3.0, 2.8, 'quad', 'stag', 1.5)
A('awl', 'Doe', 2.5, 2.0, 'quad', 'doe', 1.4)
A('awl', 'Wolf', 2.2, 1.2, 'quad', 'wolf', 2.2)
A('awl', 'Fox', 1.8, .8, 'quad', 'fox', 2.0)
A('awl', 'Brown bear', 2.6, 1.6, 'quad', 'bear', 1.2)
A('awl', 'Wild boar', 2.2, 1.1, 'quad', 'boar', 1.8)
A('awl', 'Hare', 1.1, .8, 'quad', 'hare', 1.6, 'hop', .3)
A('awl', 'Squirrel', .8, .5, 'quad', 'squirrel', 1.6, 'hop', .12)
A('awl', 'Badger', 1.5, .7, 'quad', 'badger', 1.0)
A('awl', 'Hedgehog', .5, .3, 'quad', 'hedgehog', 1.2)
A('awl', 'Raccoon', 1.6, .8, 'quad', 'raccoon', 1.0)
A('awl', 'Owl on a branch', 1.4, 1.0, 'bird', 'owl', 1.0, 'perch')
A('awl', 'Eagle in flight', 3.4, 3.6, 'bird', 'eagle', 1.0, 'fly')
A('aex', 'Elephant', 5.4, 3.8, 'quad', 'elephant', 1.0)
A('aex', 'Giraffe', 3.4, 6.0, 'quad', 'giraffe', 1.4)
A('aex', 'Lion', 3.0, 1.9, 'quad', 'lion', 1.5)
A('aex', 'Zebra', 3.1, 1.9, 'quad', 'zebra', 1.6)
A('aex', 'Camel', 3.4, 2.9, 'quad', 'camel', 1.2)
A('aex', 'Tiger', 3.2, 1.3, 'quad', 'tiger', 1.5)
A('aex', 'Kangaroo', 3.4, 2.5, 'special', 'kangaroo', 1.2, 'hop', .5)
A('aex', 'Penguin', 1.0, 1.4, 'special', 'penguin', 1.0, 'waddle')
A('aex', 'Crocodile', 4.8, .8, 'quad', 'crocodile', .8)
A('aex', 'Hippopotamus', 3.8, 1.7, 'quad', 'hippo', .8)
A('aex', 'Gorilla', 2.2, 1.8, 'quad', 'gorilla', .9)
A('aex', 'Polar bear', 3.4, 1.6, 'quad', 'polar', 1.1)
assert len(ASPECS) == 50, len(ASPECS)


def build(key, night=False):
    sp = next(s for s in ASPECS if s['key'] == key)
    return Creature(sp['key'], sp, night)


for _s in ASPECS:
    C.FACTORY[_s['key']] = (lambda s=_s: Creature(s['key'], s))
