"""Lost Below the Hill - animated cutscenes for REGIONS 8, 9 and 10 and the EPILOGUE (chapters 36-50).

This module plugs into cinema.py (the engine, the characters and the first seven regions are unchanged): cinema.py imports it
at the very end, and it registers its characters (FACTORY), cast lists (CAST), sets (SETS), speakers (SPEAKERS) and choreography
(CHOREO) in cinema's own tables.  So story.py needs no change: cinema.has(sid, part) is now True for every scene of the story.

    Region 8  Sunken Ruins         open8  cap8 (2 parts)  boss8 (2)  end8
    Region 9  Storm Canopy         open9  cap9 (2)        boss9 (2)  end9
    Region 10 Pig King's Fortress  open10 cap10 (2)       boss10 (2) end10     + the epilogue on the hilltop

New actors: Pelican (+captain), Eagle (+king), DiverPig, AdmiralPig, TempestPig, MarshalPig, PigKing.  Coordinates are the game's
1280x720 screen, y up; the ground of every new set is GL = 262 (above the caption panel), like the older regions.
"""
import math
import random

import cinema as C
from kivy.graphics import Ellipse
from cinema import (Actor, Prop, Pig, Hawk, Heron, Owl, Bat, Phoenix, Chick, Node, bg_node, gradient, drift, lerp, _emit,
                    GL, GY, DARK, WHITE, ORANGE, _g, _finch)

TAU = math.pi * 2


def _ring(n, cx, cy, rx, ry, w=4, k=28):
    n.line([v for i in range(k + 1) for v in (cx + rx * math.cos(TAU * i / k), cy + ry * math.sin(TAU * i / k))], w)


# ================================================================================================ birds
class Pelican(Actor):
    """A pelican in profile (faces right): cream body, a huge bill with a stretchy pouch.  captain=True wears a navy cap.
    Poses: idle (bobs, bill shut), open (bill wide, pouch big), fly (flapping), dive (head-first)."""
    def __init__(self, name, r=60, captain=False, z=5):
        self.captain = captain
        super().__init__(name, r, z)

    def build(self, n):
        r = self.r
        self.frame(n)
        n.col((1, .62, .2))
        for dx in (-.18, .2):                                                    # legs and webbed feet
            n.rect(r * dx - r * .04, -r * 1.0, r * .08, r * .5)
            n.tri(r * dx - r * .22, -r * 1.0, r * dx + r * .26, -r * 1.0, r * dx + r * .04, -r * .88)
        n.col((.80, .78, .74))
        n.tri(-r * .8, r * .1, -r * 1.55, -r * .2, -r * .75, -r * .42)           # tail
        n.col((.97, .95, .90))
        n.ell(0, -r * .1, r * 2.0, r * 1.35)                                     # body
        n.col((.90, .88, .82))
        n.ell(r * .1, -r * .32, r * 1.5, r * .8)
        n.push()                                                                 # the wing
        n.tr(-r * .15, r * .2)
        self.wing = n.rot(-6)
        n.col((.82, .82, .80))
        n.ell(-r * .35, -r * .15, r * 1.35, r * .72)
        n.col((.34, .36, .42))
        n.tri(-r * 1.0, -r * .2, -r * 1.25, -r * .5, -r * .62, -r * .42)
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
            n.ell(r * .72, r * 1.34, r * .86, r * .3)                           # navy cap with a gold band and badge
            n.rect(r * .3, r * 1.3, r * .84, r * .1)
            n.col((.10, .14, .30))
            n.quad(r * .95, r * 1.32, r * 1.36, r * 1.25, r * 1.34, r * 1.2, r * .95, r * 1.24)
            n.col((1, .82, .25))
            n.rect(r * .3, r * 1.3, r * .84, r * .05)
            n.ell(r * .72, r * 1.38, r * .16, r * .12)
        n.pop()

    def animate(self, t):
        p = self.pose
        jaw, pouch, wing = -1.5, 1.0, -6 + 3 * math.sin(t * 2)
        self.ay = 2.5 * math.sin(t * 2.0)
        if p == 'open':
            jaw, pouch, self.arot = -34 + 2 * math.sin(t * 5), 2.3, 3
        elif p == 'fly':
            wing, self.ay, self.arot = 40 * math.sin(t * 6) - 10, 7 * math.sin(t * 3), -4
        elif p == 'dive':
            self.arot, wing, jaw = -50, -40, -3
        self.jaw.angle, self.pouch.xyz, self.wing.angle = jaw, (1, pouch, 1), wing


class Eagle(Hawk):
    """An eagle in profile (faces right): brown body, white head, golden hooked beak.  king=True wears a gold crown and a red
    sash.  Poses: idle (wings folded), fly (flapping), spread (wings wide open, trembling)."""
    def __init__(self, name, r=84, king=False, z=7):
        self.king = king
        Actor.__init__(self, name, r, z)

    def build(self, n):
        r = self.r
        self.frame(n)
        n.col((.28, .19, .12))
        n.tri(-r * .9, r * .08, -r * 1.9, r * .38, -r * 1.8, -r * .34)         # tail fan
        n.col((.96, .94, .90))
        n.tri(-r * .95, r * .0, -r * 1.75, r * .1, -r * 1.7, -r * .16)
        self.wb = self.wing(n, (.26, .17, .11))
        n.col((.40, .27, .17))
        n.ell(0, 0, r * 2.05, r * 1.05)
        n.col((.66, .50, .32))
        n.ell(r * .12, -r * .14, r * 1.4, r * .62)
        if self.king:
            n.col((.80, .12, .14))                                               # a red sash across the chest
            n.quad(-r * .5, r * .36, -r * .3, r * .46, r * .55, -r * .4, r * .35, -r * .5)
        n.col((.96, .94, .90))
        n.ell(r * .82, r * .4, r * .76, r * .72)                                 # white head
        n.col((.90, .86, .80))
        n.ell(r * .52, r * .12, r * .6, r * .42)
        n.col((1, .80, .2))
        n.tri(r * 1.12, r * .5, r * 1.58, r * .32, r * 1.18, r * .2)             # beak
        n.tri(r * 1.36, r * .36, r * 1.58, r * .32, r * 1.42, r * .12)
        n.col((1, .92, .35))
        n.ell(r * 1.0, r * .46, r * .26, r * .22)
        n.col(DARK)
        n.ell(r * 1.04, r * .46, r * .1, r * .16)
        n.line([r * .86, r * .66, r * 1.2, r * .54], 4)
        if self.king:
            n.col((1, .82, .22))                                                 # the crown
            n.rect(r * .52, r * .78, r * .62, r * .1)
            for i in range(4):
                x = r * (.52 + .205 * i)
                n.tri(x, r * .88, x + r * .1, r * 1.18, x + r * .2, r * .88)
            n.col((.9, .2, .25))
            n.ell(r * .83, r * .83, r * .1, r * .1)
        n.col((1, .72, .2))
        for dx in (-.2, .2):
            n.push()
            n.tr(dx * r, -r * .5)
            n.rect(-r * .05, -r * .3, r * .1, r * .3)
            n.tri(-r * .17, -r * .3, r * .17, -r * .3, 0, -r * .52)
            n.pop()
        self.wf = self.wing(n, (.46, .32, .20))
        n.pop()

    def animate(self, t):
        p = self.pose
        if p == 'fly':
            fl = math.sin(t * 7)
            self.wf.angle, self.wb.angle = 38 * fl - 22, 32 * math.sin(t * 7 + .5) - 30
            self.ay, self.arot = 6 * math.sin(t * 3.5), -5 + 3 * fl
        elif p == 'spread':
            self.wf.angle, self.wb.angle = 62 + 4 * math.sin(t * 9), 44 + 4 * math.sin(t * 9 + 1)
            self.ay = 3 * math.sin(t * 2)
        else:
            self.wf.angle, self.wb.angle, self.ay = -70, -78, 2 * math.sin(t * 1.6)


# ================================================================================================ pigs
class DiverPig(Pig):
    """A Diver Pig: a brass diving helmet with a round glass window, bolts and an air hose."""
    def extras(self, n):
        r = self.r
        n.col((.55, .78, .90), .28)
        n.ell(0, r * .08, r * 2.2, r * 2.1)
        n.col((.78, .56, .20))
        _ring(n, 0, r * .08, r * 1.1, r * 1.05, 6)
        n.col((.92, .74, .32))
        _ring(n, 0, r * .08, r * .98, r * .93, 2)
        n.col((.78, .56, .20))
        n.ell(0, r * 1.02, r * 1.4, r * .6)                                      # the brass dome on top
        n.rect(-r * 1.0, -r * .92, r * 2.0, r * .3)                              # collar
        for i in range(8):
            a = TAU * i / 8 + .2
            n.col((.95, .82, .45))
            n.ell(r * 1.1 * math.cos(a), r * .08 + r * 1.05 * math.sin(a), r * .13, r * .13)
        n.col((.62, .42, .14))
        n.line([r * .95, r * .9, r * 1.5, r * 1.5, r * 1.9, r * 1.4], 5)         # the air hose
        n.col((1, 1, 1), .5)
        n.ell(-r * .5, r * .55, r * .3, r * .16)


class AdmiralPig(Pig):
    """Admiral Brine Pig: a huge pig in a navy coat and a barnacle-covered tricorn hat.  Poses as Pig + slump."""
    def extras(self, n):
        r = self.r
        n.col((.13, .18, .36))
        n.ell(0, -r * 1.0, r * 2.1, r * .7)                                      # coat collar
        n.col((1, .82, .25))
        for sx in (-1, 1):
            n.ell(sx * r * .85, -r * .72, r * .36, r * .2)                       # epaulettes
        for dx in (-.3, 0, .3):
            n.ell(r * dx, -r * .98, r * .13, r * .13)                           # brass buttons
        n.col((.15, .12, .20))
        n.ell(0, r * .86, r * 2.1, r * .52)                                      # the tricorn hat
        n.tri(-r * 1.0, r * .84, -r * .55, r * 1.55, -r * .1, r * .9)
        n.tri(r * 1.0, r * .84, r * .55, r * 1.55, r * .1, r * .9)
        n.tri(-r * .35, r * .9, 0, r * 1.7, r * .35, r * .9)
        n.col((1, .82, .25))
        n.line([-r * 1.0, r * .84, 0, r * .74, r * 1.0, r * .84], 3)
        n.col((.82, .86, .84))                                                   # barnacles
        for dx, dy, s in ((-.7, .9, .18), (-.4, 1.15, .14), (.05, 1.3, .16), (.5, 1.08, .2), (.78, .88, .14), (-.15, .8, .12), (.3, .8, .13)):
            n.ell(r * dx, r * dy, r * s, r * s * .8)
        n.col((.3, .5, .4), .8)
        n.ell(r * .55, r * 1.2, r * .2, r * .12)
        n.col((.2, .13, .10))                                                    # a bristly moustache
        n.ell(-r * .74, -r * .3, r * .46, r * .16)                               # the moustache bristles out past the snout
        n.ell(r * .74, -r * .3, r * .46, r * .16)

    def animate(self, t):
        Pig.animate(self, t)
        if self.pose == 'slump':
            self.asy, self.arot, self.ay = .8, -8, -self.r * .1


class TempestPig(Pig):
    """A Tempest Pig: a steel helmet with goggles and a lightning bolt."""
    def extras(self, n):
        r = self.r
        n.col((.46, .50, .58))
        n.ell(0, r * .95, r * 1.8, r * .85)
        n.rect(-r * .9, r * .55, r * 1.8, r * .22)
        n.col((.66, .70, .78))
        n.ell(-r * .3, r * 1.12, r * .6, r * .24)
        n.col((.25, .27, .32))
        n.ell(-r * .36, r * .34, r * .56, r * .5)                                # goggles over the eyes
        n.ell(r * .36, r * .34, r * .56, r * .5)
        n.rect(-r * .1, r * .3, r * .2, r * .08)
        n.col((.65, .90, 1.0), .75)
        n.ell(-r * .36, r * .34, r * .42, r * .36)
        n.ell(r * .36, r * .34, r * .42, r * .36)
        n.col((1, .88, .2))
        n.tri(-r * .1, r * 1.3, r * .16, r * 1.3, 0, r * .86)                   # lightning bolt
        n.tri(0, r * 1.0, r * .2, r * 1.0, -r * .06, r * .66)


class MarshalPig(Pig):
    """Tempest Marshal: a huge pig in a winged steel helmet, a storm-blue cape and a lightning emblem.  Poses: idle, dazed, spin."""
    def extras(self, n):
        r = self.r
        n.col((.14, .20, .42))
        n.ell(-r * .95, -r * .55, r * .7, r * 1.3)                               # cape
        n.ell(r * .95, -r * .55, r * .7, r * 1.3)
        n.col((.42, .46, .56))
        n.ell(0, r * .98, r * 1.9, r * .9)
        n.rect(-r * .95, r * .55, r * 1.9, r * .24)
        for sx in (-1, 1):                                                       # the wings on the helmet
            n.col((.70, .74, .82))
            n.tri(sx * r * .8, r * 1.0, sx * r * 1.7, r * 1.7, sx * r * 1.2, r * .8)
            n.tri(sx * r * .75, r * .85, sx * r * 1.6, r * 1.2, sx * r * 1.1, r * .62)
        n.col((.22, .24, .30))
        n.ell(-r * .36, r * .34, r * .56, r * .5)
        n.ell(r * .36, r * .34, r * .56, r * .5)
        n.col((1, .85, .25), .85)
        n.ell(-r * .36, r * .34, r * .42, r * .36)
        n.ell(r * .36, r * .34, r * .42, r * .36)
        n.col((1, .88, .2))
        n.tri(-r * .2, r * 1.5, r * .22, r * 1.5, 0, r * .9)
        n.tri(-r * .06, r * 1.1, r * .26, r * 1.1, -r * .1, r * .62)
        n.col((.9, .93, 1), .35)
        n.ell(0, -r * .95, r * 1.2, r * .5)                                      # lightning emblem on a collar plate
        n.col((1, .88, .2))
        n.tri(-r * .1, -r * .78, r * .14, -r * .78, 0, -r * 1.12)

    def animate(self, t):
        Pig.animate(self, t)
        if self.pose == 'spin':
            self.arot = 360 * ((t * .35) % 1.0)


