"""A small physics world for the animated backgrounds (PHASE 2), built on pymunk.

    world = World(1280, 720, ground=70, seed=3)
    leaf  = world.particle(x, y, r=7, mass=.1, bounce=.25, flutter=1.0, wind=True, gravity_scale=.12, vmax=140)
    lamp  = world.pendulum(px, py, length=160, r=14, angle=.4)       # a bob on a pivot joint
    ball  = world.particle(x, y, r=30, gravity_scale=-.15, bounce=.9, collide=True)   # a balloon: buoyant, bounces off others
    world.step(dt)                                                   # fixed 1/120 s sub-steps, deterministic for a given seed
    leaf.x, leaf.y, leaf.angle, leaf.vx, leaf.vy                    # read the state to place the drawing

Every body in the world feels the same gusty wind (world.wind_x(t)); `flutter` adds the side-to-side swing of a falling leaf.
If pymunk is not installed a tiny built-in integrator with the same interface is used (ground bounce, wind, pendulum), so the
videos still render - HAVE_PYMUNK tells which one is running.  Only plain pymunk calls (Space, Body, Circle, Segment, PivotJoint)
are used, which behave the same in pymunk 6 and 7.
"""
import math
import random

try:
    import pymunk
    HAVE_PYMUNK = True
except Exception:                                    # pragma: no cover - depends on the machine
    pymunk = None
    HAVE_PYMUNK = False

DT = 1.0 / 120.0


class Particle:
    """What the drawing code sees: position, angle, velocity.  Kept in sync with the physics body after every step."""

    def __init__(self, world, x, y, r, flutter=0.0, wind=False, phase=0.0):
        self.world, self.r = world, r
        self.x, self.y, self.vx, self.vy, self.angle = x, y, 0.0, 0.0, 0.0
        self.flutter, self.wind, self.phase = flutter, wind, phase
        self.body = None
        self.alive = True

    def place(self, x, y, vx=0.0, vy=0.0, angle=0.0):
        self.x, self.y, self.vx, self.vy, self.angle = x, y, vx, vy, angle
        if self.body is not None:
            self.body.position = (x, y)
            self.body.velocity = (vx, vy)
            self.body.angle = angle
            self.body.angular_velocity = 0.0


