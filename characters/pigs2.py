"""Real pig anatomy for the story pigs (cinema.py imports this at its very end, after birds2).

The old pig was one green ellipse with cat-like pointed ears.  A pig has: a barrel body on short legs ending in cloven trotters,
a broad head with FLOPPY ears folded forward, small eyes set wide under heavy brow wrinkles, jowls, a flat snout DISC with two
nostrils, little tusks, bristles, and a curly tail.  This patches Pig.build in place, so every variant (Mudlog, Spore, Bog, Ninja,
Frost, Magma, Diver, Admiral, Tempest, the Pig King ...) keeps its hats/armour (they draw in extras()) and its animate() hooks:
self.snout / self.snout_s (the snout) and self.arm (the waving foreleg).  Head top stays at ~0.9 r and the feet at ~-0.97 r.
"""
import math

import cinema as C
from cinema import DARK, WHITE


def _mul(c, k):
    return (min(1, c[0] * k), min(1, c[1] * k), min(1, c[2] * k))


def _trotter(n, r, g):
    """A cloven hoof at the origin (ground): two dark toes."""
    n.col((.22, .17, .15))
    n.ell(-r * .08, 0, r * .17, r * .2)
    n.ell(r * .08, 0, r * .17, r * .2)
    n.col((.40, .33, .30), .6)
    n.ell(-r * .09, r * .03, r * .08, r * .07)
    n.ell(r * .07, r * .03, r * .08, r * .07)


def _foreleg(n, r, g):
    """A short thick foreleg hanging from the shoulder (origin) ending in a trotter."""
    n.col(_mul(g, .9))
    n.ell(0, -r * .26, r * .42, r * .62)                                           # the upper leg
    n.col(g)
    n.ell(0, -r * .5, r * .34, r * .5)
    n.push()
    n.tr(0, -r * .74)
    _trotter(n, r, g)
    n.pop()


DEFAULTS = dict(skin=(.43, .74, .27), belly=1.0, shoulders=0.0, tusk=1.0, ears='floppy', eyes='normal', scars=(), patch=False,
                warts=0, stubble=False, jowl=1.0)