class PigKing(Pig):
    """The Pig King: a vast pig in a crooked gold crown, ermine collar and a red robe.  Poses: idle, roar, dazed, slump.
    ('tw', king, 'crown', 0) makes the crown shatter away."""
    crown = 1.0

    def extras(self, n):
        r = self.r
        n.col((.72, .10, .16))
        n.ell(-r * .9, -r * .5, r * .8, r * 1.2)                                 # robe
        n.ell(r * .9, -r * .5, r * .8, r * 1.2)
        n.col((.96, .95, .92))
        n.ell(0, -r * .98, r * 2.2, r * .62)                                     # ermine collar
        n.col((.15, .12, .14))
        for dx in (-.7, -.35, 0, .35, .7):
            n.ell(r * dx, -r * .98, r * .1, r * .16)
        n.col((.42, .28, .16))
        n.tri(-r * .16, -r * .78, r * .16, -r * .78, 0, -r * 1.06)              # goatee, under the chin
        n.push()                                                                 # the crown, crooked
        n.tr(0, r * .88)
        n.rot(-11)
        self.crown_s = n.scl(1, 1)
        n.col((1, .80, .20))
        n.rect(-r * .6, 0, r * 1.2, r * .26)
        for i in range(5):
            x = -r * .6 + r * .3 * i
            n.tri(x, r * .26, x + r * .15, r * (.9 + (.25 if i % 2 == 0 else 0)), x + r * .3, r * .26)
        n.col((.88, .62, .12))
        n.rect(-r * .6, 0, r * 1.2, r * .07)
        for i, c in enumerate(((.9, .15, .2), (.2, .55, 1), (.2, .85, .4), (.2, .55, 1), (.9, .15, .2))):
            n.col(c)
            n.ell(-r * .45 + r * .225 * i, r * .13, r * .13, r * .13)
        n.pop()

    def animate(self, t):
        self.crown_s.xyz = (self.crown, self.crown, 1)
        if self.pose == 'roar':
            p = self.pose
            self.pose = 'snort'
            Pig.animate(self, t)
            self.pose = p
            self.arm.angle = 150 + 12 * math.sin(t * 10)
            self.snout_s.xyz = (1.45, 1.45, 1)
            self.ay, self.asy = 3 * math.sin(t * 16), 1 + .05 * abs(math.sin(t * 14))
        else:
            Pig.animate(self, t)
            if self.pose == 'slump':
                self.asy, self.arot, self.ay = .78, -9, -self.r * .12


# ================================================================================================ shared bits
def _water(n, p):
    """A translucent sheet of water that fills everything BELOW its surface line (origin = the surface); p.w wide."""
    n.col(getattr(p, 'tone', (.16, .42, .40)), .42)
    n.rect(-p.w / 2.0, -1500, p.w, 1500)
    n.col((.85, 1.0, .95), .30)
    n.rect(-p.w / 2.0, -4, p.w, 5)


def _lightning(st, bolts=2, seed=11):
    rnd = random.Random(seed)
    f = bg_node(st, 'fg')
    k = f.col((.82, .88, 1), 0.0, track=False)
    f.rect(-800, -800, 2900, 2400)
    b = bg_node(st, 'bg')
    kb = b.col((1, 1, .92), 0.0, track=False)
    for _ in range(bolts):
        x, y, pts = rnd.uniform(150, 1100), 760, []
        for _i in range(7):
            pts += [x, y]
            x += rnd.uniform(-60, 60)
            y -= rnd.uniform(35, 60)
        b.line(pts, 5)

    def up(t, dt):
        ph = t % 5.3
        a = .8 if ph < .09 else (.5 if .17 < ph < .23 else 0.0)
        k.a, kb.a = a * .55, min(1.0, a * 1.5)
    st.updaters.append(up)


def _rain(st, count=95, speed=900, alpha=.30):
    rnd = random.Random(23)
    n = bg_node(st, 'fg')
    n.col((.78, .84, 1), alpha, track=False)
    n.push()
    tr = n.tr(0, 0)
    for _ in range(count):
        x, y = rnd.uniform(-100, 1400), rnd.uniform(-700, 900)
        n.line([x, y, x - 15, y - 48], 2)
    n.pop()
    drift(st, tr, 0, -speed, 700, 'y')


def _storm_sky(st, seed=31):
    rnd = random.Random(seed)
    n = bg_node(st)
    gradient(n, [(-100, (.06, .06, .14)), (300, (.14, .13, .28)), (560, (.22, .20, .38)), (820, (.10, .10, .22))], -100, 830, 60)
    for k in range(7):                                                         # heavy cloud banks sliding by
        c = Node()
        c.push()
        tr = c.tr(0, 0)
        c.col((.10 + .03 * (k % 2), .09, .20), .85)
        cx, cy = rnd.uniform(-100, 1350), rnd.uniform(430, 700)
        for dx, dy, w, h in ((0, 0, 360, 110), (-120, 20, 260, 90), (130, 16, 280, 100)):
            c.ell(cx + dx, cy + dy, w, h)
        c.pop()
        st.layers['bg'].add(c.g)
        drift(st, tr, 0, 12 + 6 * k, 2100)
    _lightning(st, seed=seed)
    return rnd


def _branch(st, rnd, y=GL, tone=(.30, .20, .13)):
    g = bg_node(st)
    g.col(tone)
    g.rect(-800, y - 70, 2900, 70)
    g.col((.20, .13, .09))
    for x in range(-760, 1400, 150):
        g.line([x, y - 4, x + 40, y - 30, x + 90, y - 12], 3)
    g.col((.36, .27, .17))
    g.rect(-800, y - 8, 2900, 8)
    g.col((.20, .36, .20))
    for x in range(-740, 1340, 190):
        g.ell(x + rnd.uniform(-30, 30), y - 2, rnd.uniform(60, 110), 12)


def _mtower(n, p):
    """A steel pig tower: riveted plates, a lit window and an antenna.  p.h = height (origin at the foot)."""
    h, w = p.h, getattr(p, 'tw', 120)
    n.col((.36, .40, .48))
    n.rect(-w / 2.0, 0, w, h)
    n.col((.26, .29, .36))
    n.rect(-w / 2.0, 0, 12, h)
    for y in range(40, int(h), 70):
        n.col((.28, .31, .38))
        n.rect(-w / 2.0, y, w, 6)
        n.col((.55, .60, .70))
        for x in (-w * .4, w * .4):
            n.ell(x, y + 3, 6, 6)
    n.col((1, .82, .35), .9)
    for y in range(int(h * .28), int(h - 30), 90):
        n.rect(-16, y, 32, 30)
    n.col((.30, .33, .40))
    n.rect(-w / 2.0 - 10, h, w + 20, 16)
    n.col((.60, .64, .72))
    n.rect(-3, h + 16, 6, 70)
    n.col((1, .25, .2))
    n.ell(0, h + 88, 12, 12)


def _beacon(n, p):
    n.col((.2, .2, .24))
    n.rect(-14, -6, 28, 12)
    n.col((1, .2, .15), .9)
    n.ell(0, 10, 26, 26)
    n.col((1, .6, .5), .6)
    n.ell(-4, 14, 9, 9)


# ================================================================================================ REGION 8: Sunken Ruins
def _pillar(n, p):
    h, w = p.h, getattr(p, 'pw', 76)
    n.col((.46, .52, .46))
    n.rect(-w / 2.0, 0, w, h)
    n.col((.36, .42, .38))
    n.rect(-w / 2.0, 0, w * .22, h)
    n.col((.56, .62, .54))
    if getattr(p, 'broken', False):
        n.tri(-w / 2.0, h, 0, h + 26, w / 2.0, h - 14)
    else:
        n.rect(-w / 2.0 - 8, h - 4, w + 16, 16)
    for y in range(30, int(h) - 20, 54):
        n.col((.30, .36, .32), .6)
        n.rect(-w / 2.0, y, w, 4)
    n.col((.26, .50, .28), .85)                                                # moss
    for dy, s in ((.3, 1.0), (.62, .8), (.82, 1.1)):
        n.ell(-w * .2, h * dy, w * .5 * s, 20)


def _glyphs(n, p):
    """Carvings that glow: a slab with a few glyph strokes in p.c."""
    n.col((.40, .46, .44))
    n.rect(-90, -130, 180, 260)
    n.col((.30, .35, .34))
    n.rect(-90, -130, 14, 260)
    p.gl = n.col(getattr(p, 'c', (.55, 1, .9)), .8, track=False)
    for y in (-90, -30, 30, 90):
        n.line([-50, y, -20, y + 18, 10, y - 10, 46, y + 12], 4)
    _ring(n, 0, 0, 30, 30, 3)


def _glyph_up(p, t):
    p.gl.a = .45 + .4 * math.sin(t * 2.2)


def _hands(n, p):
    n.col((.78, .56, .20))
    for dx in (-26, 26):
        n.rect(dx - 8, -14, 16, 50)
        n.ell(dx, 40, 34, 22)
        for fx in (-12, -4, 4, 12):
            n.rect(dx + fx - 2, 40, 5, 22)
    n.col((.92, .74, .32))
    n.rect(-34, -14, 12, 50)


def set_ruins(st):
    rnd = random.Random(81)
    n = bg_node(st)
    gradient(n, [(-100, (.40, .60, .58)), (320, (.66, .84, .80)), (520, (.78, .92, .90)), (820, (.52, .76, .86))], -100, 830, 60)
    n.col((1, .98, .75), .5)
    n.ell(300, 600, 190, 190)
    n.col((1, .98, .85))
    n.ell(300, 600, 100, 100)
    f = bg_node(st)
    f.col((.58, .70, .68), .55)                                                # far, misty pillars
    for x in range(-40, 1340, 140):
        h = rnd.uniform(160, 330)
        f.rect(x, GL + 20, 40, h)
        f.rect(x - 8, GL + 20 + h - 6, 56, 14)
    g = bg_node(st)                                                            # the flooded plain
    g.col((.20, .44, .40))
    g.rect(-800, -400, 2900, 400 + GL + 80)
    g.col((.30, .56, .50), .6)
    for i in range(26):
        g.ell(rnd.uniform(-40, 1320), rnd.uniform(GL + 6, GL + 74), rnd.uniform(80, 200), rnd.uniform(5, 11))
    g.col((.85, 1.0, .95), .25)
    g.rect(-800, GL + 78, 2900, 3)
    for k, (x, h, br) in enumerate(((640, 250, False), (800, 190, True), (1010, 330, False), (1190, 220, True), (940, 150, True))):
        pl = Prop('pil%d' % k, _pillar, 'bg', None, 0, h=h, broken=br)
        pl.x, pl.y = x, GL + 8
        st.add_prop(pl)
    p = bg_node(st)                                                            # the stone causeway the heroes stand on
    p.col((.52, .56, .50))
    p.rect(-800, -400, 1330, 400 + GL)
    p.col((.62, .66, .58))
    p.rect(-800, GL - 12, 1330, 12)
    p.col((.40, .44, .40))
    p.rect(-800, GL - 14, 1330, 3)
    for x in range(-760, 520, 90):
        p.col((.40, .45, .42), .7)
        p.line([x, GL - 12, x + 30, GL - 60], 2)
    p.col((.26, .50, .28))
    for x in range(-740, 500, 150):
        p.ell(x + rnd.uniform(-20, 20), GL - 6, rnd.uniform(60, 100), 12)
    sl = Prop('slab', _glyphs, 'bg', _glyph_up, 0)
    sl.x, sl.y = 470, GL + 130
    st.add_prop(sl)
    st.add_prop(Prop('hands', _hands, 'actor', None, 9), shown=False)
    w = Prop('water', _water, 'fg', None, 0, w=1500)                           # the divers' water, in front of them
    w.x, w.y = 1290, GL + 24                                                   # from x=540 to the right edge
    st.add_prop(w)
    _emit(st, 3, 'bubble', (620, 1260), (GL + 8, GL + 40))
    _emit(st, 2, 'sparkle', (600, 1260), (GL + 70, GL + 200))


def _bcage(n, p):
    """A brass cage with a hinged door (p.open 0 shut ... 1 open) and a padlock; only its bars are drawn."""
    n.col((.78, .56, .20))
    n.rect(-74, 78, 148, 12)
    n.rect(-74, -92, 148, 12)
    n.ell(0, 92, 150, 30)
    for x in (-60, -20, 20, 60):
        n.rect(x - 3, -88, 6, 170)
    n.col((.95, .78, .35))
    n.rect(-56, -80, 6, 150)
    n.push()
    n.tr(-70, 0)
    p.door = n.rot(0)
    n.col((.82, .60, .22))
    n.rect(0, -88, 8, 170)
    n.rect(138, -88, 8, 170)
    n.rect(0, 70, 146, 10)
    n.rect(0, -88, 146, 10)
    n.rect(68, -88, 8, 170)
    n.col((.30, .30, .34))
    n.ell(142, 0, 26, 30)
    n.col((1, .82, .3))
    n.ell(142, 0, 12, 12)
    n.pop()


def _bcage_up(p, t):
    p.door.angle = -88 * p.open if p.open > 0 else 0.0


def _ray(n, p):
    n.col((.85, 1.0, .95), .12)
    n.quad(-30, 0, 30, 0, 150, -900, 40, -900)


