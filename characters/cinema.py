"""Lost Below the Hill - animated cutscenes: the birds (and pigs) ACT the story out.

A scene part that has a choreography (CHOREO) is played as a little film: a painted backdrop, actors drawn from Kivy shapes
(Piko, Zuzu, Bean, hawks, pigs) that run, leap, fall and react, effects (dust, leaves, feathers), a camera that shakes and
pans.  The script's beats still drive the pace: when a beat starts, its cues start too; the dialogue shows as speech bubbles
over the speaking actor (story.py).

Coordinates are the game's 1280x720 screen.  Everything is made of instructions that are created once and then only have their
numbers changed each frame (Translate / Rotate / Scale / Color alpha), like the game's own bird views.

    stage = make_stage('open1')            # None if that scene part has no choreography yet
    cue_end = stage.start_beat(i, beat)    # fire the cues of beat i, returns how long they take (seconds)
    stage.tick(dt)                         # every frame
    stage.world                            # the InstructionGroup to add to the canvas
"""
import math
import random

from kivy.graphics import (Color, Ellipse, InstructionGroup, Line, PopMatrix, PushMatrix, Quad, Rectangle, Rotate, Scale,
                           Translate, Triangle)

W, H = 1280, 720


# ================================================================================================ small tools
def ease(name):
    return {
        'lin': lambda k: k,
        'in': lambda k: k * k,
        'out': lambda k: 1 - (1 - k) * (1 - k),
        'inout': lambda k: 3 * k * k - 2 * k * k * k,
    }[name]


class Node:
    """An InstructionGroup with helpers.  Every Color it makes is remembered, so the whole node can be faded."""
    def __init__(self):
        self.g = InstructionGroup()
        self.cols = []

    def col(self, c, a=1.0, track=True):
        k = Color(c[0], c[1], c[2], a)
        self.g.add(k)
        if track:
            self.cols.append((k, a))
        return k

    def alpha(self, v):
        for k, a in self.cols:
            k.a = a * v

    def push(self):
        self.g.add(PushMatrix())

    def pop(self):
        self.g.add(PopMatrix())

    def tr(self, x=0.0, y=0.0):
        t = Translate(x, y)
        self.g.add(t)
        return t

    def rot(self, a=0.0):
        r = Rotate(angle=a, origin=(0, 0))
        self.g.add(r)
        return r

    def scl(self, sx=1.0, sy=1.0):
        s = Scale(sx, sy, 1)
        self.g.add(s)
        return s

    def ell(self, cx, cy, w, h):
        self.g.add(Ellipse(pos=(cx - w / 2.0, cy - h / 2.0), size=(w, h)))

    def rect(self, x, y, w, h):
        self.g.add(Rectangle(pos=(x, y), size=(w, h)))

    def tri(self, x1, y1, x2, y2, x3, y3):
        self.g.add(Triangle(points=[x1, y1, x2, y2, x3, y3]))

    def quad(self, *p):
        self.g.add(Quad(points=list(p)))

    def line(self, pts, width=2):
        self.g.add(Line(points=list(pts), width=width))


class Vars:
    """Free numbers of a set that cues can tween (e.g. how cracked the ground is)."""
    pass


class Tween:
    def __init__(self, obj, attr, to, dur, ez='inout', delay=0.0):
        self.obj, self.attr, self.to, self.dur, self.ez, self.delay = obj, attr, float(to), max(1e-4, dur), ease(ez), delay
        self.frm, self.t = None, 0.0

    def step(self, dt):
        if self.delay > 0:
            self.delay -= dt
            return False
        if self.frm is None:
            self.frm = float(getattr(self.obj, self.attr))
        self.t += dt
        k = min(1.0, self.t / self.dur)
        setattr(self.obj, self.attr, self.frm + (self.to - self.frm) * self.ez(k))
        return k >= 1.0


# ================================================================================================ actors
class Actor:
    """Anything that stands on the stage.  x, y = position of its centre; ox, oy = hop offsets; rot, sx, sy, alpha, flip."""
    layer = 'actor'

    def __init__(self, name, r=40.0, z=0):
        self.name, self.r, self.z = name, r, z
        self.x = self.y = self.ox = self.oy = 0.0
        self.rot, self.sx, self.sy, self.alpha, self.flip = 0.0, 1.0, 1.0, 1.0, 1
        self.pose, self.talking, self.look = 'idle', False, (0.0, 0.0)
        self.parent, self.pdx, self.pdy = None, 0.0, 0.0
        self.ay = self.arot = 0.0
        self.asy = 1.0
        self.t0 = (sum(ord(c) * (i + 3) for i, c in enumerate(name)) % 97) / 16.0
        self.shown, self._la = False, 1.0
        self.node = Node()
        self.build(self.node)

    def reset(self):
        self.x = self.y = self.ox = self.oy = 0.0
        self.rot, self.sx, self.sy, self.alpha, self.flip = 0.0, 1.0, 1.0, 1.0, 1
        self.pose, self.talking, self.look, self.parent = 'idle', False, (0.0, 0.0), None

    def frame(self, n):
        n.push()
        self.T, self.R, self.S = n.tr(), n.rot(), n.scl()

    def pos(self):
        if self.parent is not None:
            px, py = self.parent.pos()
            return px + self.pdx + self.ox, py + self.pdy + self.oy + self.ay       # an attached actor can still hop and bob
        return self.x + self.ox, self.y + self.oy + self.ay

    def build(self, n):
        pass

    def animate(self, t):
        pass

    def update(self, t, dt):
        self.ay, self.arot, self.asy = 0.0, 0.0, 1.0
        self.animate(t + self.t0)
        x, y = self.pos()
        self.T.xy = (x, y)
        self.R.angle = self.rot + self.arot
        self.S.xyz = (self.sx * self.flip, self.sy * self.asy, 1)
        if self.alpha != self._la:                              # fading is rare: don't touch ~40 colours every frame
            self._la = self.alpha
            self.node.alpha(self.alpha)


class Prop(Actor):
    """A piece of scenery or an object with its own look: build(node, prop) draws it around (0, 0)."""
    def __init__(self, name, build_fn, layer='bg', update_fn=None, z=0, **attrs):
        self._fn, self._up = build_fn, update_fn
        self.layer = layer
        self.crack = 0.0
        for k, v in attrs.items():                       # parameters the drawing needs (e.g. a tower's height)
            setattr(self, k, v)
        super().__init__(name, 0, z)

    def build(self, n):
        self.frame(n)
        self._fn(n, self)
        n.pop()

    def animate(self, t):
        if self._up:
            self._up(self, t)


ORANGE, DARK, WHITE = (1.0, .62, .15), (.10, .08, .10), (1, 1, 1)


class Chick(Actor):
    """Piko, Zuzu, Bean.  Faces right; flip = -1 faces left.  Poses: idle run fall scream reach grab sit crack ..."""
    tint = 0.0
    tint_rgb = (.45, .70, 1.0)

    def __init__(self, name, r, body, belly, accent, extra=None, z=0):
        self.cols, self.extra = (body, belly, accent), extra
        super().__init__(name, r, z)

    def wing(self, n, side, col):
        r = self.r
        n.push()
        n.tr(side * r * .5 + r * .08, -r * .02)
        w = n.rot(0)
        n.col(col)
        n.ell(0, -r * .36, r * .56, r * .98)
        n.pop()
        return w

    def build(self, n):
        r = self.r
        body, belly, acc = self.cols
        dark = (body[0] * .72, body[1] * .72, body[2] * .72)
        self.frame(n)
        self.feet = []
        for sd in (-1, 1):
            n.push()
            self.feet.append((n.tr(sd * r * .3, -r * .92), sd))
            n.col(ORANGE)
            n.ell(r * .1, -r * .05, r * .52, r * .2)
            n.pop()
        n.col(acc)
        n.tri(-r * .8, r * .05, -r * 1.5, r * .6, -r * .75, r * .42)               # tail feathers
        n.tri(-r * .85, -r * .05, -r * 1.45, r * .15, -r * .8, r * .3)
        self.wl = self.wing(n, -1, dark)                                          # back wing
        n.col(body)
        n.ell(0, 0, 2 * r, 1.88 * r)
        n.col(belly)
        n.ell(r * .14, -r * .2, r * 1.22, r * 1.0)
        self.tint_c = n.col((.45, .70, 1.0), 0.0, track=False)                     # goes blue with cold ('tint' 0-1)
        n.ell(0, 0, 2 * r, 1.88 * r)
        n.col(acc)                                                                # head tuft
        for dx in (-.2, 0.02, .24):
            n.tri(r * (dx - .12), r * .84, r * dx, r * (1.36 - abs(dx) * .8), r * (dx + .12), r * .84)
        if self.extra == 'band':                                                  # Zuzu: a green headband
            n.col((.25, .70, .35))
            n.quad(-r * .3, r * .62, r * .95, r * .5, r * .95, r * .36, -r * .3, r * .5)
            n.tri(-r * .3, r * .6, -r * .9, r * .75, -r * .55, r * .38)
        if self.extra == 'cap':                                                   # Bean: a tiny blue cap (hawk academy)
            n.col((.25, .45, .85))
            n.ell(r * .2, r * .86, r * 1.1, r * .55)
            n.rect(r * .2, r * .78, r * .62, r * .1)
        self.eyes = []
        for ex in (.2, .64):
            n.push()
            n.tr(r * ex, r * .28)
            es = n.scl(1, 1)
            n.col(WHITE)
            n.ell(0, 0, r * .44, r * .52)
            n.push()
            pt = n.tr(r * .04, 0)
            n.col(DARK)
            n.ell(0, 0, r * .23, r * .3)
            n.col(WHITE, .9)
            n.ell(r * .04, r * .07, r * .08, r * .08)
            n.pop()
            n.pop()
            self.eyes.append((es, pt))
        self.brow = n.col((.25, .08, .06), 0.0, track=False)                       # angry brows, shown by 'crack'
        n.line([-r * .02, r * .68, r * .4, r * .5], max(3, r * .09))
        n.line([r * .46, r * .5, r * .9, r * .7], max(3, r * .09))
        n.col((1, .5, .5), .55)
        n.ell(r * .42, -r * .08, r * .3, r * .2)                                  # cheek
        n.col(ORANGE)                                                             # beak
        n.tri(r * .82, r * .17, r * 1.3, -r * .03, r * .82, -r * .04)
        n.push()
        n.tr(r * .84, -r * .04)
        self.mouth = n.rot(0)
        n.col((.95, .5, .1))
        n.tri(0, 0, r * .42, 0, 0, -r * .19)
        n.pop()
        self.wr = self.wing(n, 1, body)                                           # front wing
        n.pop()

    def animate(self, t):
        r, p = self.r, self.pose
        bob, w, w2, fs, m, es, tilt, brow = 0.0, 6 + 3 * math.sin(t * 2), None, 0.0, 0.0, 1.0, 0.0, 0.0
        self.asy = 1 + .016 * math.sin(t * 2.3)
        if p == 'run':
            k = math.sin(t * 14)
            bob, fs, w, tilt, self.asy = abs(k) * r * .2, k, 28 + 24 * math.sin(t * 14 + 1), -9, 1.0
        elif p == 'fall':
            w, m, es, tilt = 78 + 18 * math.sin(t * 20), .55, 1.22, 10 * math.sin(t * 5)
        elif p == 'scream':
            w, m, es, tilt = 85 + 10 * math.sin(t * 26), 1.0, 1.3, 7 * math.sin(t * 17)
        elif p == 'reach':
            w, w2, m, tilt = 18, 108, .35, -6
        elif p == 'grab':
            w, m, tilt = 72, .2, -12
        elif p == 'sit':
            bob, self.asy, w = -r * .17, .9, 10
        elif p == 'crack':
            w, brow, m = 46 + 30 * math.sin(t * 11), 1.0, .15
        elif p == 'walk':
            k = math.sin(t * 8)
            bob, fs, w, tilt, self.asy = abs(k) * r * .07, k, 14 + 10 * math.sin(t * 8 + 1), -3, 1.0
        elif p == 'shiver':                                     # freezing: chattering beak, shaking all over
            w, es, tilt, bob, m = 30, .7, 3 * math.sin(t * 38), 1.2 * math.sin(t * 38), .2 + .2 * abs(math.sin(t * 30))
        elif p == 'bow':                                        # a polite bow
            w, tilt, bob, m = 8, -34, -r * .08, 0
        elif p == 'freeze':                                     # frozen with fright
            w, es, m, tilt = 70, 1.3, .1, 0
        elif p == 'sing':                                       # eyes shut, beak wide, swaying
            w, es, m, tilt, bob = 14, .08, .7 + .25 * math.sin(t * 5), 6 * math.sin(t * 2.2), 2 * math.sin(t * 4.4)
        elif p == 'dizzy':                                      # woozy from the sleepy spores
            w, es, tilt, m = 20 + 8 * math.sin(t * 4), .55, 15 * math.sin(t * 3.4), .15
        elif p == 'yawn':
            w, es, m, tilt = 10, .35, .95, 3 * math.sin(t * 2)
        elif p == 'sleep':
            w, es, tilt, bob = 6, .08, 4 * math.sin(t * 1.3), 2 * math.sin(t * 1.3)
        elif p == 'flap':                                       # a finch in the air
            w, tilt, m = 62 + 40 * math.sin(t * 26), 8 * math.sin(t * 9), .45
        elif p == 'dangle':                                     # hanging in a net: wings flail, legs kick
            w, es, tilt, fs, m = 42 + 30 * math.sin(t * 3.2), 1.1, 6 * math.sin(t * 1.7), math.sin(t * 6), .25
        elif p == 'sling':                                      # Zuzu aims a slingshot: one wing pulled back, brows set
            w, w2, brow, tilt, m = 12, -52 + 7 * math.sin(t * 22), 1.0, -4, 0.0
        if self.talking:
            m = max(m, .5 + .5 * math.sin(t * 16))
        if (t % 3.7) < .12:
            es *= .1
        self.ay, self.arot = bob, tilt
        self.wr.angle = w if w2 is None else w2
        self.wl.angle = -w
        self.tint_c.a = self.tint * self.alpha
        self.tint_c.rgb = self.tint_rgb
        for ft, sd in self.feet:
            lift = max(0.0, fs * sd) * r * .3
            ft.xy = (sd * r * .3 + fs * sd * r * .12, -r * .92 + lift)
        self.mouth.angle = -m * 40
        lx, ly = self.look
        for e, pt in self.eyes:
            e.xyz = (1, es, 1)
            pt.xy = (r * (.04 + .08 * lx), r * .06 * ly)
        self.brow.a = brow * self.alpha


class Hawk(Actor):
    """A Hawk Patrol bird: big wings, hooked beak, grey helmet.  Poses: fly (flapping), glide."""
    def build(self, n):
        r = self.r
        self.frame(n)
        n.col((.32, .21, .14))
        n.tri(-r * .9, r * .05, -r * 1.85, r * .35, -r * 1.7, -r * .3)             # tail
        self.wb = self.wing(n, (.26, .17, .11))
        n.col((.38, .26, .17))
        n.ell(0, 0, r * 2.0, r * 1.0)                                              # body
        n.col((.88, .78, .62))
        n.ell(r * .15, -r * .12, r * 1.4, r * .65)
        n.col((.38, .26, .17))
        n.ell(r * .8, r * .38, r * .72, r * .68)                                   # head
        n.col((.55, .58, .64))
        n.ell(r * .78, r * .6, r * .74, r * .4)                                    # helmet
        n.col((.95, .8, .2))
        n.tri(r * 1.08, r * .45, r * 1.5, r * .3, r * 1.15, r * .2)                # hooked beak
        n.tri(r * 1.3, r * .33, r * 1.5, r * .3, r * 1.36, r * .12)
        n.col((1, .9, .3))
        n.ell(r * .98, r * .42, r * .26, r * .22)
        n.col(DARK)
        n.ell(r * 1.02, r * .42, r * .1, r * .16)
        n.line([r * .85, r * .6, r * 1.15, r * .5], 4)                             # fierce brow
        n.col((1, .62, .15))
        for dx in (-.2, .2):                                                        # talons
            n.push()
            n.tr(dx * r, -r * .5)
            n.rect(-r * .05, -r * .3, r * .1, r * .3)
            n.tri(-r * .15, -r * .3, r * .15, -r * .3, 0, -r * .5)
            n.pop()
        self.wf = self.wing(n, (.45, .31, .2))
        n.pop()

    def wing(self, n, col):
        r = self.r
        n.push()
        n.tr(-r * .05, r * .3)
        w = n.rot(0)
        n.col(col)
        n.ell(-r * .1, r * .85, r * .85, r * 1.75)
        for k in range(4):
            n.tri(-r * (.45 - .22 * k), r * 1.65, -r * (.2 - .22 * k), r * 1.95, -r * (.0 - .22 * k), r * 1.6)
        n.pop()
        return w

    def animate(self, t):
        fl = math.sin(t * 9)
        self.wf.angle = 35 * fl - 25
        self.wb.angle = 30 * math.sin(t * 9 + .5) - 35
        self.ay = 5 * math.sin(t * 4.5)
        self.arot = -6 + 3 * fl


class Pig(Actor):
    """A Moss Pig.  Poses: idle, wave, charge, snort."""
    def build(self, n):
        r = self.r
        g, g2 = (.43, .74, .27), (.62, .88, .45)
        self.frame(n)
        n.col((g[0] * .75, g[1] * .75, g[2] * .75))
        n.tri(-r * .8, r * .4, -r * .55, r * 1.25, -r * .1, r * .75)
        n.tri(r * .8, r * .4, r * .55, r * 1.25, r * .1, r * .75)
        n.col(g)
        n.ell(0, 0, 2 * r, 1.9 * r)
        n.col((.2, .45, .17))                                                        # moss on his back and head
        for dx, dy, s in ((-.55, .7, .5), (-.1, .85, .6), (.45, .72, .42), (-.85, .2, .4)):
            n.ell(r * dx, r * dy, r * s, r * s * .6)
        n.col((.15, .35, .12))
        n.ell(-r * .3, r * .95, r * .3, r * .2)
        for ex in (-.34, .34):
            n.col(WHITE)
            n.ell(r * ex, r * .22, r * .4, r * .45)
            n.col(DARK)
            n.ell(r * (ex + .05), r * .2, r * .2, r * .26)
        n.col(DARK)
        n.line([-r * .6, r * .52, -r * .12, r * .42], 3)
        n.line([r * .12, r * .42, r * .6, r * .52], 3)
        n.push()
        self.snout = n.tr(0, -r * .28)
        self.snout_s = n.scl(1, 1)
        n.col(g2)
        n.ell(0, 0, r * .84, r * .56)
        n.col((.2, .32, .15))
        n.ell(-r * .15, 0, r * .12, r * .2)
        n.ell(r * .15, 0, r * .12, r * .2)
        n.pop()
        n.col((.95, .95, .85))
        n.tri(-r * .3, -r * .5, -r * .22, -r * .5, -r * .26, -r * .72)             # little tusks
        n.tri(r * .3, -r * .5, r * .22, -r * .5, r * .26, -r * .72)
        n.push()                                                                    # the waving arm
        n.tr(r * .82, -r * .1)
        self.arm = n.rot(0)
        n.col(g)
        n.ell(0, -r * .28, r * .42, r * .8)
        n.pop()
        self.extras(n)
        n.pop()

    def extras(self, n):
        pass

    def animate(self, t):
        p, r = self.pose, self.r
        arm, bob, sn = 6.0, 0.0, 1.0
        if p == 'wave':
            arm, bob = 155 + 22 * math.sin(t * 9), 2 * math.sin(t * 5)
        elif p == 'charge':
            arm, bob, self.arot = 40 + 30 * math.sin(t * 12), abs(math.sin(t * 9)) * r * .18, -8
        elif p == 'snort':
            sn = 1 + .35 * abs(math.sin(t * 7))
        elif p == 'walk':
            arm, bob, self.arot = 20 + 16 * math.sin(t * 6), abs(math.sin(t * 6)) * r * .09, -3
        elif p == 'dazed':
            arm, bob, self.arot, self.asy = 30 + 20 * math.sin(t * 5), 0.0, 12 * math.sin(t * 4), .88
        else:
            bob = 1.5 * math.sin(t * 2.4)
        self.ay = bob
        self.arm.angle = arm
        self.snout_s.xyz = (sn, sn, 1)


class BossPig(Pig):
    """Mudlog Pig: a huge pig in a bark crown, chewing a root, caked in mud.  Poses: chew (default), stomp, slump."""
    def extras(self, n):
        r = self.r
        n.col((.34, .24, .14), .75)                                  # mud streaks
        for dx, dy, w, h in ((-.5, -.3, .5, .3), (.45, -.45, .4, .28), (-.1, -.65, .6, .24), (.62, .15, .3, .4)):
            n.ell(r * dx, r * dy, r * w, r * h)
        n.col((.40, .27, .15))                                       # the bark crown
        for i in range(5):
            x = (-.52 + .26 * i) * r
            n.tri(x - r * .13, r * .78, x, r * (1.42 - .1 * abs(i - 2)), x + r * .13, r * .78)
        n.col((.28, .52, .20))
        for i in (0, 2, 4):
            n.ell((-.52 + .26 * i) * r, r * .86, r * .22, r * .12)
        n.push()                                                     # the root he chews
        n.tr(r * .12, -r * .46)
        self.root = n.rot(0)
        n.col((.55, .38, .20))
        n.rect(-r * .04, -r * .05, r * .9, r * .1)
        n.col((.72, .52, .30))
        n.ell(r * .88, 0, r * .12, r * .14)
        n.pop()

    def animate(self, t):
        Pig.animate(self, t)
        if self.pose == 'chew':
            self.root.angle = 9 * math.sin(t * 8)
            k = 1 + .10 * abs(math.sin(t * 8))
            self.snout_s.xyz = (k, k, 1)
        elif self.pose == 'slump':
            self.asy, self.arot, self.ay = .8, -9, -self.r * .1
            self.root.angle = -25


class SporePig(Pig):
    """A Spore Pig: a Moss Pig in a red-and-white mushroom helmet."""
    def extras(self, n):
        r = self.r
        n.col((.82, .16, .18))
        n.ell(0, r * .95, r * 1.65, r * .78)
        n.col((.55, .08, .12))
        n.rect(-r * .85, r * .62, r * 1.7, r * .12)
        n.col((1, .96, .9))
        for dx, dy, sz in ((-.5, 1.02, .2), (-.05, 1.22, .24), (.42, 1.0, .18), (.1, .88, .12)):
            n.ell(r * dx, r * dy, r * sz, r * sz * .8)


class SporeLord(Pig):
    """Sporelord Pig: floats on a bouncy cap wearing a cloud of purple spores like a cape.  Poses: float (default), slump."""
    def extras(self, n):
        r = self.r
        self.cape = []
        for dx, dy, w, h, a in ((-1.05, .1, 1.4, 1.5, .45), (-.85, -.35, 1.2, 1.0, .5), (.95, .05, 1.2, 1.3, .4), (-.2, 1.05, 1.5, .8, .4)):
            c = n.col((.62, .36, .86), a, track=False)
            self.cape.append((c, a))
            n.ell(r * dx, r * dy, r * w, r * h)
        n.col((.88, .80, .96))                                      # a pale mushroom crown
        n.ell(0, r * 1.0, r * 1.2, r * .55)
        n.col((.62, .36, .86))
        for dx in (-.35, 0, .38):
            n.ell(r * dx, r * 1.06, r * .2, r * .16)
        n.col((.95, .85, 1.0), .9)
        n.ell(-r * .34, r * .22, r * .12, r * .12)
        n.ell(r * .34, r * .22, r * .12, r * .12)

    capea = 1.0

    def animate(self, t):
        Pig.animate(self, t)
        for c, a in self.cape:
            c.a = a * self.capea * (.85 + .15 * math.sin(t * 2.4))
        if self.pose == 'slump':
            self.asy, self.arot, self.ay = .8, -8, -self.r * .1
        else:
            self.ay = 12 * math.sin(t * 2.0)


class Bat(Actor):
    """A bat, seen from the front.  Poses: hang (wings wrapped round him, use rot=180 to hang from the ceiling), idle, spread, fly.
    queen=True: Queen Vesper - bigger, darker, glowing eyes, a tiny gold crown."""
    def __init__(self, name, r=22, queen=False, z=5):
        self.queen = queen
        super().__init__(name, r, z)

    def wing(self, n, side):
        r = self.r
        n.push()
        n.tr(side * r * .55, r * .45)
        w = n.rot(0)
        n.col((.24, .15, .36) if self.queen else (.30, .20, .44))
        n.ell(side * r * 1.1, -r * .1, r * 2.1, r * 1.2)
        for k in range(4):
            n.tri(side * r * (.25 + .5 * k), -r * .5, side * r * (.5 + .5 * k), -r * .5, side * r * (.375 + .5 * k), -r * .95)
        n.col((.46, .30, .62), .9)
        n.ell(side * r * 1.1, -r * .1, r * 1.6, r * .7)
        n.pop()
        return w

    def build(self, n):
        r = self.r
        body = (.30, .18, .46) if self.queen else (.38, .26, .54)
        self.frame(n)
        self.wl, self.wr = self.wing(n, -1), self.wing(n, 1)
        n.col(body)
        n.ell(0, 0, r * 1.5, r * 1.9)
        n.col((.84, .74, .94), .55)
        n.ell(0, -r * .2, r * .9, r * 1.1)
        n.col(body)
        n.ell(0, r * .95, r * 1.5, r * 1.3)
        n.tri(-r * .78, r * 1.3, -r * .5, r * 2.15, -r * .1, r * 1.5)
        n.tri(r * .78, r * 1.3, r * .5, r * 2.15, r * .1, r * 1.5)
        n.col((.84, .6, .8))
        n.tri(-r * .6, r * 1.4, -r * .5, r * 1.9, -r * .28, r * 1.5)
        n.tri(r * .6, r * 1.4, r * .5, r * 1.9, r * .28, r * 1.5)
        for ex in (-.32, .32):
            if self.queen:
                n.col((1, .95, .5), .35)
                n.ell(r * ex, r * 1.02, r * .62, r * .62)
                n.col((1, .97, .62))
            else:
                n.col(WHITE)
            n.ell(r * ex, r * 1.02, r * .38, r * .42)
            n.col(DARK)
            n.ell(r * ex, r * 1.0, r * .16, r * .24)
        n.col((.95, .6, .75))
        n.tri(-r * .1, r * .72, r * .1, r * .72, 0, r * .56)
        n.col(WHITE)
        n.tri(-r * .16, r * .56, -r * .06, r * .56, -r * .11, r * .4)
        n.tri(r * .16, r * .56, r * .06, r * .56, r * .11, r * .4)
        if self.queen:
            n.col((1, .85, .3))
            for dx in (-.28, 0, .28):
                n.tri(r * (dx - .12), r * 1.5, r * dx, r * (1.85 - abs(dx) * .6), r * (dx + .12), r * 1.5)
        n.pop()

    def animate(self, t):
        p = self.pose
        a, self.ay, self.arot = -80, 0.0, 0.0
        if p == 'hang':
            a, self.arot = -84, 3 * math.sin(t * 1.4 + self.t0)
        elif p == 'spread':
            a, self.ay = 22 + 6 * math.sin(t * 2.4), 3 * math.sin(t * 2)
        elif p == 'fly':
            a, self.ay = 28 + 38 * math.sin(t * 10), 6 * math.sin(t * 5)
        else:
            a = -62 + 4 * math.sin(t * 1.6)
        self.wr.angle, self.wl.angle = a, -a


class CrystalPig(Pig):
    """A Crystal Pig: a pig in a helmet of ice-blue shards."""
    def extras(self, n):
        r = self.r
        n.col((.62, .88, 1.0), .95)
        for dx, h in ((-.7, .9), (-.35, 1.25), (0, 1.5), (.35, 1.2), (.7, .85)):
            n.tri(r * (dx - .14), r * .72, r * dx, r * (.72 + h * .75), r * (dx + .14), r * .72)
        n.col((.85, .97, 1.0), .8)
        n.tri(-r * .95, r * .1, -r * 1.2, r * .5, -r * .8, r * .45)
        n.tri(r * .95, r * .1, r * 1.2, r * .5, r * .8, r * .45)


class PrismPig(Pig):
    """Prism Pig: a crown of glass in all the colours of light, and a halo of bent light.  (Used three times: the real one and two images.)"""
    def extras(self, n):
        r = self.r
        n.col((1, 1, 1), .18)
        n.ell(0, r * .2, r * 2.7, r * 2.7)
        for k, c in enumerate(((1, .35, .35), (1, .7, .3), (1, 1, .4), (.4, 1, .5), (.4, .8, 1), (.7, .5, 1))):
            dx = -.75 + .3 * k
            n.col(c, .9)
            n.tri(r * (dx - .15), r * .78, r * dx, r * (1.5 - .12 * abs(k - 2.5)), r * (dx + .15), r * .78)
        n.col((1, 1, 1), .5)
        n.ell(-r * .5, r * .55, r * .3, r * .15)


class Heron(Actor):
    """Captain Heron: a tall grey-blue wader in a straw hat.  Faces right.  Poses: stand (default), pole (punting a skiff), laugh."""
    def __init__(self, name, r=46, body=(.50, .58, .70), z=5, hat=True, crown=False):
        self.body, self.hat, self.crown = body, hat, crown
        super().__init__(name, r, z)

    def build(self, n):
        r, c = self.r, self.body
        dk = (c[0] * .7, c[1] * .7, c[2] * .75)
        self.frame(n)
        self.legs = []
        for sx in (-.28, .28):                                              # long thin legs
            n.push()
            lg = n.tr(r * sx, -r * .5)
            n.col((.85, .62, .25))
            n.rect(-3, -r * .85, 6, r * .85)
            n.tri(-r * .3, -r * .85, r * .3, -r * .85, r * .12, -r * .72)
            n.pop()
            self.legs.append((lg, sx))
        n.push()                                                            # the punting pole
        self.pole_t = n.tr(r * .5, r * .1)
        self.pole = n.rot(-55)
        self.pole_c = n.col((.45, .30, .16), 0.0, track=False)
        n.rect(-3, -r * 3.0, 6, r * 3.2)
        n.pop()
        n.col(dk)
        n.tri(-r * .75, r * .15, -r * 1.5, r * .55, -r * .6, r * .5)         # tail
        n.col(c)
        n.ell(0, 0, r * 1.7, r * 1.15)
        n.col(dk)
        n.ell(-r * .1, 0, r * 1.2, r * .75)                                  # folded wing
        n.col((.88, .92, .96))
        n.ell(r * .55, -r * .1, r * .7, r * .6)                              # chest
        n.col(c)
        n.line([r * .6, r * .3, r * .95, r * 1.0, r * .6, r * 1.7, r * 1.0, r * 2.2], max(5, r * .26))      # the S-curved neck
        n.ell(r * 1.05, r * 2.3, r * .62, r * .48)                           # head
        n.col((.97, .82, .25))
        n.tri(r * 1.3, r * 2.42, r * 2.25, r * 2.25, r * 1.3, r * 2.18)       # the long beak
        n.col(WHITE)
        n.ell(r * 1.12, r * 2.36, r * .2, r * .2)
        n.col(DARK)
        n.ell(r * 1.15, r * 2.35, r * .1, r * .1)
        if self.hat:
            n.col((.90, .75, .38))                                           # straw hat
            n.ell(r * 1.05, r * 2.62, r * 1.3, r * .26)
            n.ell(r * 1.05, r * 2.74, r * .66, r * .42)
            n.col((.75, .22, .2))
            n.rect(r * .75, r * 2.66, r * .6, r * .08)
        if self.crown:                                                       # the crane's red crown and black wing tips
            n.col((.85, .12, .14))
            n.ell(r * .98, r * 2.52, r * .46, r * .22)
            n.col((.12, .12, .16))
            n.tri(-r * .75, r * .15, -r * 1.5, r * .55, -r * .6, r * .5)
            n.tri(-r * .6, -r * .1, -r * 1.35, r * .1, -r * .55, r * .25)
        n.pop()

    def animate(self, t):
        p, r = self.pose, self.r
        self.ay, self.arot = 2 * math.sin(t * 1.6), 0.0
        self.pole_c.a = 1.0 * self.alpha if p == 'pole' else 0.0
        if p == 'pole':
            self.pole.angle = -62 + 14 * math.sin(t * 1.5)
            self.arot = -2 * math.sin(t * 1.5)
        elif p == 'laugh':
            self.ay, self.arot = 5 * abs(math.sin(t * 9)), 5 * math.sin(t * 9)
        elif p == 'bow':
            self.ay, self.arot = -r * .15, -24
        elif p == 'strike':
            self.arot = -18
        for lg, sx in self.legs:
            lg.xy = (r * sx, -r * .5)


