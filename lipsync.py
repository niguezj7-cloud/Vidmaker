"""Lip sync: text (+ optional audio) -> a timed mouth.

    words = timed_words(text, start, duration=None, env=None)      # [(word, t0, t1)]
    track = LipTrack(words)                                        # letters -> visemes, timed inside each word
    w, h, teeth, tongue = track.mouth(t)                           # what the mouth looks like at time t
    energy              = track.energy(t)                          # 0..1 loudness (from the audio if there is some)

Mouth shapes (width, opening, teeth, tongue) follow the classic animation set: closed (M/B/P), AH, EE, OH, OO, F/V, TH/L, S/Z, consonant.
With audio the SHAPE comes from the letters and the OPENING is gated by the real loudness: silence closes the lips and the
pauses of the recording are used as anchors so that the words line up with what you hear (piecewise time-warping).
Without audio the words are timed from a speaking rate (syllables per second) and punctuation pauses.
"""
import math
import os
import re
import shutil
import subprocess
import tempfile
import wave

try:
    import numpy as np
except Exception:                                    # numpy only improves audio analysis
    np = None

# width, opening, teeth, tongue
VISEMES = {
    'REST': (1.00, 0.00, 0.0, 0.0),
    'MBP':  (0.95, 0.00, 0.0, 0.0),
    'AH':   (1.00, 1.00, 0.6, 0.5),
    'EE':   (1.15, 0.35, 1.0, 0.2),
    'IH':   (1.05, 0.45, 0.8, 0.3),
    'OH':   (0.72, 0.80, 0.0, 0.3),
    'OO':   (0.50, 0.45, 0.0, 0.1),
    'FV':   (1.00, 0.14, 1.0, 0.0),
    'TH':   (1.00, 0.30, 0.5, 1.0),
    'SZ':   (0.90, 0.20, 0.9, 0.0),
    'CON':  (0.90, 0.28, 0.4, 0.4),
}
VOWEL = {'AH', 'EE', 'IH', 'OH', 'OO'}

_DIGRAPHS = [('tch', 'SZ'), ('th', 'TH'), ('sh', 'SZ'), ('ch', 'SZ'), ('ph', 'FV'), ('wh', 'OO'), ('ck', 'CON'), ('ng', 'CON'),
             ('qu', 'OO'), ('oo', 'OO'), ('ou', 'OH'), ('ow', 'OH'), ('oa', 'OH'), ('ee', 'EE'), ('ea', 'EE'), ('ie', 'EE'),
             ('ai', 'EE'), ('ay', 'EE'), ('ei', 'EE'), ('ey', 'EE'), ('au', 'AH'), ('aw', 'AH'), ('oi', 'OH'), ('oy', 'OH'),
             ('ew', 'OO'), ('ue', 'OO')]
_SINGLE = {'a': 'AH', 'e': 'EE', 'i': 'IH', 'o': 'OH', 'u': 'OO', 'y': 'IH', 'b': 'MBP', 'm': 'MBP', 'p': 'MBP', 'f': 'FV', 'v': 'FV',
           'l': 'TH', 's': 'SZ', 'z': 'SZ', 'j': 'SZ', 'x': 'SZ', 'w': 'OO', 'r': 'OO', 't': 'CON', 'd': 'CON', 'n': 'CON',
           'k': 'CON', 'g': 'CON', 'c': 'CON', 'h': 'CON', 'q': 'CON'}
_DIGITS = {'0': 'OH', '1': 'AH', '2': 'OO', '3': 'EE', '4': 'OH', '5': 'IH', '6': 'IH', '7': 'EE', '8': 'EE', '9': 'IH'}


def word_visemes(word):
    """'hello' -> [('CON', .6), ('EE', 1.6), ('TH', 1), ('OH', 1.6)] : viseme and a relative length."""
    w = re.sub(r"[^a-z0-9]", '', word.lower())
    out, i = [], 0
    if len(w) > 2 and w.endswith('e') and w[-2] not in 'aeiouy':      # silent final e
        w = w[:-1]
    while i < len(w):
        ch = w[i]
        if ch in _DIGITS:
            out.append(_DIGITS[ch])
            i += 1
            continue
        for dg, vis in _DIGRAPHS:
            if w.startswith(dg, i):
                out.append(vis)
                i += len(dg)
                break
        else:
            out.append(_SINGLE.get(ch, 'CON'))
            i += 1
    seq = []
    for v in out:                                                    # merge repeats, give vowels more time
        if seq and seq[-1][0] == v:
            seq[-1][1] += .4
        else:
            seq.append([v, 1.6 if v in VOWEL else 1.0])
    return [(v, l) for v, l in seq] or [('CON', 1.0)]


