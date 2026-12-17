"""Optional offline text-to-speech for lines that have no recording (needs `pip install pyttsx3`; uses the system voice).

    path = synthesize("Hello there", rate=165)      # -> cached .wav path, or None if pyttsx3 / a voice is not available
The script directive `@tts on` makes the video maker call this for every line without an @audio file.
"""
import hashlib
import os

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache')


def synthesize(text, rate=165, voice=None):
    try:
        import pyttsx3
    except Exception:
        return None
    os.makedirs(CACHE, exist_ok=True)
    key = hashlib.md5(('%s|%s|%s' % (text, rate, voice)).encode('utf-8')).hexdigest()[:16]
    path = os.path.join(CACHE, key + '.wav')
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return path
    try:
        eng = pyttsx3.init()
        eng.setProperty('rate', rate)
        if voice:
            for v in eng.getProperty('voices'):
                if voice.lower() in (v.name or '').lower():
                    eng.setProperty('voice', v.id)
                    break
        eng.save_to_file(text, path)
        eng.runAndWait()
        return path if os.path.exists(path) and os.path.getsize(path) > 1000 else None
    except Exception:
        return None