class BogPig(Pig):
    """A Bog Pig: a Moss Pig in a reed hat, streaked with swamp slime."""
    def extras(self, n):
        r = self.r
        n.col((.62, .56, .26))
        n.tri(-r * .95, r * .78, r * .95, r * .78, 0, r * 1.75)
        n.col((.46, .40, .16))
        n.rect(-r * 1.1, r * .72, r * 2.2, r * .1)
        n.col((.28, .46, .16), .8)
        for dx, dy, w, h in ((-.5, -.3, .5, .3), (.4, -.5, .45, .3), (.1, .1, .3, .5)):
            n.ell(r * dx, r * dy, r * w, r * h)


class BogmirePig(Pig):
    """Bogmire Pig: a bloated pig in a giant barrel, belching green gas.  Poses: idle, belch."""
    def extras(self, n):
        r = self.r
        n.col((.40, .60, .18), .30)
        for dx, dy, w, h in ((-.9, .8, 1.2, 1.0), (.95, .9, 1.1, 1.0), (0, 1.5, 1.6, .8)):
            n.ell(r * dx, r * dy, r * w, r * h)
        n.col((.42, .28, .15))                                              # the barrel
        n.rect(-r * 1.25, -r * 1.2, r * 2.5, r * 1.2)
        n.col((.30, .20, .10))
        n.rect(-r * 1.25, -r * 1.0, r * 2.5, r * .1)
        n.rect(-r * 1.25, -r * .55, r * 2.5, r * .1)
        n.rect(-r * 1.25, -r * .12, r * 2.5, r * .1)
        n.col((.55, .40, .24))
        n.rect(-r * 1.0, -r * 1.2, r * .12, r * 1.2)
        n.rect(r * .3, -r * 1.2, r * .12, r * 1.2)
        n.col((.46, .82, .22), .9)                                          # a greenish glow from his mouth
        n.ell(0, -r * .1, r * .55, r * .3)

    def animate(self, t):
        Pig.animate(self, t)
        self.ay = 5 * math.sin(t * 1.8)
        if self.pose == 'belch':
            k = 1 + .25 * abs(math.sin(t * 6))
            self.snout_s.xyz = (k, k, 1)


class NinjaPig(Pig):
    """A Ninja Pig: a pig in a black face-cloth and headband, in dark clothes."""
    def extras(self, n):
        r = self.r
        n.col((.07, .07, .12))
        n.ell(0, -r * .62, r * 1.7, r * .8)
        n.ell(0, -r * .3, r * 1.0, r * .52)
        n.rect(-r * .98, r * .46, r * 1.96, r * .24)
        n.col((.85, .15, .15))
        n.rect(r * .6, r * .46, r * .3, r * .24)
        n.tri(r * .9, r * .5, r * 1.5, r * .8, r * 1.0, r * .35)
        n.tri(r * .9, r * .46, r * 1.45, r * .2, r * 1.0, r * .35)


class ShogunPig(Pig):
    """Shadow Shogun Pig: black mask, dark armour, a horned helmet.  'crackv' (0-1) shows the crack in his mask."""
    crackv = 0.0

    def extras(self, n):
        r = self.r
        n.col((.10, .10, .15))
        n.ell(0, -r * .55, r * 1.9, r * .95)
        n.col((.28, .28, .38))
        for dx in (-.55, 0, .55):
            n.rect(r * dx - r * .12, -r * .9, r * .24, r * .5)
        n.col((.06, .06, .10))
        n.ell(0, -r * .28, r * 1.15, r * .62)                                  # the mask
        n.ell(0, r * .98, r * 1.8, r * .85)                                   # the helmet dome
        n.rect(-r * .98, r * .55, r * 1.96, r * .2)
        n.col((.95, .78, .22))
        n.tri(-r * .5, r * 1.3, -r * 1.0, r * 2.1, -r * .15, r * 1.4)          # golden horns
        n.tri(r * .5, r * 1.3, r * 1.0, r * 2.1, r * .15, r * 1.4)
        n.ell(0, r * 1.05, r * .3, r * .3)
        self.crack_c = n.col((1, .95, .85), 0.0, track=False)
        n.line([-r * .05, -r * .05, r * .08, -r * .25, -r * .1, -r * .42, r * .06, -r * .55], max(3, r * .06))

    def animate(self, t):
        Pig.animate(self, t)
        self.crack_c.a = self.crackv * self.alpha


class Owl(Actor):
    """An owl seen from the front: round, fluffy, huge eyes.  Poses: idle (blinks, bobs), spread.  queen=True: Owl Queen with an ice crown and shawl."""
    def __init__(self, name, r=46, queen=False, z=5):
        self.queen = queen
        super().__init__(name, r, z)

    def wing(self, n, side):
        r = self.r
        n.push()
        n.tr(side * r * .72, r * .3)
        w = n.rot(0)
        n.col((.78, .80, .86))
        n.ell(side * r * .22, -r * .7, r * .7, r * 1.55)
        n.col((.62, .66, .76))
        for k in range(3):
            n.ell(side * r * .22, -r * (.35 + .32 * k), r * .4, r * .16)
        n.pop()
        return w

    def build(self, n):
        r = self.r
        self.frame(n)
        n.col((1, .62, .2))
        for sx in (-.4, .4):
            n.ell(r * sx, -r * 1.02, r * .5, r * .2)
        self.wl, self.wr = self.wing(n, -1), self.wing(n, 1)
        n.col((.95, .96, 1.0))
        n.ell(0, 0, r * 1.75, r * 2.05)
        n.col((.82, .85, .92), .8)
        for dx, dy in ((-.3, -.3), (.3, -.45), (0, -.7), (-.35, -.8), (.38, -.82)):
            n.ell(r * dx, r * dy, r * .16, r * .1)
        n.col((.99, 1, 1))
        n.ell(0, -r * .2, r * 1.0, r * 1.3)
        n.col((.95, .96, 1.0))
        n.tri(-r * .78, r * .72, -r * .6, r * 1.3, -r * .22, r * .95)
        n.tri(r * .78, r * .72, r * .6, r * 1.3, r * .22, r * .95)
        n.col((.86, .88, .95))
        n.ell(0, r * .5, r * 1.5, r * .95)
        self.eyes = []
        for ex in (-.4, .4):
            n.push()
            n.tr(r * ex, r * .52)
            es = n.scl(1, 1)
            n.col((1, .82, .25))
            n.ell(0, 0, r * .62, r * .62)
            n.col((1, .93, .55))
            n.ell(0, 0, r * .46, r * .46)
            n.col(DARK)
            n.ell(0, 0, r * .3, r * .3)
            n.col(WHITE, .9)
            n.ell(r * .06, r * .08, r * .1, r * .1)
            n.pop()
            self.eyes.append(es)
        n.col((1, .62, .2))
        n.tri(-r * .1, r * .4, r * .1, r * .4, 0, r * .12)
        if self.queen:
            n.col((.45, .70, 1.0), .9)                                       # the blue shawl
            n.ell(0, -r * .02, r * 1.9, r * .5)
            n.col((.85, .96, 1.0))                                           # and the crown of ice
            for dx, h in ((-.5, .5), (-.25, .75), (0, 1.0), (.25, .75), (.5, .5)):
                n.tri(r * (dx - .12), r * 1.02, r * dx, r * (1.02 + h * .6), r * (dx + .12), r * 1.02)
        n.pop()

    def animate(self, t):
        a, self.ay = 4 + 2 * math.sin(t * 1.5), 2.5 * math.sin(t * 1.3)
        if self.pose == 'spread':
            a, self.ay = 58 + 8 * math.sin(t * 3), 4 * math.sin(t * 2.4)
        es = .1 if (t % 4.0) < .12 else 1.0
        for e in self.eyes:
            e.xyz = (1, es, 1)
        self.wr.angle, self.wl.angle = -a, a


class FrostPig(Pig):
    """A Frost Pig: a Moss Pig in a fur hat with ear flaps and a blue scarf."""
    def extras(self, n):
        r = self.r
        n.col((.90, .92, .98))
        n.ell(0, r * .92, r * 1.7, r * .7)
        n.ell(-r * .9, r * .3, r * .45, r * .8)
        n.ell(r * .9, r * .3, r * .45, r * .8)
        n.col((.7, .74, .84))
        for dx in (-.5, 0, .5):
            n.ell(r * dx, r * .98, r * .28, r * .18)
        n.col((.3, .5, .85))
        n.ell(0, -r * .62, r * 1.5, r * .3)
        n.tri(r * .5, -r * .6, r * 1.0, -r * 1.2, r * .75, -r * .5)


class GlacierPig(Pig):
    """Glacier Pig: a towering pig in armour of ice blocks and a helmet of ice spikes."""
    def extras(self, n):
        r = self.r
        n.col((.62, .85, 1.0), .72)
        n.rect(-r * 1.25, -r * .1, r * .72, r * .9)                          # shoulder blocks
        n.rect(r * .53, -r * .1, r * .72, r * .9)
        n.rect(-r * .75, -r * 1.05, r * 1.5, r * .95)                        # the breastplate
        n.col((.85, .96, 1.0), .85)
        n.rect(-r * 1.18, r * .5, r * .22, r * .22)
        n.rect(r * .96, r * .5, r * .22, r * .22)
        for dx, h in ((-.7, 1.0), (-.35, 1.5), (0, 1.9), (.35, 1.5), (.7, 1.0)):
            n.col((.70, .90, 1.0), .9)
            n.tri(r * (dx - .17), r * .82, r * dx, r * (.82 + h * .6), r * (dx + .17), r * .82)
        n.col((1, 1, 1), .95)
        n.ell(0, r * .86, r * 1.1, r * .28)
        n.col((1, 1, 1), .45)
        n.rect(-r * .66, -r * .98, r * .16, r * .8)

    def animate(self, t):
        Pig.animate(self, t)
        if self.pose == 'slide':
            self.arot = -10 * math.sin(t * 6)


class Phoenix(Actor):
    """The Phoenix Elder: a large fire bird in profile (faces right) with flickering flame wing, crest and tail.  Poses: idle, fly, spread."""
    def build(self, n):
        r = self.r
        self.frame(n)
        n.col((1, .6, .2), .16)                                                  # a halo of heat
        n.ell(0, r * .3, r * 3.4, r * 2.6)
        self.tails = []
        for k, (c, ln, dy) in enumerate((((1, .35, .1), 2.4, -.1), ((1, .62, .15), 2.1, .15), ((1, .85, .3), 1.8, .38))):
            n.push()
            n.tr(-r * .7, r * dy * .5)
            tl = n.rot(0)
            n.col(c)
            n.tri(0, -r * .2, -r * ln, r * (dy - .1), 0, r * .25)
            n.pop()
            self.tails.append((tl, k))
        n.col((.92, .32, .12))
        n.ell(0, 0, r * 1.9, r * 1.2)
        n.col((1, .78, .3))
        n.ell(r * .2, -r * .15, r * 1.3, r * .7)
        n.push()
        n.tr(-r * .1, r * .3)
        self.wing = n.rot(0)
        n.col((1, .45, .12))
        n.ell(-r * .5, r * .6, r * 1.1, r * 1.7)
        for k in range(4):
            n.col((1, .75 + .06 * k, .2 + .08 * k))
            n.tri(-r * (.9 - .3 * k), r * 1.3, -r * (.6 - .3 * k), r * (1.9 + .1 * k), -r * (.35 - .3 * k), r * 1.25)
        n.pop()
        n.col((.92, .32, .12))
        n.ell(r * .95, r * .55, r * .8, r * .72)                                  # head
        for k, c in enumerate(((1, .35, .1), (1, .7, .2), (1, .9, .4))):          # flame crest
            n.col(c)
            n.tri(r * (.62 + .18 * k), r * .85, r * (.5 + .3 * k), r * (1.5 + .12 * k), r * (.95 + .12 * k), r * .88)
        n.col((1, .85, .3))
        n.tri(r * 1.3, r * .62, r * 1.85, r * .5, r * 1.3, r * .4)
        n.col(WHITE)
        n.ell(r * 1.05, r * .62, r * .2, r * .2)
        n.col(DARK)
        n.ell(r * 1.08, r * .61, r * .1, r * .1)
        n.col((.85, .6, .25))
        for dx in (-.15, .25):
            n.rect(r * dx - 3, -r * .95, 6, r * .5)
        n.pop()

    def animate(self, t):
        p = self.pose
        self.ay = 3 * math.sin(t * 2.0)
        a = 8 * math.sin(t * 3.0)
        if p == 'fly':
            a, self.ay = 30 + 30 * math.sin(t * 9), 5 * math.sin(t * 4.5)
        elif p == 'spread':
            a = 34 + 8 * math.sin(t * 3)
        self.wing.angle = a
        for tl, k in self.tails:
            tl.angle = 9 * math.sin(t * 4 + k * 1.3)


class MagmaPig(Pig):
    """A Magma Pig: a pig in a black rock helmet with glowing cracks and a soot-streaked face."""
    def extras(self, n):
        r = self.r
        n.col((.16, .13, .14))
        n.ell(0, r * .95, r * 1.75, r * .8)
        n.rect(-r * .88, r * .55, r * 1.76, r * .2)
        n.col((1, .55, .15))
        n.line([-r * .5, r * .75, -r * .25, r * 1.0, -r * .4, r * 1.25], 3)
        n.line([r * .3, r * .72, r * .5, r * 1.05], 3)
        n.col((.12, .10, .10), .7)
        for dx, dy, w, h in ((-.5, -.4, .5, .3), (.45, -.5, .45, .3)):
            n.ell(r * dx, r * dy, r * w, r * h)


class MagmawPig(Pig):
    """Magmaw Pig: a huge pig with an obsidian crown and molten glow.  Poses: idle, dazed, slump."""
    def extras(self, n):
        r = self.r
        n.col((1, .45, .12), .20)
        n.ell(0, r * .2, r * 2.8, r * 2.6)
        n.col((.12, .10, .13))
        for dx, h in ((-.7, .9), (-.35, 1.35), (0, 1.7), (.35, 1.35), (.7, .9)):
            n.tri(r * (dx - .17), r * .8, r * dx, r * (.8 + h * .6), r * (dx + .17), r * .8)
        n.col((1, .55, .15))
        n.line([-r * .35, r * .84, -r * .35, r * 1.3], 3)
        n.line([r * .35, r * .84, r * .35, r * 1.3], 3)
        n.col((1, .7, .2), .9)
        n.ell(-r * .3, -r * .75, r * .2, r * .4)
        n.ell(r * .35, -r * .8, r * .16, r * .34)

    def animate(self, t):
        Pig.animate(self, t)
        if self.pose == 'slump':
            self.asy, self.arot, self.ay = .8, -8, -self.r * .1


# ================================================================================================ the stage
class Stage:
    def __init__(self, sid, actors, props_by_set, sets, choreo):
        self.sid, self.sets, self.choreo = sid, sets, choreo
        self.world = InstructionGroup()
        self.camx, self.camy, self.zoom = 640.0, 360.0, 1.0
        self.shake_amp = self.shake_left = 0.0
        self.world.add(PushMatrix())
        self.t_a, self.s, self.t_b = Translate(640, 360), Scale(1, 1, 1), Translate(-640, -360)
        for i in (self.t_a, self.s, self.t_b):
            self.world.add(i)
        self.layers = dict(bg=InstructionGroup(), actor=InstructionGroup(), fx=InstructionGroup(), fg=InstructionGroup())
        self.objs = {k: InstructionGroup() for k in self.layers}          # the sortable things of each layer (actors, props)
        for k in ('bg', 'actor', 'fx', 'fg'):
            self.world.add(self.layers[k])                               # painted backdrop first ...
            self.world.add(self.objs[k])                                 # ... then the objects of that layer, sorted by z
        self.world.add(PopMatrix())
        self.actors = {a.name: a for a in actors}
        self.props = {}
        self.t, self.tweens, self.timers, self.updaters, self.particles = 0.0, [], [], [], []
        self.v, self.scroll, self.sy, self.set_name = Vars(), 0.0, 0.0, None
        self.speaker = None

    # ---- objects
    def obj(self, name):
        if name == 'stage':
            return self
        if name == 'set':
            return self.v
        return self.actors.get(name) or self.props[name]

    def show(self, o, on=True):
        if on and not o.shown:
            o.shown = True
            self.sort(o.layer)
        elif not on and o.shown:
            o.shown = False
            self.sort(o.layer)

    def sort(self, layer):
        lay = self.objs[layer]
        objs = [o for o in list(self.actors.values()) + list(self.props.values()) if o.shown and o.layer == layer]
        lay.clear()
        for o in sorted(objs, key=lambda o: o.z):
            lay.add(o.node.g)

    def add_prop(self, p, shown=True):
        self.props[p.name] = p
        if shown:
            self.show(p)
        return p

    # ---- scenes
    def set_scene(self, name):
        for lay in list(self.layers.values()) + list(self.objs.values()):
            lay.clear()
        for o in list(self.actors.values()) + list(self.props.values()):
            o.shown = False
        for a in self.actors.values():
            a.reset()
        self.props, self.updaters, self.particles = {}, [], []
        self.camx, self.camy, self.zoom, self.scroll, self.sy = 640.0, 360.0, 1.0, 0.0, 0.0
        self.shake_amp = self.shake_left = 0.0
        self.v = Vars()
        self.set_name = name
        self.sets[name](self)

    def screen_pos(self, name):
        o = self.obj(name)
        x, y = o.pos()
        return (x - self.camx) * self.zoom + 640, (y - self.camy) * self.zoom + 360

    def talk(self, name):
        for a in self.actors.values():
            a.talking = (a.name == name)

    # ---- beats and cues
    def start_beat(self, i, beat):
        cues = self.choreo.get(i, ())
        if any(c[1] == 'set' for c in cues):               # a new location: whatever was still moving is over
            self.timers, self.tweens = [], []
        end = 0.0
        for cue in cues:
            self.timers.append([self.t + cue[0], cue[1:]])
            end = max(end, cue[0] + self.cue_len(cue[1:]))
        self._fire()
        return end

    def _fire(self):
        for x in [x for x in self.timers if x[0] <= self.t]:
            self.timers.remove(x)
            self.cue(x[1])

    @staticmethod
    def cue_len(c):
        v = c[0]
        if v in ('move', 'tw'):
            return c[4] if v == 'tw' else c[4]
        if v in ('hop', 'cam', 'shake'):
            return c[3] if v == 'hop' else c[3] if v == 'cam' else c[2]
        if v == 'scroll':
            return c[2]
        return 0.0

    def cue(self, c):
        v, a = c[0], c[1:]
        if v == 'set':
            self.set_scene(a[0])
        elif v == 'at':
            o = self.obj(a[0])
            o.x, o.y, o.ox, o.oy, o.rot, o.alpha, o.sx, o.sy = a[1], a[2], 0.0, 0.0, 0.0, 1.0, 1.0, 1.0
            o.parent = None
            self.show(o)
        elif v == 'show':
            self.show(self.obj(a[0]))
        elif v == 'hide':
            self.show(self.obj(a[0]), False)
        elif v == 'pose':
            self.obj(a[0]).pose = a[1]
        elif v == 'flip':
            self.obj(a[0]).flip = a[1]
        elif v == 'look':
            self.obj(a[0]).look = (a[1], a[2])
        elif v == 'move':
            ez = a[4] if len(a) > 4 else 'inout'
            o = self.obj(a[0])
            self.tweens += [Tween(o, 'x', a[1], a[3], ez), Tween(o, 'y', a[2], a[3], ez)]
        elif v == 'tw':
            self.tweens.append(Tween(self.obj(a[0]), a[1], a[2], a[3], a[4] if len(a) > 4 else 'inout'))
        elif v == 'attr':                                       # set a non-numeric attribute at once (a colour ...)
            setattr(self.obj(a[0]), a[1], a[2])
        elif v == 'hop':
            o = self.obj(a[0])
            self.tweens += [Tween(o, 'oy', a[1], a[2] / 2.0, 'out'), Tween(o, 'oy', 0.0, a[2] / 2.0, 'in', delay=a[2] / 2.0)]
        elif v == 'attach':
            o = self.obj(a[0])
            o.parent, o.pdx, o.pdy = self.obj(a[1]), a[2], a[3]
        elif v == 'detach':
            o = self.obj(a[0])
            if o.parent is not None:
                o.x, o.y = o.pos()
                o.ox = o.oy = 0.0
                o.parent = None
        elif v == 'shake':
            self.shake_amp, self.shake_left = a[0], a[1]
        elif v == 'cam':
            self.tweens += [Tween(self, 'camx', a[0], a[2], 'inout'), Tween(self, 'camy', a[1], a[2], 'inout')]
        elif v == 'scroll':
            self.tweens.append(Tween(self, 'scroll', a[0], a[1], 'inout'))
        elif v == 'fx':
            self.fx(a[0], a[1], a[2], a[3] if len(a) > 3 else 10)

    # ---- effects
    def fx(self, kind, x, y, n=10):
        spec = {
            'dust': ((.78, .68, .5), 14, 46, .7, 70, 40, 0),
            'moss': ((.5, .82, .35), 12, 40, .7, 90, 60, 0),
            'snort': ((.92, .96, .9), 8, 26, .8, 40, 50, 0),
            'leaf': ((.38, .72, .25), 11, 8, 1.2, 160, 120, -260),
            'feather': ((.55, .38, .22), 12, 8, 1.3, 170, 120, -150),
            'spore': ((.78, .60, 1.0), 7, 9, 3.4, 16, 20, 0),
            'puff': ((.70, .42, .90), 30, 120, 1.4, 50, 24, 0),
            'glass': ((.80, .92, 1.0), 12, 8, 1.0, 280, 170, -520),
            'sparkle': ((1.0, .90, .40), 9, 9, 1.3, 130, 110, -60),
            'note': ((.62, .88, 1.0), 12, 12, 2.2, 34, 80, 0),
            'gas': ((.55, .85, .30), 22, 100, 2.2, 26, 34, 0),
            'bubble': ((.62, .92, .48), 7, 20, 1.2, 8, 34, 0),
            'splash': ((.82, .93, 1.0), 11, 7, .95, 210, 170, -520),
            'fire': ((1.0, .62, .20), 26, 80, .9, 170, 120, 0),
            'incense': ((.88, .88, .92), 10, 46, 3.2, 8, 44, 0),
            'snow': ((1.0, 1.0, 1.0), 8, 8, 5.5, 30, -52, 0),
            'ash': ((.58, .54, .52), 7, 7, 5.5, 22, -38, 0),
            'ember': ((1.0, .58, .18), 6, 6, 2.6, 34, 96, 0),
            'smoke': ((.26, .22, .22), 22, 80, 1.8, 40, 56, 0),
            'blow': ((1.0, 1.0, 1.0), 9, 9, 2.4, 190, -20, 0),
            'glimmer': ((.72, .92, 1.0), 6, 6, 2.6, 12, 20, 0),
        }[kind]
        col, s0, s1, life, spd, up, grav = spec
        for _ in range(n):
            c = Color(col[0], col[1], col[2], .7)
            e = Ellipse(pos=(x, y), size=(s0, s0))
            self.layers['fx'].add(c)
            self.layers['fx'].add(e)
            ang = random.uniform(0, 6.283)
            self.particles.append(dict(c=c, e=e, x=x + random.uniform(-10, 10), y=y, vx=math.cos(ang) * random.uniform(.3, 1) * spd,
                                       vy=math.sin(ang) * random.uniform(.2, 1) * spd + up * random.uniform(.3, 1), g=grav, s0=s0, s1=s1,
                                       life=life * random.uniform(.7, 1.2), age=0.0, a0=.7, soft=kind in ('dust', 'moss', 'snort')))

    def _particles(self, dt):
        for p in self.particles[:]:
            p['age'] += dt
            k = p['age'] / p['life']
            if k >= 1:
                self.layers['fx'].remove(p['c'])
                self.layers['fx'].remove(p['e'])
                self.particles.remove(p)
                continue
            p['vy'] += p['g'] * dt
            p['x'] += p['vx'] * dt
            p['y'] += p['vy'] * dt
            s = p['s0'] + (p['s1'] - p['s0']) * (k if p['soft'] else 0)
            p['e'].pos, p['e'].size = (p['x'] - s / 2, p['y'] - s / 2), (s, s * (1 if p['soft'] else .6))
            p['c'].a = p['a0'] * (1 - k)

    # ---- every frame
    def tick(self, dt):
        self.t += dt
        self._fire()
        self.tweens = [tw for tw in self.tweens if not tw.step(dt)]
        self.sy += self.scroll * dt
        for up in self.updaters:
            up(self.t, dt)
        for o in list(self.actors.values()) + list(self.props.values()):
            if o.shown:
                o.update(self.t, dt)
        self._particles(dt)
        sx = sy = 0.0
        if self.shake_left > 0:
            self.shake_left -= dt
            sx, sy = random.uniform(-1, 1) * self.shake_amp, random.uniform(-1, 1) * self.shake_amp
        self.t_a.xy = (640 + sx, 360 + sy)
        self.s.xyz = (self.zoom, self.zoom, 1)
        self.t_b.xy = (-self.camx, -self.camy)


# ================================================================================================ painting helpers
def lerp(a, b, k):
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


def gradient(n, stops, y0, y1, step=48, x0=-800, x1=2100):
    """Vertical gradient from strips. stops = [(y, colour)] sorted by y (descending or ascending)."""
    stops = sorted(stops)
    y = y0
    while y < y1:
        yc = y + step / 2.0
        c = stops[0][1] if yc <= stops[0][0] else stops[-1][1]
        for (ya, ca), (yb, cb) in zip(stops, stops[1:]):
            if ya <= yc <= yb:
                c = lerp(ca, cb, (yc - ya) / float(yb - ya))
        n.col(c)
        n.rect(x0, y, x1 - x0, step + 1)
        y += step


def bg_node(st, layer='bg'):
    n = Node()
    st.layers[layer].add(n.g)
    return n


def drift(st, n_tr, base, speed, span, axis='x'):
    def up(t, dt):
        v = (base + t * speed) % span - span * .25
        n_tr.xy = (v, 0) if axis == 'x' else (0, v)
    st.updaters.append(up)


# ================================================================================================ OPEN 1: the sets
GY = 250                                   # hilltop ground level


def set_hilltop(st):
    rnd = random.Random(5)
    n = bg_node(st)
    gradient(n, [(-900, (.60, .78, .76)), (-420, (.66, .84, .84)), (-100, (.78, .92, .95)), (300, (.62, .84, .98)), (820, (.34, .66, .94))], -900, 830)
    for r, a in ((140, .14), (100, .22)):
        n.col((1, .95, .6), a)
        n.ell(1030, 590, r * 2, r * 2)
    n.col((1, .96, .62))
    n.ell(1030, 590, 124, 124)
    for k, (cx, cy, s) in enumerate(((220, 560, 1.0), (640, 610, .8), (1120, 470, 1.1))):       # drifting clouds
        c = Node()
        c.push()
        tr = c.tr(0, 0)
        c.col((1, 1, 1), .92)
        for dx, dy, w, h in ((0, 0, 190, 64), (-60, 16, 130, 50), (62, 14, 140, 52), (10, 30, 200, 44)):
            c.ell(cx + dx * s, cy + dy * s, w * s, h * s)
        c.pop()
        st.layers['bg'].add(c.g)
        drift(st, tr, 0, 10 + 6 * k, 1900)
    n2 = bg_node(st)                                                                         # the far forest canopy, far below
    for row, (y, col, r0) in enumerate(((-470, (.16, .38, .22), 95), (-410, (.22, .48, .27), 80), (-360, (.30, .58, .34), 64))):
        n2.col(col)
        for i in range(-2, 22):
            n2.ell(i * 105 + rnd.uniform(-20, 20) + row * 30, y + rnd.uniform(-14, 14), r0 * 2, r0 * 1.5)
    n2.col((1, 1, 1), .22)
    n2.rect(-800, -520, 2900, 190)
    g = bg_node(st)                                                                          # the hill
    g.col((.50, .35, .20))
    g.rect(-800, -900, 1780, GY + 900 - 70)
    g.rect(-800, GY - 70, 1690, 70)
    for y in range(-860, GY - 70, 95):
        g.col((.40, .27, .15), .55)
        g.rect(-800, y, 1780, 9)
        g.col((.62, .46, .28), .6)
        for i in range(8):
            g.ell(rnd.uniform(-700, 960), y + rnd.uniform(15, 80), rnd.uniform(26, 60), rnd.uniform(14, 26))
    g.col((.34, .70, .24))
    g.rect(-800, GY - 14, 1690, 14)
    g.col((.50, .84, .34))
    g.rect(-800, GY - 3, 1690, 5)
    for x in range(-760, 880, 18):
        h = rnd.uniform(8, 20)
        g.col((.36, .74, .26))
        g.tri(x, GY, x + 5, GY + h, x + 10, GY)
    fg = bg_node(st, 'fg')
    for x in (30, 130, 420, 560, 760, 840):
        fg.col((.30, .60, .22))
        fg.rect(x, GY - 10, 3, 30)
        fg.col(rnd.choice(((1, .85, .25), (1, 1, 1), (1, .55, .7), (.8, .6, 1))))
        fg.ell(x + 1.5, GY + 22, 15, 15)
        fg.col((1, .75, .2))
        fg.ell(x + 1.5, GY + 22, 6, 6)

    def chunk(n, p):                                                                          # the edge of the cliff: it crumbles
        n.col((.50, .35, .20))
        n.rect(-45, -35, 90, 70)
        n.col((.34, .70, .24))
        n.rect(-45, 23, 90, 12)
        n.col((.50, .84, .34))
        n.rect(-45, 32, 90, 4)
        n.col((.30, .20, .10), 0.0, track=False)
        p.crack_col = n.col((.2, .13, .06), 0.0, track=False)
        n.line([-5, 35, 4, 12, -8, -5, 6, -30], 4)
        n.line([20, 35, 10, 10, 22, -12], 3)

    def chunk_up(p, t):
        p.crack_col.a = min(1.0, p.crack)
    ch = Prop('chunk', chunk, 'bg', chunk_up)
    ch.x, ch.y = 935, GY - 35
    st.add_prop(ch)


