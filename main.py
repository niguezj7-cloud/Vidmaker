#!/usr/bin/env python3
"""Video Maker (Kivy + pymunk).  Phase 1: the reader (outfits, lip sync).  Phase 2: animated backgrounds with physics.

    pip install kivy pymunk pillow numpy        (+ ffmpeg on the PATH for MP4 export;  pip install pyttsx3  for optional voices)
    python main.py [script.txt]

The screen is the preview.  Tap EDIT to open the script editor and the controls in a pop-up; tap the screen's play bar to play.
The preview is drawn with the library's PIL renderer and shown as a texture; MP4 export uses the same renderer plus ffmpeg.
"""
import os
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # a pip package must not shadow our modules
import vmpath
from kivy.config import Config                                   # noqa: E402
from kivy.utils import platform                                  # noqa: E402
if platform in ('win', 'linux', 'macosx'):                       # on phones / tablets the window is the whole screen
    Config.set('graphics', 'width', '1280')
    Config.set('graphics', 'height', '760')
    Config.set('graphics', 'resizable', '1')
from kivy.app import App                                         # noqa: E402
from kivy.clock import Clock                                     # noqa: E402
from kivy.core.audio import SoundLoader                          # noqa: E402
from kivy.core.window import Window                              # noqa: E402
from kivy.graphics import Color, Rectangle                       # noqa: E402
from kivy.graphics.texture import Texture                        # noqa: E402
from kivy.metrics import dp                                      # noqa: E402
from kivy.uix.boxlayout import BoxLayout                         # noqa: E402
from kivy.uix.button import Button                               # noqa: E402
from kivy.uix.filechooser import FileChooserListView             # noqa: E402
from kivy.uix.floatlayout import FloatLayout                     # noqa: E402
from kivy.uix.gridlayout import GridLayout                       # noqa: E402
from kivy.uix.label import Label                                 # noqa: E402
from kivy.uix.popup import Popup                                 # noqa: E402
from kivy.uix.progressbar import ProgressBar                     # noqa: E402
from kivy.uix.slider import Slider                               # noqa: E402
from kivy.uix.spinner import Spinner                             # noqa: E402
from kivy.uix.textinput import TextInput                         # noqa: E402
from kivy.uix.widget import Widget                               # noqa: E402
from kivy.utils import escape_markup                             # noqa: E402

vmpath.use_stub_graphics()                                       # the scene modules below draw with the PIL stand-in
import kivy_preview                                              # noqa: E402
import backgrounds                                               # noqa: E402
import export                                                    # noqa: E402
import physics                                                   # noqa: E402
import reader as readermod                                       # noqa: E402
import scene                                                     # noqa: E402
vmpath.restore_graphics()

HERE = os.path.dirname(os.path.abspath(__file__))
MOBILE = platform in ('android', 'ios')


class Stage(Widget):
    """Full-size preview: renders the Player with the PIL renderer and shows the picture aspect-fitted (black bars if needed)."""
    SCALE = .5 if MOBILE else .75                              # preview resolution relative to the 1280x720 stage
    MAX_FPS = 20

    def __init__(self, **kw):
        super().__init__(**kw)
        self.stage, self.tex, self._last = (1280, 720), None, 0.0
        with self.canvas:
            Color(0, 0, 0, 1)
            self._back = Rectangle(pos=self.pos, size=self.size)
            Color(1, 1, 1, 1)
            self._img = Rectangle(pos=self.pos, size=(1, 1))
        self.bind(pos=self._layout, size=self._layout)

    def render(self, player, now, force=False):
        if not force and now - self._last < 1.0 / self.MAX_FPS:
            return
        self._last = now
        W, H = self.stage
        img = kivy_preview.Raster(W, H, self.SCALE).draw(player.root)
        if self.tex is None or self.tex.size != img.size:
            self.tex = Texture.create(size=img.size, colorfmt='rgb')
            self.tex.flip_vertical()
            self._img.texture = self.tex
        self.tex.blit_buffer(img.convert('RGB').tobytes(), colorfmt='rgb', bufferfmt='ubyte')
        self.canvas.ask_update()
        self._layout()

    def _layout(self, *a):
        self._back.pos, self._back.size = self.pos, self.size
        sw, sh = self.stage
        k = min(self.width / float(sw), self.height / float(sh))
        w, h = sw * k, sh * k
        self._img.pos = (self.x + (self.width - w) / 2.0, self.y + (self.height - h) / 2.0)
        self._img.size = (w, h)


