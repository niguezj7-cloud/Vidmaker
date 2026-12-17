"""PHASE 2 - animated backgrounds (1280 x 720 stage, y up).

    bg = make('library', seed=3)           # keys: BACKGROUNDS (plain is the still Phase-1 backdrop)
    group_behind_the_reader = bg.back.g    # InstructionGroups
    group_in_front          = bg.front.g   # rain, snow, dust ... drawn over the reader
    bg.update(t, dt)                       # t = seconds since this background appeared

Everything is drawn with the character library's Node helpers (no image files).  Motion comes from three places:
  * pymunk (physics.py): the swinging lamp, tumbling leaves, snowflakes, rain drops and buoyant balloons that bump each other;
  * simple periodic animation: clouds, clock hands, flames, twinkling stars, window lights, searchlight;
  * a seeded random generator: the same seed gives the same video every time.
"""
import math
import random

import vmpath
vmpath.ensure_graphics()
import cinema                                    # noqa: E402
from cinema import Node, gradient                # noqa: E402
from physics import World                        # noqa: E402

W, H = 1280, 720


def _mix(a, b, k):
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


def _dk(c, k):
    return tuple(max(0, min(1, v * k)) for v in c)


class Background:
    key, label = 'base', 'Base'

    def __init__(self, seed=1):
        self.seed = seed
        self.rnd = random.Random(seed)
        self.back, self.front = Node(), Node()
        self.world = None
        self.t = 0.0
        self.build()

    # -- helpers -----------------------------------------------------------------------------------------------------------
    def sky(self, stops, y0=0, y1=H, step=24):
        gradient(self.back, stops, y0, y1, step, -50, W + 50)

    def sprite(self, n, draw):
        """A drawing with its own translate + rotate, so physics can move it: returns (translate, rotate)."""
        n.push()
        tr = n.tr(0, 0)
        ro = n.rot(0)
        draw(n)
        n.pop()
        return tr, ro

    def glow(self, x, y, w, h, color, alpha, layers=12, n=None):
        """A soft light: concentric ellipses whose alphas add up to `alpha` in the middle.  Returns the Color objects (to flicker)."""
        n = n or self.back
        ks = []
        for i in range(layers):
            f = 1.0 - i / float(layers)
            ks.append(n.col(color, alpha / layers * 1.6))
            n.ell(x, y, w * f, h * f)
        return ks

    def stars(self, count, ymin, twinkle=1.0):
        n, out = self.back, []
        for _ in range(count):
            x, y, r = self.rnd.uniform(0, W), self.rnd.uniform(ymin, H), self.rnd.choice((1.5, 2, 2, 2.5, 3))
            k = n.col((1, 1, .92), .8)
            n.ell(x, y, r, r)
            out.append((k, self.rnd.uniform(0, 6.3), self.rnd.uniform(.6, 2.2)))
        self._stars, self._tw = out, twinkle

    def twinkle(self, t):
        for k, ph, sp in self._stars:
            k.a = .35 + .65 * (.5 + .5 * math.sin(t * sp + ph)) * self._tw

    def build(self):
        pass

    def animate(self, t, dt):
        pass

    def update(self, t, dt):
        self.t = t
        if self.world is not None:
            self.world.step(dt)
        self.animate(t, dt)


# ================================================================================================ PHASE 1: still studio
class Plain(Background):
    key, label = 'plain', 'Plain studio (still)'

    def build(self):
        n = self.back
        self.sky([(0, (.62, .69, .78)), (H, (.84, .88, .93))])
        n.col((1, 1, 1), .10)
        n.ell(250, 520, 620, 620)
        n.col((.2, .3, .5), .06)
        n.ell(1060, 220, 760, 560)
        n.col((.40, .46, .55), .35)
        n.rect(-50, 0, W + 100, 70)


