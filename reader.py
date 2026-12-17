"""PHASE 1 - THE READER: a grown man (from humans.py) who reads aloud, with a wardrobe and a mouth that can form visemes.

* Outfits: OUTFITS maps a key to a humans.py stage spec (top / bottom / shoes / colours / hair / beard / glasses) plus a few extras this
  file draws itself (baseball cap, flat cap, scarf).  Reader('suit') builds him in that outfit.
* Mouth: the library's mouth only opens and closes.  Reader._mouth() replaces it with a rig driven by four numbers
  (width, opening, teeth, tongue) - see lipsync.VISEMES for the mouth shapes (closed, AH, EE, OH, OO, F/V, TH/L, S/Z, consonant).
* Book: he holds an open book (hands via the library's two-bone IK); a page can be turned between lines.
* Gaze: lids lower while he reads, lift when he looks up (the library's pupils are fixed, so the lids do the looking).
"""
import math

import vmpath
vmpath.ensure_graphics()
import cinema                                   # noqa: E402  (must be imported before humans)
import humans                                   # noqa: E402
from humans import Human, PX, _ik, _limb, _mix, _mul   # noqa: E402
from cinema import DARK                         # noqa: E402

SKIN_TONES = {
    'light': (.93, .74, .62), 'fair': (.89, .68, .55), 'tan': (.78, .58, .42),
    'brown': (.58, .40, .29), 'dark': (.40, .27, .20),
}

# base stage spec: a 30-year-old man (age drives height, head size, wrinkles ...)
BASE = dict(humans.D)
BASE.update(age=30, label='Reader', key='reader', mode='stand', smile=.35, hc=(.20, .13, .09))

OUTFITS = {
    'tee':      dict(label='T-shirt & jeans', top='tee', sl=.4, bot='jeans', shoe='sneaker', tc=(.25, .55, .75), bc=(.22, .27, .42),
                     hair='short', beard=None),
    'hoodie':   dict(label='Hoodie & jeans', top='hoodie', sl=1, bot='jeans', shoe='sneaker', tc=(.55, .22, .25), bc=(.20, .24, .36),
                     hair='short', beard=None),
    'office':   dict(label='Shirt, tie & chinos', top='shirt', sl=1, bot='chinos', shoe='dress', tc=(.86, .90, .95), bc=(.30, .30, .38),
                     sc=(.12, .08, .06), ac=(.70, .15, .20), hair='neat', beard=None),
    'suit':     dict(label='Business suit', top='suit', sl=1, bot='suit', shoe='dress', tc=(.20, .24, .32), bc=(.20, .24, .32),
                     sc=(.10, .08, .08), ac=(.72, .15, .18), hair='neat', beard='goatee'),
    'cardigan': dict(label='Cardigan & glasses', top='cardigan', sl=1, bot='chinos', shoe='sneaker', tc=(.45, .35, .28),
                     bc=(.40, .38, .34), hair='neat', beard='trim', glasses='round'),
    'work':     dict(label='Dungarees & flat cap', top='work', sl=.4, bot='work', shoe='boot', tc=(.80, .45, .12), bc=(.30, .33, .38),
                     sc=(.35, .25, .15), hair='short', beard='full', hat2='flat', hat2c=(.42, .36, .30)),
    'polo':     dict(label='Polo & baseball cap', top='polo', sl=.4, bot='chinos', shoe='sneaker', tc=(.20, .45, .40),
                     bc=(.58, .52, .42), hair='short', beard='trim', hat2='cap', hat2c=(.80, .20, .20)),
    'winter':   dict(label='Sweater, beanie & scarf', top='sweater', sl=1, bot='jeans', shoe='boot', tc=(.50, .25, .22),
                     bc=(.24, .28, .40), sc=(.25, .18, .12), hair='short', beard='full', hat='beanie', ac=(.92, .78, .25),
                     scarf=(.85, .30, .28)),
    'pyjama':   dict(label='Pyjamas & slippers', top='pyjama', sl=1, bot='pj', shoe='slipper', tc=(.62, .72, .84), bc=(.55, .60, .70),
                     hair='short', beard=None),
}


def make_spec(outfit, **over):
    sp = dict(BASE)
    sp.update(OUTFITS[outfit])
    sp['outfit'] = outfit
    sp.update(over)
    return sp


