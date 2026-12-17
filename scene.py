"""Script -> timeline -> frames.

    tl = parse_script(text, base_dir)      # Timeline: scenes -> lines -> timed words + lip tracks, audio cues
    player = Player(tl)                    # owns an InstructionGroup (player.root) that shows the video at time t
    player.update(t, dt)                   # call with increasing t (preview) or frame by frame (export)

SCRIPT FORMAT (plain text; one spoken line per text line)
    @title  My first video          global:  @title @size 1280x720 @fps 30 @skin tan @rate 4.3 @tts on
    @skin   fair|light|tan|brown|dark
    ---                             starts a new scene (fade out / in).  Changing @outfit / @bg after lines also starts a scene.
    @outfit suit                    tee hoodie office suit cardigan work polo winter pyjama        (stays until changed)
    @bg     library                 plain library rain_window autumn_park winter_cabin city_night   (stays until changed)
    @book   on|off                  reads from a book (on) or talks with a hand gesture (off)
    @zoom   3.2                     how big the reader is on screen
    @audio  voice1.wav              recording for the NEXT line (wav / mp3 / ogg ...): the lips follow its loudness and pauses
    @pause  1.5                     silence after the previous line, in seconds
    @page                           turn the book page before the next line
    # comment
"""
import math
import os
import re

import vmpath
vmpath.ensure_graphics()
from kivy.graphics import Color, InstructionGroup, Rectangle      # noqa: E402

import backgrounds                                                # noqa: E402
import lipsync                                                    # noqa: E402
import reader as readermod                                        # noqa: E402

STAGE_W, STAGE_H = 1280, 720
LEAD, TAIL, GAP = .7, .8, .45
FADE = .5


class ScriptError(ValueError):
    pass


class Line:
    def __init__(self, text, audio=None, page=False, pause=GAP):
        self.text, self.audio, self.page, self.pause = text, audio, page, pause
        self.t0 = self.t1 = 0.0
        self.words, self.track, self.env = [], None, None


class SceneSpec:
    def __init__(self, outfit, bg, book, zoom, tone, seed):
        self.outfit, self.bg, self.book, self.zoom, self.tone, self.seed = outfit, bg, book, zoom, tone, seed
        self.lines = []
        self.t0 = self.dur = 0.0


class Timeline:
    def __init__(self):
        self.title, self.size, self.fps = 'Untitled', (STAGE_W, STAGE_H), 30
        self.scenes, self.duration = [], 0.0
        self.audio = []                    # (global start, path, duration or None)
        self.warnings = []

    def scene_at(self, t):
        for i, s in enumerate(self.scenes):
            if t < s.t0 + s.dur:
                return i
        return len(self.scenes) - 1

    def caption(self, t):
        """(full line text, index of the word being spoken or -1) for the preview caption."""
        if not self.scenes:
            return '', -1
        s = self.scenes[self.scene_at(t)]
        tl = t - s.t0
        for L in s.lines:
            if L.t0 - .1 <= tl <= L.t1 + .3:
                wi = -1
                for i, (w, a, b) in enumerate(L.words):
                    if a - .05 <= tl:
                        wi = i
                return L.text, wi
        return '', -1


def _num(v, what, ln):
    try:
        return float(v)
    except ValueError:
        raise ScriptError('line %d: %s needs a number, got %r' % (ln, what, v))