def build(self, n):
    r = self.r
    T = dict(DEFAULTS)
    T.update(getattr(self, 'TRAITS', {}))                                         # per-character build, face and scars (see PIG_TRAITS)
    g = T['skin']
    g2 = tuple(min(1, c * 1.0 + (1 - c) * .42) for c in g)                         # the lighter snout / belly tone
    dk = _mul(g, .74)
    self.frame(n)
    # ---- the curly tail and the far foreleg sit behind the body
    n.col(dk)
    pts = []
    for i in range(23):                                                            # a curly tail: a tightening spiral
        a = i / 22.0 * math.pi * 3.4
        rad = r * (.17 - .09 * i / 22.0)
        pts += [-r * 1.03 + rad * math.cos(a) * 1.0 - r * .02 * (i / 22.0), -r * .4 + rad * math.sin(a)]
    n.line([-r * .88, -r * .3] + pts, max(3, r * .07))
    n.push()
    n.tr(-r * .74, -r * .08)
    _foreleg(n, r, dk)
    n.pop()
    # ---- the barrel body
    bw = T['belly']
    if T['shoulders']:                                                             # a hulking build: big rounded shoulders
        for sx in (-1, 1):
            n.col(_mul(g, .6))
            n.ell(sx * r * (.86 + .1 * T['shoulders']), -r * .08, r * (.78 + .5 * T['shoulders']), r * (.78 + .4 * T['shoulders']))
            n.col(g)
            n.ell(sx * r * (.86 + .1 * T['shoulders']), -r * .08, r * (.72 + .5 * T['shoulders']), r * (.72 + .4 * T['shoulders']))
    n.col(_mul(g, .6))
    n.ell(0, -r * .44, r * 2.0 * bw, r * (1.17 + .05 * (bw - 1) * 4))
    n.col(g)
    n.ell(0, -r * .44, r * 1.95 * bw, r * (1.12 + .05 * (bw - 1) * 4))
    n.col(g2, .55)
    n.ell(0, -r * .62, r * 1.3, r * .62)                                           # the lighter belly
    n.col((.2, .45, .17))                                                          # moss on his back
    for dx, dy, s in ((-.7, -.02, .5), (-.2, .06, .46), (.5, -.06, .4)):
        n.ell(r * dx, r * dy, r * s, r * s * .55)
    n.col(dk, .6)
    for dx, dy in ((-.7, -.5), (-.5, -.74), (.6, -.58), (.76, -.4)):                # bristle tufts on the flank
        n.line([r * dx, r * dy, r * (dx - .05), r * (dy + .13)], 2)
        n.line([r * (dx + .08), r * dy, r * (dx + .06), r * (dy + .12)], 2)
    # ---- the head: broad, with big jowls
    n.col(_mul(g, .6))
    n.ell(0, r * .2, r * 1.85, r * 1.51)
    n.col(g)
    n.ell(0, r * .2, r * 1.8, r * 1.46)
    n.col(g2, .5)
    for sx in (-1, 1):
        n.ell(sx * r * .66 * T['jowl'] ** .5, -r * .12, r * .6 * T['jowl'], r * .58 * T['jowl'])      # jowls
    n.col((.18, .12, .10), .16)
    n.ell(0, -r * .5, r * 1.3, r * .3)                                             # the shadow under the chin
    # ---- floppy ears, folded forward and down
    for sx in (-1, 1):
        if T['ears'] == 'erect':                                                   # a wild boar's pricked ears
            n.col(_mul(g, .6))
            n.tri(sx * r * .3, r * .9, sx * r * .96, r * .84, sx * r * .74, r * 1.5)
            n.col(dk)
            n.tri(sx * r * .38, r * .9, sx * r * .88, r * .86, sx * r * .72, r * 1.36)
            n.col((.93, .62, .56), .8)
            n.tri(sx * r * .5, r * .92, sx * r * .82, r * .9, sx * r * .72, r * 1.2)
            continue
        if T['ears'] == 'small':
            n.col(_mul(g, .6))
            n.quad(sx * r * .3, r * .96, sx * r * .78, r * .92, sx * r * .94, r * .5, sx * r * .74, r * .54)
            n.col(dk)
            n.quad(sx * r * .34, r * .94, sx * r * .76, r * .9, sx * r * .88, r * .56, sx * r * .74, r * .6)
            continue
        n.col(_mul(g, .6))
        n.quad(sx * r * .26, r * .96, sx * r * .9, r * .9, sx * r * 1.14, r * .12, sx * r * .86, r * .22)
        n.col(dk)
        n.quad(sx * r * .3, r * .94, sx * r * .86, r * .86, sx * r * 1.08, r * .16, sx * r * .84, r * .28)
        n.col((.93, .62, .56), .85)
        n.quad(sx * r * .46, r * .84, sx * r * .8, r * .78, sx * r * .98, r * .26, sx * r * .84, r * .34)
        n.col(_mul(g, .55), .5)
        n.line([sx * r * .3, r * .94, sx * r * .86, r * .3], 2)
        if T['ears'] == 'torn' and sx > 0:                                         # a bite out of the right ear
            n.col((.1, .1, .12), .9)
            n.tri(r * 1.12, r * .2, r * .96, r * .3, r * 1.06, r * .42)
    # ---- moss on the head, forehead wrinkles, bristles
    n.col((.2, .45, .17))
    for dx, dy, s in ((-.45, .84, .5), (.05, .96, .6), (.5, .82, .42)):
        n.ell(r * dx, r * dy, r * s, r * s * .5)
    n.col((.15, .35, .12))
    n.ell(-r * .3, r * 1.0, r * .3, r * .18)
    n.col(dk, .55)
    for k, y in enumerate((.62, .55, .48)):                                        # wrinkles above the snout
        n.line([-r * (.3 - .03 * k), r * y, 0, r * (y + .05), r * (.3 - .03 * k), r * y], 2)
    # ---- small eyes, set wide, under heavy lids
    for ex in (-.5, .5):
        n.col(_mul(g, .6))
        n.ell(r * ex, r * .34, r * .42, r * .38)                                   # the socket
        n.col(WHITE)
        n.ell(r * ex, r * .32, r * .3, r * .3)
        n.col(DARK)
        n.ell(r * (ex + .03 * (1 if ex > 0 else -1) * -1), r * .31, r * .16, r * .2)
        n.col(WHITE, .9)
        n.ell(r * (ex + .02), r * .36, r * .05, r * .05)
        n.col(dk)
        lid = {'narrow': .3, 'wide': .0}.get(T['eyes'], .2)
        if lid:
            n.ell(r * ex, r * (.44 - (lid - .2) * .5), r * .4, r * lid)            # the heavy eyelid
        if T['eyes'] == 'bags':                                                    # baggy, tired eyes
            n.col(_mul(g, .55), .75)
            n.ell(r * ex, r * .14, r * .38, r * .12)
        if T['eyes'] == 'narrow':
            n.col(dk)
            n.ell(r * ex, r * .18, r * .36, r * .1)
    n.col(DARK)
    n.line([-r * .76, r * .56, -r * .24, r * .42], 3)
    n.line([r * .24, r * .42, r * .76, r * .56], 3)
    # ---- character marks: scars, an eye patch, warts, stubble
    for sc in T['scars']:
        n.col((.93, .84, .74), .9)
        if sc == 'cheek':
            n.line([r * .46, r * .0, r * .78, -r * .22], 3)
            for k in range(3):
                n.line([r * (.52 + .09 * k), -r * (.02 + .05 * k) + r * .05, r * (.5 + .09 * k), -r * (.02 + .05 * k) - r * .05], 2)
        if sc == 'brow':
            n.line([-r * .66, r * .6, -r * .34, r * .24], 3)
            for k in range(3):
                n.line([-r * (.6 - .09 * k) - r * .05, r * (.52 - .09 * k), -r * (.6 - .09 * k) + r * .05, r * (.52 - .09 * k) + r * .03], 2)
    if T['patch']:                                                                  # an eye patch over the right eye
        n.col((.1, .09, .11))
        n.ell(r * .5, r * .32, r * .5, r * .46)
        n.line([r * .26, r * .5, r * -.4, r * .86, -r * .9, r * .5], 3)
        n.line([r * .74, r * .46, r * .98, r * .7], 3)
    if T['warts']:
        for k in range(T['warts']):
            wx, wy = ((-.7, .5), (.8, .62), (-.82, 0), (.3, .84), (-.2, .78), (.84, -.04))[k % 6]
            n.col(_mul(g, .72))
            n.ell(r * wx, r * wy, r * .15, r * .14)
            n.col(_mul(g2, 1.05), .8)
            n.ell(r * (wx - .02), r * (wy + .03), r * .06, r * .05)
    if T['stubble']:
        n.col(_mul(g, .55), .8)
        for k in range(9):
            x = -r * .72 + r * .18 * k
            n.line([x, -r * (.42 + .05 * (k % 2)), x + r * .02, -r * (.52 + .05 * (k % 2))], 2)
    # ---- the snout disc with nostrils (animated through self.snout / self.snout_s)
    n.push()
    self.snout = n.tr(0, -r * .28)
    self.snout_s = n.scl(1, 1)
    n.col(_mul(g2, .8))
    n.ell(0, 0, r * .96, r * .7)                                                   # the rim
    n.col(g2)
    n.ell(0, r * .01, r * .86, r * .6)
    n.col((.78, .96, .6), .6)
    n.ell(-r * .12, r * .1, r * .4, r * .18)
    n.col((.16, .24, .12))
    n.ell(-r * .17, 0, r * .13, r * .24)
    n.ell(r * .17, 0, r * .13, r * .24)
    n.pop()
    n.col((.95, .93, .82))
    for sx in (-1, 1):
        tk = T['tusk']
        n.tri(sx * r * .46, -r * .46, sx * r * (.46 + .08 * tk), -r * .46, sx * r * (.5 + .04 * tk), -r * (.46 + .26 * tk))    # tusks
    # ---- the near foreleg: waves, charges (self.arm)
    n.push()
    n.tr(r * .82, -r * .1)
    self.arm = n.rot(0)
    _foreleg(n, r, g)
    n.pop()
    self.extras(n)
    n.pop()


