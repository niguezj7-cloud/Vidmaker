"""TEST ONLY: a tiny stand-in for kivy.graphics that rasterises instructions to a PNG with PIL, so the cinematics can be looked at
without Kivy.  Supports Color, Rectangle, RoundedRectangle, Ellipse, Triangle, Quad, Line, Translate, Rotate, Scale, Push/PopMatrix."""
import math, sys, types
from PIL import Image, ImageDraw, ImageFont

class Ins:
    def __init__(self, *a, **k): self.a_, self.k_ = a, k
class Color(Ins):
    def __init__(self, r=1, g=1, b=1, a=1, *x, **k):
        self.r, self.g, self.b, self.a = r, g, b, a
    @property
    def rgba(self): return (self.r, self.g, self.b, self.a)
class _Xf(Ins):
    pass
class Translate(_Xf):
    def __init__(self, x=0, y=0, z=0): self.x, self.y = x, y
    @property
    def xy(self): return (self.x, self.y)
    @xy.setter
    def xy(self, v): self.x, self.y = v
class Rotate(_Xf):
    def __init__(self, angle=0, origin=(0, 0), axis=(0, 0, 1), **k): self.angle, self.origin = angle, origin
class Scale(_Xf):
    def __init__(self, x=1, y=1, z=1): self.x, self.y = x, y
    @property
    def xyz(self): return (self.x, self.y, 1)
    @xyz.setter
    def xyz(self, v): self.x, self.y = v[0], v[1]
class PushMatrix(Ins): pass
class PopMatrix(Ins): pass
class Shape(Ins):
    def __init__(self, pos=(0, 0), size=(0, 0), points=None, texture=None, radius=None, **k):
        self.pos, self.size, self.points = pos, size, points
class Rectangle(Shape): pass
class RoundedRectangle(Shape): pass
class Ellipse(Shape): pass
class Triangle(Shape): pass
class Quad(Shape): pass
class Line(Ins):
    def __init__(self, points=None, width=1, circle=None, rounded_rectangle=None, **k):
        self.points, self.width, self.circle, self.rr = points, width, circle, rounded_rectangle
class TextIns(Ins):
    def __init__(self, s, size, cx, cy, col): self.s, self.size, self.cx, self.cy, self.col = s, size, cx, cy, col
class InstructionGroup(Ins):
    def __init__(self): self.c = []
    def add(self, x): self.c.append(x)
    def remove(self, x):
        if x in self.c: self.c.remove(x)
    def clear(self): self.c = []

def install():
    gr = types.ModuleType('kivy.graphics')
    for n, v in list(globals().items()):
        if isinstance(v, type) and issubclass(v, Ins): setattr(gr, n, v)
    sys.modules['kivy'] = types.ModuleType('kivy'); sys.modules['kivy.graphics'] = gr

def _mul(a, b):
    return (a[0]*b[0]+a[2]*b[1], a[1]*b[0]+a[3]*b[1], a[0]*b[2]+a[2]*b[3], a[1]*b[2]+a[3]*b[3], a[0]*b[4]+a[2]*b[5]+a[4], a[1]*b[4]+a[3]*b[5]+a[5])
def _pt(m, x, y): return (m[0]*x+m[2]*y+m[4], m[1]*x+m[3]*y+m[5])

def _load_font(size):
    """A bold font from wherever this system keeps one (desktop, Android, Kivy's own Roboto), else Pillow's built-in."""
    import os
    paths = ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/system/fonts/Roboto-Bold.ttf',
             '/system/fonts/DroidSans-Bold.ttf', '/system/fonts/Roboto-Regular.ttf', '/system/fonts/DroidSans.ttf']
    try:
        import kivy
        paths.append(os.path.join(os.path.dirname(kivy.__file__), 'data', 'fonts', 'Roboto-Bold.ttf'))
    except Exception:
        pass
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


class Raster:
    def __init__(self, W=1280, H=720, scale=.6):
        self.W, self.H, self.s = W, H, scale
        self.img = Image.new('RGB', (int(W*scale), int(H*scale)), (0, 0, 0))
        self.d = ImageDraw.Draw(self.img, 'RGBA')
        self.font = {}
    def f(self, size):
        size = max(8, int(size * self.s))
        if size not in self.font: self.font[size] = _load_font(size)
        return self.font[size]
    def P(self, m, x, y):
        X, Y = _pt(m, x, y); return (X*self.s, (self.H - Y)*self.s)
    def draw(self, grp):
        self._run(grp, (1, 0, 0, 1, 0, 0), [(1, 1, 1, 1)], [])
        return self.img
    def _run(self, grp, m, col, stack):
        for i in grp.c:
            if isinstance(i, InstructionGroup): m = self._run(i, m, col, stack)
            elif isinstance(i, PushMatrix): stack.append((m, col[0]))
            elif isinstance(i, PopMatrix): m, c = stack.pop(); col[0] = c
            elif isinstance(i, Color): col[0] = i.rgba
            elif isinstance(i, Translate): m = _mul(m, (1, 0, 0, 1, i.x, i.y))
            elif isinstance(i, Rotate):
                a = math.radians(i.angle); c, s = math.cos(a), math.sin(a); ox, oy = i.origin[0], i.origin[1]
                m = _mul(m, (c, s, -s, c, ox - c*ox + s*oy, oy - s*ox - c*oy))
            elif isinstance(i, Scale): m = _mul(m, (i.x, 0, 0, i.y, 0, 0))
            elif isinstance(i, TextIns):
                r, g, b, a = i.col; x, y = self.P(m, i.cx, i.cy)
                self.d.text((x, y), i.s, font=self.f(i.size), fill=(int(r*255), int(g*255), int(b*255), int(a*255)), anchor='mm')
            elif isinstance(i, (Shape, Line)): self._shape(i, m, col[0])
        return m
    def _shape(self, i, m, c):
        fill = (int(c[0]*255), int(c[1]*255), int(c[2]*255), int(max(0, min(1, c[3]))*255))
        if fill[3] == 0: return
        if isinstance(i, Line):
            if i.points: pts = [self.P(m, i.points[k], i.points[k+1]) for k in range(0, len(i.points), 2)]; self.d.line(pts, fill=fill, width=max(1, int(i.width*self.s)))
            return
        if isinstance(i, Triangle) or isinstance(i, Quad):
            p = i.points; self.d.polygon([self.P(m, p[k], p[k+1]) for k in range(0, len(p), 2)], fill=fill); return
        x, y = i.pos; w, h = i.size
        if isinstance(i, Ellipse):
            pts = [self.P(m, x + w/2 + w/2*math.cos(t*math.pi/14), y + h/2 + h/2*math.sin(t*math.pi/14)) for t in range(28)]
        else:
            pts = [self.P(m, x, y), self.P(m, x+w, y), self.P(m, x+w, y+h), self.P(m, x, y+h)]
        self.d.polygon(pts, fill=fill)