# ================================================================================================ library
class Library(Background):
    key, label = 'library', 'Library (swinging lamp, dust in the sunbeam)'
    BOOKS = [(.62, .15, .14), (.16, .32, .50), (.22, .45, .30), (.80, .62, .20), (.45, .25, .45), (.85, .80, .66), (.30, .22, .16),
             (.70, .38, .22), (.20, .24, .34), (.55, .12, .20)]

    def build(self):
        n, r = self.back, self.rnd
        self.sky([(0, (.36, .23, .15)), (H, (.58, .40, .27))])
        for x in range(0, W, 64):                                                      # wall panelling
            n.col((0, 0, 0), .05)
            n.rect(x, 100, 3, 620)
        # window (arched) behind the reader's head, with a bright halo
        self.glow(640, 500, 560, 560, (1, .93, .72), .30)
        n.col((.30, .20, .13))
        n.rect(470, 300, 340, 330)
        n.ell(640, 630, 340, 200)
        n.col((.66, .83, .95))
        n.rect(484, 310, 312, 320)
        n.ell(640, 630, 312, 180)
        n.col((1, 1, 1), .75)
        self.cloud_k = []
        for cx, cy, s in ((560, 560, 1.0), (730, 600, .8)):
            self.cloud_k.append(self._cloud(n, cx, cy, s))
        n.col((.30, .20, .13))
        n.rect(636, 310, 8, 400)
        n.rect(484, 470, 312, 8)
        # shelves
        for x0 in (0, 960):
            n.col((.26, .16, .10))
            n.rect(x0, 60, 320, 650)
            for row in range(5):
                y = 120 + row * 120
                n.col((.20, .12, .08))
                n.rect(x0, y - 6, 320, 10)
                x = x0 + 8
                while x < x0 + 300:
                    bw, bh = r.randint(14, 28), r.randint(62, 104)
                    c = r.choice(self.BOOKS)
                    n.col(c)
                    n.rect(x, y + 4, bw, bh)
                    n.col(_dk(c, .75))
                    n.rect(x, y + 4, 3, bh)
                    n.col((.9, .8, .5), .8)
                    n.rect(x + 3, y + bh * .7, bw - 6, 3)
                    x += bw + r.choice((0, 1, 1, 2))
                    if r.random() < .06:
                        x += 50
        # floor
        n.col((.30, .18, .11))
        n.rect(-50, 0, W + 100, 70)
        n.col((.22, .13, .08))
        for x in range(-40, W + 60, 110):
            n.rect(x, 0, 4, 70)
        n.col((.18, .10, .06))
        n.rect(-50, 66, W + 100, 8)
        # the light beam from the window (static, flickers a little)
        self.beam = n.col((1, .95, .75), .12)
        n.quad(500, 300, 780, 300, 1010, 70, 730, 70)
        # clock on the wall
        n.col((.25, .15, .09))
        n.ell(870, 640, 84, 84)
        n.col((.96, .93, .84))
        n.ell(870, 640, 72, 72)
        n.col((.2, .2, .2))
        for k in range(12):
            a = math.radians(k * 30)
            n.line([870 + 29 * math.sin(a), 640 + 29 * math.cos(a), 870 + 33 * math.sin(a), 640 + 33 * math.cos(a)], 2)
        n.push()
        n.tr(870, 640)
        self.hour = n.rot(0)
        n.col((.1, .1, .1))
        n.line([0, 0, 0, 20], 4)
        n.pop()
        n.push()
        n.tr(870, 640)
        self.minute = n.rot(0)
        n.col((.1, .1, .1))
        n.line([0, 0, 0, 29], 2)
        n.pop()
        # the lamp: a pymunk pendulum
        self.world = World(W, H, ground=70, seed=self.seed)
        self.lamp = self.world.pendulum(330, 735, 260, r=20, angle=.45)
        px, py, L = 330, 735, 260
        n.push()
        self.lamp_T = n.tr(px, py)
        self.lamp_R = n.rot(0)
        n.col((.15, .12, .10))
        n.line([0, 0, 0, -L + 36], 3)
        n.col((.78, .60, .22))
        n.quad(-14, -L + 40, 14, -L + 40, 52, -L - 8, -52, -L - 8)                     # the shade
        n.col((1, .88, .45), .9)
        n.ell(0, -L - 10, 70, 14)
        self.glow(0, -L - 50, 300, 200, (1, .85, .4), .30, n=n)                        # glow
        n.pop()
        # dust motes in the beam (front layer)
        f = self.front
        self.motes = []
        for _ in range(46):
            x, y = r.uniform(520, 940), r.uniform(80, 560)
            k = f.col((1, .97, .85), .5)
            rad = r.choice((2, 2, 3, 4))
            f.push()
            T = f.tr(x, y)
            f.ell(0, 0, rad, rad)
            f.pop()
            self.motes.append((T, k, x, y, r.uniform(0, 6.3), r.uniform(.15, .5), r.uniform(8, 22)))

    @staticmethod
    def _cloud(n, cx, cy, s):
        n.push()
        tr = n.tr(0, 0)
        n.ell(cx, cy, 90 * s, 34 * s)
        n.ell(cx - 30 * s, cy + 8 * s, 50 * s, 30 * s)
        n.ell(cx + 28 * s, cy + 10 * s, 56 * s, 32 * s)
        n.pop()
        return tr

    def animate(self, t, dt):
        p = self.lamp
        self.lamp_R.angle = math.degrees(p.angle)
        k = int(t / 14)
        if t % 14 > 9 and getattr(self, '_nudged', -1) != k:
            self._nudged = k
            self.world.nudge(p, 220 if k % 2 else -220)                                   # a breeze pushes the lamp again
        for i, tr in enumerate(self.cloud_k):
            tr.xy = (((t * (6 + 3 * i)) % 140) - 40, 0)
        self.minute.angle = -(t * 6.0 + 100) % 360
        self.hour.angle = -(t * .5 + 300) % 360
        self.beam.a = .11 + .02 * math.sin(t * .7)
        for T, k, x, y, ph, sp, amp in self.motes:
            T.xy = (x + amp * math.sin(t * sp + ph), y + amp * .8 * math.cos(t * sp * .8 + ph))
            k.a = .25 + .35 * (.5 + .5 * math.sin(t * sp * 2 + ph))