def syllables(word):
    w = re.sub(r"[^a-z]", '', word.lower())
    if not w:
        return 1 if re.search(r'\d', word) else 0
    n = len(re.findall(r'[aeiouy]+', w))
    if w.endswith('e') and not w.endswith(('le', 'ee')) and n > 1:
        n -= 1
    return max(1, n)


_PAUSE = {',': .22, ';': .32, ':': .32, '.': .55, '!': .55, '?': .55, '-': .18, '\u2014': .25, '\u2026': .6}


def pause_after(token):
    m = re.search(r'([,;:.!?\u2014\u2026-])["\')\]]*$', token)
    return _PAUSE.get(m.group(1), 0.0) if m else 0.0


# ------------------------------------------------------------------------------------------------ audio
def _read_wav(path):
    with wave.open(path, 'rb') as f:
        nch, sw, sr, n = f.getnchannels(), f.getsampwidth(), f.getframerate(), f.getnframes()
        raw = f.readframes(n)
    dt = {1: np.uint8, 2: np.int16, 4: np.int32}.get(sw)
    if dt is None:
        raise ValueError('unsupported sample width')
    a = np.frombuffer(raw, dtype=dt).astype(np.float32)
    a = (a - 128) / 128.0 if sw == 1 else a / float(2 ** (8 * sw - 1))
    if nch > 1:
        a = a.reshape(-1, nch).mean(axis=1)
    return a, sr


def load_audio(path):
    """-> (mono float32 samples, sample rate) or (None, 0).  PCM WAV directly; anything else (mp3, ogg, aiff ...) through ffmpeg."""
    if np is None or not path or not os.path.exists(path):
        return None, 0
    if path.lower().endswith('.wav'):
        try:
            return _read_wav(path)
        except Exception:
            pass
    ff = shutil.which('ffmpeg')
    if not ff:
        return None, 0
    tmp = tempfile.NamedTemporaryFile(suffix='.wav', delete=False).name
    try:
        r = subprocess.run([ff, '-y', '-loglevel', 'error', '-i', path, '-ac', '1', '-ar', '22050', '-c:a', 'pcm_s16le', tmp])
        return _read_wav(tmp) if r.returncode == 0 else (None, 0)
    except Exception:
        return None, 0
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


class Envelope:
    """Loudness of a recording at 100 frames per second, normalised 0..1, plus where it is silent."""

    def __init__(self, samples, sr, hop=.01):
        self.hop = hop
        self.dur = len(samples) / float(sr)
        n = max(1, int(len(samples) / (sr * hop)))
        k = int(sr * hop)
        x = samples[:n * k].reshape(n, k) if k > 0 else samples.reshape(n, -1)
        rms = np.sqrt((x ** 2).mean(axis=1) + 1e-12)
        ref = np.percentile(rms, 95) + 1e-9
        e = np.clip(rms / ref, 0, 1.2)
        sm = np.convolve(e, np.ones(3) / 3, mode='same')              # light smoothing
        self.e = sm
        self.thr = max(.07, float(np.percentile(sm, 20)) * 1.6)
        self.voiced = sm > self.thr

    def at(self, t):
        i = int(t / self.hop)
        if i < 0 or i >= len(self.e):
            return 0.0
        return float(min(1.0, self.e[i]))

    def span(self):
        """(first, last) time with speech."""
        idx = np.where(self.voiced)[0]
        if len(idx) == 0:
            return 0.0, self.dur
        return idx[0] * self.hop, (idx[-1] + 1) * self.hop

    def pauses(self, min_len=.16):
        """Internal silences [(t0, t1)] longer than min_len, between the first and last speech."""
        a, b = self.span()
        i0, i1 = int(a / self.hop), int(b / self.hop)
        res, start = [], None
        for i in range(i0, i1):
            if not self.voiced[i]:
                start = i if start is None else start
            elif start is not None:
                if (i - start) * self.hop >= min_len:
                    res.append((start * self.hop, i * self.hop))
                start = None
        return res


# ------------------------------------------------------------------------------------------------ timing
def timed_words(text, start=0.0, duration=None, env=None, rate=4.3):
    """Split text into words and give each a (t0, t1).  duration=None -> use rate (syllables / second).
    With env (an Envelope of this line's audio, time 0 = the line start) the words are fitted into the voiced part of the
    recording and snapped to its pauses.  Returns a list of (word, t0, t1) in absolute time."""
    toks = text.split()
    if not toks:
        return []
    wt = [max(.5, syllables(w)) + .12 * len(re.sub(r'[^a-z]', '', w.lower())) / 3.0 for w in toks]
    pz = [pause_after(w) for w in toks]
    pz[-1] = 0.0
    sylsec = 1.0 / rate
    # nominal durations, then stretched to the wanted span
    nominal = [w * sylsec for w in wt]
    total = sum(nominal) + sum(pz)
    if env is not None:
        s0, s1 = env.span()
        span = max(.2, s1 - s0)
        off = s0
    elif duration:
        span, off = duration, 0.0
    else:
        span, off = total, 0.0
    k = span / total if total > 0 else 1.0
    t, items = off, []
    for w, d, p in zip(toks, nominal, pz):
        items.append([w, t, t + d * k, p * k])
        t += d * k + p * k
    if env is not None:
        _snap_to_pauses(items, env)
    return [(w, start + a, start + b) for w, a, b, _ in items]