def set_vault(st):
    rnd = random.Random(83)
    n = bg_node(st)
    gradient(n, [(-100, (.02, .10, .16)), (260, (.04, .22, .28)), (560, (.10, .42, .46)), (820, (.22, .62, .62))], -100, 830, 60)
    for k in range(4):                                                         # sunbeams from the surface
        r = Prop('ray%d' % k, _ray, 'bg', None, 0)
        r.x, r.y = 160 + 340 * k, 820
        st.add_prop(r)
    f = bg_node(st)
    f.col((.04, .20, .24), .85)                                                # drowned pillars and arches
    for x in range(-40, 1340, 190):
        h = rnd.uniform(200, 420)
        f.rect(x, GL, 54, h)
        f.rect(x - 10, GL + h - 8, 74, 16)
    g = bg_node(st)
    g.col((.12, .24, .24))
    g.rect(-800, -400, 2900, 400 + GL)
    g.col((.20, .36, .32))
    g.rect(-800, GL - 10, 2900, 10)
    g.col((.30, .46, .40), .6)
    for i in range(22):
        g.ell(rnd.uniform(-40, 1320), rnd.uniform(GL - 8, GL - 2), rnd.uniform(40, 110), 8)
    for k, x in enumerate((130, 330, 1190)):
        sl = Prop('slab%d' % k, _glyphs, 'bg', _glyph_up, 0, c=(.45, 1, .85))
        sl.x, sl.y = x, GL + 150
        st.add_prop(sl)
    sw = bg_node(st, 'fg')                                                     # kelp swaying in the foreground
    for x in (40, 240, 520, 800, 1060, 1250):
        sw.push()
        sw.tr(x, GL - 6)
        r = sw.rot(0)
        sw.col((.12, .42, .26), .9)
        for i in range(5):
            sw.ell(0, 36 + i * 42, 26 - i * 3, 52)
        sw.pop()

        def sway(t_, dt, r=r, ph=x * .01):
            r.angle = 6 * math.sin(t_ * 1.3 + ph)
        st.updaters.append(sway)
    cg = Prop('cage', _bcage, 'fg', _bcage_up, 2)
    cg.open = 0.0
    cg.x, cg.y = 900, GL + 100
    st.add_prop(cg)
    _emit(st, 9, 'bubble', (0, 1280), (GL, 700))
    _emit(st, 3, 'glimmer', (0, 1280), (GL, 700))
    v = bg_node(st, 'fg')
    v.col((.10, .50, .55), .14)
    v.rect(-800, -800, 2900, 2400)


def _ship(n, p):
    """A rusted warship half-buried in sand: origin on the sand line, bow to the right.  p.seals 0..1 = how much the three
    glowing hull seals still glow."""
    n.col((.40, .24, .16))
    n.quad(-300, 30, 300, 30, 330, 140, -250, 118)                             # hull
    n.col((.30, .17, .11))
    n.rect(-250, 118, 580, 12)
    n.col((.50, .32, .20))
    for y in (50, 80, 110):
        n.rect(-290 + (y - 30) * .2, y, 600, 4)
    n.col((.55, .38, .22))
    n.rect(-250, 130, 540, 12)                                                 # the deck
    n.col((.32, .20, .13))
    n.rect(-140, 142, 130, 70)                                                 # cabin
    n.col((.62, .46, .26))
    n.rect(-146, 210, 142, 10)
    n.col((.22, .22, .26))
    n.rect(-30, 142, 8, 210)                                                   # mast
    n.col((.75, .70, .60), .8)
    n.tri(-22, 330, -22, 200, 70, 214)                                         # torn sail
    n.col((.2, .2, .22))
    for x in (100, 170):
        n.ell(x, 170, 36, 22)
    for x in (-210, -120, 0, 130, 250):
        n.col((.18, .12, .10))
        n.ell(x, 86, 24, 24)                                                   # portholes
        n.col((.30, .55, .55), .6)
        n.ell(x, 86, 14, 14)
    p.seal_c = []
    for x in (-170, 20, 210):                                                  # the hull seals
        n.col((.25, .30, .40))
        n.ell(x, 60, 46, 46)
        c = n.col((.55, .95, 1), .9, track=False)
        p.seal_c.append(c)
        n.ell(x, 60, 30, 30)
        c2 = n.col((1, 1, 1), .8, track=False)
        p.seal_c.append(c2)
        n.ell(x - 4, 64, 10, 10)
    n.col((.78, .82, .78))                                                     # barnacles along the waterline
    for x in range(-270, 300, 38):
        n.ell(x, 36, 12, 8)


def _ship_up(p, t):
    a = p.seals
    for k, c in enumerate(p.seal_c):
        c.a = a * (.55 + .35 * math.sin(t * 3 + k)) if k % 2 == 0 else a * .8


def set_fleet(st):
    rnd = random.Random(85)
    n = bg_node(st)
    gradient(n, [(-100, (.50, .72, .74)), (300, (.74, .88, .86)), (520, (.88, .94, .90)), (820, (.62, .80, .90))], -100, 830, 60)
    n.col((1, .96, .75), .35)
    n.ell(200, 620, 170, 170)
    f = bg_node(st)
    f.col((.40, .50, .50), .55)                                                # far wrecks: masts and broken hulls
    for x in range(-30, 1340, 260):
        f.rect(x, GL + 40, 8, rnd.uniform(110, 200))
        f.quad(x - 60, GL + 40, x + 90, GL + 40, x + 70, GL + 76, x - 40, GL + 70)
    g = bg_node(st)
    g.col((.78, .68, .46))
    g.rect(-800, -400, 2900, 400 + GL)
    g.col((.88, .78, .54))
    g.rect(-800, GL - 12, 2900, 12)
    g.col((.60, .50, .32), .6)
    for i in range(24):
        g.ell(rnd.uniform(-40, 1320), rnd.uniform(GL - 10, GL - 2), rnd.uniform(40, 120), 7)
    sh = Prop('ship', _ship, 'bg', _ship_up, 1)
    sh.seals = 1.0
    sh.x, sh.y = 930, GL - 20
    st.add_prop(sh)
    st.v.tide = GL + 4

    def tide_up(p, t):
        p.y = st.v.tide + 2.5 * math.sin(t * 1.6)
    w = Prop('tide', _water, 'fg', tide_up, 0, w=2800, tone=(.14, .46, .50))
    w.x, w.y = 640, GL + 4
    st.add_prop(w)
    _emit(st, 3, 'bubble', (0, 1280), (GL, GL + 60))
    _emit(st, 2, 'sparkle', (0, 1280), (GL + 20, GL + 160))


def _boat(n, p):
    n.col((.18, .10, .16))
    n.quad(-60, 0, 60, 0, 44, -18, -44, -18)
    n.rect(-2, 0, 4, 90)
    n.col((.30, .16, .20))
    n.tri(4, 86, 4, 14, 52, 20)
    n.tri(-4, 80, -4, 14, -36, 20)


def _post(n, p):
    n.col((.36, .24, .16))
    n.rect(-12, -300, 24, 300)
    n.col((.30, .20, .13))
    n.rect(-12, -300, 7, 300)


def _rope(n, p):
    """The grapple: a rope hanging from the origin (length p.L) with a brass hook at the end."""
    n.col((.66, .50, .26))
    n.line([0, 0, 0, -p.L], 4)
    n.col((.82, .62, .22))
    n.ell(0, -p.L - 6, 22, 22)
    n.col((.2, .16, .12))
    n.ell(0, -p.L - 6, 10, 10)
    n.col((.82, .62, .22))
    n.tri(-9, -p.L - 14, 9, -p.L - 14, 0, -p.L - 34)


def _hookpt(n, p):
    pass


def _stormwall(n, p):
    """A wall of dark clouds on the horizon (origin = its middle, on the horizon line)."""
    n.col((.12, .08, .20), .92)
    for dx, dy, w, h in ((-300, 40, 360, 140), (-120, 90, 320, 200), (80, 60, 340, 220), (260, 100, 300, 190), (420, 40, 280, 140)):
        n.ell(dx, dy, w, h)
    n.col((.30, .20, .40), .6)
    for dx in (-160, 60, 300):
        n.ell(dx, 150, 150, 40)
    n.col((1, .9, .5), .9)
    n.line([120, 150, 90, 90, 130, 60, 100, 0], 3)


def set_harbor(st):
    rnd = random.Random(87)
    n = bg_node(st)
    gradient(n, [(-100, (.28, .16, .34)), (240, (.86, .42, .36)), (420, (1.0, .72, .42)), (820, (.38, .28, .52))], -100, 830, 60)
    n.col((1, .88, .55), .4)
    n.ell(900, GL + 130, 300, 300)
    n.col((1, .94, .72))
    n.ell(900, GL + 130, 150, 150)
    for k, c in enumerate(((.8, .5, .5), (.95, .7, .5))):                      # streaky sunset clouds
        n.col(c, .5)
        for i in range(4):
            n.ell(rnd.uniform(0, 1280), rnd.uniform(430, 640), rnd.uniform(200, 380), 26)
    s = bg_node(st)                                                            # the sea
    s.col((.30, .22, .44))
    s.rect(-800, -400, 2900, 400 + GL + 100)
    s.col((1, .78, .45), .5)
    for i in range(30):
        s.ell(rnd.uniform(500, 1300), rnd.uniform(GL + 6, GL + 96), rnd.uniform(60, 170), 5)
    for k, (x, sc) in enumerate(((1000, 1.4), (1180, 1.0), (780, 1.1))):
        b = Prop('boat%d' % k, _boat, 'bg', None, 0)
        b.x, b.y = x, GL + 76 - k * 6
        b.sx = b.sy = sc
        st.add_prop(b)
    d = bg_node(st)                                                            # the dock
    d.col((.38, .26, .18))
    d.rect(-800, -400, 1480, 400 + GL)
    d.col((.52, .38, .26))
    d.rect(-800, GL - 14, 1480, 14)
    d.col((.30, .20, .14))
    for x in range(-780, 680, 74):
        d.rect(x, GL - 14, 3, 14)
    for x in (100, 420, 660):
        po = Prop('post%d' % x, _post, 'bg', None, 1)
        po.x, po.y = x, GL + 150 if x != 660 else GL + 300
        st.add_prop(po)
    beam = bg_node(st)
    beam.col((.36, .24, .16))
    beam.rect(560, GL + 292, 230, 16)                                           # the crane beam
    beam.col((.30, .20, .13))
    beam.tri(660, GL + 292, 560, GL + 292, 660, GL + 230)
    rp = Prop('rope', _rope, 'actor', None, 3, L=170)
    rp.x, rp.y = 770, GL + 292
    st.add_prop(rp)
    hk = Prop('hook', _hookpt, 'actor', None, 3)
    st.add_prop(hk)

    def hook_up(t, dt):                                                        # the hook follows the swinging rope's tip
        a = math.radians(rp.rot)                                               # (the tip of a rope turned by rp.rot)
        hk.x, hk.y = rp.x + 190 * math.sin(a), rp.y - 190 * math.cos(a)
    st.updaters.append(hook_up)
    w = Prop('water', _water, 'fg', None, 0, w=1100, tone=(.34, .24, .50))
    w.x, w.y = 1230, GL + 40
    st.add_prop(w)
    st.add_prop(Prop('stormwall', _stormwall, 'bg', None, 1), shown=False)
    _emit(st, 4, 'sparkle', (700, 1280), (GL + 10, GL + 100))


# ================================================================================================ REGION 9: Storm Canopy
def _cannon(n, p):
    """A net cannon on a steel mount, aimed to the LEFT (flip it for the other side).  Origin = the pivot."""
    n.col((.30, .33, .40))
    n.ell(0, 0, 70, 70)
    n.col((.44, .48, .56))
    n.quad(0, -16, -150, -26, -150, 26, 0, 16)
    n.col((.26, .28, .34))
    n.ell(-150, 0, 26, 56)
    n.col((.2, .2, .24))
    n.ell(-154, 0, 14, 40)
    n.col((.60, .64, .72))
    n.rect(-100, -18, 6, 36)
    n.rect(-60, -18, 6, 36)


def set_storm(st):
    rnd = _storm_sky(st)
    for x, h, w in ((170, 210, 70), (330, 270, 80), (1180, 300, 90)):          # far metal towers on windy branches
        t = Prop('ft%d' % x, _mtower, 'bg', None, 0, h=h, tw=w)
        t.x, t.y = x, GL
        st.add_prop(t)
    f = bg_node(st)
    f.col((.07, .08, .14), .9)
    for x in range(-60, 1360, 120):                                            # dark leafy silhouettes
        f.ell(x + rnd.uniform(-20, 20), GL + rnd.uniform(60, 130), rnd.uniform(120, 200), rnd.uniform(70, 130))
    _branch(st, rnd, GL)
    tw = Prop('tower', _mtower, 'bg', None, 1, h=290, tw=150)
    tw.x, tw.y = 1090, GL
    st.add_prop(tw)
    cn = Prop('cannon', _cannon, 'actor', None, 4)
    cn.x, cn.y = 1020, GL + 240
    cn.rot = 12
    st.add_prop(cn)
    st.add_prop(Prop('netb', C._net_back, 'actor', None, 3), shown=False)
    st.add_prop(Prop('netf', C._net_front, 'actor', None, 8), shown=False)
    _rain(st)
    _emit(st, 8, 'leaf', (0, 1280), (GL, 600))
    _emit(st, 4, 'blow', (0, 200), (GL + 40, 650))


def _cage2(n, p):
    n.col((.52, .56, .64))
    n.rect(-70, -90, 140, 10)
    n.rect(-70, 80, 140, 10)
    for x in range(-60, 61, 24):
        n.rect(x - 3, -90, 6, 180)
    n.col((.72, .76, .84))
    n.rect(-56, -80, 5, 150)
    n.col((.3, .32, .38))
    n.rect(-8, 84, 16, 22)


