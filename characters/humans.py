"""Realistic HUMAN characters - group 1: THE MAN, 50 stages from newborn to bedridden at 96.

One parametric male body (front view, y up, drawn in the same Node/Actor vector style as the birds and pigs) whose proportions
come from real anthropometric tables: stature, head size, leg length, shoulder width, neck, posture, skin, hair, wrinkles,
frailty.  The 50 stages are *data* (STAGES below); the drawing code never changes.  cinema.py imports this last (see bottom).

    Newborn .. 18 months ... lying / sitting / crawling / first steps
    2 .. 17 years ........... toddler, child, teenager (growth spurt, first stubble)
    18 .. 80 years .......... young man, working man, paunch, receding hair, grey, reading glasses, retired
    82 .. 88 years .......... cane, walker (stooped), wheelchair
    90 .. 96 years .......... sitting up in bed, drip, lying in bed, oxygen, eyes closed

Scale: PX pixels per centimetre, so characters are drawn at true relative size (a 1-year-old is 76/177 of an adult).
Actor.r = half the stature, the origin is the middle of the body and the feet are at -r (like every other actor).
Poses (anything animate() understands): idle, talk, wave, walk, sleep, kick (babies), crawl.

    FACTORY['man01'] .. FACTORY['man50']      (also FACTORY['man_newborn'], ... by key)
    humans.build_man(index_or_key, tone=None)  tone = base skin colour (r,g,b) 0..1 - any skin tone works
"""
import math

import cinema as C
from cinema import Actor, DARK, WHITE

PX = 1.9                                                       # pixels per centimetre


# ------------------------------------------------------------------------------------------------ small tools
def _mix(a, b, k):
    return tuple(a[i] * (1 - k) + b[i] * k for i in range(3))


def _mul(c, k):
    return tuple(max(0.0, min(1.0, v * k)) for v in c)