def parse_script(text, base_dir='.'):
    tl = Timeline()
    tone, rate, use_tts = 'fair', 4.3, False
    cur = dict(outfit='tee', bg='plain', book=True, zoom=3.2)
    scene = None
    pend = dict(audio=None, page=False, pause=None)
    specs = []

    def new_scene():
        nonlocal scene
        scene = SceneSpec(cur['outfit'], cur['bg'], cur['book'], cur['zoom'], tone, 11 + len(specs) * 7)
        specs.append(scene)

    for ln, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        if re.fullmatch(r'-{3,}', line):
            scene = None
            continue
        if line.startswith('@'):
            parts = line[1:].split(None, 1)
            key, val = parts[0].lower(), (parts[1].strip() if len(parts) > 1 else '')
            if key == 'title':
                tl.title = val
            elif key == 'size':
                m = re.fullmatch(r'(\d+)\s*[xX]\s*(\d+)', val)
                if not m:
                    raise ScriptError('line %d: @size looks like 1280x720' % ln)
                tl.size = (int(m.group(1)) // 2 * 2, int(m.group(2)) // 2 * 2)
            elif key == 'fps':
                tl.fps = int(_num(val, '@fps', ln))
            elif key == 'skin':
                if val not in readermod.SKIN_TONES:
                    raise ScriptError('line %d: skin must be one of %s' % (ln, ', '.join(readermod.SKIN_TONES)))
                tone = val
            elif key == 'rate':
                rate = _num(val, '@rate', ln)
            elif key == 'tts':
                use_tts = val.lower() in ('on', 'yes', '1', 'true')
            elif key in ('outfit', 'bg', 'book', 'zoom'):
                if key == 'outfit' and val not in readermod.OUTFITS:
                    raise ScriptError('line %d: unknown outfit %r (have: %s)' % (ln, val, ', '.join(readermod.OUTFITS)))
                if key == 'bg' and val not in backgrounds.BACKGROUNDS:
                    raise ScriptError('line %d: unknown background %r (have: %s)' % (ln, val, ', '.join(backgrounds.BACKGROUNDS)))
                newv = (val.lower() in ('on', 'yes', '1', 'true')) if key == 'book' else (_num(val, '@zoom', ln) if key == 'zoom' else val)
                if cur[key] != newv and scene is not None and scene.lines:
                    scene = None                                                  # a change in the middle of a scene starts the next one
                cur[key] = newv
                if scene is not None:
                    scene.__dict__[key] = newv
            elif key == 'audio':
                p = val if os.path.isabs(val) else os.path.join(base_dir, val)
                if not os.path.exists(p):
                    tl.warnings.append('line %d: audio file not found: %s' % (ln, val))
                else:
                    pend['audio'] = p
            elif key == 'pause':
                if scene is not None and scene.lines:
                    scene.lines[-1].pause = _num(val, '@pause', ln)
                else:
                    pend['pause'] = _num(val, '@pause', ln)
            elif key == 'page':
                pend['page'] = True
            else:
                raise ScriptError('line %d: unknown directive @%s' % (ln, key))
            continue
        if scene is None:
            new_scene()
        L = Line(line, pend['audio'], pend['page'], pend['pause'] if pend['pause'] is not None else GAP)
        if L.audio is None and use_tts and 'ANDROID_ARGUMENT' not in os.environ:   # Android speaks live
            import tts
            L.audio = tts.synthesize(line)
            if L.audio is None:
                tl.warnings.append('line %d: @tts on, but pyttsx3 or a system voice is not available - timing from text only' % ln)
        pend.update(audio=None, page=False, pause=None)
        scene.lines.append(L)
    if not specs:
        raise ScriptError('the script has no spoken lines')
    # ---- timing
    t_global = 0.0
    for si, sp in enumerate(specs):
        t = LEAD
        for li, L in enumerate(sp.lines):
            L.t0 = t
            if li > 0 and (li % 3 == 0):
                L.page = True
            samples, sr = lipsync.load_audio(L.audio) if L.audio else (None, 0)
            if samples is not None and len(samples) > sr * .2:
                L.env = lipsync.Envelope(samples, sr)
                L.words = lipsync.timed_words(L.text, start=L.t0, env=L.env)
                L.t1 = L.t0 + L.env.dur
                tl.audio.append((t_global + L.t0, L.audio, L.env.dur))
            else:
                if L.audio:
                    tl.warnings.append('could not analyse %s (install numpy, and ffmpeg for mp3/ogg) - using text timing' % os.path.basename(L.audio))
                    tl.audio.append((t_global + L.t0, L.audio, None))
                L.words = lipsync.timed_words(L.text, start=L.t0, rate=rate)
                L.t1 = L.words[-1][2] + .05 if L.words else L.t0
            L.track = lipsync.LipTrack(L.words, L.env, env_start=L.t0)
            t = L.t1 + L.pause
        sp.t0 = t_global
        sp.dur = t + TAIL - (sp.lines[-1].pause if sp.lines else 0)
        t_global += sp.dur
    tl.scenes, tl.duration = specs, t_global
    return tl


class SceneRuntime:
    """The live objects of one scene: background, reader, fade overlay."""

    def __init__(self, spec, size):
        self.spec = spec
        self.group = InstructionGroup()
        self.bg = backgrounds.make(spec.bg, seed=spec.seed)
        self.reader = readermod.Reader(spec.outfit, tone=spec.tone, book=spec.book)
        r = self.reader
        r.shown = True
        r.sx = r.sy = spec.zoom
        r.x = STAGE_W / 2.0
        r.y = 680 - r.r * spec.zoom                                    # top of the head near the top of the frame
        self.group.add(self.bg.back.g)
        self.group.add(r.node.g)
        self.group.add(self.bg.front.g)
        self.fadeC = Color(0, 0, 0, 1)
        self.group.add(self.fadeC)
        self.group.add(Rectangle(pos=(-20, -20), size=(STAGE_W + 40, STAGE_H + 40)))
        self.turned = set()
        self.t = 0.0

    def update(self, tl, dt, fast=False):
        sp, r = self.spec, self.reader
        self.bg.update(tl, dt)
        if fast:
            return
        line = None
        for L in sp.lines:
            if L.t0 - .15 <= tl <= L.t1 + .25:
                line = L
                break
        if line is not None:
            w, h, te, tg = line.track.mouth(tl)
            r.set_mouth(w, h, te, tg)
            r.energy = line.track.energy(tl)
            r.pose = 'talk'
            r.gaze_down = 1.0 if sp.book else 0.0
        else:
            r.set_mouth(*lipsync.VISEMES['REST'])
            r.energy = 0.0
            r.pose = 'idle'
            r.gaze_down = 0.0
        for i, L in enumerate(sp.lines):
            if L.page and i not in self.turned and tl >= L.t0 - .45 and sp.book:
                self.turned.add(i)
                r.turn_page(tl)
        r.update(tl, dt)
        a = 0.0
        if tl < FADE:
            a = 1 - tl / FADE
        if tl > sp.dur - FADE:
            a = max(a, (tl - (sp.dur - FADE)) / FADE)
        self.fadeC.a = max(0.0, min(1.0, a))


class Player:
    def __init__(self, timeline):
        self.tl = timeline
        self.root = InstructionGroup()
        self.idx, self.rt, self.last_t = -1, None, -1.0

    def _enter(self, i, t):
        if self.rt is not None:
            self.root.remove(self.rt.group)
        sp = self.tl.scenes[i]
        self.rt = SceneRuntime(sp, self.tl.size)
        self.idx = i
        self.root.add(self.rt.group)
        local, step = t - sp.t0, 1.0 / 30.0
        k = 0.0
        while k < local - step:                                      # catch the physics up when jumping into the middle of a scene
            self.rt.update(k, step, fast=True)
            k += step
        return

    def update(self, t, dt):
        t = max(0.0, min(t, self.tl.duration - 1e-3))
        i = self.tl.scene_at(t)
        if i != self.idx or t < self.last_t - 1e-6:
            self._enter(i, t)
        self.last_t = t
        self.rt.update(t - self.tl.scenes[i].t0, dt)
