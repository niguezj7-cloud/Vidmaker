"""
Android text-to-speech with word-level callbacks, via pyjnius + the small Java
shim in android/src/org/chalkcast/.  The Java side runs on binder threads, so
everything is pushed into a deque and drained on the Kivy thread.

Events (kind, utterance_id, a, b):
    ('range', id, start_char, end_char)   a word is about to be spoken
    ('done',  id, 0, 0)                   utterance finished
    ('error', id, 0, 0)
"""
import collections


class AndroidTTS:
    def __init__(self, rate=1.0, lang=None):
        self.events = collections.deque()
        self.ready = False
        self.failed = False
        self.has_ranges = False
        self._native = self._create_native(rate, lang)

    # -- overridable so the logic can be unit-tested without a phone ------
    def _create_native(self, rate, lang):
        from jnius import autoclass, PythonJavaClass, java_method
        outer = self

        class Callback(PythonJavaClass):
            __javainterfaces__ = ['org/chalkcast/TtsCallback']
            __javacontext__ = 'app'

            @java_method('(Z)V')
            def onReady(self, ok):
                outer._on_ready(bool(ok))

            @java_method('(Ljava/lang/String;)V')
            def onStart(self, uid):
                pass

            @java_method('(Ljava/lang/String;II)V')
            def onRange(self, uid, start, end):
                outer.events.append(('range', str(uid), int(start), int(end)))

            @java_method('(Ljava/lang/String;)V')
            def onDone(self, uid):
                outer.events.append(('done', str(uid), 0, 0))

            @java_method('(Ljava/lang/String;)V')
            def onError(self, uid):
                outer.events.append(('error', str(uid), 0, 0))

        self._cb = Callback()                                   # keep a reference alive
        activity = autoclass('org.kivy.android.PythonActivity').mActivity
        native = autoclass('org.chalkcast.ChalkTts')(activity, self._cb)
        self._rate, self._lang = rate, lang
        return native

    def _on_ready(self, ok):
        self.failed = not ok
        if ok:
            try:
                self._native.setRate(float(self._rate))
                if self._lang:
                    self._native.setLanguage(self._lang)
                self.has_ranges = bool(self._native.hasRanges())
            except Exception:
                pass
        self.ready = bool(ok)

    # -- API ---------------------------------------------------------------
    def speak(self, text, uid):
        self._native.speak(text, str(uid))

    def drain(self):
        out = []
        while self.events:
            out.append(self.events.popleft())
        return out

    def stop(self):
        try:
            self._native.stop()
        except Exception:
            pass

    def shutdown(self):
        try:
            self._native.shutdown()
        except Exception:
            pass
