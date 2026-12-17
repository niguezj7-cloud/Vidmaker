"""Video export.

  * mix_audio(timeline, path)   one WAV with every line's recording at its place on the timeline (numpy)
  * Raster export (below)       headless: draws each frame with the library's PIL renderer and pipes it into ffmpeg (no Kivy needed)
  * The in-app Kivy export lives in main.py (it renders through an Fbo, i.e. the real GPU pipeline) and uses mix_audio() + ffmpeg_cmd().
"""
import os
import shutil
import subprocess
import sys
import wave

import vmpath
import lipsync

try:
    import numpy as np
except Exception:
    np = None

SR = 44100


def ffmpeg_path():
    p = shutil.which('ffmpeg')
    if not p:
        try:
            import imageio_ffmpeg
            p = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            p = None
    return p


def mix_audio(tl, out_wav):
    """Returns out_wav, or None when the timeline has no analysable audio."""
    if np is None or not tl.audio:
        return None
    total = int((tl.duration + 1.0) * SR)
    mix = np.zeros(total, np.float32)
    got = False
    for t0, path, _ in tl.audio:
        a, sr = lipsync.load_audio(path)
        if a is None:
            continue
        n = int(len(a) * SR / float(sr))
        b = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
        i = int(t0 * SR)
        mix[i:i + n] += b[:max(0, total - i)]
        got = True
    if not got:
        return None
    peak = float(np.abs(mix).max())
    if peak > .98:
        mix *= .98 / peak
    with wave.open(out_wav, 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((mix * 32767).astype(np.int16).tobytes())
    return out_wav


def ffmpeg_cmd(ff, size, fps, pix_fmt, out, audio=None, vflip=False, crf=19):
    cmd = [ff, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', pix_fmt, '-s', '%dx%d' % size, '-r', str(fps), '-i', '-']
    if audio:
        cmd += ['-i', audio]
    if vflip:
        cmd += ['-vf', 'vflip']
    cmd += ['-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', str(crf), '-preset', 'medium']
    if audio:
        cmd += ['-c:a', 'aac', '-b:a', '160k', '-shortest']
    cmd += ['-movflags', '+faststart', out]
    return cmd


def render_raster(tl, out, fps=None, ss=1.5, progress=None, max_seconds=None, still_at=None):
    """Headless export through the PIL renderer.  ss = supersampling (1 = fastest/jaggy, 2 = smooth).
    still_at=[t, ...] additionally saves PNG stills of those moments next to `out`."""
    import kivy_preview
    from PIL import Image
    import scene
    ff = ffmpeg_path()
    if not ff:
        if 'ANDROID_ARGUMENT' in os.environ:
            raise RuntimeError('MP4 export needs ffmpeg, which this phone build does not have. Export on a computer.')
        raise RuntimeError('ffmpeg was not found - install it (https://ffmpeg.org) and make sure it is on the PATH')
    W, H = tl.size
    fps = fps or tl.fps
    dur = min(tl.duration, max_seconds) if max_seconds else tl.duration
    n = int(round(dur * fps))
    wav = mix_audio(tl, out + '.audio.wav')
    player = scene.Player(tl)
    proc = subprocess.Popen(ffmpeg_cmd(ff, (W, H), fps, 'rgb24', out, wav), stdin=subprocess.PIPE)
    stills = {int(round(t * fps)): t for t in (still_at or [])}
    try:
        for f in range(n):
            t = f / float(fps)
            player.update(t, 1.0 / fps)
            r = kivy_preview.Raster(W, H, ss)
            img = r.draw(player.root)
            if ss != 1:
                img = img.resize((W, H), Image.LANCZOS)
            if f in stills:
                img.save('%s.t%.1f.png' % (os.path.splitext(out)[0], stills[f]))
            proc.stdin.write(img.convert('RGB').tobytes())
            if progress and f % 5 == 0:
                progress(f / float(n))
    finally:
        proc.stdin.close()
        proc.wait()
        if wav and os.path.exists(wav):
            os.remove(wav)
    if proc.returncode != 0:
        raise RuntimeError('ffmpeg failed (exit %s)' % proc.returncode)
    if progress:
        progress(1.0)
    return out