# ================================================================================================ rain on the window
class RainWindow(Background):
    key, label = 'rain_window', 'Rainy night window (rain drops, lightning)'

    def build(self):
        n, r, f = self.back, self.rnd, self.front
        self.sky([(0, (.07, .09, .17)), (H, (.12, .14, .27))])
        # distant city bokeh outside
        for _ in range(60):
            x, y, s = r.uniform(0, W), r.uniform(90, 330), r.uniform(8, 34)
            c = r.choice(((1, .85, .5), (.9, .5, .4), (.5, .7, 1), (1, .95, .8)))
            n.col(c, r.uniform(.12, .35))
            n.ell(x, y, s, s)
        n.col((.05, .06, .11))
        x = -20
        while x < W:
            bw, bh = r.randint(50, 120), r.randint(90, 230)
            n.rect(x, 80, bw, bh)
            x += bw + r.randint(0, 20)
        # streaks of rain outside (back layer, animated by wrapping)
        self.streaks = []
        for _ in range(90):
            x, y, L = r.uniform(0, W), r.uniform(0, H), r.uniform(14, 36)
            n.push()
            T = n.tr(x, y)
            n.col((.7, .8, 1), r.uniform(.15, .4))
            n.line([0, 0, -L * .25, -L], 1.5)
            n.pop()
            self.streaks.append([T, x, y, r.uniform(520, 820)])
        # window frame
        n.col((.10, .08, .09))
        for x0, w in ((0, 40), (W / 2 - 14, 28), (W - 40, 40)):
            n.rect(x0, 0, w, H)
        n.rect(0, 330, W, 24)
        n.rect(0, 690, W, 30)
        # the sill / desk and a candle
        n.col((.22, .14, .10))
        n.rect(-50, 0, W + 100, 95)
        n.col((.30, .19, .13))
        n.rect(-50, 88, W + 100, 10)
        n.col((.88, .85, .75))
        n.rect(1070, 98, 40, 70)
        n.col((.15, .1, .08))
        n.rect(1087, 166, 3, 10)
        self.candle_glow = self.glow(1088, 190, 320, 280, (1, .72, .3), .34)
        n.push()
        n.tr(1088, 176)
        self.flame = n.scl(1, 1)
        n.col((1, .55, .15))
        n.ell(0, 12, 16, 34)
        n.col((1, .9, .5))
        n.ell(0, 9, 8, 20)
        n.pop()
        # a table lamp glow on the left
        self.glow(150, 200, 460, 320, (1, .8, .45), .22)
        # drops running down the glass: pymunk particles with a tiny gravity and a speed limit
        self.world = World(W, H, ground=-400, seed=self.seed)
        self.drops = []
        for _ in range(34):
            p = self.world.particle(r.uniform(30, W - 30), r.uniform(120, H), r=r.choice((3, 4, 5)), mass=.1, gravity_scale=.07,
                                    vmax=r.uniform(26, 70), flutter=.12)
            f.push()
            T = f.tr(0, 0)
            f.col((.85, .92, 1), .5)
            f.ell(0, 0, p.r * 1.5, p.r * 2.4)
            f.col((1, 1, 1), .7)
            f.ell(-p.r * .25, p.r * .4, p.r * .5, p.r * .7)
            f.col((.8, .9, 1), .22)
            f.line([0, p.r, 0, p.r + p.r * 8], p.r * .5)
            f.pop()
            self.drops.append((p, T))
        self.flash = f.col((.85, .9, 1), 0.0)
        f.rect(-50, -50, W + 100, H + 100)
        self.next_flash = r.uniform(4, 7)

    def animate(self, t, dt):
        for s in self.streaks:
            s[2] -= s[3] * dt
            s[1] -= s[3] * dt * .25
            if s[2] < -40:
                s[2], s[1] = H + 20, self.rnd.uniform(0, W + 200)
            s[0].xy = (s[1], s[2])
        for p, T in self.drops:
            if p.y < 95:
                p.place(self.rnd.uniform(30, W - 30), H - self.rnd.uniform(0, 80))
            if self.rnd.random() < .01:                                                   # runs stop and start
                self.world.nudge(p, 0, -p.body.mass * 40 if p.body is not None else -8)
            T.xy = (p.x, p.y)
        fl = 1 + .18 * math.sin(t * 9.0) + .1 * math.sin(t * 23.0)
        for k in self.candle_glow:
            k.a = .34 / 12 * 1.6 * fl
        self.flame.xyz = (1 + .12 * math.sin(t * 11.0), 1 + .18 * math.sin(t * 7.3 + 1) + .08 * math.sin(t * 19.0), 1)
        if t > self.next_flash:                                                           # a lightning flash
            ph = t - self.next_flash
            self.flash.a = max(0.0, .55 * math.exp(-ph * 9) + (.35 * math.exp(-(ph - .22) * 14) if ph > .22 else 0))
            if ph > 1.4:
                self.next_flash = t + self.rnd.uniform(6, 11)
                self.flash.a = 0.0
        else:
            self.flash.a = 0.0