class Reader(Human):
    """The male reader.  Drive him with set_mouth(), energy, gaze and turn_page(); everything else is the library's Human."""

    def __init__(self, outfit='tee', tone='fair', book=True, **over):
        sp = make_spec(outfit, **over)
        self.outfit = outfit
        self.book = book
        self.scarf = sp.get('scarf')
        self.hat2 = sp.get('hat2')
        self.m = [1.0, 0.0, 0.0, 0.0]            # current mouth: width, opening, teeth, tongue
        self.mt = [1.0, 0.0, 0.0, 0.0]           # target mouth
        self.gain = 1.0                          # exaggeration of the opening
        self.energy = 0.0                        # speech loudness 0..1 (head nods, brows)
        self.gaze_down = 0.0                     # 0 = looking at the viewer, 1 = eyes down on the book
        self._gz = 0.0
        self._lt = None
        self._page_t = -9.0
        self.pageS = None
        t = SKIN_TONES.get(tone, tone) if isinstance(tone, str) else tone
        super().__init__('reader_' + outfit, sp, t)

    # ------------------------------------------------------------------------------------------------ public controls
    def set_mouth(self, w, h, teeth, tongue):
        self.mt = [w, h * self.gain, teeth, tongue]

    def turn_page(self, t):
        self._page_t = t

    # ------------------------------------------------------------------------------------------------ the mouth rig
    def _mouth(self, n, hb, ey, E):
        sp, hh, hw, a = self.sp, self.hh, self.hw, self.age
        u = PX
        my = hb + hh * .22
        mw = hw * .27
        c = hh * .02 * sp['smile']
        # everything lives in one frame at the mouth centre so the whole mouth can be narrowed (pucker) or widened (smile)
        n.push()
        n.tr(0, my * u)
        self.mw_s = n.scl(1, 1)
        n.col(self.lip, .95)
        n.ell(0, -hh * .012 * u, mw * .85 * u, hh * .055 * u)                       # lower lip
        n.col(_mul(self.lip, .86))
        n.ell(0, hh * .012 * u, mw * .9 * u, hh * .028 * u)                         # upper lip
        n.col(DARK, .75)
        n.line([-mw / 2 * u, c * .7 * u, 0, -c * .2 * u, mw / 2 * u, c * .7 * u], 2)
        # the open mouth: scaled from the centre line by the opening
        n.push()
        self.mo_s = n.scl(1, 0.0)
        n.col(self.lip, .98)
        n.ell(0, 0, mw * 1.02 * u, hh * .17 * u)                                    # the lips around the opening
        n.col((.26, .07, .09))
        n.ell(0, 0, mw * .86 * u, hh * .14 * u)                                     # the dark inside
        n.push()                                                                    # tongue rises from the bottom
        n.tr(0, -hh * .068 * u)
        self.tg_s = n.scl(1, 0.0)
        n.col((.86, .42, .44))
        n.ell(0, hh * .03 * u, mw * .56 * u, hh * .085 * u)
        n.pop()
        n.push()                                                                    # upper teeth hang from the top
        n.tr(0, hh * .066 * u)
        self.th_s = n.scl(1, 0.0)
        n.col((.97, .96, .92))
        n.rect(-mw * .31 * u, -hh * .046 * u, mw * .62 * u, hh * .046 * u)
        n.pop()
        n.pop()
        n.pop()
        if sp['smile'] > .6 and a < 10:
            n.col(self.skdd, .35)
        # hats (drawn here because the mouth is the last thing painted before glasses; they sit above the brows)
        if self.hat2 == 'cap':
            hc = sp.get('hat2c', (.8, .2, .2))
            n.col(hc)
            E(0, hb + hh * .93, hw * 1.05, hh * .44)
            n.col(_mul(hc, .78))
            E(0, hb + hh * .715, hw * 1.02, hh * .085)                              # the peak seen from the front
            n.col((1, 1, 1), .85)
            E(0, hb + hh * .98, hw * .12, hh * .09)                                 # a little badge
        elif self.hat2 == 'flat':
            hc = sp.get('hat2c', (.42, .36, .30))
            n.col(hc)
            E(0, hb + hh * .86, hw * 1.16, hh * .36)
            n.col(_mul(hc, .75))
            E(0, hb + hh * .73, hw * .95, hh * .07)
            n.col(_mul(hc, 1.15), .5)
            E(0, hb + hh * .93, hw * .80, hh * .10)

    # ------------------------------------------------------------------------------------------------ arms and the book
    FORE = .62          # the forearms point towards the viewer, so they look shorter than the upper arms
    BW, BH = 15.5, 22.0  # half width and height of the open book

    def _arm_pose(self):
        super()._arm_pose()
        if self.book:
            self._hold(0.0)

    def _hold(self, t, e=0.0):
        """Moves the book with his breathing and nods, and puts both arms (two-bone IK) on its lower corners."""
        sw, sy, H = self.sw, self.shY, self.H
        ua, fe = H * .185, H * .150 * self.FORE
        br = math.sin(t * 1.7)                                           # breathing, in step with the chest
        bx = .55 * math.sin(t * .53) + .30 * math.sin(t * 1.31 + 1.0)
        by = .40 * br + .25 * math.sin(t * .71 + 2.0) - .8 * e * abs(math.sin(t * 5.1))
        ang = 1.3 * math.sin(t * .47) + .8 * math.sin(t * 1.1 + .6) + .6 * e * math.sin(t * 5.1)
        cx, cy = bx, sy - 27 + by
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        p = (t - self._page_t) / .9                                      # the right hand reaches up the page to turn it
        reach = math.sin(math.pi * p) ** 2 if 0 <= p <= 1 else 0.0
        self._book = (cx, cy, ang)
        self._hands = {}
        for side, up, fo in ((1, self.armR, self.foreR), (-1, self.armL, self.foreL)):
            lx, ly = side * (self.BW + .2), -self.BH / 2 + .6            # the lower outer corner, in book coordinates
            if side == 1:
                lx, ly = lx - 2.2 * reach, ly + 15.0 * reach
            wx, wy = cx + lx * ca - ly * sa, cy + lx * sa + ly * ca
            sx, sh = side * (sw / 2 - 1.5), sy - 4
            a1, a2 = _ik(ua, fe, wx - sx, wy - sh, side)
            if up is not None:
                up.angle, fo.angle = a1, a2
            ex, ey = sx + ua * math.sin(math.radians(a1)), sh - ua * math.cos(math.radians(a1))
            self._hands[side] = (ex + fe * math.sin(math.radians(a1 + a2)), ey - fe * math.cos(math.radians(a1 + a2)))
            if getattr(self, 'handT', None) and side in self.handT:
                hx, hy = self._hands[side]
                T, R = self.handT[side]
                T.xy = (hx * PX, (hy - H / 2.0) * PX)
                R.angle = ang
        if getattr(self, 'bookT', None):
            self.bookT.xy = (cx * PX, (cy - H / 2.0) * PX)
            self.bookR.angle = ang

    def _arms(self, n):
        if not self.book or self.sp['top'] == 'wrap':
            return super()._arms(n)
        sp, u, H = self.sp, PX, self.H
        sw, sy = self.sw, self.shY
        Y = lambda h: (h - H / 2.0) * u
        aw = max(3.0, sw * .19 * self.thick)
        ua, fa = H * .185, H * .150 * self.FORE
        slv, sleeve_c = sp['sl'], sp['tc']
        cover = (ua + fa) * slv * (.75 if sp['top'] in ('tee', 'polo', 'work', 'gown') else 1.0)
        if sp['top'] == 'work':
            sleeve_c = sp['tc']
        for side in (1, -1):
            n.push()
            n.tr(side * (sw / 2 - 1.5) * u, (sy - 4.0 - H / 2.0) * u)
            up = n.rot(0)
            n.col(self.sk)
            _limb(n, 0, 0, 0, -ua * u, aw * u, aw * .84 * u)
            n.col(sleeve_c if sp['top'] != 'work' else (.95, .93, .9))
            _limb(n, 0, 0, 0, -min(cover, ua) * u, (aw + 1.0) * u, (aw * .84 + 1.0 - (aw * .16) * min(cover, ua) / ua) * u)
            n.push()
            n.tr(0, -ua * u)
            fo = n.rot(0)
            n.col(self.sk)
            _limb(n, 0, 0, 0, -fa * u, aw * .84 * u, aw * .66 * u)
            if cover > ua:
                n.col(sleeve_c)
                _limb(n, 0, 0, 0, -(cover - ua) * u, (aw * .84 + 1.6) * u, (aw * .68 + 1.4) * u)
            n.pop()
            n.pop()
            if side == 1:
                self.armR, self.foreR = up, fo
            else:
                self.armL, self.foreL = up, fo
        # the book
        n.push()
        self.bookT = n.tr(0, Y(sy - 27))
        self.bookR = n.rot(0)
        pw, ph = self.BW * u, self.BH * u
        n.col((.40, .13, .12))                                                     # cover
        n.rect(-pw - 1.6 * u, -ph / 2 - 1.2 * u, 2 * pw + 3.2 * u, ph + 2.4 * u)
        for s_ in (-1, 1):                                                         # the two pages
            n.col((.96, .93, .84))
            n.rect(0 if s_ > 0 else -pw, -ph / 2, pw, ph)
            n.col((.30, .28, .26), .55)
            for i in range(10):                                                    # lines of print
                ly = ph / 2 - (1.8 + i * 1.9) * u
                x0 = 1.5 * u if s_ > 0 else -pw + 1.5 * u
                n.rect(x0, ly, pw - 3.0 * u - (3 * u if i % 4 == 3 else 0), .35 * u)
        n.col((.55, .50, .42), .55)
        n.rect(-.5 * u, -ph / 2, 1.0 * u, ph)                                     # the gutter
        n.push()                                                                   # a turning page (hinged at the gutter)
        self.pageS = n.scl(1, 0.0)
        n.col((.99, .97, .90))
        n.rect(0, -ph / 2 - .6 * u, pw, ph + 1.2 * u)
        n.col((.30, .28, .26), .4)
        for i in range(8):
            n.rect(1.5 * u, ph / 2 - (1.8 + i * 1.9) * u, pw - 3.0 * u, .35 * u)
        n.pop()
        n.pop()
        # the hands, on top of the book: palm under the corner, fingers curled beneath, thumb on the page
        self.handT = {}
        for side in (1, -1):
            n.push()
            T = n.tr(0, 0)
            R = n.rot(0)
            for i in range(3):                                                      # fingers curled under the lower edge
                n.col(self.skd, .55)
                n.ell(-side * (.9 + 2.7 * i) * u, -4.9 * u, 3.7 * u, 5.4 * u)
                n.col(self.sk)
                n.ell(-side * (.9 + 2.7 * i) * u, -4.7 * u, 3.1 * u, 4.8 * u)
            n.col(self.sk)
            n.ell(0, -.8 * u, 8.0 * u, 7.0 * u)                                     # palm
            n.ell(-side * 2.6 * u, 3.9 * u, 3.4 * u, 7.0 * u)                       # thumb, lying on the page
            n.col(self.skd, .5)
            n.ell(-side * 2.6 * u, 6.6 * u, 2.4 * u, 2.0 * u)                       # thumb nail
            n.pop()
            self.handT[side] = (T, R)
        self._hold(0.0)

    # ------------------------------------------------------------------------------------------------ scarf (after the head)
    def _head(self, n):
        super()._head(n)
        if not self.scarf:
            return
        u, H, sy = PX, self.H, self.shY
        Y = lambda h: (h - H / 2.0) * u
        c = self.scarf
        n.col(c)
        n.quad(-self.sw * .24 * u, Y(sy - 5), self.sw * .24 * u, Y(sy - 5), self.sw * .13 * u, Y(sy + self.neck * .8),
               -self.sw * .13 * u, Y(sy + self.neck * .8))
        n.ell(0, Y(sy - 2), self.sw * .50 * u, 9 * u)
        n.col(_mul(c, .82))
        n.ell(-self.sw * .12 * u, Y(sy + 1), self.sw * .22 * u, 6 * u)
        n.col(c)
        n.rect(self.sw * .06 * u, Y(sy - 13), 7 * u, 11 * u)                        # the hanging end
        n.col((1, 1, 1), .8)
        for k in range(3):
            n.rect(self.sw * .06 * u, Y(sy - 11 + k * 3.2), 7 * u, 1.1 * u)

    # ------------------------------------------------------------------------------------------------ per-frame
    def animate(self, t):
        dt = 0.0 if self._lt is None else t - self._lt
        if dt < 0 or dt > .5:
            dt = 1 / 30.0
        self._lt = t
        super().animate(t)
        if self.book and getattr(self, 'bookT', None):
            self._hold(t, self.energy)
        k = 1 - math.exp(-dt * 32)
        for i in range(4):
            self.m[i] += (self.mt[i] - self.m[i]) * k
        w, h, te, tg = self.m
        self.mw_s.xyz = (max(.3, w), 1, 1)
        self.mo_s.xyz = (1, max(0.0, min(1.25, h)), 1)
        self.th_s.xyz = (1, max(0.0, min(1.0, te)), 1)
        self.tg_s.xyz = (1, max(0.0, min(1.0, tg)), 1)
        # head and eyes: nods with loudness; lids lowered while reading, with a glance up now and then
        e = self.energy
        self.headR.angle += 2.2 * e * math.sin(t * 5.1) + 1.2 * e * math.sin(t * 8.3)
        self.headT.xy = (self.headT.xy[0], self.headT.xy[1] - 1.1 * e * PX * abs(math.sin(t * 5.1)))
        glance = 0.0 if (t % 4.1) > 3.55 else 1.0
        self._gz += (self.gaze_down * glance - self._gz) * (1 - math.exp(-dt * 9))
        for L in self.lids:
            L.xyz = (1, max(L.xyz[1], .42 * self._gz), 1)
        # page turn
        if self.pageS is not None:
            p = (t - self._page_t) / .55
            if 0 <= p <= 1:
                self.pageS.xyz = (math.cos(math.pi * p), 1.0 - .06 * math.sin(math.pi * p), 1)
            else:
                self.pageS.xyz = (1, 0.0, 1)
        # without a book he gestures with the right forearm while he talks
        if not self.book and self.armR is not None and self.sp['mode'] == 'stand':
            g = min(1.0, e * 1.6)
            self.armR.angle += g * (14 + 6 * math.sin(t * 2.3))
            self.foreR.angle += g * (-78 + 16 * math.sin(t * 3.7))