C.Pig.build = build                                   # patch in place: every Pig variant inherits it

# ---- who is who: each boss gets his own build, skin and marks (read by build() as self.TRAITS)
PIG_TRAITS = {
    'BossPig':     dict(skin=(.40, .66, .26), belly=1.16, warts=3, stubble=True, tusk=1.4, ears='small'),          # Mudlog: a swamp bruiser
    'SporeLord':   dict(skin=(.64, .78, .54), belly=.86, eyes='bags', warts=5, tusk=.5),                              # Sporelord: pale, sickly
    'BogmirePig':  dict(skin=(.55, .68, .24), belly=1.32, eyes='bags', warts=4, jowl=1.35, tusk=.8),                  # Bogmire: bloated
    'ShogunPig':   dict(skin=(.36, .60, .28), belly=.9, eyes='narrow', scars=('brow', 'cheek'), stubble=True, tusk=.8),
    'GlacierPig':  dict(skin=(.60, .82, .74), shoulders=.9, belly=1.1, eyes='narrow', tusk=1.6, ears='small'),         # Glacier: a frozen brute
    'MagmawPig':   dict(skin=(.56, .60, .22), shoulders=.9, belly=1.1, scars=('cheek',), warts=2, tusk=1.7, ears='erect'),
    'PrismPig':    dict(skin=(.55, .86, .62), eyes='wide', tusk=.6),                                                  # Prism: vain and glossy
    'AdmiralPig':  dict(skin=(.52, .70, .32), belly=1.18, patch=True, scars=('cheek',), stubble=True, ears='torn'),   # Admiral: salty old sea pig
    'MarshalPig':  dict(skin=(.44, .72, .30), shoulders=.7, eyes='narrow', scars=('brow',), tusk=1.3),
    'PigKing':     dict(skin=(.47, .77, .31), belly=1.25, jowl=1.35, tusk=1.4),
    'NinjaPig':    dict(eyes='narrow', belly=.9),
    'MagmaPig':    dict(skin=(.52, .64, .24), ears='erect', tusk=1.3),
    'DiverPig':    dict(belly=1.05, eyes='wide'),
    'TempestPig':  dict(eyes='narrow', ears='erect'),
    'BogPig':      dict(skin=(.52, .68, .26), warts=2, eyes='bags'),
    'SporePig':    dict(skin=(.60, .76, .46), warts=2),
}
for _cls in (C, ):
    for _name, _tr in PIG_TRAITS.items():
        _k = getattr(_cls, _name, None)
        if _k is not None:
            _k.TRAITS = _tr
try:
    import cinema2 as _c2
    for _name, _tr in PIG_TRAITS.items():
        _k = getattr(_c2, _name, None)
        if _k is not None:
            _k.TRAITS = _tr
except ImportError:
    pass