# ================================================================================================ autumn park
class AutumnPark(Background):
    key, label = 'autumn_park', 'Autumn park (tumbling leaves, drifting clouds)'
    LEAF = [(.88, .42, .12), (.78, .22, .12), (.92, .70, .18), (.62, .30, .10), (.85, .55, .15)]

    def build(self):
        n, r, f = self.back, self.rnd, self.front
        self.sky([(0, (.99, .90, .76)), (260, (.80, .86, .88)), (H, (.50, .72, .90))])
        self.glow(1000, 520, 300, 300, (1, .96, .8), .6)
        n.col((1, .98, .88))
        n.ell(1000, 520, 90, 90)
        self.clouds = []
        for cx, cy, s in ((200, 600, 1.4), (700, 650, 1.0), (1100, 610, 1.2)):
            n.push()
            T = n.tr(0, 0)
            n.col((1, 1, 1), .8)
            n.ell(cx, cy, 190 * s, 52 * s)
            n.ell(cx - 55 * s, cy + 16 * s, 100 * s, 54 * s)
            n.ell(cx + 50 * s, cy + 20 * s, 120 * s, 60 * s)
            n.pop()
            self.clouds.append((T, 4 + 2 * len(self.clouds)))
        for c, y, w, h in (((.58, .66, .55), 170, 1500, 260), ((.46, .60, .38), 130, 1700, 240)):
            n.col(c)
            n.ell(300, y, w, h)
            n.ell(1100, y - 20, w * .8, h)
        # trees left and right
        for tx, s in ((120, 1.0), (1160, 1.15), (330, .7), (960, .65)):
            n.col((.30, .20, .13))
            n.quad(tx - 22 * s, 100, tx + 22 * s, 100, tx + 12 * s, 380 * s + 100, tx - 12 * s, 380 * s + 100)
            for _ in range(9):
                c = r.choice(self.LEAF)
                n.col(c, .95)
                n.ell(tx + r.uniform(-110, 110) * s, 100 + 380 * s + r.uniform(-40, 130) * s, r.uniform(120, 190) * s, r.uniform(90, 140) * s)
        # ground, path, bench
        n.col((.50, .55, .26))
        n.rect(-50, 0, W + 100, 130)
        n.col((.76, .66, .48))
        n.quad(430, 0, 850, 0, 760, 130, 520, 130)
        n.col((.38, .26, .17))
        n.rect(930, 130, 150, 8)
        n.rect(930, 160, 150, 8)
        n.rect(940, 100, 8, 70)
        n.rect(1060, 100, 8, 70)
        # leaves: pymunk particles; wind gusts blow them across, they bounce and lie on the grass, then fall again
        self.world = World(W, H, ground=70, seed=self.seed)
        self.leaves = []
        for i in range(34):
            c = r.choice(self.LEAF)
            p = self.world.particle(r.uniform(0, W), r.uniform(80, H + 200), r=7 + r.random() * 3, mass=.05, bounce=.25, flutter=1.0,
                                    wind=True, gravity_scale=.09, vmax=95, spin=1.3)
            grp = f if i % 3 == 0 else n
            grp.push()
            T = grp.tr(0, 0)
            R = grp.rot(0)
            grp.col(c)
            grp.ell(0, 0, p.r * 2.4, p.r * 1.4)
            grp.col(_dk(c, .7))
            grp.line([-p.r * 1.1, 0, p.r * 1.1, 0], 1.5)
            grp.pop()
            self.leaves.append([p, T, R, 0.0])

    def animate(self, t, dt):
        for T, sp in self.clouds:
            T.xy = (((t * sp + 260) % 1700) - 260, 0)
        for it in self.leaves:
            p, T, R, rest = it
            if p.y < p.r + 74:
                it[3] += dt
                if it[3] > 6 + self.rnd.random() * 4:                                     # lay long enough: drift down again from the top
                    p.place(self.rnd.uniform(0, W), H + 30)
                    it[3] = 0.0
            T.xy = (p.x, p.y)
            R.angle = math.degrees(p.angle) + 25 * math.sin(t * 2 + p.phase)