def interp(tab, x):
    if x <= tab[0][0]:
        return tab[0][1]
    for (x0, y0), (x1, y1) in zip(tab, tab[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / float(x1 - x0)
    return tab[-1][1]


def _limb(n, x0, y0, x1, y1, w0, w1):
    """A tapered limb segment with round ends (pixels)."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    n.quad(x0 + nx * w0 / 2, y0 + ny * w0 / 2, x1 + nx * w1 / 2, y1 + ny * w1 / 2,
           x1 - nx * w1 / 2, y1 - ny * w1 / 2, x0 - nx * w0 / 2, y0 - ny * w0 / 2)
    n.ell(x0, y0, w0, w0)
    n.ell(x1, y1, w1, w1)


def _ik(L1, L2, dx, dy, side):
    """Two-bone arm IK. Arm hangs along -y at angle 0 (positive = counter-clockwise = towards +x).
    Returns (upper-arm angle, forearm angle relative to the upper arm) in degrees for a hand at (dx, dy) from the shoulder."""
    d = max(1e-3, min(math.hypot(dx, dy), L1 + L2 - 0.05))
    th = math.atan2(dx, -dy)
    al = math.acos(max(-1, min(1, (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d))))
    a1 = th + side * al
    ex, ey = L1 * math.sin(a1), -L1 * math.cos(a1)
    tx, ty = dx * d / math.hypot(dx, dy), dy * d / math.hypot(dx, dy)
    af = math.atan2(tx - ex, -(ty - ey))
    return math.degrees(a1), math.degrees(af - a1)


# ------------------------------------------------------------------------------------------------ growth tables (age in years)
T_H = [(0, 50), (.25, 61), (.5, 67), (.75, 72), (1, 76), (1.5, 82), (2, 87), (3, 95), (4, 102), (5, 109), (6, 115), (7, 122),
       (8, 128), (9, 133), (10, 139), (11, 144), (12, 151), (13, 158), (14, 165), (15, 170), (16, 173), (17, 175), (18, 177),
       (50, 177), (62, 175.5), (70, 174), (80, 171), (86, 167), (90, 165), (96, 162)]
T_HF = [(0, 49), (.25, 60), (.5, 66), (.75, 70.5), (1, 75), (1.5, 81), (2, 86), (3, 94), (4, 101), (5, 108), (6, 114), (7, 120), (8, 126),
        (9, 132), (10, 138), (11, 145), (12, 152), (13, 157), (14, 160), (15, 162), (16, 163), (18, 163), (50, 163), (62, 161.5), (70, 160),
        (80, 157), (86, 153), (90, 151), (96, 148)]
T_HEAD = [(0, 13.5), (1, 17.5), (3, 19.3), (6, 20.4), (10, 21.5), (14, 22.5), (18, 23), (96, 23)]
T_HEADW = [(0, .98), (1, .92), (5, .84), (12, .78), (18, .75), (96, .74)]
T_LEG = [(0, .29), (.5, .32), (1, .38), (3, .43), (6, .46), (10, .47), (14, .48), (18, .48), (96, .46)]
T_SHW = [(0, .27), (1, .27), (6, .245), (12, .235), (15, .245), (18, .26), (50, .265), (96, .235)]
T_NECK = [(0, .05), (1, .12), (10, .2), (18, .26), (80, .2), (96, .12)]
T_WRINK = [(0, 0), (32, 0), (40, .1), (50, .25), (60, .4), (70, .6), (80, .8), (90, 1.0)]
T_FRAIL = [(0, 0), (76, 0), (84, .3), (90, .6), (96, 1.0)]
T_STOOP = [(0, 0), (64, 0), (72, .25), (80, .5), (88, .85), (96, 1.0)]
T_GRAY = [(0, 0), (30, 0), (42, .25), (55, .6), (68, .9), (75, 1.0)]
T_FE = [(0, .38), (1, .41), (6, .46), (18, .50)]                # eye line, fraction of head height above the chin


# ------------------------------------------------------------------------------------------------ the 50 stages
D = dict(mode='stand', top='tee', sl=.4, bot='jeans', shoe='sneaker', tc=(.25, .45, .70), bc=(.22, .27, .42), sc=(.9, .9, .9),
         ac=None, hair='short', hl=.80, beard=None, glasses=None, prop=None, smile=.5, eyes='open', arms=None, hat=None,
         belly=None, hc=(.20, .13, .09), extra=None, sex='m', bust=None, bow=None, ear=None)

_ST = []


def S(label, age, **kw):
    d = dict(D)
    d.update(kw)
    d['label'], d['age'] = label, age
    _ST.append(d)


# -- infancy
S('Newborn, swaddled', 0, mode='lie', top='wrap', bot='none', shoe='none', tc=(.93, .91, .82), hair='wisp', eyes='closed', hat='beanie',
  ac=(.62, .78, .90), smile=0)
S('3 months, on his back', .25, mode='lie', top='onesie', sl=.35, bot='diaper', shoe='socks', tc=(.65, .82, .92), hair='wisp', smile=.4)
S('6 months, sitting up', .5, mode='floor', top='onesie', sl=.35, bot='diaper', shoe='socks', tc=(.97, .85, .45), hair='tuft', smile=.8)
S('9 months, crawling', .75, mode='crawl', top='onesie', sl=1, bot='diaper', shoe='socks', tc=(.55, .78, .58), hair='tuft', smile=.7)
S('12 months, first steps', 1, top='tee', sl=.35, bot='diaper', shoe='socks', tc=(.93, .55, .45), hair='fuzz', smile=.8, arms=((72, 42), (-72, -42)))
S('18 months, toddler', 1.5, top='tee', sl=.35, bot='shorts', shoe='sneaker', tc=(.95, .78, .25), bc=(.25, .40, .62), hair='fuzz', smile=.8)
# -- childhood
S('2 years', 2, top='tee', sl=.4, bot='shorts', shoe='sneaker', tc=(.35, .65, .85), bc=(.65, .55, .38), hair='fringe', smile=.8)
S('3 years', 3, top='tee', sl=.4, bot='shorts', shoe='sneaker', tc=(.85, .30, .30), bc=(.28, .36, .55), hair='mop', smile=.8)
S('4 years', 4, top='tee', sl=.4, bot='shorts', shoe='sneaker', tc=(.40, .72, .45), bc=(.30, .32, .38), hair='mop', smile=.8)
S('5 years', 5, top='tee', sl=.4, bot='jeans', shoe='sneaker', tc=(.95, .62, .20), hair='boy', smile=.8)
S('6 years', 6, top='tee', sl=.4, bot='shorts', shoe='sneaker', tc=(.30, .50, .80), bc=(.35, .42, .30), hair='boy', smile=.7)
S('7 years', 7, top='tee', sl=.4, bot='jeans', shoe='sneaker', tc=(.82, .25, .28), hair='boy', smile=.7)
S('8 years', 8, top='hoodie', sl=1, bot='jeans', shoe='sneaker', tc=(.30, .62, .52), hair='boy', smile=.6)
S('9 years', 9, top='tee', sl=.4, bot='shorts', shoe='sneaker', tc=(.20, .30, .55), bc=(.55, .50, .40), hair='boy', smile=.6)
S('10 years', 10, top='tee', sl=.4, bot='jeans', shoe='sneaker', tc=(.88, .70, .20), hair='school', smile=.6)
S('11 years', 11, top='polo', sl=.4, bot='chinos', shoe='sneaker', tc=(.25, .50, .35), bc=(.55, .48, .36), hair='school', smile=.5)
S('12 years', 12, top='hoodie', sl=1, bot='jeans', shoe='sneaker', tc=(.55, .30, .55), hair='school', smile=.5)
# -- teens
S('13 years', 13, top='tee', sl=.4, bot='jeans', shoe='sneaker', tc=(.18, .18, .22), hair='teen', smile=.4)
S('14 years', 14, top='hoodie', sl=1, bot='jeans', shoe='sneaker', tc=(.75, .25, .20), hair='teen', smile=.3)
S('15 years', 15, top='tee', sl=.4, bot='jeans', shoe='sneaker', tc=(.30, .55, .75), hair='teen', smile=.3)
S('16 years', 16, top='hoodie', sl=1, bot='jeans', shoe='sneaker', tc=(.25, .30, .28), hair='teen', smile=.3, beard='fuzz')
S('17 years', 17, top='tee', sl=.4, bot='jeans', shoe='sneaker', tc=(.88, .88, .86), hair='teen', smile=.3, beard='fuzz')
# -- adulthood
S('18 years', 18, top='hoodie', sl=1, bot='jeans', shoe='sneaker', tc=(.20, .28, .52), hair='short', smile=.4, beard='fuzz')
S('20 years', 20, top='tee', sl=.4, bot='jeans', shoe='sneaker', tc=(.72, .22, .25), hair='short', smile=.4, beard='stubble')
S('23 years', 23, top='shirt', sl=1, bot='chinos', shoe='dress', tc=(.72, .82, .92), bc=(.45, .40, .32), sc=(.28, .18, .12), hair='short', smile=.4)
S('26 years', 26, top='polo', sl=.4, bot='chinos', shoe='sneaker', tc=(.20, .45, .40), bc=(.58, .52, .42), hair='short', smile=.4, beard='trim')
S('30 years', 30, top='suit', sl=1, bot='suit', shoe='dress', tc=(.20, .24, .32), bc=(.20, .24, .32), sc=(.10, .08, .08), ac=(.72, .15, .18),
  hair='neat', smile=.3, beard='goatee')
S('34 years', 34, top='work', sl=.4, bot='work', shoe='boot', tc=(.80, .45, .12), bc=(.30, .33, .38), sc=(.35, .25, .15), hair='short', smile=.3)
S('38 years', 38, top='sweater', sl=1, bot='chinos', shoe='sneaker', tc=(.50, .25, .22), bc=(.35, .35, .38), hair='neat', smile=.3, beard='full',
  belly=.15)
S('42 years', 42, top='shirt', sl=1, bot='chinos', shoe='dress', tc=(.88, .88, .90), bc=(.30, .32, .40), sc=(.12, .08, .06), ac=(.25, .30, .50),
  hair='neat', smile=.25, beard='mustache', glasses='reading', belly=.3)
S('46 years', 46, top='polo', sl=.4, bot='chinos', shoe='sneaker', tc=(.30, .40, .65), bc=(.55, .50, .40), hair='neat', hl=.77, smile=.2, belly=.4)
S('50 years', 50, top='shirt', sl=1, bot='chinos', shoe='dress', tc=(.55, .65, .75), bc=(.35, .33, .30), sc=(.15, .10, .08), hair='receding',
  hl=.72, smile=.2, beard='full', glasses='round', belly=.5)
S('54 years', 54, top='sweater', sl=1, bot='chinos', shoe='sneaker', tc=(.28, .42, .34), bc=(.42, .40, .36), hair='receding', hl=.68, smile=.2,
  glasses='round', belly=.55)
S('58 years', 58, top='polo', sl=.4, bot='chinos', shoe='sneaker', tc=(.65, .30, .25), bc=(.50, .46, .38), hair='thin', hl=.66, smile=.2,
  beard='trim', glasses='thick', belly=.55)
S('62 years', 62, top='shirt', sl=1, bot='suit', shoe='dress', tc=(.80, .84, .88), bc=(.30, .30, .34), sc=(.10, .08, .08), hair='crown',
  smile=.15, glasses='thick', belly=.55)
S('65 years, retired', 65, top='cardigan', sl=1, bot='chinos', shoe='sneaker', tc=(.45, .35, .28), bc=(.40, .38, .34), hair='crown', smile=.2,
  beard='mustache', glasses='thick', belly=.5)
S('71 years', 71, top='sweater', sl=1, bot='chinos', shoe='sneaker', tc=(.40, .28, .40), bc=(.38, .38, .40), hair='crown', smile=.15,
  beard='full', glasses='thick', belly=.45)
S('74 years', 74, top='cardigan', sl=1, bot='chinos', shoe='sneaker', tc=(.30, .42, .50), bc=(.42, .40, .36), hair='crown', smile=.1, glasses='thick',
  belly=.4)
S('77 years', 77, top='shirt', sl=1, bot='chinos', shoe='dress', tc=(.78, .76, .68), bc=(.36, .34, .32), sc=(.12, .10, .08), hair='crown',
  smile=.1, glasses='thick', belly=.35)
S('80 years', 80, top='cardigan', sl=1, bot='chinos', shoe='slipper', tc=(.55, .42, .30), bc=(.38, .38, .38), hair='sparse', smile=0,
  glasses='thick', belly=.25, beard='stubble')
# -- old age and care
S('82 years, with a cane', 82, top='cardigan', sl=1, bot='chinos', shoe='slipper', tc=(.32, .40, .48), bc=(.40, .38, .36), hair='sparse', smile=0,
  glasses='thick', prop='cane', belly=.2)
S('84 years, with a walker', 84, top='sweater', sl=1, bot='chinos', shoe='slipper', tc=(.60, .50, .38), bc=(.36, .36, .38), hair='sparse',
  smile=-.1, glasses='thick', prop='walker', belly=.15, beard='stubble')
S('86 years, stooped on a walker', 86, top='cardigan', sl=1, bot='pj', shoe='slipper', tc=(.50, .55, .62), bc=(.55, .60, .70), hair='sparse',
  smile=-.15, prop='walker', belly=.1)
S('88 years, in a wheelchair', 88, mode='sit', top='cardigan', sl=1, bot='chinos', shoe='slipper', tc=(.45, .50, .55), bc=(.38, .38, .40),
  hair='sparse', smile=-.2, prop='wheelchair', belly=.1, glasses='thick')
S('89 years, wheelchair and blanket', 89, mode='sit', top='sweater', sl=1, bot='chinos', shoe='slipper', tc=(.62, .56, .48), bc=(.38, .38, .40),
  hair='sparse', smile=-.2, prop='wheelchair', extra='lapblanket', belly=0, eyes='half', beard='stubble')
S('90 years, sitting up in bed', 90, mode='bedsit', top='pyjama', sl=1, bot='blanket', shoe='none', tc=(.62, .72, .84), hair='sparse', smile=-.2,
  prop='bed', belly=0, eyes='half')
S('91 years, bed and drip', 91, mode='bedsit', top='gown', sl=.4, bot='blanket', shoe='none', tc=(.70, .82, .88), hair='sparse', smile=-.25,
  prop='bed', extra='iv', belly=0, eyes='half', beard='stubble')
S('92 years, lying in bed', 92, mode='bedlie', top='pyjama', sl=1, bot='blanket', shoe='none', tc=(.62, .72, .84), hair='sparse', smile=-.25,
  prop='bed', belly=0, eyes='half')
S('94 years, bed and oxygen', 94, mode='bedlie', top='gown', sl=.4, bot='blanket', shoe='none', tc=(.70, .82, .88), hair='sparse', smile=-.3,
  prop='bed', extra='oxygen', belly=0, eyes='half', beard='stubble')
S('96 years, bedridden', 96, mode='bedlie', top='gown', sl=.4, bot='blanket', shoe='none', tc=(.78, .86, .90), hair='sparse', smile=-.35,
  prop='bed', extra='oxygen+iv', belly=0, eyes='closed', beard='stubble')

STAGES = _ST
assert len(STAGES) == 50, len(STAGES)
for _i, _s in enumerate(STAGES):
    _s['key'] = 'man%02d' % (_i + 1)

# ================================================================================================ THE WOMAN: 50 stages (same ages)
_SF = []
BRN, BLD, BLK, AUB, DBR = (.22, .13, .08), (.80, .62, .30), (.07, .05, .06), (.50, .20, .10), (.30, .18, .10)


def SF(label, age, **kw):
    d = dict(D)
    d.update(kw)
    d.update(label=label, age=age, sex='f')
    _SF.append(d)


# -- infancy
SF('Newborn, swaddled', 0, mode='lie', top='wrap', bot='none', shoe='none', tc=(.97, .88, .88), hair='wisp', eyes='closed', hat='beanie', ac=(.95, .70, .78), smile=0, hc=BRN)
SF('3 months, on her back', .25, mode='lie', top='onesie', sl=.35, bot='diaper', shoe='socks', tc=(.97, .75, .82), hair='wisp', smile=.4, bow=(.95, .55, .70), hc=BRN)
SF('6 months, sitting up', .5, mode='floor', top='onesie', sl=.35, bot='diaper', shoe='socks', tc=(.80, .72, .92), hair='tuft', smile=.8, bow=(.98, .85, .40), hc=BLD)
SF('9 months, crawling', .75, mode='crawl', top='onesie', sl=1, bot='diaper', shoe='socks', tc=(.62, .85, .78), hair='tuft', smile=.7, hc=BRN)
SF('12 months, first steps', 1, top='dress', sl=.35, bot='dress', shoe='socks', tc=(.97, .70, .75), hair='fuzz', smile=.8, arms=((72, 42), (-72, -42)), bow=(.98, .98, .95), hc=BLD)
SF('18 months, toddler', 1.5, top='dress', sl=.35, bot='dress', shoe='sneaker', tc=(.55, .78, .92), sc=(.95, .85, .90), hair='fuzz', smile=.8, hc=BRN)
# -- childhood
SF('2 years', 2, top='tee', sl=.4, bot='leggings', shoe='sneaker', tc=(.95, .60, .72), bc=(.45, .40, .65), hair='fringe', smile=.8, bow=(.95, .55, .70), hc=AUB)
SF('3 years', 3, top='dress', sl=.4, bot='dress', shoe='sneaker', tc=(.90, .35, .45), sc=(.95, .95, .95), hair='pigtails', smile=.8, ac=(.95, .85, .25), hc=BRN)
SF('4 years', 4, top='tee', sl=.4, bot='skirt', shoe='sneaker', tc=(.98, .85, .30), bc=(.40, .55, .85), hair='pigtails', smile=.8, ac=(.9, .3, .5), hc=BLD)
SF('5 years', 5, top='tee', sl=.4, bot='jeans', shoe='sneaker', tc=(.65, .45, .85), hair='ponytail', smile=.8, ac=(.95, .55, .70), hc=BRN)
SF('6 years', 6, top='dress', sl=.4, bot='dress', shoe='sneaker', tc=(.35, .70, .70), hair='bob', smile=.7, hc=BLK)
SF('7 years', 7, top='hoodie', sl=1, bot='leggings', shoe='sneaker', tc=(.92, .50, .60), bc=(.30, .30, .38), hair='ponytail', smile=.7, ac=(.4, .5, .9), hc=AUB)
SF('8 years', 8, top='tee', sl=.4, bot='skirt', shoe='sneaker', tc=(.40, .72, .45), bc=(.35, .40, .75), hair='pigtails', smile=.6, ac=(.95, .8, .2), hc=BRN)
SF('9 years', 9, top='tee', sl=.4, bot='jeans', shoe='sneaker', tc=(.90, .40, .35), hair='long', smile=.6, hc=BLD)
SF('10 years', 10, top='dress', sl=.4, bot='dress', shoe='sneaker', tc=(.55, .45, .82), hair='long', smile=.6, hc=DBR)
SF('11 years', 11, top='hoodie', sl=1, bot='jeans', shoe='sneaker', tc=(.30, .62, .60), hair='ponytail', smile=.5, ac=(.9, .3, .4), hc=BRN)
SF('12 years', 12, top='tee', sl=.4, bot='leggings', shoe='sneaker', tc=(.92, .72, .25), bc=(.25, .27, .35), hair='long', smile=.5, hc=BLK)
# -- teens
SF('13 years', 13, top='hoodie', sl=1, bot='jeans', shoe='sneaker', tc=(.68, .35, .55), hair='long', smile=.4, hc=BRN)
SF('14 years', 14, top='tee', sl=.4, bot='skirt', shoe='sneaker', tc=(.88, .88, .90), bc=(.25, .30, .55), hair='long', smile=.4, hc=BLD)
SF('15 years', 15, top='sweater', sl=1, bot='jeans', shoe='sneaker', tc=(.78, .40, .38), hair='ponytail', smile=.4, ac=(.2, .2, .25), hc=DBR)
SF('16 years', 16, top='tee', sl=.4, bot='jeans', shoe='sneaker', tc=(.25, .50, .70), hair='long', smile=.4, hc=BRN)
SF('17 years', 17, top='dress', sl=.4, bot='dress', shoe='dress', tc=(.30, .35, .65), sc=(.18, .15, .15), hair='long', smile=.4, hc=AUB)
# -- adulthood
SF('18 years', 18, top='hoodie', sl=1, bot='jeans', shoe='sneaker', tc=(.50, .72, .60), hair='long', smile=.4, hc=BRN)
SF('20 years', 20, top='shirt', sl=1, bot='skirt', shoe='dress', tc=(.97, .93, .88), bc=(.35, .25, .40), sc=(.25, .15, .12), hair='bob', smile=.4, ear=(.92, .78, .35), hc=BLK)
SF('23 years', 23, top='shirt', sl=1, bot='chinos', shoe='dress', tc=(.75, .85, .95), bc=(.30, .30, .38), sc=(.20, .13, .10), hair='ponytail', smile=.4, ac=(.2, .2, .25), hc=BLD)
SF('26 years', 26, top='dress', sl=.4, bot='dress', shoe='dress', tc=(.72, .18, .28), sc=(.15, .10, .10), hair='long', smile=.4, ear=(.92, .78, .35), hc=BRN)
SF('30 years', 30, top='suit', sl=1, bot='skirt', shoe='dress', tc=(.25, .28, .38), bc=(.25, .28, .38), sc=(.10, .08, .08), ac=(.95, .95, .95), hair='bun', smile=.3, ear=(.9, .9, .92), hc=DBR)
SF('34 years', 34, top='tee', sl=.4, bot='chinos', shoe='sneaker', tc=(.25, .60, .62), bc=(.25, .60, .62), hair='ponytail', smile=.3, ac=(.2, .2, .25), hc=AUB)
SF('38 years', 38, top='sweater', sl=1, bot='jeans', shoe='boot', tc=(.80, .60, .35), sc=(.30, .20, .14), hair='bob', smile=.3, ear=(.92, .78, .35), hc=BRN, belly=.1)
SF('42 years', 42, top='shirt', sl=1, bot='chinos', shoe='dress', tc=(.90, .88, .94), bc=(.30, .32, .42), sc=(.18, .12, .10), hair='bob', smile=.25, glasses='reading', hc=BLK, belly=.15)
SF('46 years', 46, top='dress', sl=.4, bot='dress', shoe='dress', tc=(.30, .55, .45), sc=(.20, .15, .12), hair='long', smile=.2, ear=(.9, .9, .92), hc=DBR, belly=.2)
SF('50 years', 50, top='cardigan', sl=1, bot='skirt', shoe='dress', tc=(.55, .40, .55), bc=(.30, .30, .34), sc=(.15, .10, .10), hair='bob', smile=.2, glasses='round', hc=BRN, belly=.25)
SF('54 years', 54, top='shirt', sl=1, bot='chinos', shoe='sneaker', tc=(.88, .60, .55), bc=(.38, .38, .42), hair='pixie', smile=.2, glasses='round', hc=BRN, belly=.25)
SF('58 years', 58, top='sweater', sl=1, bot='skirt', shoe='dress', tc=(.45, .50, .70), bc=(.28, .28, .30), sc=(.15, .12, .12), hair='curly', smile=.2, ear=(.9, .9, .92), hc=BLK, belly=.3)
SF('62 years', 62, top='dress', sl=.4, bot='dress', shoe='dress', tc=(.40, .55, .70), sc=(.22, .16, .14), hair='curly', smile=.15, glasses='thick', hc=BRN, belly=.3)
SF('65 years, retired', 65, top='cardigan', sl=1, bot='chinos', shoe='sneaker', tc=(.62, .45, .55), bc=(.40, .40, .44), hair='perm', smile=.2, glasses='thick', hc=BRN, belly=.3)
SF('71 years', 71, top='shirt', sl=1, bot='skirt', shoe='dress', tc=(.90, .88, .80), bc=(.35, .40, .50), sc=(.20, .15, .12), hair='perm', smile=.15, glasses='thick', hc=BRN, belly=.3)
SF('74 years', 74, top='sweater', sl=1, bot='chinos', shoe='sneaker', tc=(.42, .60, .60), bc=(.42, .42, .46), hair='perm', smile=.1, glasses='thick', hc=BRN, belly=.25)
SF('77 years', 77, top='dress', sl=.4, bot='dress', shoe='dress', tc=(.55, .62, .78), sc=(.25, .20, .20), hair='oldbun', smile=.1, glasses='thick', hc=BRN, belly=.2)
SF('80 years', 80, top='cardigan', sl=1, bot='skirt', shoe='slipper', tc=(.70, .55, .60), bc=(.38, .38, .42), hair='oldbun', smile=0, glasses='thick', hc=BRN, belly=.15)
# -- old age and care
SF('82 years, with a cane', 82, top='cardigan', sl=1, bot='skirt', shoe='slipper', tc=(.45, .55, .65), bc=(.35, .35, .40), hair='oldbun', smile=0, glasses='thick', prop='cane', hc=BRN, belly=.1)
SF('84 years, with a walker', 84, top='sweater', sl=1, bot='chinos', shoe='slipper', tc=(.68, .58, .50), bc=(.38, .38, .42), hair='oldbun', smile=-.1, glasses='thick', prop='walker', hc=BRN, belly=.1)
SF('86 years, stooped on a walker', 86, top='pyjama', sl=1, bot='pj', shoe='slipper', tc=(.85, .70, .78), bc=(.85, .70, .78), hair='oldbun', smile=-.15, prop='walker', hc=BRN, belly=.05)
SF('88 years, in a wheelchair', 88, mode='sit', top='cardigan', sl=1, bot='chinos', shoe='slipper', tc=(.55, .50, .62), bc=(.38, .38, .42), hair='oldbun', smile=-.2, prop='wheelchair', glasses='thick', hc=BRN, belly=0)
SF('89 years, wheelchair and blanket', 89, mode='sit', top='sweater', sl=1, bot='chinos', shoe='slipper', tc=(.75, .65, .55), bc=(.38, .38, .42), hair='oldbun', smile=-.2, prop='wheelchair', extra='lapblanket', eyes='half', hc=BRN, belly=0)
SF('90 years, sitting up in bed', 90, mode='bedsit', top='pyjama', sl=1, bot='blanket', shoe='none', tc=(.88, .74, .82), hair='perm', smile=-.2, prop='bed', eyes='half', hc=BRN, belly=0)
SF('91 years, bed and drip', 91, mode='bedsit', top='gown', sl=.4, bot='blanket', shoe='none', tc=(.74, .84, .90), hair='perm', smile=-.25, prop='bed', extra='iv', eyes='half', hc=BRN, belly=0)
SF('92 years, lying in bed', 92, mode='bedlie', top='pyjama', sl=1, bot='blanket', shoe='none', tc=(.88, .74, .82), hair='perm', smile=-.25, prop='bed', eyes='half', hc=BRN, belly=0)
SF('94 years, bed and oxygen', 94, mode='bedlie', top='gown', sl=.4, bot='blanket', shoe='none', tc=(.74, .84, .90), hair='perm', smile=-.3, prop='bed', extra='oxygen', eyes='half', hc=BRN, belly=0)
SF('96 years, bedridden', 96, mode='bedlie', top='gown', sl=.4, bot='blanket', shoe='none', tc=(.80, .88, .92), hair='perm', smile=-.35, prop='bed', extra='oxygen+iv', eyes='closed', hc=BRN, belly=0)
STAGES_F = _SF
assert len(STAGES_F) == 50, len(STAGES_F)
for _i, _s in enumerate(STAGES_F):
    _s['key'] = 'wom%02d' % (_i + 1)


FEM_HAIR = {'bob': 'mop', 'long': 'teen', 'ponytail': 'school', 'pigtails': 'fringe', 'bun': 'short', 'pixie': 'short', 'curly': 'short',
            'perm': 'short', 'oldbun': 'thin'}
SKIN = (.93, .74, .60)


# ------------------------------------------------------------------------------------------------ the character
class Human(Actor):
    """A man at one stage of life.  sp = a STAGES entry; tone = base skin colour."""

    def __init__(self, name, sp, tone=None, z=5):
        self.sp = sp
        a = sp['age']
        self.age = a
        self.tone = tone or SKIN
        self.u = PX
        mode = sp['mode']
        self.lying = mode in ('lie', 'bedlie')
        self.frail = sp.get('frail', interp(T_FRAIL, a))
        self.stoop = sp.get('stoop', interp(T_STOOP, a))
        self.wr = sp.get('wr', interp(T_WRINK, a))
        self.gray = sp.get('gray', interp(T_GRAY, a))
        self.sex = sp.get('sex', 'm')
        f = self.sex == 'f'
        H = interp(T_HF if f else T_H, a)
        self.H = H
        self.hh = interp(T_HEAD, a) * (interp([(0, 1), (10, 1), (16, .95)], a) if f else 1.0)
        self.hw = self.hh * interp(T_HEADW, a)
        self.legf = interp(T_LEG, a)
        self.sw = H * interp(T_SHW, a) * (1 - .07 * self.stoop) * (interp([(0, 1), (12, 1), (18, .905)], a) if f else 1.0)
        self.neck = max(.6, self.hh * interp(T_NECK, a) * (1 - .75 * self.stoop))
        self.hip0 = H * self.legf                                                  # hip height when standing
        self.sh0 = H - self.hh - self.neck                                         # shoulder height when standing
        self.torso = self.sh0 - self.hip0
        self.hipw = self.sw * ((.92 if a < 3 else .80) if not f else interp([(0, .92), (3, .90), (10, .86), (14, .98), (18, 1.04)], a))
        self.thick = 1.0 + .22 * max(0, 1 - a / 4.0) - .30 * self.frail            # limb thickness: chubby baby ... frail old man
        super().__init__(name, H * PX / 2.0, z)

    # ---- colours
    def _colors(self):
        a, f = self.age, self.frail
        sk = self.tone
        if a < 2:
            sk = _mix(sk, (1, .72, .68), .22)
        pal = .28 * max(0, min(1, (a - 60) / 30.0)) + .35 * f
        sk = _mix(sk, (.84, .78, .74), pal)
        self.sk = sk
        self.skd = _mul(sk, .84)
        self.skdd = _mul(sk, .68)
        self.skl = _mix(sk, (1, .96, .92), .35)
        self.lip = _mix(sk, (.72, .30, .30), .45 if a > 12 else .55)
        if self.sex == 'f' and a >= 14:
            self.lip = _mix(sk, (.80, .26, .32), .72)
        hc = self.sp['hc']
        self.hair = _mix(hc, (.86, .86, .88), self.gray)
        if self.age < 1:
            self.hair = _mix((.35, .24, .16), (.5, .38, .26), .3)

    # ---- geometry per mode (all in cm)
    def _geometry(self):
        sp, mode = self.sp, self.sp['mode']
        th = self.hipw * .52 * self.thick                                           # thigh width
        self.thw = th
        L = self.hip0
        self.thigh_len, self.shin_len = L * .52, L * .48
        hip = self.hip0
        if mode in ('floor', 'crawl'):
            hip = th * .55
        elif mode == 'sit':
            hip = self.shin_len * .8 + 14                                           # seat height of a wheelchair
        elif mode == 'bedsit':
            hip = 58
        if mode == 'crawl':
            self.tlen = self.torso * .62
        else:
            self.tlen = self.torso
        self.hipY = hip
        self.shY = hip + self.tlen
        self.top = self.shY + self.neck + self.hh

    def build(self, n):
        sp = self.sp
        self._colors()
        self._geometry()
        u, H = PX, self.H
        mode = sp['mode']
        Y = lambda h: (h - H / 2.0) * u
        X = lambda x: x * u
        self.frame(n)
        self.legR = self.legL = self.armR = self.armL = self.foreR = self.foreL = None
        self.chest = None
        self.lids = []
        self.mouthS = None
        if mode in ('bedlie', 'lie'):
            self._lie_bed(n)
        if mode == 'bedsit':
            self._bedsit_back(n)
        if mode == 'sit':
            self._wheelchair_back(n)
        # ---- the body (rotated when lying)
        n.push()
        if self.lying:
            n.rot(90)
            if sp['mode'] == 'lie':
                n.tr(0, 0)
        self._legs(n)
        self._torso(n)
        self._arms(n)
        self._head(n)
        n.pop()
        # ---- things in front of the body
        if mode in ('bedlie', 'lie'):
            self._lie_front(n)
        if mode == 'bedsit':
            self._bedsit_front(n)
        if mode == 'sit':
            self._wheelchair_front(n)
        if sp['prop'] == 'cane':
            self._cane(n)
        if sp['prop'] == 'walker':
            self._walker(n)
        ex = sp['extra'] or ''
        if 'iv' in ex:
            self._iv(n)
        n.pop()

    # ================================================================================================ legs
    def _shoe(self, n, sw_px):
        sp = self.sp
        s = sp['shoe']
        u = PX
        w = max(5.5, self.thw * .78) * u
        if s == 'none':
            n.col(self.sk)
            n.ell(0, -2 * u, w * .95, 7 * u)
            return
        if s == 'socks':
            n.col((.97, .97, .95))
            n.ell(0, -2.2 * u, w, 7.5 * u)
            return
        c = sp['sc']
        if s == 'sneaker':
            n.col(c)
            n.ell(0, -2.4 * u, w * 1.18, 8.5 * u)
            n.col((.35, .35, .38))
            n.rect(-w * .6, -6.4 * u, w * 1.2, 1.6 * u)
        elif s == 'boot':
            n.col(c)
            n.ell(0, -2.4 * u, w * 1.22, 9 * u)
            n.rect(-w * .46, 0, w * .92, 5 * u)
        elif s == 'slipper':
            n.col(c if sum(c) < 2.4 else (.45, .30, .22))
            n.ell(0, -2.2 * u, w * 1.15, 8 * u)
            n.col(self.sk)
            n.ell(0, 0, w * .7, 4 * u)
        else:                                                                       # dress shoe
            n.col(c)
            n.ell(0, -2.4 * u, w * 1.1, 8 * u)
            n.col(_mul(c, 1.8), .6)
            n.ell(-w * .15, -1.2 * u, w * .4, 2 * u)

    def _legs(self, n):
        sp, u, H, mode = self.sp, PX, self.H, self.sp['mode']
        if mode == 'bedsit' or sp['top'] == 'wrap':
            return
        th, L1, L2 = self.thw, self.thigh_len, self.shin_len
        bot = sp['bot']
        covered = {'jeans': 1.0, 'chinos': 1.0, 'suit': 1.0, 'work': 1.0, 'pj': 1.0, 'shorts': .62, 'blanket': 1.0, 'diaper': 0.0, 'none': 0.0, 'skirt': 0.0, 'dress': 0.0, 'leggings': 1.0}[bot]
        if sp['top'] == 'onesie' and mode in ('lie', 'floor', 'crawl'):
            covered = 0.0
        bc = sp['bc'] if bot not in ('suit',) else sp['tc']
        if bot == 'pj':
            bc = sp['bc']
        hy = self.hipY
        for side in (1, -1):
            n.push()
            n.tr(side * self.hipw * .27 * u, (hy - H / 2.0) * u)
            node = n.rot(0)
            if side == 1:
                self.legR = node
            else:
                self.legL = node
            fs = 1.0
            if mode in ('floor', 'crawl'):
                node.angle = -side * (38 if mode == 'floor' else 58)
                fs = .62
                n.scl(1, fs)
            elif mode == 'sit':
                fs = .30
            w0, w1, w2 = th, th * .70, th * .52
            if mode == 'sit':
                # thigh seen end-on, shin straight down to the footplate
                foot = 12 * u
                n.col(self.sk)
                _limb(n, 0, -th * .35 * u, 0, -(hy - 12) * u + 5 * u, w1 * u, w2 * u)
                if covered:
                    n.col(bc)
                    _limb(n, 0, -th * .35 * u, 0, -(hy - 12) * u + 7 * u, (w1 + .8) * u, (w2 + 1.2) * u)
                    n.ell(0, -th * .15 * u, (w0 + 1) * u, th * .9 * u)
                else:
                    n.col(self.sk)
                    n.ell(0, -th * .15 * u, w0 * u, th * .9 * u)
                n.push()
                n.tr(0, -(hy - 12) * u + 3 * u)
                self._shoe(n, w2)
                n.pop()
                n.pop()
                continue
            # skin first
            n.col(self.sk)
            _limb(n, 0, 0, 0, -L1 * u, w0 * u, w1 * u)
            _limb(n, 0, -L1 * u, 0, -(L1 + L2) * u + 4 * u, w1 * u, w2 * u)
            if covered:
                reach = (L1 + L2 - 4) * covered if covered < 1 else (L1 + L2 - 3)
                n.col(bc)
                if reach <= L1:
                    _limb(n, 0, 0, 0, -reach * u, (w0 + 1.2) * u, (w1 + .6 + (w0 - w1) * (1 - reach / L1)) * u)
                else:
                    _limb(n, 0, 0, 0, -L1 * u, (w0 + 1.2) * u, (w1 + 1.2) * u)
                    _limb(n, 0, -L1 * u, 0, -reach * u, (w1 + 1.2) * u, (w1 + 1.2 - (w1 - w2) * ((reach - L1) / L2)) * u)
                    if bot in ('jeans', 'chinos', 'work', 'suit'):                                  # a turn-up and a knee seam
                        n.col(_mul(bc, .82))
                        n.rect(-(w2 + 1.4) * u / 2, -(L1 + L2 - 6) * u, (w2 + 1.4) * u, 1.2 * u)
            if mode == 'stand' and self.stoop > .3:                                                 # knees a little bent
                pass
            n.push()
            n.tr(0, -(L1 + L2) * u + 1.5 * u)
            self._shoe(n, w2)
            n.pop()
            n.pop()

    # ================================================================================================ torso
    def _torso(self, n):
        sp, u, H, mode = self.sp, PX, self.H, self.sp['mode']
        hy, sy, sw, hw_ = self.hipY, self.shY, self.sw, self.hipw
        tl = self.tlen
        thin = 1 - .22 * self.frail
        belly = sp['belly']
        if belly is None:
            belly = .35 * max(0, 1 - self.age / 5.0) if self.age < 5 else 0
        fem = self.sex == 'f'
        ww = (sw * interp([(0, 1.0), (3, .92), (8, .80), (11, .74), (14, .68), (18, .66)] if fem else [(0, 1.0), (3, .92), (8, .80), (14, .72), (18, .70)], self.age)) * thin
        if self.age >= 18:
            ww = sw * (.66 if fem else .70) * thin
        ww *= 1 + belly * .45
        cw = sw * .96
        top = sp['top']
        tc, bc = sp['tc'], sp['bc']
        n.push()
        n.tr(0, (hy - H / 2.0) * u)                                                           # origin = hip centre
        self.chest = n.scl(1, 1)
        Y = lambda h: (h - hy) * u
        # ---- bare-skin base (neck, V of the chest)
        n.col(self.sk)
        if top == 'wrap':
            n.pop()
            self._wrap(n)
            return
        cols = {'tee': tc, 'polo': tc, 'shirt': tc, 'hoodie': tc, 'sweater': tc, 'cardigan': tc, 'suit': tc, 'onesie': tc, 'work': sp['bc'],
                'pyjama': tc, 'gown': tc}
        base = cols.get(top, tc)
        sh_c = _mul(base, .86)
        if top == 'hoodie':
            n.col(_mul(base, .8))
            n.ell(0, Y(sy + .5), self.hw * .95 * u, self.neck * 1.7 * u)                  # the hood behind the neck
        # pelvis / hips: trousers colour (or skin for diaper/onesie)
        if sp['bot'] in ('jeans', 'chinos', 'suit', 'work', 'pj', 'shorts', 'leggings'):
            n.col(sp['bc'] if sp['bot'] != 'suit' else sp['tc'])
            n.quad(-hw_ / 2 * u, 0, hw_ / 2 * u, 0, hw_ / 2 * u * .98, -3 * u, -hw_ / 2 * u * .98, -3 * u)
            n.ell(0, -1 * u, hw_ * u, 7 * u)
        if sp['bot'] == 'diaper':
            n.col((.97, .96, .93))
            n.ell(0, 1 * u, hw_ * 1.12 * u, 8.5 * u * max(.8, self.hh / 18.0))
        # torso polygon
        wy = hy + tl * .42
        cy_ = sy - tl * .26
        n.col(base)
        nk = self.hw * (.62 if self.age > 3 else .52) * .5
        n.quad(-nk * u, Y(sy + 1), nk * u, Y(sy + 1), sw / 2 * u * .97, Y(sy - 4.2), -sw / 2 * u * .97, Y(sy - 4.2))
        n.quad(-sw / 2 * u * .97, Y(sy - 4.2), sw / 2 * u * .97, Y(sy - 4.2), cw / 2 * u, Y(cy_), -cw / 2 * u, Y(cy_))
        n.quad(-cw / 2 * u, Y(cy_), cw / 2 * u, Y(cy_), ww / 2 * u, Y(wy), -ww / 2 * u, Y(wy))
        n.quad(-ww / 2 * u, Y(wy), ww / 2 * u, Y(wy), hw_ / 2 * u, Y(hy + 1), -hw_ / 2 * u, Y(hy + 1))
        for sd in (-1, 1):                                                                     # the round of the shoulders
            n.ell(sd * (sw / 2 - 2.2) * u, Y(sy - 5.5), 6.5 * u * (sw / 46.0 + .3), 7 * u * (sw / 46.0 + .3))
        if belly > .05:                                                                        # a paunch
            n.col(base)
            n.ell(0, Y(wy - tl * .10), ww * (1.0 + belly * .12) * u, tl * (.5 + belly * .12) * u)
            n.col(_mul(base, .88), .35)
            n.ell(0, Y(wy - tl * .22), ww * .8 * u, tl * .2 * u)
        if fem and self.age >= 11:                                                             # bust
            bs = sp['bust'] if sp['bust'] is not None else interp([(11, 0), (15, .7), (20, 1.0), (60, .95), (96, .6)], self.age)
            drop = tl * .04 * self.wr
            if bs > .05:
                for sd in (-1, 1):
                    n.col(_mul(base, .92), .32)
                    n.ell(sd * sw * .19 * u, Y(sy - tl * .30 - drop), sw * .34 * bs * u, tl * .22 * bs * u)
                    n.col(_mix(base, (1, 1, 1), .2), .12)
                    n.ell(sd * sw * .19 * u, Y(sy - tl * .28 - drop), sw * .2 * bs * u, tl * .12 * bs * u)
        # volume: shaded sides and a soft highlight
        n.col(_mul(base, .80), .35)
        for sd in (-1, 1):
            n.quad(sd * ww * .30 * u, Y(wy), sd * ww * .5 * u, Y(wy), sd * hw_ * .5 * u, Y(hy + 1), sd * hw_ * .30 * u, Y(hy + 1))
            n.quad(sd * cw * .34 * u, Y(cy_), sd * cw * .5 * u, Y(cy_), sd * ww * .5 * u, Y(wy), sd * ww * .30 * u, Y(wy))

        # neckline
        neckw = self.hw * (.62 if self.age > 3 else .52)
        if top in ('tee', 'onesie', 'sweater', 'work', 'gown', 'pyjama', 'dress'):
            n.col(self.sk)
            n.ell(0, Y(sy - 1.2), neckw * 1.15 * u, 4.6 * u * (neckw / 10.0 + .4))
            n.col(_mul(base, .8))
            n.line([-neckw * .58 * u, Y(sy - 1.0), 0, Y(sy - 4.2 * (neckw / 10.0 + .4)), neckw * .58 * u, Y(sy - 1.0)], 2)
        elif top in ('polo', 'shirt', 'suit', 'cardigan', 'hoodie'):
            n.col(self.sk)
            n.tri(-neckw * .55 * u, Y(sy), neckw * .55 * u, Y(sy), 0, Y(sy - 7.5))
            col = (.96, .96, .94) if top in ('shirt', 'suit') else _mul(base, 1.15)
            n.col(col)
            n.tri(-neckw * .6 * u, Y(sy + .5), -neckw * .05 * u, Y(sy - 7), -neckw * 1.0 * u, Y(sy - 4.5))
            n.tri(neckw * .6 * u, Y(sy + .5), neckw * .05 * u, Y(sy - 7), neckw * 1.0 * u, Y(sy - 4.5))
        # details
        if top in ('shirt', 'polo', 'cardigan'):
            n.col(_mul(base, .55) if top != 'shirt' else (.8, .8, .8))
            for k in range(5):
                n.ell(0, Y(sy - 11 - k * tl * .13), 1.3 * u, 1.3 * u)
        if top == 'suit':
            n.col((.97, .97, .95))
            n.tri(-neckw * .5 * u, Y(sy - .5), neckw * .5 * u, Y(sy - .5), 0, Y(sy - tl * .62))
            n.col(sp['ac'] or (.7, .1, .15))
            n.tri(-1.6 * u, Y(sy - 3), 1.6 * u, Y(sy - 3), 0, Y(sy - 6))
            n.quad(-1.4 * u, Y(sy - 6), 1.4 * u, Y(sy - 6), 2.4 * u, Y(sy - tl * .56), -2.4 * u, Y(sy - tl * .56))
            n.col(_mul(base, .7))                                                               # lapels
            n.quad(-neckw * .9 * u, Y(sy - 1), -neckw * .3 * u, Y(sy - 8), -neckw * .45 * u, Y(sy - tl * .62), -sw * .30 * u, Y(sy - tl * .34))
            n.quad(neckw * .9 * u, Y(sy - 1), neckw * .3 * u, Y(sy - 8), neckw * .45 * u, Y(sy - tl * .62), sw * .30 * u, Y(sy - tl * .34))
        if top == 'shirt' and sp['ac'] and self.sex != 'f':
            n.col(sp['ac'])
            n.tri(-1.6 * u, Y(sy - 3), 1.6 * u, Y(sy - 3), 0, Y(sy - 6))
            n.quad(-1.4 * u, Y(sy - 6), 1.4 * u, Y(sy - 6), 2.2 * u, Y(sy - tl * .58), -2.2 * u, Y(sy - tl * .58))
        if top == 'hoodie':
            n.col(_mul(base, .86))
            n.rect(-ww * .34 * u, Y(hy + 3), ww * .68 * u, 9 * u)                                # the kangaroo pocket
            n.col((.92, .92, .9))
            n.line([-2.5 * u, Y(sy - 5), -2.5 * u, Y(sy - 14)], 2)
            n.line([2.5 * u, Y(sy - 5), 2.5 * u, Y(sy - 14)], 2)
        if top == 'work':                                                                        # dungaree bib over a tee
            n.col(sp['tc'])
            n.rect(-ww * .55 * u, Y(hy + tl * .38 - 4), ww * 1.1 * u, tl * .34 * u)
            n.col(_mul(sp['tc'], .8))
            n.line([-ww * .5 * u, Y(hy + tl * .66), -sw * .32 * u, Y(sy - 1)], 4)
            n.line([ww * .5 * u, Y(hy + tl * .66), sw * .32 * u, Y(sy - 1)], 4)
        if top == 'pyjama':
            n.col(_mul(base, .86), .7)
            for k in range(1, 6):
                n.rect(-sw / 2 * u, Y(sy - k * tl * .15), sw * u, 1.0 * u)
        if top == 'gown':
            n.col((.95, .97, 1.0), .75)
            for k in range(8):
                n.ell((-.30 + .085 * k) * sw * u, Y(sy - 8 - (k % 3) * tl * .17), 2 * u, 2 * u)
            n.col(_mul(base, .84))
            n.line([neckw * .7 * u, Y(sy - 1), sw * .35 * u, Y(sy - tl * .5), sw * .25 * u, Y(hy)], 2)
        if top == 'onesie':
            n.col(_mul(base, .72))
            for k in range(3):
                n.ell((-1.5 + 1.5 * k) * u, Y(hy + 2.6), 1.2 * u, 1.2 * u)
        if top in ('sweater',):
            n.col(_mul(base, .84), .6)
            n.rect(-ww * .5 * u, Y(hy + 1.5), ww * u, 3 * u)
        if top == 'cardigan':
            n.col(_mul(base, .8))
            n.line([0, Y(sy - 7.5), 0, Y(hy)], 2)
            n.rect(-ww * .5 * u, Y(hy + 1.5), ww * u, 3 * u)
        if (sp['bot'] == 'skirt' or top == 'dress') and mode not in ('bedsit', 'bedlie'):        # skirt / dress
            hem = hy - (self.thigh_len * .95 if mode == 'stand' else 9)
            hem = max(hem, 1.0)
            sc_ = base if top == 'dress' else sp['bc']
            fl = 1.0 + (.5 if self.age > 3 else .3)
            n.col(sc_)
            n.quad(-ww / 2 * u, Y(wy - 1), ww / 2 * u, Y(wy - 1), hw_ / 2 * fl * 1.1 * u, Y(hem), -hw_ / 2 * fl * 1.1 * u, Y(hem))
            n.col(_mul(sc_, .80), .5)
            for k in (-2, -1, 0, 1, 2):
                n.line([k * hw_ * .12 * u, Y(wy - 3), k * hw_ * .22 * fl * u, Y(hem + 1)], 1)
            n.col(_mul(sc_, .78))
            n.rect(-hw_ / 2 * fl * 1.1 * u, Y(hem), hw_ * fl * 1.1 * u, 1.6 * u)
        # trouser belt for adults in chinos / suit
        if sp['bot'] in ('chinos', 'suit', 'jeans') and top in ('shirt', 'polo'):
            n.col((.18, .12, .09))
            n.rect(-hw_ * .45 * u, Y(hy + 1.4), hw_ * .9 * u, 2.4 * u)
            n.col((.8, .7, .3))
            n.rect(-1.5 * u, Y(hy + 1.4), 3 * u, 2.4 * u)
        n.pop()

    def _wrap(self, n):
        """A swaddled newborn: the whole body is a wrapped bundle below the head."""
        u, H = PX, self.H
        sp = self.sp
        hw = self.sw * .52
        top, bot = self.shY, 3.0
        c = sp['tc']
        n.col(_mul(c, .86))
        n.ell(0, ((top + bot) / 2 - H / 2) * u, hw * 2.05 * u, (top - bot + 2) * u)
        n.col(c)
        n.ell(0, ((top + bot) / 2 - H / 2) * u, hw * 1.95 * u, (top - bot) * u)
        n.col(_mul(c, .90), .8)
        n.quad(-hw * .95 * u, (top - 2 - H / 2) * u, hw * .95 * u, (top - 12 - H / 2) * u, hw * .95 * u, (top - 15 - H / 2) * u, -hw * .95 * u,
               (top - 5 - H / 2) * u)
        n.col(sp['ac'] or c, .9)
        n.quad(-hw * .96 * u, (top - 6 - H / 2) * u, hw * .96 * u, (top - 16 - H / 2) * u, hw * .96 * u, (top - 20 - H / 2) * u, -hw * .96 * u,
               (top - 10 - H / 2) * u)
        self.chest = None

    # ================================================================================================ arms
    def _arms(self, n):
        sp, u, H, mode = self.sp, PX, self.H, self.sp['mode']
        if sp['top'] == 'wrap':
            return
        sw, sy = self.sw, self.shY
        k = self.thick
        aw = max(3.0, sw * .19 * k)
        ua = self.H * .185 * (1 if self.age > 3 else 1.0)
        fa = self.H * .150
        hand = max(3.2, self.H * .052)
        slv = sp['sl']
        top = sp['top']
        sleeve_c = sp['tc'] if top != 'work' else sp['tc']
        if top == 'work':
            sleeve_c = sp['tc']
        for side in (1, -1):
            sx = side * (sw / 2 - 1.5)
            n.push()
            n.tr(sx * u, (sy - 4.0 - H / 2.0) * u)
            up = n.rot(0)
            # bare arm
            n.col(self.sk)
            _limb(n, 0, 0, 0, -ua * u, aw * u, aw * .84 * u)
            sl_len = ua + fa
            cover = slv * (ua + fa) if top not in ('onesie',) else slv * (ua + fa)
            if top in ('tee', 'polo', 'work', 'gown'):
                cover = (ua + fa) * slv * .75
            n.col(sleeve_c if top != 'work' else (.95, .93, .9))
            _limb(n, 0, 0, 0, -min(cover, ua) * u, (aw + 1.0) * u, (aw * .84 + 1.0 - (aw * .16) * min(cover, ua) / ua) * u)
            n.push()
            n.tr(0, -ua * u)
            fo = n.rot(0)
            n.col(self.sk)
            _limb(n, 0, 0, 0, -fa * u, aw * .84 * u, aw * .62 * u)
            if cover > ua:
                n.col(sleeve_c)
                _limb(n, 0, 0, 0, -(cover - ua) * u, (aw * .84 + 1.6) * u, (aw * .68 + 1.4) * u)
                n.col(_mul(sleeve_c, .7))
                n.rect(-(aw * .68 + 1.6) * u / 2, -(cover - ua) * u - .4 * u, (aw * .68 + 1.6) * u, 1.6 * u)       # the cuff
            n.col(self.sk)
            n.ell(0, -(fa + hand * .35) * u, hand * .9 * u, hand * 1.15 * u)
            n.col(self.skd, .6)
            n.ell(side * -hand * .38 * u, -(fa + hand * .1) * u, hand * .28 * u, hand * .7 * u)                  # the thumb
            n.pop()
            n.pop()
            if side == 1:
                self.armR, self.foreR = up, fo
            else:
                self.armL, self.foreL = up, fo
        self._arm_pose()

    def _arm_pose(self):
        sp, mode = self.sp, self.sp['mode']
        sw, sy = self.sw, self.shY
        ua, fa = self.H * .185, self.H * .150
        st = self.stoop
        base = {1: (7 + 5 * st, -(10 + 25 * st)), -1: (-(7 + 5 * st), 10 + 25 * st)}
        if sp['arms']:
            base = {1: sp['arms'][0], -1: sp['arms'][1]}
        elif mode == 'floor':
            base = {1: (30, -50), -1: (-30, 50)}
        elif mode == 'crawl':
            for side in (1, -1):
                a1, a2 = _ik(ua, fa, side * sw * .35, -(sy - 1), side)
                base[side] = (a1, a2)
        elif mode in ('sit', 'bedsit'):
            tgt_h = (self.hipY + 14) if mode == 'sit' else (self.hipY + 4)
            for side in (1, -1):
                a1, a2 = _ik(ua, fa, side * (self.hipw * .42 + (6 if mode == 'sit' else 2)), tgt_h - (sy - 4), side)
                base[side] = (a1, a2)
        elif mode == 'lie':
            base = {1: (35, -45), -1: (-35, 45)}
        elif mode == 'bedlie':
            for side in (1, -1):
                a1, a2 = _ik(ua, fa, side * (sw * .52), -(ua + fa) * .84, side)
                base[side] = (a1 * .6 + side * 14, a2 * .6)
        if sp['prop'] == 'walker':
            for side in (1, -1):
                a1, a2 = _ik(ua, fa, side * 26, (self.hip0 + 8) - (self.sh0 - 4), side)
                base[side] = (a1, a2)
        if sp['prop'] == 'cane':
            a1, a2 = _ik(ua, fa, sw / 2 + 5, (self.hip0 - 2) - (self.sh0 - 4), 1)
            base[1] = (a1, a2)
        self.base = base
        for side, up, fo in ((1, self.armR, self.foreR), (-1, self.armL, self.foreL)):
            if up is not None:
                up.angle, fo.angle = base[side]

    # ================================================================================================ head
    def _head(self, n):
        sp, u, H = self.sp, PX, self.H
        hh, hw, a = self.hh, self.hw, self.age
        sk, skd, skdd = self.sk, self.skd, self.skdd
        neck = self.neck
        wr, fr = self.wr, self.frail
        n.push()
        n.tr(0, (self.shY - H / 2.0) * u)                                                     # origin = the base of the neck
        self.headT = n.tr(0, 0)
        self.headR = n.rot(0)
        E = lambda x, y, w, h: n.ell(x * u, y * u, w * u, h * u)
        self._hair_back(n, 0, E)
        # neck
        nw = hw * (.56 if a > 3 else .50) * (1 + .10 * self.stoop) * (1 - .12 * fr) * (.9 if self.sex == 'f' else 1)
        n.col(_mul(sk, .93))
        n.rect(-nw / 2 * u, -2.5 * u, nw * u, (neck + 3.5) * u)
        n.col(skdd, .30)
        n.rect(-nw / 2 * u, (neck - 1.6) * u, nw * u, 2.4 * u)                                  # the shadow under the chin
        if wr > .5:
            n.col(skdd, .4 * wr)                                                               # neck cords and folds
            n.line([-nw * .18 * u, 0, -nw * .1 * u, neck * u], 2)
            n.line([nw * .18 * u, 0, nw * .1 * u, neck * u], 2)
        hb = neck - .4
        fe = interp(T_FE, a)
        ey = hb + hh * fe
        jaw = interp([(0, .96), (3, .90), (12, .86), (18, .80), (96, .78)], a) * (.95 if self.sex == 'f' else 1)
        # ears
        for s in (-1, 1):
            n.col(skd)
            E(s * hw * .49, ey - hh * .02, hw * (.15 + .02 * wr), hh * (.20 + .03 * wr))
            n.col(skdd, .5)
            E(s * hw * .49, ey - hh * .02, hw * .07, hh * .11)
            if sp['ear']:
                n.col(sp['ear'])
                E(s * hw * .49, ey - hh * .17, hw * .06, hh * .07)
        # head shape
        n.col(sk)
        E(0, hb + hh * .58, hw, hh * .86)
        E(0, hb + hh * .36, hw * jaw, hh * .72)
        E(0, hb + hh * .12, hw * (.46 if a > 10 else .5), hh * .24)
        # shading under the jaw
        n.col(skdd, .18)
        E(0, hb + hh * .02, hw * .6, hh * .1)
        # baby cheeks / frail hollows
        if a < 4:
            n.col((1, .55, .52), .30)
            for s in (-1, 1):
                E(s * hw * .28, hb + hh * .30, hw * .26, hh * .2)
        if fr > .1:
            n.col(skdd, .32 * fr)
            for s in (-1, 1):
                E(s * hw * .26, hb + hh * .26, hw * .2, hh * .24)
        # ---- hair
        self._hair(n, hb, E)
        # ---- brows, eyes
        self._eyes(n, hb, ey, E)
        # ---- nose
        nz = 1 + .25 * wr
        ny = hb + hh * (fe - .21)
        n.col(skdd, .45)
        n.line([-hw * .02 * u, (ey - hh * .06) * u, -hw * .03 * u, (ny + hh * .04) * u], 2)
        n.col(skd)
        E(0, ny, hw * .17 * nz * (.7 if a < 3 else 1), hh * .095 * (.8 if a < 3 else 1))
        n.col(skdd, .8)
        for s in (-1, 1):
            E(s * hw * .045 * nz, ny - hh * .02, hw * .04, hh * .03)
        # ---- wrinkles & age
        self._wrinkles(n, hb, ey, E)
        # ---- facial hair, mouth
        self._beard(n, hb, ey, E)
        self._mouth(n, hb, ey, E)
        # ---- glasses
        if sp['glasses']:
            self._glasses(n, hb, ey, E)
        if sp['hat'] == 'beanie':
            c = sp['ac'] or (.6, .75, .9)
            n.col(c)
            E(0, hb + hh * .86, hw * 1.04, hh * .56)
            n.col(_mul(c, .86))
            E(0, hb + hh * .70, hw * 1.04, hh * .12)
        n.pop()

    # ---- hair
    def _hair(self, n, hb, E):
        sp, hh, hw, a = self.sp, self.hh, self.hw, self.age
        st = sp['hair']
        fst = st
        st = FEM_HAIR.get(st, st)
        hc = self.hair
        hl = sp['hl']
        u = PX
        n.col(hc)
        if st == 'wisp':
            n.col(hc, .85)
            for k in range(4):
                n.line([(-hw * .12 + k * hw * .08) * u, (hb + hh * .98) * u, (-hw * .14 + k * hw * .09) * u, (hb + hh * 1.07) * u,
                        (-hw * .06 + k * hw * .09) * u, (hb + hh * 1.1) * u], 2)
        elif st == 'tuft':
            E(0, hb + hh * .98, hw * .2, hh * .12)
            n.line([-hw * .02 * u, (hb + hh * 1.02) * u, hw * .06 * u, (hb + hh * 1.16) * u, hw * .12 * u, (hb + hh * 1.12) * u], 3)
            E(0, hb + hh * .88, hw * .9, hh * .26)
            n.col(self.sk)
            E(0, hb + hh * .66, hw * .8, hh * .5)
        elif st == 'fuzz':
            n.col(hc, .8)
            E(0, hb + hh * .84, hw * 1.0, hh * .46)
            n.col(self.sk)
            E(0, hb + hh * .62, hw * .80, hh * .55)
        elif st in ('fringe', 'mop', 'boy', 'school', 'teen', 'short', 'neat', 'receding', 'thin'):
            vol = {'fringe': .08, 'mop': .14, 'boy': .08, 'school': .10, 'teen': .22, 'short': .12, 'neat': .06, 'receding': .04, 'thin': .0}[st]
            E(0, hb + hh * .80, hw * (1.04 + vol * .5), hh * (.50 + vol))
            if st in ('mop', 'fringe'):
                E(0, hb + hh * .62, hw * (1.06 + vol * .3), hh * .32)
            for s in (-1, 1):                                                                  # sideburns / hair over the ears
                length = {'teen': .42, 'mop': .36, 'school': .30, 'fringe': .28, 'boy': .26, 'short': .28, 'neat': .24, 'receding': .22, 'thin': .2}[st]
                E(s * hw * .455, hb + hh * (.62 - length / 2 + .1), hw * .13, hh * length)
            n.col(self.sk)
            E(0, hb + hh * hl / 2.0 + hh * .02, hw * .80, hh * hl)                             # the hairline: skin over the forehead
            if st in ('receding', 'thin'):                                                     # M-shaped temples
                for s in (-1, 1):
                    E(s * hw * .32, hb + hh * (hl + .02), hw * .20, hh * .22)
            n.col(hc)
            if st in ('mop', 'fringe', 'teen', 'boy', 'school'):                               # a fringe over the forehead
                fh = {'mop': .17, 'fringe': .10, 'teen': .20, 'boy': .09, 'school': .12}[st]
                if st in ('teen', 'school', 'boy'):                                            # swept to one side
                    n.quad(-hw * .46 * u, (hb + hh * (hl + .08)) * u, hw * .5 * u, (hb + hh * (hl + .08)) * u, hw * .36 * u,
                           (hb + hh * (hl - fh * .3)) * u, -hw * .28 * u, (hb + hh * (hl - fh)) * u)
                else:
                    E(0, hb + hh * (hl - fh * .2), hw * .84, hh * fh * 1.1)
            if st in ('short', 'neat', 'receding'):
                n.col(_mul(hc, .75), .5)
                n.line([hw * .12 * u, (hb + hh * 1.0) * u, hw * .30 * u, (hb + hh * (hl + .02)) * u], 2)       # a side parting
        elif st in ('crown', 'sparse'):
            # horseshoe: hair only round the sides and back
            for s in (-1, 1):
                E(s * hw * .45, hb + hh * .63, hw * .10, hh * .26)
                E(s * hw * .41, hb + hh * .76, hw * .10, hh * .18)
            if st == 'crown':
                n.col(hc, .85)
                E(0, hb + hh * .96, hw * .62, hh * .08)
            else:
                n.col(hc, .6)
                for k in range(3):
                    n.line([(-hw * .12 + k * hw * .12) * u, (hb + hh * .95) * u, (-hw * .10 + k * hw * .12) * u, (hb + hh * 1.0) * u], 1)
                for s in (-1, 1):
                    E(s * hw * .45, hb + hh * .62, hw * .08, hh * .20)

        self._hair_post(n, hb, E, fst)

    def _hair_back(self, n, _unused, E):
        st = self.sp['hair']
        if st not in FEM_HAIR:
            return
        hh, hw = self.hh, self.hw
        hb = self.neck - .4
        n.col(self.hair)
        if st == 'long':
            E(0, hb + hh * .28, hw * 1.22, hh * 1.18)
        elif st == 'bob':
            E(0, hb + hh * .40, hw * 1.18, hh * .98)
        elif st == 'pigtails':
            for s in (-1, 1):
                E(s * hw * .66, hb + hh * .52, hw * .26, hh * .55)
        elif st in ('bun', 'oldbun'):
            E(0, hb + hh * 1.14, hw * (.46 if st == 'bun' else .36), hh * (.32 if st == 'bun' else .26))
        elif st == 'ponytail':
            E(0, hb + hh * 1.08, hw * .3, hh * .2)
        elif st in ('curly', 'perm'):
            E(0, hb + hh * .62, hw * 1.16, hh * .8)

    def _hair_post(self, n, hb, E, st):
        sp, hh, hw, u, sw = self.sp, self.hh, self.hw, PX, self.sw
        n.col(self.hair)
        if st in ('long', 'bob'):
            for s in (-1, 1):
                if st == 'long':
                    n.quad(s * hw * .44 * u, (hb + hh * .78) * u, s * hw * .58 * u, (hb + hh * .45) * u, s * sw * .47 * u, -14 * u, s * sw * .30 * u, -14 * u)
                else:
                    E(s * hw * .50, hb + hh * .24, hw * .2, hh * .62)
        if st in ('curly', 'perm'):
            for k in range(11):
                ang = math.radians(15 + k * 15)
                E(math.cos(ang) * hw * .50, hb + hh * .66 + math.sin(ang) * hh * .40, hw * .24, hh * .22)
        if st == 'pigtails':
            n.col(sp['ac'] or (.9, .3, .5))
            for s in (-1, 1):
                E(s * hw * .52, hb + hh * .70, hw * .1, hh * .1)
        if st == 'ponytail':
            n.col(sp['ac'] or (.9, .3, .5))
            E(0, hb + hh * 1.02, hw * .14, hh * .07)
        if sp['bow']:
            c = sp['bow']
            x, y = hw * .22, hb + hh * 1.0
            n.col(c)
            n.tri(x * u, y * u, (x + hw * .2) * u, (y + hh * .12) * u, (x + hw * .2) * u, (y - hh * .1) * u)
            n.tri(x * u, y * u, (x - hw * .2) * u, (y + hh * .12) * u, (x - hw * .2) * u, (y - hh * .1) * u)
            n.col(_mul(c, .8))
            E(x, y, hw * .07, hh * .07)

    # ---- eyes and brows
    def _eyes(self, n, hb, ey, E):
        sp, hh, hw, a = self.sp, self.hh, self.hw, self.age
        u = PX
        ex = hw * (.26 if a < 3 else .22)
        ew = hw * interp([(0, .27), (3, .23), (18, .165), (96, .15)], a)
        eh = ew * interp([(0, .92), (3, .80), (18, .52), (96, .44)], a)
        iris_c = (.30, .33, .42) if a < 1 else (.33, .21, .12)
        if a > 70:
            iris_c = _mix(iris_c, (.62, .62, .66), .35)
        scl_c = _mix((1, 1, 1), (.92, .86, .78), min(1, self.wr * .8))
        closed = sp['eyes'] == 'closed'
        half = sp['eyes'] == 'half'
        self.lids = []
        for s in (-1, 1):
            x = s * ex
            n.col(self.skd, .55)
            E(x, ey, ew * 1.16, eh * 1.4)                                                      # the socket
            if self.wr > .3 or self.frail > .3:
                n.col(self.skdd, .35 * max(self.wr, self.frail))
                E(x, ey - eh * .95, ew * 1.1, eh * .5)                                         # bags
            n.col(scl_c)
            E(x, ey, ew, eh)
            n.col(iris_c)
            E(x + s * -ew * .02, ey, min(eh * .98, ew * .54), min(eh * .98, ew * .54))
            n.col(DARK)
            E(x - s * ew * .02, ey, ew * .26, ew * .26)
            n.col(WHITE, .9)
            E(x + ew * .08, ey + eh * .12, ew * .1, ew * .1)
            # the upper lid: a skin-coloured shape that slides down from the top
            n.push()
            n.tr(x * u, (ey + eh * .55) * u)
            sc = n.scl(1, 1.0 if closed else 0.0)
            self.lids.append(sc)
            n.col(self.sk)
            n.ell(0, -eh * .55 * u, ew * 1.14 * u, eh * 1.22 * u)
            n.col(DARK, .55)
            n.line([-ew * .5 * u, -eh * .55 * u, 0, -eh * 1.05 * u, ew * .5 * u, -eh * .55 * u], 2)
            n.pop()
            if closed:
                n.col(DARK, .65)
                n.line([(x - ew * .5) * u, (ey - eh * .1) * u, x * u, (ey - eh * .3) * u, (x + ew * .5) * u, (ey - eh * .1) * u], 2)
            # upper lid line, crease
            n.col(self.skdd, .8)
            n.line([(x - ew * .56) * u, (ey + eh * .38) * u, x * u, (ey + eh * .62) * u, (x + ew * .56) * u, (ey + eh * .38) * u], 2)
            if self.sex == 'f' and a >= 2:                                                      # lashes
                n.col(DARK, .9)
                n.line([(x - ew * .55) * u, (ey + eh * .30) * u, x * u, (ey + eh * .64) * u, (x + ew * .55) * u, (ey + eh * .30) * u], 3)
                n.line([(x + s * ew * .5) * u, (ey + eh * .4) * u, (x + s * ew * .74) * u, (ey + eh * .72) * u], 2)
            if self.wr > .45:                                                                   # hooded lids
                n.col(self.skd)
                E(x, ey + eh * .52, ew * 1.1, eh * .5 * self.wr)
            # brows: thicker and bushier with age
            bt = hh * interp([(0, .016), (3, .026), (18, .038), (60, .05), (96, .06)], a) * (.7 if self.sex == 'f' else 1)
            by = ey + eh * 1.05 + hh * .045
            bc = _mix(self.hair, self.sk, .35 if a < 2 else 0)
            n.col(bc, .5 if a < .5 else 1)
            n.quad((x - s * ew * .55 - ew * .5 * 0) * u + 0, (by - bt * .3) * u, (x + s * ew * .6) * u, (by + bt * .9) * u,
                   (x + s * ew * .6) * u, (by + bt * .9 + bt) * u, (x - s * ew * .55) * u, (by - bt * .3 + bt * .8) * u)
            if a > 50:
                n.col(bc, .8)
                for k in range(3):
                    n.line([(x - s * ew * (.3 - .25 * k)) * u, (by + bt * .3) * u, (x - s * ew * (.3 - .25 * k) + s * ew * .12) * u,
                            (by + bt * 1.8) * u], 2)

    def _wrinkles(self, n, hb, ey, E):
        wr, hh, hw, u = self.wr, self.hh, self.hw, PX
        if wr < .08:
            return
        n.col(self.skdd, .5 * min(1, wr * 1.3))
        for k in range(1 + int(wr * 3)):
            y = ey + hh * (.2 + .06 * k)
            n.line([-hw * .26 * u, y * u, 0, (y + hh * .015) * u, hw * .26 * u, y * u], 1)
        for s in (-1, 1):
            for k in range(int(1 + wr * 2.5)):
                n.line([(s * hw * .36) * u, (ey - hh * .01 * k) * u, (s * hw * (.45 + .02 * k)) * u, (ey + hh * (.02 - .035 * k)) * u], 1)    # crow's feet
            n.line([s * hw * .12 * u, (ey - hh * .22) * u, s * hw * .26 * u, (hb + hh * .22) * u], 2)                                          # nasolabial fold
            if wr > .55:
                n.line([s * hw * .30 * u, (hb + hh * .2) * u, s * hw * .33 * u, (hb + hh * .08) * u], 1)
        if self.age > 62:                                                                                                                       # age spots
            n.col((.55, .38, .26), .35 * min(1, wr))
            for (x, y) in ((-.3, .88), (.34, .84), (.1, .95), (-.38, .4), (.4, .36)):
                E(x * hw, hb + hh * y, hw * .05, hh * .04)

    def _beard(self, n, hb, ey, E):
        sp, hh, hw, a = self.sp, self.hh, self.hw, self.age
        b = sp['beard']
        if not b:
            return
        bc = self.hair
        my = hb + hh * .22
        u = PX
        if b == 'fuzz':
            n.col(bc, .28)
            E(0, my + hh * .08, hw * .34, hh * .08)
            return
        if b == 'stubble':
            n.col(bc, .30)
            E(0, hb + hh * .22, hw * .86, hh * .44)
            return
        if b == 'mustache':
            n.col(bc)
            for s in (-1, 1):
                E(s * hw * .09, my + hh * .075, hw * .17, hh * .07)
            return
        if b == 'goatee':
            n.col(bc)
            E(0, hb + hh * .11, hw * .26, hh * .23)
            for s in (-1, 1):
                E(s * hw * .09, my + hh * .075, hw * .17, hh * .07)
            return
        n.col(bc, .96 if b == 'full' else .82)
        w, h = (hw * .84, hh * .44) if b == 'full' else (hw * .76, hh * .34)
        E(0, hb + hh * .20, w, h)
        for s in (-1, 1):
            E(s * hw * .40, hb + hh * .34, hw * .12, hh * .22)
        for s in (-1, 1):
            E(s * hw * .09, my + hh * .075, hw * .17, hh * .07)
        n.col(_mix(self.sk, self.lip, .35))
        E(0, my, hw * .30, hh * .08)

    def _mouth(self, n, hb, ey, E):
        sp, hh, hw, a = self.sp, self.hh, self.hw, self.age
        u = PX
        my = hb + hh * (.20 if a < 3 else .22)
        mw = hw * (.22 if a < 3 else .27)
        sm = sp['smile']
        c = hh * .02 * sm
        n.col(self.lip, .95)
        E(0, my - hh * .012, mw * .85, hh * (.07 if self.sex == 'f' else .055))                                                # lower lip
        n.col(_mul(self.lip, .86))
        E(0, my + hh * .012, mw * .9, hh * .028)                                                 # upper lip
        n.col(DARK, .75)
        n.line([-mw / 2 * u, (my + c * .7) * u, 0, (my - c * .2) * u, mw / 2 * u, (my + c * .7) * u], 2)
        # an open mouth for talking: scaled from the centre line
        n.push()
        n.tr(0, my * u)
        self.mouthS = n.scl(1, 0.0)
        n.col((.28, .08, .10))
        n.ell(0, 0, mw * .8 * u, hh * .11 * u)
        n.col((.9, .5, .5))
        n.ell(0, -hh * .03 * u, mw * .5 * u, hh * .04 * u)
        n.pop()
        if sp['smile'] > .6 and a < 10:                                                           # a baby's cheeks lift
            n.col(self.skdd, .35)
            for s in (-1, 1):
                n.line([s * (mw / 2 + hw * .02) * u, (my + hh * .03) * u, s * (mw / 2 + hw * .05) * u, (my + hh * .06) * u], 2)

    def _glasses(self, n, hb, ey, E):
        sp, hh, hw, a = self.sp, self.hh, self.hw, self.age
        u = PX
        kind = sp['glasses']
        ex = hw * .22
        rw = hw * (.34 if kind == 'thick' else .30)
        rh = rw * (.95 if kind == 'round' else (.62 if kind == 'reading' else .8))
        fr = (.30, .24, .20) if kind == 'thick' else ((.20, .17, .15) if kind == 'round' else (.55, .55, .58))
        lw = 2
        n.col((.85, .92, .98), .18)
        for s in (-1, 1):
            E(s * ex, ey - (hh * .02 if kind == 'reading' else 0), rw, rh)
        n.col(fr)
        for s in (-1, 1):
            pts = []
            cy = ey - (hh * .02 if kind == 'reading' else 0)
            for i in range(25):
                t = i * 2 * math.pi / 24
                pts += [(s * ex + rw / 2 * math.cos(t)) * u, (cy + rh / 2 * math.sin(t)) * u]
            n.line(pts, lw)
        n.line([-(ex - rw / 2) * u, ey * u, (ex - rw / 2) * u, ey * u], lw)
        for s in (-1, 1):
            n.line([s * (ex + rw / 2) * u, ey * u, s * hw * .50 * u, (ey + hh * .02) * u], lw - 1)

    # ================================================================================================ props and surroundings
    def _cane(self, n):
        u, H = PX, self.H
        x = self.sw / 2 + 5.5
        n.col((.42, .28, .16))
        top = self.hip0 - 2
        n.line([x * u, (0 - H / 2) * u, x * u, (top - H / 2) * u], 4)
        n.line([x * u, (top - H / 2) * u, (x + 2) * u, (top + 5 - H / 2) * u, (x + 7) * u, (top + 5 - H / 2) * u, (x + 9) * u, (top - H / 2) * u], 4)
        n.col((.15, .15, .15))
        n.ell(x * u, (0.6 - H / 2) * u, 4 * u, 2 * u)

    def _walker(self, n):
        u, H = PX, self.H
        x = 26
        top = self.hip0 + 6
        n.col((.62, .65, .70))
        for s in (-1, 1):
            n.line([s * x * u, (0 - H / 2) * u, s * x * u, (top - H / 2) * u], 4)
            n.line([s * (x - 2) * u, (top * .5 - H / 2) * u, s * (x - 2) * u, (top * .5 - H / 2) * u], 2)
        n.line([-x * u, (top - H / 2) * u, x * u, (top - H / 2) * u], 4)
        n.line([-x * u, (top * .45 - H / 2) * u, x * u, (top * .45 - H / 2) * u], 3)
        n.col((.12, .12, .12))
        for s in (-1, 1):
            n.ell(s * x * u, (top - H / 2) * u, 6 * u, 5 * u)                                      # hand grips
            n.ell(s * x * u, (1.5 - H / 2) * u, 5 * u, 3.4 * u)                                     # rubber feet

    def _wheelchair_back(self, n):
        u, H = PX, self.H
        hy, sy = self.hipY, self.shY
        wx = self.hipw / 2 + 11
        n.col((.18, .18, .20))
        for s in (-1, 1):                                                                           # big wheels, seen from the front
            n.ell(s * wx * u, (31 - H / 2) * u, 5.5 * u, 62 * u)
            n.col((.7, .7, .74))
            n.ell(s * (wx + 1.5) * u, (31 - H / 2) * u, 2.2 * u, 54 * u)
            n.col((.18, .18, .20))
        n.rect(-(self.hipw / 2 + 5) * u, (hy - 3 - H / 2) * u, (self.hipw + 10) * u, (sy - hy + 12) * u)      # the backrest
        n.col((.28, .28, .32))
        n.rect(-(self.hipw / 2 + 4) * u, (hy - H / 2) * u, (self.hipw + 8) * u, (sy - hy + 8) * u)

    def _wheelchair_front(self, n):
        u, H = PX, self.H
        hy = self.hipY
        n.col((.22, .22, .26))
        n.rect(-(self.hipw / 2 + 5) * u, (hy - self.thw * .6 - 3 - H / 2) * u, (self.hipw + 10) * u, 4 * u)    # seat cushion
        n.col((.14, .14, .16))
        for s in (-1, 1):
            n.rect(s * (self.hipw / 2 + 5) * u - 2 * u, (hy + 10 - H / 2) * u, 4 * u, 14 * u)                  # armrests
            n.rect((s * (self.hipw / 2 + 5) - 6) * u, (hy + 22 - H / 2) * u, 12 * u, 3.4 * u)
            n.rect((s * 11 - 5) * u, (5 - H / 2) * u, 10 * u, 2.4 * u)                                          # footplates
            n.ell(s * (self.hipw / 2 + 4) * u, (4 - H / 2) * u, 5 * u, 5 * u)                                   # castors
        if self.sp['extra'] and 'lapblanket' in self.sp['extra']:
            c = (.55, .35, .30)
            n.col(c)
            n.quad(-(self.hipw / 2 + 6) * u, (hy + 4 - H / 2) * u, (self.hipw / 2 + 6) * u, (hy + 4 - H / 2) * u,
                   (self.hipw / 2 + 5) * u, (hy - 38 - H / 2) * u, -(self.hipw / 2 + 5) * u, (hy - 38 - H / 2) * u)
            n.col(_mul(c, .8))
            for k in range(1, 5):
                n.rect(-(self.hipw / 2 + 5) * u, (hy - 8 * k - H / 2) * u, (self.hipw + 10) * u, 1.2 * u)
            n.col((.85, .65, .5))
            n.rect(-(self.hipw / 2 + 5) * u, (hy - 38 - H / 2) * u, (self.hipw + 10) * u, 3 * u)

    def _bedsit_back(self, n):
        u, H = PX, self.H
        sy = self.shY
        w = self.sw / 2 + 22
        n.col((.46, .32, .20))
        n.rect(-w * u, (30 - H / 2) * u, 2 * w * u, (sy + self.hh + 18 - 30) * u)                    # headboard
        n.col((.55, .40, .26))
        n.rect(-(w - 4) * u, (self.hipY - H / 2) * u, (2 * w - 8) * u, (sy + self.hh + 12 - self.hipY) * u)
        n.col((.97, .97, .95))
        for s in (-1, 1):                                                                           # pillows
            n.ell(s * self.sw * .30 * u, (sy - 6 - H / 2) * u, self.sw * .62 * u, 34 * u)
        n.col((.88, .9, .93))
        n.ell(0, (sy - 14 - H / 2) * u, self.sw * 1.05 * u, 30 * u)

    def _bedsit_front(self, n):
        u, H = PX, self.H
        hy = self.hipY
        w = self.sw / 2 + 22
        c = (.30, .50, .66)
        n.col(c)
        n.quad(-w * u, (hy + 2 - H / 2) * u, w * u, (hy + 2 - H / 2) * u, w * u, (28 - H / 2) * u, -w * u, (28 - H / 2) * u)
        n.col(_mul(c, 1.25))
        n.rect(-w * u, (hy - 12 - H / 2) * u, 2 * w * u, 12 * u)                                    # the folded top of the sheet
        n.col(_mul(c, .8), .6)
        for k in range(4):
            n.line([(-w + 6 + 24 * k) * u, (hy - 14 - H / 2) * u, (-w + 14 + 24 * k) * u, (32 - H / 2) * u], 2)
        n.col((.46, .32, .20))
        n.rect(-w * u, (14 - H / 2) * u, 2 * w * u, 16 * u)
        n.rect(-w * u, (0 - H / 2) * u, 5 * u, 16 * u)
        n.rect((w - 5) * u, (0 - H / 2) * u, 5 * u, 16 * u)
        n.col((.8, .8, .84))                                                                        # side rails
        n.line([-w * u, (hy + 6 - H / 2) * u, -w * u, (hy + 40 - H / 2) * u], 4)
        n.line([w * u, (hy + 6 - H / 2) * u, w * u, (hy + 40 - H / 2) * u], 4)

    def _lie_bed(self, n):
        """Top-down view: the bed or play mat under a lying figure (head to the left)."""
        sp, u, H = self.sp, PX, self.H
        hl = H / 2.0 + 14
        bw = self.sw / 2 + 20 if sp['mode'] == 'bedlie' else self.sw / 2 + 10
        if sp['mode'] == 'lie':                                                                      # a play mat / cot mattress
            n.col((.66, .78, .70) if self.age < .1 else (.95, .80, .50))
            n.ell(0, 0, (2 * hl + 10) * u, (2 * bw + 10) * u)
            n.col((.98, .96, .90))
            n.rect(-hl * u, -bw * u, 2 * hl * u, 2 * bw * u)
            n.col((.9, .86, .78), .8)
            for k in range(7):
                n.rect((-hl + 2 + k * (2 * hl / 7.0)) * u, -bw * u, 1.4 * u, 2 * bw * u)
            return
        n.col((.46, .32, .20))
        n.rect((-hl - 8) * u, (-bw - 6) * u, (2 * hl + 16) * u, (2 * bw + 12) * u)                  # frame
        n.col((.40, .27, .17))
        n.rect((-hl - 14) * u, (-bw - 12) * u, 7 * u, (2 * bw + 24) * u)                            # headboard
        n.col((.93, .94, .96))
        n.rect(-hl * u, -bw * u, 2 * hl * u, 2 * bw * u)                                            # mattress + sheet
        n.col((.97, .97, .95))
        n.ell((-hl + 22) * u, 0, 34 * u, (self.hw + 16) * u * 1.5)                                  # pillow
        n.col((.85, .87, .9), .8)
        n.ell((-hl + 22) * u, 0, 22 * u, (self.hw + 6) * u * 1.4)

    def _lie_front(self, n):
        sp, u, H = self.sp, PX, self.H
        hl = H / 2.0 + 14
        bw = self.sw / 2 + 20 if sp['mode'] == 'bedlie' else self.sw / 2 + 10
        if sp['mode'] == 'bedlie':
            c = (.30, .50, .66)
            x0 = -H / 2 + self.hh + self.neck + self.tlen * .50                                       # the blanket starts at the chest
            n.col(c)
            n.rect(x0 * u, (-bw + 2) * u, (hl - x0 - 2) * u, (2 * bw - 4) * u)
            n.col(_mul(c, 1.28))
            n.rect(x0 * u, (-bw + 2) * u, 14 * u, (2 * bw - 4) * u)                                   # folded top
            n.col(_mul(c, .78), .65)
            for k in range(1, 6):
                n.line([(x0 + 14 + k * 17) * u, (-bw + 4) * u, (x0 + 18 + k * 17) * u, (bw - 4) * u], 2)
            n.col(_mul(c, .86), .45)                                                                  # the raised shape of the feet and knees
            n.ell((H / 2 - 12) * u, 0, 26 * u, self.hipw * .95 * u)
            n.col((.8, .8, .84))                                                                      # side rail
            n.line([(-hl + 40) * u, (bw + 4) * u, (hl - 10) * u, (bw + 4) * u], 4)
            n.line([(-hl + 40) * u, (-bw - 4) * u, (hl - 10) * u, (-bw - 4) * u], 4)
        ex = sp['extra'] or ''
        if 'oxygen' in ex:                                                                          # nasal cannula
            n.col((.7, .9, .85))
            hh = self.hh
            xh = -H / 2 + 0
            nz = -H / 2 + self.hh * .24                                                              # up on the face, in screen space
            n.line([(-H / 2 + hh * .72) * u, -self.hw * .18 * u, (-H / 2 + hh * .52) * u, -self.hw * .06 * u, (-H / 2 + hh * .52) * u, self.hw * .06 * u,
                    (-H / 2 + hh * .72) * u, self.hw * .18 * u], 2)
            n.line([(-H / 2 + hh * .52) * u, self.hw * .06 * u, (-H / 2 + hh * .3) * u, (self.hw * .55) * u, (-hl + 6) * u, bw * .9 * u], 2)
            n.col((.9, .95, .98))
            n.ell((-hl + 6) * u, bw * .9 * u, 7 * u, 7 * u)

    def _iv(self, n):
        u, H = PX, self.H
        if self.lying:
            x = -H / 2 + 18
            y = self.sw / 2 + 28
            n.col((.7, .72, .76))
            n.line([x * u, y * u, x * u, (y + 20) * u], 3)
            n.col((.85, .92, 1.0), .9)
            n.ell(x * u, (y + 26) * u, 9 * u, 14 * u)
            n.col((.7, .72, .76))
            n.line([x * u, (y + 20) * u, (x + 12) * u, (self.sw * .3) * u, (x + 30) * u, (self.sw * .22) * u], 1)
            return
        x = self.sw / 2 + 34
        n.col((.72, .74, .78))
        n.line([x * u, (0 - H / 2) * u, x * u, (self.hipY + 110 - H / 2) * u], 4)
        n.line([(x - 16) * u, (self.hipY + 110 - H / 2) * u, (x + 16) * u, (self.hipY + 110 - H / 2) * u], 4)
        for dx in (-10, 10):
            n.col((.85, .92, 1.0), .9)
            n.ell((x + dx) * u, (self.hipY + 96 - H / 2) * u, 9 * u, 15 * u)
        n.col((.72, .74, .78))
        n.line([(x - 18) * u, (8 - H / 2) * u, (x + 18) * u, (8 - H / 2) * u], 4)
        n.line([x * u, (self.hipY + 90 - H / 2) * u, (x - 12) * u, (self.hipY + 40 - H / 2) * u, (self.sw / 2 - 2) * u, (self.hipY + 14 - H / 2) * u], 1)

    # ================================================================================================ animation
    def animate(self, t):
        sp, mode, pose = self.sp, self.sp['mode'], self.pose
        age = self.age
        sl = math.sin
        spd = 1.0
        # breathing
        if self.chest is not None:
            amp = .012 if not self.lying else .02
            if self.frail > .5:
                amp *= 1.3
            self.chest.xyz = (1 + amp * .4 * sl(t * 1.7), 1 + amp * sl(t * 1.7), 1)
        # head
        self.headR.angle = 1.2 * sl(t * .7) + (2 if pose == 'talk' else 0) * sl(t * 3.1)
        self.headT.xy = (0, .5 * PX * sl(t * 1.7 + 1))
        if self.stoop > .4 and pose != 'sleep':
            self.headR.angle += -2 * self.stoop
        # eyes
        closed = sp['eyes'] == 'closed' or pose == 'sleep'
        half = sp['eyes'] == 'half'
        ph = t % 4.2
        blink = 1.0 if ph > 4.05 else 0.0
        lid = 1.0 if closed else max(blink, .45 if half else 0.0)
        for L in self.lids:
            L.xyz = (1, lid, 1)
        # mouth
        if self.mouthS is not None:
            talking = pose == 'talk' or self.talking
            self.mouthS.xyz = (1, .15 + .85 * abs(sl(t * 9)) if talking else 0.0, 1)
        # limbs
        if self.armR is None:
            return
        b = getattr(self, 'base', None)
        if b is None:
            return
        for side, up, fo in ((1, self.armR, self.foreR), (-1, self.armL, self.foreL)):
            a1, a2 = b[side]
            d1 = d2 = 0.0
            if mode == 'lie' or (age < 1 and mode in ('floor', 'crawl')):
                d1 = 12 * sl(t * 2.2 + side)
                d2 = 8 * sl(t * 2.7 + side * 2)
            elif pose == 'wave' and side == 1 and mode == 'stand' and not sp['prop']:
                a1, a2 = 158, -8
                d1 = 6 * sl(t * 6)
                d2 = 22 * sl(t * 6)
            elif pose == 'walk' and mode == 'stand' and not sp['prop']:
                d1 = -side * 18 * sl(t * 5)
            elif pose == 'talk' and mode in ('stand', 'sit', 'bedsit') and not sp['prop'] == 'walker':
                d2 = 6 * sl(t * 3 + side)
            elif mode == 'bedlie':
                d1 = 1.2 * sl(t * 1.7)
            up.angle, fo.angle = a1 + d1, a2 + d2
        for side, lg in ((1, self.legR), (-1, self.legL)):
            if lg is None:
                continue
            if mode == 'lie':
                lg.angle = side * 5 + 22 * sl(t * 3.1 + (0 if side > 0 else 1.7))              # kicking
            elif mode == 'bedlie':
                lg.angle = side * 3
            elif mode in ('floor',):
                lg.angle = -side * (38 + 3 * sl(t * 1.3))
            elif mode == 'crawl':
                lg.angle = -side * (58 + (8 * sl(t * 2.5 + (0 if side > 0 else math.pi)) if pose == 'crawl' else 0))
            elif pose == 'walk' and mode == 'stand' and not sp['prop']:
                lg.angle = side * 20 * sl(t * 5)
            elif mode == 'stand':
                lg.angle = side * (1.5 + 3 * self.stoop)


# ------------------------------------------------------------------------------------------------ registry
def stages(sex='m'):
    return STAGES_F if sex == 'f' else STAGES


def build(key, tone=None):
    """key = 'man07' / 'wom07'."""
    sp = next(s for s in STAGES + STAGES_F if s['key'] == key)
    return Human(sp['key'], sp, tone)


def build_man(which, tone=None):
    """which = 1..50, or a key like 'man07'."""
    return build('man%02d' % which if isinstance(which, int) else which, tone)


def build_woman(which, tone=None):
    return build('wom%02d' % which if isinstance(which, int) else which, tone)


for _s in STAGES + STAGES_F:
    C.FACTORY[_s['key']] = (lambda s=_s: Human(s['key'], s))