def _pane(n, p):
    n.col((.60, .78, 1), .22)
    n.rect(-p.pw / 2.0, -p.ph / 2.0, p.pw, p.ph)
    n.col((.9, .96, 1), .4)
    n.line([-p.pw * .3, p.ph * .3, -p.pw * .05, p.ph * .05], 3)


def set_tower(st):
    rnd = random.Random(91)
    n = bg_node(st)
    n.col((.22, .25, .32))
    n.rect(-800, -400, 2900, 1400)
    for y in range(-60, 760, 90):                                              # riveted plates
        n.col((.28, .31, .39))
        n.rect(-800, y, 2900, 6)
        n.col((.50, .54, .64))
        for x in range(-30, 1340, 110):
            n.ell(x, y + 3, 7, 7)
    for x in range(-30, 1340, 440):
        n.col((.18, .20, .26))
        n.rect(x, -100, 24, 900)
    n.col((.12, .14, .20))                                                     # the window onto the storm
    n.rect(930, GL + 130, 280, 330)
    g = bg_node(st)
    gradient(g, [(GL + 130, (.10, .10, .22)), (GL + 460, (.24, .22, .44))], GL + 130, GL + 460, 30, 940, 1200)
    for x in (990, 1080, 1160):
        g.col((.10, .10, .20), .9)
        g.ell(x, GL + rnd.uniform(300, 420), 120, 50)
    g.col((.30, .33, .42))
    g.rect(920, GL + 120, 300, 14)
    g.rect(920, GL + 450, 300, 14)
    g.rect(1066, GL + 130, 12, 330)
    fl = bg_node(st)                                                           # the steel floor
    fl.col((.34, .38, .46))
    fl.rect(-800, -400, 2900, 400 + GL)
    fl.col((.50, .54, .62))
    fl.rect(-800, GL - 10, 2900, 10)
    fl.col((.26, .29, .36))
    for x in range(-780, 1340, 90):
        fl.rect(x, GL - 10, 3, 10)
    pn = Prop('glass', _pane, 'fg', None, 1, pw=270, ph=320)
    pn.x, pn.y = 1070, GL + 295
    st.add_prop(pn)
    for k, x in enumerate((60, 1220)):
        b = Prop('bc%d' % k, _beacon, 'bg', None, 0)
        b.x, b.y = x, 690
        st.add_prop(b)
    cg = Prop('cage2', _cage2, 'fg', None, 2)
    cg.x, cg.y = 400, GL + 100
    st.add_prop(cg)
    al = bg_node(st, 'fg')                                                     # the alarm: the whole room flashes red
    ak = al.col((1, .1, .08), 0.0, track=False)
    al.rect(-800, -800, 2900, 2400)

    def alarm(t, dt):
        ak.a = .16 * max(0.0, math.sin(t * 5.5)) ** 2
    st.updaters.append(alarm)
    _lightning(st, bolts=1, seed=97)
    _emit(st, 3, 'smoke', (0, 1280), (GL, 500))


def _disc(n, p):
    """The rotating platform seen at an angle: a steel ellipse with lights (p.mk) that circle round its rim."""
    n.col((.24, .27, .34))
    n.ell(0, -22, 640, 150)
    n.col((.40, .44, .54))
    n.ell(0, 0, 640, 150)
    n.col((.52, .56, .66))
    n.ell(0, 4, 560, 120)
    n.col((.34, .38, .47))
    n.ell(0, 4, 360, 76)
    p.mk = []
    for i in range(10):
        c = n.col((1, .85, .3), .95, track=False)
        e = Ellipse(pos=(0, 0), size=(16, 10))
        n.g.add(e)
        p.mk.append((c, e))


def _disc_up(p, t):
    for i, (c, e) in enumerate(p.mk):
        a = t * .9 + TAU * i / len(p.mk)
        x, y = 296 * math.cos(a), 4 + 62 * math.sin(a)
        e.pos = (x - 8, y - 5)
        c.a = .35 + .6 * (math.sin(a) * .5 + .5)


def set_summit(st):
    _storm_sky(st, seed=37)
    t = bg_node(st)
    t.col((.30, .34, .42))
    t.rect(780, -400, 300, 400 + GL - 60)                                      # the tower shaft below the platform
    t.col((.22, .25, .32))
    t.rect(780, -400, 40, 400 + GL - 60)
    for y in range(-380, GL - 70, 80):
        t.col((.24, .27, .34))
        t.rect(780, y, 300, 6)
    lg = bg_node(st)
    lg.col((.36, .40, .48))
    lg.rect(-800, -400, 1260, 400 + GL)                                        # the ledge the chicks stand on
    lg.col((.52, .56, .66))
    lg.rect(-800, GL - 10, 1260, 10)
    lg.col((.26, .29, .36))
    for x in range(-780, 440, 90):
        lg.rect(x, GL - 10, 3, 10)
    d = Prop('disc', _disc, 'bg', _disc_up, 0)
    d.x, d.y = 930, GL - 8
    st.add_prop(d)
    for x in (560, 1300):
        a = Prop('ant%d' % x, _mtower, 'bg', None, 0, h=170, tw=40)
        a.x, a.y = x, GL
        st.add_prop(a)
    _rain(st, 110, 1000, .34)
    _emit(st, 10, 'blow', (0, 400), (GL + 30, 680))
    _emit(st, 6, 'leaf', (0, 1280), (GL, 700))


def set_aerie(st):
    rnd = random.Random(101)
    n = bg_node(st)
    gradient(n, [(-100, (.05, .06, .16)), (300, (.12, .14, .32)), (600, (.20, .22, .46)), (820, (.08, .10, .26))], -100, 830, 60)
    st.v.part = 0.0
    stars = []
    for _ in range(70):
        k = n.col((1, 1, .9), .9, track=False)
        n.ell(rnd.uniform(0, 1280), rnd.uniform(300, 710), rnd.choice((3, 4, 5)), rnd.choice((3, 4, 5)))
        stars.append(k)

    def twinkle(t, dt):
        for i, k in enumerate(stars):
            k.a = .35 + .6 * (.5 + .5 * math.sin(t * 1.5 + i * 1.7)) * min(1.0, st.v.part * 1.5)
    st.updaters.append(twinkle)
    n.col((1, .98, .85), .22)
    n.ell(980, 560, 190, 190)
    n.col((1, .98, .88))
    n.ell(980, 560, 120, 120)
    cl = []
    for k, (cx, cy, side) in enumerate(((330, 440, -1), (700, 520, -1), (1000, 430, 1), (1160, 560, 1), (640, 300, -1), (960, 300, 1))):
        c = Node()
        c.push()
        tr = c.tr(0, 0)
        c.col((.10, .09, .22), .94)
        for dx, dy, w, h in ((0, 0, 420, 130), (-140, 20, 300, 110), (150, 16, 320, 120)):
            c.ell(cx + dx, cy + dy, w, h)
        c.pop()
        st.layers['bg'].add(c.g)
        cl.append((tr, side, k))

    def part(t, dt):                                                           # the clouds part
        for tr, side, k in cl:
            tr.xy = (side * (st.v.part * (700 + 60 * k)), 0)
    st.updaters.append(part)
    pk = bg_node(st)
    pk.col((.10, .12, .24))
    pk.tri(-100, GL, 200, GL, 60, GL + 360)
    pk.tri(900, GL, 1400, GL, 1180, GL + 300)
    g = bg_node(st)
    g.col((.20, .22, .34))
    g.rect(-800, -400, 2900, 400 + GL)
    g.col((.34, .37, .50))
    g.rect(-800, GL - 12, 2900, 12)
    g.col((.88, .92, 1), .85)
    for x in range(-700, 1340, 230):
        g.ell(x + rnd.uniform(-30, 30), GL - 4, rnd.uniform(70, 130), 14)
    g.col((.24, .26, .40))
    g.rect(280, GL - 12, 840, 130)                                              # the ledge the kingdoms stand on (top = GL+118)
    g.col((.34, .37, .50))
    g.rect(280, GL + 108, 840, 10)
    _emit(st, 2, 'glimmer', (0, 1280), (GL, 600))


# ================================================================================================ REGION 10: the fortress
def _castle(n, p):
    """The Pig King's fortress of every material, origin at the centre of its foot.  Highest tower: x=+30, top at y=330."""
    def tower(x, w, h, base, roof, win, rooftone=None):
        n.col(base)
        n.rect(x - w / 2.0, 0, w, h)
        n.col((base[0] * .75, base[1] * .75, base[2] * .75))
        n.rect(x - w / 2.0, 0, w * .2, h)
        n.col(rooftone or roof)
        n.tri(x - w / 2.0 - 10, h, x, h + w * .8, x + w / 2.0 + 10, h)
        n.col(win)
        for y in range(int(h * .25), int(h - 30), 70):
            n.rect(x - 9, y, 18, 32)
    n.col((.50, .46, .44))
    n.rect(-330, 0, 660, 120)                                                  # the great wall
    n.col((.40, .37, .36))
    for x in range(-330, 330, 40):
        n.rect(x, 120, 24, 22)
    tower(-250, 110, 170, (.56, .38, .22), (.40, .22, .12), (1, .82, .4))      # wood
    tower(-130, 100, 250, (.66, .88, .98), (.85, 1.0, 1.0), (.4, .6, .9), (.8, .95, 1))     # glass
    tower(-10, 100, 300, (.80, .90, 1.0), (.92, .97, 1.0), (.5, .7, 1.0))      # ice
    tower(30, 130, 330, (.58, .56, .56), (.25, .22, .26), (1, .6, .3), (.28, .24, .30))    # the keep (stone)
    tower(150, 100, 280, (.44, .48, .58), (.30, .32, .40), (1, .88, .4))       # metal
    tower(270, 110, 200, (.56, .54, .54), (.34, .30, .34), (1, .8, .4))        # stone
    n.col((.30, .26, .30))
    n.rect(-26, 330, 112, 16)                                                  # the balcony of the highest tower
    n.col((.9, .15, .2))
    n.tri(30, 400, 30, 440, 80, 420)                                           # the Pig King's flag
    n.col((.2, .2, .22))
    n.rect(28, 396, 4, 50)


def set_fortress(st):
    rnd = random.Random(103)
    n = bg_node(st)
    gradient(n, [(-100, (.98, .62, .46)), (260, (1.0, .78, .52)), (420, (.96, .70, .66)), (820, (.34, .38, .70))], -100, 830, 60)
    n.col((1, .92, .62), .5)
    n.ell(900, GL + 60, 460, 460)
    n.col((1, .96, .78))
    n.ell(900, GL + 60, 230, 230)
    for i in range(5):
        n.col((1, .85, .75), .35)
        n.ell(rnd.uniform(100, 1200), rnd.uniform(470, 660), rnd.uniform(200, 340), 24)
    f = bg_node(st)
    f.col((.42, .32, .44), .7)
    for x in range(-60, 1340, 180):
        f.tri(x - 200, GL, x + 200, GL, x + rnd.uniform(-40, 40), GL + rnd.uniform(90, 190))
    c = Prop('castle', _castle, 'bg', None, 0)
    c.x, c.y = 930, GL - 6
    c.sx = c.sy = .75
    st.add_prop(c)
    g = bg_node(st)
    g.col((.30, .26, .30))
    g.rect(-800, -400, 2900, 400 + GL)
    g.col((.46, .40, .42))
    g.rect(-800, GL - 12, 2900, 12)
    g.col((.30, .40, .24))
    for x in range(-760, 700, 160):
        g.ell(x + rnd.uniform(-30, 30), GL - 4, rnd.uniform(70, 130), 14)
    g.col((.38, .33, .36))
    g.rect(40, GL - 12, 840, 62)                                                # the ridge the kingdoms gather on (top = GL+50)
    g.col((.50, .44, .46))
    g.rect(40, GL + 40, 840, 10)
    fg = bg_node(st, 'fg')
    fg.col((1, .8, .6), .08)
    fg.rect(-800, -800, 2900, 2400)
    _emit(st, 3, 'smoke', (780, 1100), (GL + 160, GL + 360))


def _pile(n, p):
    """A mountain of every material: wood, glass, ice, stone, metal blocks heaped up, origin at the foot."""
    rnd = random.Random(7)
    mats = ((.58, .40, .24), (.66, .88, .98), (.82, .92, 1.0), (.56, .54, .54), (.46, .50, .60))
    for row, (y, cnt) in enumerate(((0, 6), (46, 5), (90, 4), (134, 3), (178, 2))):
        for i in range(cnt):
            w, h = rnd.uniform(70, 110), rnd.uniform(40, 60)
            x = (i - (cnt - 1) / 2.0) * 96 + rnd.uniform(-8, 8)
            n.col(mats[(i + row) % 5], .96 if (i + row) % 5 not in (1, 2) else .8)
            n.quad(x - w / 2.0, y, x + w / 2.0, y + rnd.uniform(-5, 5), x + w / 2.0 - 6, y + h, x - w / 2.0 + 6, y + h + rnd.uniform(-4, 4))
            n.col((0, 0, 0), .18)
            n.rect(x - w / 2.0, y, w, 5)


def _claw(n, p):
    """A giant mechanical claw: a rod from the ceiling to a palm with three hooked fingers (origin = the palm)."""
    n.col((.34, .36, .42))
    n.rect(-14, 0, 28, 1100)
    n.col((.50, .52, .60))
    n.rect(-14, 0, 8, 1100)
    n.col((.22, .24, .30))
    n.ell(0, 10, 120, 60)
    n.col((.44, .46, .54))
    n.ell(0, 14, 90, 36)
    n.col((.40, .42, .50))
    for sx in (-1, 0, 1):
        n.push()
        n.tr(sx * 50, 0)
        n.rot(sx * 12)
        n.quad(-9, 0, 9, 0, 6, -70, -6, -70)
        n.tri(-10, -70, 10, -70, sx * -16, -100)
        n.pop()


