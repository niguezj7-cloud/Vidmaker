"""Keeps the preview clock in step with live speech (android_tts.AndroidTTS).

The text timing is only an estimate, so the voice leads: each spoken word moves the clock to that word, and the clock
waits if it gets ahead.  Lines that have an @audio recording are left to the normal audio player.
"""
import time


class Speech:
    def __init__(self, tts, clock=time.monotonic):
        self.tts, self.clock = tts, clock
        self.lines, self.cur, self.i, self.n = [], None, 0, 0
        self.problem = ''

    def status(self):
        if self.tts.ready is False and self.tts.failed:
            return 'Voice: engine failed to start (check the phone text-to-speech settings)'
        if self.problem:
            return 'Voice: ' + self.problem
        return 'Voice: ready' if self.tts.ready else 'Voice: starting...'

    def load(self, tl):
        self.stop()
        self.lines = [(s.t0 + L.t0, s.t0 + L.t1, L.text, [(s.t0 + a, s.t0 + b) for _, a, b in L.words])
                      for s in tl.scenes for L in s.lines if not L.audio and L.words]
        self.i = 0

    def stop(self):
        if self.cur:
            self.tts.stop()
        self.cur = None
        self.tts.drain()

    def seek(self, t):
        """Speech cannot resume mid-sentence: returns t moved back to the start of the line it falls in."""
        self.stop()
        self.i = 0
        while self.i < len(self.lines) and self.lines[self.i][1] <= t:
            self.i += 1
        if self.i < len(self.lines):
            t = min(t, self.lines[self.i][0])
        return t

    def step(self, t, dt):
        """-> the new clock time."""
        if self.tts.failed:
            return t + dt
        if self.cur is None:
            if self.i >= len(self.lines) or t + dt < self.lines[self.i][0]:
                return t + dt
            line = self.lines[self.i]
            t = max(t, line[0])
            now = self.clock()
            if not self.tts.ready:                       # the engine is still starting: wait (at most 8 s)
                self.wait = getattr(self, 'wait', None) or now
                if now - self.wait < 8:
                    return t
                self.problem = 'engine never became ready'
                self.i += 1
                return t + dt
            self.n += 1
            self.cur, self.uid, self.last = line, 'line%d' % self.n, now
            self.cap = line[3][0][1]
            self.i += 1
            self.tts.drain()
            self.tts.speak(line[2], self.uid)
            return t
        t0, t1, text, words = self.cur
        for kind, uid, start, _ in self.tts.drain():
            if uid != self.uid:
                continue
            self.last = self.clock()
            if kind == 'alive':                          # still talking (no word callbacks)
                continue
            if kind == 'range':
                w = min(len(text[:start].split()), len(words) - 1)
                t, self.cap = max(t, words[w][0]), words[w][1]
            else:                                        # done / error
                self.problem = 'the engine could not speak the line' if kind == 'error' else ''
                self.cur = None
                return max(t, t1)
        if self.clock() - self.last > 8 + (t1 - t0):     # never hang if the engine goes quiet
            self.problem = 'the engine did not respond'
            self.stop()
            return max(t, t1)
        cap = self.cap if self.tts.has_ranges else t1 - .01
        return max(t, min(t + dt, cap))
