"""Android speech without the Java shim, for Pydroid and other apps that cannot compile it.

Java never calls back into Python here (that can crash the process): the engine is given no listener, speak() is retried
until the engine accepts it, and the end of a line is found by polling isSpeaking().
Each step is written to voice_log.txt, so the last entry survives a crash.
"""
import os
import time

from android_tts import AndroidTTS

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'voice_log.txt')


def log(msg):
    try:
        with open(LOG, 'a') as f:
            f.write('%s %s\n' % (time.strftime('%H:%M:%S'), msg))
    except OSError:
        pass


class PlainAndroidTTS(AndroidTTS):
    START_TIMEOUT = 8.0

    def _create_native(self, rate, lang):
        log('importing jnius')
        from jnius import autoclass
        self._uid = self._text = None
        self._accepted = self._started = False
        self._asked = self._tried = 0.0
        log('getting context')
        context = autoclass('android.app.ActivityThread').currentApplication()
        log('creating TextToSpeech')
        native = autoclass('android.speech.tts.TextToSpeech')(context, None)
        log('created')
        self.ready = True
        return native

    def speak(self, text, uid):
        self._uid, self._text = str(uid), text
        self._accepted = self._started = False
        self._asked, self._tried = time.monotonic(), 0.0

    def _finish(self, kind):
        log('%s %s' % (kind, self._uid))
        self.events.append((kind, self._uid, 0, 0))
        self._uid = None

    def drain(self):
        if self._uid:
            now = time.monotonic()
            if not self._accepted:
                if now - self._tried > .3:                      # refused while the engine is still connecting
                    self._tried = now
                    log('speak ' + self._uid)
                    self._accepted = self._native.speak(self._text, 0, None, self._uid) == 0
                    log('accepted' if self._accepted else 'refused')
            elif self._native.isSpeaking():
                self._started = True
                self.events.append(('alive', self._uid, 0, 0))
            elif self._started:
                self._finish('done')
            if self._uid and not self._started and now - self._asked > self.START_TIMEOUT:
                self._finish('error')
        return super().drain()

    def stop(self):
        self._uid = None
        super().stop()