class World:
    def __init__(self, width=1280, height=720, ground=0.0, gravity=-900.0, seed=1, walls=False):
        self.w, self.h, self.ground, self.g = width, height, ground, gravity
        self.time, self._acc = 0.0, 0.0
        self.rnd = random.Random(seed)
        self.parts, self.pends = [], []
        self.gust = 1.0                              # scale of the wind
        self.walls = walls
        self.space = None
        if HAVE_PYMUNK:
            self.space = pymunk.Space()
            self.space.gravity = (0.0, gravity)
            self.space.damping = 0.985               # fraction of velocity kept per second
            st = self.space.static_body
            segs = [((-2000, ground), (width + 2000, ground))]
            if walls:
                segs += [((0, ground), (0, height * 3)), ((width, ground), (width, height * 3))]
            for a, b in segs:
                s = pymunk.Segment(st, a, b, 4.0)
                s.elasticity, s.friction = .5, .8
                self.space.add(s)

    # ---------------------------------------------------------------------------------------- wind
    def wind_x(self, t):
        """A slow, gusty horizontal wind in px/s^2 (the same for the whole world)."""
        return self.gust * (60 * math.sin(t * .31) + 45 * math.sin(t * .83 + 1.3) + 28 * math.sin(t * 2.1 + .4))

    # ---------------------------------------------------------------------------------------- creating things
    def particle(self, x, y, r=6.0, mass=.2, bounce=.3, friction=.6, flutter=0.0, wind=False, gravity_scale=1.0, vmax=None,
                 collide=False, spin=0.0):
        """A circle that falls (gravity_scale<1: floaty, <0: rises).  collide=True: it also bounces off other collide particles."""
        p = Particle(self, x, y, r, flutter, wind, self.rnd.random() * 6.283)
        p.gs, p.vmax, p.bounce, p.spin, p.collide, p.mass = gravity_scale, vmax, bounce, spin, collide, mass
        if self.space is not None:
            moment = pymunk.moment_for_circle(mass, 0, r)
            b = pymunk.Body(mass, moment)
            b.position = (x, y)
            world = self

            def vf(body, gravity, damping, dt, p=p):
                gx = (world.wind_x(world.time) if p.wind else 0.0) + p.flutter * 220 * math.sin(world.time * 3.1 + p.phase)
                pymunk.Body.update_velocity(body, (gx, gravity[1] * p.gs), damping, dt)
                if p.vmax is not None:
                    v = body.velocity
                    if v.y < -p.vmax:
                        body.velocity = (v.x, -p.vmax)
                    elif p.gs < 0 and v.y > p.vmax:
                        body.velocity = (v.x, p.vmax)
            b.velocity_func = vf
            s = pymunk.Circle(b, r)
            s.elasticity, s.friction = bounce, friction
            if not collide:
                s.sensor = False
                s.filter = pymunk.ShapeFilter(group=7)       # loose particles do not collide with each other
            self.space.add(b, s)
            p.body = b
        else:
            p.vy = 0.0
        self.parts.append(p)
        return p

    def pendulum(self, px, py, length, r=12.0, mass=1.0, angle=.4, damping=.15):
        """A bob hanging from a fixed pivot (px, py).  .angle = swing angle (0 = straight down); .x/.y = bob position."""
        p = Particle(self, px, py, r)
        p.px, p.py, p.L, p.theta, p.omega, p.damp = px, py, length, angle, 0.0, damping
        if self.space is not None:
            moment = pymunk.moment_for_circle(mass, 0, r)
            b = pymunk.Body(mass, moment)
            b.position = (px + length * math.sin(angle), py - length * math.cos(angle))
            s = pymunk.Circle(b, r)
            s.filter = pymunk.ShapeFilter(group=7)
            j = pymunk.PivotJoint(self.space.static_body, b, (px, py))
            self.space.add(b, s, j)
            p.body = b
        p.x, p.y, p.angle = px + length * math.sin(angle), py - length * math.cos(angle), angle
        self.pends.append(p)
        return p

    def nudge(self, p, ix, iy=0.0):
        """Give a particle or a pendulum a push (impulse in px/s * mass)."""
        if p.body is not None:
            p.body.apply_impulse_at_local_point((ix, iy))
        elif hasattr(p, 'theta'):
            p.omega += ix / (p.L * 1.0) * .02
        else:
            p.vx += ix
            p.vy += iy

    # ---------------------------------------------------------------------------------------- stepping
    def step(self, dt):
        self._acc += min(dt, .1)
        while self._acc >= DT:
            self._acc -= DT
            self._sub(DT)
            self.time += DT
        for p in self.parts + self.pends:
            if p.body is not None:
                p.x, p.y = p.body.position.x, p.body.position.y
                p.vx, p.vy = p.body.velocity.x, p.body.velocity.y
                if hasattr(p, 'theta'):
                    p.angle = math.atan2(p.x - p.px, -(p.y - p.py))
                else:
                    p.angle = p.body.angle

    def _sub(self, dt):
        if self.space is not None:
            for p in self.parts:                      # a little spin for leaves etc.
                if p.spin and p.body is not None:
                    p.body.angular_velocity = p.spin * math.sin(self.time * 1.7 + p.phase) * 2.0
            self.space.step(dt)
            return
        # ---- built-in fallback
        wx = self.wind_x(self.time)
        for p in self.parts:
            ax = (wx if p.wind else 0.0) + p.flutter * 220 * math.sin(self.time * 3.1 + p.phase)
            p.vx += ax * dt
            p.vy += self.g * p.gs * dt
            p.vx *= (1 - .6 * dt)
            p.vy *= (1 - .6 * dt)
            if p.vmax is not None:
                p.vy = max(-p.vmax, p.vy) if p.gs >= 0 else min(p.vmax, p.vy)
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.angle += p.spin * math.sin(self.time * 1.7 + p.phase) * 2.0 * dt
            if p.y - p.r < self.ground:
                p.y = self.ground + p.r
                p.vy = -p.vy * p.bounce
                p.vx *= (1 - 4 * dt)
            if self.walls:
                if p.x - p.r < 0:
                    p.x, p.vx = p.r, -p.vx * p.bounce
                if p.x + p.r > self.w:
                    p.x, p.vx = self.w - p.r, -p.vx * p.bounce
        cs = [p for p in self.parts if p.collide]
        for i in range(len(cs)):
            for j in range(i + 1, len(cs)):
                a, b = cs[i], cs[j]
                dx, dy = b.x - a.x, b.y - a.y
                d = math.hypot(dx, dy)
                m = a.r + b.r
                if 0 < d < m:
                    nx, ny, ov = dx / d, dy / d, m - d
                    a.x -= nx * ov / 2
                    a.y -= ny * ov / 2
                    b.x += nx * ov / 2
                    b.y += ny * ov / 2
                    rv = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny
                    if rv < 0:
                        k = -(1 + .8) * rv / 2
                        a.vx -= k * nx
                        a.vy -= k * ny
                        b.vx += k * nx
                        b.vy += k * ny
        for p in self.pends:
            p.omega += (-abs(self.g) / p.L * math.sin(p.theta) - p.damp * p.omega) * dt
            p.theta += p.omega * dt
            p.x, p.y, p.angle = p.px + p.L * math.sin(p.theta), p.py - p.L * math.cos(p.theta), p.theta