def set_canopy(st):
    rnd = random.Random(11)
    n = bg_node(st)
    gradient(n, [(-100, (.05, .17, .10)), (820, (.12, .36, .20))], -100, 830, 60)
    for x0, w in ((200, 90), (500, 70), (800, 110)):                                           # light shafts
        n.col((1, .95, .6), .07)
        n.quad(x0, 720, x0 + w, 720, x0 - 170 + w, -50, x0 - 170, -50)
    n.col((.20, .13, .08))
    for x, w in ((60, 100), (330, 62), (960, 74), (1210, 110)):                                 # trunks
        n.rect(x - w / 2, -100, w, 900)
        n.col((.28, .18, .11))
        n.rect(x - w / 2 + 8, -100, 10, 900)
        n.col((.20, .13, .08))
    bark = Node()
    bark.push()
    tr = bark.tr(0, 0)
    bark.col((.10, .06, .04), .7)
    for k in range(-1, 9):
        for x, w in ((60, 100), (330, 62), (960, 74), (1210, 110)):
            bark.rect(x - w / 2, k * 120, w, 6)
    bark.pop()
    st.layers['bg'].add(bark.g)
    st.updaters.append(lambda t, dt: setattr(tr, 'xy', (0, -(st.sy % 120))))
    for par, period, col, sizes in ((.55, 300, (.10, .30, .16), (70, 110)), (1.25, 420, (.07, .22, .12), (110, 170))):
        lay = Node()
        lay.push()
        tr2 = lay.tr(0, 0)
        lay.col(col)
        for k in range(-1, int(1000 / period) + 2):
            for i in range(5):
                x = rnd.choice((rnd.uniform(-40, 260), rnd.uniform(1000, 1320), rnd.uniform(-40, 1320)))
                lay.ell(x, k * period + rnd.uniform(0, period), rnd.uniform(*sizes) * 1.5, rnd.uniform(*sizes))
        lay.pop()
        st.layers['bg'].add(lay.g)
        st.updaters.append((lambda tr2, par, period: (lambda t, dt: setattr(tr2, 'xy', (0, -((st.sy * par) % period)))))(tr2, par, period))

    def branch(n, p):
        n.col((.33, .21, .12))
        n.rect(-210, -17, 420, 34)
        n.col((.42, .28, .17))
        n.rect(-210, 4, 420, 8)
        n.col((.30, .62, .24))
        for dx, dy, w, h in ((-150, 22, 130, 60), (-20, 26, 150, 66), (120, 20, 140, 58), (-190, -18, 90, 44), (170, -22, 100, 46)):
            n.ell(dx, dy, w, h)
        n.col((.40, .74, .30))
        for dx, dy in ((-110, 34), (40, 38), (160, 28)):
            n.ell(dx, dy, 60, 30)
    for k in (1, 2, 3):
        st.add_prop(Prop('br%d' % k, branch, 'fg'), shown=False)
        st.props['br%d' % k].x, st.props['br%d' % k].y = 600, -200