def _snap_to_pauses(items, env):
    """Piecewise-linear warp so that the text pauses (after , . ! ?) land on the pauses found in the audio."""
    aps = env.pauses()
    if not aps:
        return
    marks = [(i, items[i][2] + items[i][3] / 2.0) for i in range(len(items) - 1) if items[i][3] > 0]   # predicted pause centres
    anchors, used, last_j = [(0.0, 0.0)], set(), -1
    for i, pc in marks:
        best, bj = 1e9, None
        for j, (a, b) in enumerate(aps):
            if j <= last_j or j in used:
                continue
            d = abs((a + b) / 2 - pc)
            if d < best:
                best, bj = d, j
        if bj is not None and best < max(.6, .25 * (items[-1][2] - items[0][1])):
            anchors.append((pc, (aps[bj][0] + aps[bj][1]) / 2))
            used.add(bj)
            last_j = bj
    if len(anchors) < 2:
        return
    end = items[-1][2]
    anchors.append((end, max(end, env.span()[1])))
    xs = [a for a, _ in anchors]
    ys = [b for _, b in anchors]
    xs, ys = _monotone(xs, ys)

    def warp(x):
        if x <= xs[0]:
            return ys[0] + (x - xs[0])
        for k in range(1, len(xs)):
            if x <= xs[k]:
                f = (x - xs[k - 1]) / ((xs[k] - xs[k - 1]) or 1.0)
                return ys[k - 1] + f * (ys[k] - ys[k - 1])
        return ys[-1] + (x - xs[-1])
    for it in items:
        it[1], it[2] = warp(it[1]), warp(it[2])


def _monotone(xs, ys):
    px, py, ox, oy = -1e9, -1e9, [], []
    for x, y in zip(xs, ys):
        if x > px and y > py:
            ox.append(x)
            oy.append(y)
            px, py = x, y
    return ox, oy


# ------------------------------------------------------------------------------------------------ the track
class LipTrack:
    """Keyframes of mouth shapes for a list of timed words (absolute times).  Query with mouth(t)."""

    def __init__(self, words, env=None, env_start=0.0, floor=.18):
        self.words = words
        self.env, self.env_start, self.floor = env, env_start, floor
        self.keys = []                                              # (t0, t1, viseme)
        for w, a, b in words:
            seq = word_visemes(w)
            tot = sum(l for _, l in seq)
            t = a
            for v, l in seq:
                d = (b - a) * l / tot
                self.keys.append((t, t + d, v))
                t += d
        self.keys.sort()
        self.t_end = words[-1][2] if words else 0.0
        self.t_start = words[0][1] if words else 0.0
        self._i = 0

    def viseme_at(self, t):
        ks = self.keys
        if not ks or t < ks[0][0] - .05 or t > ks[-1][1] + .08:
            return 'REST'
        i = min(self._i, len(ks) - 1)
        if t < ks[i][0]:
            i = 0
        while i < len(ks) - 1 and t >= ks[i][1]:
            i += 1
        self._i = i
        a, b, v = ks[i]
        if t < a or t > b:                                           # inside a gap between words (a pause): mouth closed
            return 'REST'
        return v

    def loudness(self, t):
        if self.env is None:
            return None
        return self.env.at(t - self.env_start)

    def mouth(self, t):
        v = self.viseme_at(t)
        w, h, te, tg = VISEMES[v]
        if v == 'REST':
            return w, h, te, tg
        e = self.loudness(t)
        if e is not None:                                            # audio decides how far the jaw opens
            g = 0.0 if e < self.env.thr * .8 else (self.floor + (1 - self.floor) * min(1.0, e / .75))
            h *= g
            te *= (1.0 if g > .1 else 0.0)
            if g <= .05 and v != 'MBP':
                w = 1.0
        else:                                                        # no audio: a little life from the syllable rhythm
            h *= .8 + .2 * math.sin(t * 17.0) ** 2
        return w, h, te, tg

    def energy(self, t):
        e = self.loudness(t)
        if e is not None:
            return min(1.0, e)
        return 0.6 if self.viseme_at(t) != 'REST' else 0.0