def _throne(n, p):
    n.col((.30, .10, .16))
    n.rect(-60, 0, 120, 210)
    n.col((.50, .14, .22))
    n.rect(-52, 20, 104, 180)
    n.col((1, .80, .22))
    n.rect(-70, 0, 140, 36)
    n.rect(-70, 36, 22, 160)
    n.rect(48, 36, 22, 160)
    n.tri(-60, 210, 0, 290, 60, 210)
    n.col((.9, .15, .2))
    n.ell(0, 160, 24, 24)


def _banner(n, p):
    n.col((.60, .10, .16))
    n.quad(-34, 0, 34, 0, 34, -190, 0, -150)
    n.quad(-34, 0, 0, -150, -34, -190, -34, 0)
    n.col((1, .82, .25))
    n.ell(0, -60, 34, 30)
    n.col((.60, .10, .16))
    n.ell(-6, -58, 7, 8)
    n.ell(6, -58, 7, 8)


def _keep(st, ruined):
    rnd = random.Random(109 + ruined)
    n = bg_node(st)
    n.col((.16, .17, .24) if not ruined else (.24, .20, .26))
    n.rect(-800, -400, 2900, 1400)
    for y in range(-60, 760, 60):                                              # brickwork
        n.col((.12, .13, .19) if not ruined else (.18, .15, .20), .7)
        n.rect(-800, y, 2900, 3)
        for x in range(-30 + (y // 60 % 2) * 40, 1340, 80):
            n.rect(x, y, 3, 60)
    for x in (240, 640, 1040):                                                 # tall windows
        n.col((.30, .24, .30))
        n.rect(x - 80, GL + 140, 160, 360)
        n.tri(x - 80, GL + 500, x, GL + 590, x + 80, GL + 500)
    g = bg_node(st)
    for x in (240, 640, 1040):
        gradient(g, [(GL + 150, (.10, .10, .22) if not ruined else (.98, .70, .52)),
                     (GL + 580, (.22, .20, .42) if not ruined else (1.0, .86, .62))], GL + 150, GL + 500, 36, x - 70, x + 70)
        g.col((.24, .20, .26))
        g.rect(x - 4, GL + 140, 8, 440)
        g.rect(x - 80, GL + 300, 160, 8)
    for k, x in enumerate((140, 1140)):
        bn = Prop('banner%d' % (k + 1), _banner, 'bg', None, 0)
        bn.x, bn.y = x, GL + 640
        st.add_prop(bn)
    fl = bg_node(st)
    fl.col((.26, .26, .32) if not ruined else (.30, .27, .30))
    fl.rect(-800, -400, 2900, 400 + GL)
    fl.col((.42, .42, .50) if not ruined else (.46, .42, .44))
    fl.rect(-800, GL - 12, 2900, 12)
    fl.col((.18, .18, .24))
    for x in range(-780, 1340, 110):
        fl.rect(x, GL - 12, 3, 12)
    b = bg_node(st)
    b.col((.08, .08, .12))
    b.rect(-800, 690, 2900, 40)                                                # the rafters
    for x in range(-60, 1340, 230):
        b.rect(x, 640, 20, 60)
    if ruined:
        fl.col((.2, .17, .2), .8)
        for i in range(7):
            fl.ell(rnd.uniform(0, 1280), GL - 6, rnd.uniform(40, 90), 16)       # rubble
        fl.col((.18, .14, .18))
        fl.line([430, 720, 470, 600, 440, 520, 500, 430], 4)                    # a crack up the wall
        beam = bg_node(st, 'bg')
        beam.col((1, .88, .62), .12)
        beam.quad(520, 720, 780, 720, 900, GL, 560, GL)                          # dawn pouring through the broken roof
        pile = Prop('pile', _pile, 'bg', None, 1)
        pile.x, pile.y = 960, GL
        st.add_prop(pile)
        _emit(st, 5, 'dust', (0, 1280), (GL, 600))
        _emit(st, 2, 'smoke', (0, 1280), (GL, 500))
    else:
        th = Prop('throne', _throne, 'bg', None, 0)
        th.x, th.y = 1130, GL
        st.add_prop(th)
        _emit(st, 2, 'dust', (0, 1280), (GL, 600))
    for x in (30, 1250):                                                       # dark pillars in front
        pl = bg_node(st, 'fg')
        pl.col((.10, .10, .15))
        pl.rect(x - 40, -100, 80, 1000)
        pl.col((.16, .16, .22))
        pl.rect(x - 40, -100, 20, 1000)
    if not ruined:
        for k, x in enumerate((240, 640, 1040)):
            ws = Prop('gw%d' % (k + 1), _pane, 'fg', None, 1, pw=150, ph=350)
            ws.x, ws.y = x, GL + 320
            st.add_prop(ws)
    v = bg_node(st, 'fg')
    if ruined:
        v.col((1, .7, .4), .06)
    else:
        v.col((.0, .0, .08), .18)
    v.rect(-800, -800, 2900, 2400)


def _cord(n, p):
    n.col((.78, .66, .40))
    n.line([0, 0, 0, -350], 4)
    n.col((.5, .5, .56))
    n.ell(0, 0, 18, 12)


def set_keep(st):
    _keep(st, 0)
    cl = Prop('claw', _claw, 'actor', None, 2)
    cl.x, cl.y = 260, GL + 700
    st.add_prop(cl)
    st.add_prop(Prop('cord', _cord, 'actor', None, 2), shown=False)


def set_keep_ruin(st):
    _keep(st, 1)


def _smokecol(n, p):
    n.col((.2, .17, .2), .35)
    for i in range(6):
        n.ell(math.sin(i * 1.7) * 20, i * 60, 90 - i * 8, 90)


def _gift(n, p):
    n.col(getattr(p, 'c', (1, .9, .4)), .35)
    n.ell(0, 0, 54, 54)
    n.col(getattr(p, 'c', (1, .9, .4)))
    n.ell(0, 0, 26, 26)
    n.col((1, 1, 1), .8)
    n.ell(-5, 5, 8, 8)


def set_ruins2(st):
    rnd = random.Random(113)
    n = bg_node(st)
    gradient(n, [(-100, (.98, .60, .46)), (260, (1.0, .80, .56)), (440, (.98, .72, .70)), (820, (.46, .50, .80))], -100, 830, 60)
    n.col((1, .92, .62), .5)
    n.ell(640, GL + 40, 520, 520)
    n.col((1, .97, .80))
    n.ell(640, GL + 40, 250, 250)
    f = bg_node(st)
    f.col((.40, .32, .42), .7)
    for x in range(-60, 1340, 200):
        f.tri(x - 220, GL, x + 220, GL, x + rnd.uniform(-40, 40), GL + rnd.uniform(80, 170))
    r = bg_node(st)
    r.col((.22, .18, .24))                                                     # the fortress, broken
    for x, w, h in ((80, 150, 250), (260, 110, 140), (940, 140, 300), (1130, 150, 190)):
        r.quad(x - w / 2.0, GL, x + w / 2.0, GL, x + w / 2.0 - 10, GL + h, x - w / 2.0 + rnd.uniform(0, 30), GL + h - rnd.uniform(20, 70))
    for x in (140, 1010):
        sm = Prop('sm%d' % x, _smokecol, 'bg', None, 0)
        sm.x, sm.y = x, GL + 240
        st.add_prop(sm)
    g = bg_node(st)
    g.col((.28, .24, .28))
    g.rect(-800, -400, 2900, 400 + GL)
    g.col((.44, .38, .40))
    g.rect(-800, GL - 12, 2900, 12)
    g.col((.20, .17, .20))
    for x in range(-760, 1340, 150):
        g.ell(x + rnd.uniform(-30, 30), GL - 4, rnd.uniform(50, 100), 18)
    for i, c in enumerate(((.7, .5, .3), (.5, .9, 1), (.5, .7, .5), (1, .95, .8), (.8, .92, 1), (1, .55, .2), (.8, .65, .4), (1, .85, .3))):
        st.add_prop(Prop('g%d' % (i + 1), _gift, 'actor', None, 9, c=c), shown=False)
    _emit(st, 4, 'smoke', (60, 1200), (GL + 20, GL + 220))
    _emit(st, 3, 'ember', (0, 1280), (GL, 500))
    _emit(st, 2, 'sparkle', (0, 1280), (GL + 60, 600))
    fg = bg_node(st, 'fg')
    fg.col((1, .8, .6), .07)
    fg.rect(-800, -800, 2900, 2400)


SETS8 = dict(ruins=set_ruins, vault=set_vault, fleet=set_fleet, harbor=set_harbor, storm=set_storm, tower=set_tower, summit=set_summit,
             aerie=set_aerie, fortress=set_fortress, keep=set_keep, keepruin=set_keep_ruin, ruins2=set_ruins2)


# ================================================================================================ choreography
POSE_FLY = {'k1': 'flap', 'k2': 'fly', 'k3': 'stand', 'k4': 'stand', 'k5': 'spread', 'k6': 'fly', 'k7': 'fly', 'ekking': 'fly', 'vesper': 'fly',
            'e1': 'fly', 'e2': 'fly', 'e3': 'fly', 'e4': 'fly', 'pelcap': 'fly'}
POSE_IDLE = {'k1': 'idle', 'k2': 'idle', 'k3': 'stand', 'k4': 'stand', 'k5': 'idle', 'k6': 'idle', 'k7': 'idle', 'ekking': 'idle', 'vesper': 'idle',
             'e1': 'idle', 'e2': 'idle', 'e3': 'idle', 'e4': 'idle', 'pelcap': 'idle'}
KING = ('k1', 'k2', 'k3', 'k4', 'k5', 'k6', 'k7')


def _h(name, h=8, t=0.0):
    return [(t, 'hop', name, h, .3)]


def _arrive(name, x0, y0, x1, y1, t0=0.0, dur=1.6, land=True):
    """A flier comes in from (x0, y0), faces its way, lands at (x1, y1)."""
    c = [(t0, 'at', name, x0, y0), (t0, 'flip', name, -1 if x0 > x1 else 1), (t0, 'pose', name, POSE_FLY[name]), (t0, 'move', name, x1, y1, dur, 'out')]
    if land:
        c += [(t0 + dur, 'pose', name, POSE_IDLE[name]), (t0 + dur, 'fx', 'dust', x1, y1 - 60, 6)]
    return c


def _appear(name, x, y, t=0.0, dur=.6, flip=1):
    return [(t, 'at', name, x, y), (t, 'attr', name, 'alpha', 0.0), (t, 'flip', name, flip), (t + .02, 'tw', name, 'alpha', 1.0, dur, 'out'),
            (t, 'fx', 'sparkle', x, y + 30, 4)]


# ---- REGION 8 ------------------------------------------------------------------------------------------
CHOREO_OPEN8 = {
    0: [(0, 'set', 'ruins'), (0, 'at', 'piko', 300, GL + 60), (0, 'at', 'zuzu', 190, GL + 57), (0, 'look', 'piko', 1, 0), (0, 'look', 'zuzu', 1, 0),
        (0, 'at', 'dv1', 860, GL + 34), (0, 'at', 'dv2', 1010, GL + 34), (0, 'at', 'dv3', 1150, GL + 34),
        (0, 'flip', 'dv1', -1), (0, 'flip', 'dv2', -1), (0, 'flip', 'dv3', -1)],
    1: [(0, 'hop', 'dv1', 14, .5), (.35, 'hop', 'dv2', 14, .5), (.7, 'hop', 'dv3', 14, .5), (1.6, 'hop', 'dv1', 12, .5), (1.95, 'hop', 'dv2', 12, .5),
        (2.3, 'hop', 'dv3', 12, .5)],
    2: _h('zuzu'), 3: _h('piko', 10),
    4: [(0, 'pose', 'dv1', 'charge'), (0, 'pose', 'dv2', 'charge'), (0, 'pose', 'dv3', 'charge'), (0, 'hop', 'dv1', 16, .3),
        (0, 'move', 'dv1', 640, GL + 34, 2.6, 'inout'), (.2, 'move', 'dv2', 790, GL + 34, 2.6, 'inout'), (.4, 'move', 'dv3', 940, GL + 34, 2.6, 'inout'),
        (0, 'tw', 'zuzu', 'x', 120, 1.4), (0, 'tw', 'piko', 'x', 230, 1.4), (0, 'pose', 'zuzu', 'scream'), (1.5, 'pose', 'zuzu', 'idle')],
    5: [(0, 'at', 'pelcap', 1500, GL + 120), (0, 'flip', 'pelcap', -1), (0, 'pose', 'pelcap', 'fly'), (0, 'move', 'pelcap', 320, GL + 84, 1.7, 'in'),
        (1.0, 'pose', 'dv3', 'dazed'), (1.1, 'pose', 'dv2', 'dazed'), (1.2, 'pose', 'dv1', 'dazed'), (1.0, 'hop', 'dv3', 30, .5), (1.1, 'hop', 'dv2', 30, .5),
        (1.2, 'hop', 'dv1', 30, .5), (1.0, 'fx', 'splash', 940, GL + 30, 10), (1.2, 'fx', 'splash', 790, GL + 30, 10), (1.4, 'fx', 'splash', 640, GL + 30, 10),
        (1.7, 'pose', 'pelcap', 'open'), (1.7, 'attach', 'piko', 'pelcap', -90, -24), (1.7, 'attach', 'zuzu', 'pelcap', -200, -27),
        (1.7, 'tw', 'piko', 'pdx', 10, .7), (1.7, 'tw', 'piko', 'pdy', 92, .7), (1.7, 'tw', 'zuzu', 'pdx', 75, .7), (1.7, 'tw', 'zuzu', 'pdy', 88, .7),
        (1.7, 'fx', 'splash', 320, GL + 30, 12), (1.7, 'shake', 6, .4), (2.5, 'pose', 'pelcap', 'fly'), (2.5, 'flip', 'piko', -1), (2.5, 'flip', 'zuzu', -1)],
    6: [(0, 'pose', 'pelcap', 'fly'), (0, 'hop', 'pelcap', 6, .3), (0, 'move', 'pelcap', 200, GL + 140, 3.0, 'inout')],
}
CHOREO_CAP8_A = {
    0: [(0, 'set', 'ruins'), (0, 'at', 'piko', 150, GL + 60), (0, 'at', 'zuzu', 320, GL + 57), (0, 'look', 'piko', 1, 0), (0, 'look', 'zuzu', 1, 0)],
    1: [(0, 'pose', 'zuzu', 'walk'), (0, 'tw', 'zuzu', 'x', 500, 2.0), (2.0, 'pose', 'zuzu', 'idle'), (2.0, 'hop', 'zuzu', 6, .3),
        (2.4, 'at', 'hands', 530, GL + 14), (2.4, 'pose', 'zuzu', 'scream'), (2.4, 'hop', 'zuzu', 40, .4),
        (2.5, 'at', 'dv1', 680, GL + 34), (2.5, 'at', 'dv2', 780, GL + 34), (2.5, 'flip', 'dv1', -1), (2.5, 'flip', 'dv2', -1),
        (2.5, 'pose', 'dv1', 'charge'), (2.5, 'pose', 'dv2', 'charge'), (2.5, 'move', 'dv1', 590, GL + 34, .6), (2.5, 'move', 'dv2', 650, GL + 34, .6),
        (3.2, 'tw', 'zuzu', 'y', GL - 170, 1.1, 'in'), (3.2, 'tw', 'zuzu', 'x', 565, 1.1, 'out'), (3.2, 'tw', 'zuzu', 'rot', -40, 1.1),
        (3.2, 'pose', 'piko', 'scream'), (3.4, 'move', 'piko', 440, GL + 60, .6, 'out'),
        (3.3, 'fx', 'splash', 550, GL + 20, 16), (3.3, 'shake', 6, .4), (3.3, 'hide', 'hands'),
        (3.4, 'tw', 'dv1', 'y', GL - 170, 1.0, 'in'), (3.4, 'tw', 'dv2', 'y', GL - 170, 1.0, 'in'), (3.9, 'fx', 'bubble', 560, GL + 10, 12),
        (4.4, 'hide', 'zuzu'), (4.4, 'hide', 'dv1'), (4.4, 'hide', 'dv2'), (4.4, 'pose', 'piko', 'idle')],
    2: [(0, 'fx', 'bubble', 560, GL + 30, 10), (.5, 'fx', 'bubble', 580, GL + 20, 8), (0, 'hop', 'piko', 8, .3)],
    3: [(0, 'at', 'pelcap', 1400, GL + 300), (0, 'flip', 'pelcap', -1), (0, 'pose', 'pelcap', 'fly'), (0, 'move', 'pelcap', 330, GL + 62, 1.8, 'out'),
        (1.8, 'pose', 'pelcap', 'idle'), (1.8, 'fx', 'dust', 330, GL + 4, 8), (1.8, 'shake', 5, .3), (0, 'pose', 'piko', 'reach'),
        (0, 'tw', 'piko', 'x', 140, .4), (1.8, 'pose', 'piko', 'idle')],
    4: _h('pelcap'), 5: _h('piko', 10), 6: _h('pelcap'),
    7: [(0, 'pose', 'pelcap', 'open'), (.6, 'pose', 'piko', 'run'), (.6, 'move', 'piko', 215, GL + 72, .8, 'inout'), (1.4, 'hop', 'piko', 50, .4),
        (1.8, 'hide', 'piko'), (1.8, 'pose', 'pelcap', 'idle'), (1.8, 'fx', 'dust', 215, GL + 70, 4)],
    8: [(0, 'hop', 'pelcap', 6, .3), (0, 'at', 'piko', 255, GL + 90), (0, 'attach', 'piko', 'pelcap', -75, 28), (0, 'pose', 'piko', 'idle')],
}
CHOREO_CAP8_B = {
    0: [(0, 'set', 'vault'), (0, 'at', 'zuzu', 900, GL + 100), (0, 'pose', 'zuzu', 'sit'), (0, 'at', 'pelcap', 140, 780), (0, 'pose', 'pelcap', 'dive'),
        (0, 'move', 'pelcap', 600, GL + 150, 2.0, 'out'), (1.9, 'pose', 'pelcap', 'open'),
        (2.2, 'at', 'piko', 700, GL + 140), (2.2, 'pose', 'piko', 'reach'), (2.2, 'move', 'piko', 870, GL + 110, .8, 'inout'), (2.2, 'fx', 'bubble', 700, GL + 140, 10),
        (3.2, 'hop', 'piko', 12, .25), (3.45, 'hop', 'piko', 12, .25), (3.7, 'hop', 'piko', 12, .25),
        (3.2, 'fx', 'sparkle', 970, GL + 100, 3), (3.45, 'fx', 'sparkle', 970, GL + 100, 3), (3.7, 'fx', 'sparkle', 970, GL + 100, 5),
        (4.0, 'tw', 'cage', 'open', 1, .7, 'out'), (4.0, 'fx', 'glimmer', 900, GL + 100, 14), (4.4, 'pose', 'zuzu', 'idle'), (4.4, 'hop', 'zuzu', 18, .4),
        (4.0, 'pose', 'pelcap', 'idle'), (4.0, 'pose', 'piko', 'idle')],
    1: [(0, 'move', 'pelcap', 720, GL + 110, .8, 'inout'), (0, 'pose', 'pelcap', 'open'), (.4, 'move', 'zuzu', 860, GL + 104, .8, 'inout'),
        (.9, 'move', 'piko', 830, GL + 112, .6), (1.4, 'hide', 'zuzu'), (1.4, 'hide', 'piko'), (1.4, 'pose', 'pelcap', 'idle'), (1.5, 'fx', 'bubble', 860, GL + 110, 10),
        (1.7, 'pose', 'pelcap', 'fly'), (1.7, 'move', 'pelcap', 860, 900, 2.0, 'in'), (1.7, 'cam', 700, 500, 2.0)],
    2: [(0, 'set', 'ruins'), (0, 'at', 'pelcap', 170, GL + 62), (0, 'at', 'piko', 350, GL + 60), (0, 'at', 'zuzu', 460, GL + 57), (0, 'look', 'zuzu', 1, 0),
        (0, 'pose', 'piko', 'dizzy'), (0, 'fx', 'splash', 350, GL + 110, 10), (0, 'fx', 'splash', 460, GL + 100, 10), (1.8, 'pose', 'piko', 'idle'),
        (0, 'hop', 'zuzu', 8, .3)],
}
_FLEET = [(0, 'set', 'fleet'), (0, 'at', 'piko', 300, GL + 60), (0, 'at', 'zuzu', 200, GL + 57), (0, 'at', 'pelcap', 80, GL + 62),
          (0, 'at', 'admiral', 900, GL + 200), (0, 'flip', 'admiral', -1), (0, 'look', 'piko', 1, 0), (0, 'look', 'zuzu', 1, 0)]
CHOREO_BOSS8_A = {
    0: list(_FLEET), 1: [(0, 'hop', 'admiral', 6, .4), (0, 'fx', 'sparkle', 900, GL + 300, 6)],
    2: [(0, 'pose', 'admiral', 'wave'), (0, 'hop', 'admiral', 10, .4), (2.6, 'pose', 'admiral', 'idle')],
    3: _h('pelcap'), 4: _h('zuzu'), 5: _h('piko', 10), 6: _h('zuzu') + [(0, 'look', 'zuzu', 1, .4)],
    7: [(0, 'tw', 'set', 'tide', GL + 96, 2.6, 'inout'), (0, 'shake', 4, 1.0), (1.8, 'fx', 'bubble', 300, GL + 60, 8)],
}
CHOREO_BOSS8_B = {
    0: list(_FLEET) + [(0, 'tw', 'set', 'tide', GL + 96, .01), (.5, 'tw', 'set', 'tide', GL + 4, 2.6, 'inout'), (.5, 'shake', 9, 2.2),
                       (.4, 'tw', 'ship', 'seals', 0, 1.4), (1.8, 'tw', 'ship', 'rot', -26, 1.6, 'in'), (1.8, 'fx', 'dust', 930, GL + 40, 14),
                       (2.0, 'pose', 'admiral', 'charge'), (2.4, 'tw', 'admiral', 'x', 700, 1.1, 'out'), (2.4, 'tw', 'admiral', 'y', GL + 330, .5, 'out'),
                       (2.9, 'tw', 'admiral', 'y', GL + 84, .7, 'in'), (3.6, 'fx', 'splash', 700, GL + 30, 16), (3.6, 'shake', 7, .35),
                       (3.6, 'pose', 'admiral', 'slump')],
    1: _h('admiral', 4), 2: _h('pelcap'),
}
CHOREO_END8 = {
    0: [(0, 'set', 'harbor'), (0, 'at', 'piko', 250, GL + 60), (0, 'at', 'zuzu', 140, GL + 57), (0, 'at', 'pelcap', 430, GL + 62), (0, 'flip', 'pelcap', -1),
        (0, 'at', 'h2', 560, GL + 36), (0, 'at', 'h3', 640, GL + 36), (0, 'flip', 'h2', -1), (0, 'flip', 'h3', -1)],
    1: [(0, 'pose', 'h2', 'laugh'), (0, 'pose', 'h3', 'laugh'), (0, 'hop', 'h2', 14, .4), (.3, 'hop', 'h3', 14, .4), (1.2, 'hop', 'h2', 14, .4),
        (1.5, 'hop', 'h3', 14, .4), (0, 'move', 'boat0', 860, GL + 70, 4.5, 'inout'), (0, 'move', 'boat1', 1120, GL + 64, 4.5, 'inout'),
        (0, 'pose', 'piko', 'reach'), (1.8, 'pose', 'piko', 'idle')],
    2: _h('pelcap'),
    3: [(0, 'hop', 'piko', 10, .3), (0, 'pose', 'piko', 'run'), (0, 'move', 'piko', 690, GL + 60, 2.0, 'inout'), (2.0, 'pose', 'piko', 'idle')],
    4: _h('pelcap'),
    5: [(0, 'at', 'piko', 770, GL + 66), (0, 'attach', 'piko', 'hook', 0, -36), (0, 'pose', 'piko', 'grab'),
        (.2, 'tw', 'rope', 'rot', 55, 1.0, 'inout'), (1.2, 'tw', 'rope', 'rot', -25, 1.0, 'inout'), (2.2, 'tw', 'rope', 'rot', 62, 1.0, 'inout'),
        (3.2, 'detach', 'piko'), (3.2, 'pose', 'piko', 'scream'), (3.2, 'tw', 'piko', 'x', 1100, 1.1, 'out'), (3.2, 'tw', 'piko', 'y', GL + 210, .45, 'out'),
        (3.65, 'tw', 'piko', 'y', GL + 22, .65, 'in'), (3.2, 'tw', 'piko', 'rot', -300, 1.1, 'lin'), (3.2, 'tw', 'rope', 'rot', 20, 1.4, 'out'),
        (4.3, 'tw', 'piko', 'rot', 0, .01), (4.3, 'fx', 'splash', 1100, GL + 40, 18), (4.3, 'shake', 6, .35), (4.3, 'pose', 'piko', 'dizzy')],
    6: _h('zuzu') + [(0, 'pose', 'piko', 'idle')],
    7: [(0, 'at', 'stormwall', 1020, GL + 96), (0, 'attr', 'stormwall', 'alpha', 0.0), (.05, 'tw', 'stormwall', 'alpha', 1.0, 2.2, 'inout'),
        (0, 'flip', 'pelcap', 1), (0, 'pose', 'pelcap', 'open'), (1.8, 'pose', 'pelcap', 'idle')],
    8: _h('pelcap'),
}

# ---- REGION 9 ------------------------------------------------------------------------------------------
CHOREO_OPEN9 = {
    0: [(0, 'set', 'storm'), (0, 'at', 'piko', 360, GL + 60), (0, 'at', 'zuzu', 190, GL + 57), (0, 'look', 'piko', 1, 0), (0, 'look', 'zuzu', 1, 0),
        (0, 'pose', 'zuzu', 'shiver'), (0, 'shake', 3, 2.0)],
    1: [(0, 'shake', 7, .7)],
    2: _h('zuzu'),
    3: [(0, 'at', 'bean', 560, 950), (0, 'pose', 'bean', 'flap'), (0, 'move', 'bean', 275, GL + 45, 1.6, 'out'), (1.6, 'pose', 'bean', 'idle'),
        (1.6, 'fx', 'dust', 275, GL + 4, 10), (1.6, 'shake', 6, .3), (1.6, 'pose', 'zuzu', 'idle')],
    4: _h('bean', 10),
    5: _h('piko', 12) + _h('zuzu', 12),
    6: [(0, 'pose', 'piko', 'grab'), (0, 'pose', 'zuzu', 'grab'), (0, 'tw', 'piko', 'x', 320, .4), (0, 'tw', 'zuzu', 'x', 230, .4), (0, 'hop', 'piko', 20, .35),
        (0, 'hop', 'zuzu', 20, .35), (1.2, 'shake', 12, .7), (1.2, 'fx', 'sparkle', 640, GL + 420, 10), (1.4, 'pose', 'piko', 'idle'), (1.4, 'pose', 'zuzu', 'idle')]
       + _arrive('ekking', 1500, GL + 300, 930, GL + 84, 1.4, 1.8) + [(3.2, 'shake', 8, .4)],
    7: _h('ekking'), 8: _h('ekking'), 9: _h('piko', 10),
}
CHOREO_CAP9_A = {
    0: [(0, 'set', 'storm'), (0, 'at', 'piko', 240, GL + 60), (0, 'at', 'zuzu', 130, GL + 57), (0, 'look', 'piko', 1, 0), (0, 'look', 'zuzu', 1, 0),
        (0, 'at', 'tp1', 1110, GL + 340), (0, 'flip', 'tp1', -1)],
    1: [(0, 'at', 'bean', -100, GL + 240), (0, 'pose', 'bean', 'flap'), (0, 'move', 'bean', 700, GL + 240, 3.0, 'lin'), (1.5, 'tw', 'cannon', 'rot', 2, .9),
        (2.6, 'pose', 'tp1', 'charge'), (2.6, 'fx', 'smoke', 880, GL + 240, 8), (2.6, 'fx', 'fire', 880, GL + 240, 6), (2.6, 'shake', 9, .4),
        (2.6, 'at', 'netb', 880, GL + 240), (2.6, 'at', 'netf', 880, GL + 240),
        (2.6, 'attr', 'netb', 'sx', .3), (2.6, 'attr', 'netb', 'sy', .3), (2.6, 'attr', 'netf', 'sx', .3), (2.6, 'attr', 'netf', 'sy', .3),
        (2.62, 'tw', 'netb', 'sx', 1, .55, 'out'), (2.62, 'tw', 'netb', 'sy', 1, .55, 'out'), (2.62, 'tw', 'netf', 'sx', 1, .55, 'out'),
        (2.62, 'tw', 'netf', 'sy', 1, .55, 'out'), (2.62, 'move', 'netb', 730, GL + 240, .55, 'out'), (2.62, 'move', 'netf', 730, GL + 240, .55, 'out'),
        (3.2, 'pose', 'bean', 'dangle'), (3.2, 'attach', 'bean', 'netb', 0, 0), (3.2, 'shake', 6, .3), (3.2, 'pose', 'tp1', 'idle')],
    2: _h('bean', 10),
    3: [(0, 'move', 'netb', 1030, GL + 240, 1.7, 'in'), (0, 'move', 'netf', 1030, GL + 240, 1.7, 'in'),
        (0, 'tw', 'netb', 'sx', .25, 1.7), (0, 'tw', 'netb', 'sy', .25, 1.7), (0, 'tw', 'netf', 'sx', .25, 1.7), (0, 'tw', 'netf', 'sy', .25, 1.7),
        (0, 'tw', 'bean', 'sx', .3, 1.7), (0, 'tw', 'bean', 'sy', .3, 1.7), (1.7, 'hide', 'netb'), (1.7, 'hide', 'netf'), (1.7, 'hide', 'bean'),
        (0, 'pose', 'piko', 'reach'), (0, 'pose', 'zuzu', 'reach'), (0, 'pose', 'tp1', 'wave')],
    4: _h('piko', 8) + [(0, 'pose', 'piko', 'idle'), (0, 'pose', 'zuzu', 'idle')],
    5: _arrive('ekking', -200, GL + 300, 390, GL + 84, 0, 1.8) + [(1.8, 'shake', 8, .3)],
    6: _h('zuzu'), 7: _h('ekking'),
    8: [(0, 'shake', 11, .7), (0, 'pose', 'piko', 'run'), (0, 'tw', 'piko', 'x', 520, 1.2, 'inout'), (1.2, 'pose', 'piko', 'idle')],
    9: _h('piko', 10),
}
CHOREO_CAP9_B = {
    0: [(0, 'set', 'tower'), (0, 'at', 'bean', 400, GL + 60), (0, 'pose', 'bean', 'sit')],
    1: [(.4, 'pose', 'bean', 'freeze'), (2.0, 'pose', 'bean', 'idle'), (2.0, 'look', 'bean', 1, .2),
        (2.6, 'hide', 'glass'), (2.6, 'fx', 'glass', 1070, GL + 300, 34), (2.6, 'shake', 16, .9),
        (2.6, 'at', 'hawkc', 1450, GL + 330), (2.6, 'flip', 'hawkc', -1), (2.6, 'move', 'hawkc', 780, GL + 96, 1.0, 'out'),
        (2.75, 'at', 'hawk1', 1500, GL + 420), (2.75, 'flip', 'hawk1', -1), (2.75, 'move', 'hawk1', 930, GL + 190, 1.0, 'out'),
        (2.9, 'at', 'hawk2', 1480, GL + 250), (2.9, 'flip', 'hawk2', -1), (2.9, 'move', 'hawk2', 1040, GL + 160, 1.0, 'out')],
    2: _h('hawkc'), 3: _h('bean', 10) + [(0, 'pose', 'bean', 'idle')],
}
_SUM = [(0, 'set', 'summit'), (0, 'at', 'bean', 110, GL + 45), (0, 'at', 'zuzu', 230, GL + 57), (0, 'at', 'piko', 350, GL + 60),
        (0, 'look', 'piko', 1, 0), (0, 'look', 'zuzu', 1, 0), (0, 'look', 'bean', 1, 0), (0, 'at', 'marshal', 930, GL + 84), (0, 'flip', 'marshal', -1)]
CHOREO_BOSS9_A = {
    0: list(_SUM), 1: [(0, 'pose', 'marshal', 'spin'), (2.8, 'pose', 'marshal', 'idle'), (0, 'shake', 3, 1.0)],
    2: _h('marshal'), 3: _h('bean', 10), 4: _h('piko', 10), 5: _h('bean', 10),
    6: [(0, 'fx', 'blow', 60, GL + 250, 14), (.5, 'fx', 'blow', 60, GL + 380, 14), (1.0, 'fx', 'blow', 60, GL + 500, 14), (0, 'shake', 4, 1.2)],
}
CHOREO_BOSS9_B = {
    0: list(_SUM) + [(0, 'shake', 18, 2.4), (.4, 'fx', 'smoke', 930, GL + 20, 14), (.8, 'fx', 'fire', 930, GL + 30, 10), (1.4, 'pose', 'marshal', 'dazed'),
                     (1.4, 'tw', 'marshal', 'x', 1170, 1.6, 'in'), (1.4, 'tw', 'marshal', 'y', GL + 480, 1.6, 'out'), (1.4, 'tw', 'marshal', 'rot', 540, 1.6, 'lin'),
                     (1.4, 'tw', 'marshal', 'sx', .55, 1.6), (1.4, 'tw', 'marshal', 'sy', .55, 1.6), (1.4, 'fx', 'blow', 930, GL + 100, 16)],
    1: [(0, 'tw', 'marshal', 'alpha', 0, 2.2), (0, 'tw', 'marshal', 'y', GL + 560, 2.2), (0, 'hop', 'marshal', 4, .3)],
    2: [(0, 'at', 'ekking', 1500, GL + 420), (0, 'flip', 'ekking', -1), (0, 'pose', 'ekking', 'fly'), (0, 'move', 'ekking', 520, GL + 150, 1.6, 'out'),
        (1.6, 'shake', 6, .3)],
}
_KROW = {'k1': (340, GL + 146), 'k2': (450, GL + 158), 'k3': (560, GL + 176), 'k4': (680, GL + 180), 'k5': (800, GL + 164), 'k6': (900, GL + 166),
         'k7': (1010, GL + 168)}
CHOREO_END9 = {
    0: [(0, 'set', 'aerie'), (0, 'at', 'zuzu', 540, GL + 57), (0, 'at', 'bean', 640, GL + 45), (0, 'at', 'piko', 740, GL + 60),
        (0, 'look', 'zuzu', 1, 0), (0, 'look', 'bean', 1, 0), (0, 'at', 'ekking', 960, GL + 84), (0, 'flip', 'ekking', -1)],
    1: [(0, 'tw', 'set', 'part', 1, 5.0, 'inout')] + _arrive('e1', -200, GL + 400, 120, GL + 60, 0, 1.6) + _arrive('e2', -200, GL + 500, 250, GL + 60, .4, 1.6)
       + _arrive('e3', 1500, GL + 420, 1180, GL + 60, .2, 1.6) + _arrive('e4', 1500, GL + 520, 1080, GL + 60, .6, 1.6),
    2: _h('ekking'), 3: _h('bean', 10), 4: _h('piko', 10) + [(0, 'look', 'piko', -1, 0), (1.5, 'look', 'piko', 1, 0)], 5: _h('bean', 10), 6: _h('zuzu'),
    7: [(0, 'pose', 'ekking', 'spread'), (0, 'shake', 4, .5)] + [c for i, k in enumerate(KING) for c in _appear(k, _KROW[k][0], _KROW[k][1], .15 * i, .6, -1 if i > 3 else 1)],
    8: _h('ekking'),
}

# ---- REGION 10 -----------------------------------------------------------------------------------------
_RIDGE = {'k1': (80, GL + 78), 'k2': (190, GL + 90), 'k3': (300, GL + 118), 'k4': (410, GL + 120), 'k5': (650, GL + 96), 'k6': (750, GL + 98),
          'k7': (840, GL + 100)}
CHOREO_OPEN10 = {
    0: [(0, 'set', 'fortress'), (0, 'at', 'bean', 170, GL + 45), (0, 'at', 'zuzu', 270, GL + 57), (0, 'at', 'piko', 370, GL + 60),
        (0, 'look', 'piko', 1, 0), (0, 'look', 'zuzu', 1, 0), (0, 'look', 'bean', 1, 0), (0, 'at', 'ekking', 560, GL + 84)],
    1: [c for i, k in enumerate(KING) for c in _appear(k, _RIDGE[k][0], _RIDGE[k][1], .3 * i, .6)],
    2: _h('ekking'), 3: _h('zuzu'), 4: _h('piko', 10), 5: _h('bean', 10),
    6: [(0, 'tw', 'piko', 'x', 460, 1.4, 'inout'), (0, 'pose', 'piko', 'run'), (1.4, 'pose', 'piko', 'idle')],
    7: _h('piko', 10),
    8: [(0, 'at', 'pk_s', 952, GL + 292), (0, 'attr', 'pk_s', 'alpha', 0.0), (0, 'flip', 'pk_s', -1), (.02, 'tw', 'pk_s', 'alpha', 1.0, .5),
        (0, 'fx', 'smoke', 952, GL + 260, 8), (0, 'shake', 7, .6), (0, 'pose', 'pk_s', 'roar'), (2.0, 'pose', 'pk_s', 'idle')],
    9: [(0, 'hop', 'pk_s', 6, .3), (0, 'pose', 'pk_s', 'wave')],
    10: [],
}
CHOREO_CAP10_A = {
    0: [(0, 'set', 'keep'), (0, 'at', 'piko', 330, GL + 60), (0, 'at', 'zuzu', 200, GL + 57), (0, 'look', 'piko', 1, 0), (0, 'look', 'zuzu', 1, 0),
        (0, 'at', 'pigking', 1000, GL + 84), (0, 'flip', 'pigking', -1)],
    1: [(0, 'pose', 'pigking', 'charge'), (0, 'pose', 'piko', 'scream'), (0, 'pose', 'zuzu', 'scream'), (0, 'tw', 'claw', 'y', GL + 150, 1.6, 'in'),
        (0, 'shake', 4, 1.6), (1.7, 'attach', 'zuzu', 'claw', -30, -80), (1.7, 'attach', 'piko', 'claw', 30, -90), (1.7, 'fx', 'dust', 260, GL + 60, 10),
        (1.7, 'shake', 8, .3), (2.1, 'tw', 'claw', 'y', GL + 270, 1.6, 'inout'), (2.1, 'pose', 'piko', 'dangle'), (2.1, 'pose', 'zuzu', 'dangle'),
        (2.1, 'pose', 'pigking', 'idle')],
    2: [(0, 'pose', 'pigking', 'wave'), (0, 'hop', 'pigking', 10, .4), (2.6, 'pose', 'pigking', 'idle')],
    3: _h('piko', 10), 4: _h('pigking', 10),
    5: [(0, 'shake', 10, 1.6), (0, 'fx', 'dust', 640, GL + 600, 20), (0, 'fx', 'dust', 300, GL + 600, 12), (0, 'fx', 'dust', 980, GL + 600, 12)],
    6: _h('zuzu', 10),
}
_WIN = {'k1': (240, GL + 330), 'k2': (240, GL + 330), 'k3': (640, GL + 330), 'k4': (640, GL + 330), 'k5': (1040, GL + 330), 'k6': (1040, GL + 330),
        'k7': (1040, GL + 330), 'ekking': (640, GL + 330)}
_HOVER = {'k1': (110, GL + 150), 'k2': (230, GL + 250), 'k3': (360, GL + 170), 'k4': (480, GL + 250), 'k5': (800, GL + 250), 'k6': (930, GL + 170),
          'k7': (1080, GL + 230), 'ekking': (700, GL + 300)}
CHOREO_CAP10_B = {
    0: [(0, 'set', 'keep'), (0, 'at', 'claw', 260, GL + 270), (0, 'at', 'piko', 290, GL + 180), (0, 'at', 'zuzu', 230, GL + 190),
        (0, 'attach', 'piko', 'claw', 30, -90), (0, 'attach', 'zuzu', 'claw', -30, -80), (0, 'pose', 'piko', 'dangle'), (0, 'pose', 'zuzu', 'dangle'),
        (0, 'at', 'pigking', 1000, GL + 84), (0, 'flip', 'pigking', -1),
        (0, 'at', 'cord', 640, 720), (0, 'attr', 'cord', 'sy', 0.0), (0, 'tw', 'cord', 'sy', 1.0, .9, 'in'),
        (0, 'at', 'bean', 640, 740), (0, 'pose', 'bean', 'fall'), (0, 'tw', 'bean', 'y', 372, .9, 'in'), (.95, 'pose', 'bean', 'idle'), (.95, 'hop', 'bean', 8, .3)],
    1: _h('bean', 10), 2: _h('piko', 10), 3: _h('bean', 10),
    4: [(0, 'hide', 'gw1'), (0, 'hide', 'gw2'), (0, 'hide', 'gw3'), (0, 'fx', 'glass', 240, GL + 330, 26), (0, 'fx', 'glass', 640, GL + 330, 26),
        (0, 'fx', 'glass', 1040, GL + 330, 26), (0, 'shake', 16, 1.2)]
       + [c for k in ('k1', 'k2', 'k3', 'k4', 'k5', 'k6', 'k7', 'ekking') for c in _arrive(k, _WIN[k][0], _WIN[k][1], _HOVER[k][0], _HOVER[k][1], .05 * len(k), .8, False)]
       + [(1.0, 'tw', 'claw', 'rot', 8, .2), (1.2, 'tw', 'claw', 'rot', -8, .2), (1.4, 'tw', 'claw', 'rot', 0, .1), (1.4, 'detach', 'piko'), (1.4, 'detach', 'zuzu'),
          (1.4, 'pose', 'piko', 'fall'), (1.4, 'pose', 'zuzu', 'fall'), (1.4, 'tw', 'piko', 'x', 600, .8, 'out'), (1.4, 'tw', 'zuzu', 'x', 690, .8, 'out'),
          (1.4, 'tw', 'piko', 'y', GL + 130, .8, 'in'), (1.4, 'tw', 'zuzu', 'y', GL + 134, .8, 'in'), (2.2, 'pose', 'piko', 'idle'), (2.2, 'pose', 'zuzu', 'idle'),
          (2.2, 'fx', 'feather', 640, GL + 130, 10), (1.4, 'tw', 'claw', 'y', GL + 900, 1.2, 'in')],
    5: [(0, 'pose', 'pigking', 'charge'), (0, 'hop', 'pigking', 14, .3)],
    6: _h('piko', 12) + _h('bean', 10),
    7: [],
}
_KEEPR = [(0, 'set', 'keepruin'), (0, 'at', 'bean', 130, GL + 45), (0, 'at', 'zuzu', 240, GL + 57), (0, 'at', 'piko', 350, GL + 60),
          (0, 'look', 'piko', 1, 0), (0, 'look', 'zuzu', 1, 0), (0, 'look', 'bean', 1, 0), (0, 'at', 'pigking', 960, GL + 312), (0, 'flip', 'pigking', -1)]
CHOREO_BOSS10_A = {
    0: list(_KEEPR), 1: [(0, 'fx', 'sparkle', 960, GL + 420, 10), (1.2, 'fx', 'sparkle', 940, GL + 430, 8)],
    2: [(0, 'pose', 'pigking', 'wave'), (0, 'hop', 'pigking', 8, .4), (2.2, 'pose', 'pigking', 'idle')], 3: _h('piko', 10),
    4: _h('pigking', 8), 5: _h('zuzu', 10), 6: _h('pigking', 8), 7: _h('bean', 10),
    8: [(0, 'pose', 'pigking', 'roar'), (0, 'shake', 14, 2.4), (0, 'fx', 'dust', 640, GL + 600, 20), (0, 'fx', 'dust', 960, GL + 400, 12), (2.6, 'pose', 'pigking', 'idle')],
}
CHOREO_BOSS10_B = {
    0: list(_KEEPR) + [(0, 'pose', 'pigking', 'roar'), (1.0, 'fx', 'glass', 960, GL + 400, 30), (1.0, 'fx', 'sparkle', 960, GL + 400, 20), (1.0, 'tw', 'pigking', 'crown', 0, .05),
                       (1.0, 'shake', 16, .9), (1.0, 'pose', 'pigking', 'slump'), (1.0, 'tw', 'pigking', 'x', 820, .9, 'out'), (1.0, 'tw', 'pigking', 'y', GL + 84, .9, 'in'),
                       (1.9, 'pose', 'pigking', 'dazed'), (1.9, 'fx', 'dust', 820, GL + 10, 14)],
    1: _h('pigking', 4),
    2: _arrive('ekking', 1500, GL + 350, 560, GL + 84, 0, 1.6),
    3: [(0, 'at', 'tp1', 1000, GL + 42), (0, 'pose', 'tp1', 'walk'), (0, 'move', 'tp1', 1500, GL + 42, 2.6, 'in'), (.3, 'at', 'tp2', 1100, GL + 42),
        (.3, 'pose', 'tp2', 'walk'), (.3, 'move', 'tp2', 1560, GL + 42, 2.6, 'in')]
       + [c for i, k in enumerate(KING) for c in _arrive(k, _WIN[k][0], 800, _HOVER[k][0], _HOVER[k][1], .15 * i, 1.0, False)]
       + [(1.3 + .1 * i, 'hop', k, 14, .35) for i, k in enumerate(KING)] + _h('piko', 14) + _h('zuzu', 14) + _h('bean', 12),
}
CHOREO_END10 = {
    0: [(0, 'set', 'ruins2'), (0, 'at', 'zuzu', 540, GL + 57), (0, 'at', 'bean', 640, GL + 45), (0, 'at', 'piko', 740, GL + 60),
        (0, 'look', 'zuzu', 1, 0), (0, 'look', 'bean', 1, 0), (0, 'at', 'ekking', 960, GL + 84), (0, 'flip', 'ekking', -1)],
    1: [c for i, k in enumerate(('k1', 'k3', 'k4', 'k5', 'k6', 'k7')) for c in _arrive(k, (-200 if i < 3 else 1500), GL + 400 + 40 * i,
                                                                                         (150 + 130 * i if i < 3 else 1130 - 130 * (i - 3)), GL + 80, .2 * i, 1.4)]
       + _arrive('vesper', -200, GL + 480, 400, GL + 120, .3, 1.5) + [(.31, 'attr', 'vesper', 'sx', .7), (.31, 'attr', 'vesper', 'sy', .7),
                                                                         (1.8, 'pose', 'ekking', 'spread'), (3.4, 'pose', 'ekking', 'idle')],
    2: _h('ekking'), 3: _h('bean', 10),
    4: [c for i in range(8) for c in ((.5 * i, 'at', 'g%d' % (i + 1), 120 + 140 * i, GL + 200), (.5 * i, 'fx', 'sparkle', 120 + 140 * i, GL + 200, 5),
                                       (.5 * i + .05, 'move', 'g%d' % (i + 1), 640, GL + 190, .9, 'inout'), (.5 * i + .95, 'hide', 'g%d' % (i + 1)),
                                       (.5 * i + .95, 'fx', 'sparkle', 640, GL + 190, 6))],
    5: _h('zuzu', 10), 6: _h('vesper', 6),
    7: [(0, 'pose', 'piko', 'flap'), (0, 'pose', 'zuzu', 'flap'), (0, 'pose', 'bean', 'flap'), (0, 'cam', 640, 520, 3.2),
        (0, 'tw', 'piko', 'y', GL + 700, 3.2, 'in'), (0, 'tw', 'zuzu', 'y', GL + 720, 3.2, 'in'), (0, 'tw', 'bean', 'y', GL + 690, 3.2, 'in'),
        (0, 'tw', 'piko', 'x', 680, 3.2), (0, 'tw', 'zuzu', 'x', 600, 3.2), (0, 'tw', 'bean', 'x', 640, 3.2)]
       + [(0, 'pose', 'ekking', 'fly'), (0, 'tw', 'ekking', 'y', GL + 800, 3.2, 'in')]
       + [c for i, k in enumerate(('k1', 'k3', 'k4', 'k5', 'k6', 'k7', 'vesper')) for c in ((0, 'pose', k, POSE_FLY[k]), (.1 * i, 'tw', k, 'y', GL + 760, 3.0, 'in'))],
    8: [],
}
CHOREO_EPI = {
    0: [(0, 'set', 'hilltop'), (0, 'hide', 'chunk'), (0, 'at', 'piko', 700, _g(52)), (0, 'at', 'zuzu', 600, _g(49)), (0, 'at', 'bean', 500, _g(39)),
        (0, 'look', 'piko', 1, 0), (0, 'look', 'zuzu', 1, 0), (0, 'look', 'bean', 1, 0)],
    1: [(0, 'hop', 'bean', 10, .3), (.6, 'hop', 'zuzu', 8, .3), (1.2, 'hop', 'piko', 10, .3)],
    2: _h('bean', 10), 3: _h('zuzu', 8), 4: _h('piko', 12) + [(0, 'look', 'piko', 1, .3)],
    5: _h('zuzu', 14) + _h('bean', 14),
    6: [(0, 'at', 'berry', -60, GY + 18), (0, 'tw', 'berry', 'x', 1100, 4.0, 'lin'), (0, 'tw', 'berry', 'rot', -1000, 4.0, 'lin'), (3.2, 'tw', 'berry', 'y', GY - 260, 1.4, 'in'),
        (0, 'pose', 'piko', 'run'), (0, 'tw', 'piko', 'x', 850, 1.5, 'in'), (1.5, 'pose', 'piko', 'idle'), (1.5, 'hop', 'piko', 16, .4), (1.5, 'fx', 'dust', 850, GY, 8),
        (.5, 'hop', 'zuzu', 12, .3), (.9, 'hop', 'bean', 12, .3), (1.3, 'hop', 'zuzu', 12, .3), (1.7, 'hop', 'bean', 12, .3), (2.1, 'hop', 'zuzu', 12, .3)],
    7: [], 8: [],
}

C.CHOREO.update({
    ('open8', 0): CHOREO_OPEN8, ('cap8', 0): CHOREO_CAP8_A, ('cap8', 1): CHOREO_CAP8_B, ('boss8', 0): CHOREO_BOSS8_A, ('boss8', 1): CHOREO_BOSS8_B, ('end8', 0): CHOREO_END8,
    ('open9', 0): CHOREO_OPEN9, ('cap9', 0): CHOREO_CAP9_A, ('cap9', 1): CHOREO_CAP9_B, ('boss9', 0): CHOREO_BOSS9_A, ('boss9', 1): CHOREO_BOSS9_B, ('end9', 0): CHOREO_END9,
    ('open10', 0): CHOREO_OPEN10, ('cap10', 0): CHOREO_CAP10_A, ('cap10', 1): CHOREO_CAP10_B, ('boss10', 0): CHOREO_BOSS10_A, ('boss10', 1): CHOREO_BOSS10_B,
    ('end10', 0): CHOREO_END10, ('epilogue', 0): CHOREO_EPI,
})
C.SETS.update(SETS8)
C.SPEAKERS.update({'DIVER PIG': 'dv1', 'PELICAN CAPTAIN': 'pelcap', 'ADMIRAL BRINE PIG': 'admiral', 'EAGLE KING': 'ekking', 'HAWK CAPTAIN': 'hawkc',
                   'TEMPEST MARSHAL': 'marshal', 'PIG KING': 'pigking', 'PIKO & ZUZU': 'piko', 'ZUZU & BEAN': 'zuzu'})

C.FACTORY.update({
    'dv1': lambda: DiverPig('dv1', 42, z=3), 'dv2': lambda: DiverPig('dv2', 42, z=3), 'dv3': lambda: DiverPig('dv3', 40, z=3),
    'pelcap': lambda: Pelican('pelcap', 62, True, z=6), 'admiral': lambda: AdmiralPig('admiral', 80, z=6),
    'ekking': lambda: Eagle('ekking', 84, True, z=7), 'e1': lambda: Eagle('e1', 60, z=6), 'e2': lambda: Eagle('e2', 60, z=6),
    'e3': lambda: Eagle('e3', 60, z=6), 'e4': lambda: Eagle('e4', 60, z=6),
    'hawkc': lambda: Hawk('hawkc', 84, z=8), 'tp1': lambda: TempestPig('tp1', 44, z=3), 'tp2': lambda: TempestPig('tp2', 42, z=3),
    'marshal': lambda: MarshalPig('marshal', 84, z=6), 'pigking': lambda: PigKing('pigking', 88, z=6), 'pk_s': lambda: PigKing('pk_s', 40, z=6),
    'k1': lambda: _finch('k1', 26, 3), 'k2': lambda: Bat('k2', 40, False, 3), 'k3': lambda: Heron('k3', 40, (.50, .58, .70), z=3),
    'k4': lambda: Heron('k4', 42, (.95, .95, .97), z=3, hat=False, crown=True), 'k5': lambda: Owl('k5', 42, False, 3),
    'k6': lambda: Phoenix('k6', 46, z=3), 'k7': lambda: Pelican('k7', 48, False, z=3),
})
_HEROES = ['piko', 'zuzu', 'bean']
_KR = list(KING)
C.CAST.update({
    ('open8', 0): ['piko', 'zuzu', 'dv1', 'dv2', 'dv3', 'pelcap'],
    ('cap8', 0): ['piko', 'zuzu', 'dv1', 'dv2', 'pelcap'], ('cap8', 1): ['piko', 'zuzu', 'pelcap'],
    ('boss8', 0): ['piko', 'zuzu', 'pelcap', 'admiral'], ('boss8', 1): ['piko', 'zuzu', 'pelcap', 'admiral'],
    ('end8', 0): ['piko', 'zuzu', 'pelcap', 'h2', 'h3'],
    ('open9', 0): _HEROES + ['ekking'], ('cap9', 0): _HEROES + ['ekking', 'tp1'], ('cap9', 1): ['bean', 'hawkc', 'hawk1', 'hawk2'],
    ('boss9', 0): _HEROES + ['marshal'], ('boss9', 1): _HEROES + ['marshal', 'ekking'],
    ('end9', 0): _HEROES + ['ekking', 'e1', 'e2', 'e3', 'e4'] + _KR,
    ('open10', 0): _HEROES + ['ekking', 'pk_s'] + _KR,
    ('cap10', 0): ['piko', 'zuzu', 'pigking'], ('cap10', 1): _HEROES + ['pigking', 'ekking'] + _KR,
    ('boss10', 0): _HEROES + ['pigking'], ('boss10', 1): _HEROES + ['pigking', 'ekking', 'tp1', 'tp2'] + _KR,
    ('end10', 0): _HEROES + ['ekking', 'vesper', 'k1', 'k3', 'k4', 'k5', 'k6', 'k7'],
    ('epilogue', 0): _HEROES + ['berry'],
})