def set_understory(st):
    rnd = random.Random(23)
    n = bg_node(st)
    gradient(n, [(-100, (.06, .13, .09)), (330, (.13, .26, .17)), (820, (.08, .17, .12))], -100, 830, 60)
    n.col((.07, .14, .09))
    for x in range(-40, 1320, 90):                                                              # far trunks
        h = rnd.uniform(500, 800)
        n.rect(x, -50, rnd.uniform(26, 48), h)
    n.col((.12, .24, .15), .8)
    for i in range(14):
        n.ell(rnd.uniform(0, 1280), rnd.uniform(420, 700), rnd.uniform(150, 260), rnd.uniform(70, 120))

    def tower(n, p):
        h = p.h
        n.col((.28, .19, .11))
        for k in range(int(h // 52)):
            n.rect(-46 + (k % 2) * 4, k * 52, 92, 50)
            n.col((.20, .13, .08))
            n.rect(-46 + (k % 2) * 4, k * 52, 92, 4)
            n.col((.28, .19, .11))
        n.col((.30, .52, .22))
        for k in range(int(h // 52)):
            n.ell(-30 + (k * 37) % 60, k * 52 + 40, 50, 22)
        n.col((.33, .22, .13))
        n.rect(-62, h - 4, 124, 14)
        n.col((.34, .60, .26))
        n.ell(-30, h + 6, 60, 22)
        n.ell(34, h + 6, 50, 20)
    for k, (x, h, a) in enumerate(((190, 330, 1.0), (1090, 380, 1.0), (880, 290, .8))):
        t = Prop('tower%d' % (k + 1), tower, 'bg', h=h)
        t.x, t.y = x, -h - 40
        st.add_prop(t)
    g = bg_node(st)                                                                              # ground, moss mound
    g.col((.12, .26, .13))
    g.rect(-800, -400, 2900, 400 + 232)
    g.col((.18, .36, .18))
    for i in range(24):
        g.ell(rnd.uniform(-100, 1380), rnd.uniform(150, 230), rnd.uniform(90, 200), rnd.uniform(30, 55))
    g.col((.26, .50, .20))
    g.ell(640, 232, 560, 150)
    g.col((.34, .62, .25))
    g.ell(620, 252, 440, 96)
    g.col((.42, .72, .30))
    g.ell(600, 266, 300, 52)
    fog = Node()
    fog.push()
    ftr = fog.tr(0, 0)
    for i in range(7):
        fog.col((.78, .92, .84), .10 + .04 * (i % 3))
        fog.ell(i * 260 - 100, 250 + (i % 4) * 95, 480, 120)
    fog.pop()
    st.layers['fg'].add(fog.g)
    drift(st, ftr, 0, 14, 520)
    f2 = Node()
    for x in (40, 200, 1100, 1240):                                                              # dark ferns
        f2.col((.05, .13, .07))
        for a in (-.9, -.45, 0, .45, .9):
            f2.tri(x, 0, x + a * 90 - 14, 130 + 60 * (1 - abs(a)), x + a * 90 + 14, 0)
    st.layers['fg'].add(f2.g)


# ================================================================================================ OPEN 1: the choreography
def _g(r):
    return GY + r + 8


def _hops(name, n, base, step, gap, dur):
    return [(k * gap, 'hop', name, max(14, base - k * step), dur) for k in range(n)]


CHOREO_OPEN1 = {
    # ---- THE HILLTOP
    0: [(0, 'set', 'hilltop'),
        (0, 'at', 'piko', 240, _g(52)), (0, 'at', 'zuzu', 150, _g(49)), (0, 'at', 'bean', 70, _g(39)),
        (0, 'at', 'berry', 330, GY + 18),
        (1.4, 'hop', 'piko', 16, .4), (1.7, 'look', 'zuzu', 1, 0)],
    1: [(0, 'pose', 'piko', 'run'), (0, 'pose', 'zuzu', 'run'), (0, 'pose', 'bean', 'run'),
        (0, 'tw', 'piko', 'x', 700, 6.4, 'inout'), (0.4, 'tw', 'zuzu', 'x', 520, 6.2, 'inout'), (0.8, 'tw', 'bean', 'x', 380, 6.2, 'inout'),
        (0, 'tw', 'berry', 'x', 900, 6.2, 'lin'),
        ] + _hops('berry', 7, 84, 7, .88, .82) + [
        (2.6, 'hop', 'zuzu', 30, .5), (2.8, 'look', 'zuzu', 0, 1),
        (4.2, 'hop', 'bean', 20, .5), (4.2, 'tw', 'bean', 'rot', -24, .25, 'out'), (4.5, 'tw', 'bean', 'rot', 0, .35, 'inout')],
    2: [(0, 'tw', 'piko', 'x', 800, 3.2, 'lin'), (0, 'tw', 'zuzu', 'x', 650, 3.2, 'lin'), (0, 'tw', 'bean', 'x', 500, 3.2, 'lin'),
        (0, 'tw', 'berry', 'x', 944, 1.0, 'out'), (0, 'hop', 'berry', 26, .9), (1.0, 'hop', 'berry', 10, .5)],
    3: [(0, 'tw', 'piko', 'x', 868, 2.6, 'lin'), (0, 'tw', 'zuzu', 'x', 758, 2.6, 'lin'), (0, 'tw', 'bean', 'x', 620, 2.6, 'lin')],
    4: [(0, 'tw', 'piko', 'x', 904, 2.4, 'out'), (0, 'tw', 'zuzu', 'x', 800, 2.4, 'out'), (0, 'tw', 'bean', 'x', 690, 2.4, 'out'),
        (1.0, 'pose', 'zuzu', 'reach'), (1.2, 'pose', 'bean', 'idle')],
    5: [(0, 'pose', 'piko', 'run'), (0, 'tw', 'piko', 'x', 976, .62, 'lin'), (0, 'hop', 'piko', 120, .62), (0, 'tw', 'berry', 'x', 1000, .5, 'out'),
        (.5, 'fx', 'dust', 935, GY, 12), (.5, 'shake', 11, .7), (.5, 'tw', 'chunk', 'crack', 1, .3, 'lin'),
        (.85, 'tw', 'chunk', 'y', -900, 3.0, 'in'), (.85, 'tw', 'chunk', 'rot', 50, 3.0, 'lin'),
        (.85, 'pose', 'piko', 'scream'), (.85, 'tw', 'piko', 'y', -380, 4.2, 'in'), (.85, 'tw', 'piko', 'x', 1000, 4.2, 'lin'),
        (.85, 'tw', 'piko', 'rot', -540, 4.2, 'lin'), (.85, 'tw', 'berry', 'y', -500, 4.0, 'in'),
        (1.2, 'pose', 'zuzu', 'grab'), (1.2, 'tw', 'zuzu', 'x', 960, .55, 'lin'), (1.2, 'hop', 'zuzu', 90, .55),
        (1.9, 'pose', 'zuzu', 'scream'), (1.9, 'tw', 'zuzu', 'y', -420, 3.6, 'in'), (1.9, 'tw', 'zuzu', 'x', 1030, 3.6, 'lin'),
        (1.9, 'tw', 'zuzu', 'rot', 450, 3.6, 'lin'),
        (1.7, 'pose', 'bean', 'grab'), (1.7, 'tw', 'bean', 'x', 940, .6, 'lin'), (1.7, 'hop', 'bean', 64, .6),
        (2.4, 'pose', 'bean', 'fall'), (2.4, 'tw', 'bean', 'y', -470, 3.1, 'in'), (2.4, 'tw', 'bean', 'x', 985, 3.1, 'lin'),
        (2.4, 'tw', 'bean', 'rot', -620, 3.1, 'lin'),
        (2.6, 'cam', 640, 60, 1.4), (3.9, 'cam', 640, -330, 1.5)],
    6: [(0, 'pose', 'bean', 'scream'), (0, 'pose', 'piko', 'fall'), (0, 'pose', 'zuzu', 'fall'),
        (0, 'tw', 'piko', 'y', -520, 2.0, 'out'), (0, 'tw', 'zuzu', 'y', -540, 2.0, 'out'), (0, 'tw', 'bean', 'y', -560, 2.0, 'out'),
        (0, 'cam', 640, -480, 2.0)],
    # ---- THE FOREST CANOPY
    7: [(0, 'set', 'canopy'), (0, 'scroll', 700, .1),
        (0, 'at', 'piko', 520, 420), (0, 'at', 'zuzu', 735, 470), (0, 'at', 'bean', 628, 372),
        (0, 'pose', 'piko', 'fall'), (0, 'pose', 'zuzu', 'fall'), (0, 'pose', 'bean', 'fall'),
        (0, 'tw', 'piko', 'rot', 40, 1.0, 'inout'), (0, 'tw', 'zuzu', 'rot', -30, 1.0, 'inout'), (0, 'tw', 'bean', 'rot', 20, 1.0, 'inout')],
    8: [(0.2, 'at', 'br1', 560, -200), (0.2, 'tw', 'br1', 'y', 900, 1.5, 'lin'),
        (0.88, 'fx', 'leaf', 520, 420, 12), (0.88, 'shake', 9, .35), (0.88, 'tw', 'piko', 'rot', -30, .3, 'out'),
        (1.3, 'at', 'br2', 760, -200), (1.3, 'tw', 'br2', 'y', 900, 1.5, 'lin'),
        (1.98, 'fx', 'leaf', 735, 470, 12), (1.98, 'shake', 9, .35), (1.98, 'tw', 'zuzu', 'rot', 35, .3, 'out'),
        (2.1, 'at', 'br3', 640, -200), (2.1, 'tw', 'br3', 'y', 900, 1.5, 'lin'),
        (2.75, 'fx', 'leaf', 628, 372, 12), (2.75, 'shake', 9, .35), (2.75, 'tw', 'bean', 'rot', -35, .3, 'out'),
        (2.2, 'at', 'hawk1', 1560, 980), (2.2, 'pose', 'hawk1', 'fly'), (2.2, 'tw', 'hawk1', 'x', 665, 1.3, 'in'), (2.2, 'tw', 'hawk1', 'y', 470, 1.3, 'in'),
        (2.5, 'at', 'hawk2', 1700, 800), (2.5, 'pose', 'hawk2', 'fly'), (2.5, 'tw', 'hawk2', 'x', 850, 1.3, 'in'), (2.5, 'tw', 'hawk2', 'y', 500, 1.3, 'in'),
        (3.55, 'attach', 'bean', 'hawk1', -26, -114), (3.55, 'pose', 'bean', 'scream'), (3.55, 'tw', 'bean', 'rot', 0, .2, 'out'),
        (3.55, 'fx', 'feather', 650, 430, 10), (3.55, 'shake', 8, .4)],
    9: [(0, 'tw', 'hawk1', 'x', 900, 2.4, 'inout'), (0, 'tw', 'hawk1', 'y', 500, 2.4, 'inout'), (0, 'tw', 'hawk2', 'x', 1060, 2.4, 'inout'), (0, 'tw', 'hawk2', 'y', 540, 2.4, 'inout'),
        (.2, 'pose', 'piko', 'reach'), (.2, 'pose', 'zuzu', 'reach'), (.2, 'tw', 'piko', 'rot', 0, .3, 'out'), (.2, 'tw', 'zuzu', 'rot', 0, .3, 'out')],
    10: [(0, 'tw', 'hawk1', 'x', 1020, 2.0, 'inout'), (0, 'tw', 'hawk1', 'y', 520, 2.0, 'inout')],
    11: [(0, 'tw', 'hawk1', 'x', 1160, 1.8, 'in'), (0, 'tw', 'hawk1', 'y', 1200, 1.8, 'in'), (0, 'tw', 'hawk2', 'y', 1200, 1.8, 'in'),
         (.3, 'scroll', 1100, 1.0), (0.2, 'pose', 'piko', 'fall'), (0.2, 'pose', 'zuzu', 'fall'),
         (.6, 'tw', 'piko', 'y', -160, 2.0, 'in'), (.6, 'tw', 'zuzu', 'y', -190, 2.0, 'in'), (.6, 'shake', 6, 1.5)],
    # ---- THE MOSSY UNDERSTORY
    12: [(0, 'set', 'understory')],
    13: [(0, 'tw', 'tower1', 'y', 0, 3.4, 'out'), (.4, 'tw', 'tower2', 'y', 0, 3.4, 'out'), (.8, 'tw', 'tower3', 'y', 0, 3.4, 'out'),
         (.1, 'at', 'pig1', 190, 0), (.1, 'attach', 'pig1', 'tower1', 0, 330 + 50), (.1, 'at', 'pig2', 1090, 0), (.1, 'attach', 'pig2', 'tower2', 0, 380 + 50),
         (.1, 'at', 'pig3', 880, 0), (.1, 'attach', 'pig3', 'tower3', 0, 290 + 45),
         (.4, 'at', 'piko', 520, 900), (.4, 'pose', 'piko', 'fall'), (.4, 'tw', 'piko', 'y', 338, .95, 'in'),
         (1.35, 'pose', 'piko', 'sit'), (1.35, 'fx', 'moss', 520, 300, 14), (1.35, 'shake', 8, .3),
         (1.0, 'at', 'zuzu', 710, 900), (1.0, 'pose', 'zuzu', 'fall'), (1.0, 'tw', 'zuzu', 'y', 342, .9, 'in'),
         (1.9, 'pose', 'zuzu', 'sit'), (1.9, 'fx', 'moss', 710, 300, 14), (1.9, 'shake', 6, .25),
         (3.0, 'pose', 'pig1', 'snort'), (3.0, 'fx', 'snort', 205, 450, 6), (4.0, 'pose', 'pig2', 'snort'), (4.0, 'fx', 'snort', 1075, 500, 6),
         (4.8, 'pose', 'pig1', 'idle'), (4.8, 'pose', 'pig2', 'idle')],
    14: [(0, 'look', 'zuzu', -.9, .3), (1.5, 'look', 'zuzu', .9, .3), (0, 'pose', 'zuzu', 'idle')],
    15: [(0, 'pose', 'pig1', 'wave'), (0, 'pose', 'pig2', 'wave'), (0, 'pose', 'pig3', 'wave'), (0, 'look', 'piko', 1, .5), (0, 'pose', 'piko', 'idle'),
         (0, 'look', 'zuzu', 1, .4)],
    16: [(0, 'pose', 'pig1', 'charge'), (0, 'pose', 'pig2', 'charge'), (0, 'pose', 'pig3', 'charge'),
         (0, 'detach', 'pig1'), (0, 'detach', 'pig2'), (0, 'detach', 'pig3'),
         (0, 'flip', 'pig1', 1), (0, 'flip', 'pig2', -1), (0, 'flip', 'pig3', -1),
         (0, 'move', 'pig1', 330, 300, 1.7, 'in'), (0, 'move', 'pig2', 980, 304, 1.7, 'in'), (0, 'move', 'pig3', 860, 290, 1.7, 'in'),
         (1.5, 'fx', 'dust', 330, 250, 8), (1.6, 'fx', 'dust', 980, 250, 8), (1.6, 'fx', 'dust', 860, 250, 6), (1.5, 'shake', 6, .3),
         (.1, 'look', 'piko', 1, .2), (.1, 'look', 'zuzu', -1, .1)],
    17: [(0, 'pose', 'piko', 'crack'), (0, 'tw', 'piko', 'y', 364, .4, 'out'), (0, 'pose', 'zuzu', 'idle'), (0, 'look', 'piko', 0, 0),
         (0, 'move', 'pig1', 430, 300, 3.0, 'lin'), (0, 'move', 'pig2', 900, 304, 3.0, 'lin'), (0, 'move', 'pig3', 800, 290, 3.0, 'lin'),
         (0, 'hop', 'pig1', 14, .5), (.6, 'hop', 'pig1', 14, .5), (1.2, 'hop', 'pig1', 14, .5), (1.8, 'hop', 'pig1', 14, .5),
         (0, 'hop', 'pig2', 14, .5), (.5, 'hop', 'pig2', 14, .5), (1.0, 'hop', 'pig2', 14, .5), (1.5, 'hop', 'pig2', 14, .5)],
}

# ================================================================================================ CAPTURE 1: the Moss Pig camp
GC = 230                                   # ground level of the camp
BRANCH = (560, 565)                        # where the net's rope is tied


def _net_back(n, p):
    n.col((.62, .50, .28), .35)
    n.ell(0, 0, 150, 168)


def _net_front(n, p):
    n.col((.46, .34, .16), .95)
    for k in (-50, -25, 0, 25, 50):                                     # the mesh
        n.line([k, 78, k * .7, -78], 2)
    for k in (-60, -30, 0, 30, 60):
        n.line([-70 + abs(k) * .3, k, 70 - abs(k) * .3, k], 2)
    n.ell(0, 0, 4, 4)
    n.col((.30, .20, .08))
    n.ell(0, 84, 22, 16)                                                # the knot


def _rope(n, p):
    n.col((.62, .46, .24))
    p.line = Line(points=[0, 0, 0, 0], width=4)
    n.g.add(p.line)


def _cage(n, p):                                                        # a wooden cage on a cart
    n.col((.28, .18, .10))
    n.rect(-75, -52, 150, 12)
    n.rect(-75, 52, 150, 12)
    for x in range(-70, 75, 20):
        n.rect(x - 3, -52, 7, 116)
    n.col((.20, .13, .07))
    n.ell(-50, -62, 34, 34)
    n.ell(50, -62, 34, 34)
    n.col((.5, .4, .3))
    n.ell(-50, -62, 12, 12)
    n.ell(50, -62, 12, 12)
    n.col((.35, .25, .14))
    n.tri(-80, 64, 80, 64, 0, 100)


def _pebble(n, p):
    n.col((.62, .62, .66))
    n.ell(0, 0, 14, 12)
    n.col((1, 1, 1), .5)
    n.ell(-2, 2, 5, 4)


def _fire(n, p):
    n.col((.28, .18, .10))
    n.rect(-34, -4, 68, 12)
    n.col((1, .45, .1))
    n.tri(-26, 4, 0, 74, 26, 4)
    n.col((1, .75, .2))
    n.tri(-16, 4, 2, 52, 16, 4)
    n.col((1, .95, .6))
    n.tri(-7, 4, 0, 30, 7, 4)


def _fire_up(p, t):
    p.asy = 1 + .10 * math.sin(t * 13) + .06 * math.sin(t * 23)
    p.arot = 3 * math.sin(t * 9)


def set_pigcamp(st):
    rnd = random.Random(31)
    n = bg_node(st)
    gradient(n, [(-100, (.05, .12, .10)), (300, (.06, .12, .20)), (820, (.03, .05, .15))], -100, 830, 60)
    n.col((1, .98, .85), .12)
    n.ell(1010, 590, 190, 190)
    n.col((1, .98, .88))
    n.ell(1010, 590, 92, 92)
    n.col((.85, .88, .8), .6)
    n.ell(990, 600, 20, 16)
    n.col((1, 1, 1), .8)
    for i in range(46):
        n.ell(rnd.uniform(0, 1280), rnd.uniform(380, 710), 3, 3)
    n.col((.05, .10, .10))
    for x in range(-60, 1340, 70):                                                       # far trees
        n.rect(x, -50, rnd.uniform(22, 40), rnd.uniform(420, 640))
        n.ell(x + 14, rnd.uniform(430, 600), rnd.uniform(110, 170), rnd.uniform(70, 110))
    n.col((.04, .08, .08))
    n.rect(300, -50, 70, 640)                                                            # the tree with the branch
    n.rect(300, GC, 70, 12)
    n.rect(330, BRANCH[1] - 24, 320, 28)
    n.col((.07, .16, .10))
    for dx, dy, w, h in ((380, 590, 160, 80), (480, 600, 150, 70), (610, 585, 120, 60), (330, 620, 150, 80), (440, 635, 120, 60)):
        n.ell(dx, dy, w, h)
    g = bg_node(st)
    g.col((.07, .14, .09))
    g.rect(-800, -400, 2900, 400 + GC)
    g.col((.10, .19, .11))
    for i in range(30):
        g.ell(rnd.uniform(-50, 1330), rnd.uniform(GC - 60, GC), rnd.uniform(80, 180), rnd.uniform(26, 50))
    g.col((.16, .12, .08))                                                               # the camp's trodden earth
    g.ell(900, GC - 14, 620, 54)
    g.col((.20, .15, .10))                                                               # a tent
    g.tri(1010, GC, 1130, GC + 150, 1250, GC)
    g.col((.12, .09, .06))
    g.tri(1100, GC, 1130, GC + 150, 1160, GC)
    g.col((.30, .22, .12))
    for x in (860, 905):                                                                 # crates
        g.rect(x, GC - 4, 40, 40)
    st.add_prop(Prop('fire', _fire, 'bg', _fire_up), shown=True)
    st.props['fire'].x, st.props['fire'].y = 760, GC + 4
    for nm, fn, ly, z in (('net', _net_back, 'actor', 4), ('netf', _net_front, 'actor', 7), ('rope', _rope, 'bg', 0),
                          ('cage', _cage, 'actor', 3), ('pebble', _pebble, 'actor', 9)):
        st.add_prop(Prop(nm, fn, ly, None, z), shown=False)
    st.props['netf'].parent, st.props['netf'].pdx, st.props['netf'].pdy = st.props['net'], 0.0, 0.0
    st.v.swing, st.v.cut = 0.0, 0.0

    def swing(t, dt):                                                                    # the net sways on its rope
        net, rope = st.props['net'], st.props['rope']
        if st.v.swing > .01:
            net.x = BRANCH[0] + st.v.swing * math.sin(t * 1.7)
            net.rot = -st.v.swing * .22 * math.sin(t * 1.7)
        if net.shown and not st.v.cut:
            rope.line.points = [BRANCH[0], BRANCH[1] - 10, net.x, net.y + net.oy + 86]
        else:
            rope.line.points = [0, 0, 0, 0]
    st.updaters.append(swing)
    f = bg_node(st, 'fg')                                                                # the bush Zuzu hides in, and night over all
    for dx, dy, w, h in ((150, 255, 150, 90), (215, 265, 140, 100), (275, 252, 120, 84), (185, 288, 120, 70)):
        f.col((.05, .17, .08))
        f.ell(dx, dy, w, h)
    f.col((.08, .24, .11))
    f.ell(210, 262, 80, 38)
    f.col((.04, .07, .22), .30)
    f.rect(-800, -800, 2900, 2400)
    for k in range(7):                                                                   # the fire's glow: soft, in rings
        f.col((1, .62, .18), .028)
        f.ell(760, GC + 40, 700 - k * 85, 360 - k * 42)


# ================================================================================================ BOSS 1: Mudlog Pig
GB, MUD, TOWER_H = 238, 130, 330            # the bridge deck, the mud's surface, the height of the log tower


def _logtower(n, p):
    rnd = random.Random(8)
    for k in range(int(TOWER_H // 55)):
        x0 = -62 + rnd.uniform(-8, 8)
        n.col((.30, .21, .12))
        n.ell(x0 + 62, k * 55 + 27, 140, 54)
        n.col((.22, .15, .08))
        n.ell(x0 + 62, k * 55 + 20, 120, 26)
        n.col((.46, .33, .20))
        n.ell(x0 + 128, k * 55 + 27, 22, 40)                       # the cut end of the log
        n.col((.30, .56, .22))
        n.ell(x0 + 30 + rnd.uniform(0, 70), k * 55 + 50, rnd.uniform(40, 70), 20)
    n.col((.33, .23, .13))
    n.rect(-84, TOWER_H - 6, 168, 16)                               # the platform on top
    n.col((.30, .56, .22))
    n.ell(-40, TOWER_H + 6, 70, 22)


def _log_piece(n, p):
    n.col((.32, .22, .13))
    n.ell(0, 0, 130, 46)
    n.col((.46, .33, .20))
    n.ell(56, 0, 20, 36)
    n.col((.30, .56, .22))
    n.ell(-20, 14, 50, 14)


def set_logbridge(st):
    rnd = random.Random(41)
    n = bg_node(st)
    gradient(n, [(-100, (.16, .28, .20)), (300, (.30, .46, .34)), (820, (.52, .68, .58))], -100, 830, 60)
    n.col((.12, .24, .17))
    for x in range(-60, 1340, 80):                                  # far trunks, hung with moss
        h = rnd.uniform(520, 760)
        n.rect(x, -50, rnd.uniform(26, 46), h)
        n.col((.24, .42, .26), .6)
        n.ell(x + 14, h - 60, rnd.uniform(90, 150), rnd.uniform(60, 90))
        n.col((.12, .24, .17))
    n.col((.78, .90, .80), .13)
    for i in range(7):
        n.ell(i * 220 - 60, 330 + (i % 3) * 90, 420, 100)
    g = bg_node(st)
    g.col((.30, .21, .13))                                           # the mud
    g.rect(-800, -400, 2900, 400 + MUD)
    g.col((.42, .30, .18))
    g.rect(-800, MUD - 4, 2900, 6)
    g.col((.24, .16, .10))
    for i in range(14):
        g.ell(rnd.uniform(-50, 1330), rnd.uniform(20, MUD - 20), rnd.uniform(70, 160), rnd.uniform(14, 26))
    g.col((.18, .12, .07))                                           # posts of the log bridge
    for x in (90, 330, 580, 730):
        g.rect(x - 14, MUD - 30, 28, GB - MUD + 30)
    for k, x in enumerate(range(-80, 800, 100)):                     # the deck: one log after another
        g.col((.36, .25, .14) if k % 2 else (.32, .22, .12))
        g.ell(x + 50, GB - 14, 104, 32)
        g.col((.28, .52, .20))
        g.ell(x + 40 + rnd.uniform(-20, 20), GB - 2, rnd.uniform(40, 70), 14)
    tw = Prop('logtower', _logtower, 'bg')
    tw.x, tw.y = 960, MUD
    st.add_prop(tw)
    for i in range(6):
        st.add_prop(Prop('log%d' % (i + 1), _log_piece, 'actor', None, 7), shown=False)

    def follow(t, dt):                                               # Mudlog rides the top of the swaying tower
        m = st.actors['mudlog']
        if m.parent is tw:
            a, L = math.radians(tw.rot), TOWER_H + m.r * .85
            m.pdx, m.pdy = -L * math.sin(a), L * math.cos(a)
            m.rot = tw.rot * .8
    st.updaters.append(follow)
    f = bg_node(st, 'fg')
    f.col((.2, .4, .25), .07)
    f.rect(-800, -800, 2900, 2400)
    f.col((.12, .24, .14))
    for x in (60, 400, 1180):                                        # hanging vines
        for k in range(4):
            f.rect(x + k * 14, 560 - k * 40, 4, 240 + k * 40)


def _scrap(n, p):                                                    # the scrap of map
    n.col((.93, .86, .66))
    n.rect(-48, -36, 96, 72)
    n.col((.55, .40, .22))
    n.line([-36, 14, -10, 6, 12, 20, 36, 2], 3)
    n.line([-30, -14, -6, -20, 16, -10], 3)
    n.col((.78, .15, .12))
    n.line([18, 4, 34, -14], 4)
    n.line([34, 4, 18, -14], 4)


def _bigLog(n, p):
    n.col((.30, .21, .12))
    n.ell(0, 0, 470, 76)
    n.col((.22, .15, .08))
    n.ell(0, -12, 430, 40)
    n.col((.46, .33, .20))
    n.ell(220, 0, 40, 66)
    n.col((.36, .24, .14))
    n.ell(220, 0, 20, 36)
    n.col((.30, .56, .22))
    for x in (-150, -60, 70, 150):
        n.ell(x, 30, 90, 24)


def _shafts(n, p):
    n.col((1, .92, .55), .10)
    for x0, w in ((300, 120), (620, 160), (930, 110)):
        n.quad(x0, 760, x0 + w, 760, x0 - 150 + w, -40, x0 - 150, -40)


def _shafts_up(p, t):
    p.alpha = .7 + .3 * math.sin(t * .9)


def _mist(n, p):
    for i in range(7):
        n.col((.88, .95, .88), .20)
        n.ell(1000 + (i % 3) * 120, 120 + i * 80, 460, 190)


def set_clearing(st):
    rnd = random.Random(53)
    n = bg_node(st)
    gradient(n, [(-100, (.16, .28, .15)), (300, (.34, .48, .26)), (820, (.52, .62, .34))], -100, 830, 60)
    st.add_prop(Prop('shafts', _shafts, 'bg', _shafts_up))
    n.col((.12, .22, .12))
    for x in range(-60, 1340, 90):
        n.rect(x, -50, rnd.uniform(30, 52), rnd.uniform(500, 700))
    g = bg_node(st)
    g.col((.14, .28, .13))
    g.rect(-800, -400, 2900, 400 + 242)
    g.col((.22, .40, .18))
    for i in range(22):
        g.ell(rnd.uniform(-50, 1330), rnd.uniform(160, 242), rnd.uniform(90, 200), rnd.uniform(26, 50))
    g.col((.33, .22, .12))                                           # splinters of the broken tower
    for i in range(14):
        x = rnd.choice((rnd.uniform(60, 330), rnd.uniform(780, 1000)))
        g.rect(x, 230 + rnd.uniform(0, 14), rnd.uniform(26, 70), rnd.uniform(6, 12))
    lg = Prop('biglog', _bigLog, 'bg')
    lg.x, lg.y = 580, 262
    st.add_prop(lg)
    mp = Prop('map', _scrap, 'actor', None, 10)
    st.add_prop(mp, shown=False)
    ms = Prop('mist', _mist, 'fg')
    ms.alpha = .15
    st.add_prop(ms)
    f = bg_node(st, 'fg')
    f.col((1, .85, .45), .06)
    f.rect(-800, -800, 2900, 2400)


# ================================================================================================ REGION 2: Mushroom Hollow
MB = 150                                   # the ground of the hollow
LF = 232                                   # the floor of the spore lab (high enough to stay above the captions)
BF = 252                                   # the floor of the finch burrow


def _mush(n, p):                           # a giant glowing mushroom, origin at the foot of its stem
    w, h, c = p.w, p.h, p.col
    n.col((c[0] * .35, c[1] * .3, c[2] * .4))
    n.rect(-w * .11, 0, w * .22, h + 8)
    n.col((.9, .85, .95), .25)
    n.rect(-w * .05, 0, w * .05, h)
    n.col(c, .16)
    n.ell(0, h + w * .1, w * 1.3, w * .75)
    n.col(c)
    n.ell(0, h + w * .1, w, w * .44)
    n.col((min(1, c[0] + .3), min(1, c[1] + .3), min(1, c[2] + .3)))
    for dx, dy, sz in ((-.3, .12, .12), (.1, .18, .14), (.33, .08, .1), (-.05, -.02, .08), (.22, -.05, .07)):
        n.ell(w * dx, h + w * (.1 + dy), w * sz, w * sz * .8)


def _cloud(n, p):
    for dx, dy, w, h in ((0, 0, 120, 80), (-40, 20, 90, 60), (45, 14, 100, 70), (6, -18, 110, 60)):
        n.col((.70, .42, .90), .55)
        n.ell(dx, dy, w, h)


def _cart(n, p):
    n.col((.40, .26, .14))
    n.rect(-72, -10, 144, 26)
    n.col((.30, .19, .10))
    n.rect(-72, 16, 8, 22)
    n.rect(64, 16, 8, 22)
    n.col((.16, .11, .07))
    n.ell(-44, -16, 38, 38)
    n.ell(44, -16, 38, 38)
    n.col((.55, .42, .28))
    n.ell(-44, -16, 14, 14)
    n.ell(44, -16, 14, 14)


def _fogband(n, p):
    for i in range(8):
        n.col((1, 1, .92), .22)
        n.ell(i * 190 - 60, 250 + (i % 3) * 110, 420, 150)


def _emit(st, rate, kind, xr, yr):
    acc = [0.0]

    def up(t, dt):
        acc[0] += dt * rate
        while acc[0] >= 1.0:
            acc[0] -= 1.0
            st.fx(kind, random.uniform(*xr), random.uniform(*yr), 1)
    st.updaters.append(up)


def _glow_ground(g, rnd):
    g.col((.09, .07, .17))
    g.rect(-800, -400, 2900, 400 + MB)
    g.col((.25, .70, .55), .35)
    for i in range(18):
        g.ell(rnd.uniform(-50, 1330), rnd.uniform(MB - 70, MB - 4), rnd.uniform(60, 150), rnd.uniform(14, 26))
    g.col((.55, .35, .80), .18)
    g.rect(-800, MB - 6, 2900, 10)


def _far_mushrooms(n, rnd, dark=(.14, .09, .26)):
    n.col(dark)
    for x in range(-40, 1340, 130):
        h, w = rnd.uniform(160, 430), rnd.uniform(90, 190)
        n.rect(x - w * .07, MB, w * .14, h)
        n.ell(x, MB + h, w, w * .42)


def set_hollow(st):
    rnd = random.Random(61)
    n = bg_node(st)
    gradient(n, [(-100, (.10, .06, .20)), (300, (.24, .13, .34)), (820, (.10, .09, .28))], -100, 830, 60)
    n.col((1, .95, 1), .8)
    for i in range(40):
        n.ell(rnd.uniform(0, 1280), rnd.uniform(420, 710), 3, 3)
    _far_mushrooms(n, rnd)
    g = bg_node(st)
    _glow_ground(g, rnd)
    for k, (x, top, w, col) in enumerate(((250, 300, 230, (.35, .75, .85)), (520, 360, 250, (.85, .45, .75)), (800, 310, 230, (.45, .85, .55)),
                                          (1060, 350, 240, (.95, .60, .35)))):
        p = Prop('mush%d' % (k + 1), _mush, 'bg', w=w, h=top - MB - .32 * w, col=col)
        p.x, p.y = x, MB
        st.add_prop(p)
    st.add_prop(Prop('cloud', _cloud, 'actor', None, 8), shown=False)
    st.add_prop(Prop('cart', _cart, 'actor', None, 3), shown=False)
    _emit(st, 7, 'spore', (0, 1280), (170, 620))
    f = bg_node(st, 'fg')
    f.col((.30, .10, .45), .12)
    f.rect(-800, -800, 2900, 2400)


def _jar(n, p):
    n.col((.62, .38, .85), .38)
    n.rect(-78, 8, 156, 250)
    n.col((.78, .92, 1), .26)
    n.rect(-78, 8, 156, 250)
    n.ell(0, 258, 156, 40)
    n.col((.78, .92, 1), .5)
    n.ell(0, 10, 156, 30)
    n.col((1, 1, 1), .35)
    n.rect(-60, 30, 10, 200)
    n.col((.30, .32, .36))
    n.rect(-94, -8, 188, 20)
    n.col((.30, .32, .36))
    n.rect(-84, 252, 168, 12)


def _roof(n, p):
    n.col((.04, .06, .18))
    n.ell(0, 0, 420, 130)
    n.col((1, 1, 1), .8)
    for dx, dy in ((-120, 10), (-30, -20), (60, 18), (140, -8)):
        n.ell(dx, dy, 4, 4)
    n.col((.20, .22, .24))
    for k in range(9):
        a = k * .7
        n.tri(210 * math.cos(a) - 14, 62 * math.sin(a), 210 * math.cos(a) + 14, 62 * math.sin(a), 232 * math.cos(a), 78 * math.sin(a))


def set_lab(st):
    rnd = random.Random(67)
    n = bg_node(st)
    gradient(n, [(-100, (.05, .12, .14)), (820, (.11, .24, .26))], -100, 830, 60)
    n.col((.08, .18, .20))
    for x in range(-40, 1340, 120):
        n.rect(x, 150, 4, 700)
    n.col((.16, .12, .08))                                                    # shelves of flasks
    for y in (430, 560):
        n.rect(560, y, 640, 14)
        for x in range(590, 1190, 70):
            c = rnd.choice(((.5, 1, .6), (.8, .5, 1), (.5, .8, 1), (1, .8, .4)))
            n.col(c, .55)
            n.ell(x, y + 34, 38, 44)
            n.col(c, .9)
            n.ell(x, y + 24, 22, 22)
            n.col((.9, .95, 1), .5)
            n.rect(x - 4, y + 48, 8, 18)
    n.col((.32, .40, .42))
    n.rect(-800, 560, 600, 12)                                                # pipes
    n.rect(-200, 560, 12, 140)
    g = bg_node(st)
    g.col((.06, .12, .12))
    g.rect(-800, -400, 2900, 400 + LF)
    g.col((.12, .22, .22))
    for x in range(-60, 1340, 90):
        g.rect(x, LF - 4, 3, 10)
    g.col((.03, .05, .06))                                                    # the vent Piko and the finch crouch in
    g.rect(80, 470, 360, 200)
    g.col((.10, .14, .16))
    g.rect(70, 462, 380, 10)
    g.rect(70, 668, 380, 10)
    jr = Prop('jar', _jar, 'actor', None, 6)
    jr.x, jr.y = 640, LF
    st.add_prop(jr)
    rf = Prop('roof', _roof, 'fg', None, 1)
    rf.x, rf.y = 640, 700
    st.add_prop(rf, shown=False)
    _emit(st, 5, 'spore', (560, 720), (LF + 10, 460))
    f = bg_node(st, 'fg')
    f.col((.35, .40, .42))
    for x in range(96, 440, 34):                                              # the vent's grill
        f.rect(x, 470, 5, 200)
    f.col((.04, .12, .16), .22)
    f.rect(-800, -800, 2900, 2400)


def set_nightcap(st):
    rnd = random.Random(71)
    n = bg_node(st)
    gradient(n, [(-100, (.06, .04, .16)), (300, (.14, .09, .30)), (820, (.07, .06, .22))], -100, 830, 60)
    n.col((1, .95, 1), .8)
    for i in range(44):
        n.ell(rnd.uniform(0, 1280), rnd.uniform(400, 710), 3, 3)
    _far_mushrooms(n, rnd, (.11, .07, .22))
    g = bg_node(st)
    _glow_ground(g, rnd)
    for nm, x, top, w, col in (('mushL', 240, 300, 300, (.40, .70, .90)), ('bigcap', 900, 330, 440, (.90, .45, .80)),
                               ('mushR', 1190, 250, 170, (.60, .85, .45)), ('mushM', 590, 220, 140, (.95, .65, .35))):
        p = Prop(nm, _mush, 'bg', w=w, h=top - MB - .32 * w, col=col)
        p.x, p.y = x, MB
        st.add_prop(p)
    _emit(st, 11, 'spore', (0, 1280), (170, 640))
    f = bg_node(st, 'fg')
    f.col((.30, .10, .45), .12)
    f.rect(-800, -800, 2900, 2400)


def _lantern(n, p):
    for k in range(5):
        n.col((1, .72, .25), .05 + k * .02)
        n.ell(0, 0, 300 - k * 50, 300 - k * 50)
    n.col((.25, .17, .10))
    n.rect(-16, 18, 32, 8)
    n.rect(-16, -26, 32, 6)
    n.col((1, .85, .4))
    n.ell(0, -2, 26, 38)
    n.col((1, .96, .75))
    n.ell(0, -2, 12, 20)
    n.col((.25, .17, .10))
    n.line([0, 20, 0, 70], 3)


def _lantern_up(p, t):
    p.asy = 1 + .04 * math.sin(t * 7 + p.x)


def _medal(n, p):
    n.col((.78, .15, .15))
    n.tri(-10, 12, 10, 12, 0, 34)
    n.col((.45, .28, .12))
    n.ell(0, 0, 26, 32)
    n.col((.32, .20, .09))
    n.ell(0, 12, 28, 12)
    n.col((.62, .44, .22))
    n.ell(-4, -3, 8, 10)


def set_burrow(st):
    rnd = random.Random(79)
    n = bg_node(st)
    gradient(n, [(-100, (.20, .12, .07)), (300, (.33, .21, .11)), (820, (.20, .12, .07))], -100, 830, 60)
    n.col((.25, .15, .08), .7)
    for x in range(-40, 1340, 74):
        n.rect(x, -50, 8, 900)
    n.col((.12, .08, .16))
    n.ell(200, 470, 130, 160)                                                  # round windows onto the night
    n.ell(1080, 470, 130, 160)
    n.col((1, 1, 1), .8)
    for dx, dy in ((170, 500), (230, 440), (1060, 480), (1110, 430), (1090, 520)):
        n.ell(dx, dy, 4, 4)
    n.col((.40, .26, .14))
    n.ell(200, 470, 150, 180)
    n.col((.12, .08, .16))
    n.ell(200, 470, 120, 150)
    n.ell(1080, 470, 120, 150)
    n.col((.40, .26, .14), .0)
    g = bg_node(st)
    g.col((.30, .19, .10))
    g.rect(-800, -400, 2900, 400 + BF)
    g.col((.22, .14, .07))
    for x in range(-60, 1340, 110):
        g.rect(x, -400, 4, 400 + BF)
    g.col((.38, .25, .13))
    g.rect(-800, BF - 6, 2900, 8)
    for x, col in zip(range(30, 1280, 130), ((.9, .3, .3), (.3, .7, .9), (.95, .8, .3), (.5, .85, .4)) * 4):    # bunting
        g.col(col)
        g.tri(x, 650, x + 52, 650, x + 26, 600)
    g.col((.25, .17, .10))
    g.line([0, 654, 1280, 654], 3)
    for k, x in enumerate((250, 640, 1030)):
        p = Prop('lantern%d' % (k + 1), _lantern, 'fg', _lantern_up)
        p.x, p.y = x, 560 - (40 if k == 1 else 0)
        st.add_prop(p)
    for k in (1, 2):
        st.add_prop(Prop('medal%d' % k, _medal, 'actor', None, 11), shown=False)
    _emit(st, 3, 'sparkle', (300, 1000), (BF + 20, 540))
    f = bg_node(st, 'fg')
    f.col((1, .6, .2), .07)
    f.rect(-800, -800, 2900, 2400)


# ================================================================================================ REGION 3: Crystal Caverns
CF = 245                                    # floor of the bat colony


def _stalactites(n, rnd, col):
    n.col(col)
    for x in range(-60, 1340, 72):
        h = rnd.uniform(90, 230)
        n.tri(x - 36, 730, x + 36, 730, x + rnd.uniform(-14, 14), 730 - h)


def _crystals(n, rnd, y0, cols, count=9, big=1.0):
    for i in range(count):
        x, h, w = rnd.uniform(-20, 1300), rnd.uniform(90, 250) * big, rnd.uniform(30, 60) * big
        c = rnd.choice(cols)
        n.col(c, .16)
        n.ell(x, y0 + h * .5, w * 3.6, h * 1.2)
        n.col(c)
        n.quad(x - w / 2, y0, x - w / 3, y0 + h * .8, x + w / 5, y0 + h, x + w / 2, y0)
        n.col((min(1, c[0] + .3), min(1, c[1] + .3), min(1, c[2] + .3)), .8)
        n.tri(x - w / 3, y0 + h * .8, x + w / 5, y0 + h, x - w / 12, y0 + h * .3)


CRYS = ((.30, .72, .95), (.40, .90, 1.0), (.60, .50, 1.0), (.35, .55, .95))


def _pedestal(n, p):
    n.col((.26, .26, .38))
    n.rect(-24, 0, 48, p.h)
    n.ell(0, p.h, 76, 22)
    n.col((.18, .18, .28))
    n.ell(0, 4, 90, 18)
    n.col((.40, .40, .56))
    n.ell(0, p.h + 3, 40, 10)


def _estone(n, p):
    for k in range(4):
        n.col((.5, .85, 1), .06 + .05 * k)
        n.ell(0, 0, 130 - k * 28, 130 - k * 28)
    n.col((.45, .82, 1))
    n.quad(0, 22, 15, 0, 0, -22, -15, 0)
    n.col((.85, .97, 1))
    n.tri(0, 22, 15, 0, 0, 4)


def _estone_up(p, t):
    p.asy = 1 + .06 * math.sin(t * 4 + p.t0)


def _gcage(n, p):
    n.col((.7, .88, 1), .30)
    n.rect(-70, -85, 140, 150)
    n.ell(0, 65, 140, 44)
    n.col((.85, .95, 1), .55)
    n.ell(0, -85, 140, 30)
    n.col((.85, .95, 1), .8)
    for x in range(-60, 61, 30):
        n.rect(x - 2, -85, 4, 150)
    n.col((1, 1, 1), .5)
    n.rect(-56, -70, 10, 120)
    n.col((.55, .7, .85))
    n.rect(-78, -96, 156, 12)


def _ring(n, p):
    pts = []
    for k in range(29):
        a = k * math.pi * 2 / 28
        pts += [30 * math.cos(a), 30 * math.sin(a)]
    n.col((.7, .92, 1), .85)
    n.line(pts, 4)


def _gtower(n, p):
    rnd = random.Random(5)
    for k in range(6):
        w = 120 - k * 6
        n.col((.55 + .05 * k, .82, 1), .42)
        n.rect(-w / 2, k * 56, w, 54)
        n.col((.85, .97, 1), .6)
        n.rect(-w / 2 + 6, k * 56 + 6, 10, 42)
        n.col((.4, .7, .95), .5)
        n.rect(-w / 2, k * 56, w, 4)
    n.col((.85, .97, 1), .8)
    for dx in (-30, 0, 30):
        n.tri(dx - 12, 336, dx, 392 - abs(dx), dx + 12, 336)


def _wall(n, p):
    for k, c in enumerate(((1, .4, .4), (1, .75, .3), (1, 1, .45), (.45, 1, .55), (.4, .85, 1), (.6, .55, 1), (1, .5, .9))):
        n.col(c, .16)
        n.quad(-300 + k * 90, 0, -210 + k * 90, 0, -120 + k * 90 + 130, 640, -210 + k * 90 + 130, 640)


def _wall_up(p, t):
    p.alpha = .75 + .25 * math.sin(t * 1.3)


def _dais(n, p):
    for k, (w, h) in enumerate(((330, 36), (270, 36), (210, 36))):
        n.col((.30, .26, .46))
        n.rect(-w / 2, k * 34, w, h)
        n.col((.55, .5, .75), .6)
        n.rect(-w / 2, k * 34 + h - 6, w, 6)


def _shadow(n, p):
    n.col((.04, .02, .10), .55)
    n.ell(0, 0, 150, 26)


def _cracks(n, p):
    n.col((.85, .97, 1), .9)
    for pts in ([0, 0, 18, 40, -6, 80, 20, 130], [18, 40, 60, 62], [-6, 80, -50, 100, -70, 150], [20, 130, 40, 180]):
        n.line(pts, 3)


def _pulse(n, p):
    for k in range(6):
        n.col((.45, .85, 1), .04)
        n.ell(0, 0, 1500 - k * 200, 900 - k * 120)


def _pulse_up(p, t):
    p.alpha = .55 + .45 * math.sin(t * 2.2)


def set_crystalcave(st):
    rnd = random.Random(83)
    n = bg_node(st)
    gradient(n, [(-100, (.03, .05, .13)), (350, (.06, .12, .26)), (820, (.04, .07, .18))], -100, 830, 60)
    _stalactites(n, rnd, (.05, .09, .20))
    _crystals(n, rnd, 330, CRYS, 10)
    g = bg_node(st)
    g.col((.08, .11, .24))
    g.rect(900, -400, 1500, 400 + 150)                                           # the lower floor, far side
    g.col((.09, .13, .28))
    g.rect(-800, -400, 1520, 400 + 250)                                          # the ledge
    g.col((.16, .22, .42))
    g.rect(-800, 244, 1520, 8)
    g.col((.12, .17, .34))
    for i in range(14):
        g.ell(rnd.uniform(-700, 700), rnd.uniform(60, 220), rnd.uniform(60, 140), rnd.uniform(16, 34))
    _crystals(g, rnd, 150, CRYS, 4, .55)
    ck = Prop('cracks', _cracks, 'bg')
    ck.x, ck.y, ck.alpha = 420, 420, 0.0
    st.add_prop(ck)
    gt = Prop('gtower', _gtower, 'bg')
    gt.x, gt.y = 1080, 150
    st.add_prop(gt)
    st.add_prop(Prop('pulse', _pulse, 'fg', _pulse_up))
    st.props['pulse'].x, st.props['pulse'].y = 640, 360
    _emit(st, 5, 'glimmer', (0, 1280), (180, 640))


def set_deepchamber(st):
    rnd = random.Random(89)
    n = bg_node(st)
    gradient(n, [(-100, (.05, .04, .14)), (350, (.10, .08, .26)), (820, (.05, .05, .16))], -100, 830, 60)
    _stalactites(n, rnd, (.06, .06, .18))
    _crystals(n, rnd, 330, CRYS, 9)
    g = bg_node(st)
    g.col((.08, .07, .20))
    g.rect(-800, -400, 2900, 400 + LF)
    g.col((.16, .14, .36))
    g.rect(-800, LF - 6, 2900, 8)
    for k, x in enumerate((250, 470, 690, 1110)):                                # pedestals of the stolen echo-stones
        p = Prop('ped%d' % (k + 1), _pedestal, 'bg', h=100)
        p.x, p.y = x, LF
        st.add_prop(p)
    p = Prop('ped5', _pedestal, 'bg', h=120)
    p.x, p.y = 900, LF
    st.add_prop(p)
    st.add_prop(Prop('estone', _estone, 'actor', _estone_up, 8), shown=False)
    st.add_prop(Prop('gcage', _gcage, 'actor', None, 9), shown=False)
    st.add_prop(Prop('ring1', _ring, 'fg'), shown=False)
    st.add_prop(Prop('pulse', _pulse, 'fg', _pulse_up))
    st.props['pulse'].x, st.props['pulse'].y = 640, 360
    _emit(st, 5, 'glimmer', (0, 1280), (LF + 10, 640))


def set_throne(st):
    rnd = random.Random(97)
    n = bg_node(st)
    gradient(n, [(-100, (.08, .05, .18)), (350, (.16, .10, .34)), (820, (.08, .06, .22))], -100, 830, 60)
    _stalactites(n, rnd, (.08, .06, .20))
    st.add_prop(Prop('lightwall', _wall, 'bg', _wall_up))
    st.props['lightwall'].x, st.props['lightwall'].y = 700, 100
    g = bg_node(st)
    g.col((.10, .08, .24))
    g.rect(-800, -400, 2900, 400 + LF)
    g.col((.30, .26, .52), .8)
    g.rect(-800, LF - 6, 2900, 8)
    g.col((.5, .5, .85), .13)
    g.ell(900, LF - 40, 900, 70)
    for x in (60, 1220):
        g.col((.5, .7, .95), .5)
        g.rect(x - 20, LF, 40, 420)
        g.col((.9, .97, 1), .6)
        g.rect(x - 14, LF, 8, 420)
    gt = Prop('gtower', _gtower, 'bg')
    gt.x, gt.y = 1020, LF
    st.add_prop(gt)
    ds = Prop('dais', _dais, 'bg')
    ds.x, ds.y = 900, LF
    st.add_prop(ds)
    st.add_prop(Prop('shadow', _shadow, 'bg', None, 1), shown=False)
    _emit(st, 6, 'glimmer', (0, 1280), (LF + 10, 640))
    f = bg_node(st, 'fg')
    f.col((.4, .2, .7), .08)
    f.rect(-800, -800, 2900, 2400)


def set_colony(st):
    rnd = random.Random(101)
    n = bg_node(st)
    gradient(n, [(-100, (.05, .05, .16)), (350, (.12, .10, .30)), (820, (.06, .06, .20))], -100, 830, 60)
    _stalactites(n, rnd, (.06, .06, .18))
    _crystals(n, rnd, 330, CRYS, 8)
    g = bg_node(st)
    g.col((.08, .07, .20))
    g.rect(-800, -400, 2900, 400 + CF)
    g.col((.18, .16, .40))
    g.rect(-800, CF - 6, 2900, 8)
    for k, x in enumerate((250, 470, 810, 1030)):
        p = Prop('ped%d' % (k + 1), _pedestal, 'bg', h=110)
        p.x, p.y = x, CF
        st.add_prop(p)
        st.add_prop(Prop('es%d' % (k + 1), _estone, 'actor', _estone_up, 8), shown=False)
    st.add_prop(Prop('estone', _estone, 'actor', _estone_up, 9), shown=False)
    ms = Prop('mist', _mist, 'fg')
    ms.alpha = .1
    st.add_prop(ms)
    st.v.music = 0.0
    acc = [0.0]

    def music(t, dt):                                                              # soft music: notes rise once the stones are home
        acc[0] += dt * st.v.music
        while acc[0] >= 1.0:
            acc[0] -= 1.0
            st.fx('note', random.uniform(150, 1150), random.uniform(CF + 60, 560), 1)
    st.updaters.append(music)
    _emit(st, 4, 'glimmer', (0, 1280), (CF + 10, 640))
    f = bg_node(st, 'fg')
    f.col((.4, .3, .8), .08)
    f.rect(-800, -800, 2900, 2400)


# ================================================================================================ REGION 4: Whispering Swamp
WL = 262                                    # the water (high enough to stay above the captions)
DK = 298                                    # the dock


def _skiff(n, p):
    n.col((.36, .24, .13))
    n.quad(-110, 14, 110, 14, 86, -22, -86, -22)
    n.col((.28, .18, .09))
    n.quad(-110, 14, -126, 30, -104, 14, -110, 14)
    n.quad(110, 14, 130, 36, 104, 14, 110, 14)
    n.col((.50, .35, .20))
    for x in (-70, -25, 20, 65):
        n.rect(x, -18, 3, 30)
    n.col((.62, .46, .28))
    n.rect(-108, 10, 216, 6)


def _skiff_up(p, t):
    p.ay = 3 * math.sin(t * 1.4 + p.t0)
    p.arot = 1.2 * math.sin(t * 1.1 + p.t0)


def _barrel(n, p):
    n.col((.42, .28, .15))
    n.ell(0, 52, 100, 26)
    n.rect(-50, -52, 100, 104)
    n.col((.30, .20, .10))
    n.ell(0, -52, 100, 26)
    for y in (-34, 0, 34):
        n.rect(-51, y - 4, 102, 8)
    n.col((.55, .40, .24))
    n.rect(-34, -52, 10, 104)
    n.rect(18, -52, 10, 104)
    n.col((.2, .13, .06), .5)
    n.ell(0, 52, 80, 14)


def _flog(n, p):
    n.col((.34, .24, .13))
    n.ell(0, 0, 150, 40)
    n.col((.46, .33, .20))
    n.ell(72, 0, 14, 34)
    n.col((.26, .5, .2))
    n.ell(-30, 14, 60, 14)


def _blueprint(n, p):
    n.col((.25, .45, .75))
    n.rect(-52, -40, 104, 80)
    n.col((.85, .93, 1))
    n.line([-40, 22, -10, 8, 14, 24, 40, 6], 3)
    n.line([-38, -12, 36, -12], 2)
    n.line([-38, -26, 10, -26], 2)
    n.tri(30, 26, 42, 26, 36, 36)


def _house(n, x, y, h, col):                                                      # a stilt house: poles and a hut
    n.col(col)
    for dx in (-26, 26):
        n.rect(x + dx - 4, y, 8, h)
    n.rect(x - 44, y + h, 88, 10)
    n.rect(x - 34, y + h + 10, 68, 50)
    n.tri(x - 50, y + h + 60, x + 50, y + h + 60, x, y + h + 100)


def _swamp_bg(st, rnd, stops, water=(.15, .28, .24), fog=(.80, .92, .84)):
    n = bg_node(st)
    gradient(n, stops, -100, 830, 60)
    n.col((.10, .20, .17), .9)
    for x in range(-20, 1340, 110):                                               # far trees
        h = rnd.uniform(220, 420)
        n.rect(x, WL, rnd.uniform(18, 32), h)
        n.ell(x + 10, WL + h, rnd.uniform(90, 150), rnd.uniform(50, 90))
    for x, h in ((900, 120), (1090, 160), (1240, 100)):
        _house(n, x, WL, h, (.18, .15, .12))
    n.col(fog, .18)
    for i in range(6):
        n.ell(i * 260 - 40, WL + 60 + (i % 3) * 70, 480, 90)
    g = bg_node(st)
    g.col(water)
    g.rect(-800, -400, 2900, 400 + WL)
    g.col((min(1, water[0] + .12), min(1, water[1] + .14), min(1, water[2] + .12)), .6)
    g.rect(-800, WL - 4, 2900, 6)
    for i in range(18):
        g.col((.9, 1, .9), .10)
        g.ell(rnd.uniform(0, 1280), rnd.uniform(40, WL - 14), rnd.uniform(60, 160), 5)
    return n, g


def _reeds(st, xs):
    f = bg_node(st, 'fg')
    f.col((.10, .20, .12))
    for x in xs:
        for a in (-.6, -.25, .1, .45):
            f.tri(x, WL - 30, x + a * 70 - 6, WL + 150 + 40 * (1 - abs(a)), x + a * 70 + 6, WL - 30)
    return f


def _dock(g, x0, x1):
    g.col((.32, .22, .12))
    g.rect(x0, DK - 14, x1 - x0, 16)
    g.col((.42, .30, .17))
    for x in range(int(x0), int(x1), 60):
        g.rect(x, DK - 14, 56, 14)
    g.col((.22, .15, .08))
    for x in range(int(x0) + 30, int(x1), 150):
        g.rect(x, 0, 14, DK - 14)


def set_swamp(st):
    rnd = random.Random(103)
    n, g = _swamp_bg(st, rnd, [(-100, (.10, .20, .18)), (300, (.26, .42, .34)), (820, (.60, .72, .60))])
    _dock(g, -60, 480)
    sk = Prop('sk1', _skiff, 'bg', _skiff_up, 2)
    st.add_prop(sk, shown=False)
    _emit(st, 5, 'bubble', (0, 1280), (WL - 6, WL + 6))
    _emit(st, 2, 'gas', (0, 1280), (WL + 10, WL + 90))
    _reeds(st, (30, 1180))
    f = bg_node(st, 'fg')
    f.col((.4, .8, .5), .06)
    f.rect(-800, -800, 2900, 2400)


def _shack_house(n, x):
    n.col((.12, .08, .08))
    for dx in (-60, 60):
        n.rect(x + dx - 6, 0, 12, DK + 30)
    n.rect(x - 110, DK + 30, 220, 14)
    n.rect(x - 90, DK + 44, 180, 120)
    n.tri(x - 110, DK + 164, x + 110, DK + 164, x, DK + 240)
    n.col((1, .78, .35))
    n.rect(x - 24, DK + 80, 48, 44)
    n.col((1, .85, .5), .2)
    n.ell(x, DK + 100, 160, 140)


def set_shack(st):
    rnd = random.Random(107)
    n, g = _swamp_bg(st, rnd, [(-100, (.10, .08, .18)), (200, (.56, .30, .30)), (420, (.34, .20, .36)), (820, (.10, .09, .24))], (.10, .16, .20), (.9, .6, .6))
    _dock(g, -60, 380)
    _dock(g, 820, 1340)
    _shack_house(g, 1060)
    st.add_prop(Prop('flog', _flog, 'actor', None, 2))
    st.props['flog'].x, st.props['flog'].y = 560, WL + 10
    st.add_prop(Prop('barrel', _barrel, 'actor', None, 7), shown=False)
    st.add_prop(Prop('sk1', _skiff, 'bg', _skiff_up, 2), shown=False)
    _emit(st, 3, 'bubble', (0, 1280), (WL - 6, WL + 6))
    _reeds(st, (30, 700))
    f = bg_node(st, 'fg')
    f.col((.8, .3, .4), .08)
    f.rect(-800, -800, 2900, 2400)


def _falls(n, p):
    n.col((.84, .93, 1), .85)
    n.rect(0, -700, 260, 700)
    for k in range(9):
        n.col((1, 1, 1), .5)
        n.rect(10 + k * 28, -700, 6, 700)


def _falls_up(p, t):
    p.ay = 0.0


def set_river(st):
    rnd = random.Random(109)
    n = bg_node(st)
    gradient(n, [(-100, (.14, .10, .26)), (200, (.62, .34, .34)), (420, (.40, .24, .40)), (820, (.12, .10, .28))], -100, 830, 60)
    n.col((.08, .07, .16), .9)
    for x in range(-20, 1340, 120):
        h = rnd.uniform(240, 420)
        n.rect(x, WL, rnd.uniform(20, 34), h)
        n.ell(x + 10, WL + h, rnd.uniform(100, 160), rnd.uniform(50, 90))
    g = bg_node(st)
    g.col((.13, .17, .24))
    g.rect(-800, -400, 1820, 400 + WL)                                          # the river, up to the edge of the falls
    g.col((.5, .6, .7), .6)
    g.rect(-800, WL - 4, 1820, 6)
    for i in range(14):
        g.col((.9, .95, 1), .10)
        g.ell(rnd.uniform(0, 1000), rnd.uniform(60, WL - 14), rnd.uniform(60, 160), 5)
    fl = Prop('falls', _falls, 'bg')
    fl.x, fl.y = 1020, WL
    st.add_prop(fl)
    g.col((.20, .26, .38))
    g.rect(1020, -400, 400, 400 + 40)
    g.col((.9, .96, 1), .45)
    for i in range(6):
        g.ell(1100 + i * 40, 10 + (i % 3) * 20, 220, 70)
    for k in (1, 2, 3):
        st.add_prop(Prop('sk%d' % k, _skiff, 'bg', _skiff_up, 2), shown=False)
    st.add_prop(Prop('barrel', _barrel, 'actor', None, 7), shown=False)
    _emit(st, 8, 'splash', (1040, 1260), (20, 120))
    _reeds(st, (30,))
    f = bg_node(st, 'fg')
    f.col((.8, .3, .4), .08)
    f.rect(-800, -800, 2900, 2400)


def _gascloud(n, p):
    for dx, dy, w, h in ((0, 0, 260, 150), (-90, 20, 190, 120), (100, 14, 210, 130), (10, 50, 240, 100)):
        n.col((.50, .82, .26), .24)
        n.ell(dx, dy, w, h)


def set_stilt(st):
    rnd = random.Random(113)
    n, g = _swamp_bg(st, rnd, [(-100, (.14, .22, .12)), (300, (.50, .62, .32)), (820, (.78, .86, .52))], (.16, .28, .18), (.9, 1, .6))
    for x, y, h in ((860, WL, 200), (1010, WL, 290), (1160, WL, 170)):            # the stilt fortress
        _house(g, x, y, h, (.20, .15, .10))
    g.col((.26, .18, .10))
    g.line([880, 470, 1000, 560], 5)
    g.line([1030, 560, 1150, 400], 5)
    st.add_prop(Prop('sk1', _skiff, 'bg', _skiff_up, 2))
    st.props['sk1'].x, st.props['sk1'].y = 300, WL + 4
    for k, (x, y) in enumerate(((600, 420), (850, 330), (1100, 480))):
        c = Prop('gasc%d' % (k + 1), _gascloud, 'fg')
        c.x, c.y = x, y
        st.add_prop(c)
    st.updaters.append(lambda t, dt: [setattr(st.props['gasc%d' % k], 'x', st.props['gasc%d' % k].x + math.sin(t * .3 + k) * dt * 14) for k in (1, 2, 3)])
    _emit(st, 5, 'gas', (500, 1200), (WL + 40, 520))
    _emit(st, 5, 'bubble', (0, 1280), (WL - 6, WL + 6))
    _reeds(st, (30, 1200))
    f = bg_node(st, 'fg')
    f.col((.5, .8, .2), .08)
    f.rect(-800, -800, 2900, 2400)


def set_dock(st):
    rnd = random.Random(127)
    n, g = _swamp_bg(st, rnd, [(-100, (.30, .48, .40)), (300, (.62, .78, .66)), (820, (.80, .92, .84))], (.20, .38, .34), (1, 1, .9))
    for x, h in ((140, 120), (1150, 150)):
        _house(g, x, WL, h, (.30, .22, .14))
    _dock(g, -60, 1340)
    st.add_prop(Prop('sk1', _skiff, 'bg', _skiff_up, 2))
    st.props['sk1'].x, st.props['sk1'].y = 1060, WL + 4
    st.add_prop(Prop('blueprint', _blueprint, 'actor', None, 10), shown=False)
    st.add_prop(Prop('mist', _fogband, 'fg'))
    st.props['mist'].alpha = .85
    _emit(st, 3, 'sparkle', (0, 1280), (DK + 20, 520))


# ================================================================================================ REGION 5: Bamboo Highlands
GR = 262                                    # ground of the highlands (high enough to stay above the captions)
PAG_H = 160                                 # height of the shogun's pagoda tower


def _vrope(n, p):
    n.col((.62, .46, .24))
    p.line = Line(points=[0, 0, 0, 0], width=5)
    n.g.add(p.line)


def _bell(n, p):
    n.col((.30, .20, .10))
    n.rect(-3, 0, 6, 34)
    n.col((.92, .72, .22))
    n.ell(0, -14, 44, 50)
    n.rect(-22, -34, 44, 8)
    n.col((1, .9, .5))
    n.ell(-8, -6, 8, 22)


def _bell_up(p, t):
    p.arot = 5 * math.sin(t * 1.3)


def _scrollp(n, p):
    n.col((.94, .88, .70))
    n.rect(-22, -9, 44, 18)
    n.col((.7, .22, .2))
    n.rect(-24, -11, 5, 22)
    n.rect(19, -11, 5, 22)
    n.rect(-3, -9, 6, 18)


def _brush(n, p):
    n.col((.45, .30, .16))
    n.rect(-4, -40, 8, 80)
    n.col((.97, .97, 1.0))
    n.tri(-9, 40, 9, 40, 0, 82)
    n.col((.2, .2, .26))
    n.tri(-5, 40, 5, 40, 0, 58)


def _canvas(n, p):
    n.col((.96, .92, .78))
    n.rect(-90, -66, 180, 132)
    n.col((.45, .45, .5))
    n.rect(-94, -70, 188, 5)
    n.rect(-94, 65, 188, 5)
    n.col((.25, .50, .22))
    for x in (-52, -14, 26, 62):
        n.rect(x - 4, -56, 8, 112)
        for y in (-28, 8, 40):
            n.rect(x - 6, y, 12, 4)


def _canvas_ropes(n, p):
    n.col((.78, .16, .14), .95)
    n.line([-80, 50, -40, 10, 0, 44, 40, -6, 80, 36], 5)
    n.line([-70, -30, -20, -10, 30, -36, 78, -20], 5)
    n.line([-34, 56, -34, -56], 4)
    n.line([40, 56, 52, -56], 4)


def _sway_layer(st, rnd, count, wr, hr, col, amp, ph, y0=GR - 20, z0=-100):
    lay = Node()
    lay.push()
    tr = lay.tr(0, 0)
    for i in range(count):
        x, w, h = rnd.uniform(-40, 1320), rnd.uniform(*wr), rnd.uniform(*hr)
        lay.col(col)
        lay.rect(x - w / 2, y0, w, h)
        lay.col((col[0] * .6, col[1] * .6, col[2] * .6))
        for yy in range(int(y0 + 70), int(y0 + h), 95):
            lay.rect(x - w / 2 - 1, yy, w + 2, 5)
        lay.col((col[0] * 1.2, min(1, col[1] * 1.25), col[2] * 1.1), .8)
        for yy in range(int(y0 + 120), int(y0 + h), 190):
            lay.ell(x + w * 1.3, yy, w * 3.2, w * 1.0)
    lay.pop()
    st.layers['bg'].add(lay.g)
    st.updaters.append(lambda t, dt: setattr(tr, 'xy', (math.sin(t * .7 + ph) * amp, 0)))


def _bamboo_set(st, stops, ground, tint):
    rnd = random.Random(131)
    n = bg_node(st)
    gradient(n, stops, -100, 830, 60)
    n.col((1, 1, .85), .12)
    for i in range(6):
        n.ell(640, 520, 1100 - i * 160, 900 - i * 130)
    _sway_layer(st, rnd, 16, (14, 22), (480, 720), (.30, .50, .34), 4, 0.0)
    _sway_layer(st, rnd, 12, (20, 30), (520, 760), (.24, .44, .28), 7, 1.7)
    g = bg_node(st)
    g.col(ground)
    g.rect(-800, -400, 2900, 400 + GR)
    g.col((ground[0] * 1.25, ground[1] * 1.2, ground[2] * 1.1))
    g.ell(600, GR - 18, 1500, 60)
    g.col((.62, .58, .48), .7)
    g.ell(640, GR - 24, 900, 40)
    g.col((.62, .14, .12))                                                       # the temple gate, far right
    for dx in (-90, 90):
        g.rect(1090 + dx - 12, GR - 10, 24, 250)
    g.rect(980, GR + 210, 220, 22)
    g.rect(1000, GR + 168, 180, 16)
    g.col((.20, .16, .14))
    g.tri(960, GR + 232, 1220, GR + 232, 1090, GR + 290)
    g.col((.40, .36, .32))
    g.rect(300, GR - 6, 40, 50)                                                  # a stone lantern
    g.rect(292, GR + 44, 56, 12)
    g.col((1, .85, .5))
    g.rect(310, GR + 12, 20, 22)
    st.add_prop(Prop('bell', _bell, 'bg', _bell_up))
    st.props['bell'].x, st.props['bell'].y = 1090, GR + 205
    st.add_prop(Prop('trap', _vrope, 'bg'), shown=False)
    st.v.trap_on = 0.0

    def trap(t, dt):                                                              # the rope trap: from the sky to Piko's feet
        r = st.props.get('trap')
        if r is None or not r.shown:
            return
        if st.v.trap_on > .5 and 'piko' in st.actors:
            p = st.actors['piko']
            x, y = p.pos()
            r.line.points = [x, H + 40, x, y + p.r * .95]
        else:
            r.line.points = [0, 0, 0, 0]
    st.updaters.append(trap)
    _emit(st, 2, 'leaf', (0, 1280), (560, 700))
    f = bg_node(st, 'fg')
    f.col(tint[:3], tint[3])
    f.rect(-800, -800, 2900, 2400)


def set_bamboo(st):
    _bamboo_set(st, [(-100, (.50, .62, .40)), (300, (.74, .84, .58)), (820, (.88, .94, .74))], (.30, .46, .22), (1, .9, .5, .06))


def set_bamboo_day(st):
    _bamboo_set(st, [(-100, (.40, .66, .46)), (300, (.66, .86, .62)), (820, (.80, .94, .78))], (.28, .48, .24), (1, 1, .8, .04))
    st.add_prop(Prop('scroll', _scrollp, 'actor', None, 8), shown=False)
    st.add_prop(Prop('brush', _brush, 'actor', None, 9), shown=False)
    st.add_prop(Prop('canvas', _canvas, 'actor', None, 8), shown=False)
    st.add_prop(Prop('canvasropes', _canvas_ropes, 'actor', None, 9), shown=False)


def _pagoda(n, p):
    T = (PAG_H - 32) / 2.0
    for k in range(2):
        w = 190 - k * 36
        y = k * T
        n.col((.30, .20, .16))
        n.rect(-w / 2 + 14, y, w - 28, T * .6)
        n.col((.62, .16, .14))
        n.rect(-w / 2 + 14, y + T * .16, w - 28, T * .1)
        n.col((.14, .12, .16))
        n.tri(-w / 2 - 30, y + T * .6, w / 2 + 30, y + T * .6, 0, y + T * 1.02)
    n.col((.95, .78, .22))
    n.rect(-3, 2 * T, 6, 32)


def _ropes3(n, p):
    n.col((.78, .60, .32))
    for x in (-95, 0, 95):
        n.line([x, 0, x * .45, -p.drop], 4)


def set_roof(st):
    rnd = random.Random(137)
    n = bg_node(st)
    gradient(n, [(-100, (.05, .05, .14)), (350, (.10, .10, .26)), (820, (.04, .05, .16))], -100, 830, 60)
    n.col((1, .98, .85), .12)
    n.ell(300, 560, 190, 190)
    n.col((1, .98, .88))
    n.ell(300, 560, 92, 92)
    n.col((1, 1, 1), .8)
    for i in range(40):
        n.ell(rnd.uniform(0, 1280), rnd.uniform(380, 710), 3, 3)
    n.col((.04, .08, .08))
    for x in range(-40, 1340, 90):
        n.rect(x, GR - 20, rnd.uniform(16, 26), rnd.uniform(380, 600))
    g = bg_node(st)
    g.col((.16, .12, .18))
    g.rect(-800, -400, 2900, 400 + GR)
    g.col((.26, .20, .28))
    for r_ in range(5):
        for x in range(-60, 1340, 60):
            g.ell(x + (r_ % 2) * 30, GR - 6 - r_ * 40, 64, 26)
    g.col((.40, .32, .44))
    g.rect(-800, GR - 8, 2900, 6)
    pg = Prop('shtower', _pagoda, 'bg')
    pg.x, pg.y = 980, GR
    st.add_prop(pg)
    rp = Prop('ropes', _ropes3, 'bg', None, 0, drop=760 - (GR + PAG_H))
    rp.x, rp.y = 970, 760
    st.add_prop(rp)
    for x in (120, 1180):
        g.col((.35, .22, .14))
        g.rect(x - 4, GR, 8, 190)
        g.col((1, .8, .35), .22)
        g.ell(x, GR + 200, 170, 170)
        g.col((1, .8, .35))
        g.ell(x, GR + 200, 40, 52)
    _emit(st, 2, 'leaf', (0, 1280), (560, 700))
    f = bg_node(st, 'fg')
    f.col((.2, .2, .6), .08)
    f.rect(-800, -800, 2900, 2400)


def _sc_roll(n, p):
    n.col((.94, .88, .70))
    n.rect(-24, -10, 48, 20)
    n.col((.7, .22, .2))
    n.rect(-26, -12, 5, 24)
    n.rect(21, -12, 5, 24)
    n.col((.85, .2, .2))
    n.rect(-4, -10, 8, 20)


def _incense(n, p):
    n.col((.35, .22, .14))
    n.ell(0, 0, 70, 22)
    n.rect(-26, 0, 52, 30)
    n.col((.85, .7, .3))
    n.rect(-3, 30, 6, 40)


def set_temple(st):
    rnd = random.Random(139)
    n = bg_node(st)
    gradient(n, [(-100, (.30, .20, .12)), (350, (.52, .38, .22)), (820, (.34, .24, .14))], -100, 830, 60)
    for k in range(4):                                                           # paper-screen windows with the dawn behind
        x = 190 + k * 300
        n.col((1, .9, .6))
        n.rect(x - 110, 320, 220, 300)
        n.col((.30, .20, .12))
        for gx in range(-110, 111, 55):
            n.rect(x + gx - 3, 320, 6, 300)
        for gy in range(320, 621, 75):
            n.rect(x - 110, gy - 3, 220, 6)
        n.col((1, .8, .4), .12)
        n.ell(x, 470, 330, 380)
    n.col((.62, .16, .14))
    n.rect(40, 520, 60, 150)
    n.rect(1180, 520, 60, 150)
    g = bg_node(st)
    g.col((.46, .34, .18))
    g.rect(-800, -400, 2900, 400 + GR)
    g.col((.56, .44, .26))
    for x in range(-60, 1340, 100):
        g.rect(x, GR - 100, 4, 100)
    g.rect(-800, GR - 6, 2900, 6)
    ic = Prop('incense', _incense, 'bg')
    ic.x, ic.y = 640, GR - 8
    st.add_prop(ic)
    for k in (1, 2):
        st.add_prop(Prop('sc%d' % k, _sc_roll, 'actor', None, 9), shown=False)
    _emit(st, 5, 'incense', (630, 650), (GR + 60, GR + 100))
    f = bg_node(st, 'fg')
    f.col((1, .7, .3), .07)
    f.rect(-800, -800, 2900, 2400)


# ================================================================================================ REGION 6: Frozen Gorge
GF = 262                                    # the frozen lake


def _sled(n, p):
    n.col((.40, .26, .14))
    n.rect(-70, 0, 140, 12)
    n.col((.30, .19, .10))
    n.tri(70, 0, 104, 36, 70, 12)
    n.rect(-60, -10, 8, 12)
    n.rect(40, -10, 8, 12)
    n.col((.78, .82, .88))
    n.rect(-80, -14, 170, 6)
    n.tri(88, -14, 104, 14, 88, -8)


def _icesheet(n, p):
    n.col((.78, .92, 1.0), .5)
    n.rect(-150, -14, 300, 28)
    n.col((1, 1, 1), .7)
    n.rect(-150, 9, 300, 5)
    n.line([-110, 8, -70, -6, -30, 6, 20, -8, 70, 4, 120, -6], 3)
    n.line([-20, 8, -6, -12, 14, 8], 2)


def _glow(n, p):
    for k in range(6):
        n.col((1, .72, .25), .10 + .03 * k)
        n.ell(0, 0, 150 - k * 22, 150 - k * 22)
    n.col((1, .95, .7), .55)
    n.ell(0, 0, 40, 40)


def _bowl(n, p):
    n.col((.62, .38, .22))
    n.ell(0, 0, 70, 44)
    n.col((.85, .55, .28))
    n.ell(0, 8, 62, 22)
    n.col((.92, .72, .35))
    n.ell(0, 14, 52, 10)
    n.col((.4, .26, .15))
    n.rect(-22, -26, 44, 8)


def _throne(n, p):
    n.col((.55, .78, .98), .85)
    n.rect(-70, 0, 140, 80)
    n.rect(-70, 80, 30, 150)
    n.rect(40, 80, 30, 150)
    n.col((.85, .96, 1.0), .9)
    for dx, h in ((-55, 190), (0, 250), (55, 190)):
        n.tri(dx - 24, 200, dx, 200 + h * .55, dx + 24, 200)
    n.col((1, 1, 1), .5)
    n.rect(-62, 6, 10, 70)
    n.col((.42, .62, .85))
    n.rect(-90, -6, 180, 14)


def _icewall(st, rnd, tone, floor_h=GF):
    n = bg_node(st)
    gradient(n, tone, -100, 830, 60)
    n.col((.86, .92, 1.0), .9)
    for x in range(-80, 1360, 150):                                             # far snowy peaks
        h = rnd.uniform(220, 440)
        n.tri(x - 110, floor_h, x + 110, floor_h, x + rnd.uniform(-30, 30), floor_h + h)
    n.col((.62, .78, .92))
    for x in range(-80, 1360, 170):
        h = rnd.uniform(120, 260)
        n.tri(x - 140, floor_h, x + 140, floor_h, x, floor_h + h)
    g = bg_node(st)
    g.col((.74, .88, .98))
    g.rect(-800, -400, 2900, 400 + floor_h)
    g.col((.88, .96, 1.0), .8)
    g.rect(-800, floor_h - 6, 2900, 8)
    for i in range(16):
        g.col((1, 1, 1), .35)
        g.ell(rnd.uniform(0, 1280), rnd.uniform(40, floor_h - 14), rnd.uniform(80, 220), 6)
    g.col((.55, .72, .88), .8)
    for i in range(8):
        x, y = rnd.uniform(0, 1280), rnd.uniform(30, floor_h - 20)
        g.line([x, y, x + rnd.uniform(-60, 60), y - rnd.uniform(10, 40), x + rnd.uniform(-90, 90), y - rnd.uniform(30, 60)], 2)
    return n, g


def set_gorge(st, heavy=False):
    rnd = random.Random(149)
    if heavy:
        n, g = _icewall(st, rnd, [(-100, (.50, .60, .74)), (300, (.66, .74, .84)), (820, (.46, .54, .70))])
    else:
        n, g = _icewall(st, rnd, [(-100, (.62, .78, .92)), (300, (.82, .91, .98)), (820, (.56, .72, .92))])
    st.add_prop(Prop('sled', _sled, 'actor', None, 2), shown=False)
    st.add_prop(Prop('sheet', _icesheet, 'actor', None, 7), shown=False)
    st.add_prop(Prop('glow', _glow, 'fg'), shown=False)
    st.add_prop(Prop('line', _vrope, 'fg'), shown=False)
    st.v.line_on = 0.0

    def fish(t, dt):                                                              # the Frost Pig's fishing line to Zuzu
        ln = st.props.get('line')
        if ln is None or not ln.shown:
            return
        if st.v.line_on > .5 and 'fp' in st.actors and 'zuzu' in st.actors and st.actors['fp'].shown:
            a, b = st.actors['fp'].pos(), st.actors['zuzu'].pos()
            ln.line.points = [a[0] - 26, a[1] + 56, (a[0] + b[0]) / 2.0, max(b[1], a[1]) + 20, b[0], b[1] + 28]
        else:
            ln.line.points = [0, 0, 0, 0]
    st.updaters.append(fish)
    _emit(st, 22 if heavy else 10, 'snow', (0, 1280), (690, 720))
    _emit(st, 8 if heavy else 2, 'blow', (-40, 200), (200, 680))
    f = bg_node(st, 'fg')
    f.col((1, 1, 1), .16 if heavy else .05)
    f.rect(-800, -800, 2900, 2400)
    if heavy:
        for k in range(8):
            f.col((1, 1, 1), .10)
            f.rect(-200 + k * 190, 120 + (k * 97) % 520, 420, 6)


def set_blizzard(st):
    set_gorge(st, True)


def _icecastle(n, p):
    rnd = random.Random(7)
    for row, (w, y, cols) in enumerate(((340, 0, 4), (270, 70, 3), (200, 140, 2))):
        bw = w / cols
        for c in range(cols):
            x0 = -w / 2 + c * bw
            n.col((.60 + .06 * row, .84, 1.0), .72)
            n.rect(x0 + 2, y + 2, bw - 4, 66)
            n.col((.90, .98, 1.0), .7)
            n.rect(x0 + 8, y + 8, 8, 54)
            n.col((.40, .66, .90), .7)
            n.rect(x0 + 2, y + 2, bw - 4, 5)
    n.col((.90, .98, 1.0), .8)
    for dx in (-80, 0, 80):
        n.tri(dx - 30, 210, dx, 280 + abs(dx) * .1, dx + 30, 210)


def set_citadel(st):
    rnd = random.Random(151)
    n, g = _icewall(st, rnd, [(-100, (.62, .78, .92)), (300, (.82, .91, .98)), (820, (.56, .72, .92))])
    cs = Prop('citadel', _icecastle, 'bg')
    cs.x, cs.y = 1030, GF
    st.add_prop(cs)
    for k, x in enumerate((70, 140, 210)):                                       # the Owl Court's banners
        g.col((.55, .5, .45))
        g.rect(x - 3, GF, 6, 150 + k * 20)
        g.col((.35, .55, .95))
        g.tri(x, GF + 150 + k * 20, x + 56, GF + 128 + k * 20, x, GF + 100 + k * 20)
        g.col((1, 1, 1))
        g.ell(x + 20, GF + 128 + k * 20, 12, 12)
    _emit(st, 10, 'snow', (0, 1280), (690, 720))
    f = bg_node(st, 'fg')
    f.col((1, 1, 1), .05)
    f.rect(-800, -800, 2900, 2400)


def set_court(st):
    rnd = random.Random(157)
    n = bg_node(st)
    gradient(n, [(-100, (.05, .08, .20)), (350, (.10, .16, .36)), (820, (.05, .08, .22))], -100, 830, 60)
    for x in (120, 380, 900, 1160):                                              # ice pillars
        n.col((.40, .62, .90), .55)
        n.rect(x - 34, GF, 68, 520)
        n.col((.85, .96, 1.0), .55)
        n.rect(x - 24, GF, 10, 520)
        n.col((.55, .8, 1.0), .12)
        n.ell(x, 420, 240, 380)
    n.col((.85, .96, 1.0), .7)
    for x in range(-60, 1340, 80):
        n.tri(x - 36, 730, x + 36, 730, x + rnd.uniform(-10, 10), 730 - rnd.uniform(70, 150))
    g = bg_node(st)
    g.col((.10, .16, .34))
    g.rect(-800, -400, 2900, 400 + GF)
    g.col((.40, .60, .88), .5)
    g.rect(-800, GF - 6, 2900, 8)
    g.col((.7, .88, 1.0), .18)
    for i in range(10):
        g.ell(rnd.uniform(0, 1280), rnd.uniform(30, GF - 20), rnd.uniform(100, 260), 8)
    th = Prop('throne', _throne, 'bg')
    th.x, th.y = 900, GF
    st.add_prop(th)
    st.add_prop(Prop('bowl', _bowl, 'actor', None, 9), shown=False)
    _emit(st, 5, 'glimmer', (0, 1280), (GF + 10, 680))
    f = bg_node(st, 'fg')
    f.col((.3, .5, 1.0), .08)
    f.rect(-800, -800, 2900, 2400)


# ================================================================================================ REGION 7: Lava Ridge
GL = 262                                    # the basalt ledge


def _tntcrate(n, p):
    n.col((.62, .22, .16))
    n.rect(-24, -24, 48, 48)
    n.col((.40, .12, .09))
    n.rect(-24, -24, 48, 5)
    n.rect(-24, 19, 48, 5)
    n.line([-22, -22, 22, 22], 4)
    n.line([-22, 22, 22, -22], 4)
    n.col((1, .95, .8))
    n.rect(-16, -5, 32, 11)
    n.col((.2, .1, .08))
    n.line([-14, 1, 14, 1], 3)
    n.col((.9, .8, .4))
    n.line([0, 24, 6, 36, 14, 38], 3)
    n.col((1, .7, .2))
    n.ell(14, 38, 9, 9)


def _dynamite(n, p):
    n.col((.82, .16, .14))
    n.rect(-6, -26, 12, 52)
    n.col((.95, .88, .7))
    n.rect(-6, -4, 12, 8)
    n.col((.2, .15, .1))
    n.line([0, 26, 5, 36, 12, 38], 3)
    n.col((1, .8, .3))
    n.ell(12, 38, 8, 8)


def _cart7(n, p):
    n.col((.30, .32, .38))
    n.quad(-62, 30, 62, 30, 52, -22, -52, -22)
    n.col((.42, .44, .52))
    n.rect(-62, 26, 124, 8)
    n.col((.55, .38, .22))
    for x in (-34, 0, 34):
        n.ell(x, 4, 8, 8)
    n.col((.14, .13, .15))
    n.ell(-34, -26, 34, 34)
    n.ell(34, -26, 34, 34)
    n.col((.55, .56, .62))
    n.ell(-34, -26, 12, 12)
    n.ell(34, -26, 12, 12)


def _cartbars(n, p):
    n.col((.30, .30, .34))
    n.rect(-58, 30, 116, 6)
    n.rect(-58, 94, 116, 6)
    for x in range(-50, 51, 20):
        n.rect(x - 3, 30, 6, 70)


def _rock_throne(n, p):
    n.col((.12, .10, .12))
    n.rect(-80, 0, 160, 70)
    n.rect(-80, 70, 36, 160)
    n.rect(44, 70, 36, 160)
    n.tri(-90, 230, -44, 230, -66, 300)
    n.tri(44, 230, 90, 230, 66, 300)
    n.col((1, .5, .12))
    n.line([-60, 5, -50, 40, -62, 90, -56, 200], 3)
    n.line([60, 5, 52, 50, 64, 120, 58, 210], 3)
    n.line([-70, 30, 70, 34], 3)


def _letter(n, p):
    for k in range(4):
        n.col((1, .85, .4), .08 + .06 * k)
        n.ell(0, 0, 130 - k * 26, 130 - k * 26)
    n.col((1, .96, .8))
    n.rect(-26, -18, 52, 36)
    n.col((.9, .75, .5))
    n.tri(-26, 18, 26, 18, 0, -2)
    n.col((.85, .2, .15))
    n.ell(0, -2, 10, 10)


def _nest(n, p):
    n.col((.40, .26, .14))
    n.ell(0, 0, 250, 70)
    n.col((.30, .20, .10))
    for k in range(14):
        x = -110 + k * 17
        n.line([x, 0, x + 40, 18 + (k % 3) * 4], 3)
    n.col((.52, .36, .2))
    n.ell(0, 16, 230, 30)


def _pool7(n, p):
    n.col((.28, .27, .30))
    for dx, dy, w, h in ((-90, 0, 120, 50), (0, 6, 150, 60), (92, 0, 120, 46), (-30, 24, 90, 40), (50, 26, 100, 40)):
        n.ell(dx, dy, w, h)
    n.col((.42, .40, .44))
    for dx, dy, w, h in ((-80, 16, 50, 14), (10, 30, 60, 14), (90, 14, 46, 12)):
        n.ell(dx, dy, w, h)
    n.col((1, .5, .15), .5)
    n.line([-60, 4, -20, 14, 20, 0, 70, 12], 2)


def _lava_bg(st, rnd, stops, floor_col, crack=True):
    n = bg_node(st)
    gradient(n, stops, -100, 830, 60)
    n.col((.10, .07, .09))
    for x in range(-60, 1340, 190):                                               # volcano silhouettes
        h = rnd.uniform(260, 470)
        n.tri(x - 190, GL, x + 190, GL, x + rnd.uniform(-30, 30), GL + h)
    n.col((1, .55, .15), .55)
    for x in range(40, 1340, 380):                                                # rivers of lava down the slopes
        pts = [x, GL + rnd.uniform(230, 360)]
        for k in range(1, 6):
            pts += [pts[-2] + rnd.uniform(-34, 34), pts[-1] - 36 - rnd.uniform(0, 24)]
        n.line(pts, 6)
        n.col((1, .85, .4), .5)
        n.line(pts, 2)
        n.col((1, .55, .15), .55)
    n.col((.16, .12, .12), .9)
    n.rect(-800, -400, 2900, 400 + GL)
    g = bg_node(st)
    g.col(floor_col)
    g.rect(-800, -400, 2900, 400 + GL)
    if crack:
        g.col((1, .5, .12), .75)
        for i in range(14):
            x, y = rnd.uniform(-20, 1300), rnd.uniform(40, GL - 24)
            g.line([x, y, x + rnd.uniform(-70, 70), y - rnd.uniform(6, 30), x + rnd.uniform(-110, 110), y - rnd.uniform(20, 50)], 3)
    g.col((.30, .24, .24))
    g.rect(-800, GL - 8, 2900, 10)
    return n, g


def _pulse_glow(p, t):
    p.alpha = .7 + .3 * math.sin(t * 1.7 + p.t0)


def _hot(n, p):
    for k in range(6):
        n.col((1, .45, .1), .035)
        n.ell(0, 0, 1700 - k * 230, 640 - k * 85)


def set_lavaridge(st):
    rnd = random.Random(163)
    n, g = _lava_bg(st, rnd, [(-100, (.14, .05, .09)), (250, (.62, .22, .12)), (430, (.96, .56, .22)), (820, (.30, .12, .20))], (.14, .10, .11))
    for k, (x, y) in enumerate(((1010, GL + 24), (1064, GL + 24), (1037, GL + 70), (1120, GL + 24), (1092, GL + 70))):         # the TNT the pigs hammer on
        c = Prop('tntc%d' % (k + 1), _tntcrate, 'bg')
        c.x, c.y = x, y
        st.add_prop(c)
    pm = Prop('hot', _hot, 'fg', _pulse_glow)
    pm.x, pm.y = 640, 360
    st.add_prop(pm)
    _emit(st, 8, 'ember', (0, 1280), (GL, 640))
    _emit(st, 3, 'ash', (0, 1280), (690, 720))
    f = bg_node(st, 'fg')
    f.col((1, .5, .15), .06)
    f.rect(-800, -800, 2900, 2400)


def set_forge(st):
    rnd = random.Random(167)
    n, g = _lava_bg(st, rnd, [(-100, (.06, .03, .06)), (300, (.30, .10, .10)), (820, (.08, .04, .10))], (.14, .10, .11))
    g.col((.06, .05, .06))                                                          # the gap: a lake of lava below the ledge
    g.rect(980, -400, 220, 400 + GL)
    g.col((1, .42, .08))
    g.rect(980, -400, 220, 400 + GL - 90)
    g.col((1, .75, .25), .8)
    for i in range(7):
        g.ell(990 + (i * 33) % 200, GL - 120 + (i * 17) % 60, 60, 12)
    g.col((.2, .15, .16))
    g.rect(-60, GL - 6, 1040, 8)                                                     # (the ledge) and the far side
    g.col((.14, .10, .11))
    g.rect(1200, -400, 300, 400 + GL)
    g.col((.30, .24, .24))
    g.rect(1200, GL - 8, 300, 10)
    g.col((.26, .22, .24))                                                           # the rails with their sleepers, across the gap
    g.rect(-60, GL + 4, 1560, 6)
    g.col((.40, .32, .22))
    for x in range(-40, 1500, 54):
        g.rect(x, GL - 4, 14, 8)
    g.col((.18, .13, .12))                                                           # a forge building, left
    g.rect(40, GL, 230, 190)
    g.tri(20, GL + 190, 290, GL + 190, 155, GL + 260)
    g.col((1, .55, .15))
    g.rect(110, GL, 90, 90)
    g.col((1, .85, .4), .8)
    g.rect(125, GL + 10, 60, 60)
    st.add_prop(Prop('cart', _cart7, 'actor', None, 3), shown=False)
    st.add_prop(Prop('cbars', _cartbars, 'actor', None, 7), shown=False)
    st.add_prop(Prop('tnt1', _tntcrate, 'actor', None, 5), shown=False)
    st.add_prop(Prop('bait', _letter, 'actor', None, 4), shown=False)
    st.add_prop(Prop('pool', _pool7, 'bg', None, 1), shown=False)
    pm = Prop('hot', _hot, 'fg', _pulse_glow)
    pm.x, pm.y = 640, 360
    st.add_prop(pm)
    _emit(st, 10, 'ember', (900, 1280), (GL - 60, 560))
    f = bg_node(st, 'fg')
    f.col((.5, .1, .1), .08)
    f.rect(-800, -800, 2900, 2400)


def set_rim(st):
    rnd = random.Random(173)
    n, g = _lava_bg(st, rnd, [(-100, (.14, .05, .09)), (250, (.66, .24, .12)), (430, (.98, .58, .24)), (820, (.32, .12, .20))], (.14, .10, .11))
    g.col((1, .45, .1))
    g.ell(330, GL - 60, 640, 120)                                                    # the crater's lava lake
    g.col((1, .8, .35), .7)
    g.ell(330, GL - 52, 500, 60)
    g.col((.14, .10, .11))
    g.rect(-800, -400, 2900, 400 + GL - 110)
    th = Prop('throne', _rock_throne, 'bg')
    th.x, th.y = 1020, GL
    st.add_prop(th)
    for k in range(3):
        st.add_prop(Prop('dyn%d' % (k + 1), _dynamite, 'actor', None, 9))
    st.add_prop(Prop('pool', _pool7, 'bg', None, 1), shown=False)
    st.props['pool'].x, st.props['pool'].y = 1000, GL + 8

    def juggle(t, dt):                                                               # Magmaw juggles three sticks of TNT
        m = st.actors.get('magmaw')
        if m is None or not m.shown or m.pose != 'idle':
            for k in (1, 2, 3):
                st.props['dyn%d' % k].alpha = 0.0
            return
        x, y = m.pos()
        for k in (1, 2, 3):
            a = t * 3.2 + k * 2.09
            d = st.props['dyn%d' % k]
            d.alpha = 1.0
            d.x, d.y = x + 70 * math.cos(a), y + 150 + 46 * math.sin(a)
            d.rot = math.degrees(a) * 2
    st.updaters.append(juggle)
    pm = Prop('hot', _hot, 'fg', _pulse_glow)
    pm.x, pm.y = 640, 360
    st.add_prop(pm)
    _emit(st, 10, 'ember', (0, 1280), (GL, 640))
    _emit(st, 3, 'ash', (0, 1280), (690, 720))
    f = bg_node(st, 'fg')
    f.col((1, .5, .15), .06)
    f.rect(-800, -800, 2900, 2400)


def set_nest(st):
    rnd = random.Random(179)
    n = bg_node(st)
    gradient(n, [(-100, (.30, .16, .20)), (260, (.86, .50, .40)), (420, (1.0, .78, .55)), (820, (.46, .30, .44))], -100, 830, 60)
    n.col((.16, .11, .14))
    for x in range(-60, 1340, 210):
        n.tri(x - 220, GL, x + 220, GL, x + rnd.uniform(-40, 40), GL + rnd.uniform(200, 380))
    n.col((1, .85, .6), .3)
    n.ell(900, 470, 220, 220)
    g = bg_node(st)
    g.col((.20, .15, .16))
    g.rect(-800, -400, 2900, 400 + GL)
    g.col((.30, .24, .24))
    g.rect(-800, GL - 8, 2900, 10)
    nest = Prop('nest', _nest, 'bg')
    nest.x, nest.y = 700, GL + 12
    st.add_prop(nest)
    st.add_prop(Prop('letter', _letter, 'actor', None, 10), shown=False)
    _emit(st, 6, 'ash', (0, 1280), (690, 720))
    _emit(st, 4, 'ember', (500, 900), (GL + 20, 500))
    f = bg_node(st, 'fg')
    f.col((1, .6, .3), .06)
    f.rect(-800, -800, 2900, 2400)


SETS = dict(hilltop=set_hilltop, canopy=set_canopy, understory=set_understory, pigcamp=set_pigcamp, logbridge=set_logbridge, clearing=set_clearing,
            hollow=set_hollow, lab=set_lab, nightcap=set_nightcap, burrow=set_burrow,
            crystalcave=set_crystalcave, deepchamber=set_deepchamber, throne=set_throne, colony=set_colony,
            swamp=set_swamp, shack=set_shack, river=set_river, stilt=set_stilt, dock=set_dock,
            bamboo=set_bamboo, bamboo_day=set_bamboo_day, roof=set_roof, temple=set_temple,
            gorge=set_gorge, blizzard=set_blizzard, citadel=set_citadel, court=set_court,
            lavaridge=set_lavaridge, forge=set_forge, rim=set_rim, nest=set_nest)
def _camp(net_hang=False):
    """The camp as it stands at the end of the capture (used again after the level, for the rescue)."""
    c = [(0, 'set', 'pigcamp'), (0, 'at', 'zuzu', 205, _g(49)), (0, 'pose', 'zuzu', 'idle'), (0, 'look', 'zuzu', 1, 0)]
    if net_hang:
        c += [(0, 'at', 'net', 560, 430), (0, 'show', 'rope'), (0, 'tw', 'set', 'swing', 12, .01), (0, 'at', 'piko', 560, 430), (0, 'attach', 'piko', 'net', 0, -4),
              (0, 'pose', 'piko', 'dangle'), (0, 'at', 'netf', 0, 0), (0, 'attach', 'netf', 'net', 0, 0),
              (0, 'at', 'pig1', 705, 270), (0, 'at', 'pig2', 835, 270), (0, 'flip', 'pig1', 1), (0, 'flip', 'pig2', -1),
              (0, 'at', 'cage', 1010, 306)]
    return c


CHOREO_CAP1_A = {
    0: _camp()[:4] + [(0, 'at', 'piko', 60, _g(52)), (0, 'pose', 'piko', 'idle')],
    1: [(0, 'pose', 'piko', 'run'), (0, 'tw', 'piko', 'x', 560, 1.7, 'in'),
        (0, 'at', 'net', 560, 800), (0, 'show', 'rope'), (0, 'at', 'netf', 0, 0), (0, 'attach', 'netf', 'net', 0, 0),
        (1.15, 'tw', 'net', 'y', 292, .6, 'in'),
        (1.78, 'attach', 'piko', 'net', 0, -6), (1.78, 'pose', 'piko', 'dangle'), (1.78, 'shake', 7, .3), (1.78, 'fx', 'dust', 560, GC, 10),
        (2.3, 'tw', 'net', 'y', 430, 1.1, 'out'), (3.2, 'tw', 'set', 'swing', 26, .8)],
    2: [(0, 'tw', 'set', 'swing', 24, .3)],
    3: [(0, 'hop', 'zuzu', 16, .5), (0, 'look', 'zuzu', 1, .3)],
    4: [(0, 'tw', 'set', 'swing', 20, .3)],
    5: [(0, 'at', 'pig1', 1420, 270), (0, 'at', 'pig2', 1550, 270), (0, 'flip', 'pig1', -1), (0, 'flip', 'pig2', -1),
        (0, 'pose', 'pig1', 'walk'), (0, 'pose', 'pig2', 'walk'),
        (0, 'move', 'pig1', 705, 270, 3.6, 'out'), (0, 'move', 'pig2', 835, 270, 3.6, 'out'),
        (0, 'at', 'cage', 1700, 306), (0, 'attach', 'cage', 'pig2', 160, 36), (3.7, 'pose', 'pig1', 'idle'), (3.7, 'pose', 'pig2', 'idle'),
        (3.7, 'flip', 'pig2', 1)],
    6: [(0, 'tw', 'set', 'swing', 16, .3), (0, 'look', 'zuzu', 1, .1)],
    7: [(0, 'hop', 'zuzu', 12, .4), (0, 'look', 'zuzu', 1, .4)],
}
CHOREO_CAP1_B = {
    0: _camp(True) + [(1.0, 'pose', 'zuzu', 'sling'), (1.0, 'flip', 'zuzu', 1),
                      (2.0, 'at', 'pebble', 262, 338), (2.0, 'move', 'pebble', 560, 500, .5, 'lin'),
                      (2.5, 'hide', 'pebble'), (2.5, 'tw', 'set', 'cut', 1, .01), (2.5, 'fx', 'dust', 560, 500, 8), (2.5, 'tw', 'set', 'swing', 0, .01),
                      (2.5, 'pose', 'zuzu', 'idle'),
                      (2.55, 'tw', 'net', 'x', 745, .6, 'inout'), (2.55, 'tw', 'net', 'y', 378, .6, 'in'), (2.55, 'tw', 'net', 'rot', 0, .3, 'out'),
                      (3.17, 'detach', 'piko'), (3.17, 'pose', 'piko', 'idle'), (3.17, 'tw', 'piko', 'y', 372, .01),
                      (3.17, 'shake', 12, .5), (3.17, 'fx', 'dust', 745, GC + 40, 14),
                      (3.17, 'pose', 'pig1', 'dazed'), (3.17, 'pose', 'pig2', 'dazed'),
                      (3.17, 'tw', 'net', 'alpha', 0, .6, 'lin'), (3.17, 'tw', 'netf', 'alpha', 0, .6, 'lin'), (3.17, 'hop', 'piko', 30, .5)],
    1: [(0, 'pose', 'piko', 'reach'), (0, 'hop', 'piko', 22, .5), (.8, 'hop', 'piko', 16, .4), (0, 'hide', 'net'), (0, 'hide', 'netf')],
    2: [(0, 'pose', 'zuzu', 'run'), (0, 'tw', 'zuzu', 'x', 560, 2.2, 'inout'), (2.2, 'pose', 'zuzu', 'idle')],
}

CHOREO_BOSS1_A = {
    0: [(0, 'set', 'logbridge'), (0, 'at', 'piko', 330, GB + 60), (0, 'at', 'zuzu', 215, GB + 57), (0, 'look', 'piko', 1, .6), (0, 'look', 'zuzu', 1, .6),
        (0, 'at', 'mudlog', 960, 600), (0, 'attach', 'mudlog', 'logtower', 0, TOWER_H + 62), (0, 'flip', 'mudlog', -1), (0, 'pose', 'mudlog', 'chew')],
    1: [(1.0, 'hop', 'mudlog', 8, .35), (3.0, 'hop', 'mudlog', 8, .35), (0, 'look', 'piko', 1, 1), (0, 'look', 'zuzu', 1, 1)],
    2: [(0, 'hop', 'piko', 10, .4)],
    3: [(0, 'hop', 'piko', 14, .4), (.2, 'look', 'zuzu', 1, .2)],
    4: [(0, 'hop', 'mudlog', 10, .4)],
    5: [(0, 'look', 'zuzu', 1, 0)],
    6: [(0, 'hop', 'mudlog', 30, .4), (.35, 'shake', 11, .6), (.35, 'fx', 'dust', 960, MUD + 20, 12), (.35, 'fx', 'dust', 960, MUD + 20, 8),
        (.35, 'tw', 'logtower', 'rot', 3.5, .3, 'out'), (.7, 'tw', 'logtower', 'rot', -3.0, .4), (1.15, 'tw', 'logtower', 'rot', 2.2, .4),
        (1.6, 'tw', 'logtower', 'rot', -1.2, .4), (2.05, 'tw', 'logtower', 'rot', 0, .4),
        (.4, 'tw', 'piko', 'rot', 6, .2, 'out'), (.6, 'tw', 'piko', 'rot', 0, .3), (.4, 'tw', 'zuzu', 'rot', -6, .2, 'out'), (.6, 'tw', 'zuzu', 'rot', 0, .3)],
    7: [(0, 'tw', 'logtower', 'oy', -22, 3.5, 'lin')],
    8: [(0, 'hop', 'mudlog', 16, .4), (0, 'pose', 'piko', 'crack'), (0, 'look', 'piko', 0, 0)],
}
CHOREO_BOSS1_B = {
    0: [(0, 'set', 'logbridge'), (0, 'at', 'piko', 330, GB + 60), (0, 'at', 'zuzu', 215, GB + 57), (0, 'look', 'piko', 1, .5), (0, 'look', 'zuzu', 1, .5),
        (0, 'at', 'mudlog', 960, 600), (0, 'attach', 'mudlog', 'logtower', 0, TOWER_H + 62), (0, 'flip', 'mudlog', -1), (0, 'pose', 'mudlog', 'dazed'),
        (0, 'tw', 'logtower', 'oy', -170, .01), (0, 'tw', 'logtower', 'rot', 5, .01),
        (1.0, 'tw', 'logtower', 'rot', -9, 1.1, 'in'), (1.0, 'shake', 5, 1.0),
        (2.15, 'hide', 'logtower'), (2.15, 'detach', 'mudlog'), (2.15, 'shake', 14, .8), (2.15, 'fx', 'dust', 960, MUD + 10, 18), (2.15, 'fx', 'dust', 980, MUD + 10, 10),
        (2.15, 'at', 'log1', 940, 470), (2.15, 'at', 'log2', 990, 420), (2.15, 'at', 'log3', 950, 370), (2.15, 'at', 'log4', 985, 320),
        (2.15, 'at', 'log5', 945, 270), (2.15, 'at', 'log6', 985, 230),
        (2.15, 'tw', 'log1', 'y', MUD + 6, 1.2, 'in'), (2.15, 'tw', 'log1', 'x', 780, 1.2, 'out'), (2.15, 'tw', 'log1', 'rot', -160, 1.2, 'lin'),
        (2.15, 'tw', 'log2', 'y', MUD + 4, 1.1, 'in'), (2.15, 'tw', 'log2', 'x', 1150, 1.1, 'out'), (2.15, 'tw', 'log2', 'rot', 200, 1.1, 'lin'),
        (2.15, 'tw', 'log3', 'y', MUD + 10, 1.0, 'in'), (2.15, 'tw', 'log3', 'x', 860, 1.0, 'out'), (2.15, 'tw', 'log3', 'rot', 120, 1.0, 'lin'),
        (2.15, 'tw', 'log4', 'y', MUD + 8, .95, 'in'), (2.15, 'tw', 'log4', 'x', 1090, .95, 'out'), (2.15, 'tw', 'log4', 'rot', -110, .95, 'lin'),
        (2.15, 'tw', 'log5', 'y', MUD + 6, .85, 'in'), (2.15, 'tw', 'log5', 'x', 900, .85, 'out'), (2.15, 'tw', 'log5', 'rot', 80, .85, 'lin'),
        (2.15, 'tw', 'log6', 'y', MUD + 4, .8, 'in'), (2.15, 'tw', 'log6', 'x', 1040, .8, 'out'), (2.15, 'tw', 'log6', 'rot', -60, .8, 'lin'),
        (2.15, 'tw', 'mudlog', 'y', MUD + 68, 1.0, 'in'), (2.15, 'tw', 'mudlog', 'x', 1000, 1.0, 'out'), (3.2, 'pose', 'mudlog', 'slump'),
        (3.2, 'fx', 'dust', 1000, MUD + 30, 10), (3.2, 'shake', 6, .3), (3.4, 'hop', 'piko', 12, .4)],
    1: [(0, 'tw', 'mudlog', 'y', MUD + 64, .4)],
    2: [(0, 'pose', 'piko', 'reach'), (0, 'hop', 'piko', 12, .4), (.9, 'pose', 'piko', 'idle'), (.9, 'look', 'piko', 1, 0)],
}
CHOREO_END1 = {
    0: [(0, 'set', 'clearing'), (0, 'at', 'piko', 500, 340), (0, 'at', 'zuzu', 650, 335), (0, 'pose', 'piko', 'sit'), (0, 'pose', 'zuzu', 'sit'),
        (0, 'flip', 'zuzu', -1)],
    1: [(0, 'look', 'piko', 0, 1), (0, 'look', 'zuzu', 0, 1)],
    2: [(0, 'pose', 'piko', 'reach'), (0, 'look', 'piko', 0, 1)],
    3: [(0, 'pose', 'piko', 'sit'), (0, 'look', 'piko', 1, 0), (0, 'look', 'zuzu', -.5, 0)],
    4: [(0, 'at', 'map', 572, 392), (0, 'tw', 'map', 'y', 410, .6, 'out'), (0, 'pose', 'zuzu', 'reach')],
    5: [(0, 'look', 'zuzu', 0, -.5), (.3, 'look', 'piko', -.5, -.5)],
    6: [(0, 'hop', 'piko', 14, .4), (0, 'look', 'piko', -.5, 0)],
    7: [(0, 'look', 'zuzu', 0, 0), (0, 'hop', 'zuzu', 6, .3)],
    8: [(0, 'hide', 'map'), (0, 'pose', 'zuzu', 'idle'), (0, 'flip', 'zuzu', 1), (0, 'look', 'piko', 1, 0),
        (.2, 'tw', 'piko', 'y', 300, .3, 'out'), (.2, 'tw', 'zuzu', 'y', 297, .3, 'out'),
        (.5, 'pose', 'piko', 'walk'), (.5, 'pose', 'zuzu', 'walk'), (.5, 'tw', 'piko', 'x', 1230, 5.0, 'lin'), (.5, 'tw', 'zuzu', 'x', 1340, 5.0, 'lin'),
        (0, 'tw', 'mist', 'alpha', 1.0, 5.2, 'lin')],
}

def _land(mush, t, big=False):
    """A bouncy cap squashes when a chick lands on it."""
    k = .93 if big else .88
    return [(t, 'tw', mush, 'sy', k, .12, 'out'), (t + .12, 'tw', mush, 'sy', 1.0, .25, 'out')]


CHOREO_OPEN2 = {
    0: [(0, 'set', 'hollow'), (0, 'at', 'piko', 300, 358), (0, 'at', 'zuzu', 200, 355), (0, 'look', 'piko', 1, .3), (0, 'look', 'zuzu', 1, .3)],
    1: ([(0, 'move', 'piko', 520, 418, .8), (0, 'hop', 'piko', 90, .8), (.5, 'move', 'zuzu', 450, 415, .8), (.5, 'hop', 'zuzu', 90, .8),
         (1.8, 'move', 'piko', 840, 368, .9), (1.8, 'hop', 'piko', 100, .9), (2.3, 'move', 'zuzu', 745, 365, .9), (2.3, 'hop', 'zuzu', 100, .9)]
        + _land('mush2', .8) + _land('mush2', 1.3) + _land('mush3', 2.7) + _land('mush3', 3.2)),
    3: [(0, 'hop', 'piko', 12, .3), (.35, 'hop', 'piko', 12, .3), (.7, 'hop', 'piko', 12, .3), (0, 'pose', 'piko', 'dizzy'), (1.4, 'pose', 'piko', 'idle')],
    4: [(0, 'at', 'sp1', 1400, 392), (0, 'flip', 'sp1', -1), (0, 'pose', 'sp1', 'walk'), (0, 'move', 'sp1', 1060, 392, 2.2, 'out'),
        (2.3, 'pose', 'sp1', 'idle'), (2.3, 'hop', 'piko', 10, .3)],
    5: [(0, 'hop', 'sp1', 10, .3)],
    6: [(0, 'pose', 'sp1', 'wave'), (0, 'at', 'cloud', 1010, 420), (0, 'move', 'cloud', 760, 385, 1.1, 'lin'), (1.1, 'tw', 'cloud', 'alpha', 0, .6, 'lin'),
        (1.0, 'fx', 'puff', 745, 385, 6), (1.0, 'pose', 'zuzu', 'dizzy')],
    8: [(0, 'tw', 'zuzu', 'rot', -85, .6, 'in'), (0, 'tw', 'zuzu', 'y', 352, .6, 'in'), (0, 'pose', 'sp1', 'idle'),
        (.3, 'at', 'cart', 330, 346), (.3, 'at', 'sp2', 430, 350), (.3, 'at', 'sp3', 255, 350), (.3, 'pose', 'sp2', 'walk'), (.3, 'pose', 'sp3', 'walk'),
        (.3, 'move', 'cart', 745, 346, 1.5, 'out'), (.3, 'move', 'sp2', 645, 350, 1.5, 'out'), (.3, 'move', 'sp3', 555, 350, 1.5, 'out'),
        (1.9, 'attach', 'zuzu', 'cart', 0, 62), (1.9, 'pose', 'sp2', 'walk'),
        (2.0, 'move', 'cart', 1500, 346, 3.0, 'in'), (2.0, 'move', 'sp2', 1400, 350, 3.0, 'in'), (2.0, 'move', 'sp3', 1310, 350, 3.0, 'in'),
        (2.0, 'hop', 'sp1', 14, .3), (2.5, 'hop', 'sp1', 14, .3)],
    9: [(0, 'pose', 'piko', 'reach'), (0, 'hop', 'piko', 24, .4), (.5, 'hop', 'piko', 20, .4)],
    10: [(0, 'at', 'finch', 860, 880), (0, 'pose', 'finch', 'flap'), (0, 'move', 'finch', 860, 452, .9, 'in'), (.9, 'attach', 'finch', 'piko', 0, 82),
         (.9, 'pose', 'finch', 'idle'), (.9, 'shake', 6, .25), (.9, 'fx', 'feather', 860, 440, 6), (.9, 'pose', 'piko', 'idle')],
}
CHOREO_CAP2_A = {
    0: [(0, 'set', 'lab'), (0, 'at', 'zuzu', 640, 285), (0, 'pose', 'zuzu', 'sleep'), (0, 'at', 'piko', 210, 530), (0, 'at', 'finch', 330, 506),
        (0, 'look', 'piko', 1, -.6), (0, 'look', 'finch', 1, -.6)],
    1: [(0, 'hop', 'piko', 8, .3)], 2: [(0, 'hop', 'piko', 6, .3)], 3: [(0, 'hop', 'finch', 8, .3)], 4: [(0, 'hop', 'piko', 10, .3)],
    5: [(0, 'hop', 'finch', 10, .3), (0, 'hop', 'finch', 10, .3)],
}
_FL = [(300 + 90 * i, 430 + (i % 3) * 55) for i in range(8)]
CHOREO_CAP2_B = {
    0: ([(0, 'set', 'lab'), (0, 'at', 'zuzu', 640, 285), (0, 'pose', 'zuzu', 'sleep'), (0, 'at', 'sp1', 930, 272), (0, 'flip', 'sp1', -1), (0, 'pose', 'sp1', 'snort'),
         (.6, 'show', 'roof'), (.6, 'shake', 10, .8), (.6, 'fx', 'dust', 640, 690, 16), (.6, 'fx', 'glass', 640, 690, 10)]
        + [c for i in range(8) for c in ((.8 + .12 * i, 'at', 'f%d' % (i + 1), 560 + 20 * i, 800), (.8 + .12 * i, 'pose', 'f%d' % (i + 1), 'flap'),
                                          (.8 + .12 * i, 'move', 'f%d' % (i + 1), _FL[i][0], _FL[i][1], 1.0, 'out'))]),
    1: [(0, 'pose', 'sp1', 'wave'), (0, 'hop', 'sp1', 16, .35), (.5, 'hop', 'sp1', 16, .35)]
       + [(0, 'move', 'f%d' % (i + 1), _FL[i][0] + (90 if i % 2 else -90), _FL[i][1] + (30 if i % 3 else -30), 1.8, 'inout') for i in range(8)],
    2: [(0, 'at', 'piko', 640, 900), (0, 'pose', 'piko', 'fall'), (0, 'tw', 'piko', 'y', 470, .7, 'in'), (.7, 'pose', 'piko', 'idle'),
        (.7, 'tw', 'jar', 'alpha', 0, .2, 'lin'), (.7, 'fx', 'glass', 640, 480, 16), (.7, 'fx', 'puff', 640, 380, 5), (.7, 'shake', 12, .5),
        (.9, 'tw', 'piko', 'y', 292, .45, 'in'), (1.4, 'fx', 'dust', 640, 250, 6),
        (.8, 'pose', 'zuzu', 'dizzy'), (.8, 'tw', 'zuzu', 'rot', -360, .9, 'out'), (.8, 'move', 'zuzu', 500, 285, .9, 'out'),
        (1.8, 'tw', 'zuzu', 'rot', 0, .01), (1.8, 'pose', 'zuzu', 'yawn')],
    3: [(0, 'pose', 'zuzu', 'yawn')],
    4: [(0, 'hop', 'piko', 14, .4), (.6, 'hop', 'piko', 14, .4)]
       + [(0, 'move', 'f%d' % (i + 1), _FL[i][0] + (-70 if i % 2 else 70), _FL[i][1] + (-25 if i % 3 else 25), 2.4, 'inout') for i in range(8)],
    5: [(0, 'pose', 'zuzu', 'yawn')],
}
_BOSS2_CAST = [(0, 'at', 'piko', 270, 358), (0, 'at', 'zuzu', 170, 355), (0, 'at', 'finch', 360, 334), (0, 'look', 'piko', 1, .4), (0, 'look', 'zuzu', 1, .4),
               (0, 'look', 'finch', 1, .3), (0, 'at', 'sporelord', 900, 412), (0, 'flip', 'sporelord', -1), (0, 'pose', 'sporelord', 'float')]
CHOREO_BOSS2_A = {
    0: [(0, 'set', 'nightcap')] + _BOSS2_CAST,
    1: _land('bigcap', 0, True) + _land('bigcap', 1.7, True) + [(0, 'fx', 'puff', 900, 420, 4), (1.7, 'fx', 'puff', 900, 420, 3)],
    2: [(0, 'hop', 'sporelord', 14, .4)], 3: [(0, 'hop', 'finch', 14, .4)], 4: [(0, 'hop', 'zuzu', 8, .3)],
}
CHOREO_BOSS2_B = {
    0: [(0, 'set', 'nightcap')] + _BOSS2_CAST + [(1.0, 'fx', 'puff', 900, 430, 8), (1.0, 'fx', 'puff', 860, 470, 6), (1.0, 'shake', 14, .6),
                                                  (1.0, 'tw', 'sporelord', 'capea', 0, 1.2, 'lin'), (1.4, 'pose', 'sporelord', 'slump'), (1.4, 'tw', 'sporelord', 'y', 396, .8, 'in')],
    1: [(0, 'tw', 'sporelord', 'y', 396, .01)] + _land('bigcap', 0, True),
    2: [(0, 'hop', 'finch', 10, .3)], 3: [(0, 'hop', 'sporelord', 6, .3)],
}
_PARTY = [(x, BF + 28) for x in (140, 230, 560, 990, 1090, 1170)]
CHOREO_END2 = {
    0: [(0, 'set', 'burrow'), (0, 'at', 'zuzu', 700, BF + 57), (0, 'at', 'piko', 880, BF + 60), (0, 'at', 'finch', 470, BF + 36), (0, 'at', 'elder', 330, BF + 44),
        (0, 'look', 'zuzu', -.6, 0), (0, 'look', 'piko', -.6, 0)] + [(0, 'at', 'f%d' % (i + 1), _PARTY[i][0], _PARTY[i][1]) for i in range(6)],
    1: [(i * .35, 'hop', 'f%d' % (i + 1), 24, .45) for i in range(6)] + [(2.2 + i * .3, 'hop', 'f%d' % (i + 1), 24, .45) for i in range(6)]
       + [(.5, 'at', 'medal1', 360, BF + 112), (.5, 'move', 'medal1', 700, BF + 142, 1.4, 'inout'), (1.9, 'attach', 'medal1', 'zuzu', 18, -4), (1.9, 'pose', 'zuzu', 'reach'),
          (1.9, 'fx', 'sparkle', 700, BF + 130, 8), (2.8, 'pose', 'zuzu', 'idle')],
    2: [(0, 'hop', 'elder', 8, .3)], 3: [(0, 'hop', 'zuzu', 10, .3)], 4: [(0, 'hop', 'elder', 8, .3), (0, 'hop', 'f3', 18, .4)],
    5: [(0, 'at', 'medal2', 480, BF + 110), (0, 'move', 'medal2', 880, BF + 180, 1.4, 'inout'), (1.4, 'attach', 'medal2', 'piko', -6, 80), (1.4, 'hop', 'piko', 16, .4),
        (1.6, 'fx', 'sparkle', 880, BF + 180, 8)] + [(i * .4, 'hop', 'f%d' % (i + 1), 22, .45) for i in range(6)],
    6: [(0, 'hop', 'finch', 8, .3)] + [(.2 + i * .35, 'hop', 'f%d' % (i + 1), 20, .45) for i in range(6)],
    7: [(0, 'hop', 'piko', 8, .3)], 8: [(0, 'hop', 'finch', 10, .3)] + [(.1 + i * .3, 'hop', 'f%d' % (i + 1), 22, .45) for i in range(6)],
}

def _hang(names_xs, y=640):
    """Bats hanging upside down from the ceiling."""
    c = []
    for nm, x in names_xs:
        c += [(0, 'at', nm, x, y), (0, 'tw', nm, 'rot', 180, .01), (0, 'pose', nm, 'hang')]
    return c


CHOREO_OPEN3 = {
    0: [(0, 'set', 'crystalcave'), (0, 'at', 'piko', 110, 310), (0, 'at', 'zuzu', 30, 307), (0, 'pose', 'piko', 'walk'), (0, 'pose', 'zuzu', 'walk'),
        (0, 'tw', 'piko', 'x', 200, 2.4, 'lin'), (0, 'tw', 'zuzu', 'x', 120, 2.4, 'lin'), (0, 'look', 'piko', 0, 1), (0, 'look', 'zuzu', 0, 1)]
       + _hang([('b1', 200), ('b2', 420), ('b3', 640), ('b4', 980), ('b5', 1150)]) + _hang([('vesper', 830)], 596),
    1: [(0, 'tw', 'piko', 'x', 470, 5.6, 'lin'), (0, 'tw', 'zuzu', 'x', 380, 5.6, 'lin'), (1.0, 'fx', 'glimmer', 900, 300, 6)],
    2: [(0, 'pose', 'piko', 'idle'), (0, 'pose', 'zuzu', 'idle'), (0, 'look', 'zuzu', 0, 1), (0, 'fx', 'note', 300, 520, 3), (0, 'fx', 'note', 700, 480, 3),
        (.8, 'fx', 'note', 1000, 520, 3)],
    3: [(0, 'look', 'piko', 0, 1), (0, 'shake', 5, .8), (0, 'fx', 'dust', 400, 690, 8), (0, 'fx', 'dust', 700, 690, 8)],
    4: [(0, 'tw', 'cracks', 'alpha', 1, 1.4, 'lin'), (0, 'shake', 4, .6), (1.5, 'fx', 'glimmer', 1060, 300, 10)],
    5: [(0, 'hop', 'b2', 4, .3), (0, 'hop', 'b3', 4, .3), (0, 'shake', 3, .6)],
    6: [(0, 'tw', 'vesper', 'rot', 0, 1.4, 'inout'), (0, 'tw', 'vesper', 'y', 450, 1.8, 'inout'), (0, 'tw', 'vesper', 'x', 760, 1.8, 'inout'),
        (.9, 'pose', 'vesper', 'spread'), (1.4, 'fx', 'sparkle', 760, 480, 6)],
    8: [(0, 'hop', 'piko', 14, .4)], 9: [(0, 'look', 'zuzu', 1, 0)],
}
CHOREO_CAP3_A = {
    0: [(0, 'set', 'deepchamber'), (0, 'at', 'piko', 830, 292), (0, 'at', 'zuzu', 170, 289), (0, 'look', 'piko', 1, .3), (0, 'look', 'zuzu', 1, 0)],
    1: [(.2, 'pose', 'piko', 'reach'), (.2, 'at', 'estone', 900, 372), (.6, 'move', 'estone', 866, 352, .6, 'out'), (1.2, 'attach', 'estone', 'piko', 34, 18),
        (1.2, 'pose', 'piko', 'idle'), (1.4, 'shake', 9, 1.0), (1.4, 'fx', 'dust', 700, 690, 10), (1.4, 'fx', 'dust', 1000, 690, 10),
        (2.4, 'at', 'gcage', 830, 900), (2.4, 'tw', 'gcage', 'y', LF + 88, .5, 'in'), (2.9, 'shake', 12, .5), (2.9, 'fx', 'glass', 830, LF + 160, 12), (2.9, 'pose', 'piko', 'scream'),
        (3.2, 'at', 'cp1', 1400, LF + 40), (3.2, 'at', 'cp2', 1520, LF + 40), (3.2, 'flip', 'cp1', -1), (3.2, 'flip', 'cp2', -1),
        (3.2, 'pose', 'cp1', 'walk'), (3.2, 'pose', 'cp2', 'walk'), (3.2, 'move', 'cp1', 960, LF + 40, 1.6, 'out'), (3.2, 'move', 'cp2', 1080, LF + 40, 1.6, 'out'),
        (4.8, 'pose', 'cp1', 'idle'), (4.8, 'pose', 'cp2', 'idle')],
    2: [(0, 'hop', 'cp1', 10, .3)], 3: [(0, 'pose', 'piko', 'scream')],
    4: [(0, 'pose', 'zuzu', 'freeze'), (.4, 'at', 'vesper', 300, 900), (.4, 'pose', 'vesper', 'fly'), (.4, 'move', 'vesper', 300, LF + 62, 1.1, 'out'),
        (1.5, 'pose', 'vesper', 'spread'), (1.5, 'fx', 'sparkle', 300, LF + 90, 6)],
    6: [(0, 'pose', 'zuzu', 'idle'), (0, 'hop', 'zuzu', 10, .3)], 7: [(0, 'hop', 'vesper', 6, .3), (0, 'fx', 'note', 300, LF + 200, 4)],
}
CHOREO_CAP3_B = {
    0: [(0, 'set', 'deepchamber'), (0, 'at', 'piko', 830, 292), (0, 'pose', 'piko', 'scream'), (0, 'at', 'estone', 864, 310), (0, 'attach', 'estone', 'piko', 34, 18),
        (0, 'at', 'gcage', 830, LF + 88), (0, 'at', 'zuzu', 170, 289), (0, 'at', 'vesper', 300, LF + 62), (0, 'pose', 'vesper', 'spread'),
        (0, 'at', 'cp1', 960, LF + 40), (0, 'at', 'cp2', 1080, LF + 40), (0, 'flip', 'cp1', -1), (0, 'flip', 'cp2', -1)]
       + _hang([('b1', 420), ('b2', 620), ('b3', 820), ('b4', 1020)])
       + [(.8, 'fx', 'note', 420, 600, 3), (1.0, 'fx', 'note', 620, 625, 3), (1.2, 'fx', 'note', 820, 610, 3), (1.4, 'fx', 'note', 1020, 600, 3), (.8, 'shake', 3, 2.4),
          (1.8, 'pose', 'zuzu', 'sing'), (1.8, 'fx', 'note', 170, 360, 4), (2.8, 'fx', 'note', 200, 380, 4), (3.6, 'fx', 'note', 240, 350, 4),
          (2.4, 'at', 'ring1', 190, 330), (2.4, 'tw', 'ring1', 'sx', 14, 2.0, 'out'), (2.4, 'tw', 'ring1', 'sy', 14, 2.0, 'out'), (2.4, 'tw', 'ring1', 'alpha', 0, 2.0, 'lin'),
          (4.4, 'tw', 'gcage', 'alpha', 0, .15, 'lin'), (4.4, 'fx', 'glass', 830, LF + 120, 20), (4.4, 'shake', 14, .6),
          (4.4, 'pose', 'cp1', 'dazed'), (4.4, 'pose', 'cp2', 'dazed'), (4.4, 'move', 'cp1', 1200, LF + 40, 1.0, 'out'), (4.4, 'move', 'cp2', 1300, LF + 40, 1.2, 'out'),
          (4.5, 'pose', 'piko', 'reach'), (4.5, 'hop', 'piko', 20, .4), (5.2, 'pose', 'zuzu', 'idle')],
    1: [(0, 'hop', 'piko', 12, .3), (0, 'pose', 'piko', 'idle'), (0, 'pose', 'zuzu', 'idle')],
    2: [(0, 'look', 'zuzu', -1, .2), (0, 'hop', 'zuzu', 8, .3)],
}
_PRISM = [(0, 'set', 'throne'), (0, 'at', 'piko', 250, 292), (0, 'at', 'zuzu', 150, 289), (0, 'at', 'vesper', 440, 440), (0, 'pose', 'vesper', 'fly'),
          (0, 'at', 'prism', 900, 374), (0, 'flip', 'prism', -1), (0, 'look', 'piko', 1, .3), (0, 'look', 'zuzu', 1, .3)]
CHOREO_BOSS3_A = {
    0: list(_PRISM),
    1: [(0, 'fx', 'glimmer', 900, 420, 8), (0, 'hop', 'prism', 8, .4)],
    2: [(0, 'at', 'prism2', 900, 374), (0, 'at', 'prism3', 900, 374), (0, 'flip', 'prism2', -1), (0, 'flip', 'prism3', -1),
        (0, 'tw', 'prism2', 'alpha', 0, .01), (0, 'tw', 'prism3', 'alpha', 0, .01), (.05, 'tw', 'prism2', 'alpha', .5, 1.0), (.05, 'tw', 'prism3', 'alpha', .5, 1.0),
        (.1, 'move', 'prism2', 690, 374, 1.2, 'inout'), (.1, 'move', 'prism3', 1110, 374, 1.2, 'inout'), (0, 'hop', 'prism', 12, .4)],
    3: [(0, 'at', 'shadow', 900, LF + 108)],
    4: [(0, 'hop', 'piko', 10, .3)], 5: [(0, 'fx', 'note', 440, 440, 6), (0, 'fx', 'sparkle', 690, 374, 6)],
}
CHOREO_BOSS3_B = {
    0: list(_PRISM) + [(0, 'at', 'prism2', 690, 374), (0, 'at', 'prism3', 1110, 374), (0, 'tw', 'prism2', 'alpha', .5, .01), (0, 'tw', 'prism3', 'alpha', .5, .01),
                       (0, 'flip', 'prism2', -1), (0, 'flip', 'prism3', -1), (0, 'at', 'shadow', 900, LF + 108),
                       (1.0, 'fx', 'sparkle', 900, 374, 10), (1.0, 'shake', 10, .6), (1.0, 'tw', 'prism2', 'alpha', 0, .5), (1.0, 'tw', 'prism3', 'alpha', 0, .5),
                       (1.4, 'tw', 'gtower', 'rot', -7, .8, 'in'), (2.2, 'hide', 'gtower'), (2.2, 'shake', 14, 1.4), (2.2, 'pose', 'prism', 'dazed')]
       + [(2.2 + .25 * k, 'fx', 'glass', 960 + 14 * (k % 4), 520 - 40 * k, 7) for k in range(7)],
    1: [(0, 'pose', 'prism', 'dazed')], 2: [(0, 'hop', 'zuzu', 6, .3)],
}
CHOREO_END3 = {
    0: [(0, 'set', 'colony'), (0, 'at', 'piko', 800, CF + 60), (0, 'at', 'zuzu', 640, CF + 57), (0, 'at', 'vesper', 500, CF + 62), (0, 'pose', 'vesper', 'idle'),
        (0, 'look', 'piko', -.5, 0), (0, 'look', 'zuzu', -.5, 0)] + _hang([('b%d' % (i + 1), x) for i, x in enumerate((150, 330, 540, 760, 960, 1140))]),
    1: [c for i, x in enumerate((250, 470, 810, 1030)) for c in ((i * .6, 'at', 'es%d' % (i + 1), 1350, 520), (i * .6, 'move', 'es%d' % (i + 1), x, CF + 128, 1.3, 'inout'),
                                                                 (i * .6 + 1.3, 'fx', 'sparkle', x, CF + 150, 8))] + [(2.5, 'tw', 'set', 'music', 6, .5)],
    2: [(0, 'hop', 'vesper', 6, .3)], 3: [(0, 'hop', 'zuzu', 8, .3)], 4: [(0, 'hop', 'vesper', 4, .3)],
    5: [(0, 'at', 'estone', 520, CF + 150), (0, 'move', 'estone', 690, CF + 128, 1.2, 'inout'), (1.2, 'attach', 'estone', 'zuzu', 18, -4), (1.2, 'fx', 'sparkle', 690, CF + 120, 8)],
    6: [(0, 'hop', 'piko', 12, .4)], 7: [(0, 'look', 'zuzu', 0, 0), (0, 'hop', 'zuzu', 6, .3)],
    8: [(0, 'pose', 'vesper', 'spread'), (0, 'flip', 'vesper', 1), (0, 'tw', 'mist', 'alpha', .9, 5.0, 'lin')],
}

CHOREO_OPEN4 = {
    0: [(0, 'set', 'swamp'), (0, 'at', 'piko', 150, DK + 60), (0, 'at', 'zuzu', 260, DK + 57), (0, 'look', 'piko', 1, .2), (0, 'look', 'zuzu', 1, .2)],
    1: [(0, 'fx', 'gas', 700, WL + 10, 5), (1.5, 'fx', 'gas', 900, WL + 10, 5), (3.0, 'fx', 'gas', 500, WL + 10, 5), (0, 'fx', 'bubble', 600, WL, 6)],
    2: [(0, 'pose', 'piko', 'reach'), (1.8, 'pose', 'piko', 'idle')],
    3: [(0, 'hop', 'zuzu', 8, .3)],
    4: [(0, 'at', 'sk1', 1500, WL + 4), (0, 'flip', 'sk1', -1), (0, 'at', 'heron', 1500, WL + 86), (0, 'attach', 'heron', 'sk1', 0, 86), (0, 'flip', 'heron', -1),
        (0, 'pose', 'heron', 'pole'), (0, 'move', 'sk1', 740, WL + 4, 4.0, 'out')],
    5: [(0, 'hop', 'heron', 5, .3)], 6: [(0, 'hop', 'piko', 8, .3)],
    7: [(0, 'pose', 'heron', 'laugh'), (2.0, 'pose', 'heron', 'pole')],
}
CHOREO_CAP4_A = {
    0: [(0, 'set', 'shack'), (0, 'at', 'piko', 160, DK + 60), (0, 'at', 'zuzu', 300, DK + 57), (0, 'look', 'piko', 1, .2), (0, 'look', 'zuzu', 1, .2)],
    1: [(.5, 'move', 'zuzu', 560, WL + 81, 1.0, 'inout'), (.5, 'hop', 'zuzu', 60, 1.0),
        (1.7, 'tw', 'flog', 'y', WL - 45, 1.2, 'in'), (1.7, 'tw', 'zuzu', 'y', WL - 30, 1.2, 'in'), (1.7, 'pose', 'zuzu', 'scream'), (1.7, 'fx', 'splash', 560, WL, 14), (2.2, 'shake', 5, .3),
        (2.5, 'at', 'bp1', 900, DK + 38), (2.5, 'flip', 'bp1', -1), (2.5, 'pose', 'bp1', 'walk'), (2.5, 'move', 'bp1', 660, DK + 38, 1.3, 'out'), (3.8, 'pose', 'bp1', 'wave'),
        (3.6, 'at', 'barrel', 560, 520), (3.6, 'tw', 'barrel', 'y', WL + 10, .5, 'in'), (4.05, 'attach', 'zuzu', 'barrel', 0, 30), (4.1, 'fx', 'splash', 560, WL, 12), (4.1, 'shake', 8, .4)],
    2: [(0, 'hop', 'bp1', 8, .3)],
    3: [(0, 'pose', 'piko', 'run'), (0, 'tw', 'piko', 'x', 470, .6, 'in'), (0, 'at', 'heron', 40, DK + 66), (0, 'pose', 'heron', 'stand'), (0, 'move', 'heron', 330, DK + 66, .8, 'in'),
        (.8, 'tw', 'piko', 'x', 350, .4, 'out'), (.8, 'pose', 'piko', 'scream'), (1.3, 'pose', 'piko', 'idle'), (0, 'move', 'barrel', 1180, WL + 10, 7.0, 'inout'),
        (1.0, 'move', 'bp1', 1500, DK + 38, 3.0, 'in')],
    4: [(0, 'hop', 'heron', 6, .3)], 5: [(0, 'hop', 'piko', 8, .3)],
    6: [(0, 'at', 'sk1', 330, WL + 4), (0, 'attach', 'heron', 'sk1', -95, 86), (.6, 'attach', 'piko', 'sk1', 45, 74), (.6, 'hop', 'piko', 50, .6)],
}
CHOREO_CAP4_B = {
    0: [(0, 'set', 'river'), (0, 'at', 'sk1', 300, WL + 4), (0, 'at', 'sk2', 130, WL + 4), (0, 'at', 'sk3', -60, WL + 4),
        (0, 'at', 'heron', 300, WL + 86), (0, 'attach', 'heron', 'sk1', -95, 86), (0, 'pose', 'heron', 'pole'), (0, 'at', 'piko', 300, WL + 78), (0, 'attach', 'piko', 'sk1', 45, 74),
        (0, 'at', 'h2', 130, WL + 80), (0, 'attach', 'h2', 'sk2', 0, 80), (0, 'pose', 'h2', 'pole'), (0, 'at', 'h3', -60, WL + 80), (0, 'attach', 'h3', 'sk3', 0, 80), (0, 'pose', 'h3', 'pole'),
        (0, 'at', 'barrel', 860, WL + 10), (0, 'at', 'zuzu', 860, WL + 40), (0, 'attach', 'zuzu', 'barrel', 0, 30), (0, 'pose', 'zuzu', 'sleep')],
    1: [(0, 'move', 'sk1', 720, WL + 4, 6.0, 'inout'), (0, 'move', 'sk2', 560, WL + 4, 6.0, 'inout'), (0, 'move', 'sk3', 380, WL + 4, 6.0, 'inout'),
        (0, 'move', 'barrel', 1010, WL + 10, 4.0, 'lin'), (4.0, 'tw', 'barrel', 'rot', -38, 1.0, 'in'), (4.0, 'tw', 'barrel', 'y', WL - 30, 1.0, 'in'),
        (4.0, 'fx', 'splash', 1010, WL, 10), (4.2, 'shake', 6, .4),
        (4.9, 'detach', 'zuzu'), (4.9, 'pose', 'zuzu', 'fall'), (4.9, 'move', 'zuzu', 740, WL + 78, .9, 'out'), (4.9, 'hop', 'zuzu', 110, .9),
        (5.0, 'tw', 'barrel', 'y', -250, 1.6, 'in'), (5.8, 'attach', 'zuzu', 'sk1', -10, 71), (5.8, 'pose', 'zuzu', 'dizzy'), (5.8, 'fx', 'splash', 740, WL + 20, 8)],
    2: [(0, 'pose', 'zuzu', 'idle')], 3: [(0, 'hop', 'piko', 8, .3)],
}
_STILT = [(0, 'set', 'stilt'), (0, 'at', 'heron', 200, WL + 86), (0, 'attach', 'heron', 'sk1', -115, 86), (0, 'pose', 'heron', 'pole'),
          (0, 'at', 'piko', 360, WL + 78), (0, 'attach', 'piko', 'sk1', 60, 74), (0, 'at', 'zuzu', 250, WL + 75), (0, 'attach', 'zuzu', 'sk1', -10, 71),
          (0, 'at', 'bogmire', 930, WL + 52), (0, 'flip', 'bogmire', -1), (0, 'pose', 'bogmire', 'idle'), (0, 'look', 'piko', 1, .4), (0, 'look', 'zuzu', 1, .4)]
CHOREO_BOSS4_A = {
    0: list(_STILT),
    1: [(0, 'pose', 'bogmire', 'belch'), (0, 'fx', 'gas', 900, WL + 200, 6), (1.4, 'fx', 'gas', 860, WL + 190, 6), (2.6, 'fx', 'gas', 930, WL + 200, 6), (3.2, 'pose', 'bogmire', 'idle')],
    2: [(0, 'hop', 'bogmire', 10, .4)], 3: [(0, 'hop', 'heron', 6, .3)], 4: [(0, 'hop', 'piko', 8, .3)], 5: [(0, 'hop', 'zuzu', 8, .3), (0, 'fx', 'gas', 700, WL + 200, 4)],
}
CHOREO_BOSS4_B = {
    0: list(_STILT) + [(.8, 'fx', 'fire', 930, WL + 120, 12), (.8, 'fx', 'fire', 930, WL + 200, 8), (.8, 'shake', 16, .9), (.8, 'move', 'bogmire', 990, 900, 1.5, 'out'),
                       (.8, 'tw', 'bogmire', 'rot', 720, 1.5, 'lin'), (2.4, 'move', 'bogmire', 1060, WL + 52, 1.0, 'in'), (3.4, 'tw', 'bogmire', 'rot', 0, .01),
                       (3.4, 'fx', 'splash', 1060, WL, 18), (3.4, 'shake', 8, .4), (3.6, 'pose', 'bogmire', 'dazed')],
    1: [(0, 'hop', 'bogmire', 6, .3)], 2: [(0, 'hop', 'heron', 6, .3)],
}
CHOREO_END4 = {
    0: [(0, 'set', 'dock'), (0, 'at', 'piko', 560, DK + 60), (0, 'at', 'zuzu', 700, DK + 57), (0, 'at', 'heron', 900, DK + 66), (0, 'at', 'h2', 150, DK + 53), (0, 'at', 'h3', 1150, DK + 53),
        (0, 'look', 'piko', .4, 0), (0, 'look', 'zuzu', .4, 0), (0, 'flip', 'heron', -1), (0, 'flip', 'h3', -1)],
    1: [(0, 'tw', 'mist', 'alpha', .04, 5.0, 'lin')] + [(i * .7, 'hop', 'h2', 10, .3) for i in range(4)] + [(.35 + i * .7, 'hop', 'h3', 10, .3) for i in range(4)],
    2: [(0, 'hop', 'heron', 6, .3)], 3: [(0, 'hop', 'piko', 8, .3)],
    4: [(0, 'pose', 'heron', 'laugh'), (2.0, 'pose', 'heron', 'stand')],
    5: [(0, 'at', 'blueprint', 700, DK + 150), (0, 'pose', 'zuzu', 'reach')],
    6: [(0, 'hop', 'zuzu', 6, .3)], 7: [(0, 'hop', 'piko', 8, .3)], 8: [(0, 'hop', 'zuzu', 10, .3), (0, 'hop', 'piko', 10, .3)],
}

CHOREO_OPEN5 = {
    0: [(0, 'set', 'bamboo'), (0, 'at', 'piko', 120, GR + 60), (0, 'at', 'zuzu', 40, GR + 57), (0, 'pose', 'piko', 'walk'), (0, 'pose', 'zuzu', 'walk'),
        (0, 'tw', 'piko', 'x', 300, 2.4, 'lin'), (0, 'tw', 'zuzu', 'x', 220, 2.4, 'lin')],
    1: [(0, 'tw', 'piko', 'x', 520, 4.2, 'lin'), (0, 'tw', 'zuzu', 'x', 420, 4.2, 'lin'), (1.0, 'fx', 'leaf', 700, 700, 4), (2.5, 'fx', 'leaf', 400, 700, 4)],
    2: [(0, 'pose', 'piko', 'idle'), (0, 'pose', 'zuzu', 'idle'), (0, 'look', 'piko', -.6, .3), (1.0, 'look', 'piko', .6, .3)],
    3: [(0, 'show', 'trap'), (0, 'tw', 'set', 'trap_on', 1, .01), (.3, 'shake', 6, .3), (.3, 'pose', 'piko', 'dangle'),
        (.3, 'tw', 'piko', 'rot', 180, .25, 'out'), (.3, 'tw', 'piko', 'y', 470, .5, 'out'),
        (1.2, 'at', 'np1', 300, 800), (1.2, 'tw', 'np1', 'y', GR + 38, .6, 'in'), (1.45, 'at', 'np2', 700, 800), (1.45, 'tw', 'np2', 'y', GR + 38, .6, 'in'),
        (1.7, 'at', 'np3', 930, 800), (1.7, 'tw', 'np3', 'y', GR + 38, .6, 'in'),
        (1.8, 'fx', 'dust', 300, GR, 8), (2.05, 'fx', 'dust', 700, GR, 8), (2.3, 'fx', 'dust', 930, GR, 8), (1.8, 'shake', 5, .4)],
    4: [(0, 'hop', 'np1', 6, .3), (0, 'move', 'np1', 400, GR + 38, 1.4, 'out')],
    5: [(0, 'hop', 'zuzu', 8, .3)],
    6: [(0, 'hop', 'np1', 8, .3)],
    7: [(0, 'at', 'crane', 1250, GR + 74), (0, 'flip', 'crane', -1), (0, 'pose', 'crane', 'stand'), (0, 'move', 'crane', 760, GR + 74, 1.8, 'inout'),
        (2.0, 'pose', 'crane', 'strike'), (2.0, 'fx', 'sparkle', 520, 640, 8), (2.1, 'tw', 'set', 'trap_on', 0, .01),
        (2.1, 'tw', 'piko', 'y', GR + 60, .45, 'in'), (2.1, 'tw', 'piko', 'rot', 360, .45, 'in'), (2.1, 'pose', 'piko', 'scream'), (2.55, 'pose', 'piko', 'idle'),
        (2.55, 'fx', 'dust', 520, GR, 8), (2.55, 'shake', 6, .3), (2.1, 'move', 'np1', 200, GR + 38, .6, 'out'), (2.1, 'move', 'np2', 1000, GR + 38, .6, 'out'),
        (2.1, 'move', 'np3', 1200, GR + 38, .6, 'out'), (2.6, 'pose', 'crane', 'stand')],
    8: [(0, 'hop', 'crane', 6, .3)],
}
CHOREO_CAP5 = {
    0: [(0, 'set', 'bamboo_day'), (0, 'at', 'crane', 1020, GR + 74), (0, 'flip', 'crane', -1), (0, 'at', 'piko', 260, GR + 60), (0, 'at', 'zuzu', 130, GR + 57),
        (0, 'look', 'piko', 1, 0), (0, 'look', 'zuzu', 1, 0), (0, 'at', 'np1', 700, GR + 38), (0, 'at', 'scroll', 700, GR + 80), (0, 'attach', 'scroll', 'np1', 18, 44)],
    1: [(0, 'pose', 'piko', 'run'), (0, 'tw', 'piko', 'x', 900, 1.6, 'in'), (0, 'pose', 'np1', 'walk'), (0, 'move', 'np1', 1150, GR + 38, 1.8, 'lin'), (1.8, 'pose', 'np1', 'idle'),
        (1.6, 'show', 'trap'), (1.6, 'tw', 'set', 'trap_on', 1, .01), (1.6, 'pose', 'piko', 'dangle'), (1.6, 'tw', 'piko', 'rot', 180, .25, 'out'), (1.6, 'tw', 'piko', 'y', 480, .5, 'out'),
        (1.6, 'shake', 6, .3), (1.9, 'at', 'np2', 760, 800), (1.9, 'tw', 'np2', 'y', GR + 38, .6, 'in'), (2.2, 'at', 'np3', 1040, 800), (2.2, 'tw', 'np3', 'y', GR + 38, .6, 'in'),
        (2.5, 'fx', 'dust', 760, GR, 8), (2.8, 'fx', 'dust', 1040, GR, 8)],
    2: [(0, 'hop', 'np1', 8, .3)],
    3: [(0, 'tw', 'set', 'trap_on', 0, .01), (0, 'attach', 'piko', 'np2', 0, 64), (0, 'pose', 'np2', 'walk'), (0, 'pose', 'np3', 'walk'),
        (0, 'move', 'np2', 1400, GR + 38, 1.8, 'in'), (.3, 'move', 'np3', 1460, GR + 38, 1.8, 'in'), (1.2, 'fx', 'dust', 1150, GR + 30, 14), (1.3, 'tw', 'np2', 'alpha', 0, .4),
        (1.3, 'tw', 'piko', 'alpha', 0, .4), (1.3, 'tw', 'np3', 'alpha', 0, .4)],
    4: [(0, 'hop', 'crane', 6, .3)], 5: [(0, 'hop', 'zuzu', 8, .3)], 6: [(0, 'hop', 'crane', 6, .3)],
    7: [(0, 'at', 'brush', 1000, 420), (0, 'move', 'brush', 160, 380, 1.2, 'inout'), (1.2, 'attach', 'brush', 'zuzu', 40, 6)],
    8: [(0, 'hop', 'crane', 6, .3)],
    9: [(0, 'pose', 'zuzu', 'reach'), (0, 'at', 'canvas', 470, 410), (1.0, 'at', 'canvasropes', 470, 410), (1.0, 'tw', 'canvasropes', 'alpha', 0, .01),
        (1.1, 'tw', 'canvasropes', 'alpha', 1, 1.6, 'lin'), (1.1, 'fx', 'sparkle', 470, 420, 8)],
    10: [(0, 'pose', 'zuzu', 'idle'), (0, 'look', 'zuzu', 1, .2)], 11: [(0, 'hop', 'crane', 6, .3)],
}
_ROOF = [(0, 'set', 'roof'), (0, 'at', 'piko', 300, GR + 60), (0, 'at', 'zuzu', 190, GR + 57), (0, 'at', 'crane', 480, GR + 74), (0, 'look', 'piko', 1, .3), (0, 'look', 'zuzu', 1, .3),
         (0, 'at', 'shogun', 980, GR + PAG_H + 68), (0, 'attach', 'shogun', 'shtower', 0, PAG_H + 68), (0, 'flip', 'shogun', -1)]
CHOREO_BOSS5_A = {
    0: list(_ROOF), 1: [(0, 'hop', 'shogun', 8, .4)], 2: [(0, 'hop', 'shogun', 8, .4)], 3: [(0, 'hop', 'crane', 6, .3)], 4: [(0, 'hop', 'shogun', 10, .4)],
    5: [(0, 'shake', 5, .5)],
}
CHOREO_BOSS5_B = {
    0: list(_ROOF) + [(.8, 'hide', 'ropes'), (1.0, 'tw', 'shtower', 'rot', -9, .8, 'in'), (1.4, 'shake', 14, 1.4), (1.8, 'detach', 'shogun'),
                      (1.8, 'tw', 'shogun', 'y', GR + 70, .7, 'in'), (1.8, 'tw', 'shogun', 'x', 1040, .7, 'out'), (1.8, 'tw', 'shtower', 'rot', -42, 1.0, 'in'),
                      (2.5, 'fx', 'dust', 1000, GR, 16), (2.5, 'fx', 'dust', 1060, GR, 10), (2.5, 'hide', 'shtower'), (2.5, 'tw', 'shogun', 'crackv', 1, .4, 'lin'),
                      (2.5, 'pose', 'shogun', 'dazed'), (2.5, 'shake', 10, .5)],
    1: [(0, 'hop', 'shogun', 4, .3)], 2: [(0, 'pose', 'crane', 'bow'), (1.6, 'pose', 'crane', 'stand')],
}
CHOREO_END5 = {
    0: [(0, 'set', 'temple'), (0, 'at', 'piko', 480, GR + 60), (0, 'at', 'zuzu', 800, GR + 57), (0, 'at', 'crane', 640, GR + 74), (0, 'flip', 'zuzu', -1), (0, 'look', 'piko', 1, 0),
        (0, 'look', 'zuzu', -1, 0)],
    1: [(1.0, 'at', 'sc1', 650, GR + 120), (1.0, 'move', 'sc1', 515, GR + 90, 1.2, 'inout'), (2.2, 'attach', 'sc1', 'piko', 38, 0),
        (1.3, 'at', 'sc2', 640, GR + 120), (1.3, 'move', 'sc2', 765, GR + 85, 1.2, 'inout'), (2.5, 'attach', 'sc2', 'zuzu', -38, 0), (2.5, 'fx', 'sparkle', 640, GR + 120, 8)],
    2: [(0, 'hop', 'crane', 6, .3)], 3: [(0, 'hop', 'piko', 10, .3)], 4: [(0, 'hop', 'zuzu', 6, .3)], 5: [(0, 'hop', 'crane', 6, .3)],
    6: [(0, 'pose', 'crane', 'bow'), (.4, 'pose', 'zuzu', 'bow'), (.4, 'pose', 'piko', 'bow'), (1.4, 'tw', 'piko', 'rot', -100, .5, 'in'), (1.4, 'tw', 'piko', 'y', GR + 12, .5, 'in'),
        (1.9, 'fx', 'dust', 480, GR, 8), (1.9, 'shake', 5, .3)],
    7: [(0, 'pose', 'crane', 'stand')],
}

CHOREO_OPEN6 = {
    0: [(0, 'set', 'gorge'), (0, 'at', 'piko', 500, GF + 60), (0, 'at', 'zuzu', 590, GF + 57), (0, 'pose', 'piko', 'shiver'), (0, 'pose', 'zuzu', 'shiver'), (0, 'flip', 'zuzu', -1)],
    1: [(0, 'shake', 2, 3.0)],
    2: [(0, 'tw', 'piko', 'tint', .55, 3.0, 'lin')],
    3: [(0, 'tw', 'piko', 'tint', .7, 2.0, 'lin')],
    4: [(0, 'at', 'sled', 1450, GF + 18), (0, 'flip', 'sled', -1), (0, 'at', 'fp', 1450, GF + 64), (0, 'attach', 'fp', 'sled', 0, 46), (0, 'flip', 'fp', -1),
        (0, 'move', 'sled', 800, GF + 18, 2.4, 'out'), (0, 'fx', 'glass', 560, GF, 8), (.3, 'shake', 4, .6), (2.5, 'pose', 'fp', 'wave')],
    5: [(0, 'hop', 'fp', 6, .3)],
    6: [(0, 'move', 'sled', -250, GF + 18, 2.4, 'in'), (0, 'at', 'herald', 1050, 900), (0, 'pose', 'herald', 'spread'), (0, 'move', 'herald', 980, GF + 54, 1.2, 'out'),
        (1.2, 'pose', 'herald', 'idle'), (1.2, 'fx', 'dust', 980, GF, 8)],
    7: [(0, 'hop', 'herald', 6, .3)], 8: [(0, 'hop', 'piko', 8, .3)],
}
CHOREO_CAP6_A = {
    0: [(0, 'set', 'blizzard'), (0, 'at', 'piko', 300, GF + 60), (0, 'at', 'zuzu', 480, GF + 57), (0, 'at', 'sheet', 720, GF - 14), (0, 'look', 'piko', 1, 0), (0, 'look', 'zuzu', 1, 0),
        (0, 'pose', 'piko', 'shiver')],
    1: [(0, 'move', 'zuzu', 610, GF + 57, 1.0, 'lin'), (.8, 'tw', 'zuzu', 'rot', -40, .4, 'out'), (.8, 'fx', 'glass', 610, GF, 8), (.8, 'shake', 4, .4),
        (1.2, 'at', 'fp', 1120, GF + 38), (1.2, 'flip', 'fp', -1), (1.2, 'show', 'line'), (1.2, 'tw', 'set', 'line_on', 1, .01),
        (1.6, 'tw', 'zuzu', 'rot', 0, .01), (1.6, 'pose', 'zuzu', 'scream'), (1.6, 'move', 'zuzu', 720, GF - 40, 1.0, 'in'), (2.7, 'tw', 'zuzu', 'y', GF - 54, .5, 'out'),
        (2.7, 'tw', 'set', 'line_on', 0, .01), (2.8, 'move', 'fp', 1300, GF + 38, 1.4, 'in')],
    2: [(0, 'pose', 'piko', 'scream'), (0, 'move', 'piko', 640, GF + 60, .6, 'in')],
    3: [(0, 'pose', 'piko', 'run'), (0, 'move', 'piko', 690, GF + 60, .5, 'out'), (.5, 'pose', 'piko', 'idle'), (.5, 'hop', 'piko', 8, .2), (.75, 'hop', 'piko', 8, .2),
        (1.0, 'hop', 'piko', 8, .2), (1.25, 'hop', 'piko', 8, .2), (.5, 'fx', 'glass', 705, GF, 4)],
    4: [(0, 'at', 'herald', 900, 900), (0, 'pose', 'herald', 'spread'), (0, 'move', 'herald', 840, GF + 54, 1.0, 'out'), (1.0, 'pose', 'herald', 'idle'), (1.0, 'fx', 'dust', 840, GF, 8)],
    5: [(0, 'hop', 'piko', 10, .3)], 6: [(0, 'hop', 'herald', 6, .3)],
}
CHOREO_CAP6_B = {
    0: [(0, 'set', 'blizzard'), (0, 'at', 'piko', 560, GF + 60), (0, 'at', 'sheet', 720, GF - 14), (0, 'at', 'zuzu', 720, GF - 54), (0, 'pose', 'zuzu', 'freeze'),
        (0, 'at', 'herald', 880, GF + 54), (0, 'pose', 'piko', 'shiver'), (0, 'hop', 'piko', 8, .3)],
    1: [(0, 'pose', 'piko', 'run'), (0, 'move', 'piko', 460, GF + 60, .6, 'inout'), (.6, 'move', 'piko', 640, GF + 60, .6, 'inout'), (1.2, 'move', 'piko', 460, GF + 60, .6, 'inout'),
        (1.8, 'move', 'piko', 640, GF + 60, .6, 'inout'), (2.4, 'move', 'piko', 600, GF + 60, .5, 'inout'),
        (.4, 'at', 'glow', 560, GF + 60), (.4, 'attach', 'glow', 'piko', 0, 0), (.4, 'tw', 'glow', 'sx', 5, 2.6, 'out'), (.4, 'tw', 'glow', 'sy', 5, 2.6, 'out'),
        (2.8, 'tw', 'glow', 'alpha', 0, 1.0, 'lin'), (2.8, 'pose', 'piko', 'idle'),
        (3.0, 'tw', 'sheet', 'alpha', 0, 1.0, 'lin'), (3.0, 'fx', 'sparkle', 720, GF, 12), (3.0, 'fx', 'splash', 720, GF, 10), (3.0, 'shake', 6, .5),
        (4.0, 'move', 'zuzu', 720, GF + 57, .6, 'out'), (4.0, 'hop', 'zuzu', 60, .6), (4.0, 'pose', 'zuzu', 'shiver')],
    2: [(0, 'pose', 'zuzu', 'shiver')],
}
CHOREO_BOSS6_A = {
    0: [(0, 'set', 'citadel'), (0, 'at', 'piko', 340, GF + 60), (0, 'at', 'zuzu', 220, GF + 57), (0, 'at', 'herald', 490, GF + 54), (0, 'look', 'piko', 1, .3), (0, 'look', 'zuzu', 1, .3),
        (0, 'at', 'glacier', 1030, GF + 84 + 6), (0, 'flip', 'glacier', -1)],
    1: [(0, 'fx', 'glimmer', 1030, 420, 8), (1.5, 'fx', 'glimmer', 1030, 380, 8)],
    2: [(0, 'hop', 'glacier', 8, .4)], 3: [(0, 'hop', 'herald', 6, .3)], 4: [(0, 'hop', 'piko', 8, .3)], 5: [(0, 'hop', 'herald', 6, .3)],
    6: [(0, 'shake', 4, .5)],
}
CHOREO_BOSS6_B = {
    0: [(0, 'set', 'citadel'), (0, 'at', 'piko', 340, GF + 60), (0, 'at', 'zuzu', 220, GF + 57), (0, 'at', 'herald', 490, GF + 54), (0, 'look', 'piko', 1, .3), (0, 'look', 'zuzu', 1, .3),
        (0, 'at', 'glacier', 1030, GF + 84 + 6), (0, 'flip', 'glacier', -1),
        (1.0, 'shake', 12, 1.6), (1.0, 'tw', 'citadel', 'rot', 10, 1.2, 'in'), (1.0, 'fx', 'glass', 1100, 420, 10), (1.5, 'fx', 'glass', 1180, 340, 10),
        (2.2, 'tw', 'citadel', 'y', GF - 160, 1.0, 'in'), (2.2, 'tw', 'citadel', 'rot', 22, 1.0, 'in'), (2.4, 'fx', 'dust', 1120, GF, 14), (2.4, 'fx', 'glass', 1100, GF + 60, 12),
        (2.0, 'pose', 'glacier', 'slide'), (2.0, 'move', 'glacier', 760, GF + 90, 1.4, 'out'), (3.4, 'pose', 'glacier', 'dazed'), (3.4, 'fx', 'dust', 760, GF, 8)],
    1: [(0, 'hop', 'glacier', 4, .3)], 2: [(0, 'hop', 'zuzu', 6, .3)],
}
CHOREO_END6 = {
    0: [(0, 'set', 'court'), (0, 'at', 'piko', 500, GF + 60), (0, 'at', 'zuzu', 380, GF + 57), (0, 'at', 'queen', 900, GF + 150), (0, 'at', 'herald', 1140, GF + 54),
        (0, 'look', 'piko', 1, 0), (0, 'look', 'zuzu', 1, 0)],
    1: [(0, 'tw', 'queen', 'y', GF + 176, 1.4, 'out'), (0, 'pose', 'queen', 'spread'), (1.4, 'pose', 'queen', 'idle'), (1.4, 'fx', 'sparkle', 900, GF + 220, 8)],
    2: [(0, 'hop', 'queen', 5, .3)], 3: [(0, 'hop', 'zuzu', 6, .3)], 4: [(0, 'hop', 'piko', 10, .3)],
    5: [(0, 'at', 'bowl', 700, GF + 150), (0, 'move', 'bowl', 530, GF + 120, 1.0, 'inout'), (1.0, 'attach', 'bowl', 'piko', 36, -20), (1.0, 'fx', 'incense', 536, GF + 150, 8),
        (1.6, 'hop', 'piko', 10, .25), (2.0, 'tw', 'bowl', 'alpha', 0, .2, 'lin'), (2.1, 'hop', 'piko', 10, .25)],
    6: [(0, 'hop', 'piko', 8, .3)], 7: [(0, 'hop', 'queen', 5, .3)],
    8: [(0, 'pose', 'piko', 'freeze'), (0, 'pose', 'zuzu', 'freeze'), (1.4, 'pose', 'piko', 'run'), (1.4, 'pose', 'zuzu', 'run'), (1.4, 'flip', 'piko', -1), (1.4, 'flip', 'zuzu', -1),
        (1.4, 'tw', 'piko', 'x', -220, 1.6, 'in'), (1.5, 'tw', 'zuzu', 'x', -300, 1.6, 'in')],
}

def _hammer(name, t0, n, gap=.5, x=1000):
    return [(t0 + i * gap, 'hop', name, 12, .25) for i in range(n)] + [(t0 + i * gap + .22, 'fx', 'sparkle', x, GL + 70, 3) for i in range(n)]


CHOREO_OPEN7 = {
    0: [(0, 'set', 'lavaridge'), (0, 'at', 'piko', 300, GL + 60), (0, 'at', 'zuzu', 190, GL + 57), (0, 'look', 'piko', 1, 0), (0, 'look', 'zuzu', 1, 0),
        (0, 'at', 'mp1', 930, GL + 38), (0, 'at', 'mp2', 1190, GL + 38), (0, 'flip', 'mp2', -1)],
    1: _hammer('mp1', 0, 8, .6, 990) + _hammer('mp2', .3, 8, .6, 1130),
    2: _hammer('mp1', 0, 5, .6, 990) + _hammer('mp2', .3, 5, .6, 1130) + [(0, 'hop', 'zuzu', 6, .3)],
    3: _hammer('mp1', 0, 5, .6, 990) + _hammer('mp2', .3, 5, .6, 1130) + [(0, 'hop', 'piko', 10, .3)],
    4: _hammer('mp1', 0, 4, .6, 990) + _hammer('mp2', .3, 4, .6, 1130) + [(0, 'hop', 'zuzu', 8, .3)],
    5: [(0, 'at', 'phoenix', 640, 900), (0, 'flip', 'phoenix', -1), (0, 'pose', 'phoenix', 'fly'), (0, 'move', 'phoenix', 640, GL + 62, 2.2, 'out'), (1.8, 'fx', 'ember', 640, GL + 120, 16),
        (2.2, 'pose', 'phoenix', 'idle'), (2.2, 'fx', 'fire', 640, GL + 60, 8), (2.2, 'shake', 5, .4)],
    6: [(0, 'hop', 'phoenix', 6, .3)], 7: [(0, 'pose', 'piko', 'freeze'), (1.8, 'pose', 'piko', 'idle')], 8: [(0, 'hop', 'phoenix', 6, .3)],
}
CHOREO_CAP7_A = {
    0: [(0, 'set', 'forge'), (0, 'at', 'piko', 420, GL + 60), (0, 'at', 'zuzu', 250, GL + 57), (0, 'at', 'phoenix', 340, GL + 62), (0, 'look', 'zuzu', 1, 0), (0, 'at', 'bait', 930, GL + 40)],
    1: [(0, 'pose', 'piko', 'run'), (0, 'tw', 'piko', 'x', 890, 2.4, 'inout'), (2.4, 'pose', 'piko', 'idle'), (2.4, 'look', 'piko', 1, -.3),
        (2.8, 'at', 'tnt1', 620, GL + 24), (2.8, 'move', 'tnt1', 885, GL + 24, 1.2, 'in'), (2.8, 'tw', 'tnt1', 'rot', -720, 1.2, 'lin'),
        (3.2, 'at', 'cart', 1060, GL + 36), (3.2, 'at', 'cbars', 1060, GL + 36), (3.2, 'attach', 'cbars', 'cart', 0, 0),
        (4.0, 'hide', 'tnt1'), (4.0, 'fx', 'fire', 885, GL + 10, 14), (4.0, 'fx', 'smoke', 885, GL + 20, 8), (4.0, 'shake', 16, .7), (4.0, 'hide', 'bait'),
        (4.0, 'pose', 'piko', 'scream'), (4.0, 'tw', 'piko', 'y', 560, .7, 'out'), (4.0, 'tw', 'piko', 'rot', 360, .9, 'lin'), (4.0, 'tw', 'piko', 'x', 1050, .9, 'out'),
        (4.9, 'tw', 'piko', 'rot', 0, .01), (4.9, 'attach', 'piko', 'cart', 0, 64), (4.9, 'shake', 8, .3), (4.9, 'fx', 'dust', 1060, GL + 30, 8),
        (5.6, 'at', 'mp1', 1250, GL + 38), (5.6, 'flip', 'mp1', -1), (5.6, 'pose', 'mp1', 'wave')],
    2: [(0, 'hop', 'mp1', 10, .3), (.5, 'hop', 'mp1', 10, .3)],
    3: [(0, 'move', 'cart', 1560, GL + 36, 4.0, 'in'), (0, 'move', 'mp1', 1450, GL + 38, 2.0, 'in'), (0, 'pose', 'piko', 'scream')]
       + [(.45 * i, 'fx', 'sparkle', x, GL + 8, 5) for i, x in enumerate((1050, 1075, 1120, 1190, 1280, 1400, 1500))],
    4: [(0, 'hop', 'zuzu', 8, .3)], 5: [(0, 'hop', 'phoenix', 6, .3)], 6: [(0, 'hop', 'zuzu', 8, .3)],
}
CHOREO_CAP7_B = {
    0: [(0, 'set', 'forge'), (0, 'at', 'zuzu', 1235, GL + 57), (0, 'flip', 'zuzu', -1), (0, 'at', 'phoenix', 320, GL + 62),
        (0, 'at', 'cart', 700, GL + 36), (0, 'at', 'cbars', 700, GL + 36), (0, 'attach', 'cbars', 'cart', 0, 0), (0, 'at', 'piko', 700, GL + 100), (0, 'attach', 'piko', 'cart', 0, 64),
        (0, 'pose', 'piko', 'scream'), (0, 'move', 'cart', 900, GL + 36, 3.0, 'lin'),
        (.5, 'at', 'tnt1', 1262, GL + 24), (.5, 'move', 'tnt1', 1130, GL + 24, 1.2, 'inout'), (.5, 'tw', 'tnt1', 'rot', 540, 1.2, 'lin'), (.5, 'pose', 'zuzu', 'grab'), (1.8, 'pose', 'zuzu', 'idle')],
    1: [(0, 'move', 'cart', 1080, GL + 36, 1.4, 'lin'), (0, 'hop', 'zuzu', 10, .3), (0, 'pose', 'zuzu', 'scream')],
    2: [(0, 'hide', 'tnt1'), (0, 'fx', 'fire', 1130, GL + 10, 16), (0, 'fx', 'smoke', 1130, GL + 20, 10), (0, 'shake', 16, .8),
        (0, 'at', 'pool', 1090, GL - 44), (0, 'tw', 'cart', 'rot', -50, .8, 'out'), (0, 'move', 'cart', 1160, GL + 150, .5, 'out'), (.5, 'move', 'cart', 1090, GL - 20, .6, 'in'),
        (1.1, 'fx', 'dust', 1090, GL - 10, 12), (1.1, 'shake', 8, .4),
        (1.1, 'detach', 'piko'), (1.1, 'attr', 'piko', 'tint_rgb', (.08, .06, .06)), (1.1, 'tw', 'piko', 'tint', .8, .2), (1.1, 'tw', 'piko', 'rot', 0, .2),
        (1.1, 'move', 'piko', 1060, GL + 46, .8, 'in'), (1.1, 'hop', 'piko', 110, .8), (1.1, 'pose', 'piko', 'reach'), (2.2, 'pose', 'piko', 'idle'), (2.2, 'hop', 'piko', 10, .3)],
    3: [(0, 'hop', 'piko', 10, .3)], 4: [(0, 'hop', 'zuzu', 8, .3), (0, 'pose', 'zuzu', 'idle')],
}
_RIM = [(0, 'set', 'rim'), (0, 'at', 'piko', 300, GL + 60), (0, 'at', 'zuzu', 190, GL + 57), (0, 'at', 'phoenix', 460, GL + 62), (0, 'look', 'piko', 1, .2), (0, 'look', 'zuzu', 1, .2),
        (0, 'at', 'magmaw', 1020, GL + 146), (0, 'flip', 'magmaw', -1), (0, 'pose', 'magmaw', 'idle')]
CHOREO_BOSS7_A = {
    0: list(_RIM), 1: [(0, 'hop', 'magmaw', 6, .4), (2.0, 'fx', 'fire', 1020, GL + 250, 6)], 2: [(0, 'hop', 'magmaw', 8, .4)], 3: [(0, 'hop', 'phoenix', 6, .3)],
    4: [(0, 'move', 'piko', 390, GL + 60, 1.4, 'inout')], 5: [(0, 'hop', 'piko', 10, .3)], 6: [(0, 'shake', 5, .5), (0, 'fx', 'fire', 640, GL + 300, 6)],
}
CHOREO_BOSS7_B = {
    0: list(_RIM) + [(1.0, 'shake', 14, 1.6), (1.0, 'fx', 'fire', 1020, GL + 200, 10), (1.0, 'tw', 'throne', 'rot', -8, .8, 'in'), (1.8, 'hide', 'throne'), (1.8, 'fx', 'dust', 1020, GL + 80, 14),
                     (1.8, 'at', 'pool', 960, GL + 10), (1.8, 'pose', 'magmaw', 'slump'), (1.8, 'tw', 'magmaw', 'y', GL + 78, .8, 'in'), (1.8, 'tw', 'magmaw', 'x', 940, .8, 'out'),
                     (1.8, 'tw', 'magmaw', 'rot', 360, .8, 'lin'), (2.6, 'tw', 'magmaw', 'rot', 0, .01), (2.6, 'pose', 'magmaw', 'dazed'), (2.6, 'fx', 'smoke', 940, GL + 40, 10), (2.6, 'shake', 8, .4)],
    1: [(0, 'hop', 'magmaw', 4, .3)], 2: [(0, 'hop', 'phoenix', 6, .3)],
}
CHOREO_END7 = {
    0: [(0, 'set', 'nest'), (0, 'at', 'phoenix', 700, GL + 90), (0, 'flip', 'phoenix', -1), (0, 'at', 'piko', 520, GL + 60), (0, 'at', 'zuzu', 410, GL + 57),
        (0, 'look', 'piko', 1, 0), (0, 'look', 'zuzu', 1, 0)],
    1: [(0, 'pose', 'phoenix', 'spread'), (.8, 'at', 'letter', 690, GL + 120), (.8, 'fx', 'sparkle', 690, GL + 130, 8)],
    2: [(0, 'hop', 'phoenix', 6, .3)],
    3: [(0, 'move', 'letter', 450, GL + 130, 1.2, 'inout'), (1.2, 'attach', 'letter', 'zuzu', 30, 40), (0, 'pose', 'zuzu', 'reach'), (0, 'pose', 'phoenix', 'idle')],
    4: [(0, 'look', 'zuzu', 0, -.3)], 5: [(0, 'pose', 'piko', 'reach'), (0, 'hop', 'piko', 6, .3), (1.8, 'pose', 'piko', 'idle')], 6: [(0, 'hop', 'zuzu', 6, .3)], 7: [(0, 'hop', 'phoenix', 6, .3)],
}

CHOREO = {('open7', 0): CHOREO_OPEN7, ('cap7', 0): CHOREO_CAP7_A, ('cap7', 1): CHOREO_CAP7_B, ('boss7', 0): CHOREO_BOSS7_A, ('boss7', 1): CHOREO_BOSS7_B,
          ('end7', 0): CHOREO_END7, ('open6', 0): CHOREO_OPEN6, ('cap6', 0): CHOREO_CAP6_A, ('cap6', 1): CHOREO_CAP6_B, ('boss6', 0): CHOREO_BOSS6_A, ('boss6', 1): CHOREO_BOSS6_B,
          ('end6', 0): CHOREO_END6, ('open5', 0): CHOREO_OPEN5, ('cap5', 0): CHOREO_CAP5, ('boss5', 0): CHOREO_BOSS5_A, ('boss5', 1): CHOREO_BOSS5_B, ('end5', 0): CHOREO_END5,
          ('open4', 0): CHOREO_OPEN4, ('cap4', 0): CHOREO_CAP4_A, ('cap4', 1): CHOREO_CAP4_B, ('boss4', 0): CHOREO_BOSS4_A, ('boss4', 1): CHOREO_BOSS4_B,
          ('end4', 0): CHOREO_END4, ('open3', 0): CHOREO_OPEN3, ('cap3', 0): CHOREO_CAP3_A, ('cap3', 1): CHOREO_CAP3_B, ('boss3', 0): CHOREO_BOSS3_A, ('boss3', 1): CHOREO_BOSS3_B,
          ('end3', 0): CHOREO_END3, ('open1', 0): CHOREO_OPEN1, ('cap1', 0): CHOREO_CAP1_A, ('cap1', 1): CHOREO_CAP1_B,
          ('boss1', 0): CHOREO_BOSS1_A, ('boss1', 1): CHOREO_BOSS1_B, ('end1', 0): CHOREO_END1,
          ('open2', 0): CHOREO_OPEN2, ('cap2', 0): CHOREO_CAP2_A, ('cap2', 1): CHOREO_CAP2_B,
          ('boss2', 0): CHOREO_BOSS2_A, ('boss2', 1): CHOREO_BOSS2_B, ('end2', 0): CHOREO_END2}
SPEAKERS = {'PIKO': 'piko', 'ZUZU': 'zuzu', 'BEAN': 'bean', 'MOSS PIG': 'pig1', 'MUDLOG PIG': 'mudlog', 'SPORE PIG': 'sp1', 'FINCH SCOUT': 'finch',
            'SPORELORD PIG': 'sporelord', 'FINCH ELDER': 'elder', 'QUEEN VESPER': 'vesper', 'CRYSTAL PIG': 'cp1', 'PRISM PIG': 'prism',
            'CAPTAIN HERON': 'heron', 'BOG PIG': 'bp1', 'BOGMIRE PIG': 'bogmire',
            'CRANE MASTER': 'crane', 'NINJA PIG': 'np1', 'SHADOW SHOGUN PIG': 'shogun',
            'FROST PIG': 'fp', 'OWL COURT HERALD': 'herald', 'GLACIER PIG': 'glacier', 'OWL QUEEN': 'queen',
            'MAGMA PIG': 'mp1', 'PHOENIX ELDER': 'phoenix', 'MAGMAW PIG': 'magmaw'}


def _berry(n, p):
    n.col((.82, .10, .16))
    n.ell(0, 0, 34, 32)
    n.col((1, 1, 1), .5)
    n.ell(-6, 6, 9, 9)
    n.col((.3, .65, .22))
    n.tri(-2, 14, 12, 24, 4, 12)


def _finch(name, r=26, z=5):
    return Chick(name, r, (.72, .52, .32), (.96, .90, .72), (.52, .36, .20), z=z)


FACTORY = {
    'piko': lambda: Chick('piko', 52, (.90, .27, .22), (1, .80, .66), (.72, .14, .12), z=5),
    'zuzu': lambda: Chick('zuzu', 49, (.98, .80, .25), (1, .95, .72), (.86, .58, .10), 'band', z=4),
    'bean': lambda: Chick('bean', 39, (.66, .46, .30), (.92, .82, .66), (.5, .33, .2), 'cap', z=6),
    'hawk1': lambda: Hawk('hawk1', 84, z=8), 'hawk2': lambda: Hawk('hawk2', 72, z=7),
    'pig1': lambda: Pig('pig1', 42, z=2), 'pig2': lambda: Pig('pig2', 42, z=2), 'pig3': lambda: Pig('pig3', 37, z=1),
    'mudlog': lambda: BossPig('mudlog', 74, z=6),
    'berry': lambda: Prop('berry', _berry, 'actor', z=9),
    'finch': lambda: _finch('finch', 28, 6),
    'elder': lambda: Chick('elder', 36, (.62, .60, .58), (.92, .90, .86), (.45, .43, .42), z=4),
    'sp1': lambda: SporePig('sp1', 42, z=3), 'sp2': lambda: SporePig('sp2', 42, z=3), 'sp3': lambda: SporePig('sp3', 40, z=3),
    'sporelord': lambda: SporeLord('sporelord', 72, z=6),
    'vesper': lambda: Bat('vesper', 60, True, z=6),
    'heron': lambda: Heron('heron', 46, z=5),
    'h2': lambda: Heron('h2', 36, (.62, .55, .46), z=4), 'h3': lambda: Heron('h3', 36, (.46, .56, .50), z=4),
    'bp1': lambda: BogPig('bp1', 40, z=3), 'bogmire': lambda: BogmirePig('bogmire', 80, z=6),
    'crane': lambda: Heron('crane', 50, (.95, .95, .97), z=5, hat=False, crown=True),
    'np1': lambda: NinjaPig('np1', 40, z=3), 'np2': lambda: NinjaPig('np2', 40, z=3), 'np3': lambda: NinjaPig('np3', 40, z=3),
    'shogun': lambda: ShogunPig('shogun', 72, z=6),
    'herald': lambda: Owl('herald', 46, z=5), 'queen': lambda: Owl('queen', 62, True, z=5),
    'fp': lambda: FrostPig('fp', 40, z=3), 'glacier': lambda: GlacierPig('glacier', 84, z=6),
    'phoenix': lambda: Phoenix('phoenix', 56, z=5),
    'mp1': lambda: MagmaPig('mp1', 40, z=3), 'mp2': lambda: MagmaPig('mp2', 40, z=3), 'magmaw': lambda: MagmawPig('magmaw', 80, z=6),
    'cp1': lambda: CrystalPig('cp1', 42, z=3), 'cp2': lambda: CrystalPig('cp2', 42, z=3),
    'prism': lambda: PrismPig('prism', 72, z=6), 'prism2': lambda: PrismPig('prism2', 72, z=5), 'prism3': lambda: PrismPig('prism3', 72, z=5),
}
for _i in range(1, 7):
    FACTORY['b%d' % _i] = (lambda i=_i: Bat('b%d' % i, 22, z=3))
for _i in range(1, 9):
    FACTORY['f%d' % _i] = (lambda i=_i: _finch('f%d' % i, 20, 7))

CAST = {
    ('open1', 0): ['piko', 'zuzu', 'bean', 'hawk1', 'hawk2', 'pig1', 'pig2', 'pig3', 'berry'],
    ('cap1', 0): ['piko', 'zuzu', 'pig1', 'pig2'], ('cap1', 1): ['piko', 'zuzu', 'pig1', 'pig2'],
    ('boss1', 0): ['piko', 'zuzu', 'mudlog'], ('boss1', 1): ['piko', 'zuzu', 'mudlog'], ('end1', 0): ['piko', 'zuzu'],
    ('open2', 0): ['piko', 'zuzu', 'finch', 'sp1', 'sp2', 'sp3'],
    ('cap2', 0): ['piko', 'zuzu', 'finch'], ('cap2', 1): ['piko', 'zuzu', 'sp1'] + ['f%d' % i for i in range(1, 9)],
    ('boss2', 0): ['piko', 'zuzu', 'finch', 'sporelord'], ('boss2', 1): ['piko', 'zuzu', 'finch', 'sporelord'],
    ('end2', 0): ['piko', 'zuzu', 'finch', 'elder'] + ['f%d' % i for i in range(1, 7)],
    ('open3', 0): ['piko', 'zuzu', 'vesper'] + ['b%d' % i for i in range(1, 6)],
    ('cap3', 0): ['piko', 'zuzu', 'vesper', 'cp1', 'cp2'], ('cap3', 1): ['piko', 'zuzu', 'vesper', 'cp1', 'cp2'] + ['b%d' % i for i in range(1, 5)],
    ('boss3', 0): ['piko', 'zuzu', 'vesper', 'prism', 'prism2', 'prism3'], ('boss3', 1): ['piko', 'zuzu', 'vesper', 'prism', 'prism2', 'prism3'],
    ('end3', 0): ['piko', 'zuzu', 'vesper'] + ['b%d' % i for i in range(1, 7)],
    ('open5', 0): ['piko', 'zuzu', 'crane', 'np1', 'np2', 'np3'], ('cap5', 0): ['piko', 'zuzu', 'crane', 'np1', 'np2', 'np3'],
    ('boss5', 0): ['piko', 'zuzu', 'crane', 'shogun'], ('boss5', 1): ['piko', 'zuzu', 'crane', 'shogun'], ('end5', 0): ['piko', 'zuzu', 'crane'],
    ('open7', 0): ['piko', 'zuzu', 'phoenix', 'mp1', 'mp2'], ('cap7', 0): ['piko', 'zuzu', 'phoenix', 'mp1'], ('cap7', 1): ['piko', 'zuzu', 'phoenix'],
    ('boss7', 0): ['piko', 'zuzu', 'phoenix', 'magmaw'], ('boss7', 1): ['piko', 'zuzu', 'phoenix', 'magmaw'], ('end7', 0): ['piko', 'zuzu', 'phoenix'],
    ('open6', 0): ['piko', 'zuzu', 'herald', 'fp'], ('cap6', 0): ['piko', 'zuzu', 'herald', 'fp'], ('cap6', 1): ['piko', 'zuzu', 'herald'],
    ('boss6', 0): ['piko', 'zuzu', 'herald', 'glacier'], ('boss6', 1): ['piko', 'zuzu', 'herald', 'glacier'], ('end6', 0): ['piko', 'zuzu', 'queen', 'herald'],
    ('open4', 0): ['piko', 'zuzu', 'heron'], ('cap4', 0): ['piko', 'zuzu', 'heron', 'bp1'], ('cap4', 1): ['piko', 'zuzu', 'heron', 'h2', 'h3'],
    ('boss4', 0): ['piko', 'zuzu', 'heron', 'bogmire'], ('boss4', 1): ['piko', 'zuzu', 'heron', 'bogmire'], ('end4', 0): ['piko', 'zuzu', 'heron', 'h2', 'h3'],
}


def make_actors(sid='', part=0):
    return [FACTORY[n]() for n in CAST[(sid, part)]]


def has(sid, part):
    return (sid, part) in CHOREO


def make_stage(sid, part=0):
    ch = CHOREO.get((sid, part))
    if ch is None:
        return None
    return Stage(sid, make_actors(sid, part), None, SETS, ch)


try:                                   # regions 8-10 and the epilogue live in cinema2.py (registered into the tables above)
    import cinema2  # noqa: E402,F401
except ImportError:
    pass

try:                                   # real-bird anatomy for the story birds (birds2.py)
    import birds2  # noqa: E402,F401
except ImportError:
    pass

try:                                   # real pig anatomy for the story pigs (pigs2.py)
    import pigs2  # noqa: E402,F401
except ImportError:
    pass

try:                                   # real bats (bats2.py)
    import bats2  # noqa: E402,F401
except ImportError:
    pass

try:                                   # signature costumes and props for the supporting cast (cast2.py)
    import cast2  # noqa: E402,F401
except ImportError:
    pass

try:                                   # realistic humans: the man, 50 stages from newborn to bedridden (humans.py)
    import humans  # noqa: E402,F401
except ImportError:
    pass

try:                                   # buildings: village, town, city, castle - 50 houses and civic buildings (buildings.py)
    import buildings  # noqa: E402,F401
except ImportError:
    pass

try:                                   # interiors: cutaway rooms for the 50 buildings (interiors.py)
    import interiors  # noqa: E402,F401
except ImportError:
    pass

try:                                   # vehicles: 50 side-view vehicles for the village, town, city and castle eras (vehicles.py)
    import vehicles  # noqa: E402,F401
except ImportError:
    pass

try:                                   # street furniture: 50 outdoor props for village/town/city/castle (streetfurniture.py)
    import streetfurniture  # noqa: E402,F401
except ImportError:
    pass

try:                                   # animals: 50 side-view animals with walk/hop/waddle/flight cycles (animals.py)
    import animals  # noqa: E402,F401
except ImportError:
    pass
