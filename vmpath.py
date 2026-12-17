"""Makes the character library importable and picks the graphics backend.

With real Kivy installed, `kivy.graphics` is used.  Without it (headless export, tests) the library's own PIL-based stand-in
(`characters/kivy_preview.py`) is installed under the same module name, so every module here works in both worlds.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _find_chars():
    """The character library (the folder holding cinema.py) may sit beside this folder or a few levels up."""
    d = HERE
    for _ in range(5):
        for rel in ('characters', os.path.join('character_generator', 'characters')):
            p = os.path.join(d, rel)
            if os.path.exists(os.path.join(p, 'cinema.py')):
                return p
        d = os.path.dirname(d)
    return None


CHARS = _find_chars()
if CHARS is None:
    raise ImportError('Cannot find the character library (characters/cinema.py). Keep the video_maker folder inside the '
                      'character_generator folder, next to its characters folder.')
ROOT = os.path.dirname(CHARS)
for _p in (CHARS, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

HAVE_KIVY = False


def ensure_graphics(force_preview=False):
    """Call once, before anything imports kivy.graphics.  Returns True if real Kivy graphics are in use."""
    global HAVE_KIVY
    if not force_preview:
        try:
            import kivy.graphics  # noqa: F401
            HAVE_KIVY = True
            return True
        except Exception:
            pass
    import kivy_preview
    kivy_preview.install()
    HAVE_KIVY = False
    return False


# ---------------------------------------------------------------------------------------------------------------------------
# The Kivy app draws its preview with the library's own PIL renderer (kivy_preview.Raster) and shows the picture as a texture.
# That keeps every drawing instruction away from the GPU matrix / clip state (which corrupted the app's own widgets on some
# devices) and uses exactly the renderer that the MP4 export uses.  To do it, the scene modules are imported while `kivy.graphics`
# points to the stand-in; the real module is put back afterwards, so the normal Kivy widgets are unaffected.
_real_graphics = None


def use_stub_graphics():
    global _real_graphics
    import types
    import kivy_preview
    _real_graphics = sys.modules.get('kivy.graphics')
    gr = types.ModuleType('kivy.graphics')
    for name, v in vars(kivy_preview).items():
        if isinstance(v, type) and issubclass(v, kivy_preview.Ins):
            setattr(gr, name, v)
    sys.modules['kivy.graphics'] = gr


def restore_graphics():
    if _real_graphics is not None:
        sys.modules['kivy.graphics'] = _real_graphics