# ================================================================================================ winter cabin
class WinterCabin(Background):
    key, label = 'winter_cabin', 'Winter night (snowfall, smoking chimney)'

    def build(self):
        n, r, f = self.back, self.rnd, self.front
        self.sky([(0, (.20, .27, .45)), (300, (.10, .15, .30)), (H, (.03, .05, .14))])
        self.stars(70, 330)
        self.glow(210, 590, 260, 260, (.95, .96, 1), .30)
        n.col((.96, .97, 1))
        n.ell(210, 590, 92, 92)
        n.col((.82, .86, .95))
        n.ell(190, 600, 22, 22)
        n.ell(228, 575, 16, 16)
        for tx, s, c in ((90, 1.3, (.06, .13, .16)), (300, 1.0, (.07, .15, .19)), (1180, 1.4, (.06, .13, .16)), (900, .9, (.08, .16, .2))):
            for k in range(4):
                w = (190 - k * 38) * s
                n.col(c)
                n.tri(tx - w / 2, 150 + k * 78 * s, tx + w / 2, 150 + k * 78 * s, tx, 150 + k * 78 * s + 130 * s)
                n.col((.88, .92, .98), .85)
                n.tri(tx - w * .22, 150 + k * 78 * s + 60 * s, tx + w * .22, 150 + k * 78 * s + 60 * s, tx, 150 + k * 78 * s + 130 * s)
        # the cabin
        n.col((.20, .12, .08))
        n.rect(1000, 110, 250, 150)
        n.col((.90, .94, 1))
        n.tri(980, 258, 1270, 258, 1125, 350)
        n.col((.25, .15, .10))
        n.rect(1190, 300, 26, 70)
        self.win = n.col((1, .78, .35), .95)
        n.rect(1030, 160, 70, 56)
        n.col((.15, .09, .06))
        n.rect(1062, 160, 6, 56)
        n.rect(1030, 186, 70, 5)
        n.col((.4, .26, .16))
        n.rect(1140, 110, 56, 100)
        self.wglow = self.glow(1065, 190, 320, 250, (1, .75, .3), .30)
        self.smoke = []
        for i in range(8):
            n.push()
            T = n.tr(1203, 372)
            k = n.col((.85, .88, .95), .5)
            n.ell(0, 0, 26, 26)
            n.pop()
            self.smoke.append((T, k, i / 8.0))
        n.col((.90, .94, 1))
        n.rect(-50, 0, W + 100, 125)
        n.ell(250, 120, 900, 80)
        n.ell(1000, 110, 700, 70)
        n.col((.72, .80, .92), .6)
        n.ell(640, 40, 1500, 90)
        # snowfall: far flakes behind the reader, near flakes in front
        self.world = World(W, H, ground=60, seed=self.seed)
        self.flakes = []
        for i in range(110):
            near = i % 4 == 0
            rad = r.uniform(3.2, 5) if near else r.uniform(1.5, 2.8)
            p = self.world.particle(r.uniform(0, W), r.uniform(0, H), r=rad, mass=.02, bounce=0.0, flutter=.35, wind=True,
                                    gravity_scale=.035, vmax=34 if near else 22)
            g = f if near else n
            g.push()
            T = g.tr(0, 0)
            g.col((1, 1, 1), .95 if near else .75)
            g.ell(0, 0, rad * 2, rad * 2)
            g.pop()
            self.flakes.append((p, T))

    def animate(self, t, dt):
        self.twinkle(t)
        for p, T in self.flakes:
            if p.y < 66:
                p.place(self.rnd.uniform(-50, W), H + 10)
            T.xy = (p.x, p.y)
        self.win.a = .88 + .08 * math.sin(t * 8) + .04 * math.sin(t * 21)
        for k in self.wglow:
            k.a = .30 / 12 * 1.6 * (1 + .12 * math.sin(t * 8))
        for T, k, ph in self.smoke:
            q = (t * .22 + ph) % 1.0
            T.xy = (1203 + 40 * q + 12 * math.sin(q * 6 + ph * 9), 372 + 180 * q)
            k.a = .5 * (1 - q)