class Panel(BoxLayout):
    """A BoxLayout with a translucent dark background (for the play bar over the video)."""

    def __init__(self, alpha=.55, **kw):
        super().__init__(**kw)
        with self.canvas.before:
            Color(0, 0, 0, alpha)
            self._r = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=lambda *a: setattr(self._r, 'pos', self.pos), size=lambda *a: setattr(self._r, 'size', self.size))


class VideoMakerApp(App):
    title = 'Video Maker - reader, lip sync, animated backgrounds'

    def build(self):
        self.tl = self.player = None
        self.t, self.playing, self._seeking = 0.0, False, False
        self.snds, self.ai = [], 0
        self.speech, self.voice_error = None, 'Voice: off (platform is %s, not android)' % platform
        if platform == 'android':                       # native voice: no ffmpeg or pyttsx3 needed
            try:
                from android_tts import AndroidTTS
                from speech import Speech
                try:
                    self.speech = Speech(AndroidTTS())
                except Exception as e:                  # no Java shim (Pydroid): call Android directly
                    print('Java shim not available:', e)
                    from plain_tts import PlainAndroidTTS
                    self.speech = Speech(PlainAndroidTTS())
            except Exception as e:
                self.voice_error = 'Voice: not loaded - %s: %s' % (type(e).__name__, str(e)[:200])
                print(self.voice_error)
        root = FloatLayout()
        self.stage = Stage(size_hint=(1, 1))
        root.add_widget(self.stage)
        # ---- overlay: caption + play bar at the bottom, EDIT at the top right
        bottom = Panel(orientation='vertical', size_hint=(1, None), height=dp(52) + dp(46), pos_hint={'x': 0, 'y': 0})
        self.caption = Label(text='', markup=True, size_hint_y=None, height=dp(52), font_size='15sp', halign='center', valign='middle')
        self.caption.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], s[1])))
        bottom.add_widget(self.caption)
        bar = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(3), padding=(dp(3), dp(2)))
        self.btn_play = Button(text='Play', size_hint_x=None, width=dp(72), on_release=lambda *_: self.toggle())
        bar.add_widget(self.btn_play)
        bar.add_widget(Button(text='Restart', size_hint_x=None, width=dp(78), on_release=lambda *_: self.restart(True)))
        self.slider = Slider(min=0, max=1, value=0)
        self.slider.bind(on_touch_down=self._sl_down, on_touch_up=self._sl_up)
        bar.add_widget(self.slider)
        self.timelbl = Label(text='0:00', size_hint_x=None, width=dp(78), font_size='12sp')
        bar.add_widget(self.timelbl)
        bottom.add_widget(bar)
        root.add_widget(bottom)
        root.add_widget(Button(text='EDIT', size_hint=(None, None), size=(dp(84), dp(44)), pos_hint={'right': .99, 'top': .99},
                               on_release=lambda *_: self.open_editor()))
        voice = Label(size_hint=(.7, None), height=dp(90), pos_hint={'x': .01, 'top': .99}, font_size='12sp',
                      halign='left', valign='top')
        voice.bind(size=lambda w, s: setattr(w, 'text_size', s))
        root.add_widget(voice)
        Clock.schedule_interval(lambda dt: setattr(voice, 'text', self.speech.status() if self.speech else self.voice_error), .5)
        # ---- the editor pop-up (built once, reused)
        self.tools = GridLayout(cols=4, size_hint_y=None, row_default_height=dp(40), row_force_default=True, spacing=dp(3))
        self.tools.bind(minimum_height=self.tools.setter('height'))
        self.sp_outfit = Spinner(text='tee', values=list(readermod.OUTFITS))
        self.sp_bg = Spinner(text='plain', values=list(backgrounds.BACKGROUNDS))
        self.sp_skin = Spinner(text='fair', values=list(readermod.SKIN_TONES))
        for sp, d in ((self.sp_outfit, 'outfit'), (self.sp_bg, 'bg'), (self.sp_skin, 'skin')):
            self.tools.add_widget(sp)
            self.tools.add_widget(Button(text='+@' + d, on_release=lambda b, d=d: self.insert(d)))
        for txt, fn in (('@page', lambda: self.insert_raw('@page\n')), ('@book off', lambda: self.insert_raw('@book off\n')),
                        ('---', lambda: self.insert_raw('---\n')), ('@audio', self.pick_audio)):
            self.tools.add_widget(Button(text=txt, on_release=lambda b, fn=fn: fn()))
        self.editor = TextInput(text=open(os.path.join(HERE, 'example_script.txt'), encoding='utf-8').read(), font_size='13sp',
                                multiline=True)
        self.status = Label(text='', size_hint_y=None, height=dp(44), markup=True, halign='left', valign='middle', font_size='12sp')
        self.status.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], s[1])))
        box = BoxLayout(orientation='vertical', spacing=dp(3))
        box.add_widget(self.tools)
        box.add_widget(self.editor)
        box.add_widget(self.status)
        row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(3))
        for txt, fn in (('Apply', lambda: self.apply(close=True)), ('Open', self.open_dialog), ('Save', self.save_dialog),
                        ('Export', self.export_dialog), ('Close', lambda: self.edit_pop.dismiss())):
            row.add_widget(Button(text=txt, on_release=lambda b, fn=fn: fn()))
        box.add_widget(row)
        self.edit_pop = Popup(title='Edit script and controls', content=box, size_hint=(.97, .95), auto_dismiss=False)
        if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
            self.editor.text = open(sys.argv[1], encoding='utf-8').read()
        Clock.schedule_once(lambda dt: self.apply(), .2)
        Clock.schedule_interval(self.tick, 0)
        # Android 15+ draws apps edge to edge, under the status and navigation bars: keep the app inside them
        outer = BoxLayout(padding=[0, 0, 0, 0])
        outer.add_widget(root)
        if platform == 'android':
            def insets(*_):
                try:
                    from jnius import autoclass
                    ins = autoclass('org.kivy.android.PythonActivity').mActivity.getWindow().getDecorView().getRootWindowInsets()
                    if ins is None:
                        return
                    l, t, r, b = (ins.getSystemWindowInsetLeft(), ins.getSystemWindowInsetTop(),
                                  ins.getSystemWindowInsetRight(), ins.getSystemWindowInsetBottom())
                    outer.padding = [l, t, r, b]
                except Exception as e:
                    print('insets:', e)
            Clock.schedule_interval(insets, 1)          # cheap; also follows rotation and the keyboard
        return outer

    def open_editor(self):
        self.playing = False
        self.btn_play.text = 'Play'
        self.stop_audio()
        self.tools.cols = 4 if Window.width < dp(760) else 5
        self.edit_pop.open()

    # ------------------------------------------------------------------------------------------------ script
    def apply(self, base_dir=None, close=False):
        self.stop_audio()
        try:
            self.tl = scene.parse_script(self.editor.text, base_dir or HERE)
        except scene.ScriptError as e:
            self.status.text = '[color=ff6655]%s[/color]' % escape_markup(str(e))
            return False
        self.player = scene.Player(self.tl)
        if self.speech:
            self.speech.load(self.tl)
        self.stage.stage = self.tl.size
        self.slider.max = max(1.0, self.tl.duration)
        w = ('  [color=ffcc55]%s[/color]' % escape_markup('; '.join(self.tl.warnings))) if self.tl.warnings else ''
        self.status.text = '%s: %.1f s, %d scene(s), physics: %s%s' % (escape_markup(self.tl.title), self.tl.duration, len(self.tl.scenes),
                                                                      'pymunk' if physics.HAVE_PYMUNK else 'built-in fallback', w)
        self.restart(False)
        if close:
            self.edit_pop.dismiss()
        return True

    def insert(self, what):
        val = {'outfit': self.sp_outfit.text, 'bg': self.sp_bg.text, 'skin': self.sp_skin.text}[what]
        self.insert_raw('@%s %s\n' % (what, val))

    def insert_raw(self, txt):
        col, row = self.editor.cursor
        self.editor.cursor = (0, row)
        self.editor.insert_text(txt)

    # ------------------------------------------------------------------------------------------------ transport
    def toggle(self):
        if self.tl is None:
            return
        if self.playing:
            self.playing = False
            self.stop_audio()
        else:
            if self.t >= self.tl.duration - .05:
                self.restart(False)
            self.playing = True
            if self.speech:
                self.t = self.speech.seek(self.t)
            self.resume_audio()
        self.btn_play.text = 'Pause' if self.playing else 'Play'

    def restart(self, play):
        self.t, self.playing = 0.0, False
        self.stop_audio()
        if self.player is not None:
            self.player.update(min(.8, self.tl.duration - .01), 0.0)      # a still frame after the fade-in, so the idle preview is not black
            self.stage.render(self.player, 0.0, force=True)
        self.slider.value = 0
        if play:
            self.toggle()
        else:
            self.btn_play.text = 'Play'

    def _sl_down(self, sl, touch):
        if sl.collide_point(*touch.pos):
            self._seeking = True

    def _sl_up(self, sl, touch):
        if self._seeking:
            self._seeking = False
            self.t = sl.value
            self.stop_audio()
            if self.speech:
                self.t = self.speech.seek(self.t)
            self.player.update(self.t, 0.0)
            self.stage.render(self.player, 0.0, force=True)
            if self.playing:
                self.resume_audio()

    def tick(self, dt):
        if self.player is None or not self.playing:
            return
        dt = min(dt, .1)
        self.t = self.speech.step(self.t, dt) if self.speech else self.t + dt
        if self.t >= self.tl.duration:
            self.t = self.tl.duration
            self.playing = False
            self.btn_play.text = 'Play'
            self.stop_audio()
        self.player.update(self.t, dt)
        self.stage.render(self.player, Clock.get_time())
        self.play_due_audio()
        if not self._seeking:
            self.slider.value = self.t
        text, wi = self.tl.caption(self.t)
        words = text.split()
        self.caption.text = ' '.join(('[b][color=ffd54a]%s[/color][/b]' if i == wi else '%s') % escape_markup(w) for i, w in enumerate(words))
        m = lambda s: '%d:%02d' % (s // 60, s % 60)
        self.timelbl.text = '%s/%s' % (m(int(self.t)), m(int(self.tl.duration)))

    # ------------------------------------------------------------------------------------------------ audio
    def on_pause(self):
        if self.playing:
            self.toggle()
        return True

    def on_stop(self):
        if self.speech:
            self.speech.tts.shutdown()

    def stop_audio(self):
        if self.speech:
            self.speech.stop()
        for s in self.snds:
            try:
                s.stop()
            except Exception:
                pass
        self.snds = []

    def resume_audio(self):
        """Start whatever recording should be sounding at self.t (after play / seek) and queue the rest."""
        ev = self.tl.audio
        self.ai = 0
        while self.ai < len(ev) and ev[self.ai][0] <= self.t:
            t0, path, dur = ev[self.ai]
            if dur is None or self.t < t0 + dur:
                self._play(path, self.t - t0)
            self.ai += 1

    def play_due_audio(self):
        ev = self.tl.audio
        while self.ai < len(ev) and ev[self.ai][0] <= self.t:
            self._play(ev[self.ai][1], self.t - ev[self.ai][0])
            self.ai += 1

    def _play(self, path, offset):
        s = SoundLoader.load(path)
        if s is None:
            return
        s.play()
        if offset > .05:
            try:
                s.seek(offset)
            except Exception:
                pass
        self.snds.append(s)

    # ------------------------------------------------------------------------------------------------ dialogs
    def _popup(self, title, content, size=(.8, .7)):
        p = Popup(title=title, content=content, size_hint=size)
        p.open()
        return p

    def open_dialog(self):
        box = BoxLayout(orientation='vertical')
        fc = FileChooserListView(path=HERE, filters=['*.txt'])
        box.add_widget(fc)

        def ok(*_):
            if fc.selection:
                self.editor.text = open(fc.selection[0], encoding='utf-8').read()
                pop.dismiss()
                self.apply(os.path.dirname(fc.selection[0]))
        box.add_widget(Button(text='Open', size_hint_y=None, height=42, on_release=ok))
        pop = self._popup('Open a script', box)

    def pick_audio(self):
        box = BoxLayout(orientation='vertical')
        fc = FileChooserListView(path=HERE, filters=['*.wav', '*.mp3', '*.ogg', '*.m4a', '*.flac'])
        box.add_widget(fc)

        def ok(*_):
            if fc.selection:
                pop.dismiss()
                self.insert_raw('@audio %s\n' % fc.selection[0])
        box.add_widget(Button(text='Insert @audio line (applies to the next spoken line)', size_hint_y=None, height=42, on_release=ok))
        pop = self._popup('Pick a recording', box)

    def _name_dialog(self, title, default, action):
        box = BoxLayout(orientation='vertical', spacing=6, padding=6)
        ti = TextInput(text=default, multiline=False, size_hint_y=None, height=40)
        box.add_widget(ti)

        def ok(*_):
            pop.dismiss()
            action(ti.text.strip())
        box.add_widget(Button(text='OK', size_hint_y=None, height=42, on_release=ok))
        pop = self._popup(title, box, (.7, .3))

    def save_dialog(self):
        def act(path):
            with open(path, 'w', encoding='utf-8') as f:
                f.write(self.editor.text)
            self.status.text = 'saved ' + escape_markup(path)
        self._name_dialog('Save script as', os.path.join(HERE, 'my_script.txt'), act)

    def export_dialog(self):
        if not self.apply():
            return
        self._name_dialog('Export MP4 as', os.path.join(HERE, 'video.mp4'), self.start_export)

    def start_export(self, out):
        self.playing = False
        self.stop_audio()
        box = BoxLayout(orientation='vertical', spacing=dp(6), padding=dp(6))
        lbl = Label(text='Rendering...')
        pb = ProgressBar(max=1.0)
        box.add_widget(lbl)
        box.add_widget(pb)
        pop = Popup(title='Exporting', content=box, size_hint=(.8, .3), auto_dismiss=False)
        pop.open()
        tl = scene.parse_script(self.editor.text, HERE)          # a fresh timeline: the export never shares state with the preview

        def prog(p):
            Clock.schedule_once(lambda dt: (setattr(pb, 'value', p), setattr(lbl, 'text', 'Rendering... %d%%' % (p * 100))))

        def finish(err):
            pop.dismiss()
            self.status.text = ('[color=ff6655]export failed: %s[/color]' % escape_markup(err)) if err else 'exported ' + escape_markup(out)

        def work():
            err = None
            try:
                export.render_raster(tl, out, ss=1.0 if MOBILE else 1.5, progress=prog)
            except Exception as e:
                err = str(e)
            Clock.schedule_once(lambda dt: finish(err))
        threading.Thread(target=work, daemon=True).start()


if __name__ == '__main__':
    VideoMakerApp().run()