# ================================================================================================ city at night
class CityNight(Background):
    key, label = 'city_night', 'City night (lit windows, searchlight, balloons)'

    def build(self):
        n, r, f = self.back, self.rnd, self.front
        self.sky([(0, (.52, .30, .42)), (260, (.22, .16, .34)), (H, (.04, .05, .15))])
        self.stars(40, 420)
        self.glow(1030, 590, 260, 260, (1, .96, .84), .32)
        n.col((1, .97, .88))
        n.ell(1030, 590, 84, 84)
        # searchlight
        n.push()
        n.tr(250, 100)
        self.beam = n.rot(0)
        n.col((1, 1, .9), .10)
        n.tri(0, 0, -60, 700, 60, 700)
        n.pop()
        self.wins = []
        for layer, (col, base, hmin, hmax, litc) in enumerate((((.14, .12, .26), 120, 180, 380, (1, .85, .5)),
                                                                ((.07, .07, .14), 60, 150, 330, (1, .8, .4)))):
            x = -30
            while x < W + 30:
                bw, bh = r.randint(70, 150), r.randint(hmin, hmax)
                n.col(col)
                n.rect(x, base, bw, bh)
                if r.random() < .3:
                    n.rect(x + bw * .4, base + bh, 6, 36)
                    self.wins.append((n.col((1, .2, .2), 0), 0, 2 + r.random() * 2, r.random() * 5, True))
                    n.ell(x + bw * .4 + 3, base + bh + 36, 9, 9)
                for wy in range(int(base + 16), int(base + bh - 14), 26):
                    for wx in range(int(x + 10), int(x + bw - 14), 22):
                        if r.random() < .55:
                            k = n.col(litc, 0)
                            n.rect(wx, wy, 11, 14)
                            self.wins.append((k, .9 if layer else .55, r.uniform(7, 30), r.uniform(0, 30), False))
                x += bw + r.randint(0, 6)
        n.col((.05, .05, .09))
        n.rect(-50, 0, W + 100, 92)
        n.col((.12, .12, .18))
        n.rect(-50, 88, W + 100, 8)
        # a neon sign
        n.col((.1, .1, .15))
        n.rect(60, 420, 150, 54)
        self.neon = n.col((1, .3, .6), .9)
        n.line([76, 447, 100, 462, 124, 432, 148, 462, 172, 432, 196, 447], 4)
        # balloons: pymunk bodies that rise and bump into each other
        self.world = World(W, H, ground=-200, seed=self.seed, walls=True)
        self.balloons = []
        cols = [(.95, .30, .35), (.30, .65, .95), (.98, .82, .25), (.45, .85, .50), (.80, .45, .90), (.98, .58, .22)]
        for i in range(7):
            rad = r.uniform(26, 38)
            p = self.world.particle(r.uniform(60, W - 60), r.uniform(-120, H * .6), r=rad, mass=.4, bounce=.9, gravity_scale=-.07, vmax=46,
                                    collide=True, flutter=.25)
            c = cols[i % len(cols)]
            g = n
            g.push()
            T = g.tr(0, 0)
            R = g.rot(0)
            g.col(c)
            g.ell(0, 0, rad * 1.75, rad * 2.1)
            g.col((1, 1, 1), .35)
            g.ell(-rad * .3, rad * .4, rad * .4, rad * .6)
            g.col(_dk(c, .7))
            g.tri(-6, -rad * 1.05, 6, -rad * 1.05, 0, -rad * 1.2)
            g.col((.9, .9, .9), .8)
            g.line([0, -rad * 1.1, 4, -rad * 1.9, -4, -rad * 2.6], 1.5)
            g.pop()
            self.balloons.append((p, T, R))

    def animate(self, t, dt):
        self.twinkle(t)
        self.beam.angle = 25 * math.sin(t * .35)
        for k, mx, per, ph, blink in self.wins:
            if blink:
                k.a = 1.0 if ((t + ph) % per) < .5 else .12
            else:
                k.a = mx * (1.0 if ((t * 1.0 + ph) % per) < per * .8 else .0)
        self.neon.a = .55 + .45 * (1 if (int(t * 6) % 17) else 0) * (.9 + .1 * math.sin(t * 40))
        for p, T, R in self.balloons:
            if p.y > H + 150:
                p.place(self.rnd.uniform(60, W - 60), -120)
            T.xy = (p.x, p.y)
            R.angle = math.degrees(p.vx) * .01 + 6 * math.sin(t * 1.3 + p.phase)


BACKGROUNDS = {c.key: c for c in (Plain, Library, RainWindow, AutumnPark, WinterCabin, CityNight)}


def make(key, seed=1):
    if key not in BACKGROUNDS:
        raise KeyError('unknown background %r (have: %s)' % (key, ', '.join(BACKGROUNDS)))
    return BACKGROUNDS[key](seed)
